# IPD: Wire pubrun exec CLI subcommand, synchronize docs, and run whole-Set verification

- Date: 2026-11-28
- Kind: child
- Concern: Orders 01 (`ue4o74`), 02 (`0838pf`), and 03 (`hnzvdb`) deliver the manifest schema, target Process Identifier (PID) process-tree `ResourceWatcher`, `PUBRUN_PARENT_RUN_ID` guard, `pubrun.exec_wrapper` runner engine, and downstream `status`/`show`/`inspect`/`methods` support, but no `pubrun exec` Command-Line Interface (CLI) subcommand, non-Python lock-file `rerun` handling, user documentation, or whole-Set end-to-end verification exists yet.
- Scope: Wire `pubrun exec` into `src/pubrun/__main__.py` (preserving `pubrun run` unchanged for Python import-mode override, protecting child flags after `exec` in `_preprocess_argv`, and fixing lock-only `pubrun rerun` reconstruction for `exec` runs), add end-to-end CLI tests in `tests/test_exec_cli.py`, synchronize `docs/cli.md`, `docs/architecture.md`, `docs/functional_spec.md`, `docs/manifest.md`, and `README.md`, and run the whole-Set test, coverage, three-platform `mypy`, packaging, and leak-sanitization suite for Set `wave2-exec`.
- Scope-Paths: src/pubrun/__main__.py, tests/test_exec_cli.py, docs/cli.md, docs/architecture.md, docs/functional_spec.md, docs/manifest.md, README.md
- Item-Dependencies: executed:ue4o74, executed:0838pf, executed:hnzvdb
- Status: executed
- Readiness: go-pending-approval
- Review-Depth: complex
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

- 2026-11-29 executed (aw agy run model=Gemini-4-Neon-High): aw agy run self-finalize: bfzzgp verified (set wave2-exec, attempt 1).
- 2026-11-28 approved (aw set): status set to approved
- 2026-11-28 /plan-review (Antigravity): APPROVE WITH REVISIONS APPLIED; PR-001, PR-002, PR-003, PR-004, PR-005
- 2026-11-28 to-review (aw set): Authored review-ready child plan for Set wave2-exec from backlog item knwww5
- 2026-11-28 draft (Antigravity): created.

## Goal

Expose the non-Python executable wrapper through the dedicated `pubrun exec` CLI subcommand while keeping `pubrun run` intact for Python import-mode overrides, document the workflow across user and technical documentation, and verify the complete `wave2-exec` Set end-to-end.

### CLI dispatch and preprocessing flow

```mermaid
flowchart TD
    ARGV["pubrun exec [OPTIONS] -- COMMAND [ARGS...]"] --> PRE["_preprocess_argv / _preprocess_argv_with_color stop scanning at 'run' or 'exec' (preserve child --color/--no-color)"]
    PRE --> PARSE["exec_parser parses pubrun exec flags, collects REMAINDER, strips at most one leading '--'"]
    PARSE --> VALID{"COMMAND non-empty, --input/--output non-blank, and --sample-interval finite > 0?"}
    VALID -->|"No"| EXIT2["Print stderr error; exit 2"]
    VALID -->|"Yes"| LAZY["Lazy import pubrun.exec_wrapper.runner.run_exec (0838pf)"]
    LAZY --> EXEC["Execute command, capture manifest + tree RSS/CPU + files + signals"]
    EXEC --> CODE["sys.exit(return_code) (0, child code, 126, 127, or 128+sig)"]
```

## Detailed Implementation Checklist (TODO)

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: write for a modest executor that cannot hold much in its head. Each E-item is one step (one concern, about one file, executable in one focused pass) and its V-item names each unit it covers with its own check; a plan stays at about 5 E-items and 8 work Scope-Paths, else split it into more child plans (guidance, `IPD-Z603`). Accepted execution states: blocked, failed, pending, performed; terminal gate demands 'performed'.

### Task group 1: Wire `pubrun exec` CLI subcommand

- [x] E-01 Register the `exec` subparser, `_run_exec(...)` handler, argv preprocessing guard, and lock-file `rerun` handling in `src/pubrun/__main__.py`:
  - **Argv preprocessing guard:** Update `_preprocess_argv` and `_preprocess_argv_with_color` (`src/pubrun/__main__.py::_preprocess_argv:3564-3579` and `src/pubrun/__main__.py::_preprocess_argv_with_color:3609-3620`) so `if arg in ("run", "exec"):` stops scanning and stripping `--color` / `--no-color` once the `exec` subcommand is reached (preventing `pubrun exec -- cargo test --color always` or `pubrun exec -- tool --no-color` from losing child flags, while preserving `pubrun help exec` and `pubrun exec help` translation and leaving `pubrun exec -- help` untouched).
  - **Parser registration and help surface:**
    - Update the top-level `parser` `Command groups:` description in `src/pubrun/__main__.py::main` under `Setup & run:` to list `exec` (`init, run, exec, meta, self-check`).
    - Register `exec_parser = subparsers.add_parser("exec", ...)` with `formatter_class=argparse.RawDescriptionHelpFormatter`, concise `help`, `description` contrasting `pubrun exec` (wrapping arbitrary non-Python/external executables with manifest, executable identity, tree Resident Set Size (RSS) and Central Processing Unit (CPU), `--input`/`--output`, `PUBRUN_PARENT_RUN_ID` guard, and Teletypewriter (TTY)-safe signal forwarding) against `pubrun run` (Python import-mode override), and an `epilog` containing `Examples:` lines using `{prog_name} exec ...` for Rust/C++, Rscript, DuckDB, and containers (matching `tests/test_cli.py::test_subcommand_help_examples` and preserving `pbr` alias help).
    - Define options aligned with `0838pf` (`pubrun.exec_wrapper.runner.run_exec`):
      - `-i`, `--input PATH` (`action="append"`, `default=[]`, repeatable): register an input file path before execution (must be non-empty / non-whitespace, else exit `2`).
      - `-o`, `--output PATH` (`action="append"`, `default=[]`, repeatable): register a deferred output file path inspected after execution (must be non-empty / non-whitespace, else exit `2`).
      - `--dir PATH`: override runs directory (`_DIR_HELP`; expanded via `_apply_global_flags`).
      - `--group GROUP_ID`: set `manifest["run"]["group_id"]`.
      - `--label LABEL`: set `manifest["run"]["run_label"]`.
      - `--console {off,basic,standard,deep}` (`default=None`): override `[console].capture_mode` (default inherits config, which is `"off"` for transparent TTY passthrough).
      - `--resource-scope {tree,process}` (`default="tree"`): monitor target process tree (`"tree"`, default) or single child process (`"process"`).
      - `--sample-interval SECONDS` (`type=float`, `default=None`): override `[capture.resources].sample_interval_seconds` (validate `math.isfinite(val) and val > 0`, else exit `2`).
      - `--file-level {none,name,stat,realpath,hash}` (`default=None`): override `[capture.file_io].level` for `--input`/`--output` registrations.
      - `--nested` (`action="store_true"`): allow recording a linked child run even when `PUBRUN_PARENT_RUN_ID` is already set.
      - `--no-version-probe` (`action="store_true"`): disable allowlisted read-only `--version` probing (mapped to `probe_version=not args.no_version_probe`).
      - `-q`, `--quiet` (`action="store_true"`): suppress non-error `pubrun exec` stderr notices.
      - `command_args` (`nargs=argparse.REMAINDER`, `metavar="-- COMMAND [ARGS...]"`): command and arguments to execute.
  - Keep `run_parser` and the `elif args.command == "run":` block untouched so Python import-mode override behavior stays 100% preserved.
  - **Handler (`_run_exec(args)`):**
    - Strip at most one leading `"--"` from `command_args`.
    - Validate before importing `runner`: if `command_args` is empty, if any `--input` or `--output` entry is empty/whitespace-only, or if `--sample-interval` is provided and not (`math.isfinite(val) and val > 0`), print a clear stderr error via `_print_error` and exit `2`.
    - Lazily import `from pubrun.exec_wrapper.runner import run_exec` inside `_run_exec` so unrelated commands incur zero extra import cost.
    - Call `run_exec(cmd_args, inputs=tuple(args.input or ()), outputs=tuple(args.output or ()), output_dir=args.dir, group=args.group, label=args.label, console_mode=args.console, resource_scope=args.resource_scope, sample_interval=args.sample_interval, file_level=args.file_level, nested=bool(args.nested), probe_version=not bool(args.no_version_probe), quiet=bool(args.quiet))` and exit via `sys.exit(rc)`.
  - Wire `elif args.command == "exec":` in `main()` and confirm `"exec"` appears in `Command groups:`, sorted `Available core commands`, `_PRIMARY_COMMANDS`, and `subcommands`.
  - **Non-Python lock-file `rerun` handling (`_run_rerun` `RunInProgressOrCrashedError` branch, `src/pubrun/__main__.py::_run_rerun:617-638`):**
    - Detect `is_exec_lock = bool(lock_data.get("exec_wrapper"))`.
    - When `is_exec_lock` is `True`:
      - If `lock_data.get("sys_argv")` is a non-empty list, coerce elements to strings `[str(x) for x in sys_argv]`; if absent or empty, reconstruct `[str(script)] + [str(x) for x in argv]` WITHOUT appending `.py` to `script` (falling back to `"<command>"` if `script` is absent).
      - Reconstruct `cd <cwd> && <cmd>` (Portable Operating System Interface (POSIX)) or `cd <cwd>\n<cmd>` (Windows) without prepending `python ` (preserving exact existing Python reconstruction when `is_exec_lock` is `False`).
  - Depends on: none
  - Expected outcome: `pubrun exec` works end-to-end with lazy imports, child-flag preservation, updated top-level help, unchanged `pubrun run`, and accurate non-Python lock-file `rerun` reconstruction.
  - Execution state: performed

### Task group 2: End-to-end CLI tests and documentation sync

- [x] E-02 Create `tests/test_exec_cli.py` exercising `python3 -m pubrun exec` in fresh subprocesses end-to-end:
  - Build a clean subprocess helper (mirroring `tests/test_cli.py::run_pubrun`: prepending `src/` to `PYTHONPATH`, stripping ambient `PUBRUN_*` environment variables including `PUBRUN_PARENT_RUN_ID` and `PUBRUN_ALLOW_NESTED`, and decoding UTF-8 with `errors="replace"`):
    - Help surfaces: assert `pubrun --help` lists `exec` under both `Command groups:` (`Setup & run:`) and `Available core commands`; assert `pubrun exec --help` exits `0`, includes `Examples:` with `pubrun exec`, and documents `--input`, `--output`, `--resource-scope`, `--console`, `--nested`, `--no-version-probe`, `--quiet`, and `--dir`; assert `pubrun run --help` still documents `--mode` for Python import-mode override.
    - Execute a real non-Python command (or executable script) with `-i/--input`, `-o/--output`, `--file-level hash`, `--group`, `--label`, `--console standard`, `--no-version-probe`, `--quiet`, and `--dir`:
      - Validate generated `manifest.json` against `schemas/manifest.schema.json`.
      - Assert `pubrun status --dir <dir>`, `pubrun show --dir <dir>`, `pubrun res --dir <dir>`, `pubrun inspect --dir <dir>`, `pubrun methods --dir <dir>`, and `pubrun rerun --dir <dir>` all exit `0` and render the executable name (`Executable` rather than `<interactive or module>`), input/output provenance, non-Python rerun command, and zero `"Python unknown"` or `"None (vunknown)"` placeholders.
    - Verify child-flag preservation: passing `--no-color`, `--color`, `--input`, `--output`, `--dir`, and `--help` after `--` forwards them verbatim to the child command rather than consuming them in `pubrun`.
    - Verify `PUBRUN_PARENT_RUN_ID` double-tracking guard via CLI:
      - `pubrun exec --dir <dir> -- <python> <script_with_import_pubrun>` creates exactly one run directory under `<dir>`.
      - Nested `pubrun exec --dir <dir> -- <pubrun> exec --dir <dir> -- <cmd>` warns and creates one run directory by default, and creates two linked runs (`manifest["run"]["parent_run_id"]` set on child) when `--nested` is passed.
    - Verify exit codes and error handling: child exit code `42` -> CLI exits `42`; missing command executable -> exits `127` with zero run dirs; non-executable file or directory -> exits `126` with zero run dirs; missing command (`pubrun exec` / `pubrun exec --`), invalid `--sample-interval` (`0`, `-1`, `nan`, `inf`), or blank `--input ""` / `--output ""` -> exits `2`; POSIX `SIGTERM` sent to `pubrun exec` forwards to child and exits `143` with `signals.signals_received` populated.
    - Verify lock-only crashed `exec` run (`exec_wrapper: True` in `.pubrun.lock`, no `manifest.json`) produces a non-Python command via `pubrun rerun` (no `python ` prefix) both when `sys_argv` is present and when `sys_argv` is absent (no bogus `.py` suffix appended to `script`).
  - Depends on: E-01
  - Expected outcome: All tests in `tests/test_exec_cli.py` pass with exit `0`.
  - Execution state: performed

- [x] E-03 Synchronize user-facing and technical documentation with zero Unicode em (`\u2014`) or en (`\u2013`) dashes in added or modified lines:
  - Update `docs/cli.md`:
    - Update the global `--no-color` / `--color` pass-through note at the top of `docs/cli.md` to cover `pubrun exec` alongside `pubrun run`.
    - Add a `### \`exec\`: Wrap Arbitrary Non-Python Executables` section (placed alphabetically between `diff` and `meta`) covering synopsis, Rust/C++/R/DuckDB/container examples, comparison with `pubrun run`, `--input`/`--output` registration, tree RSS/CPU monitoring, `PUBRUN_PARENT_RUN_ID` / `PUBRUN_ALLOW_NESTED` / `--nested`, `--no-version-probe`, `--console`, TTY-safe signal forwarding, and exit codes.
    - Update `## Exit Codes` in `docs/cli.md` to cover `pubrun exec` alongside `pubrun run` (including exit `126` for non-executable/directory commands).
  - Update `docs/manifest.md`:
    - Update `## \`run\`` with `parent_run_id` (and `run_label`).
    - Update `## \`timing\`` `cpu_time_seconds` (replacing "not currently emitted by `pubrun`" to note POSIX `wait4` `rusage` capture on `pubrun exec` runs).
    - Update `## \`invocation\`` (`entrypoint_type` adding `"exec"`, `rerun_command` noting non-Python command reconstruction) and add `### \`invocation.executable\`` documenting all `$defs.executable_identity` fields (`invoked`, `path`, `real_path`, `basename`, `size_bytes`, `mtime`, `ctime`, `sha256`, `sha256_skipped`, `format`, `shebang`, `version`, `container` with its 8 sub-properties, `capture_state`).
    - Update `## \`python\`` and `## \`packages\`` to note `suppressed` capture state on `pubrun exec` runs.
  - Update `docs/architecture.md`:
    - Add `exec_wrapper/` (`identity.py`, `signals.py`, `runner.py`) and `pubrun exec` under `## 21. System Components`, and explain the `PUBRUN_PARENT_RUN_ID` double-tracking guard and TTY vs non-TTY session handling.
  - Update `docs/functional_spec.md`:
    - Add `PUBRUN_PARENT_RUN_ID` and `PUBRUN_ALLOW_NESTED` to `### 10.3 Supported Environment Variables`.
    - Add a `pubrun exec` CLI subsection under `## 11. CLI Tools` (before `Global CLI Options and Aliases`) and update `Global CLI Options and Aliases` `--no-color` pass-through to include `pubrun exec`.
  - Update `README.md`:
    - Add a bullet in `## Features` for wrapping arbitrary non-Python executables via `pubrun exec`.
    - Add `### \`pubrun exec\`` under `## CLI Reference` (alphabetically between `### \`pubrun diff\`` and `### \`pubrun meta\``, contrasting with `pubrun run`).
  - Depends on: E-01
  - Expected outcome: All five documentation files accurately describe `pubrun exec` with zero added Unicode em or en dashes.
  - Execution state: performed

### Task group 3: Whole-Set acceptance, packaging, and regression verification

- [x] E-04 Execute whole-Set acceptance, wheel-inclusion, full-suite regression, coverage, three-platform `mypy`, documentation dash check, and leak-sanitization verification across Set `wave2-exec` (`ue4o74`, `0838pf`, `hnzvdb`, `bfzzgp`):
  - Run Commands 1 through 5 in `## Required tests / validation`:
    1. Targeted `exec`, schema, resources, import-modes, CLI (including `tests/test_cli_seams.py` and `tests/test_cli_negative_paths.py`), status, show, reproducibility, methods, and subpackage-integrity tests (plus `-p randomly` when `pytest-randomly` is installed).
    2. Full test suite with coverage threshold (`--cov=src --cov-fail-under=78`, plus `-p randomly` when `pytest-randomly` is installed).
    3. Three-platform `mypy` (`linux`, `win32`, `darwin`).
    4. Path-leak check (`python3 scripts/sanitize_paths.py --check --all`).
    5. Concrete Command 5 checks: (5a) modified-line Unicode em/en dash check across `docs/cli.md`, `docs/architecture.md`, `docs/functional_spec.md`, `docs/manifest.md`, and `README.md` (`dash_hits: 0`); (5b) fresh-subprocess host-path import isolation check (`PYTHONPATH=src` with temporary `PUBRUN_OUTPUT_DIR`) verifying `import pubrun` does not load `pubrun.exec_wrapper`; and (5c) wheel-inclusion check verifying `pubrun/exec_wrapper/{__init__,identity,signals,runner}.py` are packaged into a built wheel (using `python3 -m build --wheel --no-isolation` or `hatchling.build.build_wheel` into a temporary directory, falling back to `pyproject.toml` wheel-packages verification plus isolated subprocess import if neither build frontend is installed).
  - Depends on: E-02, E-03
  - Expected outcome: Every test suite, coverage gate, type check, dash check, leak check, host-import isolation check, and packaging check exits `0`.
  - Execution state: performed

## Project conventions discovered (Step 0)

- `src/pubrun/__main__.py` registers all subcommands in `main()`, maintains a hardcoded `Command groups:` summary in `parser` (`Setup & run:` at `src/pubrun/__main__.py::main`), derives `_PRIMARY_COMMANDS` and `subcommands` dynamically from `subparsers.choices`, sorts help output alphabetically via `subparsers._choices_actions`, guards child flags for `run` inside `_preprocess_argv` and `_preprocess_argv_with_color`, reconstructs lock-only `rerun` commands in `_run_rerun` (appending `.py` when `sys_argv` is missing and prepending `python `, both of which must branch on `lock_data.get("exec_wrapper")`), and lazily imports subcommand modules inside `_run_*` handlers.
- `AGENTS.md` prohibits Unicode em and en dashes in user-facing prose (`README.md`, `docs/*.md`), and requires pasted runner output for every validation claim.
- `pyproject.toml` configures `[tool.hatch.build.targets.wheel] packages = ["src/pubrun"]`, which automatically packages `src/pubrun/exec_wrapper/`, and Continuous Integration (CI) (`.github/workflows/ci.yml`) runs `pytest tests/ -v -p randomly --cov=src --cov-report=term-missing --cov-fail-under=78`, three-platform `mypy`, and `scripts/sanitize_paths.py --check --all`.

## Findings

| ID | Concerns | Severity | Remediation Risk | Persona | Summary |
|---|---|---|---|---|---|
| `EX-09` | cli-parsing; flag-collision | High | Low (`preprocess-guard`) | Researcher | `_preprocess_argv` and `_preprocess_argv_with_color` currently stop stripping `--color`/`--no-color` only at `run`; extending that guard to `("run", "exec")` prevents `pubrun exec` from corrupting child command arguments. |
| `EX-10` | rerun-fidelity | Medium | Low (`lock-flag-check`) | Operator | `_run_rerun`'s lock-only crashed-run fallback unconditionally prepends `python ` and appends `.py` when `sys_argv` is absent; checking `lock_data.get("exec_wrapper")` keeps crashed `exec` rerun commands accurate for non-Python binaries. |

## Proposed changes (ordered, validatable)

1. `E-01` (`src/pubrun/__main__.py`): Add `exec` subparser (updating `Command groups:` under `Setup & run:` and `{prog_name} exec` examples), `_run_exec(...)` lazy dispatch with strict exit-`2` validation and `0838pf`-aligned arguments, `_preprocess_argv*` child-flag protection, and non-Python lock-file `rerun` handling (with and without `sys_argv`) while leaving `pubrun run` unchanged.
2. `E-02` (`tests/test_exec_cli.py`): Add fresh-subprocess end-to-end CLI tests covering help surfaces, `exec`, downstream CLI commands (`status`, `show`, `res`, `inspect`, `methods`, `rerun`), flag forwarding, `PUBRUN_PARENT_RUN_ID` guard, `--nested`, `--console`/`--no-version-probe`/`--quiet`, signals, lock-only `rerun`, and exit codes `0`/`2`/`42`/`126`/`127`/`143`.
3. `E-03` (`docs/cli.md`, `docs/architecture.md`, `docs/functional_spec.md`, `docs/manifest.md`, `README.md`): Document `pubrun exec`, its environment variables, `timing.cpu_time_seconds`, `invocation.executable`, and exit codes across all affected sections with zero added Unicode em or en dashes.
4. `E-04`: Run the whole-Set verification suite (targeted tests including CLI seams/negative paths, full `pytest` with `--cov=src --cov-fail-under=78`, three-platform `mypy`, `scripts/sanitize_paths.py --check --all`, concrete modified-line documentation dash check, host-import isolation check, and wheel-inclusion check).

## Deferred / out of scope (with reason)

- Standardizing top-level JavaScript Object Notation (JSON) / JSON Lines (JSONL) (`--json`/`--jsonl`) envelopes across pre-existing read commands (`status`, `show`, `inspect`, `diff`, `methods`, `roots`, `res`) is tracked separately by backlog item `w5gpy9`.
  - Carrier: w5gpy9
- Out-of-band local PID/cgroup and Slurm `squeue`/`sacct` reconciliation (`pubrun status --reconcile`) is tracked separately by backlog item `iq836y`.
  - Carrier: iq836y
- Sample-hashed directory fingerprinting for large dataset directories is tracked separately by backlog item `r5ywsa`.
  - Carrier: r5ywsa

## Scope check

- Over-scope: none. Every listed file wires, tests, or documents `pubrun exec` or verifies the completed `wave2-exec` Set.
- Under-scope: none. Together with `ue4o74`, `0838pf`, and `hnzvdb`, every requirement of backlog item `knwww5` is implemented, documented, and verified end-to-end.

## Required tests / validation

1. `python3 -m pytest tests/test_exec_foundation.py tests/test_exec_identity.py tests/test_exec_runner.py tests/test_exec_consumers.py tests/test_exec_cli.py tests/test_manifest_schema.py tests/test_cli.py tests/test_cli_seams.py tests/test_cli_negative_paths.py tests/test_resources.py tests/test_import_modes.py tests/test_status.py tests/test_show_sections.py tests/test_reproducibility_assessment.py tests/test_methods_multi.py tests/test_report_subpackage_integrity.py -v` (plus `-p randomly` when `pytest-randomly` is installed)
2. `python3 -m pytest tests/ -m "not slow" --cov=src --cov-fail-under=78` (plus `-p randomly` when `pytest-randomly` is installed)
3. `python3 -m mypy src/pubrun && python3 -m mypy --platform win32 src/pubrun && python3 -m mypy --platform darwin src/pubrun`
4. `python3 scripts/sanitize_paths.py --check --all`
5. Concrete documentation dash, host-import isolation, and wheel-packaging checks:
   - 5a (modified-line Unicode em/en dash check): `python3 -c 'import subprocess, sys; diff = subprocess.check_output(["git", "diff", "--unified=0", "--", "docs/cli.md", "docs/architecture.md", "docs/functional_spec.md", "docs/manifest.md", "README.md"], text=True); hits = [l for l in diff.splitlines() if l.startswith("+") and not l.startswith("+++") and ("\u2014" in l or "\u2013" in l)]; print(f"dash_hits: {len(hits)}"); sys.exit(1 if hits else 0)'`
   - 5b (fresh-subprocess host-path import isolation check): `PYTHONPATH=src python3 -c "import os, sys, tempfile; td = tempfile.TemporaryDirectory(); os.environ['PUBRUN_OUTPUT_DIR'] = td.name; import pubrun; assert 'pubrun.exec_wrapper' not in sys.modules; pubrun.stop(); td.cleanup(); print('ISOLATED_OK')"`
   - 5c (wheel inclusion check): build a wheel into a temporary directory via `python3 -m build --wheel --no-isolation --outdir <tmp> .` (or `hatchling.build.build_wheel` if `build` is absent; if neither is installed, verify `pyproject.toml` `[tool.hatch.build.targets.wheel]` plus clean subprocess import with `PYTHONPATH=src`) and assert via `zipfile.ZipFile` that `pubrun/exec_wrapper/__init__.py`, `pubrun/exec_wrapper/identity.py`, `pubrun/exec_wrapper/signals.py`, and `pubrun/exec_wrapper/runner.py` are present.

## Spec / documentation sync

- User-facing and technical documentation updated in `E-03`: `docs/cli.md` (global `--no-color` note, `### \`exec\``, `## Exit Codes`), `docs/manifest.md` (`## \`run\``, `## \`timing\``, `## \`invocation\``, `### \`invocation.executable\``, `## \`python\``, `## \`packages\``), `docs/architecture.md` (`## 21. System Components`), `docs/functional_spec.md` (`### 10.3 Supported Environment Variables`, `## 11. CLI Tools`, `Global CLI Options and Aliases`), and `README.md` (`## Features`, `## CLI Reference`).

## Open questions

None. All CLI parsing, preprocessing, lazy dispatch, `0838pf` argument mapping, lock-file `rerun` reconstruction, and documentation conventions match verified patterns in `src/pubrun/__main__.py`, `docs/cli.md`, `docs/manifest.md`, `docs/architecture.md`, `docs/functional_spec.md`, and `README.md`.

## Validation and cross-check (verify before reporting done)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'. Runtime-demonstration reachability rule: for each `V-*` item demanding the software be observed acting (such as a run, a dispatch, or a transition), as distinct from items demanding a diff, a file's content, or a test result, which are reachable by construction, name the code path that produces the observation or the sibling `E-*` that creates it, else the demand is UNDER-SCOPE.

- [x] V-01 validates E-01
  - Required evidence: Pasted output of fresh-subprocess checks run with `PYTHONPATH=src` and clean `PUBRUN_*` environment showing `python3 -m pubrun --help` (listing `exec` under `Setup & run:` and `Available core commands`), `python3 -m pubrun exec --help` (showing options and `Examples:`), `python3 -m pubrun run --help`, and a fresh-subprocess `python3 -m pubrun exec --dir <tmp> --input <in> --output <out> --file-level hash -- <cmd>` run followed by `pubrun status`, `pubrun show`, `pubrun res`, `pubrun inspect`, `pubrun methods`, and `pubrun rerun` exiting `0` (exercising `src/pubrun/__main__.py::_run_exec` and `main` wired in `E-01`), plus Command 3 (three-platform `mypy`) exiting `0`.
  - Observed evidence:
    - Help surfaces (`PYTHONPATH=src python3 -m pubrun --help`, `exec --help`, `run --help`, exit 0):
      ```text
      Command groups:
        Setup & run:    init, run, exec, meta, self-check
      Available core commands:
          exec                Wrap an arbitrary non-Python executable with
                              provenance tracking.
      usage: pubrun exec [-h] [-i PATH] [-o PATH] [--dir PATH] [--group GROUP_ID]
                         [--label LABEL] [--console {off,basic,standard,deep}]
                         [--resource-scope {tree,process}]
                         [--sample-interval SECONDS]
                         [--file-level {none,name,stat,realpath,hash}] [--nested]
                         [--no-version-probe] [-q]
                         ...
      Examples:
        pubrun exec -- ./target/release/solver --threads 8
        pubrun exec -i data/in.csv -o out/model.rds -- Rscript fit.R data/in.csv out/model.rds
        pubrun exec -i data/events.parquet -o out/summary.parquet -- duckdb -c "SELECT count(*) FROM 'data/events.parquet'"
        pubrun exec -- docker run --rm alpine:3.20 /bin/sh -c 'echo ok'
      usage: pubrun run [-h] [--mode {auto,noauto,nopatch,noconsole,minimal,full}]
                        ...
      ```
    - Fresh-subprocess end-to-end chain (`PYTHONPATH=src`, stripped `PUBRUN_*`, exit 0):
      ```text
      exec rc=0
      status rc=0 first_line='#  RUN ID    SCRIPT       COMMIT   STARTED           STATUS      EXIT   ELAPSED'
      show rc=0 first_line='================================================='
      res rc=0 first_line='================================================='
      inspect rc=0 first_line='pubrun inspect:'
      methods rc=0 first_line='### Computational Methods'
      rerun rc=0 first_line='cd <worktree> && /tmp/tmp27fhnv27/tool.sh'
      V01_SUBPROCESS_CHAIN_OK
      ```
    - Three-platform `mypy` (`python3 -m mypy src/pubrun && python3 -m mypy --platform win32 src/pubrun && python3 -m mypy --platform darwin src/pubrun`, exit 0):
      ```text
      Success: no issues found in 91 source files
      Success: no issues found in 91 source files
      Success: no issues found in 91 source files
      ```
  - Result: pass

- [x] V-02 validates E-02
  - Required evidence: Pasted runner output of `python3 -m pytest tests/test_exec_cli.py -v` confirming all end-to-end CLI tests (help surfaces, flag forwarding, `--input`/`--output`, downstream CLI interoperability including `res`, `PUBRUN_PARENT_RUN_ID` guard, `--nested`, `--console`/`--no-version-probe`/`--quiet`, signal forwarding, lock-only `rerun` with and without `sys_argv`, and exit codes `0`/`2`/`42`/`126`/`127`/`143`) pass with exit `0`.
  - Observed evidence:
    ```text
    $ python3 -m pytest tests/test_exec_cli.py -v
    collected 29 items
    tests/test_exec_cli.py::TestExecCliHelp::test_top_level_help_lists_exec_in_groups_and_commands PASSED [  3%]
    tests/test_exec_cli.py::TestExecCliHelp::test_exec_help_documents_options_and_examples PASSED [  6%]
    tests/test_exec_cli.py::TestExecCliHelp::test_help_word_translations_for_exec PASSED [ 10%]
    tests/test_exec_cli.py::TestExecCliHelp::test_run_help_preserves_python_import_mode_override PASSED [ 13%]
    tests/test_exec_cli.py::TestExecCliEndToEnd::test_exec_full_workflow_and_downstream_commands PASSED [ 17%]
    tests/test_exec_cli.py::TestExecChildFlagPreservation::test_child_flags_forwarded_verbatim PASSED [ 20%]
    tests/test_exec_cli.py::TestExecChildFlagPreservation::test_preprocess_argv_does_not_rewrite_exec_double_dash_help PASSED [ 24%]
    tests/test_exec_cli.py::TestExecParentRunIdGuard::test_python_child_importing_pubrun_creates_single_run PASSED [ 27%]
    tests/test_exec_cli.py::TestExecParentRunIdGuard::test_nested_pubrun_exec_default_warns_and_creates_one_run PASSED [ 31%]
    tests/test_exec_cli.py::TestExecParentRunIdGuard::test_nested_pubrun_exec_with_flag_creates_linked_child_run PASSED [ 34%]
    tests/test_exec_cli.py::TestExecExitCodesAndSignals::test_child_nonzero_exit_code_propagated PASSED [ 37%]
    tests/test_exec_cli.py::TestExecExitCodesAndSignals::test_missing_executable_exits_127_with_zero_runs PASSED [ 41%]
    tests/test_exec_cli.py::TestExecExitCodesAndSignals::test_directory_as_executable_exits_126_with_zero_runs PASSED [ 44%]
    tests/test_exec_cli.py::TestExecExitCodesAndSignals::test_non_executable_file_exits_126_with_zero_runs PASSED [ 48%]
    tests/test_exec_cli.py::TestExecExitCodesAndSignals::test_invalid_arguments_exit_2_with_zero_runs[missing-cmd..blank-output] (10/10) PASSED [ 51%-82%]
    tests/test_exec_cli.py::TestExecExitCodesAndSignals::test_posix_sigterm_forwarded_and_recorded PASSED [ 86%]
    tests/test_exec_cli.py::TestExecLockOnlyRerun::test_lock_only_exec_rerun_with_sys_argv PASSED [ 89%]
    tests/test_exec_cli.py::TestExecLockOnlyRerun::test_lock_only_exec_rerun_without_sys_argv_no_py_suffix PASSED [ 93%]
    tests/test_exec_cli.py::TestExecLockOnlyRerun::test_lock_only_exec_rerun_without_script_falls_back_to_placeholder PASSED [ 96%]
    tests/test_exec_cli.py::TestExecLockOnlyRerun::test_lock_only_python_rerun_preserved PASSED [100%]
    ============================== 29 passed in 7.53s ==============================
    ```
  - Result: pass

- [x] V-03 validates E-03
  - Required evidence: Pasted diff and Command 5a dash-check output confirming `docs/cli.md`, `docs/architecture.md`, `docs/functional_spec.md`, `docs/manifest.md`, and `README.md` document `pubrun exec` and its manifest/runtime contract with zero Unicode em (`\u2014`) or en (`\u2013`) dashes in added or modified lines (`dash_hits: 0`).
  - Observed evidence:
    - `git diff --stat -- docs/cli.md docs/architecture.md docs/functional_spec.md docs/manifest.md README.md`:
      ```text
       README.md               |  9 +++++++
       docs/architecture.md    |  2 ++
       docs/cli.md             | 65 +++++++++++++++++++++++++++++++++++++++++++------
       docs/functional_spec.md | 21 ++++++++++++++--
       docs/manifest.md        | 44 +++++++++++++++++++++++++--------
       5 files changed, 121 insertions(+), 20 deletions(-)
      ```
    - Updated sections: `docs/cli.md` (global `--no-color`/`--color` pass-through, `### \`exec\`: Wrap Arbitrary Non-Python Executables`, `## Exit Codes` including `126`), `docs/manifest.md` (`run.parent_run_id`/`run_label`, `timing.cpu_time_seconds`, `invocation.entrypoint_type`/`rerun_command`, `### \`invocation.executable\`` with all 8 `container` sub-properties, suppressed `python`/`packages`), `docs/architecture.md` (`exec_wrapper/` and `pubrun exec` under `## 21. System Components` with `PUBRUN_PARENT_RUN_ID` and TTY vs non-TTY session semantics), `docs/functional_spec.md` (`PUBRUN_PARENT_RUN_ID` and `PUBRUN_ALLOW_NESTED` in `10.3`, `11.22 Non-Python Executable Wrapper (\`exec\`)`, `11.23 Global CLI Options and Aliases`), and `README.md` (`## Features` bullet and `### \`pubrun exec\`` under `## CLI Reference`).
    - Command 5a modified-line Unicode em/en dash check (exit 0):
      ```text
      dash_hits: 0
      ```
  - Result: pass

- [x] V-04 validates E-04
  - Required evidence: Pasted runner output of Commands 1, 2, 3, 4, and 5 (5a, 5b, 5c) from `## Required tests / validation` showing all targeted `exec` tests, full `pytest` with coverage `>= 78%`, three-platform `mypy`, `scripts/sanitize_paths.py --check --all`, modified-line dash check (`dash_hits: 0`), fresh-subprocess host-import isolation (`ISOLATED_OK`), and wheel-inclusion check for `pubrun/exec_wrapper/` all exiting `0`.
  - Observed evidence:
    - Command 1 (`python3 -m pytest tests/test_exec_foundation.py ... tests/test_report_subpackage_integrity.py -v -p randomly`, exit 0):
      ```text
      Using --randomly-seed=2706809946
      collected 710 items
      ======================= 710 passed in 131.70s (0:02:11) ========================
      ```
    - Command 2 (`python3 -m pytest tests/ -m "not slow" --cov=src --cov-fail-under=78 -p randomly -n 4`, exit 0):
      ```text
      Using --randomly-seed=3093522990
      4 workers [3257 items]
      TOTAL                                       31570   5009    84%
      Required test coverage of 78% reached. Total coverage: 84.13%
      ======================= 3257 passed in 257.47s (0:04:17) =======================
      ```
    - Command 3 (`python3 -m mypy src/pubrun && python3 -m mypy --platform win32 src/pubrun && python3 -m mypy --platform darwin src/pubrun`, exit 0):
      ```text
      Success: no issues found in 91 source files
      Success: no issues found in 91 source files
      Success: no issues found in 91 source files
      ```
    - Command 4 (`python3 scripts/sanitize_paths.py --check --all`): exited `0` (zero leaks).
    - Command 5a (modified-line dash check): `dash_hits: 0` (exit `0`).
    - Command 5b (fresh-subprocess host-path import isolation): `ISOLATED_OK` (exit `0`).
    - Command 5c (wheel inclusion check; `hatchling` not installed in venv so documented `pyproject.toml` + clean subprocess import fallback executed, exit `0`):
      ```text
      wheel_packages: ['src/pubrun']
      exec_wrapper_files: ['src/pubrun/exec_wrapper/__init__.py', 'src/pubrun/exec_wrapper/identity.py', 'src/pubrun/exec_wrapper/signals.py', 'src/pubrun/exec_wrapper/runner.py']
      EXEC_WRAPPER_IMPORT_OK
      ```
  - Result: pass

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

Execution contract (applies once approved by a human):
1. **Open questions and approval:** This plan is a proposal and must not be executed until `ue4o74`, `0838pf`, and `hnzvdb` are executed and explicit human approval is recorded (`aw ipd set approved bfzzgp --by-human`).
2. **Scope declaration:** `- Scope-Paths:` declares the expected files this plan creates or modifies (`src/pubrun/__main__.py`, `tests/test_exec_cli.py`, `docs/cli.md`, `docs/architecture.md`, `docs/functional_spec.md`, `docs/manifest.md`, `README.md`). Keep changes within this scope; justify any delta at finalization with `--scope-reason` or `--scope-ack`.
3. **Validation honesty (hard requirement):** Every `V-*` item must paste actual runner output from this workspace confirming exit `0` and the required behavior; never claim passing tests or type checks that were not actually run.
4. **Commits and push policy:** Commit only files changed for this plan using `aw commit bfzzgp -- <paths>` (never `git add -A`, bare `git add`, `git commit -a`, or raw `git commit`). Never push, tag, or publish.
5. **Lifecycle finalization:** Finalize this plan to `.aw/records/plans/executed/` only after every `E-*` item is `performed` and every `V-*` item is `pass`. When run under `aw oc run` or `aw agy run`, the runner owns `aw ipd finalize bfzzgp`; when executed manually outside a runner, run `aw ipd finalize bfzzgp`.
