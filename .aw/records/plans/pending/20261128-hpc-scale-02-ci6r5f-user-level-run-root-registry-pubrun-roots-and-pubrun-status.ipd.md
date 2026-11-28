# IPD: User-level run-root registry, pubrun roots, and pubrun status --all

- Date: 2026-11-28
- Kind: child
- Concern: `pubrun status` scans only one output directory (`--dir`, `PUBRUN_OUTPUT_DIR`, configured `[core].output_dir`, or `./runs`). Users working across multiple repositories, `/scratch`, and `/project` on High-Performance Computing (HPC) clusters lose visibility into where their runs live, and a single shared `roots.json` file would suffer write contention under concurrent Slurm array jobs on Network File System (NFS) or Lustre.
- Scope: Implement Spec `oef89t` (`.aw/records/specs/to-review/20261128-oef89t-01-oef89t-run-root-registry.spec.md`): add a lock-free per-root marker registry in `src/pubrun/roots.py`, wire zero-contention auto-registration in `src/pubrun/tracker.py`, add `[registry]` configuration in `src/pubrun/resources/default.toml` and `src/pubrun/config.py`, add `pubrun roots` (`list`/`add`/`remove`/`prune`) and `pubrun status --all` (plus empty-local fallback) in `src/pubrun/status.py` and `src/pubrun/__main__.py`, add behavioral tests in `tests/test_roots.py`, and update user docs.
- Scope-Paths: src/pubrun/roots.py, src/pubrun/config.py, src/pubrun/resources/default.toml, src/pubrun/tracker.py, src/pubrun/status.py, src/pubrun/__main__.py, tests/test_roots.py, docs/cli.md, docs/configuration.md
- Item-Dependencies: executed:kr060l
- Status: to-review
- Short-Description: Add lock-free per-root XDG state registry, pubrun roots subcommand, and pubrun status --all cross-root discovery
- Work-Kind: feature
- Priority: high
- Set: hpc-scale
- Order: 2
- Highest E allocated: 05
- Author: Antigravity
- Id: ci6r5f

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md` (`.agents/workflows/technical-writing/technical-writing.md` in a legacy-layout install), including requirement 12 (diagrams).

## Workflow history

- 2026-11-28 to-review (aw set): Authored review-ready HPC feature IPDs for Set hpc-scale
- 2026-11-28 draft (Antigravity): created.

## Goal

Give users a lock-free, NFS-safe registry of every `pubrun` output directory they have used under the XDG Base Directory Specification (XDG) state directory, expose `pubrun roots` (`list`, `add`, `remove`, `prune`) to manage those roots safely, and add `pubrun status --all` plus configurable empty-local fallback for cross-root run discovery.

### Registry and cross-root discovery flow

```mermaid
flowchart TD
    RUN["Run.__init__() creates run_dir"] --> REG["roots.register_root(output_base_dir, source='auto')"]
    REG --> GUARD{"Enabled and non-temp path?"}
    GUARD -->|"No"| SKIP["No-op"]
    GUARD -->|"Yes"| STAT{"state_dir/roots/<sha256[:16]>.json exists?"}
    STAT -->|"Yes"| SKIP
    STAT -->|"No"| ATOMIC["Write unique temp file + os.replace()"]
    CLI["pubrun status --all / empty-local fallback"] --> LOAD["roots.list_roots() reads valid marker files"]
    LOAD --> SCAN["Scan existing roots via status.scan_runs()"]
    SCAN --> RENDER["Render grouped per-root tables + missing-root warning footer"]
```

## Detailed Implementation Checklist (TODO)

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: write for a modest executor that cannot hold much in its head. Each E-item is one step (one concern, about one file, executable in one focused pass) and its V-item names each unit it covers with its own check; a plan stays at about 5 E-items and 8 work Scope-Paths, else split it into more child plans (guidance, `IPD-Z603`). Accepted execution states: blocked, failed, pending, performed; terminal gate demands 'performed'.

### Task group 1: Registry store and startup auto-registration

- [ ] E-01 Create stdlib-only `src/pubrun/roots.py` implementing the lock-free per-root marker store (Spec `oef89t` `R-01`, `R-02`, `R-06`):
  - Implement `get_registry_dir(config: Optional[Dict[str, Any]] = None) -> Path` resolving `PUBRUN_STATE_DIR` > `[registry].state_dir` > `$XDG_STATE_HOME/pubrun/roots` (POSIX default `~/.local/state/pubrun/roots`; Windows `%LOCALAPPDATA%\pubrun\roots` fallback `~/.local/state/pubrun/roots`).
  - Implement `is_ephemeral_root(path: Path) -> bool` returning `True` when `PYTEST_CURRENT_TEST` is set or canonical `path` resides under `tempfile.gettempdir()`, `$TMPDIR`, `/tmp`, `/var/tmp`, or contains a `pytest-` path segment.
  - Implement `register_root(root_path: Union[str, Path], *, source: str = "auto", config: Optional[Dict[str, Any]] = None) -> bool`:
    - Canonicalize via `os.path.realpath`, skip if `source == "auto"` and (`is_ephemeral_root` or `[registry].enabled` is false or `PUBRUN_REGISTER_ROOT` is falsy).
    - Compute marker path `reg_dir / f"{sha256(canonical_utf8)[:16]}.json"`.
    - Return `False` with zero writes if `source == "auto"` and `marker_path.exists()`.
    - Otherwise write strict JSON (`version: 1`, `path`, `registered_at_utc`, `source`, `hostname`) to a unique temp file in `reg_dir` and swap with `os.replace()`. Catch all exceptions when `source == "auto"` so registration is strictly best-effort.
  - Implement `list_roots(...)`, `remove_root(...)`, and `prune_missing_roots(..., dry_run: bool = False)` ignoring symlinks, malformed JSON, and non-absolute paths, and confining unlinks strictly to regular `.json` marker files inside `reg_dir`.
  - Depends on: none
  - Expected outcome: `src/pubrun/roots.py` manages markers atomically with zero third-party or heavy `pubrun` imports.
  - Execution state: pending

- [ ] E-02 Add `[registry]` configuration keys and wire best-effort auto-registration on `Run` startup:
  - Add `[registry]` (`enabled = true`, `fallback_on_empty = true`, `state_dir = ""`) to `src/pubrun/resources/default.toml` and wire `PUBRUN_REGISTER_ROOT` and `PUBRUN_STATE_DIR` in `src/pubrun/config.py::_resolve_layers`.
  - In `src/pubrun/tracker.py::Run.__init__`, after `self.run_dir` creation succeeds (outside Ghost Mode), call `pubrun.roots.register_root(self.output_base_dir, source="auto", config=self.config)` inside a `try/except Exception` guard (logging at `DEBUG` only, never triggering Ghost Mode).
  - Depends on: E-01
  - Expected outcome: Normal tracked runs register their canonical output root once with zero writes on subsequent runs; Ghost Mode and pytest/temp runs create zero markers.
  - Execution state: pending

### Task group 2: CLI `pubrun roots` and `pubrun status --all`

- [ ] E-03 Implement cross-root rendering helpers in `src/pubrun/status.py`:
  - Add `render_multi_root_short_list(root_runs: List[Tuple[Path, List[RunInfo]]], missing_roots: List[Path], *, fallback_notice: Optional[str] = None) -> str` rendering styled per-root headers (`Root: <path> (<N> runs)`), compact tables per root using existing right-aligned/colored/icon formatting, a combined summary footer, and a missing-root hint suggesting `pubrun roots prune`.
  - Add `render_roots_table(entries: List[Dict[str, Any]]) -> str` displaying canonical path, status (`ok`, `empty`, `missing`), right-aligned run count, latest activity timestamp, and source (`auto`/`manual`) using `use_color` and `use_icons`.
  - Depends on: E-01
  - Expected outcome: Multi-root status tables and `pubrun roots` tables respect global `--color`/`--no-color`, `PUBRUN_ICONS`, and `[display].elapsed_format` with zero `DIM` escapes.
  - Execution state: pending

- [ ] E-04 Wire `pubrun roots` subcommand and `pubrun status --all` / empty-local fallback in `src/pubrun/__main__.py`:
  - Add `roots` subparser with sub-actions `list` (default when omitted), `add <PATH>`, `remove <PATH>`, and `prune [--dry-run] [--yes]`, plus `--json` on `list`. Enforce interactive TTY confirmation (or `--yes`) on `prune` unless `--dry-run` is set.
  - Add `--all` to `status_parser` and update `_run_status`:
    - Reject `--all` combined with `--dir` (exit `2`).
    - Under `--all`, scan all existing registered roots (plus local output dir if present), apply standard run filters, and render grouped output (or strict JSON with `roots` and per-run `"root"` under `--json`).
    - When neither `run_id`, `--dir`, `PUBRUN_OUTPUT_DIR`, nor `--all` is provided, local output dir has zero runs, `[registry].fallback_on_empty` is `true`, and existing registered roots have runs, display the cross-root listing with an informational notice.
  - Depends on: E-02, E-03
  - Expected outcome: `pubrun roots [list|add|remove|prune]` and `pubrun status --all` work end-to-end in both human and `--json` modes.
  - Execution state: pending

### Task group 3: Behavioral tests and documentation sync

- [ ] E-05 Add behavioral tests in `tests/test_roots.py`, update `docs/cli.md` and `docs/configuration.md`, and run validation:
  - Test marker creation, zero-rewrite idempotency (second run does not change marker `mtime`), temp/`PYTEST_CURRENT_TEST` auto-skip, `PUBRUN_REGISTER_ROOT=0` opt-out, manual `pubrun roots add`/`remove`, missing-root detection + `pubrun roots prune --dry-run` and `--yes` (never deleting run dirs), symlink/corrupt-JSON resilience, `pubrun status --all` (human + `--json`), `--all --dir` exit `2`, and empty-local fallback on/off.
  - Document `pubrun roots`, `pubrun status --all`, `[registry]`, `PUBRUN_REGISTER_ROOT`, and `PUBRUN_STATE_DIR` in `docs/cli.md` and `docs/configuration.md` with zero Unicode em or en dashes.
  - Run all commands in `## Required tests / validation`.
  - Depends on: E-04
  - Expected outcome: All new and existing tests and 3-platform `mypy` pass with exit `0`.
  - Execution state: pending

## Project conventions discovered (Step 0)

- `src/pubrun/config.py::get_global_config_dir` already resolves XDG/Windows user directories while treating empty env vars as unset.
- `src/pubrun/tracker.py::Run.__init__` creates `self.run_dir` under `self.output_base_dir` and transitions cleanly to Ghost Mode on write failure.
- `src/pubrun/__main__.py` registers all primary commands dynamically from `subparsers.choices` and uses `_dump_strict_json` (`allow_nan=False`) for every `--json` CLI command.
- `src/pubrun/report/output.py::use_color` and `use_icons` centralize TTY styling with zero `DIM` escapes.

## Findings

| ID | Concerns | Severity | Remediation Risk | Persona | Summary |
|---|---|---|---|---|---|
| `HPC-02` | discoverability; hpc-concurrency | High | Low (`additive`) | HPC User | Users running jobs across multiple repos and `/scratch` workspaces have no cross-root index; per-root atomic marker files avoid NFS write contention under 500-task Slurm arrays. |

## Proposed changes (ordered, validatable)

1. `E-01` (`src/pubrun/roots.py`): Implement lock-free per-root marker store with XDG/Windows state directory resolution, temp/pytest exclusion, and symlink-safe pruning.
2. `E-02` (`src/pubrun/resources/default.toml`, `src/pubrun/config.py`, `src/pubrun/tracker.py`): Add `[registry]` settings/env vars and best-effort startup auto-registration.
3. `E-03` (`src/pubrun/status.py`): Add multi-root status table and `pubrun roots` table renderers.
4. `E-04` (`src/pubrun/__main__.py`): Wire `pubrun roots` subcommand, `pubrun status --all`, and empty-local fallback.
5. `E-05` (`tests/test_roots.py`, `docs/cli.md`, `docs/configuration.md`): Add full behavioral tests, sync docs, and run validation.

## Deferred / out of scope (with reason)

- Deleting actual run directories from `pubrun roots` (non-goal in Spec `oef89t`; `pubrun clean` remains the sole run-deletion command).
- Cross-root run selection by global recency index in `pubrun show <N>` (kept single-root to avoid ambiguous recency indices across projects; users pass `--dir` or the run directory path).

## Scope check

- Over-scope: none. Every listed file directly implements, tests, or documents Spec `oef89t`.
- Under-scope: none. Storage, startup registration, CLI curation, cross-root status, JSON output, and docs are all included.

## Required tests / validation

1. `python3 -m pytest tests/test_roots.py tests/test_status.py tests/test_cli_seams.py tests/test_config.py tests/test_show_config.py -m "not slow" -v`
2. `python3 -m pytest tests/test_roots.py tests/test_cli_seams.py -v -p randomly`
3. `python3 -m mypy src/pubrun && python3 -m mypy --platform win32 src/pubrun && python3 -m mypy --platform darwin src/pubrun`

## Spec / documentation sync

- Governing spec: `.aw/records/specs/to-review/20261128-oef89t-01-oef89t-run-root-registry.spec.md` (`oef89t`).
- User-facing docs updated in `E-05`: `docs/cli.md`, `docs/configuration.md`.

## Open questions

None. All storage layout, NFS contention guards, CLI flags, and safety constraints are resolved in Spec `oef89t`.

## Validation and cross-check (verify before reporting done)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'. Runtime-demonstration reachability rule: for each `V-*` item demanding the software be observed acting (such as a run, a dispatch, or a transition), as distinct from items demanding a diff, a file's content, or a test result (which are reachable by construction), name the code path that produces the observation or the sibling `E-*` that creates it, else the demand is UNDER-SCOPE.

- [ ] V-01 validates E-01
  - Required evidence: Pasted output of a Python check exercising `src/pubrun/roots.py::register_root`, `list_roots`, `remove_root`, and `prune_missing_roots` (created in `E-01`) into an isolated `PUBRUN_STATE_DIR`, demonstrating per-root `<sha256[:16]>.json` markers, zero `mtime` change on repeat registration, temp-path skip, and symlink-safe prune.
  - Observed evidence:
  - Result: pending

- [ ] V-02 validates E-02
  - Required evidence: Pasted output of running two fresh Python subprocesses (with `PUBRUN_STATE_DIR` set and `PYTEST_CURRENT_TEST` unset, exercising `src/pubrun/tracker.py::Run.__init__` updated in `E-02`) into a non-temp directory, confirming 1 marker created on the first run and unchanged `mtime` on the second run, plus `pubrun show config` displaying `[registry]` provenance.
  - Observed evidence:
  - Result: pending

- [ ] V-03 validates E-03
  - Required evidence: Pasted output of rendering both `src/pubrun/status.py::render_multi_root_short_list` and `render_roots_table` (added in `E-03`) with `--color` and `--no-color`, confirming grouped headers, missing-root warning, right-aligned counts, and zero `\033[2m` escapes.
  - Observed evidence:
  - Result: pending

- [ ] V-04 validates E-04
  - Required evidence: Pasted CLI output of `pubrun roots list --json`, `pubrun roots add`, `pubrun roots prune --dry-run`, `pubrun roots prune --yes`, `pubrun status --all`, `pubrun status --all --json`, and `pubrun status --all --dir /tmp` (exiting `2`) exercising `src/pubrun/__main__.py` updated in `E-04`.
  - Observed evidence:
  - Result: pending

- [ ] V-05 validates E-05
  - Required evidence: Pasted runner output of Commands 1, 2, and 3 (`pytest`, `pytest -p randomly`, and 3-platform `mypy`) exiting `0`, plus diff check confirming zero Unicode em/en dashes in added lines of `docs/cli.md` and `docs/configuration.md`.
  - Observed evidence:
  - Result: pending

## Approval and execution gate

- Size assessment: exception
- Cohesion rationale: The 9 Scope-Paths implement one tightly coupled user-visible feature (registry store, startup hook, config defaults, status renderer, CLI subcommand, tests, and docs) with 5 focused E-items; splitting across child plans would separate the registry writer from its only CLI consumer.

Execution contract (applies once approved by a human):
1. All open questions are resolved; do not execute until `Status: approved` is recorded by the human.
2. **Scope fence:** Modify only the files listed in `Scope-Paths`. Do not expand scope; if additional files are needed, stop and report.
3. **Validation honesty:** Paste actual runner output for every `V-*` item; never claim tests or checks passed without running them.
4. **Commit hygiene:** Commit only files modified by this plan through `aw commit ci6r5f -- <paths>`; never use `git add -A`/`-a` and never push without explicit human instruction.
5. **Post-gate lifecycle move:** After all `E-*` items are `performed` and all `V-*` items are `pass`, run `aw ipd lint --phase pre-transition` and finalize via `aw ipd finalize` (or `git mv` to `.aw/records/plans/executed/`, `Status: executed`, and dated `## Workflow history` line).
