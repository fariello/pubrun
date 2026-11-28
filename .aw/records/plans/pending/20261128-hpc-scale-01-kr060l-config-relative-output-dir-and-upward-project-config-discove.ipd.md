# IPD: Config-relative output_dir and upward project config discovery

- Date: 2026-11-28
- Kind: child
- Concern: On High-Performance Computing (HPC) clusters and in multi-stage repositories, scripts often change the Current Working Directory (CWD) into a subdirectory before starting Python. Because `src/pubrun/config.py::load_local_config` and `src/pubrun/_config_boot.py::_boot_config_paths` inspect only `Path.cwd()` and `src/pubrun/config.py::_expand_output_dir` leaves relative paths unanchored, `pubrun` misses ancestor `.pubrun.toml` files and scatters or nests relative `output_dir` directories.
- Scope: Implement Spec `y06otn` (`.aw/records/specs/to-review/20261128-y06otn-01-y06otn-config-relative-output-dir.spec.md`): add bounded upward project-config discovery with `.git`, home, and mount boundaries and `PUBRUN_NO_CONFIG_WALK` opt-out in `src/pubrun/config.py` and `src/pubrun/_config_boot.py`, anchor relative `[core].output_dir` values declared in the local project layer to the matched project root directory, add unit tests, and update configuration and HPC documentation.
- Scope-Paths: src/pubrun/config.py, src/pubrun/_config_boot.py, docs/configuration.md, docs/hpc.md, tests/test_config.py, tests/test_config_boot.py, tests/test_show_config.py
- Item-Dependencies: none
- Status: to-review
- Short-Description: Resolve relative core.output_dir against its defining config file and discover nearest ancestor project config
- Work-Kind: feature
- Priority: medium
- Set: hpc-scale
- Order: 1
- Highest E allocated: 04
- Author: Antigravity
- Id: kr060l

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md` (`.agents/workflows/technical-writing/technical-writing.md` in a legacy-layout install), including requirement 12 (diagrams).

## Workflow history

- 2026-11-28 to-review (aw set): Authored review-ready HPC feature IPDs for Set hpc-scale
- 2026-11-28 draft (Antigravity): created.

## Goal

Ensure that running Python or `pubrun` CLI commands from any subdirectory inside a project discovers the nearest ancestor `.pubrun.toml` (or `.config/pubrun/config.toml`) consistently at both boot time and full config resolution, and resolves relative `[core].output_dir` paths declared in that project config against the project root directory rather than `Path.cwd()`.

### Discovery and anchoring flow

```mermaid
flowchart TD
    START["find_local_config_dir(start_dir)"] --> OPT{"PUBRUN_NO_CONFIG_WALK truthy?"}
    OPT -->|"Yes"| SINGLE["Check start_dir only"]
    OPT -->|"No"| LOOP["Inspect directory D (up to 64 levels)"]
    LOOP --> MATCH{"D/.pubrun.toml or non-home D/.config/pubrun/config.toml exists?"}
    MATCH -->|"Yes"| FOUND["Return D as local anchor_dir"]
    MATCH -->|"No"| STOP{"D has .git, hits root, or crosses st_dev?"}
    STOP -->|"Yes"| NONE["Return None"]
    STOP -->|"No"| NEXT["D = D.parent"]
    NEXT --> LOOP
    SINGLE --> ANCHOR
    FOUND --> ANCHOR{"Winning core.output_dir from local layer and relative?"}
    NONE --> ANCHOR
    ANCHOR -->|"Yes"| JOIN["os.path.normpath(os.path.join(D, expanded))"]
    ANCHOR -->|"No"| KEEP["Keep expanded value relative to CWD"]
```

## Detailed Implementation Checklist (TODO)

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: write for a modest executor that cannot hold much in its head. Each E-item is one step (one concern, about one file, executable in one focused pass) and its V-item names each unit it covers with its own check; a plan stays at about 5 E-items and 8 work Scope-Paths, else split it into more child plans (guidance, `IPD-Z603`). Accepted execution states: blocked, failed, pending, performed; terminal gate demands 'performed'.

### Task group 1: Upward config discovery and config-relative anchoring

- [ ] E-01 Add upward project-config discovery and local-layer `core.output_dir` anchoring in `src/pubrun/config.py`:
  - Add `find_local_config_dir(start_dir: Optional[Path] = None) -> Optional[Path]` following Spec `y06otn` `R-01`:
    - Default `start_dir` to `Path.cwd()` (returning `None` on `OSError`).
    - When `PUBRUN_NO_CONFIG_WALK` is truthy (`1`/`true`/`yes`/`on`, case-insensitive), check only `start_dir`.
    - Otherwise walk upward up to 64 levels, stopping after checking any directory containing `.git`, stopping on filesystem root (`parent == current`), stopping on `st_dev` mount-boundary change, and failing open on `OSError`/`PermissionError`.
    - When inspecting `Path.home()`, check only `home / ".pubrun.toml"` so `~/.config/pubrun/config.toml` stays in the `"user"` layer.
  - Update `load_local_config(start_dir: Optional[Path] = None)` to use `find_local_config_dir(start_dir)` and preserve `.config/pubrun/config.toml` before `.pubrun.toml` precedence (`R-03`).
  - Update `_resolve_layers`, `_expand_output_dir`, `resolve_config`, and `resolve_config_with_provenance` so when the `"local"` layer supplies the winning non-empty `[core].output_dir` and the env/`~`-expanded value is relative (`not os.path.isabs(expanded)`), it is normalized relative to the matched project root `D` (`R-04`, `R-05`). Leave `"user"`, `"env"`, `"api"`, and `"built-in"` relative paths anchored to `Path.cwd()`.
  - Depends on: none
  - Expected outcome: Calling `resolve_config()` or `resolve_config_with_provenance()` from `project/sub/deep/` finds `project/.pubrun.toml` and anchors relative `output_dir` to `project/`.
  - Execution state: pending

- [ ] E-02 Mirror upward project-config discovery in `src/pubrun/_config_boot.py::_boot_config_paths`:
  - Update `_boot_config_paths()` to apply the exact same upward walk, `.git` boundary, home-directory `~/.config` guard, mount-boundary guard, 64-level cap, `OSError` fail-open handling, and `PUBRUN_NO_CONFIG_WALK` opt-out as `src/pubrun/config.py::find_local_config_dir` (`R-02`).
  - Keep `src/pubrun/_config_boot.py` strictly free of `pubrun.config` imports so cold-start import latency is unaffected.
  - Update `_load_local_toml()` if still called so it reads from the matched project directory consistently.
  - Depends on: E-01
  - Expected outcome: `import pubrun` from `project/sub/deep/` honors `[imports].mode`, `[core].auto_start`, and `[imports].on_conflict` from `project/.pubrun.toml` without importing `pubrun.config`.
  - Execution state: pending

### Task group 2: Tests and documentation sync

- [ ] E-03 Add behavioral tests in `tests/test_config.py`, `tests/test_config_boot.py`, and `tests/test_show_config.py`:
  - Test upward discovery from nested subdirectories (`project/a/b/` finding `project/.pubrun.toml` and `project/.config/pubrun/config.toml`, with `.pubrun.toml` winning inside the same directory).
  - Test `.git` root boundary (config above `.git` is ignored; config inside `.git` root is loaded).
  - Test home-directory boundary (`~/.config/pubrun/config.toml` is treated only as `"user"`, not `"local"`).
  - Test `PUBRUN_NO_CONFIG_WALK=1` restricts lookup to `Path.cwd()` only.
  - Test config-relative `core.output_dir` anchoring for local `.pubrun.toml` and `.config/pubrun/config.toml`, env-var expansion (`${VAR}/pubrun`), and CWD-relative preservation for user config, `PUBRUN_OUTPUT_DIR`, and `pubrun.start(output_dir=...)`.
  - Test boot-time parity in `tests/test_config_boot.py` (fresh subprocess in `project/sub/` honors `mode = "noauto"` in `project/.pubrun.toml` without loading `pubrun.core`) and provenance output in `tests/test_show_config.py`.
  - Depends on: E-01, E-02
  - Expected outcome: All new and existing configuration, boot, and `show config` tests pass.
  - Execution state: pending

- [ ] E-04 Update `docs/configuration.md` and `docs/hpc.md` and run full validation:
  - Document upward project config discovery, `.git`/home boundaries, `PUBRUN_NO_CONFIG_WALK`, and config-relative `[core].output_dir` anchoring in `docs/configuration.md` and `docs/hpc.md` (with zero Unicode em or en dashes).
  - Run all commands in `## Required tests / validation`.
  - Depends on: E-03
  - Expected outcome: Docs match implementation, zero em/en dashes in modified user-facing prose, and all pytest and 3-platform mypy checks exit `0`.
  - Execution state: pending

## Project conventions discovered (Step 0)

- `src/pubrun/config.py::load_local_config` and `src/pubrun/config.py::_resolve_layers` currently load only `start_dir / ".config/pubrun/config.toml"` and `start_dir / ".pubrun.toml"`.
- `src/pubrun/config.py::_expand_output_dir` currently runs `os.path.expanduser(os.path.expandvars(raw))` after `_deep_merge` in both `resolve_config` and `resolve_config_with_provenance`.
- `src/pubrun/_config_boot.py::_boot_config_paths` mirrors `config.py` discovery order without importing `pubrun.config` so `import pubrun.noauto` / `mode = "noauto"` stays lightweight.
- `pyproject.toml` targets Python `>=3.8` and CI runs `pytest -p randomly` and 3-platform `mypy` (`linux`, `win32`, `darwin`).

## Findings

| ID | Concerns | Severity | Remediation Risk | Persona | Summary |
|---|---|---|---|---|---|
| `HPC-01` | config-discovery; hpc-usability | Medium | Low (`compatibility`) | HPC User | Running Python from a subdirectory inside a project misses the project `.pubrun.toml` and resolves relative `core.output_dir` against CWD, causing nested directories such as `logs/logs/pubrun`. |

## Proposed changes (ordered, validatable)

1. `E-01` (`src/pubrun/config.py`): Add `find_local_config_dir()` with `.git`, home, mount, and `PUBRUN_NO_CONFIG_WALK` guards and anchor local-layer relative `core.output_dir` to the discovered project root in `resolve_config()` and `resolve_config_with_provenance()`.
2. `E-02` (`src/pubrun/_config_boot.py`): Mirror upward project discovery in `_boot_config_paths()` without importing `pubrun.config`.
3. `E-03` (`tests/test_config.py`, `tests/test_config_boot.py`, `tests/test_show_config.py`): Add behavioral tests for upward discovery, boundaries, anchoring, boot parity, and provenance.
4. `E-04` (`docs/configuration.md`, `docs/hpc.md`): Document upward discovery, `PUBRUN_NO_CONFIG_WALK`, and config-relative `output_dir`, then run full validation.

## Deferred / out of scope (with reason)

- User-level run-root registry (`pubrun roots`, `pubrun status --all`) is covered separately by Spec `oef89t` and IPD `ci6r5f` (Order 2).
- Slurm array grouping in `pubrun status` is covered separately by Spec `rnh8y4` and IPD `i3gg4x` (Order 3).
- Multi-level merging of nested `.pubrun.toml` files is excluded by Spec `y06otn` Non-goals to keep config resolution predictable.

## Scope check

- Over-scope: none. Every listed path implements or verifies Spec `y06otn`.
- Under-scope: none. Both full config resolution and lightweight boot-time resolution are covered, along with provenance, tests, and docs.

## Required tests / validation

1. `python3 -m pytest tests/test_config.py tests/test_config_boot.py tests/test_show_config.py tests/test_import_modes.py -v`
2. `python3 -m pytest tests/test_config.py tests/test_config_boot.py tests/test_show_config.py -v -p randomly`
3. `python3 -m mypy src/pubrun && python3 -m mypy --platform win32 src/pubrun && python3 -m mypy --platform darwin src/pubrun`

## Spec / documentation sync

- Governing spec: `.aw/records/specs/to-review/20261128-y06otn-01-y06otn-config-relative-output-dir.spec.md` (`y06otn`).
- User-facing docs updated in `E-04`: `docs/configuration.md`, `docs/hpc.md`.

## Open questions

None. All discovery boundaries, anchoring rules, and opt-outs are specified in Spec `y06otn`.

## Validation and cross-check (verify before reporting done)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'. Runtime-demonstration reachability rule: for each `V-*` item demanding the software be observed acting (such as a run, a dispatch, or a transition), as distinct from items demanding a diff, a file's content, or a test result (which are reachable by construction), name the code path that produces the observation or the sibling `E-*` that creates it, else the demand is UNDER-SCOPE.

- [ ] V-01 validates E-01
  - Required evidence: Pasted output of a Python check (exercising `src/pubrun/config.py::find_local_config_dir`, `resolve_config`, and `resolve_config_with_provenance` modified in `E-01`) from a nested subdirectory showing `core.output_dir` resolved relative to the ancestor `.pubrun.toml` root and stopping at `.git`, plus Command 3 (`mypy` on Linux, `win32`, and `darwin`) exiting `0`.
  - Observed evidence:
  - Result: pending

- [ ] V-02 validates E-02
  - Required evidence: Pasted output of a fresh-subprocess probe (exercising `src/pubrun/_config_boot.py::_boot_config_paths` and `resolve_import_mode` modified in `E-02`) run in a subdirectory beneath a `.pubrun.toml` setting `[imports].mode = "noauto"`, confirming `get_selected_mode() == "noauto"` and `"pubrun.config" not in sys.modules` with exit `0`.
  - Observed evidence:
  - Result: pending

- [ ] V-03 validates E-03
  - Required evidence: Pasted runner output of Commands 1 and 2 (`pytest` and `pytest -p randomly` across `tests/test_config.py`, `tests/test_config_boot.py`, `tests/test_show_config.py`, `tests/test_import_modes.py`) showing all tests passed with exit `0`.
  - Observed evidence:
  - Result: pending

- [ ] V-04 validates E-04
  - Required evidence: Pasted diff/check output confirming `docs/configuration.md` and `docs/hpc.md` document upward discovery, `PUBRUN_NO_CONFIG_WALK`, and config-relative `output_dir` with zero Unicode em/en dashes in added lines, and Command 3 (`mypy` on 3 platforms) exiting `0`.
  - Observed evidence:
  - Result: pending

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

Execution contract (applies once approved by a human):
1. All open questions are resolved; do not execute until `Status: approved` is recorded by the human.
2. **Scope fence:** Modify only the files listed in `Scope-Paths` (`src/pubrun/config.py`, `src/pubrun/_config_boot.py`, `docs/configuration.md`, `docs/hpc.md`, `tests/test_config.py`, `tests/test_config_boot.py`, `tests/test_show_config.py`). Do not expand scope; if additional files are needed, stop and report.
3. **Validation honesty:** Paste actual runner output for every `V-*` item; never claim tests or checks passed without running them.
4. **Commit hygiene:** Commit only files modified by this plan through `aw commit kr060l -- <paths>`; never use `git add -A`/`-a` and never push without explicit human instruction.
5. **Post-gate lifecycle move:** After all `E-*` items are `performed` and all `V-*` items are `pass`, run `aw ipd lint --phase pre-transition` and finalize via `aw ipd finalize` (or `git mv` to `.aw/records/plans/executed/`, `Status: executed`, and dated `## Workflow history` line).
