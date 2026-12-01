# IPD: Fix CLI broken-pipe exit, choice errors, show arguments, and self-check config

- Date: 2026-11-30
- Kind: child
- Concern: bugs
- Scope: whole project (pubrun)
- Scope-Paths: src/pubrun/__main__.py, src/pubrun/report/checks.py, tests/test_cli_negative_paths.py, tests/test_checks_commands.py
- Item-Dependencies: none
- Status: to-review
- Work-Kind: bug
- Priority: high
- Set: a1130-bugs
- Order: 6
- Highest E allocated: 05
- Author: OpenCode Claude Opus 5.5
- Id: ezehkk

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md` (`.agents/workflows/technical-writing/technical-writing.md` in a legacy-layout install), including requirement 12 (diagrams).

## Workflow history

- 2026-12-01 to-review (aw set): status set to to-review
- 2026-11-30 /assess bugs (OpenCode Claude Opus 5.5): assessed; proposed 4 changes

## Goal

The `pubrun` command line is built in `src/pubrun/__main__.py`: `main()` wraps `_main_impl()`, which builds an `argparse` parser from the subclass `_SubcommandAwareArgumentParser` and dispatches the parsed command. `pubrun self-check` (`src/pubrun/report/checks.py`) reports install-health findings, including `config_invalid` for a config file that fails to parse. This plan fixes four defects, each reproduced at HEAD `2d7c8c3`:

1. `BUG-23` (Medium): a text command whose stdout reader closes early exits `120` and prints a Python traceback. Measured: `python -m pubrun show default config | head -1` printed `Exception ignored while flushing sys.stdout:` / `BrokenPipeError: [Errno 32] Broken pipe` and exited `120`; `status`, `show 1`, `methods 1`, `diff 1 2`, `cite`, and `--version` behave the same. `--json` and `--jsonl` exit `0`, because `emit_json` flushes explicitly. `main()` already turns a broken-pipe `OSError` into a silent exit `0`, but `print()` writes into a block-buffered stream, so the error surfaces only when the interpreter flushes stdout at shutdown, after `main()` has returned. The existing test `test_broken_pipe_exits_zero_silently_on_text_commands` (in `tests/test_report_checks_bugs.py`) passes only because its fake stdout raises from `write()`, which a real pipe does not do for short output.
2. `BUG-24` (Medium): an invalid value for any `choices=` option is reported as an unknown top-level command. Measured: `pubrun cite --style mla2` prints `argument <command>: unknown command 'mla2' (choose from: bench, bundle, cite, ...)` instead of the valid styles; `pubrun exec --console stat -- true` adds `Did you mean: status?`; `pubrun roots lst` lists the top-level commands instead of `list, add, remove, prune`. Every subparser inherits `_SubcommandAwareArgumentParser.error`, which rewrites any message containing `invalid choice`.
3. `BUG-25` (Low): `show` and `report` silently drop a third positional. Measured: `pubrun show 1 env logs`, `show env 1 logs`, and `show 1 env bogus` print the `env` section and exit `0`, although `docs/cli.md` says "Passing an unknown section or two section keywords exits `2`". The `config_extra` positional is meaningful only for `show run config <id>`, and every other form ignores it.
4. `BUG-26` (Low): `self-check` warns about, and `--strict` fails on, a file the config loader never reads. Measured with `HOME=<h>`, `XDG_CONFIG_HOME` elsewhere, cwd `<h>`, and a malformed `<h>/.config/pubrun/config.toml`: a `config_invalid` finding naming that file, and `self-check --strict` exit `1`, while `find_local_config_dir()` and `load_local_config()` both return `None`. `_config_file_findings` falls back to `Path.cwd()` and adds `.config/pubrun/config.toml` without the `_allow_dotconfig_in_dir` check the loader applies, which refuses the home directory.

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

- [ ] E-01 Flush stdout inside the broken-pipe guard of `main()` in `src/pubrun/__main__.py` (`BUG-23`), with tests in `tests/test_cli_negative_paths.py`.
  - Depends on: none
  - Change: in `main()`, wrap the `_main_impl(argv)` call in an inner `try`/`finally` whose `finally` flushes `sys.stdout` when it is not `None`, and keep the existing outer `except OSError` branch, so a broken-pipe error raised by that flush also reaches `_neutralize_broken_stdout` and `sys.exit(0)`. The flush runs on normal return and on `SystemExit`; when the flush fails with a broken pipe during a `SystemExit`, the outer branch exits `0`, as the existing guard already does for a broken pipe raised during a write. A non-broken-pipe `OSError` from the flush is re-raised, as today.
  - Tests to add (`tests/test_cli_negative_paths.py`, POSIX only, `skipif(os.name == "nt")` because Windows reports a closed pipe with different errors):
    - Parametrized over `["--version"]`, `["show", "default", "config"]`, and `["status", "--dir", <runs>]` (with one completed run written by `_write_run`): create `r, w = os.pipe()`, close `r`, start `[sys.executable, "-m", "pubrun", *args]` with `stdout=w`, `stderr=subprocess.PIPE`, `PYTHONPATH` set to `src`, and `NO_COLOR=1`/`PUBRUN_AUTO_START=false`, then close `w` in the parent. Assert `returncode == 0` and `stderr == b""`. HEAD (measured): `returncode == 120` and stderr `Exception ignored while flushing sys.stdout:` followed by `BrokenPipeError`.
  - Expected outcome: the new tests pass, and `tests/test_report_checks_bugs.py` `test_broken_pipe_exits_zero_silently_on_text_commands` still passes.
  - Execution state: pending

- [ ] E-02 Rewrite an `invalid choice` error as an unknown command only for the root parser's command positional, in `_SubcommandAwareArgumentParser.error` in `src/pubrun/__main__.py` (`BUG-24`), with tests in `tests/test_cli_negative_paths.py`.
  - Depends on: E-01
  - Change: apply the UX-01/UX-12 branch (the `"invalid choice" in message and _PRIMARY_COMMANDS` block) only when `self.prog == prog_name` and `message.startswith("argument <command>:")`. Any other `invalid choice` message (a subparser's `choices=` option, or the `roots` parser's `<action>` positional) falls through to `super().error(message)`, which prints that parser's usage and the standard `argument --style: invalid choice: 'mla2' (choose from 'apa', 'mla', 'chicago', 'bibtex')` text and exits `2`. The subcommand branch above it is unchanged.
  - Tests to add (`tests/test_cli_negative_paths.py`, class `TestCliUxErgonomics26vvpj`, in-process `main()` as `test_unknown_command_suggests_close_match` does):
    - `["pubrun", "cite", "--style", "mla2"]` exits `2`; stderr contains `invalid choice: 'mla2'` and `'bibtex'` and does not contain `unknown command`. HEAD (measured): `unknown command 'mla2' (choose from: bench, bundle, ...)`.
    - `["pubrun", "exec", "--console", "stat", "--", "true"]` exits `2`; stderr contains `argument --console` and does not contain `Did you mean: status`. HEAD (measured): `Did you mean: status?`.
    - `["pubrun", "roots", "lst"]` exits `2`; stderr contains `invalid choice: 'lst'` and `'list'` and does not contain `unknown command`. HEAD (measured): the top-level command list.
  - Expected outcome: the new tests pass, and `test_unknown_command_suggests_close_match` (`pubrun stats` suggests `status`) and `test_unknown_command_lists_primary_commands_only` still pass.
  - Execution state: pending

- [ ] E-03 Reject a third `show`/`report` positional outside `show run config <id>` with exit `2`, in `_main_impl` in `src/pubrun/__main__.py` (`BUG-25`), with tests in `tests/test_cli_negative_paths.py`.
  - Depends on: E-02
  - Change: at the top of the `if args.command in {"show", "report"}:` block that handles the `show config` keyword forms, before any of those forms returns, check `config_extra`. When it is not `None` and the form is not `run_dir == "run"` with `section == "config"`, call `_print_error` and `sys.exit(2)`. If `config_extra` is in `SHOW_SECTIONS` (import from `pubrun.report.diagnostics`, as the shifting block below does), use the existing message `Multiple sections specified: '<first>' and '<extra>'. Pass at most one section (logs, env, packages).`, where `<first>` is whichever of `run_dir` and `section` is a section keyword; otherwise print `Unexpected extra argument '<extra>'.`
  - Tests to add (`tests/test_cli_negative_paths.py`, subprocess `run_pubrun` with `--dir <runs>` and one completed run):
    - `show 1 env logs` and `show env 1 logs` exit `2`, stderr contains `Multiple sections specified`, and stdout is empty. HEAD (measured): exit `0` with the `[ Environment Variables ]` section on stdout.
    - `show 1 env bogus` and `show config default extra` exit `2`, stderr contains `Unexpected extra argument`. HEAD: exit `0`.
    - Guard: `show run config 1` exits `0`. Must keep passing.
  - Expected outcome: the new tests pass, and `test_show_unknown_section_exits_2_and_lists_valid_sections`, `test_show_section_with_filter_flags_still_succeeds`, and `tests/test_cli_diff_bugs.py` `test_show_section_before_run_selector_swaps_and_double_section_exits_2` still pass.
  - Execution state: pending

### Task group 2: Self-check config findings (`BUG-26`)

- [ ] E-04 Make `_config_file_findings` list only files the loader reads, in `src/pubrun/report/checks.py` (`BUG-26`), with tests in `tests/test_checks_commands.py`.
  - Depends on: none
  - Change: drop the `or Path.cwd()` fallback. When `find_local_config_dir()` returns `None`, check only the global file. Otherwise add `<dir>/.config/pubrun/config.toml` only when `pubrun.config._allow_dotconfig_in_dir(local_dir, home_dir=_safe_home_dir(), global_cfg_file=global_cfg)` is True, which replaces the local `same_as_global` comparison because that predicate already covers it, then add `<dir>/.pubrun.toml`. A malformed `.pubrun.toml` in cwd is still found, because `find_local_config_dir` returns cwd for any `.pubrun.toml` that is a file.
  - Tests to add (`tests/test_checks_commands.py`, beside `test_self_check_warns_on_malformed_ancestor_project_config`):
    - With `HOME` and `USERPROFILE` set to `tmp_path / "home"`, `XDG_CONFIG_HOME` and `APPDATA` set to `tmp_path / "xdg"`, cwd `tmp_path / "home"` (`monkeypatch.chdir` plus the `Path.cwd` patch the neighbouring test uses), and `home/.config/pubrun/config.toml` containing `bad = [`: `checks._config_file_findings()` has no `config_invalid` finding. HEAD (measured): one `config_invalid` finding naming that file.
    - Same layout, `run_pubrun("self-check", "--strict", "--json", cwd=<home>, env=<those variables>)`: the parsed `findings` contain no `config_invalid` code. HEAD (measured): `config_invalid` present, which alone made `--strict` exit `1`.
  - Expected outcome: the new tests pass, and `test_self_check_warns_on_malformed_ancestor_project_config` and the `TestMalformedConfigDetected` tests in `tests/test_report_checks_bugs.py` (root `.pubrun.toml`, project `.config/pubrun/config.toml`, user config, and `--strict`) still pass.
  - Execution state: pending

### Task group 3: Child validation

- [ ] E-05 Run the affected test files and three-platform `mypy`.
  - Depends on: E-01, E-02, E-03, E-04
  - Commands: `python -m pytest tests/test_cli_negative_paths.py tests/test_checks_commands.py tests/test_report_checks_bugs.py tests/test_cli_diff_bugs.py tests/test_show_sections.py tests/test_cli.py -v --no-cov -p randomly`, then `mypy`, `mypy --platform win32`, and `mypy --platform darwin`.
  - Expected outcome: every command exits `0`.
  - Execution state: pending

## Project conventions discovered (Step 0)

- `pyproject.toml` sets `addopts = "-p no:randomly"`; CI runs `pytest tests/ -v -p randomly --cov=src --cov-report=term-missing --cov-fail-under=82` on Python 3.8 to 3.14 and three operating systems. Targeted commands here add `--no-cov -p randomly`.
- CPython ignores `SIGPIPE`, so a write to a pipe whose read end is closed raises `BrokenPipeError`; the `BUG-23` test needs a real pipe, because a fake stdout cannot reproduce the shutdown flush.
- `add_subparsers()` builds every subparser with `type(parser)`, so a change to `_SubcommandAwareArgumentParser.error` reaches every subcommand; E-02 narrows by `self.prog` and the message prefix rather than by class.
- `config.find_local_config_dir`, `config._dir_has_local_config`, and `config._load_local_config_from_dir` all apply `_allow_dotconfig_in_dir`; E-04 makes `checks._config_file_findings` apply it too.
- Cite code by SYMBOL (`module.function`) or by a quoted content string, with a line number only appended to one of those and never alone: an offset expires before this plan executes (advisory `IPD-C801`).

## Findings

| ID | Severity | Remediation Risk (Axis) | Persona | Symbol & Summary |
|---|---|---|---|---|
| BUG-23 | Medium | Low (Functionality) | QA Engineer | `src/pubrun/__main__.py` (`main`): text commands exit `120` with a traceback on a closed stdout pipe, because the buffered output is flushed after the guard. Reproduced at HEAD. |
| BUG-24 | Medium | Low (Functionality) | Software Engineer | `src/pubrun/__main__.py` (`_SubcommandAwareArgumentParser.error`): every invalid `choices=` value is reported as an unknown top-level command, sometimes with a wrong suggestion. Reproduced at HEAD. |
| BUG-25 | Low | Low (Functionality) | QA Engineer | `src/pubrun/__main__.py` (`_main_impl`, show/report routing): a third positional is silently dropped, so two sections exit `0`. Reproduced at HEAD. |
| BUG-26 | Low | Low (Functionality) | Software Engineer | `src/pubrun/report/checks.py` (`_config_file_findings`): `self-check` parses `~/.config/pubrun/config.toml` as a local config the loader refuses. Reproduced at HEAD. |

## Proposed changes (ordered, validatable)

1. **`src/pubrun/__main__.py` `main` (E-01, Remediation Risk: Low, Functionality):** flush stdout inside the broken-pipe guard.
2. **`src/pubrun/__main__.py` `_SubcommandAwareArgumentParser.error` (E-02, Remediation Risk: Low, Functionality):** keep the unknown-command rewrite for the root command positional only.
3. **`src/pubrun/__main__.py` `_main_impl` (E-03, Remediation Risk: Low, Functionality):** a third `show` positional outside `show run config <id>` exits `2`.
4. **`src/pubrun/report/checks.py` `_config_file_findings` (E-04, Remediation Risk: Low, Functionality):** check the same files the loader reads.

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
- `tests/test_checks_commands.py`: the E-04 home-directory tests.
- E-05: the six-file `pytest` run, `mypy`, `mypy --platform win32`, and `mypy --platform darwin`.

## Spec / documentation sync

- No documentation change. `docs/cli.md` (show, "Passing an unknown section or two section keywords exits `2`") describes the behavior E-03 implements, and no document describes the misrouted choice error or the self-check fallback.
- No `.spec.md`, schema, CLI option, or config key changes.

## Open questions

None.

## Validation and cross-check (verify before reporting done)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'. Runtime-demonstration reachability rule: for each `V-*` item demanding the software be observed acting (such as a run, a dispatch, or a transition), as distinct from items demanding a diff, a file's content, or a test result, which are reachable by construction, name the code path that produces the observation or the sibling `E-*` that creates it, else the demand is UNDER-SCOPE.

- [ ] V-01 validates E-01
  - Required evidence: Paste the `git diff` hunk for `main()` in `src/pubrun/__main__.py`. Paste `pytest` output with exit code `0`, showing all three parametrized pipe cases and `test_broken_pipe_exits_zero_silently_on_text_commands` passing. Paste the output of `python -m pubrun show default config | head -1; echo "rc=${PIPESTATUS[0]}"` showing `rc=0` and no `Exception ignored` line (the observation is produced by `main()`, which E-01 changes).
  - Observed evidence:
  - Result: pending

- [ ] V-02 validates E-02
  - Required evidence: Paste the `git diff` hunk for `_SubcommandAwareArgumentParser.error`. Paste `pytest` output with exit code `0`, showing the `cite --style`, `exec --console`, and `roots lst` tests and the two existing unknown-command tests passing.
  - Observed evidence:
  - Result: pending

- [ ] V-03 validates E-03
  - Required evidence: Paste the `git diff` hunk for the `config_extra` check in `_main_impl`. Paste `pytest` output with exit code `0`, showing the four rejection tests, the `show run config 1` guard, and the three existing `show` tests named in E-03 passing.
  - Observed evidence:
  - Result: pending

- [ ] V-04 validates E-04
  - Required evidence: Paste the `git diff` hunk for `_config_file_findings` in `src/pubrun/report/checks.py`. Paste `pytest` output with exit code `0`, showing both home-directory tests, `test_self_check_warns_on_malformed_ancestor_project_config`, and the `TestMalformedConfigDetected` tests passing.
  - Observed evidence:
  - Result: pending

- [ ] V-05 validates E-05
  - Required evidence: Paste the output and exit code of every E-05 command: the six-file `pytest` run (exit `0`) and each `mypy` run (`Success: no issues found`).
  - Observed evidence:
  - Result: pending

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

Execution contract (applies once a human approves):
1. **Open questions gate:** All open questions are resolved (zero open questions). This plan has no prerequisite plans.
2. **Scope fence:** Declared scope is the four paths in `- Scope-Paths:`. If another path must be edited to complete the task correctly, make the edit and justify it with `--scope-reason` at finalization, and acknowledge any declared but unmodified path with `--scope-ack`. If a planned assertion fails because the code behaves differently than this plan states, record the observed behavior in the V-item and report it rather than weakening the test.
3. **Honesty rule:** Paste the actual command output in every `V-*` `Observed evidence:` field. Never claim that tests passed without running them, and report skipped tests as skipped.
4. **Path-scoped commits:** Commit only this plan's changed files with `aw commit ezehkk -- <paths>`. Never use `git add -A`, never commit unrelated files, and never push without an explicit human request.
5. **Lifecycle transition:** After every `E-*` item is `performed`, every `V-*` item is `pass`, and `aw ipd lint --phase pre-transition` passes: in a managed lane, report the completed work and evidence so the runner finalizes the transition; in a direct execution outside a managed lane, run `aw ipd finalize ezehkk`.
