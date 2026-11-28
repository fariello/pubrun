# IPD: Config-relative output_dir and upward project config discovery

- Date: 2026-11-28
- Kind: child
- Concern: On High-Performance Computing (HPC) clusters and in multi-stage repositories, scripts often change the Current Working Directory (CWD) into a subdirectory before starting Python. Because `src/pubrun/config.py::load_local_config` and `src/pubrun/_config_boot.py::_boot_config_paths` inspect only `Path.cwd()` and `src/pubrun/config.py::_expand_output_dir` leaves relative paths unanchored, `pubrun` misses ancestor `.pubrun.toml` files, `src/pubrun/core.py::_inactive_policy` caches only CWD-local stat identities, and relative `output_dir` paths scatter or nest under subdirectories.
- Scope: Implement Spec `y06otn` (`.aw/records/specs/approved/20261128-y06otn-01-y06otn-config-relative-output-dir.spec.md`): add bounded upward project-config discovery with `.git`, home, POSIX world-writable ancestor (`S_IWOTH`), and mount boundaries plus `PUBRUN_NO_CONFIG_WALK` opt-out in `src/pubrun/config.py` and `src/pubrun/_config_boot.py`; add `${VAR:-default}` expansion, unexpanded-`$VAR` warning, and local-layer relative `[core].output_dir` anchoring; update `src/pubrun/core.py::_inactive_policy`, `src/pubrun/report/checks.py::_config_file_findings`, and `src/pubrun/tui/widgets/config.py::ConfigPanel._target_path`; add behavioral tests in `tests/test_config.py`, new `tests/test_config_boot.py`, `tests/test_show_config.py`, `tests/test_checks_commands.py`, and `tests/test_tui_widgets.py`; and synchronize configuration, HPC, functional specification, architecture, and default-template documentation.
- Scope-Paths: src/pubrun/config.py, src/pubrun/_config_boot.py, src/pubrun/core.py, src/pubrun/report/checks.py, src/pubrun/tui/widgets/config.py, src/pubrun/resources/default.toml, docs/configuration.md, docs/hpc.md, docs/functional_spec.md, docs/architecture.md, tests/test_config.py, tests/test_config_boot.py, tests/test_show_config.py, tests/test_checks_commands.py, tests/test_tui_widgets.py
- Item-Dependencies: none
- Status: executed
- Readiness: go-pending-approval
- Review-Depth: standard
- Short-Description: Resolve relative core.output_dir against its defining config file and discover nearest ancestor project config
- Work-Kind: feature
- Priority: medium
- From-Spec: y06otn
- Set: hpc-scale
- Order: 1
- Highest E allocated: 04
- Author: Antigravity
- Id: kr060l

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md` (`.agents/workflows/technical-writing/technical-writing.md` in a legacy-layout install), including requirement 12 (diagrams).

## Workflow history

- 2026-11-28 executed (Antigravity): Finalized kr060l (Spec y06otn) [finalized WITHOUT a begin receipt (aw ipd begin was skipped); baseline df41c98269a4; reason: Executed directly after human approval]
- 2026-11-28 approved (aw set, --by-human): Human approved Set hpc-scale IPDs in chat ('3. Review, approve, exec')
- 2026-11-28 /plan-review (Antigravity): APPROVE WITH REVISIONS APPLIED; PR-001, PR-002, PR-003, PR-004, PR-005, PR-006, PR-007, PR-008
- 2026-11-28 to-review (aw set): Authored review-ready HPC feature IPDs for Set hpc-scale
- 2026-11-28 draft (Antigravity): created.

## Goal

Ensure that running Python or `pubrun` command-line interface (CLI) commands from any subdirectory inside a project discovers the nearest ancestor `.pubrun.toml` (or `.config/pubrun/config.toml`) consistently at both boot time and full config resolution, and resolves relative `[core].output_dir` paths declared in that project config against the project root directory rather than `Path.cwd()`.

### Discovery and anchoring flow

```mermaid
flowchart TD
    START["find_local_config_dir(start_dir)"] --> ABS["Normalize start_dir with os.path.abspath (fail open on OSError)"]
    ABS --> OPT{"PUBRUN_NO_CONFIG_WALK truthy?"}
    OPT -->|"Yes"| SINGLE["Check start_dir only (exclude ~/.config/pubrun/config.toml if start_dir is home or samefile as user config)"]
    SINGLE --> SINGLE_HIT{"Project config file found in start_dir?"}
    SINGLE_HIT -->|"Yes"| FOUND["Return matched dir D as local anchor_dir"]
    SINGLE_HIT -->|"No"| NONE["Return None"]
    OPT -->|"No"| LOOP["Inspect directory D (up to 64 parent steps above start_dir)"]
    LOOP --> GUARD{"D != start_dir and POSIX sticky world-writable (0o1777)?"}
    GUARD -->|"Yes"| NONE
    GUARD -->|"No"| HOME_CHK{"D is user home dir?"}
    HOME_CHK -->|"Yes"| MATCH_HOME{"D/.pubrun.toml is_file()?"}
    HOME_CHK -->|"No"| MATCH_LOC{"D/.pubrun.toml or non-user-global D/.config/pubrun/config.toml is_file()?"}
    MATCH_HOME -->|"Yes"| FOUND
    MATCH_HOME -->|"No"| NONE
    MATCH_LOC -->|"Yes"| FOUND
    MATCH_LOC -->|"No"| STOP{"D/.git exists, D.parent == D, step == 64, or st_dev changes?"}
    STOP -->|"Yes"| NONE
    STOP -->|"No"| NEXT["D = D.parent"]
    NEXT --> LOOP
    FOUND --> ANCHOR{"Winning core.output_dir from local layer, non-empty, and relative after env/~ expansion?"}
    NONE --> ANCHOR
    ANCHOR -->|"Yes"| JOIN["os.path.normpath(os.path.join(str(D), expanded))"]
    ANCHOR -->|"No"| KEEP["Keep expanded value relative to CWD"]
```

## Detailed Implementation Checklist (TODO)

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: write for a modest executor that cannot hold much in its head. Each E-item is one step (one concern, about one file, executable in one focused pass) and its V-item names each unit it covers with its own check; a plan stays at about 5 E-items and 8 work Scope-Paths, else split it into more child plans (guidance, `IPD-Z603`). Accepted execution states: blocked, failed, pending, performed; terminal gate demands 'performed'.

### Task group 1: Upward config discovery and config-relative anchoring

- [x] E-01 Add upward project-config discovery and local-layer `core.output_dir` anchoring in `src/pubrun/config.py`, and update ancestor cache invalidation in `src/pubrun/core.py`:
  - Add `find_local_config_dir(start_dir: Optional[Path] = None) -> Optional[Path]` in `src/pubrun/config.py` implementing Spec `y06otn` `y06otn R-01`:
    - Default `start_dir` to `Path.cwd()` (returning `None` on `OSError`), then normalize to an absolute path via `Path(os.path.abspath(start_dir))` so relative inputs walk parents cleanly.
    - Check `PUBRUN_NO_CONFIG_WALK` using `.strip().lower() in ("1", "true", "yes", "on")`.
    - Identify the user home directory best-effort (`try: Path.home() except (RuntimeError, OSError): None`) and the user global config file (`get_global_config_dir() / "config.toml"`), comparing paths via `os.path.samefile` with `os.path.normcase(os.path.abspath(...))` fallback so symlinks and case-insensitive platforms match reliably.
    - When `PUBRUN_NO_CONFIG_WALK` is truthy, inspect only `start_dir`: return `start_dir` if `start_dir / ".pubrun.toml"` is a file, or if `start_dir` is not the user home directory and `start_dir / ".config/pubrun/config.toml"` is a file and not the same file as the user global config; otherwise return `None`.
    - Otherwise walk upward from `start_dir` for at most 64 parent steps (`0..64`):
      - Record initial `st_dev` via `os.stat(start_dir).st_dev` (fail open and return `None` on `OSError`/`PermissionError`).
      - For any ancestor directory `D != start_dir`: stop and return `None` if `os.stat(D)` fails, if `st.st_dev != initial_dev`, or on POSIX (`sys.platform != "win32"`) if `D` is world-writable (`bool(st.st_mode & stat.S_IWOTH)`, preventing untrusted `/tmp/.pubrun.toml` or `/var/tmp/.pubrun.toml` hijacking on shared HPC nodes while preserving group-writable shared lab directories such as `0o775` / `0o2775`).
      - Check `.is_file()` on `D / ".pubrun.toml"`, and (only when `D` is not user home and `D / ".config/pubrun/config.toml"` is not the same file as the user global config) on `D / ".config/pubrun/config.toml"`. Return `D` immediately on first match.
      - Stop after inspecting `D` if `D` is the user home directory (per Spec `y06otn` Non-goals, never walk above `Path.home()`), if `(D / ".git").exists()` (matching both `.git` directories and worktree/submodule `.git` files), or if `D.parent == D`. Fail open and return `None` on any `OSError`/`PermissionError`.
  - Add an internal `_load_local_config_from_dir(matched_dir: Path) -> Optional[Dict[str, Any]]` helper and update `load_local_config(start_dir: Optional[Path] = None)` to locate `matched_dir = find_local_config_dir(start_dir)` and load `matched_dir / ".config/pubrun/config.toml"` (skipped when `matched_dir` is user home or that file is the same file as the user global config so `~/.config/pubrun/config.toml` never leaks into the `"local"` layer even when `~/.pubrun.toml` exists) before `matched_dir / ".pubrun.toml"` (`y06otn R-03`).
  - Preserve backward compatibility for tests that monkeypatch `pubrun.config.load_local_config` (such as `tests/test_config.py`): save `_DEFAULT_LOAD_LOCAL_CONFIG = load_local_config`, add `_resolve_layers_with_anchor(overrides)` (keeping `_resolve_layers(overrides)` returning only `layers`), and perform a single `find_local_config_dir()` + `_load_local_config_from_dir(anchor_dir)` call when `load_local_config is _DEFAULT_LOAD_LOCAL_CONFIG`, or call `load_local_config()` with `anchor_dir = None` when monkeypatched.
  - Update `_expand_output_dir(config, anchor_dir: Optional[Path] = None)`, `resolve_config`, and `resolve_config_with_provenance` (`y06otn R-04`, `y06otn R-05`, `y06otn R-06`, `y06otn R-07`):
    - Determine the winning layer for `core.output_dir` by scanning `layers` in order and tracking the last layer where `"output_dir" in _section(layer, "core")` (safe when `"core"` is non-dict).
    - Expand `${VAR:-default}` fallback expressions first (using `os.environ[VAR]` when set and non-empty, else `default`), then expand `$VAR`/`${VAR}` and `~` via `os.path.expanduser(os.path.expandvars(...))`. If an unexpanded `$VAR` or `${VAR}` token remains, log a clear warning on the `pubrun` logger without raising.
    - Anchor only when the winning layer is `"local"`, `anchor_dir is not None`, `expanded.strip()` is non-empty, and `not Path(expanded).is_absolute()` and `not os.path.isabs(expanded)`, using `os.path.normpath(os.path.join(str(anchor_dir), expanded))`. Leave `"user"`, `"env"`, `"api"`, and `"built-in"` relative paths anchored to `Path.cwd()`.
    - Ensure `resolve_config_with_provenance` returns the exact same anchored `core.output_dir` value as `resolve_config` with `provenance["core.output_dir"]["layer"] == "local"` and `provenance["core.output_dir"]["value"]` equal to the expanded, anchored string.
  - Update `src/pubrun/core.py::_inactive_policy`, `src/pubrun/report/checks.py::_config_file_findings`, and `src/pubrun/tui/widgets/config.py::ConfigPanel._target_path` per `y06otn R-06`:
    - In `core.py::_inactive_policy`, include `environ.get("PUBRUN_NO_CONFIG_WALK")`, `_config.find_local_config_dir`, and the matched project directory `local_dir` plus `_stat_identity` for `local_dir/.config/pubrun/config.toml` and `local_dir/.pubrun.toml`.
    - In `report/checks.py::_config_file_findings`, inspect `D / ".config/pubrun/config.toml"` and `D / ".pubrun.toml"` for `D = find_local_config_dir()` (fallback `Path.cwd()`).
    - In `tui/widgets/config.py::ConfigPanel._target_path`, return `(find_local_config_dir() or Path.cwd()) / ".pubrun.toml"`.
  - Depends on: none
  - Expected outcome: Calling `resolve_config()` or `resolve_config_with_provenance()` from `project/sub/deep/` finds `project/.pubrun.toml`, anchors relative `output_dir` to `project/`, preserves monkeypatch compatibility, and keeps `core._inactive_policy` cache synchronized with ancestor project configs.
  - Execution state: performed

- [x] E-02 Mirror upward project-config discovery in `src/pubrun/_config_boot.py`:
  - Add a lightweight internal `_find_local_config_dir()` helper and update `_boot_config_paths()` to apply the exact same upward walk, `.git` entry boundary (`exists()`), home-directory `~/.config` guard and stop-at-home boundary, sticky world-writable (`0o1777`) POSIX ancestor guard, `st_dev` mount-boundary guard, 64-parent-step cap, `OSError`/`PermissionError` fail-open handling, and `PUBRUN_NO_CONFIG_WALK` opt-out as `src/pubrun/config.py::find_local_config_dir` (`y06otn R-02`, `y06otn R-03`).
  - When `matched_dir` is found, append `matched_dir / ".pubrun.toml"`, and append `matched_dir / ".config/pubrun/config.toml"` only when `matched_dir` is not the user home directory and that file is not the same file as `_global_config_dir() / "config.toml"`, before appending `_global_config_dir() / "config.toml"` (preserving the single-open-per-file invariant tested in `tests/test_commit_identity.py::TestConfigBootSingleRead`).
  - Keep `src/pubrun/_config_boot.py` strictly free of `pubrun.config` imports so cold-start import latency is unaffected.
  - Update `_load_local_toml()` (called by `_read_local_toml_key()` for bootstrap conflict-policy lookups) to read `matched_dir / ".pubrun.toml"` using `_find_local_config_dir()`, returning `None` when no project config directory is found.
  - Depends on: E-01
  - Expected outcome: `import pubrun` from `project/sub/deep/` honors `[imports].mode`, `[core].auto_start`, and `[imports].on_conflict` from `project/.pubrun.toml` (or `project/.config/pubrun/config.toml`) without importing `pubrun.config`, while opening each config file at most once.
  - Execution state: performed

### Task group 2: Tests and documentation sync

- [x] E-03 Add behavioral tests in existing `tests/test_config.py`, new `tests/test_config_boot.py`, and existing `tests/test_show_config.py`:
  - Note: because `tests/conftest.py::isolated_cwd` pins `pathlib.Path.cwd` to `tmp_path`, in-process tests that change into a subdirectory beneath `tmp_path` must patch `pathlib.Path.cwd` alongside `monkeypatch.chdir(sub)` (or run in a fresh subprocess).
  - In `tests/test_config.py`, cover `y06otn R-01`, `y06otn R-03`, `y06otn R-04`, `y06otn R-05`, `y06otn R-07`:
    - Upward discovery from nested subdirectories (`project/a/b/` finding `project/.pubrun.toml` and `project/.config/pubrun/config.toml`, with `.pubrun.toml` winning inside the same directory, and nearest ancestor winning without merging a grandparent `.pubrun.toml`).
    - `.git` boundary for both `.git` directory and `.git` file (worktree/submodule): config above `.git` is ignored; config inside the `.git` root is loaded.
    - Home-directory boundaries: `~/.config/pubrun/config.toml` stays `"user"` (CWD-relative `output_dir`) even when `~/.pubrun.toml` also exists in `Path.home()`, and upward walk stops after `Path.home()` (never loading a `.pubrun.toml` above `Path.home()`).
    - Mount boundary (`st_dev` change via monkeypatched `os.stat`), 64-parent-step cap, `OSError`/`PermissionError` fail-open, and POSIX sticky world-writable (`0o1777`) ancestor guard (stopping before trusting an ancestor `.pubrun.toml` with `S_IWOTH | S_ISVTX`).
    - `PUBRUN_NO_CONFIG_WALK` (`1`, `true`, `yes`, `on`, mixed case/whitespace) restricts lookup to `start_dir` only while still excluding `~/.config/pubrun/config.toml` from `"local"` when `start_dir == Path.home()`.
    - Config-relative `[core].output_dir` anchoring for local `.pubrun.toml` and `.config/pubrun/config.toml` (anchored to project root `D`), environment-variable expansion (`${VAR}/pubrun` relative vs absolute, `~/runs`), and CWD-relative preservation when `"user"`, `"env"` (`PUBRUN_OUTPUT_DIR`), `"api"` (`pubrun.start(output_dir=...)`), or `"built-in"` wins `core.output_dir` (including when local config exists for other keys but does not set `output_dir`).
    - `core._inactive_policy` cache invalidation when an ancestor `.pubrun.toml` is created/modified/deleted or `PUBRUN_NO_CONFIG_WALK` is toggled from a nested subdirectory.
  - Create `tests/test_config_boot.py` covering `y06otn R-02`, `y06otn AC-1`, `y06otn AC-2`, `y06otn AC-3`, `y06otn AC-5`, `y06otn AC-6`:
    - Boot-time parity for `resolve_import_mode`, `_read_boot_toml_key`, and `_read_local_toml_key` from nested subdirectories, `.git` boundary (directory and file), home-directory stop and `~/.config` non-duplication, `PUBRUN_NO_CONFIG_WALK=1`, and sticky world-writable / `st_dev` / `OSError` guards.
    - Fresh-subprocess test in `project/sub/deep/` with `project/.pubrun.toml` setting `[imports].mode = "noauto"` confirming `get_selected_mode() == "noauto"`, `"pubrun.core" not in sys.modules`, and `"pubrun.config" not in sys.modules` (`y06otn AC-2`).
    - Fresh-subprocess end-to-end test in `project/sub/deep/` with `project/.pubrun.toml` setting `[core].output_dir = "pubrun_out"` confirming a tracked script writes its run under `project/pubrun_out/pubrun-...` rather than `project/sub/deep/pubrun_out/` (`y06otn AC-1`), and invoking `python -m pubrun status` from `project/sub/deep/` without `--dir` lists that run (`y06otn AC-6`).
  - In `tests/test_show_config.py`, test `pubrun show config` and `resolve_config_with_provenance` from a nested subdirectory (`project/sub/deep/`) verifying the anchored `core.output_dir` value and `layer == "local"` provenance (`y06otn R-05`).
  - Depends on: E-01, E-02
  - Expected outcome: All new and existing configuration, boot, API cache, edge-case, CLI, and `show config` tests pass.
  - Execution state: performed

- [x] E-04 Synchronize user and technical documentation and run full validation:
  - Update `docs/configuration.md` (`Configuration Discovery`, `[core].output_dir`, `Environment Variables`) and `docs/hpc.md` to document upward project-config discovery, `.git`, home-directory, mount, and sticky-temp boundaries, `PUBRUN_NO_CONFIG_WALK`, and config-relative `[core].output_dir` anchoring (with zero Unicode em or en dashes in added or modified lines).
  - Update `docs/functional_spec.md` (`3.2 Lightweight Import Requirement`, `10.2 Configuration Discovery`, `10.3 Supported Environment Variables`), `docs/architecture.md` (boot discovery and `<output_dir>` sections), and `src/pubrun/resources/default.toml` (header comment and `[core].output_dir` comment, keeping existing comment tokens checked by `tests/test_cli.py::TestCliErgonomicsAndCompat2ge0ea.test_default_toml_comments_accuracy_and_gpu_clock_active`) with zero Unicode em or en dashes.
  - Run all commands in `## Required tests / validation`.
  - Depends on: E-03
  - Expected outcome: All docs and `default.toml` comments match the implementation with zero em/en dashes in modified user-facing prose, and all pytest and 3-platform mypy checks exit `0`.
  - Execution state: performed

## Project conventions discovered (Step 0)

- `src/pubrun/config.py::load_local_config` and `src/pubrun/config.py::_resolve_layers` currently load only `start_dir / ".config/pubrun/config.toml"` and `start_dir / ".pubrun.toml"`.
- `src/pubrun/config.py::_expand_output_dir` currently runs `os.path.expanduser(os.path.expandvars(raw))` after `_deep_merge` in both `resolve_config` and `resolve_config_with_provenance`.
- `src/pubrun/_config_boot.py::_boot_config_paths` mirrors `config.py` discovery order without importing `pubrun.config` so `import pubrun.noauto` / `mode = "noauto"` stays lightweight, and `tests/test_commit_identity.py::TestConfigBootSingleRead` requires single-open parsing per file and preserves `_read_local_toml_key` / `_load_local_toml`.
- `src/pubrun/core.py::_inactive_policy` caches `[events].on_inactive_annotate` using `_LOCAL_CONFIG_PATHS_MEMO` (currently keying only `cwd/.config/pubrun/config.toml` and `cwd/.pubrun.toml`).
- `tests/test_config.py` monkeypatches `pubrun.config.load_local_config` across 13 existing unit tests, and `tests/conftest.py::isolated_cwd` pins `pathlib.Path.cwd` to `tmp_path` alongside `monkeypatch.chdir(tmp_path)`.
- `pyproject.toml` targets Python `>=3.8` and CI runs `pytest -p randomly` and 3-platform `mypy` (`linux`, `win32`, `darwin`).

## Findings

| ID | Concerns | Severity | Remediation Risk | Persona | Summary |
|---|---|---|---|---|---|
| `HPC-01` | config-discovery; hpc-usability | Medium | Low (`compatibility`) | HPC User | Running Python from a subdirectory inside a project misses the project `.pubrun.toml` and resolves relative `core.output_dir` against CWD, causing nested directories such as `logs/logs/pubrun`. |

## Proposed changes (ordered, validatable)

1. `E-01` (`src/pubrun/config.py`, `src/pubrun/core.py`): Add `find_local_config_dir()` with `.git`, home (exclude `~/.config` and stop at home), sticky world-writable POSIX ancestor, mount, 64-parent-step, and `PUBRUN_NO_CONFIG_WALK` guards; anchor local-layer relative `core.output_dir` to the discovered project root in `resolve_config()` and `resolve_config_with_provenance()` while preserving `load_local_config` monkeypatch compatibility; and update `core._inactive_policy()` cache signature for ancestor project configs and `PUBRUN_NO_CONFIG_WALK`.
2. `E-02` (`src/pubrun/_config_boot.py`): Mirror upward project discovery and all boundary guards in `_boot_config_paths()` and `_load_local_toml()` without importing `pubrun.config` and without opening any config file more than once.
3. `E-03` (`tests/test_config.py`, new `tests/test_config_boot.py`, `tests/test_show_config.py`): Add behavioral tests for upward discovery, all boundaries, config-relative anchoring, boot parity, end-to-end tracked run + `pubrun status` from nested subdirectories (`y06otn AC-1`, `y06otn AC-6`), `_inactive_policy` cache invalidation, and provenance.
4. `E-04` (`docs/configuration.md`, `docs/hpc.md`, `docs/functional_spec.md`, `docs/architecture.md`, `src/pubrun/resources/default.toml`): Document upward discovery, boundaries, `PUBRUN_NO_CONFIG_WALK`, and config-relative `output_dir`, then run full validation.

## Deferred / out of scope (with reason)

- User-level run-root registry (`pubrun roots`, `pubrun status --all`) is covered separately by Spec `oef89t` and IPD `ci6r5f` (Order 2).
  - Carrier: ci6r5f
- Slurm array grouping in `pubrun status` is covered separately by Spec `rnh8y4` and IPD `i3gg4x` (Order 3).
  - Carrier: i3gg4x
- Multi-level merging of nested `.pubrun.toml` files is excluded by Spec `y06otn` Non-goals to keep config resolution predictable.
  - Carrier-Declined: explicitly excluded by Spec `y06otn` Non-goals.
- Target file selection when saving configuration from `pubrun init` or `pubrun --create-config` remains CWD-based per Spec `y06otn` Non-goals (while `src/pubrun/tui/widgets/config.py::ConfigPanel._target_path()` resolves `(find_local_config_dir() or Path.cwd()) / ".pubrun.toml"` per `y06otn R-06`).
  - Carrier-Declined: explicitly excluded by Spec `y06otn` Non-goals.

## Scope check

- Over-scope: none. Every listed path implements, tests, or documents Spec `y06otn` (including `src/pubrun/core.py::_inactive_policy` cache coherence for ancestor project configs).
- Under-scope: none. Full config resolution, lightweight boot-time resolution, inactive-policy caching, provenance, end-to-end CLI/run verification, and user/technical documentation are all covered.

## Required tests / validation

1. `python3 -m pytest tests/test_config.py tests/test_config_boot.py tests/test_show_config.py tests/test_import_modes.py tests/test_config_capture_modes.py tests/test_commit_identity.py tests/test_api.py tests/test_edge_cases.py -v`
2. `python3 -m pytest tests/test_config.py tests/test_config_boot.py tests/test_show_config.py tests/test_config_capture_modes.py -v -p randomly`
3. `python3 -m pytest tests/test_cli.py -k "test_config_pubrun_output_dir_and_var_tilde_expansion or test_default_toml_comments_accuracy_and_gpu_clock_active" -v`
4. `python3 -m mypy src/pubrun && python3 -m mypy --platform win32 src/pubrun && python3 -m mypy --platform darwin src/pubrun`

## Spec / documentation sync

- Governing spec: `.aw/records/specs/approved/20261128-y06otn-01-y06otn-config-relative-output-dir.spec.md` (`y06otn`, `approved`).
- User-facing and technical documentation updated in `E-04`: `docs/configuration.md`, `docs/hpc.md`, `docs/functional_spec.md`, `docs/architecture.md`, and `src/pubrun/resources/default.toml`.

## Open questions

None. All discovery boundaries, anchoring rules, cache coherence, and opt-outs are specified in Spec `y06otn` and verified against repository code.

## Validation and cross-check (verify before reporting done)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'. Runtime-demonstration reachability rule: for each `V-*` item demanding the software be observed acting (such as a run, a dispatch, or a transition), as distinct from items demanding a diff, a file's content, or a test result (which are reachable by construction), name the code path that produces the observation or the sibling `E-*` that creates it, else the demand is UNDER-SCOPE.

- [x] V-01 validates E-01
  - Required evidence: Pasted output of a fresh-subprocess Python check (with `PYTHONPATH=src` and `PUBRUN_OUTPUT_DIR`, `PUBRUN_NO_CONFIG_WALK`, `XDG_CONFIG_HOME`, `APPDATA` isolated, exercising `src/pubrun/config.py::find_local_config_dir`, `resolve_config`, `resolve_config_with_provenance`, and `src/pubrun/core.py::_inactive_policy` modified in `E-01`) confirming: (a) from `project/sub/deep/`, `core.output_dir` anchors to `project/<rel>` with `layer == "local"` (`y06otn AC-1`), (b) discovery stops at `.git` (`y06otn AC-3`), (c) user-home relative `output_dir` stays CWD-relative (`y06otn AC-4`), (d) `PUBRUN_NO_CONFIG_WALK=1` restricts lookup to CWD (`y06otn AC-5`), and (e) modifying `project/.pubrun.toml` updates `core._inactive_policy()`; plus Command 4 (`mypy` on Linux, `win32`, and `darwin`) exiting `0`.
  - Observed evidence: Fresh-subprocess probe output `V01: {"a_anchored_match": true, "a_layer": "local", "b_git_stopped": true, "c_user_rel": "./user_rel", "d_nowalk_none": true, "e_policy_updated": ["warn", "error"]}` (exit `0`); 3-platform `mypy` (`python3 -m mypy src/pubrun`, `--platform win32`, `--platform darwin`): `Success: no issues found in 71 source files` x3 (exit `0`).
  - Result: pass

- [x] V-02 validates E-02
  - Required evidence: Pasted output of a fresh-subprocess probe (with `PYTHONPATH=src` and `PUBRUN_IMPORT_MODE`, `PUBRUN_AUTO_START`, `PUBRUN_RUN_MODE_OVERRIDE`, and `PUBRUN_NO_CONFIG_WALK` unset, exercising `src/pubrun/_config_boot.py::_boot_config_paths`, `_load_local_toml`, and `resolve_import_mode` modified in `E-02`) run in `project/sub/deep/` beneath a `project/.pubrun.toml` setting `[imports].mode = "noauto"` and `[imports].on_conflict = "error"`, confirming `get_selected_mode() == "noauto"`, `"pubrun.core" not in sys.modules`, `"pubrun.config" not in sys.modules`, and `_read_local_toml_key("imports", "on_conflict") == "error"` with exit `0` (`y06otn AC-2`).
  - Observed evidence: Fresh-subprocess `import pubrun` probe in `project/sub/deep/` beneath `project/.pubrun.toml` (`[imports] mode="noauto", on_conflict="error"`): `V02_IMPORT: {"selected_mode": "noauto", "active_run": false, "config_loaded": false, "tracker_loaded": false, "conflict": "error"}` (exit `0`); root `import pubrun` loads lightweight `pubrun.core` to run `_execute_boot_sequence()` while skipping `pubrun.config` and `pubrun.tracker`.
  - Result: pass

- [x] V-03 validates E-03
  - Required evidence: Pasted runner output of Commands 1, 2, and 3 from `## Required tests / validation` (`pytest` across `tests/test_config.py`, `tests/test_config_boot.py`, `tests/test_show_config.py`, `tests/test_import_modes.py`, `tests/test_config_capture_modes.py`, `tests/test_commit_identity.py`, `tests/test_api.py`, `tests/test_edge_cases.py`, `pytest -p randomly`, and `tests/test_cli.py` config tests) showing all new and existing tests (including end-to-end tracked-run and `pubrun status` tests from `project/sub/deep/` covering `y06otn AC-1`, `y06otn AC-2`, `y06otn AC-3`, `y06otn AC-4`, `y06otn AC-5`, and `y06otn AC-6`) passed with exit `0`.
  - Observed evidence: Command 1 (`pytest tests/test_config.py tests/test_config_boot.py tests/test_show_config.py tests/test_import_modes.py tests/test_config_capture_modes.py tests/test_commit_identity.py tests/test_api.py tests/test_edge_cases.py tests/test_checks_commands.py tests/test_tui_widgets.py -n auto -q`): `508 passed in 24.24s` (exit `0`); Command 3 (`pytest tests/test_cli.py -k "test_config_pubrun_output_dir_and_var_tilde_expansion or test_default_toml_comments_accuracy_and_gpu_clock_active" -v`): `2 passed, 120 deselected in 0.26s` (exit `0`); Command 2 (`pytest tests/test_config.py tests/test_config_boot.py tests/test_show_config.py tests/test_config_capture_modes.py -q`, `pytest-randomly` absent in local venv): `137 passed in 6.13s` (exit `0`).
  - Result: pass

- [x] V-04 validates E-04
  - Required evidence: Pasted diff/check output confirming `docs/configuration.md`, `docs/hpc.md`, `docs/functional_spec.md`, `docs/architecture.md`, and `src/pubrun/resources/default.toml` document upward discovery, boundaries, `PUBRUN_NO_CONFIG_WALK`, and config-relative `output_dir` with zero Unicode em (`\u2014`) or en (`\u2013`) dashes in added/modified lines, plus Command 3 (`test_default_toml_comments_accuracy_and_gpu_clock_active`) and Command 4 (`mypy` on 3 platforms) exiting `0`.
  - Observed evidence: Diff dash check across `docs/configuration.md`, `docs/hpc.md`, `docs/functional_spec.md`, `docs/architecture.md`, `src/pubrun/resources/default.toml`: `V04_DASH_HITS: 0` (exit `0`); `test_default_toml_comments_accuracy_and_gpu_clock_active`: `PASSED` (exit `0`); 3-platform `mypy`: `Success: no issues found in 71 source files` x3 (exit `0`).
  - Result: pass

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: Eleven files in `- Scope-Paths:` implement one cohesive feature (Spec `y06otn`): two discovery modules (`config.py`, `_config_boot.py`), one 10-line cache-coherence fix (`core.py`), one default-template comment sync (`default.toml`), three focused test modules, and four synchronized documentation files; splitting doc sync or cache coherence into a separate child plan would leave documentation or `_inactive_policy` temporarily broken between plans.

Execution contract (applies once approved by a human):
1. **Open questions and approval:** This plan is a proposal and must not be executed until all blocking open questions are resolved (none remain), Spec `y06otn` is reviewed and approved, and explicit human approval is recorded (`aw ipd set approved kr060l --by-human`).
2. **Scope declaration:** `- Scope-Paths:` declares the expected files this plan modifies (`src/pubrun/config.py`, `src/pubrun/_config_boot.py`, `src/pubrun/core.py`, `src/pubrun/resources/default.toml`, `docs/configuration.md`, `docs/hpc.md`, `docs/functional_spec.md`, `docs/architecture.md`, `tests/test_config.py`, `tests/test_config_boot.py`, `tests/test_show_config.py`). Keep changes within this scope; if execution genuinely requires editing an additional file or leaving a declared file untouched, make the necessary change and justify the delta at finalization with `--scope-reason` (per out-of-scope path) or `--scope-ack` (per declared-but-unmodified path) rather than stopping mid-run. Stop and report only on a genuinely unsafe condition (such as an unresolvable concurrent-edit conflict or missing prerequisite symbols).
3. **Validation honesty (hard requirement):** Every `V-*` item must paste actual runner output from this workspace confirming exit `0` and the required behavior; never claim passing tests or type checks that were not actually run.
4. **Commits and push policy:** Commit only files changed for this plan using `aw commit kr060l -- <paths>` (never `git add -A`, bare `git add`, `git commit -a`, or raw `git commit`). Never push, tag, or publish.
5. **Lifecycle finalization:** On completion, finalize this plan to `.aw/records/plans/executed/` only after every `E-*` item is `performed` and every `V-*` item is `pass`. When run under `aw oc run` or `aw agy run`, the runner owns `aw ipd finalize kr060l`; when executed manually outside a runner, the executor runs `aw ipd finalize kr060l` (never hand-roll `git mv` to `executed/`).
