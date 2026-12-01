# IPD: Fix CLI broken-pipe exit, choice errors, show arguments, and self-check config

- Date: 2026-11-30
- Kind: child
- Concern: bugs
- Scope: whole project (pubrun)
- Scope-Paths: src/pubrun/__main__.py, src/pubrun/report/checks.py, tests/test_cli_negative_paths.py, tests/test_checks_commands.py
- Item-Dependencies: none
- Status: executed
- Readiness: go-pending-approval
- Review-Depth: standard
- Work-Kind: bug
- Priority: high
- Set: a1130-bugs
- Order: 6
- Highest E allocated: 05
- Author: OpenCode Claude Opus 5.5
- Id: ezehkk

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md`, including requirement 12 (diagrams).

## Workflow history

- 2026-12-01 executed (aw agy run model=Gemini-4-Neon-High): aw agy run self-finalize: ezehkk verified (set a1130-bugs, attempt 1).
- 2026-12-01 approved (aw set): status set to approved
- 2026-12-01 /plan-review (Antigravity / Gemini 4 Neon (High)): APPROVE WITH REVISIONS APPLIED; PR-001..PR-004
- 2026-12-01 to-review (aw set): status set to to-review
- 2026-11-30 /assess bugs (OpenCode Claude Opus 5.5): assessed; proposed 4 changes

## Goal

The `pubrun` Command-Line Interface (CLI) is built in `src/pubrun/__main__.py`: `src/pubrun/__main__.py::main` wraps `src/pubrun/__main__.py::_main_impl`, which builds an `argparse` parser from the subclass `_SubcommandAwareArgumentParser` and dispatches the parsed command. `pubrun self-check` (`src/pubrun/report/checks.py`) reports install-health findings, including `config_invalid` for a config file that fails to parse. This plan fixes four defects, each reproduced at HEAD `2d7c8c3`:

1. `BUG-23` (Medium): a text command whose stdout reader closes early exits `120` and prints a Python traceback. Measured: `python -m pubrun show default config | head -1` printed `Exception ignored while flushing sys.stdout:` / `BrokenPipeError: [Errno 32] Broken pipe` and exited `120`; `status`, `show 1`, `methods 1`, `diff 1 2`, `cite`, and `--version` behave the same. `--json` and `--jsonl` exit `0`, because `src/pubrun/report/json_output.py::emit_json` flushes explicitly. `main()` already turns a broken-pipe `OSError` into a silent exit `0`, but `print()` writes into a block-buffered stream, so the error surfaces only when the interpreter flushes stdout at shutdown, after `main()` has returned. The existing test `tests/test_report_checks_bugs.py::test_broken_pipe_exits_zero_silently_on_text_commands` passes only because its fake stdout raises from `write()`, which a real pipe does not do for short output.
2. `BUG-24` (Medium): an invalid value for any `choices=` option is reported as an unknown top-level command. Measured: `pubrun cite --style mla2` prints `argument <command>: unknown command 'mla2' (choose from: bench, bundle, cite, ...)` instead of the valid styles; `pubrun exec --console stat -- true` adds `Did you mean: status?`; `pubrun roots lst` lists the top-level commands instead of `list, add, remove, prune`. Every subparser inherits `_SubcommandAwareArgumentParser.error`, which rewrites any message containing `invalid choice`.
3. `BUG-25` (Low): `show` and `report` silently drop a third positional. Measured: `pubrun show 1 env logs`, `show env 1 logs`, and `show 1 env bogus` print the `env` section and exit `0`, although `docs/cli.md` says "Passing an unknown section or two section keywords exits `2`". The `config_extra` positional is meaningful only for `show run config <id>`, and every other form ignores it.
4. `BUG-26` (Low): `self-check` warns about, and `--strict` fails on, a file the config loader never reads. Measured with `HOME=<h>`, `XDG_CONFIG_HOME` elsewhere, cwd `<h>`, and a malformed `<h>/.config/pubrun/config.toml`: a `config_invalid` finding naming that file, and `self-check --strict` exit `1`, while `src/pubrun/config.py::find_local_config_dir` and `src/pubrun/config.py::load_local_config` both return `None`. `src/pubrun/report/checks.py::_config_file_findings` falls back to `Path.cwd()` and adds `.config/pubrun/config.toml` without the `src/pubrun/config.py::_allow_dotconfig_in_dir` check the loader applies, which refuses the home directory.

```mermaid
flowchart TD
    P["argparse error in parser X"] --> Q{"E-02: X is the root parser and the failing argument is the command positional?"}
    Q -->|"yes"| U["unknown command, primary list, Did you mean"]
    Q -->|"no"| S["argparse default: argument --style: invalid choice ... choose from 'apa', ..."]
    M["main()"] --> I["_main_impl()"] --> F["E-01: flush stdout inside the guard"]
    F -->|"BrokenPipeError"| Z["redirect stdout to devnull, exit 0"]
```

## Detailed Implementation Checklist (TODO)

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: write for a modest executor that cannot hold much in its head. Each E-item is one step (one concern, about one file, executable in one focused pass) and its V-item names each unit it covers with its own check; a plan stays at about 5 E-items and 8 work Scope-Paths, else split it into more child plans (guidance, `IPD-Z603`). Accepted execution states: blocked, failed, pending, performed; terminal gate demands 'performed'.

Test rule for every E-item: tests call `pubrun.__main__.main([...])` in-process with `pytest.raises(SystemExit)` and `capsys`, or run `python -m pubrun` in a subprocess with `PYTHONPATH` set to `src` (the `run_pubrun` helpers), or call `checks._config_file_findings()`, and assert on exit codes, stdout, stderr, and findings. No test may read production source or replace `sys.stdout` with a fake object for `BUG-23`. Each test below states the value HEAD produces, so it must fail before the fix.

### Task group 1: CLI entry point and parser (`BUG-23`, `BUG-24`, `BUG-25`)

- [x] E-01 Flush stdout inside the broken-pipe guard of `src/pubrun/__main__.py::main` (`BUG-23`), with tests in `tests/test_cli_negative_paths.py`.
  - Depends on: none
  - Change: in `src/pubrun/__main__.py::main`, wrap the `_main_impl(argv)` call in an inner `try`/`finally` whose `finally` flushes `sys.stdout` when `sys.stdout is not None and not getattr(sys.stdout, "closed", False)`, and keep the existing outer `except OSError` branch, so a broken-pipe error raised by that flush also reaches `_neutralize_broken_stdout` and `sys.exit(0)`. The flush runs on normal return and on `SystemExit`; when the flush fails with a broken pipe during a `SystemExit`, the outer branch exits `0`, as the existing guard already does for a broken pipe raised during a write. Guarding on `closed` prevents an already-closed stream from raising `ValueError` and masking an exit. A non-broken-pipe `OSError` from the flush is re-raised, as today.
  - Tests to add (`tests/test_cli_negative_paths.py`, Portable Operating System Interface (POSIX) only, `skipif(os.name == "nt")` because Windows reports a closed pipe with different errors):
    - Parametrized over `["--version"]`, `["show", "default", "config"]`, and `["status", "--dir", <runs>]` (with one completed run written by `_write_run`): create `r, w = os.pipe()`, close `r`, start `[sys.executable, "-m", "pubrun", *args]` with `stdout=w`, `stderr=subprocess.PIPE`, `PYTHONPATH` set to `src`, and `NO_COLOR=1`/`PUBRUN_AUTO_START=false`, then close `w` in the parent. Assert `returncode == 0` and `stderr == b""`. HEAD (measured): `returncode == 120` and stderr `Exception ignored while flushing sys.stdout:` followed by `BrokenPipeError`.
  - Expected outcome: the new tests pass, and existing broken-pipe text-command exit behavior (currently covered by tests such as `tests/test_report_checks_bugs.py::test_broken_pipe_exits_zero_silently_on_text_commands`) continues to pass.
  - Execution state: performed

- [x] E-02 Rewrite an `invalid choice` error as an unknown command only for the root parser's command positional, in `src/pubrun/__main__.py::_SubcommandAwareArgumentParser.error` (`BUG-24`), with tests in `tests/test_cli_negative_paths.py`.
  - Depends on: E-01
  - Change: apply the User Experience (UX)-01/UX-12 branch (the `"invalid choice" in message and _PRIMARY_COMMANDS` block) only when `self.prog == prog_name` and `message.startswith("argument <command>:")`. Any other `invalid choice` message (a subparser's `choices=` option, or the `roots` parser's `<action>` positional) falls through to `super().error(message)`, which prints that parser's usage and the standard `argument --style: invalid choice: 'mla2' (choose from 'apa', 'mla', 'chicago', 'bibtex')` text and exits `2`. The subcommand branch above it is unchanged.
  - Tests to add (`tests/test_cli_negative_paths.py`, class `TestCliUxErgonomics26vvpj`, in-process `main()` as `test_unknown_command_suggests_close_match` does):
    - `["pubrun", "cite", "--style", "mla2"]` exits `2`; stderr contains `invalid choice: 'mla2'` and `'bibtex'` and does not contain `unknown command`. HEAD (measured): `unknown command 'mla2' (choose from: bench, bundle, ...)`.
    - `["pubrun", "exec", "--console", "stat", "--", "true"]` exits `2`; stderr contains `argument --console` and does not contain `Did you mean: status`. HEAD (measured): `Did you mean: status?`.
    - `["pubrun", "roots", "lst"]` exits `2`; stderr contains `invalid choice: 'lst'` and `'list'` and does not contain `unknown command`. HEAD (measured): the top-level command list.
  - Expected outcome: the new tests pass, and existing unknown-command suggestion and primary-command-only error behaviors (currently covered by tests such as `test_unknown_command_suggests_close_match` and `test_unknown_command_lists_primary_commands_only`) continue to pass.
  - Execution state: performed

- [x] E-03 Reject a third `show`/`report` positional outside `show run config <id>` with exit `2`, in `src/pubrun/__main__.py::_main_impl` (`BUG-25`), with tests in `tests/test_cli_negative_paths.py`.
  - Depends on: E-02
  - Change: at the top of the `if args.command in {"show", "report"}:` block that handles the `show config` keyword forms, before any of those forms returns, check `_extra` (`config_extra`). When `_extra is not None` and the form is not `_rd == "run"` with `_sec == "config"`, call `_print_error` and `sys.exit(2)`. Compute `_first_sec = _rd if _rd in SHOW_SECTIONS else (_sec if _sec in SHOW_SECTIONS else None)` (importing `SHOW_SECTIONS` from `pubrun.report.diagnostics`, as the shifting block below does). If `_extra in SHOW_SECTIONS and _first_sec is not None`, print `f"Multiple sections specified: '{_first_sec}' and '{_extra}'. Pass at most one section ({', '.join(SHOW_SECTIONS)})."` (matching the existing two-section error format); otherwise (including when `_extra` is a section keyword but neither `_rd` nor `_sec` is, such as `show 1 bogus logs` or `show config default logs`) print `f"Unexpected extra argument '{_extra}'."`
  - Tests to add (`tests/test_cli_negative_paths.py`, subprocess `run_pubrun` with `--dir <runs>` and one completed run):
    - `show 1 env logs` and `show env 1 logs` exit `2`, stderr contains `Multiple sections specified`, and stdout is empty. HEAD (measured): exit `0` with the `[ Environment Variables ]` section on stdout.
    - `show 1 env bogus`, `show config default extra`, and `show 1 bogus logs` exit `2`, stderr contains `Unexpected extra argument` (and never `'None'`). HEAD: exit `0` for `show 1 env bogus` and `show config default extra`.
    - Guard: `show run config 1` exits `0`. Must keep passing.
  - Expected outcome: the new tests pass, and existing unknown-section rejection, filtered section show, and swapped/double-section behaviors (currently covered by tests such as `test_show_unknown_section_exits_2_and_lists_valid_sections`, `test_show_section_with_filter_flags_still_succeeds`, and `tests/test_cli_diff_bugs.py::test_show_section_before_run_selector_swaps_and_double_section_exits_2`) continue to pass.
  - Execution state: performed

### Task group 2: Self-check config findings (`BUG-26`)

- [x] E-04 Make `src/pubrun/report/checks.py::_config_file_findings` list only files the loader reads (`BUG-26`), with tests in `tests/test_checks_commands.py`.
  - Depends on: none
  - Change: drop the `or Path.cwd()` fallback (and remove the unused `from pathlib import Path` local import). When `find_local_config_dir()` returns `None`, check only the global file. Otherwise add `<dir>/.config/pubrun/config.toml` only when `pubrun.config._allow_dotconfig_in_dir(local_dir, home_dir=_safe_home_dir(), global_cfg_file=global_cfg)` is True (which replaces the local `same_as_global` comparison because that predicate already covers it), then add `<dir>/.pubrun.toml`. A malformed `.pubrun.toml` in cwd is still found, because `find_local_config_dir` returns cwd for any `.pubrun.toml` that is a file.
  - Tests to add (`tests/test_checks_commands.py`, beside `test_self_check_warns_on_malformed_ancestor_project_config`):
    - With `HOME` and `USERPROFILE` set to `tmp_path / "home"`, `XDG_CONFIG_HOME` and `APPDATA` set to `tmp_path / "xdg"`, cwd `tmp_path / "home"` (`monkeypatch.chdir` plus the `Path.cwd` patch the neighbouring test uses), and `home/.config/pubrun/config.toml` containing `bad = [`: `checks._config_file_findings()` has no `config_invalid` finding (exercises the `find_local_config_dir() is None` branch). HEAD (measured): one `config_invalid` finding naming that file.
    - Same layout with an additional valid `home/.pubrun.toml` (`[core]\noutput_dir = "runs"\n`) beside the malformed `home/.config/pubrun/config.toml`: `find_local_config_dir()` returns `home`, and `checks._config_file_findings()` still has no `config_invalid` finding (exercises the `_allow_dotconfig_in_dir(...) is False` guard directly). HEAD: one `config_invalid` finding naming `home/.config/pubrun/config.toml`.
    - Subprocess check: `run_pubrun("self-check", "--strict", "--json", cwd=<home>, env=<those variables>)` with malformed `home/.config/pubrun/config.toml` and no `.pubrun.toml`: the parsed `findings` contain no `config_invalid` code. HEAD (measured): `config_invalid` present, which alone made `--strict` exit `1`.
  - Expected outcome: the new tests pass, and existing ancestor malformed-config detection and malformed root/local/user/`--strict` config checks (currently covered by tests such as `test_self_check_warns_on_malformed_ancestor_project_config` and `tests/test_report_checks_bugs.py::TestMalformedConfigDetected`) continue to pass.
  - Execution state: performed

### Task group 3: Child validation

- [x] E-05 Run the affected test files and full `mypy` type-check commands (matching `.github/workflows/ci.yml` `typecheck`).
  - Depends on: E-01, E-02, E-03, E-04
  - Commands: `python -m pytest tests/test_cli_negative_paths.py tests/test_checks_commands.py tests/test_report_checks_bugs.py tests/test_cli_diff_bugs.py tests/test_show_sections.py tests/test_cli.py -v --no-cov -p randomly`, then `mypy`, `mypy --python-version 3.10`, `mypy --platform win32`, and `mypy --platform darwin`.
  - Expected outcome: every command exits `0` with zero failures and `Success: no issues found in <N> source files` (re-derived at execution time). Post-push note (`AGENTS.md#Matrix-validation discipline`): CLI entry paths and cross-platform config discovery must also be validated on the full 3-OS x Python 3.8 to 3.14 Continuous Integration (CI) matrix after push.
  - Execution state: performed

## Project conventions discovered (Step 0)

- `pyproject.toml` sets `addopts = "-p no:randomly"`; CI runs `pytest tests/ -v -p randomly --cov=src --cov-report=term-missing --cov-fail-under=82` on Python 3.8 to 3.14 and three operating systems, and `.github/workflows/ci.yml` (`typecheck`) runs `mypy`, `mypy --python-version 3.10`, `mypy --platform win32`, and `mypy --platform darwin`. Targeted commands here add `--no-cov -p randomly`.
- CPython ignores `SIGPIPE`, so a write to a pipe whose read end is closed raises `BrokenPipeError`; the `BUG-23` test needs a real pipe, because a fake stdout cannot reproduce the shutdown flush.
- `add_subparsers()` builds every subparser with `type(parser)`, so a change to `_SubcommandAwareArgumentParser.error` reaches every subcommand; E-02 narrows by `self.prog` and the message prefix rather than by class.
- `src/pubrun/config.py::find_local_config_dir`, `src/pubrun/config.py::_dir_has_local_config`, and `src/pubrun/config.py::_load_local_config_from_dir` all apply `src/pubrun/config.py::_allow_dotconfig_in_dir`; E-04 makes `src/pubrun/report/checks.py::_config_file_findings` apply it too.
- Cite code by `path::Symbol` (or by a quoted content string), with a line number only appended to an anchor as a hint and never alone: an offset expires before this plan executes (advisory `IPD-C801`).

## Findings

| ID | Severity | Remediation Risk (Axis) | Persona | Symbol & Summary |
|---|---|---|---|---|
| BUG-23 | Medium | Low (Functionality) | Quality Assurance (QA) Engineer | `src/pubrun/__main__.py::main`: text commands exit `120` with a traceback on a closed stdout pipe, because the buffered output is flushed after the guard. Reproduced at HEAD. |
| BUG-24 | Medium | Low (Functionality) | Software Engineer | `src/pubrun/__main__.py::_SubcommandAwareArgumentParser.error`: every invalid `choices=` value is reported as an unknown top-level command, sometimes with a wrong suggestion. Reproduced at HEAD. |
| BUG-25 | Low | Low (Functionality) | QA Engineer | `src/pubrun/__main__.py::_main_impl` (show/report routing): a third positional is silently dropped, so two sections exit `0`. Reproduced at HEAD. |
| BUG-26 | Low | Low (Functionality) | Software Engineer | `src/pubrun/report/checks.py::_config_file_findings`: `self-check` parses `~/.config/pubrun/config.toml` as a local config the loader refuses. Reproduced at HEAD. |

## Proposed changes (ordered, validatable)

1. **`src/pubrun/__main__.py::main` (E-01, Remediation Risk: Low, Functionality):** flush open stdout inside the broken-pipe guard.
2. **`src/pubrun/__main__.py::_SubcommandAwareArgumentParser.error` (E-02, Remediation Risk: Low, Functionality):** keep the unknown-command rewrite for the root command positional only.
3. **`src/pubrun/__main__.py::_main_impl` (E-03, Remediation Risk: Low, Functionality):** reject a third `show`/`report` positional outside `show run config <id>` with exit `2` (emitting `Multiple sections specified` only when both `config_extra` and an earlier positional are section keywords, else `Unexpected extra argument`).
4. **`src/pubrun/report/checks.py::_config_file_findings` (E-04, Remediation Risk: Low, Functionality):** check only the files the loader reads (drop `or Path.cwd()` and guard `.config/pubrun/config.toml` with `_allow_dotconfig_in_dir`).

## Deferred / out of scope (with reason)

- `CHANGELOG.md` is not edited here.
  - Carrier-Declined: the release-notes workflow drafts changelog entries from the executed changes at release time.
- `difflib` suggestions for a nested `choices=` value (for example `cite --style ml` suggesting `mla`).
  - Carrier-Declined: a new feature, not a defect fix; E-02 restores argparse's own message, which lists every valid choice.

## Scope check

- Over-scope: none.
- Under-scope: none. `tests/test_report_checks_bugs.py`, `tests/test_cli_diff_bugs.py`, `tests/test_show_sections.py`, and `tests/test_cli.py` are run by E-05 but not edited. `docs/cli.md` already states the exit `2` that E-03 implements.

## Required tests / validation

- `tests/test_cli_negative_paths.py`: the E-01 pipe tests, the E-02 choice tests, and the E-03 `show` tests.
- `tests/test_checks_commands.py`: the E-04 home-directory tests (both `find_local_config_dir() is None` and valid `home/.pubrun.toml` + malformed `home/.config/pubrun/config.toml` cases, plus subprocess `self-check --strict --json`).
- E-05: the six-file `pytest` run, `mypy`, `mypy --python-version 3.10`, `mypy --platform win32`, and `mypy --platform darwin` (plus post-push 3-OS x Python 3.8 to 3.14 CI matrix verification per `AGENTS.md#Matrix-validation discipline`).

## Spec / documentation sync

- No documentation change. `docs/cli.md` (show, "Passing an unknown section or two section keywords exits `2`") describes the behavior E-03 implements, and no document describes the misrouted choice error or the self-check fallback.
- No `.spec.md`, schema, CLI option, or config key changes.

## Open questions

None.

## Validation and cross-check (verify before reporting done)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'. Runtime-demonstration reachability rule: for each `V-*` item demanding the software be observed acting (such as a run, a dispatch, or a transition), as distinct from items demanding a diff, a file's content, or a test result, which are reachable by construction, name the code path that produces the observation or the sibling `E-*` that creates it, else the demand is UNDER-SCOPE.

- [x] V-01 validates E-01
  - Required evidence: Paste the `git diff` hunk for `main()` in `src/pubrun/__main__.py` (confirming `sys.stdout is not None and not getattr(sys.stdout, "closed", False)` flush inside the guard). Paste `pytest` output with exit code `0`, confirming at execution time that all three parametrized real-pipe cases pass alongside existing text-command broken-pipe behavior (non-binding pointer in E-01). Paste the output of `python -m pubrun show default config | head -1; echo "rc=${PIPESTATUS[0]}"` showing `rc=0` and no `Exception ignored` line (the observation is produced by `src/pubrun/__main__.py::main`, which E-01 changes).
  - Observed evidence:
    ```diff
    diff --git a/src/pubrun/__main__.py b/src/pubrun/__main__.py
    @@ -5286,7 +5286,11 @@ def main(argv: Optional[List[str]] = None) -> None:
             argv: Full argument vector including the program name (defaults to ``sys.argv``).
         """
         try:
    -        _main_impl(argv)
    +        try:
    +            _main_impl(argv)
    +        finally:
    +            if sys.stdout is not None and not getattr(sys.stdout, "closed", False):
    +                sys.stdout.flush()
         except OSError as exc:
             from pubrun.report.json_output import (
                 _is_broken_pipe_error,
    ```
    Pytest output (exit code `0`, `--randomly-seed=2501909513`):
    ```text
    tests/test_cli_negative_paths.py::test_closed_stdout_pipe_exits_zero_silently[version] PASSED [ 24%]
    tests/test_cli_negative_paths.py::test_closed_stdout_pipe_exits_zero_silently[show-default-config] PASSED [ 24%]
    tests/test_cli_negative_paths.py::test_closed_stdout_pipe_exits_zero_silently[status] PASSED [ 25%]
    tests/test_report_checks_bugs.py::TestCliEdgeCaseHardening::test_broken_pipe_exits_zero_silently_on_text_commands[status] PASSED [ 70%]
    tests/test_report_checks_bugs.py::TestCliEdgeCaseHardening::test_broken_pipe_exits_zero_silently_on_text_commands[show] PASSED [ 70%]
    tests/test_report_checks_bugs.py::TestCliEdgeCaseHardening::test_broken_pipe_exits_zero_silently_on_text_commands[methods] PASSED [ 71%]
    ============================= 426 passed in 51.21s =============================
    ```
    Runtime closed-pipe check (`PYTHONPATH=src python -m pubrun show default config | head -1; echo "rc=${PIPESTATUS[0]}"`, exit code `0`):
    ```text
    # ==========================================
    rc=0
    ```
  - Result: pass

- [x] V-02 validates E-02
  - Required evidence: Paste the `git diff` hunk for `src/pubrun/__main__.py::_SubcommandAwareArgumentParser.error`. Paste `pytest` output with exit code `0`, confirming at execution time that the `cite --style`, `exec --console`, and `roots lst` tests pass alongside existing unknown-command suggestion and primary-command-only error behaviors (non-binding pointers in E-02).
  - Observed evidence:
    ```diff
    diff --git a/src/pubrun/__main__.py b/src/pubrun/__main__.py
    @@ -5330,7 +5334,12 @@ def _main_impl(argv: Optional[List[str]] = None) -> None:

                 # UX-01 / UX-12: Rewrite "invalid choice" errors to show only primary
                 # commands in alphabetical order and suggest close matches.
    -            if "invalid choice" in message and _PRIMARY_COMMANDS:
    +            if (
    +                self.prog == prog_name
    +                and message.startswith("argument <command>:")
    +                and "invalid choice" in message
    +                and _PRIMARY_COMMANDS
    +            ):
                     import difflib
    ```
    Pytest output (exit code `0`, `--randomly-seed=2501909513`):
    ```text
    tests/test_cli_negative_paths.py::TestTopLevelCliInProcess::test_unknown_command_lists_primary_commands_only PASSED [ 26%]
    tests/test_cli_negative_paths.py::TestCliUxErgonomics26vvpj::test_invalid_exec_console_choice_does_not_suggest_top_level_command PASSED [ 30%]
    tests/test_cli_negative_paths.py::TestCliUxErgonomics26vvpj::test_invalid_cite_style_choice_reports_real_choices PASSED [ 30%]
    tests/test_cli_negative_paths.py::TestCliUxErgonomics26vvpj::test_unknown_command_suggests_close_match PASSED [ 34%]
    tests/test_cli_negative_paths.py::TestCliUxErgonomics26vvpj::test_invalid_roots_action_choice_reports_roots_actions PASSED [ 34%]
    ============================= 426 passed in 51.21s =============================
    ```
  - Result: pass

- [x] V-03 validates E-03
  - Required evidence: Paste the `git diff` hunk for the `config_extra` check in `src/pubrun/__main__.py::_main_impl` (confirming `_first_sec is not None` guard before `Multiple sections specified`). Paste `pytest` output with exit code `0`, confirming at execution time that the five rejection tests (including `show 1 bogus logs`), the `show run config 1` guard, and existing unknown-section, filtered-section, and double-section `show` behaviors pass (non-binding pointers in E-03).
  - Observed evidence:
    ```diff
    diff --git a/src/pubrun/__main__.py b/src/pubrun/__main__.py
    @@ -6179,6 +6188,18 @@ def _main_impl(argv: Optional[List[str]] = None) -> None:
             _sec = getattr(args, "section", None)
             _extra = getattr(args, "config_extra", None)  # optional run id after `show run config`
             _out_dir = getattr(args, "dir", None)
    +        if _extra is not None and not (_rd == "run" and _sec == "config"):
    +            from pubrun.report.diagnostics import SHOW_SECTIONS
    +
    +            _first_sec = _rd if _rd in SHOW_SECTIONS else (_sec if _sec in SHOW_SECTIONS else None)
    +            if _extra in SHOW_SECTIONS and _first_sec is not None:
    +                _print_error(
    +                    f"Multiple sections specified: '{_first_sec}' and '{_extra}'. "
    +                    f"Pass at most one section ({', '.join(SHOW_SECTIONS)})."
    +                )
    +            else:
    +                _print_error(f"Unexpected extra argument '{_extra}'.")
    +            sys.exit(2)
             if _rd == "config":
    ```
    Pytest output (exit code `0`, `--randomly-seed=2501909513`):
    ```text
    tests/test_cli_negative_paths.py::TestDiagnosticsNegativePaths::test_show_third_positional_multiple_sections_exits_2[run-sec-sec] PASSED [ 17%]
    tests/test_cli_negative_paths.py::TestDiagnosticsNegativePaths::test_show_run_config_with_selector_still_succeeds PASSED [ 17%]
    tests/test_cli_negative_paths.py::TestDiagnosticsNegativePaths::test_show_unknown_section_exits_2_and_lists_valid_sections PASSED [ 19%]
    tests/test_cli_negative_paths.py::TestDiagnosticsNegativePaths::test_show_unexpected_third_positional_exits_2[run-sec-bogus] PASSED [ 19%]
    tests/test_cli_negative_paths.py::TestDiagnosticsNegativePaths::test_show_unexpected_third_positional_exits_2[config-default-extra] PASSED [ 20%]
    tests/test_cli_negative_paths.py::TestDiagnosticsNegativePaths::test_show_third_positional_multiple_sections_exits_2[sec-run-sec] PASSED [ 23%]
    tests/test_cli_negative_paths.py::TestDiagnosticsNegativePaths::test_show_unexpected_third_positional_exits_2[run-bogus-sec] PASSED [ 23%]
    tests/test_cli_negative_paths.py::TestCliUxErgonomics26vvpj::test_show_section_with_filter_flags_still_succeeds PASSED [ 32%]
    tests/test_cli_diff_bugs.py::TestCliSelectorsAndFixesKk83rk::test_show_section_before_run_selector_swaps_and_double_section_exits_2 PASSED [ 88%]
    ============================= 426 passed in 51.21s =============================
    ```
  - Result: pass

- [x] V-04 validates E-04
  - Required evidence: Paste the `git diff` hunk for `src/pubrun/report/checks.py::_config_file_findings`. Paste `pytest` output with exit code `0`, confirming at execution time that all three home-directory tests (no `.pubrun.toml`, valid `.pubrun.toml` + malformed `.config/pubrun/config.toml`, and subprocess `self-check --strict --json`) pass alongside existing ancestor malformed-config and malformed root/local/user/`--strict` config behaviors (non-binding pointers in E-04).
  - Observed evidence:
    ```diff
    diff --git a/src/pubrun/report/checks.py b/src/pubrun/report/checks.py
    @@ -122,23 +122,24 @@ def _config_file_findings() -> List[Dict[str, Any]]:
         """WARN for each config file ``resolve_config()`` would load that fails to parse."""
         findings: List[Dict[str, Any]] = []
         try:
    -        from pathlib import Path
    -        from pubrun.config import find_local_config_dir, get_global_config_dir, tomllib
    +        from pubrun.config import (
    +            _allow_dotconfig_in_dir,
    +            _safe_home_dir,
    +            find_local_config_dir,
    +            get_global_config_dir,
    +            tomllib,
    +        )
             global_cfg = get_global_config_dir() / "config.toml"
    -        local_dir = find_local_config_dir() or Path.cwd()
    -        local_deep = local_dir / ".config" / "pubrun" / "config.toml"
             candidates = [global_cfg]
    -        same_as_global = False
    -        try:
    -            same_as_global = os.path.samefile(local_deep, global_cfg)
    -        except OSError:
    -            same_as_global = (
    -                os.path.normcase(os.path.abspath(local_deep))
    -                == os.path.normcase(os.path.abspath(global_cfg))
    -            )
    -        if not same_as_global:
    -            candidates.append(local_deep)
    -        candidates.append(local_dir / ".pubrun.toml")
    +        local_dir = find_local_config_dir()
    +        if local_dir is not None:
    +            if _allow_dotconfig_in_dir(
    +                local_dir,
    +                home_dir=_safe_home_dir(),
    +                global_cfg_file=global_cfg,
    +            ):
    +                candidates.append(local_dir / ".config" / "pubrun" / "config.toml")
    +            candidates.append(local_dir / ".pubrun.toml")
         except Exception:
             return findings
    ```
    Pytest output (exit code `0`, `--randomly-seed=2501909513`):
    ```text
    tests/test_checks_commands.py::TestInspectReproducibilityAndPreflightCLI::test_self_check_ignores_home_dotconfig_when_no_local_config_found PASSED [  3%]
    tests/test_checks_commands.py::TestInspectReproducibilityAndPreflightCLI::test_self_check_ignores_home_dotconfig_beside_valid_home_pubrun_toml PASSED [  4%]
    tests/test_checks_commands.py::TestInspectReproducibilityAndPreflightCLI::test_self_check_warns_on_malformed_ancestor_project_config PASSED [  5%]
    tests/test_checks_commands.py::TestInspectReproducibilityAndPreflightCLI::test_self_check_strict_subprocess_ignores_unloaded_home_dotconfig PASSED [  5%]
    tests/test_report_checks_bugs.py::TestMalformedConfigDetected::test_self_check_strict_exits_nonzero_on_malformed_config PASSED [ 80%]
    tests/test_report_checks_bugs.py::TestMalformedConfigDetected::test_malformed_root_pubrun_toml_warns PASSED [ 80%]
    tests/test_report_checks_bugs.py::TestMalformedConfigDetected::test_malformed_user_config_warns PASSED [ 80%]
    tests/test_report_checks_bugs.py::TestMalformedConfigDetected::test_valid_config_emits_no_config_invalid PASSED [ 81%]
    tests/test_report_checks_bugs.py::TestMalformedConfigDetected::test_malformed_local_config_dir_toml_warns PASSED [ 81%]
    ============================= 426 passed in 51.21s =============================
    ```
  - Result: pass

- [x] V-05 validates E-05
  - Required evidence: Paste the output and exit code of every E-05 command: the six-file `pytest` run (exit `0`, zero failures) and all four `mypy` runs (`mypy`, `mypy --python-version 3.10`, `mypy --platform win32`, `mypy --platform darwin`, each exiting `0` with `Success: no issues found in <N> source files`, re-derived at execution time).
  - Observed evidence:
    Six-file `pytest` command (`python -m pytest tests/test_cli_negative_paths.py tests/test_checks_commands.py tests/test_report_checks_bugs.py tests/test_cli_diff_bugs.py tests/test_show_sections.py tests/test_cli.py -v --no-cov -p randomly`, exit code `0`):
    ```text
    Using --randomly-seed=2501909513
    collected 426 items
    ============================= 426 passed in 51.21s =============================
    ```
    Four `mypy` commands (each exit code `0`):
    ```text
    mypy -> Success: no issues found in 94 source files (rc=0)
    mypy --python-version 3.10 -> Success: no issues found in 94 source files (rc=0)
    mypy --platform win32 -> Success: no issues found in 94 source files (rc=0)
    mypy --platform darwin -> Success: no issues found in 94 source files (rc=0)
    ```
  - Result: pass

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

Execution contract (applies once a human approves):
1. **Open questions gate:** All open questions are resolved (zero open questions). This plan has no prerequisite plans.
2. **Scope fence:** Declared scope is the four paths in `- Scope-Paths:`. If another path must be edited to complete the task correctly, make the edit and justify it with `--scope-reason` at finalization, and acknowledge any declared but unmodified path with `--scope-ack`. If a planned assertion fails because the code behaves differently than this plan states, record the observed behavior in the V-item and report it rather than weakening the test.
3. **Honesty rule:** Paste the actual command output in every `V-*` `Observed evidence:` field. Never claim that tests passed without running them, and report skipped tests as skipped.
4. **Path-scoped commits:** Commit only this plan's changed files with `aw commit ezehkk -- <paths>`. Never use `git add -A`, never commit unrelated files, and never push without an explicit human request.
5. **Lifecycle transition:** After every `E-*` item is `performed`, every `V-*` item is `pass`, and `aw ipd lint --phase pre-transition` passes: in a managed lane, report the completed work and evidence so the runner finalizes the transition; in a direct execution outside a managed lane, run `aw ipd finalize ezehkk`. Never hand-roll `git mv` to `executed/`.
