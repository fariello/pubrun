# IPD: pubrun bundle CLI subcommand, documentation sync, and whole-Set verification

- Date: 2026-11-28
- Kind: child
- Concern: Orders 01 (`tni9ek`) and 02 (`e2nz8u`) build the share-safety validator, schema-preserving redaction engine, Research Object Crate (RO-Crate) 1.1 JavaScript Object Notation for Linking Data (JSON-LD) builder, and `.zip`/`.tar.gz` exporter and verifier under `src/pubrun/bundle/`, but no `pubrun bundle` Command-Line Interface (CLI) subcommand, CLI documentation, or whole-Set end-to-end verification exists yet.
- Scope: Wire `pubrun bundle` into `src/pubrun/__main__.py` (supporting single-run, multi-run, `--all` + standard filters, `-o/--output`, `--format`, `--ro-crate`, `--license`, `--include-logs`, `--no-events`, `--redact-literal`, `--redact-pattern`, `--verify`, `--force`, and `--json` with deterministic `0`/`1`/`2` exit codes), add end-to-end CLI tests in `tests/test_bundle_cli.py`, synchronize `docs/cli.md`, `docs/architecture.md`, `docs/functional_spec.md`, and `README.md`, and execute the whole-Set test, coverage, three-platform `mypy`, and leak-sanitization verification suite for Set `wave2-bundle`.
- Scope-Paths: src/pubrun/__main__.py, tests/test_bundle_cli.py, docs/cli.md, docs/architecture.md, docs/functional_spec.md, README.md
- Item-Dependencies: executed:tni9ek, executed:e2nz8u
- Status: to-review
- Short-Description: Wire pubrun bundle CLI subcommand, synchronize docs, and run end-to-end and full-suite verification
- Work-Kind: feature
- Priority: high
- From-Backlog: 777g1f
- Set: wave2-bundle
- Order: 3
- Highest E allocated: 04
- Author: Antigravity
- Id: 9po32s

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md` (`.agents/workflows/technical-writing/technical-writing.md` in a legacy-layout install), including requirement 12 (diagrams).

## Workflow history

- 2026-11-28 to-review (aw set): Authored review-ready child plans for Set wave2-bundle from backlog item 777g1f
- 2026-11-28 draft (Antigravity): created.

## Goal

Expose portable provenance bundle export and standalone archive verification through the `pubrun bundle` CLI subcommand, document the command and share-safety contract across user and technical docs, and verify the complete `wave2-bundle` feature set end-to-end.

### CLI dispatch and exit-code flow

```mermaid
flowchart TD
    ARGS["pubrun bundle ..."] --> VALIDATE{"Flags and --redact-pattern valid?"}
    VALIDATE -->|"No"| EXIT2["Print error to stderr; exit 2"]
    VALIDATE -->|"Yes"| MODE{"--verify ARCHIVE given?"}
    MODE -->|"Yes"| VRUN["verify_bundle(archive) (e2nz8u)"]
    VRUN --> VOUT{"valid and share_safe?"}
    VOUT -->|"Yes"| EXIT0["Emit JSON or OK summary; exit 0"]
    VOUT -->|"No"| EXIT1["Emit findings/errors (zero raw leaks); exit 1"]
    MODE -->|"No"| SELECT["Resolve run selectors or --all + filters"]
    SELECT --> FOUND{"All runs found with manifest.json?"}
    FOUND -->|"No"| EXIT1
    FOUND -->|"Yes"| EXPORT["export_bundle(run_dirs, options) (e2nz8u + tni9ek)"]
    EXPORT --> ERES{"Share-safety gate and atomic write succeeded?"}
    ERES -->|"Yes"| EXIT0
    ERES -->|"No"| EXIT1
```

## Detailed Implementation Checklist (TODO)

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: write for a modest executor that cannot hold much in its head. Each E-item is one step (one concern, about one file, executable in one focused pass) and its V-item names each unit it covers with its own check; a plan stays at about 5 E-items and 8 work Scope-Paths, else split it into more child plans (guidance, `IPD-Z603`). Accepted execution states: blocked, failed, pending, performed; terminal gate demands 'performed'.

### Task group 1: Wire `pubrun bundle` CLI subcommand

- [ ] E-01 Add the `bundle` subparser and `_run_bundle(...)` handler in `src/pubrun/__main__.py`:
  - Register `bundle_parser = subparsers.add_parser("bundle", ...)` with clear help, description, examples, and arguments:
    - `run_ids`: positional `nargs="*"` (`metavar="RUN"`), accepting zero (latest matching run), one, or multiple run selectors (recency index, run ID/prefix, or run directory path).
    - `--dir PATH`: override runs directory (`_DIR_HELP`).
    - `-o`, `--output PATH`: destination archive path (defaults to `default_bundle_filename(...)` in the current working directory).
    - `--format {zip,tar.gz}`: archive format (`default=None`; inferred from `--output` suffix `.tar.gz`/`.tgz` or `.zip`, else `"zip"`).
    - `--ro-crate`: emit RO-Crate 1.1 JSON-LD `ro-crate-metadata.json` at the archive root.
    - `--license ID`: optional Software Package Data Exchange (SPDX) or Uniform Resource Locator (URL) license identifier for the RO-Crate Root Data Entity (requires `--ro-crate`, else exit `2`).
    - `--include-logs`: include redacted console logs (`stdout.log`, `stderr.log`, `console.log`) gated by the fail-closed share-safety validator.
    - `--no-events`: omit `events.jsonl` from the bundle.
    - `--all`: bundle all runs matching the standard filter flags (mutually exclusive with explicit positional `run_ids` -> exit `2`, matching `pubrun methods --all`).
    - `--redact-literal TEXT` (`action="append"`, repeatable) and `--redact-pattern REGEX` (`action="append"`, repeatable; compiled up front with `re.compile`, exiting `2` on `re.error`).
    - `--verify ARCHIVE` (`metavar="ARCHIVE"`): standalone read-only archive integrity and share-safety verification mode (incompatible with `run_ids`, `--all`, `--output`, `--format`, `--ro-crate`, `--license`, `--include-logs`, `--no-events`, `--force` -> exit `2`).
    - `--force`: overwrite an existing destination archive.
    - `--json` (`dest="as_json"`): emit strict RFC 8259 JavaScript Object Notation (JSON) to stdout (`schema_version`, `pubrun_version`, and command result fields via `_dump_strict_json`) while routing all notices, warnings, and errors to stderr.
    - Attach standard run filters via `_add_run_filter_args(bundle_parser)`.
  - Implement `_run_bundle(...)` using lazy imports of `pubrun.bundle.export` so unrelated commands incur zero extra import cost:
    - Validate flag incompatibilities and `--redact-pattern` regular expressions before touching disk (exit `2` on invalid usage).
    - In `--verify` mode, run `verify_bundle(Path(verify_path))`; emit strict JSON on stdout when `--json` is set or human status (`_out.ok` / `_out.error` + safe finding lines) otherwise; exit `0` if `result.valid` else `1`.
    - In export mode, resolve runs via existing `_resolve_run_selector_or_path`, `scan_runs`, `filter_runs`, and `_emit_ambiguous_selector` helpers (matching `_run_combined`); reject missing runs, ambiguous selectors, and runs without `manifest.json` (`RunInProgressOrCrashedError`) with stderr error and exit `1`.
    - Call `export_bundle(...)`; print hydration or export warnings to stderr; handle `BundleShareSafetyError` (reporting only member, location, rule_id, and safe message, never raw leaked values), `FileExistsError` (suggesting `--force`), and `BundleError` with exit `1`.
    - When `--json` is set, emit strict RFC 8259 JSON to stdout (`schema_version`, `pubrun_version`, `mode`, `output_path`, `format`, `share_safe`, `share_safety_version`, `ro_crate`, `run_ids`, `file_count`, `total_bytes`, `files`, `warnings`); otherwise print a concise human summary and exit `0`.
  - Wire `elif args.command == "bundle":` in `main()` and confirm `"bundle"` appears automatically in sorted `pubrun --help` and `_PRIMARY_COMMANDS`.
  - Depends on: none
  - Expected outcome: `pubrun bundle` and `pubrun bundle --verify` work with full flag validation, lazy imports, pipe-clean `--json`, and deterministic `0`/`1`/`2` exit codes.
  - Execution state: pending

### Task group 2: End-to-end CLI tests and documentation sync

- [ ] E-02 Create `tests/test_bundle_cli.py` testing observable `pubrun bundle` CLI execution end-to-end:
  - Execute a real tracked Python script in `tmp_path` (producing `manifest.json`, `config.resolved.json`, `events.jsonl`, `methods.md`, and console logs under `pubrun.full`) and invoke `sys.executable -m pubrun bundle` in fresh subprocesses:
    - Single-run default `.zip` export followed by `pubrun bundle --verify <archive>` exiting `0`.
    - `.tar.gz` export (both `--format tar.gz` and suffix inference from `-o out.tar.gz`) with `--ro-crate`, `--license`, and `--include-logs`, followed by `--verify` exiting `0` and verifying `ro-crate-metadata.json` is present at archive root.
    - Multi-run export via positional selectors (`pubrun bundle 1 2`) and via `--all` with filter flags (`pubrun bundle --all -s completed`).
    - `--json` mode on both export and `--verify`: stdout parses strictly with `json.loads(..., parse_constant=...)`, includes `schema_version` and `pubrun_version`, and contains zero banners or warnings (warnings go to stderr).
    - Overwrite protection: second run to the same `-o` exits `1` without `--force` and exits `0` with `--force`.
    - `--redact-literal` and `--redact-pattern` scrub custom project strings before gating; invalid `--redact-pattern` exits `2`.
    - Incompatible flag combinations (`--verify` with a run selector, `--all` with a run selector, `--license` without `--ro-crate`) exit `2`.
    - Missing run, ambiguous selector, and run missing `manifest.json` (`.pubrun.lock` only) exit `1`.
    - Simulated share-safety gate failure (via unit-level `_run_bundle` seam monkeypatching `export_bundle` or `redact_manifest_for_bundle`) exits `1`, writes no archive file, and prints zero raw secret values to stdout or stderr.
  - Depends on: E-01
  - Expected outcome: All tests in `tests/test_bundle_cli.py` pass with exit `0`.
  - Execution state: pending

- [ ] E-03 Synchronize user-facing and technical documentation with zero Unicode em (`\u2014`) or en (`\u2013`) dashes in added or modified lines:
  - Update `docs/cli.md` with a `### \`bundle\`: Portable Provenance Bundle Export` section covering synopsis, run selection and `--all` filters, `.zip`/`.tar.gz` formats, allowlisted bundle layout (`bundle_manifest.json`, `runs/<run_id>/...`, optional `ro-crate-metadata.json`), fail-closed share-safety gate guarantees, `--include-logs`, `--redact-literal`/`--redact-pattern`, `--verify`, `--json`, and `0`/`1`/`2` exit codes.
  - Update `docs/architecture.md` to add `bundle/` under System Components and document the generalized bundle share-safety gate under Redaction Model.
  - Update `docs/functional_spec.md` to document the `pubrun bundle` export and verification command and its fail-closed share-safety contract.
  - Update `README.md` to include `pubrun bundle` in the CLI overview where commands are summarized.
  - Depends on: E-01
  - Expected outcome: All four documentation files accurately reflect `pubrun bundle` with zero added Unicode em or en dashes.
  - Execution state: pending

### Task group 3: Whole-Set acceptance, packaging, and regression verification

- [ ] E-04 Execute whole-Set acceptance, wheel-inclusion, full-suite regression, coverage, three-platform `mypy`, and leak-sanitization verification across Set `wave2-bundle` (`tni9ek`, `e2nz8u`, `9po32s`):
  - Run Commands 1 through 5 in `## Required tests / validation`:
    1. Targeted bundle, redaction, hydration, subpackage-integrity, CLI, and benchmark share-safety tests (including `-p randomly` when `pytest-randomly` is installed).
    2. Full test suite with coverage threshold (`--cov=src --cov-fail-under=78`).
    3. Three-platform `mypy` (`linux`, `win32`, `darwin`).
    4. Path-leak check (`python3 scripts/sanitize_paths.py --check --all`) and Unicode em/en dash check on modified documentation lines.
    5. Verify `pubrun/bundle/` modules (`__init__.py`, `share_safety.py`, `redact.py`, `rocrate.py`, `export.py`) are packaged cleanly when building a wheel (or verify `hatchling` wheel listing if `build` is installed; otherwise verify via `pyproject.toml` wheel packages check + clean subprocess import outside checkout) and verify `git diff main -- src/pubrun/_bench/share_safety.py` is empty.
  - Depends on: E-02, E-03
  - Expected outcome: Every test suite, coverage gate, type check, dash check, leak check, and packaging check exits `0`.
  - Execution state: pending

## Project conventions discovered (Step 0)

- `src/pubrun/__main__.py` registers all subcommands in `main()`, derives `_PRIMARY_COMMANDS` and `subcommands` dynamically from `subparsers.choices`, sorts help output alphabetically via `subparsers._choices_actions`, provides `_add_run_filter_args(...)`, `_resolve_run_selector_or_path(...)`, `_emit_ambiguous_selector(...)`, `_dump_strict_json(...)`, `_print_error(...)`, and `_print_warn(...)`, and lazily imports subcommand implementation modules inside `_run_*` handlers.
- `src/pubrun/__main__.py::_run_combined` and `_run_methods_aggregate` establish the selector and `--all` + filter resolution conventions (`--all` incompatible with positional run selectors; empty selector defaults to latest matching run).
- `AGENTS.md` prohibits Unicode em and en dashes in user-facing prose (`README.md`, `docs/*.md`), and requires actual pasted runner output for every validation claim.
- `pyproject.toml` configures `[tool.hatch.build.targets.wheel] packages = ["src/pubrun"]`, which automatically includes `src/pubrun/bundle/` in built wheels, and CI runs `pytest tests/ -v -p randomly --cov=src --cov-fail-under=78`, three-platform `mypy`, and `scripts/sanitize_paths.py --check --all`.

## Findings

| ID | Concerns | Severity | Remediation Risk | Persona | Summary |
|---|---|---|---|---|---|
| `BND-05` | cli-ergonomics; modularity | Medium | Low (`additive-cli`) | Researcher | `src/pubrun/__main__.py` is already large; keeping bundle logic in `src/pubrun/bundle/` and importing it lazily inside `_run_bundle` keeps CLI startup fast and changes to `__main__.py` minimal. |
| `BND-06` | documentation; discoverability | Low | Low (`docs-sync`) | Newcomer | Adding `pubrun bundle` requires updating `docs/cli.md`, `docs/architecture.md`, `docs/functional_spec.md`, and `README.md` together so users discover portable provenance export and share-safety guarantees without stale docs. |

## Proposed changes (ordered, validatable)

1. `E-01` (`src/pubrun/__main__.py`): Add the `bundle` subparser, `_run_bundle(...)` handler, lazy imports of `pubrun.bundle.export`, strict `--json` output, `--verify` mode, and `0`/`1`/`2` exit codes.
2. `E-02` (`tests/test_bundle_cli.py`): Add end-to-end subprocess CLI tests covering `.zip`, `.tar.gz`, `--ro-crate`, `--include-logs`, multi-run / `--all`, `--json`, `--verify`, `--redact-literal`/`--redact-pattern`, `--force`, fail-closed refusal, and exit codes.
3. `E-03` (`docs/cli.md`, `docs/architecture.md`, `docs/functional_spec.md`, `README.md`): Document `pubrun bundle`, its archive layout, RO-Crate 1.1 support, `--verify`, and fail-closed share-safety guarantees with zero added Unicode em/en dashes.
4. `E-04`: Run the whole-Set verification suite (targeted tests, full `pytest` with `--cov=src --cov-fail-under=78`, three-platform `mypy`, `scripts/sanitize_paths.py --check --all`, doc dash check, and wheel-content check).

## Deferred / out of scope (with reason)

- Interactive Textual User Interface (TUI) button or modal for triggering `pubrun bundle` inside `pubrun ui` is out of scope for backlog item `777g1f` (which scopes the CLI export, redaction gate, and optional RO-Crate).
  - Carrier-Declined: Not requested by backlog item `777g1f`; CLI export is the primary portable workflow.
- Standardizing `--json` / `--jsonl` envelopes on existing read commands (`status`, `show`, `inspect`, `diff`, `methods`, `roots`, `res`) is tracked separately by backlog item `w5gpy9`.
  - Carrier: w5gpy9

## Scope check

- Over-scope: none. Every listed file directly wires, tests, or documents `pubrun bundle` or verifies the completed `wave2-bundle` Set.
- Under-scope: none. Together with `tni9ek` and `e2nz8u`, every requirement of backlog item `777g1f` is implemented, documented, and verified end-to-end.

## Required tests / validation

1. `python3 -m pytest tests/test_bundle_share_safety.py tests/test_bundle_redact.py tests/test_bundle_rocrate.py tests/test_bundle_export.py tests/test_bundle_cli.py tests/test_cli.py tests/test_report_subpackage_integrity.py benchmarks/test_share_safety.py -v`
2. `python3 -m pytest tests/ -m "not slow" --cov=src --cov-fail-under=78` (plus `-p randomly` when `pytest-randomly` is installed)
3. `python3 -m mypy src/pubrun && python3 -m mypy --platform win32 src/pubrun && python3 -m mypy --platform darwin src/pubrun`
4. `python3 scripts/sanitize_paths.py --check --all`
5. Unicode em/en dash check across modified lines of `docs/cli.md`, `docs/architecture.md`, `docs/functional_spec.md`, and `README.md`, plus wheel-inclusion check for `pubrun/bundle/`.

## Spec / documentation sync

- User-facing and technical documentation updated in `E-03`: `docs/cli.md`, `docs/architecture.md`, `docs/functional_spec.md`, and `README.md`.

## Open questions

None. All CLI flag conventions, selector resolution, strict JSON output, exit codes, and documentation sections match verified repository patterns in `src/pubrun/__main__.py` and `docs/cli.md`.

## Validation and cross-check (verify before reporting done)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'. Runtime-demonstration reachability rule: for each `V-*` item demanding the software be observed acting (such as a run, a dispatch, or a transition)—as distinct from items demanding a diff, a file's content, or a test result, which are reachable by construction—name the code path that produces the observation or the sibling `E-*` that creates it, else the demand is UNDER-SCOPE.

- [ ] V-01 validates E-01
  - Required evidence: Pasted output of `python3 -m pubrun bundle --help` showing the `bundle` subcommand options (`--output`, `--format`, `--ro-crate`, `--include-logs`, `--redact-literal`, `--redact-pattern`, `--verify`, `--json`, `--force`) and a fresh-subprocess end-to-end run exporting a tracked script's run to both `.zip` and `.tar.gz` with `--ro-crate --json` followed by `python3 -m pubrun bundle --verify <archive> --json` exiting `0` (exercising `src/pubrun/__main__.py::_run_bundle` wired in `E-01`), plus Command 3 (3-platform `mypy`) exiting `0`.
  - Observed evidence:
  - Result: pending

- [ ] V-02 validates E-02
  - Required evidence: Pasted runner output of `python3 -m pytest tests/test_bundle_cli.py -v` showing all end-to-end CLI tests (single-run, multi-run, `.zip`, `.tar.gz`, `--ro-crate`, `--include-logs`, `--verify`, `--json`, fail-closed refusal, and exit codes `0`/`1`/`2`) passing with exit `0`.
  - Observed evidence:
  - Result: pending

- [ ] V-03 validates E-03
  - Required evidence: Pasted diff/check output confirming `docs/cli.md`, `docs/architecture.md`, `docs/functional_spec.md`, and `README.md` document `pubrun bundle`, its archive layout, RO-Crate 1.1 support, `--verify`, and fail-closed share-safety gate with zero Unicode em (`\u2014`) or en (`\u2013`) dashes in added/modified lines (`dash_hits: 0`).
  - Observed evidence:
  - Result: pending

- [ ] V-04 validates E-04
  - Required evidence: Pasted runner output of Commands 1, 2, 3, 4, and 5 from `## Required tests / validation` showing all targeted bundle tests, full `pytest` with coverage `>= 78%`, 3-platform `mypy`, `scripts/sanitize_paths.py --check --all`, wheel-inclusion check for `pubrun/bundle/`, and untouched `src/pubrun/_bench/share_safety.py` exiting `0`.
  - Observed evidence:
  - Result: pending

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

Execution contract (applies once approved by a human):
1. **Open questions and approval:** This plan is a proposal and must not be executed until `tni9ek` and `e2nz8u` are executed and explicit human approval is recorded (`aw ipd set approved 9po32s --by-human`).
2. **Scope declaration:** `- Scope-Paths:` declares the expected files this plan creates or modifies (`src/pubrun/__main__.py`, `tests/test_bundle_cli.py`, `docs/cli.md`, `docs/architecture.md`, `docs/functional_spec.md`, `README.md`). Keep changes within this scope; justify any delta at finalization with `--scope-reason` or `--scope-ack`.
3. **Validation honesty (hard requirement):** Every `V-*` item must paste actual runner output from this workspace confirming exit `0` and the required behavior; never claim passing tests or type checks that were not actually run.
4. **Commits and push policy:** Commit only files changed for this plan using `aw commit 9po32s -- <paths>` (never `git add -A`, bare `git add`, `git commit -a`, or raw `git commit`). Never push, tag, or publish.
5. **Lifecycle finalization:** Finalize this plan to `.aw/records/plans/executed/` only after every `E-*` item is `performed` and every `V-*` item is `pass`. When run under `aw oc run` or `aw agy run`, the runner owns `aw ipd finalize 9po32s`; when executed manually outside a runner, run `aw ipd finalize 9po32s`.
