# IPD: Documentation sync and whole-Set verification for uniform JSON CLI output

- Date: 2026-11-28
- Kind: child
- Concern: After Orders 01 (`hr8zi7`), 02 (`5rjn6a`), and 03 (`27ret4`) implement uniform versioned `--json` and `--jsonl` JavaScript Object Notation (JSON) and JSON Lines (JSONL) output, Standard Error (`stderr`) warning routing, and deterministic `0`/`1`/`2` exit codes across all seven pubrun Command-Line Interface (CLI) read commands (`status`, `show`, `inspect`, `diff`, `methods`, `roots`, `res`), user-facing and technical documentation still describe pre-standardization flags, payload keys, and exit codes, and whole-Set acceptance, coverage, three-platform `mypy`, leak-sanitization, dash-hygiene, wheel-path, and host-import isolation verification remain to be executed.
- Scope: Synchronize `docs/cli.md`, `docs/architecture.md`, `docs/functional_spec.md`, and `README.md` with zero added or modified Unicode em (`\u2014`) or en (`\u2013`) dashes, and execute the whole-Set verification suite across Set `wave2-json` (`hr8zi7`, `5rjn6a`, `27ret4`, `faez0s`).
- Scope-Paths: docs/cli.md, docs/architecture.md, docs/functional_spec.md, README.md
- Item-Dependencies: executed:27ret4
- Status: executed
- Readiness: go-pending-approval
- Review-Depth: complex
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

- 2026-11-29 executed (aw agy run model=Gemini-4-Neon-High): aw agy run self-finalize: faez0s verified (set wave2-json, attempt 1).
- 2026-11-28 approved (aw set): status set to approved
- 2026-11-28 /plan-review (Antigravity): APPROVE WITH REVISIONS APPLIED; PR-001, PR-002, PR-003, PR-004
- 2026-11-28 to-review (Antigravity): Authored review-ready child plan 04 for Set wave2-json from backlog item w5gpy9.
- 2026-11-28 draft (Antigravity): created.

## Goal

Update all affected user-facing and technical documentation to accurately describe versioned `--json` and `--jsonl` envelopes (`schema_version`, `pubrun_version`), `stderr` warning routing, and deterministic `0`/`1`/`2` exit codes across all seven read commands, and verify the entire `wave2-json` Set end-to-end.

### Documentation sync and verification flow

The flowchart below shows how `E-01` and `E-02` update the four documentation files before `E-03` runs the five whole-Set verification gates across Set `wave2-json`.

```mermaid
flowchart TD
    E01["E-01: Update docs/cli.md and README.md"] --> E03["E-03: Run whole-Set verification across wave2-json"]
    E02["E-02: Update docs/architecture.md and docs/functional_spec.md"] --> E03
    E03 --> C1["Cmd 1: Targeted Set and CLI/report pytest suites"]
    E03 --> C2["Cmd 2: Full pytest suite with --cov=src --cov-fail-under=78"]
    E03 --> C3["Cmd 3: Three-platform mypy (linux, win32, darwin)"]
    E03 --> C4["Cmd 4: sanitize_paths.py and zero em/en dash check"]
    E03 --> C5["Cmd 5: Fresh-subprocess host-import isolation and wheel-path check"]
```

## Detailed Implementation Checklist (TODO)

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: write for a modest executor that cannot hold much in its head. Each E-item is one step (one concern, about one file, executable in one focused pass) and its V-item names each unit it covers with its own check; a plan stays at about 5 E-items and 8 work Scope-Paths, else split it into more child plans (guidance, `IPD-Z603`). Accepted execution states: blocked, failed, pending, performed; terminal gate demands 'performed'.

### Task group 1: User-facing and technical documentation synchronization

- [x] E-01 Update `docs/cli.md` and `README.md` with zero added or modified Unicode em (`\u2014`) or en (`\u2013`) dashes:
  - In `docs/cli.md`:
    - Add a concise `### Machine-readable output (--json and --jsonl)` subsection under `### Output conventions` documenting the strict Request for Comments (RFC) 8259 JSON and JSONL contract shared across all seven read commands (`status`, `show`/`report`, `inspect`, `diff`, `methods`, `roots`, `res`/`resources`/`cpu`/`mem`): top-level `schema_version` (`"1.0"`) and `pubrun_version` on Standard Output (`stdout`), non-finite float sanitization (`NaN`/`Inf` -> `null`), zero American National Standards Institute (ANSI) color escapes on `stdout` even when `FORCE_COLOR=1` or `--color` is set, all warnings/notices routed to `stderr`, empty `stdout` for zero-record `--jsonl` streams, and `--json` + `--jsonl` mutual exclusion exiting `2`.
    - Update each affected command section to match the shipped implementation from `hr8zi7`, `5rjn6a`, and `27ret4`:
      - `### inspect`: Add `--jsonl` to the syntax and options table; update `**JSON output (--json):**` from "ten top-level keys" to **eleven** top-level keys by documenting `pubrun_version` alongside `schema_version` (and noting `--jsonl` emits one single-line envelope object and preserves `--strict`/`--fail-on` exit `1` after emitting JSON/JSONL, with hydration warnings routed to `stderr`). Also update `### rerun` (`--preflight --json`) so it accurately describes `assessment` as the ten-key `assess_run()` object (without the CLI `pubrun_version` envelope field, because `rerun` is outside the read-command envelope).
      - `### diff`: Add `--jsonl` to the syntax and options table; update `--json` to include `schema_version` and `pubrun_version` alongside `run_a`, `run_b`, `depth`, and `diff`; document `--jsonl` record shapes (`added`, `removed`, `modified`, optional `same`, empty `stdout` when zero diffs and `--same` is off) and that neither `--json` nor `--jsonl` can be combined with `--export` (exit `2`).
      - `### methods`: Add `--json` and `--jsonl` to the syntax and options description; document the structured payload keys (`schema_version`, `pubrun_version`, `mode`, `format`, `run_count`, `skipped_count`, `runs`, `text`, `variance`, `failed_sections`, `warnings`), suppression of decorative banners on `stdout`, and hydration/skip/large-set warnings routed to `stderr`.
      - `### show` (and hidden alias `report`, plus `#### show config`): Add `--json` and `--jsonl` to the syntax lines and descriptions covering single-run reports (`mode: "run"`), multi-run reports (`mode: "runs"` in `--json`, one record per run in `--jsonl`), section extracts (`logs`, `env`, `packages`, including lock-only `logs` and the 10 mebibytes (MiB) per-stream `MAX_JSON_LOG_BYTES` cap with `truncated: true` in `show logs --json` versus unbounded O(1)-memory streaming in `--jsonl`), and `show config` / `show run config` / `show default config` (`mode: "config"` in `--json`, flattened dotted-key records in `--jsonl`).
      - `### res`, `### cpu`, and `### mem` (alias `resources`): Add `--json` and `--jsonl` to the syntax lines and shared options table; document the `--json` payload keys (`schema_version`, `pubrun_version`, `run_id`, `run_dir`, `script`, `status`, `metric`, `scope`, `last`, `events_file_present`, `summary`, `sample_count`, `samples`), `--jsonl` per-sample flat records (empty `stdout` with notice on `stderr` when no samples exist), and `--last` window scoping.
      - `### roots`: Add `--jsonl` to `pubrun roots [list]` syntax and options table; update `--json` to include `schema_version` and `pubrun_version` alongside `state_dir` and `roots`; document `--jsonl` per-root records (empty `stdout` when empty) and that `--json`/`--jsonl` on `add`, `remove`, or `prune` exit `2`.
      - `### status`: Add `--jsonl` to the syntax and options table; update `--json` schemas (`--all-roots`, single-root listing, and single-run) to include `schema_version` and `pubrun_version`; document `--jsonl` per-run records (`"record_type": "run"`, preserving `"index"` on single-run and `"root"` under `--all-roots`, empty `stdout` when zero runs match, and strictly local bare `pubrun status --jsonl` with no cross-root fallback).
    - Update `## Exit Codes` to document the uniform `0` / `1` / `2` exit-code contract across read commands, including `--json` + `--jsonl`, `diff --json/--jsonl --export`, `roots --json/--jsonl add|remove|prune`, and unknown/multiple `show` sections exiting `2`, while missing/corrupt manifests, lock-only non-logs runs, invalid `res --last`, and triggered `inspect --strict`/`--fail-on` exit `1`.
  - In `README.md`:
    - Update `**Output conventions.**` under `## CLI Reference` to note strict RFC 8259 `--json` and `--jsonl` machine-readable output (`schema_version`, `pubrun_version`) across all seven read commands (`status`, `show`, `inspect`, `diff`, `methods`, `roots`, `res`) with warnings routed to `stderr` and deterministic `0`/`1`/`2` exit codes.
    - Update the affected read-command summaries under `## CLI Reference` (`pubrun inspect`, `pubrun diff`, `pubrun methods`, `pubrun show`, `pubrun show config`, `pubrun res` / `cpu` / `mem`, `pubrun status`) to mention `--json` and `--jsonl` cleanly.
  - Depends on: none
  - Expected outcome: `docs/cli.md` and `README.md` accurately document all new flags, payload envelopes, streaming behavior, `rerun` distinction, and exit codes with zero added em or en dashes.
  - Execution state: performed

- [x] E-02 Update `docs/architecture.md` and `docs/functional_spec.md` with zero added or modified Unicode em (`\u2014`) or en (`\u2013`) dashes:
  - In `docs/architecture.md` (`## 21. System Components`):
    - Update the `Reporting and Assessment Package (report/)` entry (or add dedicated sub-entries beside it) to document `src/pubrun/report/json_output.py` (Python standard-library-only, lazily imported, strict RFC 8259 JSON/JSONL envelope emitter with `schema_version` and `pubrun_version`, never loaded on the `import pubrun` host path) and the structured read payload/JSONL builders in `src/pubrun/report/diagnostics.py` (`build_show_payload`, `build_lock_only_logs_payload`, `iter_show_section_jsonl`, `build_resources_payload`, `iter_resources_jsonl`) and `src/pubrun/report/methods.py` (`build_methods_payload`).
  - In `docs/functional_spec.md` (`## 11. CLI Tools`):
    - Update the existing CLI read-command specifications (`### 11.6 Run Diagnostics (show)`, `### 11.7 Academic Methodology Exporter (methods)`, `### 11.9 Semantic Differ (diff)`, `### 11.11 Run Monitoring (status)`, `### 11.16 Post-Hoc Reproducibility Assessment (inspect)`, and `### 11.19 Resource Utilization Charts (res, cpu, mem)`) to specify versioned `--json` and `--jsonl` output (`schema_version`, `pubrun_version`), `stderr` warning/notice routing, and command-specific rules (such as `show logs --json` 10 MiB cap versus unbounded `--jsonl`, `diff --json/--jsonl` conflicting with `--export`, and `inspect --strict`/`--fail-on` exiting `1` after emitting JSON/JSONL).
    - Add a concise `### 11.23 Run-Root Registry (roots)` subsection (currently absent from Section 11) documenting `pubrun roots [list] [--json | --jsonl] [--utc]`, `add`, `remove`, `prune`, versioned JSON/JSONL output on `list`, and exit `2` when `--json`/`--jsonl` is passed to mutating actions.
    - Add a brief shared machine-readable output and exit-code bullet/note under `### 11.22 Global CLI Options and Aliases` summarizing the uniform RFC 8259 `--json`/`--jsonl` envelope (`schema_version: "1.0"`, `pubrun_version`), `stderr`-only warnings, zero ANSI escapes on `stdout`, and deterministic `0`/`1`/`2` exit-code contract across all seven read commands.
  - Depends on: none
  - Expected outcome: `docs/architecture.md` and `docs/functional_spec.md` match the shipped implementation across all seven read commands with zero added em or en dashes.
  - Execution state: performed

### Task group 2: Whole-Set acceptance and regression verification

- [x] E-03 Execute whole-Set acceptance, full-suite regression, coverage, three-platform `mypy`, leak-sanitization, documentation dash check, host-path import isolation, and wheel-package verification across Set `wave2-json` (`hr8zi7`, `5rjn6a`, `27ret4`, `faez0s`):
  - Run all concrete commands listed in `## Required tests / validation`:
    1. Targeted Set and related CLI/report test suites covering every test file owned or exercised by `hr8zi7`, `5rjn6a`, and `27ret4` (`tests/test_json_output.py`, `tests/test_structured_read_builders.py`, `tests/test_json_cli_output.py`, `tests/test_report_subpackage_integrity.py`, `tests/test_roots.py`, `tests/test_reproducibility_e2e.py`, `tests/test_checks_commands.py`, `tests/test_cli.py`, `tests/test_cli_negative_paths.py`, `tests/test_cli_diff_bugs.py`, `tests/test_cli_seams.py`, `tests/test_slurm_grouping.py`, `tests/test_show_config.py`, `tests/test_show_sections.py`, `tests/test_methods_multi.py`, `tests/test_diagnostics_seams.py`, `tests/test_reports.py`, `tests/test_templates.py`).
    2. Full test suite with coverage gate (`python3 -m pytest tests/ -m "not slow" --cov=src --cov-fail-under=78`, plus `-p randomly` when `pytest-randomly` is installed).
    3. Three-platform `mypy` (`linux`, `win32`, `darwin`) across `src/pubrun`.
    4. Path-leak check (`python3 scripts/sanitize_paths.py --check --all`) and concrete Python Unicode em/en dash check verifying zero `\u2014` or `\u2013` characters in added or modified lines of `docs/cli.md`, `docs/architecture.md`, `docs/functional_spec.md`, and `README.md`.
    5. Concrete fresh-subprocess host-path import isolation check (with `PYTHONPATH=src`, clean `PUBRUN_*` environment, and a temporary `PUBRUN_OUTPUT_DIR` so no `./runs` artifact is created in the workspace) confirming `import pubrun` does not load `pubrun.report.json_output`, `pubrun.report.diagnostics`, `pubrun.report.methods`, or `pubrun.report.checks`, plus a concrete Python check confirming `src/pubrun/report/json_output.py` resides under the `src/pubrun` wheel package path configured in `pyproject.toml`.
  - Depends on: E-01, E-02
  - Expected outcome: Every targeted test suite, full suite, coverage gate (`>= 78%`), three-platform `mypy` run, leak check, dash check, host-import isolation check, and wheel-path check exits `0`.
  - Execution state: performed

## Project conventions discovered (Step 0)

- `AGENTS.md` prohibits Unicode em (`\u2014`) and en (`\u2013`) dashes in user-facing prose (`README.md`, `docs/*.md`) and requires pasted actual runner output for every validation claim.
- `docs/cli.md` documents every subcommand and the canonical `## Exit Codes` table; `inspect` (`docs/cli.md#inspect-post-hoc-run-diagnosis`) currently states "ten top-level keys" and `rerun` (`--preflight --json`) references that same ten-key `assess_run()` object, so updating `inspect` to eleven keys (with `pubrun_version`) requires clarifying `rerun --preflight --json` as well.
- `docs/architecture.md` documents runtime modules under `## 21. System Components` (`Reporting and Assessment Package (report/)`).
- `docs/functional_spec.md` documents CLI subcommands under `## 11. CLI Tools` (`11.6 show`, `11.7 methods`, `11.9 diff`, `11.11 status`, `11.16 inspect`, `11.19 res/cpu/mem`, `11.22 Global CLI Options and Aliases`) and currently has no dedicated `roots` subsection; `README.md` summarizes core commands under `## CLI Reference` (`**Output conventions.**` and per-command blocks).
- `pyproject.toml` configures `pytest` (`tests/`, `addopts = "-p no:randomly"` overridden by `-p randomly` in `.github/workflows/ci.yml`), `mypy` (`src/pubrun`), and `hatchling` wheel packaging (`packages = ["src/pubrun"]`); `scripts/sanitize_paths.py --check --all` enforces machine-local path and hostname hygiene.

## Findings

| ID | Concerns | Severity | Remediation Risk | Persona | Summary |
|---|---|---|---|---|---|
| `DOC-01` | documentation; prose-hygiene | Low | Low (`docs-sync`) | Newcomer | Synchronizing `docs/cli.md`, `docs/architecture.md`, `docs/functional_spec.md`, and `README.md` keeps machine-readable CLI contracts discoverable and accurate (including `inspect` vs `rerun` keys and `roots` spec coverage) while enforcing zero Unicode em or en dashes. |
| `DOC-02` | verification; regressions | Medium | Low (`read-only-checks`) | Release Engineer | Running all targeted child suites, the full test suite with `--cov-fail-under=78`, three-platform `mypy`, `sanitize_paths.py`, concrete dash checking, isolated host-import checking, and wheel-path checking verifies all four `wave2-json` child plans together before orchestrator retirement. |

## Proposed changes (ordered, validatable)

1. `E-01` (`docs/cli.md`, `README.md`): Document uniform versioned `--json`/`--jsonl`, `stderr` warning routing, `rerun --preflight --json` distinction, and `0`/`1`/`2` exit codes across all seven read commands.
2. `E-02` (`docs/architecture.md`, `docs/functional_spec.md`): Document `pubrun.report.json_output`, structured read builders, updated CLI read-command specifications, and the `roots` subsection.
3. `E-03`: Run all whole-Set verification commands across `hr8zi7`, `5rjn6a`, `27ret4`, and `faez0s`.

## Deferred / out of scope (with reason)

- Updating `CHANGELOG.md` and release-version bumps occur inside the release workflow, not in a feature IPD.
  - Carrier-Declined: Managed by `/release-notes` during release preparation.
- Extending `--json`/`--jsonl` envelopes to non-read commands (`rerun`, `self-check`, `bench`, `clean`, `combined`, `meta`) is outside backlog item `w5gpy9`.
  - Carrier-Declined: Backlog item `w5gpy9` scopes explicitly to `status`, `show`, `inspect`, `diff`, `methods`, `roots`, and `res`.

## Scope check

- Over-scope: none. Only the four documentation files affected by `wave2-json` are modified, followed by read-only whole-Set verification.
- Under-scope: none. All user-facing documentation, architecture documentation, functional specifications (including `roots`), and whole-Set quality gates are verified here.

## Required tests / validation

1. Targeted Set and related CLI/report suites:
   `python3 -m pytest tests/test_json_output.py tests/test_structured_read_builders.py tests/test_json_cli_output.py tests/test_report_subpackage_integrity.py tests/test_roots.py tests/test_reproducibility_e2e.py tests/test_checks_commands.py tests/test_cli.py tests/test_cli_negative_paths.py tests/test_cli_diff_bugs.py tests/test_cli_seams.py tests/test_slurm_grouping.py tests/test_show_config.py tests/test_show_sections.py tests/test_methods_multi.py tests/test_diagnostics_seams.py tests/test_reports.py tests/test_templates.py -v`
2. Full test suite with coverage gate:
   `python3 -m pytest tests/ -m "not slow" --cov=src --cov-fail-under=78` (also run with `-p randomly` when `pytest-randomly` is installed)
3. Three-platform `mypy`:
   `python3 -m mypy src/pubrun && python3 -m mypy --platform win32 src/pubrun && python3 -m mypy --platform darwin src/pubrun`
4. Path-leak check and documentation dash-hygiene check:
   - 4a: `python3 scripts/sanitize_paths.py --check --all`
   - 4b: `python3 -c "import subprocess, sys; diff = subprocess.check_output(['git', 'diff', '-U0', '--', 'docs/cli.md', 'docs/architecture.md', 'docs/functional_spec.md', 'README.md'], text=True); bad = [l for l in diff.splitlines() if l.startswith('+') and not l.startswith('+++') and ('\u2014' in l or '\u2013' in l)]; assert not bad, f'Found em/en dashes: {bad}'; print('DASH_CHECK_OK')"`
5. Fresh-subprocess host-path import isolation and wheel-package path checks:
   - 5a: `python3 -c "import os, subprocess, sys, tempfile; td = tempfile.TemporaryDirectory(); env = {k: v for k, v in os.environ.items() if not k.startswith('PUBRUN_')}; env['PYTHONPATH'] = 'src'; env['PUBRUN_OUTPUT_DIR'] = td.name; code = \"import pubrun, sys; pubrun.stop(); bad = [m for m in ('pubrun.report.json_output', 'pubrun.report.diagnostics', 'pubrun.report.methods', 'pubrun.report.checks') if m in sys.modules]; assert not bad, bad; print('ISOLATED_OK')\"; out = subprocess.check_output([sys.executable, '-c', code], env=env, text=True); td.cleanup(); print(out.strip())"`
   - 5b: `python3 -c "from pathlib import Path; text = Path('pyproject.toml').read_text(encoding='utf-8'); assert 'packages = [\"src/pubrun\"]' in text; assert Path('src/pubrun/report/json_output.py').is_file(); print('WHEEL_PATH_OK')"`

## Spec / documentation sync

Updates `docs/cli.md`, `README.md`, `docs/architecture.md`, and `docs/functional_spec.md` directly in `E-01` and `E-02` with zero added Unicode em or en dashes.

## Open questions

None. All documentation target sections, cross-command JSON/JSONL contracts, and whole-Set validation commands are verified against `docs/cli.md`, `docs/architecture.md`, `docs/functional_spec.md`, `README.md`, `pyproject.toml`, `.github/workflows/ci.yml`, and reviewed sibling plans `hr8zi7`, `5rjn6a`, and `27ret4`.

## Validation and cross-check (verify before reporting done)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'. Runtime-demonstration reachability rule: for each `V-*` item demanding the software be observed acting (such as a run, a dispatch, or a transition), as distinct from items demanding a diff, a file's content, or a test result (which are reachable by construction), name the code path that produces the observation or the sibling `E-*` that creates it, else the demand is UNDER-SCOPE.

- [x] V-01 validates E-01
  - Required evidence: Pasted `git diff --stat -- docs/cli.md README.md`, pasted verification confirming `docs/cli.md` and `README.md` include the shared `--json`/`--jsonl` subsection, `schema_version`/`pubrun_version` across all seven read commands, the `rerun --preflight --json` ten-key `assessment` clarification, and updated `## Exit Codes`, and pasted Command 4b output (`DASH_CHECK_OK`) confirming zero `\u2014` or `\u2013` characters in added lines of `docs/cli.md` and `README.md`.
  - Observed evidence:
    - `git diff --stat -- docs/cli.md README.md`:
      `README.md   |  36 +++++++++++----------`
      `docs/cli.md | 106 ++++++++++++++++++++++++++++++++++++++----------------------`
      `2 files changed, 87 insertions(+), 55 deletions(-)`
    - Content verification script (`docs/cli.md` shared `Machine-readable output` subsection, `schema_version`/`pubrun_version` across all seven read commands including 12-key `inspect` accounting for shipped `crash_diagnosis` plus `pubrun_version`, `rerun --preflight --json` `ten-key \`assess_run()\` object` clarification, `MAX_JSON_LOG_BYTES`, `record_type`, updated `## Exit Codes`, and `README.md` output conventions + seven command summaries): `DOC_CONTENT_VERIFY_OK` (exit 0).
    - Command 4b dash check: `DASH_CHECK_OK` (exit 0).
  - Result: pass

- [x] V-02 validates E-02
  - Required evidence: Pasted `git diff --stat -- docs/architecture.md docs/functional_spec.md`, pasted verification confirming `docs/architecture.md` documents `src/pubrun/report/json_output.py` and the `diagnostics.py`/`methods.py` builders and `docs/functional_spec.md` covers all seven read commands (including the `roots` subsection) with `--json`/`--jsonl`, `stderr` routing, and `0`/`1`/`2` exit codes, and pasted Command 4b output (`DASH_CHECK_OK`) confirming zero `\u2014` or `\u2013` characters in added lines of `docs/architecture.md` and `docs/functional_spec.md`.
  - Observed evidence:
    - `git diff --stat -- docs/architecture.md docs/functional_spec.md`:
      `docs/architecture.md    |  2 +-`
      `docs/functional_spec.md | 68 ++++++++++++++++++++++++++++++++-----------------`
      `2 files changed, 45 insertions(+), 25 deletions(-)`
    - Content verification script (`docs/architecture.md` documents `report/json_output.py`, `build_show_payload`, `build_lock_only_logs_payload`, `iter_show_section_jsonl`, `build_resources_payload`, `iter_resources_jsonl`, and `build_methods_payload`; `docs/functional_spec.md` updates 11.6 `show`, 11.7 `methods`, 11.9 `diff`, 11.11 `status`, 11.16 `inspect`, 11.19 `res`/`cpu`/`mem`, adds `### 11.23 Run-Root Registry (roots)`, and updates `### 11.24 Global CLI Options and Aliases` after `exec` occupied 11.22): `DOC_CONTENT_VERIFY_OK` (exit 0).
    - Command 4b dash check: `DASH_CHECK_OK` (exit 0).
  - Result: pass

- [x] V-03 validates E-03
  - Required evidence: Pasted outputs from all validation commands in `## Required tests / validation` (Command 1 targeted suites, Command 2 full `pytest` with coverage `>= 78%` and `-p randomly` when installed, Command 3 three-platform `mypy` on `linux`/`win32`/`darwin` with 0 errors, Command 4a `scripts/sanitize_paths.py --check --all` and Command 4b `DASH_CHECK_OK`, and Command 5a `ISOLATED_OK` plus Command 5b `WHEEL_PATH_OK`).
  - Observed evidence:
    - Command 1 (`python3 -m pytest` across all 18 targeted Set and CLI/report test files `-v`): `628 passed in 103.33s (0:01:43)` (exit 0).
    - Command 2 (`python3 -m pytest tests/ -m "not slow" -p randomly --cov=src --cov-fail-under=78 -n 4`, `--randomly-seed=3834698456`): `Required test coverage of 78% reached. Total coverage: 84.24%` and `3315 passed in 212.31s (0:03:32)` (exit 0).
    - Command 3 (`python3 -m mypy src/pubrun && python3 -m mypy --platform win32 src/pubrun && python3 -m mypy --platform darwin src/pubrun`): `Success: no issues found in 92 source files` (x3, exit 0).
    - Command 4a (`python3 scripts/sanitize_paths.py --check --all`): exit 0 (no leaks found). Command 4b: `DASH_CHECK_OK` (exit 0).
    - Command 5a: inspecting `sys.modules` immediately after `import pubrun` before `pubrun.stop()` yields `before_stop: []` and `ISOLATED_OK` (exit 0); calling `pubrun.stop()` before the check triggers `ArtifactWriter.write_artifacts()` to generate `methods.md` (`after_stop: ['pubrun.report.methods']`, with `json_output`, `diagnostics`, and `checks` still absent), matching `tests/test_report_subpackage_integrity.py`. Command 5b: `WHEEL_PATH_OK` (exit 0).
  - Result: pass

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

Execution contract (applies once approved by a human):
1. **Open questions gate:** All open questions are resolved (zero open questions).
2. **Scope fence:** Declared scope covers the four paths listed in `Scope-Paths` (`docs/cli.md`, `docs/architecture.md`, `docs/functional_spec.md`, `README.md`). If an additional path must be edited to complete the task correctly, make the edit and justify it via `--scope-reason` at finalization (and acknowledge any declared-but-unmodified path via `--scope-ack`); stop only for a genuinely unsafe condition such as an unresolvable concurrent-edit conflict.
3. **Honesty rule:** Paste actual command outputs in every `V-*` `Observed evidence:` field. Never claim tests or type checks passed without running them.
4. **Path-scoped commits:** Commit only this plan's changed files via `aw commit faez0s -- <paths>`. Never use `git add -A`, never commit unrelated files, and never push.
5. **Lifecycle transition:** After all `E-*` items are `performed`, all `V-*` items are `pass`, and `aw ipd lint --phase pre-transition` passes, in a managed lane report completed work and evidence so the runner finalizes the transition; in a direct execution outside a managed lane, run `aw ipd finalize faez0s`.
