# IPD: Improve CLI prompt/filter consistency, typo suggestions, and Python API diff ergonomics

- Date: 2026-11-28
- Kind: child
- Concern: ui-ux
- Scope: CLI ergonomics, prompt/warning consistency, and Python API `diff()` usability (`src/pubrun/`)
- Scope-Paths: src/pubrun/__main__.py, src/pubrun/status.py, src/pubrun/report/diagnostics.py, src/pubrun/core.py, tests/test_cli_negative_paths.py, tests/test_cli_seams.py, tests/test_combined.py, tests/test_explicit_api.py
- Item-Dependencies: executed:ycln5u
- Status: to-review
- Review-Depth: standard
- Work-Kind: feature
- Priority: medium
- Set: a1128-uiux
- Order: 3
- Highest E allocated: 05
- Author: Antigravity
- Id: 26vvpj

## Workflow history

- 2026-11-29 to-review (aw set): demoted reviewed -> to-review: gemini-4-neon-low was not good enough gemini-4-neon-high said so.
- 2026-11-29 /plan-review (Gemini 4 Neon (Low)): APPROVE WITH REVISIONS APPLIED; PR-001, PR-002, PR-003, PR-004
- 2026-11-29 /askme (Antigravity): resolved OQ-01 by user decision (reject positional `RUN` + run-filter flags with exit code `2` and an error message, matching `pubrun bundle`, `status --job`, and `status --all-roots`); updated `E-02`, proposed changes, and `V-02`/`V-05` accordingly.
- 2026-11-28 /assess ui-ux (Antigravity): assessed; proposed 7 changes (`UX-10` through `UX-16`).

## Goal

Make `pubrun` command-line interface (CLI) errors, interactive prompts, filter conflict checks, flag choices, and warning prefixes predictable across all subcommands, improve `pubrun.diff()` Python API ergonomics for `Path` and direct `manifest.json` arguments, and run whole-Set verification for `a1128-uiux`.

```mermaid
flowchart TD
    CLI[pubrun CLI invocation] --> P{Parse subcommand}
    P -->|Unknown| T[Sort primary commands + difflib suggestion]
    P -->|Interactive cmd on non-TTY| N[Fail closed with exit 1 + actionable flag hint]
    P -->|Positional RUN + filter flags| W[Fail closed with exit 2 + error message]
    P -->|pubrun exec --file-level| F[Accept sample_hash alongside existing levels]
    API[pubrun.diff Python API] --> A[Accept str or os.PathLike + run dir or manifest.json]
```

## Detailed Implementation Checklist (TODO)

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Accepted execution states: blocked, failed, pending, performed; terminal gate demands 'performed'.

### Task group 1: CLI typo suggestions and non-TTY prompt consistency (`UX-11`, `UX-12`)

- [ ] E-01 Sort `_PRIMARY_COMMANDS` alphabetically with `difflib` close-match suggestions in `_SubcommandAwareArgumentParser.error()`, and fail closed with actionable guidance on non-TTY interactive prompts in `_run_clean`, `_run_combined`, and `--create-config` in `src/pubrun/__main__.py`.
  - Depends on: none
  - Expected outcome: Mistyping a command (such as `pubrun stats`) prints `"Did you mean: status?"` and an alphabetical primary-command list; running `pubrun clean` (without `--yes`/`--dry-run`), `pubrun combined` (>250 MB without `-y`), or `pubrun --create-config` (without a destination) on non-TTY stdin prints a clear `[ERROR]` message naming the non-interactive flag and exits `1` (matching `pubrun roots prune`), while direct Python calls to `clean_runs()` retain existing `EOFError` handling.
  - Execution state: pending

### Task group 2: Filter conflict rejection, `--file-level sample_hash`, and canonical warning/table consistency (`UX-10`, `UX-13`, `UX-15`)

- [ ] E-02 Reject conflicting filter flags with an error message and exit code `2` when an explicit positional `RUN` selector is passed (`status`, `show`, `inspect`, `rerun`, `methods`, `res`/`cpu`/`mem`), add `"sample_hash"` to `pubrun exec --file-level` choices, route `--show-config` and `_run_combined` warnings through `_out.warn()`, and align `clean_runs` confirmation table formatting in `src/pubrun/__main__.py` and `src/pubrun/status.py`.
  - Depends on: E-01
  - Expected outcome: Passing both an explicit `RUN` and any filter flag (`-f`, `-F`, `-s`, `-S`, `--older-than`, `--exit-code`, `-n`) prints an `[ERROR]` line to `stderr` explaining the conflict and exits with code `2` before doing work (matching `pubrun bundle`, `status --job`, and `status --all-roots`); `pubrun exec --file-level sample_hash -- ...` is accepted and records sampled hashes; `--show-config` and `_run_combined` emit canonical `[WARN ]` prefixes via `_out.warn()`; and `clean_runs` confirmation output uses the same right-aligned columns as its candidate table.
  - Execution state: pending

### Task group 3: Duration whitespace/help parity and Python API `pubrun.diff()` ergonomics (`UX-14`, `UX-16`)

- [ ] E-03 Accept optional whitespace between value and unit in `parse_duration` (`src/pubrun/report/diagnostics.py`) and clarify bare-number units in `--last` help text (`src/pubrun/__main__.py`).
  - Depends on: E-02
  - Expected outcome: `parse_duration("10 m")` parses identically to `parse_duration("10m")` (matching `_parse_older_than_days`), bare numbers preserve their existing seconds/days contracts, and `--last` help on `res`, `cpu`, and `mem` explicitly notes that bare numbers mean seconds and `'d'` is supported.
  - Execution state: pending

- [ ] E-04 Update `pubrun.diff()` in `src/pubrun/core.py` to accept `Union[str, os.PathLike]` paths in both runtime and type annotations and accept either a run directory or a direct `manifest.json` file path.
  - Depends on: none
  - Expected outcome: `pubrun.diff(run_a.run_dir, run_b.run_dir)` and `pubrun.diff(run_a.run_dir / "manifest.json", run_b.run_dir / "manifest.json")` succeed at runtime and type-check cleanly under `mypy` without altering the returned diff dict schema.
  - Execution state: pending

### Task group 4: Behavioral tests and whole-Set validation

- [ ] E-05 Update affected assertions and add behavioral tests in `tests/test_cli_negative_paths.py`, `tests/test_cli_seams.py`, `tests/test_combined.py`, and `tests/test_explicit_api.py`, then execute the full `pytest` suite and all three `mypy` platform checks (`mypy`, `mypy --platform win32`, `mypy --platform darwin`).
  - Depends on: E-01, E-02, E-03, E-04
  - Expected outcome: All new and updated behavioral tests pass alongside the complete repository test suite and multi-platform type checks, confirming zero regressions across the entire `a1128-uiux` Set.
  - Execution state: pending

## Project conventions discovered (Step 0)

- Canonical CLI warning prefix is `[WARN ]` emitted through `pubrun.report.output.warn` (`_out.warn`).
- `pubrun roots prune` establishes the repository convention for non-TTY interactive refusal: check `sys.stdin.isatty()`, emit `[ERROR]` naming `--yes` / `--dry-run`, and exit `1`.
- `tests/test_status.py` (`test_clean_runs_interactive_cancel`) invokes `clean_runs()` directly with monkeypatched `builtins.input`, so the CLI non-TTY guard belongs in `_run_clean` (`src/pubrun/__main__.py`), preserving `clean_runs()`'s direct-call behavior.
- Existing tests in `tests/test_cli_negative_paths.py`, `tests/test_cli_seams.py`, and `tests/test_combined.py` pin the unsorted command-list prefix and legacy `"Warning:"` prefix and must be updated cleanly alongside the behavior change.

## Findings

| ID | Severity | Remediation Risk (Axis) | Persona | Evidence |
|---|---|---|---|---|
| UX-10 | Medium | Low (Usability) | Novice, Power user | Live verification: `pubrun bundle 1 --filter nomatch` exits `2` with an explicit conflict error (`_run_bundle`), whereas `status`, `show`, `inspect`, `rerun`, `methods`, and `res`/`cpu`/`mem` silently ignore `--filter` when a positional `RUN` is supplied (`_get_manifest_path` ignores filter kwargs when `run_dir` is truthy). |
| UX-11 | Medium | Low (Usability) | Novice, Power user | Live verification on closed stdin (`input=""`): `pubrun roots prune` exits `1` with `[ERROR]` naming `--yes`/`--dry-run`, whereas `pubrun clean` dumps the candidate table, prints `"Cleanup cancelled."`, and exits `0`; `pubrun --create-config` prints `"Configuration abandoned."` without suggesting `pubrun init` or a path; and `_run_combined` (>250 MB) cancels with exit `0` without naming `-y/--yes`. |
| UX-12 | Medium | Low (Usability) | Novice, UI/UX engineer | Live verification (`python3 -m pubrun stats`): `_SubcommandAwareArgumentParser.error` in `src/pubrun/__main__.py` lists `_PRIMARY_COMMANDS` in unsorted parser-registration order (`init, report-bug, cite, ...`) and offers no close-match suggestion (unlike `pubrun.start()` in `src/pubrun/core.py`, which uses `difflib.get_close_matches`). |
| UX-13 | Low | Low (Usability) | Power user, UI/UX engineer | `src/pubrun/__main__.py` (`exec_parser`, `--file-level`) restricts `choices` to `["none", "name", "stat", "realpath", "hash"]`, omitting `"sample_hash"`, even though `src/pubrun/core.py` (`_FILE_IO_LEVELS`) and `src/pubrun/exec_wrapper/runner.py` (`run_exec`) pass `file_level` straight through to `register_file_provenance`. |
| UX-14 | Low | Low (Usability) | Novice, Power user | `parse_duration` in `src/pubrun/report/diagnostics.py` currently relies on `float()` whitespace tolerance rather than explicit `.strip()` normalization on `raw[:-1]` (unlike `_parse_older_than_days` in `src/pubrun/status.py`) and lacks behavioral test coverage for `"10 m"`. Also `--last` help in `src/pubrun/__main__.py` omits that bare numbers mean seconds and that `'d'` is valid. |
| UX-15 | Low | Low (Usability) | Power user, UI/UX engineer | `src/pubrun/__main__.py` (`main` `--show-config`) prints raw `"[WARN ] ..."` instead of `_out.warn(...)`, and `_run_combined` prints raw `"Warning: ..."` instead of `_out.warn(...)`. In `src/pubrun/status.py` (`clean_runs`), the confirmation table switches to left-aligned unstyled columns that misalign against the candidate table printed above it. |
| UX-16 | Medium | Low (Usability) | Power user, Novice | `pubrun.diff()` in `src/pubrun/core.py` annotates `run_dir_a: str, run_dir_b: str` (failing `mypy` when callers pass `run.run_dir`, which is a `Path`) and unconditionally computes `Path(d) / "manifest.json"` (raising `FileNotFoundError` on `.../manifest.json/manifest.json` when given a manifest file path directly, unlike CLI `pubrun diff`). |

## Proposed changes (ordered, validatable)

1. **`src/pubrun/__main__.py` (`UX-11`, `UX-12`):**
   - Sort `_PRIMARY_COMMANDS` alphabetically before parsing. In `_SubcommandAwareArgumentParser.error()`, compute `difflib.get_close_matches(bad_cmd, _PRIMARY_COMMANDS, n=3, cutoff=0.6)` and include `"Did you mean: <matches>?"` when matches exist.
   - In `_run_clean()`, if `not yes and not dry_run and not sys.stdin.isatty()`, emit `_print_error("Refusing to run interactive cleanup on a non-interactive stream. Re-run with --yes (or --dry-run to preview).")` and `sys.exit(1)`.
   - In `_run_combined()`, before the >250 MB confirmation `input()`, if `not sys.stdin.isatty()`, emit `_print_error("Refusing to prompt for large combined logs on a non-interactive stream. Re-run with -y/--yes.")` and `sys.exit(1)`.
   - In `main()` `--create-config` when `dest == "PROMPT"`, check `sys.stdin.isatty()` before prompting (noting that unit tests may monkeypatch `builtins.input`; guard only when `builtins.input` is the real builtin or check `EOFError` with actionable hint `"Pass a destination path (e.g. 'pubrun init .pubrun.toml' or 'pubrun --create-config .pubrun.toml') in non-interactive shells."` and exit `1`).
   - Remediation Risk: Low.
2. **`src/pubrun/__main__.py` and `src/pubrun/status.py` (`UX-10`, `UX-13`, `UX-15`):**
   - Add a small helper `_reject_filters_with_run(args, run_selector)` in `src/pubrun/__main__.py` called for `status`, `show`, `inspect`, `rerun`, `methods`, and `res`/`cpu`/`mem` when a positional `RUN` selector is given alongside any run-filter flag (`-f`, `-F`, `-s`, `-S`, `--older-than`, `--exit-code`, `-n`), emitting `_print_error(f"Run filter flag(s) ({', '.join(flags)}) cannot be combined with an explicit RUN selector ('{run_selector}').")` and calling `sys.exit(2)` (matching `pubrun bundle`, `status --job`, and `status --all-roots`).
   - Add `"sample_hash"` to `exec_parser`'s `--file-level` `choices` (`["none", "name", "stat", "realpath", "sample_hash", "hash"]`).
   - Replace raw `print("[WARN ] --show-config ...", file=sys.stderr)` and `_run_combined` raw `print("Warning: ...", file=sys.stderr)` with `_out.warn(...)`.
   - In `src/pubrun/status.py` (`clean_runs`), format the confirmation summary table with the same column alignment (`#`, `EXIT`, `AGE`, `SIZE` right-aligned) and styling as the candidate table.
   - Remediation Risk: Low.
3. **`src/pubrun/report/diagnostics.py` and `src/pubrun/__main__.py` (`UX-14`):**
   - In `parse_duration`, explicitly strip whitespace around `num_str = raw[:-1].strip()` (matching `_parse_older_than_days` rather than relying on `float()` whitespace tolerance) and pin `"10 m"` with a behavioral test.
   - Update `--last` help on `res_parser`, `cpu_parser`, and `mem_parser` to read `"Only show the last X seconds, minutes, hours, or days of data (e.g. '30s', '10m', '2h', '1d'; bare numbers are seconds)."`
   - Remediation Risk: Low.
4. **`src/pubrun/core.py` (`UX-16`):**
   - Widen `diff()` parameter annotations to `run_dir_a: Union[str, os.PathLike]` and `run_dir_b: Union[str, os.PathLike]` (Python 3.8 compatible), and widen the inner helper `_load(d: Union[str, os.PathLike]) -> dict` to match.
   - In `diff._load()`, resolve `raw_path = Path(os.fspath(d))`; if `raw_path.is_file() and raw_path.name == "manifest.json"`, load `raw_path` directly instead of appending `"/manifest.json"`.
   - Remediation Risk: Low.
5. **`tests/test_cli_negative_paths.py`, `tests/test_cli_seams.py`, `tests/test_combined.py`, and `tests/test_explicit_api.py`:**
   - Update the two unsorted-command assertions and the `test_combined.py` warning prefix assertion to match the new alphabetical list and `[WARN ]` prefix.
   - Add behavioral tests for typo suggestions, non-TTY `clean`/`combined`/`--create-config` guidance, positional `RUN` + `--filter` exit `2` rejection, `pubrun exec --file-level sample_hash`, `parse_duration("10 m")`, and `pubrun.diff(Path(...), Path(...)/"manifest.json")`.
   - Remediation Risk: Low.

## Deferred / out of scope (with reason)

- Unifying bare-number duration units between `--last` (seconds) and `--older-than` (days) (`UX-18`) is deferred due to Medium-High Functionality risk; only whitespace parity and explicit help text are in scope here.
  - Carrier-Declined: Breaking CLI change for existing scripts; intentionally not scheduled unless a future major version unifies duration flags.

## Scope check

- Over-scope: none.
- Under-scope: none.

## Required tests / validation

- Run targeted suites: `python -m pytest tests/test_cli_negative_paths.py tests/test_cli_seams.py tests/test_combined.py tests/test_explicit_api.py tests/test_status.py tests/test_exec_cli.py`.
- Run whole-Set validation for `a1128-uiux`: `python -m pytest` and `mypy && mypy --platform win32 && mypy --platform darwin`.

## Spec / documentation sync

N/A for external schema/architecture docs: `--file-level sample_hash` already matches `docs/configuration.md` and `docs/api.md`, and `pubrun.diff()`'s return schema is unchanged.

## Open questions

### OQ-01: Should positional `RUN` + filter flags warn (default here) or exit 2?

- Blocking: no
- Status: resolved
- Owner: maintainer
- Resolution or deferral rationale: Emitting `_out.warn(...)` preserves backward compatibility for scripts while immediately surfacing ignored filters; change to exit `2` (matching `pubrun bundle`) only if the maintainer prefers strict rejection. RESOLVED 2026-11-29 by the user via /askme: Reject conflicting positional `RUN` and run-filter flags with exit code `2` and an error message on `status`, `show`, `inspect`, `rerun`, `methods`, `res`, `cpu`, and `mem` (matching `pubrun bundle`, `status --job`, and `status --all-roots`). No reason was given.

## Validation and cross-check (verify before reporting done)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'.

- [ ] V-01 validates E-01
  - Required evidence: Pasted output from `python -m pytest tests/test_cli_negative_paths.py tests/test_cli_seams.py` verifying alphabetical primary commands, `"Did you mean"` typo suggestion, and non-TTY exit `1` + flag hint on `clean`, `combined`, and `--create-config`.
  - Observed evidence:
  - Result: pending

- [ ] V-02 validates E-02
  - Required evidence: Pasted output from `python -m pytest tests/test_cli_negative_paths.py tests/test_combined.py tests/test_exec_cli.py tests/test_status.py` confirming positional `RUN` + filter flags exit `2` with an error message on `stderr`, `pubrun exec --file-level sample_hash` acceptance, canonical `[WARN ]` prefixes, and aligned `clean_runs` confirmation table.
  - Observed evidence:
  - Result: pending

- [ ] V-03 validates E-03
  - Required evidence: Pasted output from `python -m pytest tests/test_cli_negative_paths.py -k "duration or last"` (or dedicated test) confirming `parse_duration("10 m") == 600.0` and `--last` help mentions bare-number seconds and `'d'`.
  - Observed evidence:
  - Result: pending

- [ ] V-04 validates E-04
  - Required evidence: Pasted output from `python -m pytest tests/test_explicit_api.py -k "diff"` confirming `pubrun.diff()` accepts `Path` objects and direct `manifest.json` file paths, plus `mypy` passing cleanly.
  - Observed evidence:
  - Result: pending

- [ ] V-05 validates E-05
  - Required evidence: Pasted output from targeted unit suites (`tests/test_cli_negative_paths.py`, `tests/test_cli_seams.py`, `tests/test_combined.py`, `tests/test_explicit_api.py`, `tests/test_exec_cli.py`, `tests/test_status.py`) verifying `_SubcommandAwareArgumentParser`, `_run_clean`, `_run_combined`, `--create-config`, `_reject_filters_with_run`, `exec_parser --file-level sample_hash`, `parse_duration`, and `pubrun.diff()`, plus whole-Set `python -m pytest` and `mypy && mypy --platform win32 && mypy --platform darwin` all exiting `0` with zero failures.
  - Observed evidence:
  - Result: pending

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

This plan must be reviewed and explicitly approved by a human (`- Status: approved`) with all blocking open questions resolved before execution, and executes only after `ycln5u` reaches `executed`. Do not auto-execute. When approved:
1. Execute each `E-*` item within `- Scope-Paths:`; any edit outside `- Scope-Paths:` or any declared path left unmodified must be justified at finalize time with `--scope-reason` / `--scope-ack`.
2. Verify every `V-*` item in a separate pass; you MUST paste the actual runner output for every test and type-check command (never claim success without running it).
3. Commit only scoped paths via `aw commit` and never push.
4. Complete the lifecycle transition through `aw ipd finalize` (never a hand-rolled `git mv` to `.aw/records/plans/executed/`): when running under a runner (`aw oc run` / `aw agy run`), the runner owns `aw ipd finalize`; in a standalone execution, the executor runs `aw ipd finalize 26vvpj` after all `E-*` items are `performed` and all `V-*` items are `pass`.
