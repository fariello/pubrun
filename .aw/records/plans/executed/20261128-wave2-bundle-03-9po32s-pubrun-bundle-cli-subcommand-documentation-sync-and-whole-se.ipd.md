# IPD: pubrun bundle CLI subcommand, documentation sync, and whole-Set verification

- Date: 2026-11-28
- Kind: child
- Concern: Orders 01 (`tni9ek`) and 02 (`e2nz8u`) build the share-safety validator, schema-preserving redaction engine, Research Object Crate (RO-Crate) 1.1 JavaScript Object Notation for Linking Data (JSON-LD) builder, and `.zip`/`.tar.gz` exporter and verifier under `src/pubrun/bundle/`, but no `pubrun bundle` Command-Line Interface (CLI) subcommand, CLI documentation, or whole-Set end-to-end verification exists yet.
- Scope: Wire `pubrun bundle` into `src/pubrun/__main__.py` (supporting single-run, multi-run, `--all` + standard filters, `-o/--output`, `--format`, `--ro-crate`, `--license`, `--include-logs`, `--no-events`, `--redact-literal`, `--redact-pattern`, `--verify`, `--force`, and `--json` with deterministic `0`/`1`/`2` exit codes), add end-to-end CLI tests in `tests/test_bundle_cli.py`, synchronize `docs/cli.md`, `docs/architecture.md`, `docs/functional_spec.md`, and `README.md`, and execute the whole-Set test, coverage, three-platform `mypy`, and leak-sanitization verification suite for Set `wave2-bundle`.
- Scope-Paths: src/pubrun/__main__.py, tests/test_bundle_cli.py, docs/cli.md, docs/architecture.md, docs/functional_spec.md, README.md
- Item-Dependencies: executed:tni9ek, executed:e2nz8u
- Status: executed
- Readiness: go-pending-approval
- Review-Depth: complex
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

- 2026-11-29 executed (aw agy run model=Gemini-4-Neon-High): aw agy run self-finalize: 9po32s verified (set wave2-bundle, attempt 1).
- 2026-11-28 approved (aw set): status set to approved
- 2026-11-28 /plan-review (Antigravity): APPROVE WITH REVISIONS APPLIED; PR-001, PR-002, PR-003, PR-004, PR-005, PR-006
- 2026-11-28 to-review (aw set): Authored review-ready child plans for Set wave2-bundle from backlog item 777g1f
- 2026-11-28 draft (Antigravity): created.

## Goal

Expose portable provenance bundle export and standalone archive verification through the `pubrun bundle` CLI subcommand, document the command and share-safety contract across user and technical documentation, and verify the complete `wave2-bundle` feature set end-to-end.

### CLI dispatch and exit-code flow

```mermaid
flowchart TD
    ARGS["pubrun bundle ..."] --> VALIDATE{"Flags compatible, non-empty literals/license/output, valid non-empty-matching --redact-pattern?"}
    VALIDATE -->|"No"| EXIT2["Print error to stderr; exit 2"]
    VALIDATE -->|"Yes"| MODE{"--verify ARCHIVE given?"}
    MODE -->|"Yes"| VRUN["verify_bundle(archive) (e2nz8u)"]
    VRUN --> VOUT{"valid and share_safe?"}
    VOUT -->|"Yes"| VOK["Emit JSON or OK summary to stdout; exit 0"]
    VOUT -->|"No"| VFAIL["If --json emit verify JSON to stdout else findings to stderr (zero raw leaks); exit 1"]
    MODE -->|"No"| SELECT["Resolve positional selectors (deduplicate canonically) or filter_runs (--all or limit=1)"]
    SELECT --> FOUND{"Matched runs non-empty and all have manifest.json?"}
    FOUND -->|"No"| EFAIL["Print error or lock status to stderr (stdout empty); exit 1"]
    FOUND -->|"Yes"| EXPORT["export_bundle(run_dirs, options) (e2nz8u + tni9ek)"]
    EXPORT --> ERES{"Share-safety gate and atomic write succeeded?"}
    ERES -->|"Yes"| EOK["Emit warnings to stderr and JSON or OK summary to stdout; exit 0"]
    ERES -->|"No"| EFAIL
```

## Detailed Implementation Checklist (TODO)

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: write for a modest executor that cannot hold much in its head. Each E-item is one step (one concern, about one file, executable in one focused pass) and its V-item names each unit it covers with its own check; a plan stays at about 5 E-items and 8 work Scope-Paths, else split it into more child plans (guidance, `IPD-Z603`). Accepted execution states: blocked, failed, pending, performed; terminal gate demands 'performed'.

### Task group 1: Wire `pubrun bundle` CLI subcommand

- [x] E-01 Add the `bundle` subparser and `_run_bundle(...)` handler in `src/pubrun/__main__.py`:
  - **Parser registration and help surface:**
    - Register `bundle_parser = subparsers.add_parser("bundle", ...)` with `formatter_class=argparse.RawDescriptionHelpFormatter`, concise `help` and `description`, and an `epilog` containing `Examples:` lines using `{prog_name} bundle ...` (matching `tests/test_cli.py::test_subcommand_help_examples` and preserving `pbr` alias help).
    - Update the top-level `parser` `Command groups:` description in `src/pubrun/__main__.py::main` under `Publish & UI:` to list `bundle` (`methods, bundle, cite, ui (tui/gui), bench`).
    - Define arguments (keeping `--format` and `--force` long-only so `-f` stays `--filter`, matching the `1.4.0` CLI convention):
      - `run_ids`: positional `nargs="*"` (`metavar="RUN"`), accepting zero (single latest matching run), one, or multiple run selectors (recency index, run ID/prefix, directory-name substring, or run directory / `manifest.json` path).
      - `--dir PATH`: override runs directory (`_DIR_HELP`).
      - `-o`, `--output PATH`: destination archive path (defaults to `default_bundle_filename(...)` in the current working directory; expand `~` and `$VAR` when passed).
      - `--format {zip,tar.gz}`: archive format (`default=None`; inferred from `--output` suffix `.tar.gz`/`.tgz` or `.zip`, else `"zip"`).
      - `--ro-crate`: emit RO-Crate 1.1 JSON-LD `ro-crate-metadata.json` at the archive root.
      - `--license ID`: optional Software Package Data Exchange (SPDX) or Uniform Resource Locator (URL) license identifier for the RO-Crate Root Data Entity (requires `--ro-crate` and a non-empty, non-whitespace value, else exit `2`).
      - `--include-logs`: include redacted console logs (`stdout.log`, `stderr.log`, `console.log`) gated by the fail-closed share-safety validator.
      - `--no-events`: omit `events.jsonl` from the bundle.
      - `--all`: bundle all runs matching the standard filter flags (mutually exclusive with explicit positional `run_ids`, exiting `2` on conflict, matching `pubrun status --all-roots`, `pubrun rerun`, and `pubrun diff` usage-error exits).
      - `--redact-literal TEXT` (`action="append"`, repeatable; must be non-empty, else exit `2`) and `--redact-pattern REGEX` (`action="append"`, repeatable; compiled up front with `re.compile`, exiting `2` on `re.error` OR when `compiled.search("") is not None`, matching `tni9ek` empty-match rejection).
      - `--verify ARCHIVE` (`metavar="ARCHIVE"`): standalone read-only archive integrity and share-safety verification mode (expand `~` and `$VAR`; incompatible with `run_ids`, `--all`, `--dir`, `--output`, `--format`, `--ro-crate`, `--license`, `--include-logs`, `--no-events`, `--force`, `--redact-literal`, `--redact-pattern`, and all run-filter flags `-f`, `-F`, `-s`, `-S`, `--older-than`, `--exit-code`, `-n/--limit`, exiting `2` on any incompatible combination).
      - `--force`: overwrite an existing destination archive.
      - `--json` (`dest="as_json"`): emit strict Request for Comments (RFC) 8259 JavaScript Object Notation (JSON) to stdout via `_dump_strict_json(..., indent=2)` while routing all notices, warnings, and errors to stderr.
      - Attach standard run filters via `_add_run_filter_args(bundle_parser)` (including `-n/--limit`).
  - **Handler implementation (`_run_bundle(...)`):**
    - Use lazy imports of `pubrun.bundle.export` (`BundleError`, `BundleExportOptions`, `BundleShareSafetyError`, `export_bundle`, `verify_bundle`) inside `_run_bundle` so unrelated commands incur zero extra import cost.
    - Validate all flag incompatibilities and argument values before touching disk (exit `2` with a clear stderr message on invalid usage):
      - All `--verify` incompatibilities listed above (plus rejecting empty/whitespace `--verify` path).
      - In export mode: reject `--all` with positional `run_ids`; reject run-filter flags (`-f`, `-F`, `-s`, `-S`, `--older-than`, `--exit-code`, `-n/--limit`) when positional `run_ids` are given; reject `-n/--limit` without `--all` (suggesting `--all -n N`); reject `--license` without `--ro-crate` or with blank text; reject empty/whitespace `--output` when explicitly passed; reject empty `--redact-literal`; and compile every `--redact-pattern` rejecting both `re.error` and `compiled.search("") is not None`.
    - **Verification mode (`--verify ARCHIVE`):**
      - Call `result = verify_bundle(Path(expanded_verify_path))` (which never raises on archive, integrity, RO-Crate, or share-safety failures per `e2nz8u`).
      - When `--json` is set, emit `{"schema_version": "1.0", "pubrun_version": __version__, "mode": "verify", **result.to_dict()}` via `_dump_strict_json(..., indent=2)` to stdout for BOTH `result.valid is True` (exit `0`) and `result.valid is False` (exit `1`), keeping stderr free of duplicate noise and stdout pure JSON.
      - Otherwise (human mode), print `_out.ok(...)` to stdout (summarizing format, run count, file count, and RO-Crate status) and exit `0` when `result.valid` is `True`; when `result.valid` is `False`, print `_out.error(...)` plus each safe line from `result.errors` and each finding (`member`, `location`, `rule_id`, `message`, never raw leaked values) to stderr and exit `1`.
    - **Export mode:**
      - Resolve runs via `scan_runs`, `filter_runs`, `_resolve_run_selector_or_path`, `_emit_ambiguous_selector`, `_format_no_runs_error`, and `_safe_resolve_path`:
        - When `run_ids` is empty: call `filter_runs(...)` with `limit=limit` when `--all` is set or `limit=1` when `--all` is not set (catching `ValueError` from `filter_runs` and exiting `1` with stderr error); if no runs match, print `_format_no_runs_error(len(all_runs), output_dir)` to stderr and exit `1`.
        - When `run_ids` is non-empty: resolve each selector via `_resolve_run_selector_or_path(rid, output_dir, runs=all_runs)`, handling `AmbiguousRunSelectorError` via `_emit_ambiguous_selector` + exit `1` and missing runs via `_print_error` + exit `1`; deduplicate repeated selectors pointing to the same canonical directory (`_safe_resolve_path`) in first-seen order while emitting a stderr warning (`_print_warn`).
      - Verify every selected run directory contains a `manifest.json` file (`(r.run_dir / "manifest.json").is_file()`) before calling `export_bundle`: if missing, report the run's live or crashed status from `.pubrun.lock` (`r.status`) when present (suggesting `-s completed` when `--all` is used) or report missing `manifest.json` to stderr and exit `1`.
      - Construct `BundleExportOptions(...)` (aligned with `e2nz8u`: `output_path`, `format`, `ro_crate`, `license_id`, `include_logs`, `include_events=not no_events`, `redact_literals=tuple(...)`, `redact_patterns=tuple(...)`, `force`) and call `export_bundle(run_dirs, options)`.
      - Print any `result.warnings` to stderr via `_print_warn`.
      - Handle failures cleanly without raw tracebacks (stderr only, empty stdout even under `--json`, exit `1`): `BundleShareSafetyError` (print a refusal header stating zero archive file was written, followed by each finding's `member`, `location`, `rule_id`, and `message` from `exc.report.findings`, never echoing raw leaked values), `FileExistsError` (suggesting `--force`), and `(BundleError, ValueError, OSError)`.
      - On success: when `--json` is set, emit `{"schema_version": "1.0", "pubrun_version": __version__, "mode": "export", **result.to_dict()}` via `_dump_strict_json(..., indent=2)` to stdout (carrying `output_path`, `format`, `share_safe`, `share_safety_version`, `ro_crate`, `run_ids`, `file_count`, `total_bytes`, `archive_bytes`, `files`, `warnings`); otherwise print a concise human summary via `_out.ok(...)` to stdout and exit `0`.
  - Wire `elif args.command == "bundle":` in `main()` and confirm `"bundle"` appears in `Command groups:`, sorted `Available core commands`, `_PRIMARY_COMMANDS`, and `subcommands`.
  - Depends on: none
  - Expected outcome: `pubrun bundle` and `pubrun bundle --verify` work with full flag validation, lazy imports, pipe-clean `--json`, leak-free error reporting, and deterministic `0`/`1`/`2` exit codes.
  - Execution state: performed

### Task group 2: End-to-end CLI tests and documentation sync

- [x] E-02 Create `tests/test_bundle_cli.py` testing observable `pubrun bundle` CLI execution end-to-end:
  - Build a clean subprocess helper (mirroring `tests/test_cli.py::run_pubrun`: prepending `src/` to `PYTHONPATH`, stripping ambient `PUBRUN_*` environment variables, and decoding UTF-8 with `errors="replace"`), execute a real tracked Python script in `tmp_path` (producing `manifest.json`, `config.resolved.json`, `events.jsonl`, `methods.md`, and console logs under `pubrun.full`), and invoke `sys.executable -m pubrun bundle` in fresh subprocesses:
    - Help surfaces: `pubrun --help` lists `bundle` in both `Command groups:` (`Publish & UI:`) and `Available core commands`; `pubrun bundle --help` exits `0` and includes `Examples:` with `pubrun bundle`.
    - Single-run default `.zip` export (including `--dir` from an empty working directory) followed by `pubrun bundle --verify <archive>` exiting `0`.
    - `.tar.gz` export (both `--format tar.gz` and suffix inference from `-o out.tar.gz`) with `--ro-crate`, `--license`, `--include-logs`, and `--no-events` (verifying `events.jsonl` is absent when `--no-events` is passed), followed by `--verify` exiting `0` and verifying `ro-crate-metadata.json` is present at archive root.
    - Multi-run export via positional selectors (`pubrun bundle 1 2`, plus duplicate selector deduplication `pubrun bundle 1 1` with stderr warning) and via `--all` with filter flags and limit (`pubrun bundle --all -s completed -n 2`).
    - `--json` mode on both export and `--verify` (both valid `0` and tampered/invalid `1`): stdout parses strictly with `json.loads(..., parse_constant=...)`, includes `schema_version == "1.0"`, `pubrun_version`, `mode` (`"export"` or `"verify"`), `archive_bytes` (on export), and contains zero banners or warnings even with `FORCE_COLOR=1` (warnings go to stderr).
    - Standalone `--verify` failure modes: tampered archive (SHA-256 mismatch), missing archive, and archive containing a leaked secret each exit `1` in both human mode (findings to stderr, zero raw leaked secrets in stdout or stderr) and `--json` mode (structured JSON with `valid is False` on stdout, zero raw leaked secrets).
    - Overwrite protection: second run to the same `-o` exits `1` without `--force` (empty stdout under `--json`) and exits `0` with `--force`.
    - `--redact-literal` and `--redact-pattern` scrub custom project strings before gating; invalid `--redact-pattern`, empty-matching `--redact-pattern` (`""` and `"a*"`), and empty `--redact-literal ""` each exit `2`.
    - Incompatible flag combinations (`--verify` with a run selector, `--verify` with `--dir`, `--verify` with `--redact-literal`, `--verify` with `-s completed`, `--all` with a run selector, positional run selector with `-s completed`, `-n 1` without `--all`, and `--license` without `--ro-crate` or blank `--license`) exit `2`.
    - Missing run, ambiguous selector, invalid `--status` filter value, and run missing `manifest.json` (`.pubrun.lock` only) exit `1` with stderr error and empty stdout under `--json`.
    - Real-gate share-safety failure: invoke `_run_bundle(...)` in-process while monkeypatching `pubrun.bundle.export.redact_manifest_for_bundle` (the seam preserved by `e2nz8u`) to inject a fake secret token and home path, asserting exit `1`, zero archive file written, empty stdout under `--json`, and zero raw secret or home-path strings in stdout or stderr.
  - Depends on: E-01
  - Expected outcome: All tests in `tests/test_bundle_cli.py` pass with exit `0`.
  - Execution state: performed

- [x] E-03 Synchronize user-facing and technical documentation with zero Unicode em (`\u2014`) or en (`\u2013`) dashes in added or modified lines:
  - Update `docs/cli.md`:
    - Add `bundle` to `### Selecting a run` and `### Standard run filters` (noting `-n`/`--limit` applies with `--all`).
    - Add a `### \`bundle\`: Portable Provenance Bundle Export` section (placed alphabetically before `clean`, matching the command list) covering synopsis, run selection and `--all` filters, `.zip`/`.tar.gz` formats, allowlisted bundle layout (`bundle_manifest.json`, `runs/<safe_run_id>/...`, optional `ro-crate-metadata.json`), fail-closed share-safety gate guarantees, `--include-logs`, `--no-events`, `--redact-literal`/`--redact-pattern`, `--verify`, `--json`, and `0`/`1`/`2` exit codes.
  - Update `docs/architecture.md`:
    - Document the generalized bundle share-safety gate and redaction model under `## 19. Redaction Model`.
    - Add the `bundle/` subpackage and `pubrun bundle` entry under `## 21. System Components`.
  - Update `docs/functional_spec.md`:
    - Add a `pubrun bundle` CLI subsection under `## 11. CLI Tools` (before `Global CLI Options and Aliases`) documenting export, standalone verification, and the fail-closed share-safety contract.
    - Add `pubrun bundle` to the hydrating callers list in `### 18.3 Hydration Rules`.
  - Update `README.md`:
    - Add a bullet for portable share-safe provenance bundles in `## Features`.
    - Add a `### \`pubrun bundle\`` subsection under `## CLI Reference` (alphabetically between `### \`pubrun bench\`` and `### \`pubrun clean\``).
  - Depends on: E-01
  - Expected outcome: All four documentation files accurately reflect `pubrun bundle` with zero added Unicode em or en dashes.
  - Execution state: performed

### Task group 3: Whole-Set acceptance, packaging, and regression verification

- [x] E-04 Execute whole-Set acceptance, wheel-inclusion, full-suite regression, coverage, three-platform `mypy`, and leak-sanitization verification across Set `wave2-bundle` (`tni9ek`, `e2nz8u`, `9po32s`):
  - Run Commands 1 through 5 in `## Required tests / validation`:
    1. Targeted bundle, redaction, hydration, subpackage-integrity, CLI, and benchmark share-safety tests (`tests/test_bundle_*.py`, `tests/test_redaction.py`, `tests/test_hpc_hydration_e2e.py`, `tests/test_cli.py`, `tests/test_cli_negative_paths.py`, `tests/test_report_subpackage_integrity.py`, `benchmarks/test_share_safety.py`, plus `-p randomly` when `pytest-randomly` is installed).
    2. Full test suite with coverage threshold (`--cov=src --cov-fail-under=78`, plus `-p randomly` when `pytest-randomly` is installed).
    3. Three-platform `mypy` (`linux`, `win32`, `darwin`).
    4. Path-leak check (`python3 scripts/sanitize_paths.py --check --all`).
    5. Concrete Command 5 checks: (5a) Unicode em/en dash check over added/modified lines in `docs/cli.md`, `docs/architecture.md`, `docs/functional_spec.md`, and `README.md` (`dash_hits: 0`); (5b) wheel-inclusion check verifying `pubrun/bundle/{__init__,share_safety,redact,rocrate,export}.py` are packaged into a built wheel (using `python3 -m build --wheel --no-isolation` or `hatchling.build.build_wheel` into a temporary directory, falling back to `pyproject.toml` wheel-packages verification plus an isolated subprocess import outside the checkout if neither build frontend is installed); and (5c) verifying `git diff main -- src/pubrun/_bench/share_safety.py` is empty.
  - Depends on: E-02, E-03
  - Expected outcome: Every test suite, coverage gate, type check, dash check, leak check, and packaging check exits `0`.
  - Execution state: performed

## Project conventions discovered (Step 0)

- `src/pubrun/__main__.py` registers all subcommands in `main()`, maintains a hardcoded `Command groups:` summary in `parser` (`Publish & UI:` at `src/pubrun/__main__.py::main`), derives `_PRIMARY_COMMANDS` and `subcommands` dynamically from `subparsers.choices`, sorts help output alphabetically via `subparsers._choices_actions`, provides `_add_run_filter_args(...)`, `_resolve_run_selector_or_path(...)`, `_emit_ambiguous_selector(...)`, `_format_no_runs_error(...)`, `_safe_resolve_path(...)`, `_dump_strict_json(...)`, `_print_error(...)`, and `_print_warn(...)`, and lazily imports subcommand implementation modules inside `_run_*` handlers.
- `src/pubrun/__main__.py::_run_status`, `_run_rerun`, and `_run_diff` exit `2` on invalid flag combinations (while `_run_methods_aggregate` exits `1`); `_resolve_run_selector_or_path` returns `RunInfo` even when `manifest.json` is absent (it never raises `RunInProgressOrCrashedError`), so `_run_bundle` must check `(run_dir / "manifest.json").is_file()` explicitly and catch `ValueError` from `filter_runs`.
- `src/pubrun/report/output.py` routes `ok` to stdout and `info`/`warn`/`error`/`debug` to stderr by default; `--json` commands (`status`, `diff`, `inspect`, `rerun --preflight`) emit pure strict JSON to stdout on normal output and route errors to stderr with empty stdout on command failure.
- `AGENTS.md` prohibits Unicode em and en dashes in user-facing prose (`README.md`, `docs/*.md`), and requires actual pasted runner output for every validation claim.
- `pyproject.toml` configures `[tool.hatch.build.targets.wheel] packages = ["src/pubrun"]`, which automatically includes `src/pubrun/bundle/` in built wheels, and Continuous Integration (CI) (`.github/workflows/ci.yml`) runs `pytest tests/ -v -p randomly --cov=src --cov-report=term-missing --cov-fail-under=78`, three-platform `mypy`, and `scripts/sanitize_paths.py --check --all`.

## Findings

| ID | Concerns | Severity | Remediation Risk | Persona | Summary |
|---|---|---|---|---|---|
| `BND-05` | cli-ergonomics; modularity | Medium | Low (`additive-cli`) | Researcher | `src/pubrun/__main__.py` is already large; keeping bundle logic in `src/pubrun/bundle/` and importing it lazily inside `_run_bundle` keeps CLI startup fast and changes to `__main__.py` minimal. |
| `BND-06` | documentation; discoverability | Low | Low (`docs-sync`) | Newcomer | Adding `pubrun bundle` requires updating `docs/cli.md`, `docs/architecture.md`, `docs/functional_spec.md`, and `README.md` together so users discover portable provenance export and share-safety guarantees without stale docs. |

## Proposed changes (ordered, validatable)

1. `E-01` (`src/pubrun/__main__.py`): Add the `bundle` subparser (updating `Command groups:` under `Publish & UI:`), `_run_bundle(...)` handler with strict flag/pattern validation, explicit `manifest.json`/dedup checks, lazy imports of `pubrun.bundle.export`, `e2nz8u`-aligned strict `--json` output for export and `--verify`, leak-free error reporting, and `0`/`1`/`2` exit codes.
2. `E-02` (`tests/test_bundle_cli.py`): Add end-to-end subprocess CLI tests covering help surfaces, `.zip`, `.tar.gz`, `--ro-crate`, `--include-logs`, `--no-events`, `--dir`, multi-run / `--all -n`, `--json`, `--verify` pass and fail paths, `--redact-literal`/`--redact-pattern` (including empty-match exit `2`), `--force`, incompatible flags, real-gate fail-closed refusal via `pubrun.bundle.export.redact_manifest_for_bundle`, and exit codes `0`/`1`/`2`.
3. `E-03` (`docs/cli.md`, `docs/architecture.md`, `docs/functional_spec.md`, `README.md`): Document `pubrun bundle`, its archive layout, RO-Crate 1.1 support, `--verify`, hydration, and fail-closed share-safety guarantees across all affected sections with zero added Unicode em/en dashes.
4. `E-04`: Run the whole-Set verification suite (targeted tests including redaction/hydration/CLI/integrity/benchmark share-safety, full `pytest` with `--cov=src --cov-fail-under=78`, three-platform `mypy`, `scripts/sanitize_paths.py --check --all`, concrete modified-line doc dash check, wheel-content check, and untouched `_bench/share_safety.py` check).

## Deferred / out of scope (with reason)

- Interactive Textual User Interface (TUI) button or modal for triggering `pubrun bundle` inside `pubrun ui` is out of scope for backlog item `777g1f` (which scopes the CLI export, redaction gate, and optional RO-Crate).
  - Carrier-Declined: Not requested by backlog item `777g1f`; CLI export is the primary portable workflow.
- Standardizing `--json` / `--jsonl` envelopes on existing read commands (`status`, `show`, `inspect`, `diff`, `methods`, `roots`, `res`) is tracked separately by backlog item `w5gpy9`.
  - Carrier: w5gpy9

## Scope check

- Over-scope: none. Every listed file directly wires, tests, or documents `pubrun bundle` or verifies the completed `wave2-bundle` Set.
- Under-scope: none. Together with `tni9ek` and `e2nz8u`, every requirement of backlog item `777g1f` is implemented, documented, and verified end-to-end.

## Required tests / validation

1. `python3 -m pytest tests/test_bundle_share_safety.py tests/test_bundle_redact.py tests/test_bundle_rocrate.py tests/test_bundle_export.py tests/test_bundle_cli.py tests/test_redaction.py tests/test_hpc_hydration_e2e.py tests/test_cli.py tests/test_cli_negative_paths.py tests/test_report_subpackage_integrity.py benchmarks/test_share_safety.py -v` (plus `-p randomly` when `pytest-randomly` is installed)
2. `python3 -m pytest tests/ -m "not slow" --cov=src --cov-fail-under=78` (plus `-p randomly` when `pytest-randomly` is installed)
3. `python3 -m mypy src/pubrun && python3 -m mypy --platform win32 src/pubrun && python3 -m mypy --platform darwin src/pubrun`
4. `python3 scripts/sanitize_paths.py --check --all`
5. Concrete documentation dash, wheel-packaging, and benchmark-isolation checks:
   - 5a (modified-line Unicode em/en dash check): `python3 -c 'import subprocess, sys; diff = subprocess.check_output(["git", "diff", "--unified=0", "--", "docs/cli.md", "docs/architecture.md", "docs/functional_spec.md", "README.md"], text=True); hits = [l for l in diff.splitlines() if l.startswith("+") and not l.startswith("+++") and ("\u2014" in l or "\u2013" in l)]; print(f"dash_hits: {len(hits)}"); sys.exit(1 if hits else 0)'`
   - 5b (wheel inclusion check): build a wheel into a temporary directory via `python3 -m build --wheel --no-isolation --outdir <tmp> .` (or `hatchling.build.build_wheel` if `build` is absent; if neither is installed, verify `pyproject.toml` `[tool.hatch.build.targets.wheel]` plus clean subprocess import with `PYTHONPATH=src`) and assert via `zipfile.ZipFile` that `pubrun/bundle/__init__.py`, `pubrun/bundle/share_safety.py`, `pubrun/bundle/redact.py`, `pubrun/bundle/rocrate.py`, and `pubrun/bundle/export.py` are present.
   - 5c (untouched benchmark share-safety check): `git diff main -- src/pubrun/_bench/share_safety.py` (must be empty).

## Spec / documentation sync

- User-facing and technical documentation updated in `E-03`: `docs/cli.md` (`### Selecting a run`, `### Standard run filters`, and `### \`bundle\``), `docs/architecture.md` (`## 19. Redaction Model` and `## 21. System Components`), `docs/functional_spec.md` (`## 11. CLI Tools` and `### 18.3 Hydration Rules`), and `README.md` (`## Features` and `## CLI Reference`).

## Open questions

None. All CLI flag conventions, selector resolution, strict JSON output aligned with `e2nz8u`, empty-pattern validation aligned with `tni9ek`, exit codes, and documentation sections match verified repository patterns in `src/pubrun/__main__.py`, `docs/cli.md`, `docs/architecture.md`, `docs/functional_spec.md`, and `README.md`.

## Validation and cross-check (verify before reporting done)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'. Runtime-demonstration reachability rule: for each `V-*` item demanding the software be observed acting (such as a run, a dispatch, or a transition), as distinct from items demanding a diff, a file's content, or a test result, which are reachable by construction, name the code path that produces the observation or the sibling `E-*` that creates it, else the demand is UNDER-SCOPE.

- [x] V-01 validates E-01
  - Required evidence: Pasted output of fresh-subprocess checks run with `PYTHONPATH=src` and clean `PUBRUN_*` environment showing `python3 -m pubrun --help` (listing `bundle` under `Publish & UI:` and `Available core commands`), `python3 -m pubrun bundle --help` (showing options and `Examples:`), and an end-to-end export of a tracked script's run to both `.zip` and `.tar.gz` with `--ro-crate --json` (including `schema_version`, `pubrun_version`, `mode`, and `archive_bytes`) followed by `python3 -m pubrun bundle --verify <archive> --json` exiting `0` (exercising `src/pubrun/__main__.py::_run_bundle` and `main` wired in `E-01`), plus Command 3 (3-platform `mypy`) exiting `0`.
  - Observed evidence: Fresh-subprocess check with `PYTHONPATH=src` and stripped `PUBRUN_*` exited `0`: `top_help_group: Publish & UI:   methods, bundle, cite, ui (tui/gui), bench`, `top_help_cmd: bundle              Export or verify a portable, fail-closed share-safe`, `bundle_help_has_examples: True`, `export_zip: {"schema_version": "1.0", "pubrun_version": "1.4.0", "mode": "export", "format": "zip", "ro_crate": true, "share_safe": true, "file_count": 6, "archive_bytes": 9741}`, `verify_zip: {"schema_version": "1.0", "pubrun_version": "1.4.0", "mode": "verify", "format": "zip", "valid": true, "share_safe": true, "ro_crate_present": true, "ro_crate_valid": true}`, `export_tar.gz: {"schema_version": "1.0", "pubrun_version": "1.4.0", "mode": "export", "format": "tar.gz", "ro_crate": true, "share_safe": true, "file_count": 6, "archive_bytes": 8323}`, `verify_tar.gz: {"schema_version": "1.0", "pubrun_version": "1.4.0", "mode": "verify", "format": "tar.gz", "valid": true, "share_safe": true, "ro_crate_present": true, "ro_crate_valid": true}`; Command 3 (`python3 -m mypy src/pubrun && python3 -m mypy --platform win32 src/pubrun && python3 -m mypy --platform darwin src/pubrun`) -> `Success: no issues found in 92 source files` x3 (exit `0`).
  - Result: pass

- [x] V-02 validates E-02
  - Required evidence: Pasted runner output of `python3 -m pytest tests/test_bundle_cli.py -v` showing all end-to-end CLI tests (help surfaces, single-run, multi-run, `--dir`, `.zip`, `.tar.gz`, `--ro-crate`, `--include-logs`, `--no-events`, `--verify` pass and fail modes, `--json`, real-gate fail-closed refusal, incompatible flags, and exit codes `0`/`1`/`2`) passing with exit `0`.
  - Observed evidence: `python3 -m pytest tests/test_bundle_cli.py -v` -> `collected 27 items ... 27 passed in 14.36s` (exit `0`, covering help surfaces, single-run default `.zip` with `--dir`, explicit and suffix-inferred `.tar.gz` with `--ro-crate`/`--license`/`--include-logs`/`--no-events`, multi-run positional + duplicate dedup warning + `--all -s completed -n 2`, strict `--json` with `FORCE_COLOR=1`, `--verify` tampered/missing/leaked failures in human and `--json` modes with zero leaked raw values, overwrite protection + `--force`, custom `--redact-literal`/`--redact-pattern` and exit-`2` invalid/empty patterns, 17 incompatible/invalid flag cases exiting `2`, missing/ambiguous/invalid-status/lock-only runs exiting `1`, and in-process real-gate refusal via `pubrun.bundle.export.redact_manifest_for_bundle`).
  - Result: pass

- [x] V-03 validates E-03
  - Required evidence: Pasted diff/check output confirming `docs/cli.md`, `docs/architecture.md`, `docs/functional_spec.md`, and `README.md` document `pubrun bundle`, its archive layout, RO-Crate 1.1 support, `--verify`, hydration, and fail-closed share-safety gate, plus Command 5a returning `dash_hits: 0` with exit `0`.
  - Observed evidence: `git diff --stat -- docs/cli.md docs/architecture.md docs/functional_spec.md README.md` -> `README.md | 10 +++++++`, `docs/architecture.md | 10 ++++++-`, `docs/cli.md | 79 +++++++++++++++++++++++++++++++++++++++++++++++--`, `docs/functional_spec.md | 28 ++++++++++++++++--`, `4 files changed, 121 insertions(+), 6 deletions(-)` (updated `docs/cli.md` Selecting a run, Standard run filters, and `### bundle`; `docs/architecture.md` Sections 19 and 21; `docs/functional_spec.md` Sections 11.22 and 18.3; `README.md` Features and `### pubrun bundle`); Command 5a modified-line em/en dash check -> `dash_hits: 0` (exit `0`).
  - Result: pass

- [x] V-04 validates E-04
  - Required evidence: Pasted runner output of Commands 1, 2, 3, 4, and 5 (5a, 5b, 5c) from `## Required tests / validation` showing all targeted tests, full `pytest` with coverage `>= 78%`, 3-platform `mypy`, `scripts/sanitize_paths.py --check --all`, modified-line dash check (`dash_hits: 0`), wheel-inclusion check for `pubrun/bundle/`, and untouched `src/pubrun/_bench/share_safety.py` exiting `0`.
  - Observed evidence: Command 1 (`python3 -m pytest tests/test_bundle_share_safety.py tests/test_bundle_redact.py tests/test_bundle_rocrate.py tests/test_bundle_export.py tests/test_bundle_cli.py tests/test_redaction.py tests/test_hpc_hydration_e2e.py tests/test_cli.py tests/test_cli_negative_paths.py tests/test_report_subpackage_integrity.py benchmarks/test_share_safety.py -v -p randomly`) -> `Using --randomly-seed=415264256 ... collected 411 items ... 411 passed in 72.67s (0:01:12)` (exit `0`); Command 2 (`python3 -m pytest tests/ -m "not slow" --cov=src --cov-fail-under=78 -p randomly -n 4`) -> `Using --randomly-seed=3285657312 ... 4 workers [3313 items] ... Required test coverage of 78% reached. Total coverage: 83.99% ... 3313 passed in 228.46s (0:03:48)` (exit `0`); Command 3 (`python3 -m mypy src/pubrun && python3 -m mypy --platform win32 src/pubrun && python3 -m mypy --platform darwin src/pubrun`) -> `Success: no issues found in 92 source files` x3 (exit `0`); Command 4 (`python3 scripts/sanitize_paths.py --check --all`) -> exit `0`; Command 5a -> `dash_hits: 0` (exit `0`); Command 5b -> `build_no_isolation_unavailable: ERROR Backend 'hatchling.build' is not available.` fallback confirmed `pyproject_wheel_packages: ['src/pubrun']`, all 5 `src/pubrun/bundle/{__init__,share_safety,redact,rocrate,export}.py` files present, and `isolated_import: ok` outside the checkout (exit `0`); Command 5c (`git diff main -- src/pubrun/_bench/share_safety.py`) -> empty (0 lines, exit `0`).
  - Result: pass

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

Execution contract (applies once approved by a human):
1. **Open questions and approval:** This plan is a proposal and must not be executed until `tni9ek` and `e2nz8u` are executed and explicit human approval is recorded (`aw ipd set approved 9po32s --by-human`).
2. **Scope declaration:** `- Scope-Paths:` declares the expected files this plan creates or modifies (`src/pubrun/__main__.py`, `tests/test_bundle_cli.py`, `docs/cli.md`, `docs/architecture.md`, `docs/functional_spec.md`, `README.md`). Keep changes within this scope; justify any delta at finalization with `--scope-reason` or `--scope-ack`.
3. **Validation honesty (hard requirement):** Every `V-*` item must paste actual runner output from this workspace confirming exit `0` and the required behavior; never claim passing tests or type checks that were not actually run.
4. **Commits and push policy:** Commit only files changed for this plan using `aw commit 9po32s -- <paths>` (never `git add -A`, bare `git add`, `git commit -a`, or raw `git commit`). Never push, tag, or publish.
5. **Lifecycle finalization:** Finalize this plan to `.aw/records/plans/executed/` only after every `E-*` item is `performed` and every `V-*` item is `pass`. When run under `aw oc run` or `aw agy run`, the runner owns `aw ipd finalize 9po32s`; when executed manually outside a runner, run `aw ipd finalize 9po32s`.
