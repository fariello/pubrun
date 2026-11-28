# IPD: Documentation sync and whole-Set verification for uniform JSON CLI output

- Date: 2026-11-28
- Kind: child
- Concern: After Orders 01 (`hr8zi7`), 02 (`5rjn6a`), and 03 (`27ret4`) implement uniform versioned `--json` and `--jsonl` output, Standard Error (`stderr`) warning routing, and deterministic `0`/`1`/`2` exit codes across all seven pubrun read commands (`status`, `show`, `inspect`, `diff`, `methods`, `roots`, `res`), user-facing and technical documentation still describe pre-standardization flags and shapes, and whole-Set acceptance, coverage, three-platform `mypy`, leak-sanitization, and host-import isolation verification remain to be executed.
- Scope: Synchronize `docs/cli.md`, `docs/architecture.md`, `docs/functional_spec.md`, and `README.md` with zero added or modified Unicode em (`\u2014`) or en (`\u2013`) dashes, and execute the whole-Set verification suite across Set `wave2-json` (`hr8zi7`, `5rjn6a`, `27ret4`, `faez0s`).
- Scope-Paths: docs/cli.md, docs/architecture.md, docs/functional_spec.md, README.md
- Item-Dependencies: executed:27ret4
- Status: to-review
- Short-Description: Update CLI, architecture, functional spec, and README documentation and run whole-Set verification for wave2-json
- Work-Kind: feature
- Priority: medium
- From-Backlog: w5gpy9
- Set: wave2-json
- Order: 4
- Highest E allocated: 03
- Author: Antigravity
- Id: faez0s

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md` (`.agents/workflows/technical-writing/technical-writing.md` in a legacy-layout install), including requirement 12 (diagrams).

## Workflow history

- 2026-11-28 to-review (Antigravity): Authored review-ready child plan 04 for Set wave2-json from backlog item w5gpy9.
- 2026-11-28 draft (Antigravity): created.

## Goal

Update all affected user-facing and technical documentation to accurately describe versioned `--json` and `--jsonl` envelopes, `stderr` warning routing, and deterministic `0`/`1`/`2` exit codes across all seven read commands, and verify the entire `wave2-json` Set end-to-end.

### Documentation sync and verification flow

```mermaid
erDiagram
    CLI_DOCS ||--o{ WHOLE_SET_VERIFY : "checked_by"
    README_MD ||--o{ WHOLE_SET_VERIFY : "checked_by"
    ARCH_DOCS ||--o{ WHOLE_SET_VERIFY : "checked_by"
    FUNC_SPEC ||--o{ WHOLE_SET_VERIFY : "checked_by"
```

## Detailed Implementation Checklist (TODO)

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: write for a modest executor that cannot hold much in its head. Each E-item is one step (one concern, about one file, executable in one focused pass) and its V-item names each unit it covers with its own check; a plan stays at about 5 E-items and 8 work Scope-Paths, else split it into more child plans (guidance, `IPD-Z603`). Accepted execution states: blocked, failed, pending, performed; terminal gate demands 'performed'.

### Task group 1: User-facing and technical documentation synchronization

- [ ] E-01 Update `docs/cli.md` and `README.md` with zero added or modified Unicode em (`\u2014`) or en (`\u2013`) dashes:
  - In `docs/cli.md`:
    - Add a short `### Machine-readable output (--json and --jsonl)` subsection under `### Output conventions` documenting the strict Request for Comments (RFC) 8259 JavaScript Object Notation (JSON) and JSON Lines (JSONL) contract shared across all seven read commands (`status`, `show`/`report`, `inspect`, `diff`, `methods`, `roots`, `res`/`resources`/`cpu`/`mem`): top-level `schema_version` (`"1.0"`) and `pubrun_version` on Standard Output (`stdout`), non-finite float sanitization (`NaN`/`Inf` -> `null`), zero American National Standards Institute (ANSI) color escapes on `stdout`, all warnings/notices routed to `stderr`, empty `stdout` for zero-record `--jsonl` streams, and `--json` / `--jsonl` mutual exclusion exiting `2`.
    - Update each command section (`inspect`, `diff`, `methods`, `show`, `res`/`cpu`/`mem`, `roots`, `status`) to list `--json` and `--jsonl` flags, top-level `schema_version` and `pubrun_version` keys, streaming `--jsonl` record shapes, and command-specific conflict rules (`diff --jsonl --export`, `roots --json/--jsonl` limited to `list`, `show logs --json` size cap versus unbounded `--jsonl`).
    - Update `## Exit Codes` to document the uniform `0` / `1` / `2` exit-code contract across read commands, including `--json` + `--jsonl` conflicts exiting `2`.
  - In `README.md`:
    - Add a concise mention under `## CLI Reference` (`Output conventions` and affected read-command summaries) noting versioned `--json` and `--jsonl` machine-readable output (`schema_version`, `pubrun_version`) on read commands with warnings routed to `stderr`.
  - Depends on: none
  - Expected outcome: `docs/cli.md` and `README.md` accurately document all new flags, payload envelopes, streaming behavior, and exit codes with zero added em or en dashes.
  - Execution state: pending

- [ ] E-02 Update `docs/architecture.md` and `docs/functional_spec.md` with zero added or modified Unicode em (`\u2014`) or en (`\u2013`) dashes:
  - In `docs/architecture.md`:
    - Document `src/pubrun/report/json_output.py` (stdlib-only, lazily imported, never loaded on the `import pubrun` host path) and the structured read builders in `report/diagnostics.py` and `report/methods.py` under System Components.
  - In `docs/functional_spec.md`:
    - Update the Command-Line Interface (CLI) read command specifications (`status`, `show`, `inspect`, `diff`, `methods`, `roots`, `res`/`cpu`/`mem`) to record versioned `--json` and `--jsonl` output (`schema_version`, `pubrun_version`), `stderr` warning/notice routing, and deterministic `0`/`1`/`2` exit codes.
  - Depends on: none
  - Expected outcome: `docs/architecture.md` and `docs/functional_spec.md` match the shipped implementation with zero added em or en dashes.
  - Execution state: pending

### Task group 2: Whole-Set acceptance and regression verification

- [ ] E-03 Execute whole-Set acceptance, full-suite regression, coverage, three-platform `mypy`, leak-sanitization, documentation dash check, and fresh-subprocess host-path import isolation verification across Set `wave2-json` (`hr8zi7`, `5rjn6a`, `27ret4`, `faez0s`):
  - Run all five commands listed in `## Required tests / validation`:
    1. Targeted Set and related CLI/report test suites (`tests/test_json_output.py`, `tests/test_structured_read_builders.py`, `tests/test_json_cli_output.py`, `tests/test_report_subpackage_integrity.py`, `tests/test_roots.py`, `tests/test_reproducibility_e2e.py`, `tests/test_checks_commands.py`, `tests/test_cli.py`, `tests/test_cli_negative_paths.py`, `tests/test_cli_diff_bugs.py`, `tests/test_cli_seams.py`, `tests/test_slurm_grouping.py`, `tests/test_show_config.py`, `tests/test_show_sections.py`, `tests/test_methods_multi.py`).
    2. Full test suite with coverage gate (`python3 -m pytest tests/ -m "not slow" --cov=src --cov-fail-under=78`, plus `-p randomly` when `pytest-randomly` is installed).
    3. Three-platform `mypy` (`linux`, `win32`, `darwin`).
    4. Path-leak check (`python3 scripts/sanitize_paths.py --check --all`) and Python check verifying zero Unicode em (`\u2014`) or en (`\u2013`) dashes in added/modified lines of `docs/cli.md`, `docs/architecture.md`, `docs/functional_spec.md`, and `README.md`.
    5. Fresh-subprocess host-path import isolation check confirming `import pubrun` does not load `pubrun.report.json_output` (or `pubrun.report.diagnostics`, `pubrun.report.methods`, `pubrun.report.checks`) and confirming `src/pubrun/report/json_output.py` resides under the `src/pubrun` wheel package path configured in `pyproject.toml`.
  - Depends on: E-01, E-02
  - Expected outcome: Every targeted test suite, full suite, coverage gate (`>= 78%`), three-platform `mypy` run, leak check, dash check, and import-isolation check exits `0`.
  - Execution state: pending

## Project conventions discovered (Step 0)

- `AGENTS.md` prohibits Unicode em (`\u2014`) and en (`\u2013`) dashes in user-facing prose (`README.md`, `docs/*.md`) and requires pasted actual runner output for every validation claim.
- `docs/cli.md` documents every subcommand and the canonical `## Exit Codes` table; `docs/architecture.md` documents `System Components`; `docs/functional_spec.md` specifies per-command CLI behavior; `README.md` summarizes core commands.
- `pyproject.toml` configures `pytest` (`tests/`), `mypy` (`src/pubrun`), and `hatchling` wheel packaging (`packages = ["src/pubrun"]`).

## Findings

| ID | Concerns | Severity | Remediation Risk | Persona | Summary |
|---|---|---|---|---|---|
| `DOC-01` | documentation; prose-hygiene | Low | Low (`docs-sync`) | Newcomer | Synchronizing `docs/cli.md`, `docs/architecture.md`, `docs/functional_spec.md`, and `README.md` keeps machine-readable CLI contracts discoverable and verifiable while enforcing zero Unicode em/en dashes. |
| `DOC-02` | verification; regressions | Medium | Low (`read-only-checks`) | Release Engineer | Running the full test suite with `--cov-fail-under=78`, three-platform `mypy`, `sanitize_paths.py`, and fresh-subprocess import isolation verifies all four `wave2-json` child plans together before orchestrator retirement. |

## Proposed changes (ordered, validatable)

1. `E-01` (`docs/cli.md`, `README.md`): Document uniform versioned `--json`/`--jsonl`, stderr warning routing, and `0`/`1`/`2` exit codes across all seven read commands.
2. `E-02` (`docs/architecture.md`, `docs/functional_spec.md`): Document `pubrun.report.json_output`, structured builders, and updated CLI specifications.
3. `E-03`: Run all five whole-Set verification commands across `hr8zi7`, `5rjn6a`, `27ret4`, and `faez0s`.

## Deferred / out of scope (with reason)

- Updating `CHANGELOG.md` and release-version bumps occur inside the release workflow, not in a feature IPD.
  - Carrier-Declined: Managed by `/release-notes` during release preparation.
- Extending `--json`/`--jsonl` envelopes to non-read commands (`rerun`, `self-check`, `bench`, `clean`, `combined`, `meta`) is outside backlog item `w5gpy9`.
  - Carrier-Declined: Backlog item `w5gpy9` scopes explicitly to `status`, `show`, `inspect`, `diff`, `methods`, `roots`, and `res`.

## Scope check

- Over-scope: none. Only the four documentation files affected by `wave2-json` are modified, followed by read-only whole-Set verification.
- Under-scope: none. All user-facing docs, architecture docs, functional specs, and whole-Set quality gates are verified here.

## Required tests / validation

1. `python3 -m pytest tests/test_json_output.py tests/test_structured_read_builders.py tests/test_json_cli_output.py tests/test_report_subpackage_integrity.py tests/test_roots.py tests/test_reproducibility_e2e.py tests/test_checks_commands.py tests/test_cli.py tests/test_cli_negative_paths.py tests/test_cli_diff_bugs.py tests/test_cli_seams.py tests/test_slurm_grouping.py tests/test_show_config.py tests/test_show_sections.py tests/test_methods_multi.py -v`
2. `python3 -m pytest tests/ -m "not slow" --cov=src --cov-fail-under=78` (plus `-p randomly` when `pytest-randomly` is installed)
3. `python3 -m mypy src/pubrun && python3 -m mypy --platform win32 src/pubrun && python3 -m mypy --platform darwin src/pubrun`
4. `python3 scripts/sanitize_paths.py --check --all` and Unicode em/en dash check (`\u2014`, `\u2013`) on added/modified lines of `docs/cli.md`, `docs/architecture.md`, `docs/functional_spec.md`, and `README.md`
5. Fresh-subprocess host-path import isolation check: `python3 -c "import pubrun, sys; assert 'pubrun.report.json_output' not in sys.modules and 'pubrun.report.diagnostics' not in sys.modules and 'pubrun.report.methods' not in sys.modules; print('ISOLATED_OK')"`

## Spec / documentation sync

Updates `docs/cli.md`, `README.md`, `docs/architecture.md`, and `docs/functional_spec.md` directly in `E-01` and `E-02` with zero added Unicode em or en dashes.

## Open questions

None. All documentation target sections and whole-Set validation commands are verified against `docs/cli.md`, `docs/architecture.md`, `docs/functional_spec.md`, `README.md`, and `pyproject.toml`.

## Validation and cross-check (verify before reporting done)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'. Runtime-demonstration reachability rule: for each `V-*` item demanding the software be observed acting (such as a run, a dispatch, or a transition)—as distinct from items demanding a diff, a file's content, or a test result, which are reachable by construction—name the code path that produces the observation or the sibling `E-*` that creates it, else the demand is UNDER-SCOPE.

- [ ] V-01 validates E-01
  - Required evidence: Pasted `git diff --stat -- docs/cli.md README.md` and pasted Python Unicode em/en dash check output confirming zero `\u2014` or `\u2013` characters in added lines of `docs/cli.md` and `README.md`.
  - Observed evidence:
  - Result: pending

- [ ] V-02 validates E-02
  - Required evidence: Pasted `git diff --stat -- docs/architecture.md docs/functional_spec.md` and pasted Python Unicode em/en dash check output confirming zero `\u2014` or `\u2013` characters in added lines of `docs/architecture.md` and `docs/functional_spec.md`.
  - Observed evidence:
  - Result: pending

- [ ] V-03 validates E-03
  - Required evidence: Pasted outputs from all five validation commands in `## Required tests / validation` (targeted test suites, full `pytest` with coverage `>= 78%`, three-platform `mypy` on `linux`/`win32`/`darwin` with 0 errors, `scripts/sanitize_paths.py --check --all` passing, and fresh-subprocess `ISOLATED_OK` import check).
  - Observed evidence:
  - Result: pending

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

Execution contract (applies once approved by a human):
1. **Open questions gate:** All open questions are resolved (zero open questions).
2. **Scope fence:** Modify only the four paths listed in `Scope-Paths` (`docs/cli.md`, `docs/architecture.md`, `docs/functional_spec.md`, `README.md`). Do not expand scope; if additional edits appear necessary, STOP and report.
3. **Honesty rule:** Paste actual command outputs in every `V-*` `Observed evidence:` field. Never claim tests or type checks passed without running them.
4. **Path-scoped commits:** Commit only this plan's changed files via `aw commit faez0s -- <paths>`. Never use `git add -A`, never commit unrelated files, and never push.
5. **Lifecycle transition:** After all `E-*` items are `performed`, all `V-*` items are `pass`, and `aw ipd lint --phase pre-transition` passes, finalize the plan through `aw ipd finalize faez0s` (or report completed work and evidence so the runner finalizes the transition in a managed lane).
