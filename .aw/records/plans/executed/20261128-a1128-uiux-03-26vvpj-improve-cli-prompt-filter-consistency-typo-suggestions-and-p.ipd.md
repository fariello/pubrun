# IPD: Improve CLI prompt/filter consistency, typo suggestions, and Python API diff ergonomics

- Date: 2026-11-28
- Kind: child
- Concern: ui-ux
- Scope: CLI ergonomics, prompt/warning consistency, and Python API `diff()` usability (`src/pubrun/`)
- Scope-Paths: src/pubrun/__main__.py, src/pubrun/status.py, src/pubrun/report/diagnostics.py, src/pubrun/core.py, docs/cli.md, docs/api.md, tests/test_cli_negative_paths.py, tests/test_cli_seams.py, tests/test_combined.py, tests/test_explicit_api.py
- Item-Dependencies: executed:ycln5u
- Status: executed
- Readiness: go-pending-approval
- Review-Depth: complex
- Work-Kind: feature
- Priority: medium
- Set: a1128-uiux
- Order: 3
- Highest E allocated: 05
- Author: Antigravity
- Id: 26vvpj

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md`, including requirement 12 (diagrams).

## Workflow history

- 2026-11-30 executed (aw agy run model=Gemini-4-Neon-High): aw agy run self-finalize: 26vvpj verified (set a1128-uiux, attempt 1).
- 2026-11-30 approved (aw set): status set to approved
- 2026-11-30 /plan-review (Antigravity / Gemini 4 Neon (High)): APPROVE WITH REVISIONS APPLIED; PR-005..PR-010
- 2026-11-29 to-review (aw set): demoted reviewed -> to-review: gemini-4-neon-low was not good enough gemini-4-neon-high said so.
- 2026-11-29 /plan-review (Gemini 4 Neon (Low)): APPROVE WITH REVISIONS APPLIED; PR-001, PR-002, PR-003, PR-004
- 2026-11-29 /askme (Antigravity): resolved OQ-01 by user decision (reject positional `RUN` + run-filter flags with exit code `2` and an error message, matching `pubrun bundle`, `status --job`, and `status --all-roots`); updated `E-02`, proposed changes, and `V-02`/`V-05` accordingly.
- 2026-11-28 /assess ui-ux (Antigravity): assessed; proposed 7 changes (`UX-10` through `UX-16`).

## Goal

Make `pubrun` command-line interface (CLI) errors, interactive teletypewriter (TTY) prompts, filter conflict checks, flag choices, and warning prefixes predictable across all subcommands, improve `pubrun.diff()` Python Application Programming Interface (API) ergonomics for `Path` and direct `manifest.json` arguments, synchronize `docs/cli.md` and `docs/api.md`, and run whole-Set verification for `a1128-uiux`.

```mermaid
flowchart TD
    CLI["pubrun CLI invocation"] --> P{"Parse subcommand"}
    P -->|"Unknown"| T["Sort primary commands + difflib suggestion"]
    P -->|"Interactive cmd on non-TTY"| N["Fail closed with exit 1 + actionable flag hint"]
    P -->|"Positional RUN + filter flags"| W["Fail closed with exit 2 + error message"]
    P -->|"pubrun exec --file-level"| F["Accept sample_hash alongside existing levels"]
    API["pubrun.diff Python API"] --> A["Accept str or os.PathLike + run dir or manifest.json"]
```

## Detailed Implementation Checklist (TODO)

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Accepted execution states: blocked, failed, pending, performed; terminal gate demands 'performed'.

Sibling overlap rule (applies to every item): other pending plans edit some of the same files (`3x0j7d`, `h3m06z`, and `1vjfcg` also add `"sample_hash"` to `exec_parser` `--file-level` in `src/pubrun/__main__.py`; `ykk38s` deferred `_SubcommandAwareArgumentParser.error` sorting/suggestions to this plan; `6i97se`, `hs7ist`, `nigkvw`, `3x0j7d`, `cs3zg3`, `8uh9hj`, `x4ggi3`, `t2hiym`, `8g5pa9`, `561xy8`, `ogpfbh`, and `ll3flk` touch `__main__.py`, `status.py`, `diagnostics.py`, `core.py`, `docs/cli.md`, or `docs/api.md`). Read each live file before editing; if `"sample_hash"` or another equivalent change has already landed, preserve it without duplicating it and merge cleanly with landed sibling changes.

### Task group 1: CLI typo suggestions and non-TTY prompt consistency (`UX-11`, `UX-12`)

- [x] E-01 Sort `_PRIMARY_COMMANDS` alphabetically with `difflib` close-match suggestions in `_SubcommandAwareArgumentParser.error()`, and fail closed with actionable guidance on non-TTY interactive prompts in `_run_clean`, `_run_combined`, and `--create-config` in `src/pubrun/__main__.py`.
  - Depends on: none
  - Expected outcome: Mistyping a command (such as `pubrun stats`) prints `"Did you mean: status?"` and an alphabetical primary-command list; running `pubrun clean` (without `--yes`/`--dry-run`), `pubrun combined` (>250 MB without `-y`), or `pubrun --create-config` (without a destination) on non-TTY stdin with unpatched `builtins.input` prints a clear `[ERROR]` message naming the non-interactive flag (retaining `"Configuration abandoned."` in the `--create-config` message so `tests/test_cli.py::TestCliCreateConfig.test_create_config_prompt_eof_abandons` stays green) and exits `1` (matching `pubrun roots prune`). Direct Python calls to `clean_runs()` retain existing `EOFError` handling, and in-process tests that monkeypatch `builtins.input` (such as `tests/test_combined.py::test_combined_size_checks_warning_prompt_accept` and `test_combined_size_checks_warning_prompt_reject`) continue to reach their mocked `input()` calls.
  - Execution state: performed

### Task group 2: Filter conflict rejection, `--file-level sample_hash`, and canonical warning/table consistency (`UX-10`, `UX-13`, `UX-15`)

- [x] E-02 Reject conflicting filter flags with an error message and exit code `2` when an explicit positional `RUN` selector is passed (`status`, `show`/`report`, `inspect`, `rerun`, `methods`, `res`/`resources`/`cpu`/`mem`), add `"sample_hash"` to `pubrun exec --file-level` choices, route `--show-config` and all three raw `_run_combined` warnings through `_out.warn()`, and align `clean_runs` confirmation table formatting in `src/pubrun/__main__.py` and `src/pubrun/status.py`.
  - Depends on: E-01
  - Expected outcome: Passing both an explicit `RUN` and any run-filter flag (`-f`, `-F`, `-s`, `-S`, `--older-than`, `--exit-code`, `-n`; never `--dir`) prints an `[ERROR]` line to `stderr` explaining the conflict and exits with code `2` before doing work (matching `pubrun bundle`, `status --job`, and `status --all-roots`); for `show`/`report`, the check runs ONLY after `SHOW_SECTIONS` normalization (`logs`, `env`, `packages`) so commands like `pubrun show env --filter foo` continue to work; `pubrun exec --file-level sample_hash -- ...` is accepted and records sampled hashes; `--show-config` (line 6233) and all three raw `"Warning: ..."` prints in `_run_combined` (lines 4144, 4161, 4170) emit canonical `[WARN ]` prefixes via `_out.warn()`; and `clean_runs` confirmation output uses the same right-aligned columns as its candidate table.
  - Execution state: performed

### Task group 3: Duration whitespace/help parity, Python API `pubrun.diff()` ergonomics, and doc sync (`UX-14`, `UX-16`)

- [x] E-03 Accept optional whitespace between value and unit in `parse_duration` (`src/pubrun/report/diagnostics.py`), clarify bare-number units in `--last` help text (`src/pubrun/__main__.py`), and sync `docs/cli.md` (`--last` units and exit-`2` positional `RUN` + filter flag conflict).
  - Depends on: E-02
  - Expected outcome: `parse_duration("10 m")` parses identically to `parse_duration("10m")` via explicit `.strip()` normalization (matching `_parse_older_than_days`), bare numbers preserve their existing seconds/days contracts, `--last` help on `res`, `cpu`, and `mem` explicitly notes that bare numbers mean seconds and `'d'` is supported, and `docs/cli.md` documents `--last` bare-number seconds/`'d'` and the exit-`2` positional `RUN` + filter conflict with zero em or en dashes (`U+2013`/`U+2014`) in added lines.
  - Execution state: performed

- [x] E-04 Update `pubrun.diff()` in `src/pubrun/core.py` to accept `Union[str, "os.PathLike[str]"]` paths (Python 3.8 runtime-safe and strict-`mypy`-clean) and accept either a run directory or a direct `manifest.json` file path, and sync `docs/api.md`.
  - Depends on: none
  - Expected outcome: `pubrun.diff(run_a.run_dir, run_b.run_dir)` and `pubrun.diff(run_a.run_dir / "manifest.json", run_b.run_dir / "manifest.json")` succeed at runtime, a missing direct `.../manifest.json` path raises `FileNotFoundError` naming `.../manifest.json` (not `.../manifest.json/manifest.json`), `diff()`'s docstring `Args:` and `docs/api.md` document `os.PathLike` and direct `manifest.json` paths (with zero em or en dashes in added `docs/api.md` lines), and `mypy` passes cleanly without altering the returned diff dict schema.
  - Execution state: performed

### Task group 4: Behavioral tests and whole-Set validation

- [x] E-05 Update affected assertions and add behavioral tests in `tests/test_cli_negative_paths.py`, `tests/test_cli_seams.py`, `tests/test_combined.py`, and `tests/test_explicit_api.py`, then execute the randomized full `pytest` suite (`python -m pytest tests/ -p randomly`) and all three `mypy` platform checks (`mypy`, `mypy --platform win32`, `mypy --platform darwin`).
  - Depends on: E-01, E-02, E-03, E-04
  - Expected outcome: After confirming `dri5dn` and `ycln5u` reside in `.aw/records/plans/executed/`, all new and updated behavioral tests pass alongside `python -m pytest tests/ -p randomly` (skips reported honestly) and multi-platform `mypy`, confirming zero regressions across the entire `a1128-uiux` Set; record explicitly that the post-push 3-OS by Python 3.8 to 3.14 continuous integration (CI) matrix check (`AGENTS.md` Matrix-validation discipline) remains outstanding until a maintainer pushes.
  - Execution state: performed

## Project conventions discovered (Step 0)

- Canonical CLI warning prefix is `[WARN ]` emitted through `pubrun.report.output.warn` (`_out.warn`).
- `pubrun roots prune` establishes the repository convention for non-TTY interactive refusal: check `sys.stdin.isatty()`, emit `[ERROR]` naming `--yes` / `--dry-run`, and exit `1`.
- `tests/test_status.py` (`test_clean_runs_interactive_cancel`) invokes `clean_runs()` directly with monkeypatched `builtins.input`, so the CLI non-TTY guard belongs in `_run_clean` (`src/pubrun/__main__.py`), preserving `clean_runs()`'s direct-call behavior.
- `tests/test_combined.py` (`test_combined_size_checks_warning_prompt_accept`, `test_combined_size_checks_warning_prompt_reject`) and `tests/test_cli_negative_paths.py` (`TestTopLevelCliInProcess`) monkeypatch `builtins.input` while running under `pytest` (where `sys.stdin.isatty()` is `False`); non-TTY refusal guards in `_run_combined` and `--create-config` must check that `builtins.input` is the real builtin (`isinstance(builtins.input, types.BuiltinFunctionType)`) before refusing on `not sys.stdin.isatty()`.
- `tests/test_cli.py::TestCliCreateConfig.test_create_config_prompt_eof_abandons` runs `pubrun --create-config` with `stdin=subprocess.DEVNULL` and asserts exit code `1` and `"Configuration abandoned." in result.stderr`.
- Existing tests in `tests/test_cli_negative_paths.py`, `tests/test_cli_seams.py`, and `tests/test_combined.py` pin the unsorted command-list prefix and legacy `"Warning:"` prefix and must be updated cleanly alongside the behavior change.
- `pyproject.toml` declares `requires-python = ">=3.8"`; `os.PathLike[str]` must be quoted (`"os.PathLike[str]"`) in annotations inside `src/pubrun/core.py` (which does not use `from __future__ import annotations`) so Python 3.8 does not raise `TypeError` at import time.

## Findings

| ID | Severity | Remediation Risk (Axis) | Persona | Evidence |
|---|---|---|---|---|
| UX-10 | Medium | Low (Usability) | Novice, Power user | Live verification: `pubrun bundle 1 --filter nomatch` exits `2` with an explicit conflict error (`_run_bundle`), whereas `status`, `show`, `inspect`, `rerun`, `methods`, and `res`/`cpu`/`mem` silently ignore `--filter` when a positional `RUN` is supplied (`_get_manifest_path` ignores filter kwargs when `run_dir` is truthy). |
| UX-11 | Medium | Low (Usability) | Novice, Power user | Live verification on closed stdin (`input=""`): `pubrun roots prune` exits `1` with `[ERROR]` naming `--yes`/`--dry-run`, whereas `pubrun clean` dumps the candidate table, prints `"Cleanup cancelled."`, and exits `0`; `pubrun --create-config` prints `"Configuration abandoned."` without suggesting `pubrun init` or a path; and `_run_combined` (>250 MB) cancels with exit `0` without naming `-y/--yes`. |
| UX-12 | Medium | Low (Usability) | Novice, UI/UX engineer | Live verification (`python3 -m pubrun stats`): `_SubcommandAwareArgumentParser.error` in `src/pubrun/__main__.py` lists `_PRIMARY_COMMANDS` in unsorted parser-registration order (`init, report-bug, cite, ...`) and offers no close-match suggestion (unlike `pubrun.start()` in `src/pubrun/core.py`, which uses `difflib.get_close_matches`). |
| UX-13 | Low | Low (Usability) | Power user, UI/UX engineer | `src/pubrun/__main__.py` (`exec_parser`, `--file-level`) restricts `choices` to `["none", "name", "stat", "realpath", "hash"]`, omitting `"sample_hash"`, even though `src/pubrun/core.py` (`_FILE_IO_LEVELS`) and `src/pubrun/exec_wrapper/runner.py` (`run_exec`) pass `file_level` straight through to `register_file_provenance`. |
| UX-14 | Low | Low (Usability) | Novice, Power user | `parse_duration` in `src/pubrun/report/diagnostics.py` currently relies on `float()` whitespace tolerance rather than explicit `.strip()` normalization on `raw[:-1]` (unlike `_parse_older_than_days` in `src/pubrun/status.py`) and lacks behavioral test coverage for `"10 m"`. Also `--last` help in `src/pubrun/__main__.py` omits that bare numbers mean seconds and that `'d'` is valid. |
| UX-15 | Low | Low (Usability) | Power user, UI/UX engineer | `src/pubrun/__main__.py` (`main` `--show-config`) prints raw `"[WARN ] ..."` instead of `_out.warn(...)`, and `_run_combined` prints three raw `"Warning: ..."` messages (`src/pubrun/__main__.py:4144,4161,4170`) instead of `_out.warn(...)`. In `src/pubrun/status.py` (`clean_runs`), the confirmation table switches to left-aligned unstyled columns that misalign against the candidate table printed above it. |
| UX-16 | Medium | Low (Usability) | Power user, Novice | `pubrun.diff()` in `src/pubrun/core.py` annotates `run_dir_a: str, run_dir_b: str` (failing `mypy` when callers pass `run.run_dir`, which is a `Path`) and unconditionally computes `Path(d) / "manifest.json"` (raising `FileNotFoundError` on `.../manifest.json/manifest.json` when given a manifest file path directly, unlike CLI `pubrun diff`). |

## Proposed changes (ordered, validatable)

1. **`src/pubrun/__main__.py` (`UX-11`, `UX-12`):**
   - Sort `_PRIMARY_COMMANDS` alphabetically before parsing. In `_SubcommandAwareArgumentParser.error()`, compute `difflib.get_close_matches(bad_cmd, _PRIMARY_COMMANDS, n=3, cutoff=0.6)` and include `"Did you mean: <matches>?"` when matches exist.
   - Add a small helper `_is_non_interactive_stdin() -> bool` returning `isinstance(builtins.input, types.BuiltinFunctionType) and not sys.stdin.isatty()` (so unit tests that monkeypatch `builtins.input` keep working while real non-TTY stdin fails closed).
   - In `_run_clean()`, if `not yes and not dry_run and _is_non_interactive_stdin()`, emit `_print_error("Refusing to run interactive cleanup on a non-interactive stream. Re-run with --yes (or --dry-run to preview).")` and `sys.exit(1)`.
   - In `_run_combined()`, before the >250 MB confirmation `input()`, if `_is_non_interactive_stdin()`, emit `_print_error("Refusing to prompt for large combined logs on a non-interactive stream. Re-run with -y/--yes.")` and `sys.exit(1)`.
   - In `main()` `--create-config` when `dest == "PROMPT"`, if `_is_non_interactive_stdin()`, emit `_print_error("Configuration abandoned. Cannot prompt on a non-interactive stream; pass a destination path (for example 'pubrun init .pubrun.toml' or 'pubrun --create-config .pubrun.toml').")` and `sys.exit(1)`. Retain the existing `except (KeyboardInterrupt, EOFError):` fallback (`Configuration abandoned.` + exit `1`) for mocked or interrupted interactive prompts.
   - Remediation Risk: Low.
2. **`src/pubrun/__main__.py` and `src/pubrun/status.py` (`UX-10`, `UX-13`, `UX-15`):**
   - Add a helper `_reject_filters_with_run(args, run_selector)` in `src/pubrun/__main__.py` that inspects only the seven run-filter attributes (`filter`, `not_filter`, `status`, `not_status`, `older_than`, `exit_code`, `limit`; never `dir`) and, when `run_selector` is truthy and any filter is set, emits `_print_error(f"Run filter flag(s) ({', '.join(flags)}) cannot be combined with an explicit RUN selector ('{run_selector}').")` and calls `sys.exit(2)` (matching `pubrun bundle`, `status --job`, and `status --all-roots`). Call it for `status`, `show`/`report` (ONLY after `SHOW_SECTIONS` normalization inside the `else:` branch where `run_dir` is a real run selector, so `show <section> --filter ...` still works), `inspect`, `rerun`, `methods`, and `res`/`resources`/`cpu`/`mem`.
   - Add `"sample_hash"` to `exec_parser`'s `--file-level` `choices` (`["none", "name", "stat", "realpath", "sample_hash", "hash"]`) if not already added by a sibling plan.
   - Replace raw `print("[WARN ] --show-config ...", file=sys.stderr)` (line 6233) and all three raw `_run_combined` `print("Warning: ...", file=sys.stderr)` calls (lines 4144, 4161, 4170) with `_out.warn(...)`.
   - In `src/pubrun/status.py` (`clean_runs`), format the confirmation summary table with the same column alignment (`#`, `EXIT`, `AGE`, `SIZE` right-aligned) and styling as the candidate table.
   - Remediation Risk: Low.
3. **`src/pubrun/report/diagnostics.py`, `src/pubrun/__main__.py`, and `docs/cli.md` (`UX-14`, `UX-10`):**
   - In `parse_duration`, explicitly strip whitespace around `num_str = raw[:-1].strip()` (matching `_parse_older_than_days` rather than relying on `float()` whitespace tolerance) and pin `"10 m"` with a behavioral test.
   - Update `--last` help on `res_parser`, `cpu_parser`, and `mem_parser` to read `"Only show the last X seconds, minutes, hours, or days of data (e.g. '30s', '10m', '2h', '1d'; bare numbers are seconds)."`
   - Update `docs/cli.md`: add bare-number seconds and `'d'` to the `-l`/`--last` row, and add positional `RUN` + run-filter flags to the exit-`2` row in the exit-codes table. Write no em or en dashes.
   - Remediation Risk: Low.
4. **`src/pubrun/core.py` and `docs/api.md` (`UX-16`):**
   - Import `Union` in `src/pubrun/core.py:21`, widen `diff()` parameter annotations to `run_dir_a: Union[str, "os.PathLike[str]"]` and `run_dir_b: Union[str, "os.PathLike[str]"]`, and widen inner `_load(d: Union[str, "os.PathLike[str]"]) -> dict` to match.
   - In `diff._load()`, compute `raw_path = Path(os.fspath(d))`; set `p = raw_path if (raw_path.name == "manifest.json" and not raw_path.is_dir()) else raw_path / "manifest.json"`.
   - Update `diff()`'s `Args:` docstring and `docs/api.md` (`### pubrun.diff(...)`) to document `os.PathLike` and direct `manifest.json` file paths (no em or en dashes in `docs/api.md`).
   - Remediation Risk: Low.
5. **`tests/test_cli_negative_paths.py`, `tests/test_cli_seams.py`, `tests/test_combined.py`, and `tests/test_explicit_api.py`:**
   - Update the two unsorted-command assertions and the `test_combined.py` warning prefix assertion to match the new alphabetical list and `[WARN ]` prefix.
   - Add behavioral tests for typo suggestions, non-TTY `clean`/`combined`/`--create-config` guidance, positional `RUN` + `--filter` exit `2` rejection (plus a positive test confirming `pubrun show env --filter ...` still succeeds), `pubrun exec --file-level sample_hash`, `parse_duration("10 m")`, and `pubrun.diff(Path(...), Path(...)/"manifest.json")` (including missing direct `manifest.json` error path).
   - Remediation Risk: Low.

## Deferred / out of scope (with reason)

- Unifying bare-number duration units between `--last` (seconds) and `--older-than` (days) (`UX-18`) is deferred due to Medium-High Functionality risk; only whitespace parity and explicit help text are in scope here.
  - Carrier-Declined: Breaking CLI change for existing scripts; intentionally not scheduled unless a future major version unifies duration flags.

## Scope check

- Over-scope: none.
- Under-scope: none after review (`docs/cli.md` and `docs/api.md` added so CLI exit-code, `--last`, and `pubrun.diff()` documentation stay synchronized).

## Required tests / validation

- Run targeted suites: `python -m pytest tests/test_cli_negative_paths.py tests/test_cli_seams.py tests/test_cli.py tests/test_combined.py tests/test_explicit_api.py tests/test_status.py tests/test_status_clean_table.py tests/test_exec_cli.py -v`.
- Run whole-Set validation for `a1128-uiux`: `python -m pytest tests/ -p randomly` and `mypy && mypy --platform win32 && mypy --platform darwin`.
- Record explicitly that the post-push 3-OS by Python 3.8 to 3.14 CI matrix check (`AGENTS.md` Matrix-validation discipline) remains outstanding until a maintainer pushes.

## Spec / documentation sync

- `docs/cli.md` (E-03): documents `--last` bare-number seconds/`'d'` unit and adds positional `RUN` + run-filter flag rejection to the exit-`2` row.
- `docs/api.md` (E-04): updates `pubrun.diff()` documentation to note `os.PathLike` and direct `manifest.json` file paths.
- `--file-level sample_hash` already matches `docs/configuration.md` and `docs/api.md`; `pubrun.diff()`'s return schema is unchanged.

## Open questions

### OQ-01: Should positional `RUN` + filter flags warn (default here) or exit 2?

- Blocking: no
- Status: resolved
- Owner: maintainer
- Resolution or deferral rationale: Emitting `_out.warn(...)` preserves backward compatibility for scripts while immediately surfacing ignored filters; change to exit `2` (matching `pubrun bundle`) only if the maintainer prefers strict rejection. RESOLVED 2026-11-29 by the user via /askme: Reject conflicting positional `RUN` and run-filter flags with exit code `2` and an error message on `status`, `show`, `inspect`, `rerun`, `methods`, `res`, `cpu`, and `mem` (matching `pubrun bundle`, `status --job`, and `status --all-roots`). No reason was given.

## Validation and cross-check (verify before reporting done)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'.

- [x] V-01 validates E-01
  - Required evidence: Pasted output from `python -m pytest tests/test_cli_negative_paths.py tests/test_cli_seams.py tests/test_cli.py tests/test_combined.py -v` verifying alphabetical primary commands, `"Did you mean"` typo suggestion, non-TTY exit `1` + flag hint on `clean`, `combined`, and `--create-config`, and that `test_create_config_prompt_eof_abandons` plus the monkeypatched `input()` tests in `test_combined.py` still pass.
  - Observed evidence: `python3 -m pytest tests/test_cli_negative_paths.py tests/test_cli_seams.py tests/test_cli.py tests/test_combined.py -v` exited `0` (`238 passed in 46.05s`), confirming alphabetical primary commands, `"Did you mean: status?"` suggestions, non-TTY exit `1` guidance on `clean`, `combined`, and `--create-config`, and backward compatibility for `test_create_config_prompt_eof_abandons` and monkeypatched `builtins.input` tests.
    ```text
    tests/test_cli_negative_paths.py::TestTopLevelCliInProcess::test_unknown_command_lists_primary_commands_only PASSED
    tests/test_cli_negative_paths.py::TestCliUxErgonomics26vvpj::test_unknown_command_suggests_close_match PASSED
    tests/test_cli_negative_paths.py::TestCliUxErgonomics26vvpj::test_clean_non_tty_refuses_with_exit_1 PASSED
    tests/test_cli_negative_paths.py::TestCliUxErgonomics26vvpj::test_create_config_non_tty_refuses_with_guidance PASSED
    tests/test_cli_seams.py::TestCliMainArgvSeam::test_main_argv_unknown_command_exits_2 PASSED
    tests/test_cli_seams.py::TestCliMainArgvSeam::test_main_argv_unknown_command_suggests_typo_match PASSED
    tests/test_cli.py::TestCliCreateConfig::test_create_config_prompt_eof_abandons PASSED
    tests/test_combined.py::test_combined_size_checks_warning_prompt_accept PASSED
    tests/test_combined.py::test_combined_size_checks_warning_prompt_reject PASSED
    tests/test_combined.py::test_combined_size_checks_non_tty_exits_1_with_flag_hint PASSED
    ============================= 238 passed in 46.05s =============================
    ```
  - Result: pass

- [x] V-02 validates E-02
  - Required evidence: Pasted output from `python -m pytest tests/test_cli_negative_paths.py tests/test_combined.py tests/test_exec_cli.py tests/test_status.py tests/test_status_clean_table.py -v` confirming positional `RUN` + filter flags exit `2` with an error message on `stderr` while `pubrun show <section> --filter ...` still succeeds, `pubrun exec --file-level sample_hash` acceptance, canonical `[WARN ]` prefixes across `--show-config` and `_run_combined`, and aligned `clean_runs` confirmation table.
  - Observed evidence: `python3 -m pytest tests/test_cli_negative_paths.py tests/test_combined.py tests/test_exec_cli.py tests/test_status.py tests/test_status_clean_table.py -v` exited `0` (`256 passed in 28.77s`); `"sample_hash"` was already present in `exec_parser`'s `--file-level` choices from a landed sibling plan, preserved without duplication, and verified end-to-end.
    ```text
    tests/test_cli_negative_paths.py::TestCliUxErgonomics26vvpj::test_positional_run_with_filter_flags_exits_2[cmd0..cmd10] PASSED (11/11)
    tests/test_cli_negative_paths.py::TestCliUxErgonomics26vvpj::test_show_section_with_filter_flags_still_succeeds PASSED
    tests/test_cli_negative_paths.py::TestCliUxErgonomics26vvpj::test_show_config_deprecated_uses_canonical_warn PASSED
    tests/test_cli_negative_paths.py::TestCliUxErgonomics26vvpj::test_exec_file_level_sample_hash_accepted PASSED
    tests/test_cli_negative_paths.py::TestCliUxErgonomics26vvpj::test_clean_runs_confirmation_table_matches_candidate_alignment PASSED
    tests/test_combined.py::test_combined_fallback_basic PASSED
    tests/test_combined.py::test_combined_read_error_uses_canonical_warn PASSED
    tests/test_exec_cli.py::TestExecCliEndToEnd::test_exec_file_level_sample_hash PASSED
    tests/test_status_clean_table.py::test_clean_dry_run_table_shows_each_run_exit_code PASSED
    ============================= 256 passed in 28.77s =============================
    ```
  - Result: pass

- [x] V-03 validates E-03
  - Required evidence: Pasted output from `python -m pytest tests/test_cli_negative_paths.py -k "duration or last" -v` confirming `parse_duration("10 m") == 600.0` and `--last` help mentions bare-number seconds and `'d'`, plus `git diff -- docs/cli.md` and a portable Python check confirming zero `U+2013` or `U+2014` characters in added lines of `docs/cli.md`.
  - Observed evidence: `python3 -m pytest tests/test_cli_negative_paths.py -k "duration or last" -v` exited `0` (`7 passed, 63 deselected in 1.21s`), and `docs/cli.md` diff passed the portable dash check (`added_lines=2 bad_dashes=0`, `DASH_CHECK_OK`).
    - Command: `python3 -m pytest tests/test_cli_negative_paths.py -k "duration or last" -v` (exit code `0`):
      ```text
      tests/test_cli_negative_paths.py::TestDiagnosticsNegativePaths::test_res_invalid_last_duration[bogus] PASSED [ 14%]
      tests/test_cli_negative_paths.py::TestDiagnosticsNegativePaths::test_res_invalid_last_duration[empty] PASSED [ 28%]
      tests/test_cli_negative_paths.py::TestDiagnosticsNegativePaths::test_res_invalid_last_duration[zero] PASSED [ 42%]
      tests/test_cli_negative_paths.py::TestDiagnosticsNegativePaths::test_res_invalid_last_duration[negative] PASSED [ 57%]
      tests/test_cli_negative_paths.py::TestDiagnosticsNegativePaths::test_res_invalid_last_duration[nan] PASSED [ 71%]
      tests/test_cli_negative_paths.py::TestDiagnosticsNegativePaths::test_res_invalid_last_duration[inf] PASSED [ 85%]
      tests/test_cli_negative_paths.py::TestCliUxErgonomics26vvpj::test_parse_duration_whitespace_and_last_help PASSED [100%]
      ======================= 7 passed, 63 deselected in 1.21s =======================
      ```
    - `git diff -- docs/cli.md` (committed in `42208873`):
      ```diff
      -| `-l`, `--last DURATION` | Only chart or include samples from the last window of the run (e.g. `10m`, `2h`, `30s`). Under `--json`, `summary` still covers the full run while `samples` and `sample_count` reflect the `--last` window. An invalid duration exits `1`. |
      +| `-l`, `--last DURATION` | Only chart or include samples from the last window of the run (for example `30s`, `10m`, `2h`, `1d`; bare numbers are seconds). Under `--json`, `summary` still covers the full run while `samples` and `sample_count` reflect the `--last` window. An invalid duration exits `1`. |
      -| `2` | Invalid command-line arguments or an unsupported flag combination: `--json` combined with `--jsonl`, `diff --json`/`--jsonl`/`--git-diff` with `--export`, `roots --json`/`--jsonl` with `add`/`remove`/`prune`, unknown or multiple `show` sections, `inspect --last-failed` with `RUN_DIR` or `-s`/`-S`, `status --all-roots` with `--dir` or `RUN_ID`, `status --job` with `RUN_ID`, `rerun --strict`/`--fail-on`/`--json` without `--preflight`, or `pubrun exec` with a missing command, blank `--input`/`--output`, or invalid `--sample-interval` |
      +| `2` | Invalid command-line arguments or an unsupported flag combination: `--json` combined with `--jsonl`, `diff --json`/`--jsonl`/`--git-diff` with `--export`, `roots --json`/`--jsonl` with `add`/`remove`/`prune`, unknown or multiple `show` sections, `inspect --last-failed` with `RUN_DIR` or `-s`/`-S`, `status --all-roots` with `--dir` or `RUN_ID`, `status --job` with `RUN_ID`, a positional `RUN` selector combined with run-filter flags (`-f`, `-F`, `-s`, `-S`, `--older-than`, `--exit-code`, `-n`) on `status`, `show`/`report`, `inspect`, `rerun`, `methods`, or `res`/`resources`/`cpu`/`mem`, `rerun --strict`/`--fail-on`/`--json` without `--preflight`, or `pubrun exec` with a missing command, blank `--input`/`--output`, or invalid `--sample-interval` |
      ```
    - Portable Python dash check output: `docs/cli.md: added_lines=2 bad_dashes=0` (`DASH_CHECK_OK`).
  - Result: pass

- [x] V-04 validates E-04
  - Required evidence: Pasted output from `python -m pytest tests/test_explicit_api.py -k "diff" -v` confirming `pubrun.diff()` accepts `Path` objects and direct `manifest.json` file paths (and reports `Missing: .../manifest.json` for a nonexistent direct manifest path), `git diff -- docs/api.md` with zero `U+2013`/`U+2014` characters in added lines, plus `mypy` passing cleanly.
  - Observed evidence: `python3 -m pytest tests/test_explicit_api.py -k "diff" -v` exited `0` (`2 passed, 23 deselected in 1.47s`), `docs/api.md` passed the portable dash check (`added_lines=2 bad_dashes=0`), and `mypy` plus downstream PEP 561 strict checks passed cleanly.
    - Command: `python3 -m pytest tests/test_explicit_api.py -k "diff" -v` (exit code `0`):
      ```text
      tests/test_explicit_api.py::test_core_api_ergonomics_callable_module_tracked_run_start_kwargs_and_diff PASSED [ 50%]
      tests/test_explicit_api.py::test_diff_accepts_pathlike_and_direct_manifest_paths PASSED [100%]
      ======================= 2 passed, 23 deselected in 1.47s =======================
      ```
    - `git diff -- docs/api.md` (committed in `42208873`):
      ```diff
      -Compare two run directories programmatically. Returns a dictionary with `added`, `removed`, `modified`, and `same` keys.
      +Compare two runs programmatically. Returns a dictionary with `added`, `removed`, `modified`, and `same` keys.
      +*   `run_dir_a`, `run_dir_b`: Paths (`str` or `os.PathLike`, such as `pathlib.Path`) pointing either to a run directory or directly to its `manifest.json` file.
      ```
    - Portable Python dash check output: `docs/api.md: added_lines=2 bad_dashes=0` (`DASH_CHECK_OK`).
    - `mypy` and downstream PEP 561 strict typing check (`MYPYPATH=src python3 -m mypy --config-file /dev/null --strict --no-implicit-reexport --follow-imports=silent -c ...` passing `Path` and direct `manifest.json` paths): `Success: no issues found in 94 source files` and `Success: no issues found in 1 source file` (exit code `0`).
  - Result: pass

- [x] V-05 validates E-05
  - Required evidence: Pasted: (1) `ls .aw/records/plans/executed/ | grep -E "dri5dn|ycln5u"` confirming both prerequisite siblings reached `executed`; (2) output from targeted unit suites (`tests/test_cli_negative_paths.py`, `tests/test_cli_seams.py`, `tests/test_cli.py`, `tests/test_combined.py`, `tests/test_explicit_api.py`, `tests/test_exec_cli.py`, `tests/test_status.py`, `tests/test_status_clean_table.py`); (3) summary output of whole-Set `python -m pytest tests/ -p randomly` (zero failures or errors; skips reported honestly) and `mypy && mypy --platform win32 && mypy --platform darwin` all exiting `0`; and (4) an explicit statement that the post-push 3-OS by Python 3.8 to 3.14 CI matrix check remains outstanding until a maintainer pushes.
  - Observed evidence: Both prerequisite siblings (`dri5dn`, `ycln5u`) reside in `.aw/records/plans/executed/`, targeted 8-file suite passed (`435 passed in 65.00s`), full thorough suite and randomized whole-Set pytest passed (`4098 passed, 2 skipped` native-Windows-only on Linux), and all platform `mypy` and leak/path sanitizer checks exited `0`.
    - (1) Prerequisite siblings in `.aw/records/plans/executed/` (`ls .aw/records/plans/executed/ | grep -E "dri5dn|ycln5u"`, exit code `0`):
      ```text
      20261128-a1128-uiux-01-dri5dn-fix-tui-responsive-layout-modal-shortcuts-and-destructive-ac.ipd.md
      20261128-a1128-uiux-02-ycln5u-improve-tui-empty-states-search-shortcuts-crash-diff-parity.ipd.md
      ```
    - (2) Targeted 8-file suite (`python3 -m pytest tests/test_cli_negative_paths.py tests/test_cli_seams.py tests/test_cli.py tests/test_combined.py tests/test_explicit_api.py tests/test_status.py tests/test_status_clean_table.py tests/test_exec_cli.py -v`, exit code `0`):
      ```text
      ======================== 435 passed in 65.00s (0:01:05) ========================
      ```
    - (3) Whole-Set full suite (`aw suite --thorough` exit code `0`, plus randomized whole-Set `python3 -m pytest tests/ -p randomly -n 6 -rs` exit code `0` with `--randomly-seed=1376336980`, plus `mypy && mypy --platform win32 && mypy --platform darwin` and `mypy --python-version 3.10` all exit code `0`, plus `python3 scripts/sanitize_paths.py --check --all` and `aw sanitize --agent` exit code `0`):
      ```text
      === aw suite --thorough ===
      ================= 4098 passed, 2 skipped in 187.33s (0:03:07) ==================
      === python3 -m pytest tests/ -p randomly -n 6 -rs (--randomly-seed=1376336980) ===
      SKIPPED [1] tests/test_reconcile_core.py:1800: Native Windows normcase verification
      SKIPPED [1] tests/test_exec_identity.py:142: Native Windows PATHEXT resolution test
      ================= 4098 passed, 2 skipped in 162.96s (0:02:42) ==================
      === mypy && mypy --platform win32 && mypy --platform darwin ===
      Success: no issues found in 94 source files
      Success: no issues found in 94 source files
      Success: no issues found in 94 source files
      === mypy --python-version 3.10 ===
      Success: no issues found in 94 source files
      === aw sanitize --agent ===
      {"schema":"aw.agent/v1","kind":"result","cmd":"check-local-leaks","outcome":"clean","exit":0,"verified":true,"complete":true,"checked":1333,"findings":0,"evidence":["leak-scan"],"next":null}
      ```
    - (4) Post-push CI matrix follow-up: The full 3-OS (`ubuntu-latest`/`ubuntu-24.04`, `windows-latest`, `macos-latest`) by Python 3.8 to 3.14 GitHub Actions CI matrix check (`AGENTS.md` Matrix-validation discipline) has not run yet and remains outstanding until a maintainer pushes.
  - Result: pass

## Approval and execution gate

- Size assessment: exception
- Cohesion rationale: 5 E-items meet the 5-item guidance, while 10 Scope-Paths exceed the 8-path `IPD-Z603` advisory only because `docs/cli.md` and `docs/api.md` are synced alongside the 4 source and 4 test files for `UX-10`..`UX-16`. Orchestrator `6ypa0q` assigns `UX-10`..`UX-16` and whole-Set validation to this plan as Order 03, and sibling `ykk38s` points `Carrier: 26vvpj` here.

This plan must be reviewed and explicitly approved by a human (`- Status: approved`) with all blocking open questions resolved before execution, and executes only after `ycln5u` reaches `executed`. Do not auto-execute. When approved:
1. Execute each `E-*` item within `- Scope-Paths:` (applying the sibling overlap rule); any edit outside `- Scope-Paths:` or any declared path left unmodified must be justified at finalize time with `--scope-reason` / `--scope-ack`.
2. Verify every `V-*` item in a separate pass; you MUST paste the actual runner output for every test and type-check command (never claim success without running it, and report skipped tests as skipped).
3. Commit only scoped paths via `aw commit 26vvpj -- <paths>` and never push or tag without an explicit human request.
4. Complete the lifecycle transition through `aw ipd finalize` (never a hand-rolled `git mv` to `.aw/records/plans/executed/`): when running under a runner (`aw oc run` / `aw agy run`), the runner owns `aw ipd finalize`; in a standalone execution, the executor runs `aw ipd finalize 26vvpj` after all `E-*` items are `performed` and all `V-*` items are `pass`.
