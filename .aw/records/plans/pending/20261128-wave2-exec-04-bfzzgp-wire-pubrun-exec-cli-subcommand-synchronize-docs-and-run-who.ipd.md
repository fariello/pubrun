# IPD: Wire pubrun exec CLI subcommand, synchronize docs, and run whole-Set verification

- Date: 2026-11-28
- Kind: child
- Concern: Orders 01 (`ue4o74`), 02 (`0838pf`), and 03 (`hnzvdb`) deliver the manifest schema, target Process Identifier (PID) process-tree `ResourceWatcher`, `PUBRUN_PARENT_RUN_ID` guard, `pubrun.exec_wrapper` runner engine, and downstream `status`/`show`/`inspect`/`methods` support, but no `pubrun exec` Command-Line Interface (CLI) subcommand, non-Python lock-file `rerun` handling, user documentation, or whole-Set end-to-end verification exists yet.
- Scope: Wire `pubrun exec` into `src/pubrun/__main__.py` (preserving `pubrun run` unchanged for Python import-mode override, protecting child flags after `exec` in `_preprocess_argv`, and fixing lock-only `pubrun rerun` reconstruction for `exec` runs), add end-to-end CLI tests in `tests/test_exec_cli.py`, synchronize `docs/cli.md`, `docs/architecture.md`, `docs/functional_spec.md`, `docs/manifest.md`, and `README.md`, and run the whole-Set test, coverage, three-platform `mypy`, packaging, and leak-sanitization suite for Set `wave2-exec`.
- Scope-Paths: src/pubrun/__main__.py, tests/test_exec_cli.py, docs/cli.md, docs/architecture.md, docs/functional_spec.md, docs/manifest.md, README.md
- Item-Dependencies: executed:ue4o74, executed:0838pf, executed:hnzvdb
- Status: to-review
- Short-Description: Wire pubrun exec into CLI preserving pubrun run, update docs, add end-to-end CLI tests, and verify whole Set wave2-exec
- Work-Kind: feature
- Priority: high
- From-Backlog: knwww5
- Set: wave2-exec
- Order: 4
- Highest E allocated: 04
- Author: Antigravity
- Id: bfzzgp

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md` (`.agents/workflows/technical-writing/technical-writing.md` in a legacy-layout install), including requirement 12 (diagrams).

## Workflow history

- 2026-11-28 to-review (aw set): Authored review-ready child plan for Set wave2-exec from backlog item knwww5
- 2026-11-28 draft (Antigravity): created.

## Goal

Expose the non-Python executable wrapper through the dedicated `pubrun exec` CLI subcommand while keeping `pubrun run` intact for Python import-mode overrides, document the workflow across user and technical documentation, and verify the complete `wave2-exec` Set end-to-end.

### CLI dispatch and preprocessing flow

```mermaid
flowchart TD
    ARGV["pubrun exec [OPTIONS] -- COMMAND [ARGS...]"] --> PRE["_preprocess_argv_with_color stops scanning at 'exec' (preserves child --color/--no-color)"]
    PRE --> PARSE["exec_parser parses pubrun exec flags and collects REMAINDER"]
    PARSE --> VALID{"COMMAND non-empty and --sample-interval valid?"}
    VALID -->|"No"| EXIT2["Print stderr error; exit 2"]
    VALID -->|"Yes"| LAZY["Lazy import pubrun.exec_wrapper.runner.run_exec (0838pf)"]
    LAZY --> EXEC["Execute command, capture manifest + tree RSS/CPU + files + signals"]
    EXEC --> CODE["sys.exit(return_code) (0, child code, 126, 127, or 128+sig)"]
```

## Detailed Implementation Checklist (TODO)

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: write for a modest executor that cannot hold much in its head. Each E-item is one step (one concern, about one file, executable in one focused pass) and its V-item names each unit it covers with its own check; a plan stays at about 5 E-items and 8 work Scope-Paths, else split it into more child plans (guidance, `IPD-Z603`). Accepted execution states: blocked, failed, pending, performed; terminal gate demands 'performed'.

### Task group 1: Wire `pubrun exec` CLI subcommand

- [ ] E-01 Register the `exec` subparser, `_run_exec(...)` handler, argv preprocessing guard, and lock-file `rerun` handling in `src/pubrun/__main__.py`:
  - Update `_preprocess_argv` and `_preprocess_argv_with_color` so `if arg in ("run", "exec"):` stops stripping `--color` / `--no-color` once the `exec` subcommand is reached (preventing `pubrun exec -- cargo test --color always` or `pubrun exec -- tool --no-color` from losing child flags).
  - Register `exec_parser = subparsers.add_parser("exec", ...)` with clear help, description contrasting `pubrun exec` (wrapping arbitrary non-Python/external executables with manifest, executable identity, tree Resident Set Size (RSS) and Central Processing Unit (CPU), `--input`/`--output`, `PUBRUN_PARENT_RUN_ID` guard, and Teletypewriter (TTY)-safe signal forwarding) against `pubrun run` (Python import-mode override), examples for Rust/C++, Rscript, DuckDB, and containers, and options:
    - `-i`, `--input PATH` (`action="append"`, `default=[]`, repeatable): register an input file path before execution.
    - `-o`, `--output PATH` (`action="append"`, `default=[]`, repeatable): register a deferred output file path inspected after execution.
    - `--dir PATH`: override runs directory (`_DIR_HELP`).
    - `--group GROUP_ID`: set `manifest["run"]["group_id"]`.
    - `--label LABEL`: set `manifest["run"]["run_label"]`.
    - `--console {off,basic,standard,deep}` (`default=None`): override `[console].capture_mode` (default inherits config, which is `"off"` for transparent TTY passthrough).
    - `--resource-scope {tree,process}` (`default="tree"`): monitor target process tree (`"tree"`, default) or single child process (`"process"`).
    - `--sample-interval SECONDS` (`type=float`, `default=None`): override `[capture.resources].sample_interval_seconds` (validate finite and `> 0`, else exit `2`).
    - `--file-level {none,name,stat,realpath,hash}` (`default=None`): override `[capture.file_io].level` for `--input`/`--output` registrations.
    - `--nested` (`action="store_true"`): allow recording a linked child run even when `PUBRUN_PARENT_RUN_ID` is already set.
    - `--no-version-probe` (`action="store_true"`): disable allowlisted read-only `--version` probing.
    - `-q`, `--quiet` (`action="store_true"`): suppress non-error `pubrun exec` stderr notices.
    - `command_args` (`nargs=argparse.REMAINDER`, `metavar="-- COMMAND [ARGS...]"`): command and arguments to execute.
  - Keep `run_parser` and the `elif args.command == "run":` block untouched so Python import-mode override behavior stays 100% preserved.
  - Implement `_run_exec(args)` using lazy import of `pubrun.exec_wrapper.runner.run_exec`:
    - Strip at most one leading `"--"` from `command_args`.
    - If `command_args` is empty or `--sample-interval` is non-finite / `<= 0`, print a clear stderr error and exit `2`.
    - Call `run_exec(...)` and exit with its integer return code via `sys.exit(rc)`.
  - Wire `elif args.command == "exec":` in `main()` and confirm `"exec"` appears automatically in sorted `pubrun --help` and `_PRIMARY_COMMANDS`.
  - In `_run_rerun` (`RunInProgressOrCrashedError` branch): when `lock_data.get("exec_wrapper")` is truthy, reconstruct `cd <cwd> && <cmd>` (Portable Operating System Interface (POSIX)) or `cd <cwd>\n<cmd>` (Windows) from `lock_data["sys_argv"]` without prepending `python `.
  - Depends on: none
  - Expected outcome: `pubrun exec` works end-to-end with lazy imports, child-flag preservation, unchanged `pubrun run`, and accurate non-Python lock-file `rerun` reconstruction.
  - Execution state: pending

### Task group 2: End-to-end CLI tests and documentation sync

- [ ] E-02 Create `tests/test_exec_cli.py` exercising `python3 -m pubrun exec` in fresh subprocesses end-to-end:
  - Assert `pubrun exec --help` documents `--input`, `--output`, `--resource-scope`, `--console`, `--nested`, `--no-version-probe`, and `--dir`, and `pubrun run --help` still documents `--mode` for Python import-mode override.
  - Execute a real non-Python command (or executable script) with `-i/--input`, `-o/--output`, `--file-level hash`, `--group`, `--label`, and `--dir`:
    - Validate generated `manifest.json` against `schemas/manifest.schema.json`.
    - Assert `pubrun status --dir <dir>`, `pubrun show --dir <dir>`, `pubrun inspect --dir <dir>`, `pubrun methods --dir <dir>`, and `pubrun rerun --dir <dir>` all exit `0` and render the executable name, input/output provenance, non-Python rerun command, and zero `"Python unknown"` or `"None (vunknown)"` placeholders.
  - Verify child-flag preservation: passing `--no-color`, `--color`, `--input`, and `--output` after `--` forwards them verbatim to the child command rather than consuming them in `pubrun`.
  - Verify `PUBRUN_PARENT_RUN_ID` double-tracking guard via CLI:
    - `pubrun exec --dir <dir> -- <python> <script_with_import_pubrun>` creates exactly one run directory under `<dir>`.
    - Nested `pubrun exec --dir <dir> -- <pubrun> exec --dir <dir> -- <cmd>` warns and creates one run directory by default, and creates two linked runs (`manifest["run"]["parent_run_id"]` set on child) when `--nested` is passed.
  - Verify exit codes and error handling: child exit code `42` -> CLI exits `42`; missing command -> exits `127` with zero run dirs; non-executable file -> exits `126` with zero run dirs; missing command / invalid `--sample-interval` -> exits `2`; POSIX `SIGTERM` sent to `pubrun exec` forwards to child and exits `143` with `signals.signals_received` populated.
  - Verify lock-only crashed `exec` run (`exec_wrapper: True` in `.pubrun.lock`, no `manifest.json`) produces a non-Python command via `pubrun rerun` (no `python ` prefix).
  - Depends on: E-01
  - Expected outcome: All tests in `tests/test_exec_cli.py` pass with exit `0`.
  - Execution state: pending

- [ ] E-03 Synchronize user-facing and technical documentation with zero Unicode em (`\u2014`) or en (`\u2013`) dashes in added or modified lines:
  - Update `docs/cli.md` with a `### \`exec\`: Wrap Arbitrary Non-Python Executables` section covering synopsis, Rust/C++/R/DuckDB/container examples, comparison with `pubrun run`, `--input`/`--output` registration, tree RSS/CPU monitoring, `PUBRUN_PARENT_RUN_ID` / `--nested`, TTY-safe signal forwarding, and exit codes.
  - Update `docs/manifest.md` to document `invocation.entrypoint_type: "exec"`, `invocation.executable` (including `format`, `sha256`, `version`, and `container`), `run.parent_run_id`, and suppressed `python`/`packages` sections.
  - Update `docs/architecture.md` to add `exec_wrapper/` under System Components and explain the `PUBRUN_PARENT_RUN_ID` double-tracking guard and TTY vs non-TTY session handling.
  - Update `docs/functional_spec.md` to document the `pubrun exec` workflow and guarantees.
  - Update `README.md` to summarize `pubrun exec` alongside `pubrun run` in the CLI overview.
  - Depends on: E-01
  - Expected outcome: All five documentation files accurately describe `pubrun exec` with zero added Unicode em or en dashes.
  - Execution state: pending

### Task group 3: Whole-Set acceptance, packaging, and regression verification

- [ ] E-04 Execute whole-Set acceptance, wheel-inclusion, full-suite regression, coverage, three-platform `mypy`, doc dash check, and leak-sanitization verification across Set `wave2-exec` (`ue4o74`, `0838pf`, `hnzvdb`, `bfzzgp`):
  - Run Commands 1 through 5 in `## Required tests / validation`:
    1. Targeted `exec`, schema, resources, import-modes, CLI, status, show, reproducibility, methods, and subpackage-integrity tests (including `-p randomly` when `pytest-randomly` is installed).
    2. Full test suite with coverage threshold (`--cov=src --cov-fail-under=78`).
    3. Three-platform `mypy` (`linux`, `win32`, `darwin`).
    4. Path-leak check (`python3 scripts/sanitize_paths.py --check --all`) and Unicode em/en dash check on modified documentation lines.
    5. Verify `pubrun/exec_wrapper/` modules (`__init__.py`, `identity.py`, `signals.py`, `runner.py`) are packaged cleanly in built wheels (via `hatchling` / `python3 -m build --wheel` or wheel-listing check) and verify `pubrun.exec_wrapper` is NOT loaded on `import pubrun` in a fresh subprocess.
  - Depends on: E-02, E-03
  - Expected outcome: Every test suite, coverage gate, type check, dash check, leak check, host-import isolation check, and packaging check exits `0`.
  - Execution state: pending

## Project conventions discovered (Step 0)

- `src/pubrun/__main__.py` registers all subcommands in `main()`, derives `_PRIMARY_COMMANDS` and `subcommands` dynamically from `subparsers.choices`, sorts help output alphabetically via `subparsers._choices_actions`, guards child flags for `run` inside `_preprocess_argv` and `_preprocess_argv_with_color`, and lazily imports subcommand modules inside `_run_*` handlers.
- `AGENTS.md` prohibits Unicode em and en dashes in user-facing prose (`README.md`, `docs/*.md`), and requires pasted runner output for every validation claim.
- `pyproject.toml` configures `[tool.hatch.build.targets.wheel] packages = ["src/pubrun"]`, which automatically packages `src/pubrun/exec_wrapper/`, and Continuous Integration (CI) runs `pytest tests/ -v -p randomly --cov=src --cov-fail-under=78`, three-platform `mypy`, and `scripts/sanitize_paths.py --check --all`.

## Findings

| ID | Concerns | Severity | Remediation Risk | Persona | Summary |
|---|---|---|---|---|---|
| `EX-09` | cli-parsing; flag-collision | High | Low (`preprocess-guard`) | Researcher | `_preprocess_argv` and `_preprocess_argv_with_color` currently stop stripping `--color`/`--no-color` only at `run`; extending that guard to `("run", "exec")` prevents `pubrun exec` from corrupting child command arguments. |
| `EX-10` | rerun-fidelity | Medium | Low (`lock-flag-check`) | Operator | `_run_rerun`'s lock-only crashed-run fallback unconditionally prepends `python `; checking `lock_data.get("exec_wrapper")` keeps crashed `exec` rerun commands accurate for non-Python binaries. |

## Proposed changes (ordered, validatable)

1. `E-01` (`src/pubrun/__main__.py`): Add `exec` subparser, `_run_exec(...)` lazy dispatch, `_preprocess_argv*` child-flag protection, and non-Python lock-file `rerun` handling while leaving `pubrun run` unchanged.
2. `E-02` (`tests/test_exec_cli.py`): Add fresh-subprocess end-to-end CLI tests covering `exec`, downstream CLI commands (`status`, `show`, `inspect`, `methods`, `rerun`), flag forwarding, `PUBRUN_PARENT_RUN_ID` guard, `--nested`, signals, and exit codes.
3. `E-03` (`docs/cli.md`, `docs/architecture.md`, `docs/functional_spec.md`, `docs/manifest.md`, `README.md`): Document `pubrun exec` and its manifest/runtime contract with zero added Unicode em or en dashes.
4. `E-04`: Run the whole-Set verification suite (targeted tests, full `pytest` with `--cov=src --cov-fail-under=78`, three-platform `mypy`, `scripts/sanitize_paths.py --check --all`, doc dash check, host-import isolation check, and wheel-inclusion check).

## Deferred / out of scope (with reason)

- Standardizing top-level `--json`/`--jsonl` envelopes across pre-existing read commands (`status`, `show`, `inspect`, `diff`, `methods`, `roots`, `res`) is tracked separately by backlog item `w5gpy9`.
  - Carrier: w5gpy9
- Out-of-band local PID/cgroup and Slurm `squeue`/`sacct` reconciliation (`pubrun status --reconcile`) is tracked separately by backlog item `iq836y`.
  - Carrier: iq836y
- Sample-hashed directory fingerprinting for large dataset directories is tracked separately by backlog item `r5ywsa`.
  - Carrier: r5ywsa

## Scope check

- Over-scope: none. Every listed file wires, tests, or documents `pubrun exec` or verifies the completed `wave2-exec` Set.
- Under-scope: none. Together with `ue4o74`, `0838pf`, and `hnzvdb`, every requirement of backlog item `knwww5` is implemented, documented, and verified end-to-end.

## Required tests / validation

1. `python3 -m pytest tests/test_exec_foundation.py tests/test_exec_identity.py tests/test_exec_runner.py tests/test_exec_consumers.py tests/test_exec_cli.py tests/test_manifest_schema.py tests/test_cli.py tests/test_resources.py tests/test_import_modes.py tests/test_status.py tests/test_show_sections.py tests/test_reproducibility_assessment.py tests/test_methods_multi.py tests/test_report_subpackage_integrity.py -v`
2. `python3 -m pytest tests/ -m "not slow" --cov=src --cov-fail-under=78` (plus `-p randomly` when `pytest-randomly` is installed)
3. `python3 -m mypy src/pubrun && python3 -m mypy --platform win32 src/pubrun && python3 -m mypy --platform darwin src/pubrun`
4. `python3 scripts/sanitize_paths.py --check --all`
5. Unicode em/en dash check across modified lines of `docs/cli.md`, `docs/architecture.md`, `docs/functional_spec.md`, `docs/manifest.md`, and `README.md`, fresh-subprocess check that `import pubrun` does not load `pubrun.exec_wrapper`, and wheel-inclusion check for `pubrun/exec_wrapper/`.

## Spec / documentation sync

- User-facing and technical documentation updated in `E-03`: `docs/cli.md`, `docs/architecture.md`, `docs/functional_spec.md`, `docs/manifest.md`, and `README.md`.

## Open questions

None. All CLI parsing, preprocessing, lazy dispatch, rerun reconstruction, and documentation conventions match verified patterns in `src/pubrun/__main__.py` and `docs/cli.md`.

## Validation and cross-check (verify before reporting done)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'. Runtime-demonstration reachability rule: for each `V-*` item demanding the software be observed acting (such as a run, a dispatch, or a transition)—as distinct from items demanding a diff, a file's content, or a test result, which are reachable by construction—name the code path that produces the observation or the sibling `E-*` that creates it, else the demand is UNDER-SCOPE.

- [ ] V-01 validates E-01
  - Required evidence: Pasted output of `python3 -m pubrun exec --help`, `python3 -m pubrun run --help`, a fresh-subprocess `python3 -m pubrun exec --dir <tmp> --input <in> --output <out> --file-level hash -- <cmd>` run followed by `pubrun status`, `pubrun show`, `pubrun inspect`, `pubrun methods`, and `pubrun rerun` exiting `0` (exercising `src/pubrun/__main__.py::_run_exec` wired in `E-01`), plus Command 3 (three-platform `mypy`) exiting `0`.
  - Observed evidence:
  - Result: pending

- [ ] V-02 validates E-02
  - Required evidence: Pasted runner output of `python3 -m pytest tests/test_exec_cli.py -v` confirming all end-to-end CLI tests (flag forwarding, `--input`/`--output`, downstream CLI interoperability, `PUBRUN_PARENT_RUN_ID` guard, `--nested`, signal forwarding, lock-only `rerun`, and exit codes `0`/`2`/`42`/`126`/`127`/`143`) pass with exit `0`.
  - Observed evidence:
  - Result: pending

- [ ] V-03 validates E-03
  - Required evidence: Pasted diff and dash-check output confirming `docs/cli.md`, `docs/architecture.md`, `docs/functional_spec.md`, `docs/manifest.md`, and `README.md` document `pubrun exec` and its manifest/runtime contract with zero Unicode em (`\u2014`) or en (`\u2013`) dashes in added or modified lines (`dash_hits: 0`).
  - Observed evidence:
  - Result: pending

- [ ] V-04 validates E-04
  - Required evidence: Pasted runner output of Commands 1, 2, 3, 4, and 5 from `## Required tests / validation` showing all targeted `exec` tests, full `pytest` with coverage `>= 78%`, three-platform `mypy`, `scripts/sanitize_paths.py --check --all`, fresh-subprocess host-import isolation (`pubrun.exec_wrapper` not loaded on `import pubrun`), and wheel-inclusion check for `pubrun/exec_wrapper/` all exiting `0`.
  - Observed evidence:
  - Result: pending

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

Execution contract (applies once approved by a human):
1. **Open questions and approval:** This plan is a proposal and must not be executed until `ue4o74`, `0838pf`, and `hnzvdb` are executed and explicit human approval is recorded (`aw ipd set approved bfzzgp --by-human`).
2. **Scope declaration:** `- Scope-Paths:` declares the expected files this plan creates or modifies (`src/pubrun/__main__.py`, `tests/test_exec_cli.py`, `docs/cli.md`, `docs/architecture.md`, `docs/functional_spec.md`, `docs/manifest.md`, `README.md`). Keep changes within this scope; justify any delta at finalization with `--scope-reason` or `--scope-ack`.
3. **Validation honesty (hard requirement):** Every `V-*` item must paste actual runner output from this workspace confirming exit `0` and the required behavior; never claim passing tests or type checks that were not actually run.
4. **Commits and push policy:** Commit only files changed for this plan using `aw commit bfzzgp -- <paths>` (never `git add -A`, bare `git add`, `git commit -a`, or raw `git commit`). Never push, tag, or publish.
5. **Lifecycle finalization:** Finalize this plan to `.aw/records/plans/executed/` only after every `E-*` item is `performed` and every `V-*` item is `pass`. When run under `aw oc run` or `aw agy run`, the runner owns `aw ipd finalize bfzzgp`; when executed manually outside a runner, run `aw ipd finalize bfzzgp`.
