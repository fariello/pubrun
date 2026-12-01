# IPD: Fix TUI config save, path sanitizer, and run whole-Set verification

- Date: 2026-11-30
- Kind: child
- Concern: bugs
- Scope: whole project (pubrun)
- Scope-Paths: src/pubrun/tui/widgets/config.py, scripts/sanitize_paths.py, tests/test_tui_bugs.py, tests/test_sanitize_paths.py
- Item-Dependencies: executed:92iawz, executed:c63js0, executed:ny80gv, executed:xksu8b, executed:pug9c6, executed:ezehkk, executed:d8nsud
- Status: to-review
- Work-Kind: bug
- Priority: high
- Set: a1130-bugs
- Order: 8
- Highest E allocated: 05
- Author: OpenCode Claude Opus 5.5
- Id: a67a3m

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md` (`.agents/workflows/technical-writing/technical-writing.md` in a legacy-layout install), including requirement 12 (diagrams).

## Workflow history

- 2026-12-01 to-review (aw set): status set to to-review
- 2026-11-30 /assess bugs (OpenCode Claude Opus 5.5): assessed; proposed 3 changes

## Goal

The `Project Config` tab of `pubrun tui` (`ConfigPanel` in `src/pubrun/tui/widgets/config.py`) edits a handful of settings and saves them to the project's `.pubrun.toml`. `scripts/sanitize_paths.py` is the checkout-only pre-commit hook (`sanitize-paths`) and CI check (`secret-scan.yml`, `--check --all`) that finds home-directory paths, the machine hostname, and optionally IP addresses, and rewrites them with `--fix`. This plan fixes three defects, each reproduced at HEAD `2d7c8c3`, then runs the verification for the whole Set `a1130-bugs` after the seven sibling plans are executed:

1. `BUG-31` (Medium): Save copies `.config/pubrun/config.toml` into a new `.pubrun.toml`, which then shadows it. The local tier merges both files and `.pubrun.toml` wins (`docs/configuration.md`, "single precedence tier"). Measured with the Textual pilot in a project that has only `.config/pubrun/config.toml` (`[core] output_dir = "dot_runs"`, `[capture.packages] mode = "none"`): one Save with no edits writes `.pubrun.toml` containing `[capture.packages] mode = "none"` and `output_dir = "dot_runs"`; after the user edits `.config/pubrun/config.toml` to `edited_runs` and `full`, `resolve_config()` still returns `dot_runs` and `none`. When no `.pubrun.toml` exists, `save_settings` seeds the new file from `load_local_config()`, which returns the merged local tier, and then writes every panel field, including values that came from `.config/pubrun/config.toml`.
2. `BUG-32` (Low): `--fix` rewrites every CRLF line ending in a file to LF. Measured: a file containing `b"line one\r\nsee /home/alice/data\r\nline three\r\n"` becomes `b"line one\nsee ~/data\nline three\n"` after `main(["--fix", "--scrub", "home-any", "--repo-root", <dir>, <file>])`. `_read_worktree` and `_read_staged` both return `text.replace("\r\n", "\n").replace("\r", "\n")`, and `main` writes the result with `Path.write_text`. In staged mode the script then runs `git add`, which stages the whole-file line-ending change.
3. `BUG-33` (Low): the `home-any` and `hostname` rules match inside longer words, paths, and URLs. Measured with `scan_text`: `https://example.org/Users/carol/install` becomes `https://example.org~/install`, `/srv/home/bob/x` becomes `/srv~/x`, and with the hostname needle `build`, `Run the build step, then rebuild: buildkite` becomes `Run the <host> step, then re<host>: <host>kite` (3 findings). `_HOME_ANY_RE` has no left boundary, and `build_rules` compiles each hostname needle as a bare `re.escape(needle)`. `--check` therefore fails the commit hook and CI on legitimate text. The benchmark scrubber `_scrub_pii_substrings` in `src/pubrun/_bench/harness.py` already wraps needles in `(?<![A-Za-z0-9_])` and `(?![A-Za-z0-9_])`.

E-05 then runs the full test suite, three-platform `mypy`, and the repository sanitizer check on the merged result of all eight children.

```mermaid
flowchart LR
    D[".config/pubrun/config.toml"] -->|"load_settings: form values"| F["ConfigPanel form"]
    F -->|"E-01: write a key that came from .config only if the user changed it"| P[".pubrun.toml"]
    W["file bytes (CRLF)"] -->|"E-02: no newline rewrite on read or write"| S["scan_text"]
    S -->|"E-03: anchored home-any and hostname rules"| O["--check / --fix result"]
```

## Detailed Implementation Checklist (TODO)

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: write for a modest executor that cannot hold much in its head. Each E-item is one step (one concern, about one file, executable in one focused pass) and its V-item names each unit it covers with its own check; a plan stays at about 5 E-items and 8 work Scope-Paths, else split it into more child plans (guidance, `IPD-Z603`). Accepted execution states: blocked, failed, pending, performed; terminal gate demands 'performed'.

Test rule for every E-item: TUI tests mount `PubrunTUIApp` with `run_test()` and call `ConfigPanel.save_settings()`, then read the written file and call `pubrun.config.resolve_config()`; sanitizer tests call the module's `scan_text`, `build_rules`, and `main`, loaded the way `tests/test_sanitize_paths.py` already loads it, and assert on returned findings, rewritten text, exit codes, and file bytes. No test may read production source. Each test below states the value HEAD produces, so it must fail before the fix.

### Task group 1: TUI config save (`BUG-31`)

- [ ] E-01 Stop `ConfigPanel.save_settings` in `src/pubrun/tui/widgets/config.py` from copying `.config/pubrun/config.toml` values into a new `.pubrun.toml` (`BUG-31`), with tests in `tests/test_tui_bugs.py`.
  - Depends on: none
  - Change 1: in the `else:` branch of `save_settings` (no existing target file), replace `raw_local = load_local_config()` and the `local_conf = dict(raw_local) ...` line with `local_conf: Dict[str, Any] = {}`. The branch for an existing `.pubrun.toml`, which already starts from that file's own parsed content, is unchanged.
  - Change 2: in `load_settings`, after `resolve_config_with_provenance()`, record `self._dotconfig_keys`: the panel's dotted keys (the keys of `_initial_field_values`) whose provenance `layer` is `"local"` and which are absent from the flattened content of the target `.pubrun.toml` (read with `tomllib` only when `self._target_path()` is a regular file; on a read or parse error, treat it as empty). Initialize `self._dotconfig_keys` to an empty set in `__init__` beside `_env_overridden_keys`.
  - Change 3: in `_should_write_key`, apply the existing env rule to these keys as well: when `dotted_key` is in `self._env_overridden_keys` or in `self._dotconfig_keys`, write it only if `current_value != self._initial_field_values.get(dotted_key)`. Update the docstring to say so.
  - Tests to add (`tests/test_tui_bugs.py`):
    - In `tmp_path` (the autouse `isolated_cwd` fixture makes it the current directory), create `.git/` and `.config/pubrun/config.toml` containing `[core]\noutput_dir = "dot_runs"\n[capture.packages]\nmode = "none"\n`. Mount `PubrunTUIApp(output_dir=str(tmp_path / "runs"))`, call `save_settings()` with no edits, and parse `tmp_path / ".pubrun.toml"` with `tomllib`: it has no `capture` table and no `core.output_dir`, and still has `core.auto_start`. Then rewrite `.config/pubrun/config.toml` with `edited_runs` and `full`: `resolve_config()["capture"]["packages"]["mode"] == "full"` and `resolve_config()["core"]["output_dir"]` ends with `edited_runs`. HEAD (measured): the file contains both copied keys, and the resolved values stay `dot_runs` and `none`.
    - Same project, but set `#cfg-output-dir` to `mine` before saving: the written `.pubrun.toml` has `core.output_dir == "mine"`, so a key the user changed is still written.
  - Expected outcome: the new tests pass, and `test_save_never_writes_select_null`, `test_save_writes_selected_values`, `test_unknown_env_profile_mounts_with_warning`, `test_save_settings_preserves_malformed_toml_and_notifies_safely`, `test_save_settings_preserves_non_utf8_toml_and_notifies_safely`, `test_save_settings_refuses_directory_and_bracketed_regex_toast`, and `test_save_settings_refuses_symlink_target` in `tests/test_tui_bugs.py`, and `test_save_keeps_unrelated_non_bmp_list_value_loadable` in `tests/test_tui_widgets.py`, still pass.
  - Execution state: pending

### Task group 2: Path sanitizer (`BUG-32`, `BUG-33`)

- [ ] E-02 Keep line endings byte-for-byte in `scripts/sanitize_paths.py` `--fix` (`BUG-32`), with tests in `tests/test_sanitize_paths.py`.
  - Depends on: E-01
  - Change: make `_read_worktree` and `_read_staged` return the decoded text unchanged (drop the `.replace("\r\n", "\n").replace("\r", "\n")` calls), and in `main` replace `fp.write_text(new_text, encoding="utf-8")` with `with open(fp, "w", encoding="utf-8", newline="") as fh: fh.write(new_text)`. `scan_text` already splits with `splitlines(keepends=True)` and rejoins, so each line keeps its own ending. Replace the comment in `_read_staged` about universal newlines with one saying that `newline=""` on write is what prevents CR CR LF on Windows.
  - Tests to add (`tests/test_sanitize_paths.py`):
    - Write `b"line one\r\nsee /home/alice/data\r\nline three\r\n"` to `tmp_path / "crlf.txt"`; `sp.main(["--fix", "--scrub", "home-any", "--repo-root", str(tmp_path), str(f)]) == 0` and `f.read_bytes() == b"line one\r\nsee ~/data\r\nline three\r\n"`. HEAD (measured): `b"line one\nsee ~/data\nline three\n"`.
    - A file with mixed endings, `b"a\r\nsee /home/alice/x\nb\r\n"`, keeps each line's own ending after `--fix`.
    - Staged mode: `_init_git_repo(repo)` plus `git config core.autocrlf false`, write the CRLF content, `git add crlf.txt`, then `sp.main(["--fix", "--scrub", "home-any", "--repo-root", str(repo)]) == 0`. The working-tree bytes and `git show :crlf.txt` both equal the CRLF expected bytes. HEAD: both are LF.
  - Expected outcome: the new tests pass, and `test_fix_rewrites_and_exits_zero`, `test_dry_run_mutates_nothing`, `test_fix_preserves_latin1_file_untouched`, `test_fix_skips_working_tree_symlink_and_refuses_staged_symlink`, and `test_non_ascii_filename_scanned_under_quotepath_and_c_locale` still pass.
  - Execution state: pending

- [ ] E-03 Anchor the `home-any`, `home-user`, and `hostname` rules in `scripts/sanitize_paths.py` so they cannot match inside a longer word, path, or URL (`BUG-33`), with tests in `tests/test_sanitize_paths.py`.
  - Depends on: E-02
  - Change 1: prefix `_HOME_ANY_RE` with the lookbehind `(?<![A-Za-z0-9_.~-])`, and prefix the `home-user` base regex built in `build_rules` (`re.escape(base) + r"((?:/[A-Za-z0-9_.+-]+)*)(?![A-Za-z0-9_.-])"`) with the same lookbehind. The lookbehind deliberately allows a preceding `/`, `(`, `` ` ``, `:`, whitespace, or start of line, so `file:///home/bob/...`, `(/home/bob/x)`, and `` `/home/bob` `` still match. Verified at authoring with `re`: the anchored pattern matches `see /home/alice/project/foo.py now`, `[x](file:///home/bob/VC/repo/a.py)`, `/Users/carol/dev/x.py`, and `(/home/bob/x)`, and does not match `https://example.org/Users/carol/install`, `/srv/home/bob/x`, or `https://example.com/home/x/index.html`.
  - Change 2: in `build_rules`, compile each hostname needle as `re.compile(r"(?<![A-Za-z0-9_-])" + re.escape(needle) + r"(?![A-Za-z0-9_-])")`, the boundary `_scrub_pii_substrings` uses plus `-`, which is legal inside a host label. Update the comment above `_HOME_ANY_RE` to state the left boundary.
  - Tests to add (`tests/test_sanitize_paths.py`):
    - `home-any`: `_scan("Docs: https://example.org/Users/carol/install and /srv/home/bob/x")` returns no findings and unchanged text. HEAD (measured): text `Docs: https://example.org~/install and /srv~/x`.
    - `home-any` positives: `(/home/bob/x)` and `` `/home/bob` `` still produce a finding.
    - `hostname`: with `monkeypatch.setattr(sp, "_hostname_needles", lambda: ["build"])`, `scan_text("Run the build step, then rebuild: buildkite", ...)` returns exactly 1 finding and `Run the <host> step, then rebuild: buildkite`. HEAD (measured): 3 findings and `re<host>`, `<host>kite`. With needles `["node1.example.org", "node1"]`, `ssh node1.example.org.` becomes `ssh <host>.` and `node10` is unchanged.
  - Expected outcome: the new tests pass, and `test_home_any_rewrites_generic_home_path`, `test_home_any_catches_file_uri_form`, `test_macos_users_path`, `test_home_user_rewrites_current_home`, `test_author_name_and_email_are_never_matched`, and `test_bare_username_without_home_prefix_is_untouched` still pass.
  - Execution state: pending

### Task group 3: Validation

- [ ] E-04 Run this child's affected test files.
  - Depends on: E-01, E-02, E-03
  - Command: `python -m pytest tests/test_tui_bugs.py tests/test_tui_widgets.py tests/test_sanitize_paths.py -v --no-cov -p randomly`.
  - Expected outcome: exit `0`.
  - Execution state: pending

- [ ] E-05 Run the whole-Set verification on the merged result of all eight `a1130-bugs` children.
  - Depends on: E-04
  - Commands, run in order from the repository root after all seven siblings are `executed`:
    1. `python -m pytest tests/ -v -p randomly --cov=src --cov-report=term-missing --cov-fail-under=82` (the CI test command).
    2. `mypy`, `mypy --platform win32`, and `mypy --platform darwin`.
    3. `python3 scripts/sanitize_paths.py --check --all` (the `secret-scan.yml` command), which also confirms E-03 did not stop the rules from finding anything they must find.
  - Matrix: the Set changes exit-code capture that differs across Python 3.8 to 3.14 (`92iawz`) and platform-specific CLI and liveness paths (`ezehkk`, `pug9c6`), which `AGENTS.md` ("Matrix-validation discipline") requires on the full CI matrix. The executor does not push, so record in V-05 that the 3-OS by Python 3.8 to 3.14 CI confirmation is outstanding until the maintainer pushes.
  - Expected outcome: every command exits `0`. The baseline at `2d7c8c3` was `4098 passed, 2 skipped`; the passed count rises by the tests the eight children add, and any new skip is named.
  - Execution state: pending

## Project conventions discovered (Step 0)

- `pyproject.toml` sets `addopts = "-p no:randomly"`; CI runs `pytest tests/ -v -p randomly --cov=src --cov-report=term-missing --cov-fail-under=82` on Python 3.8 to 3.14 and three operating systems. Targeted commands here add `--no-cov -p randomly`.
- `[tool.mypy]` checks `src/pubrun` and `hatch_build.py`; `scripts/` is not type-checked.
- `tests/conftest.py` makes `tmp_path` the current directory for every test (`isolated_cwd`, which also patches `Path.cwd`), and `tests/test_tui_bugs.py` points `XDG_CONFIG_HOME` and `APPDATA` at `tmp_path` (`_isolated_config`), so a TUI test sees only the project config it writes.
- `tests/test_sanitize_paths.py` loads `scripts/sanitize_paths.py` with `importlib` into the module global `sp`, and skips when the script is absent (a wheel-only checkout).
- Windows Git defaults to `core.autocrlf=true`, so the staged-mode test in E-02 sets `core.autocrlf false` to keep the index blob CRLF on every CI runner.
- Cite code by SYMBOL (`module.function`) or by a quoted content string, with a line number only appended to one of those and never alone: an offset expires before this plan executes (advisory `IPD-C801`).

## Findings

| ID | Severity | Remediation Risk (Axis) | Persona | Symbol & Summary |
|---|---|---|---|---|
| BUG-31 | Medium | Low (Functionality) | Data Integrity | `src/pubrun/tui/widgets/config.py` (`ConfigPanel.save_settings`): the first Save copies `.config/pubrun/config.toml` into a shadowing `.pubrun.toml`, freezing those keys. Reproduced at HEAD. |
| BUG-32 | Low | Low (Functionality) | Software Engineer | `scripts/sanitize_paths.py` (`_read_worktree`, `_read_staged`, `main`): `--fix` converts a whole CRLF file to LF and stages it. Reproduced at HEAD. |
| BUG-33 | Low | Low (Functionality) | QA Engineer | `scripts/sanitize_paths.py` (`_HOME_ANY_RE`, `build_rules`): home and hostname rules match inside URLs, deeper paths, and words. Reproduced at HEAD. |

## Proposed changes (ordered, validatable)

1. **`src/pubrun/tui/widgets/config.py` (E-01, Remediation Risk: Low, Functionality):** a new `.pubrun.toml` holds only keys that came from it or that the user changed.
2. **`scripts/sanitize_paths.py` (E-02, Remediation Risk: Low, Functionality):** `--fix` preserves each line's ending.
3. **`scripts/sanitize_paths.py` (E-03, Remediation Risk: Low, Functionality):** the home and hostname rules start and end at a boundary.
4. **Whole Set (E-04, E-05):** targeted tests, then the full suite, three-platform `mypy`, and the repository sanitizer check.

## Deferred / out of scope (with reason)

- `CHANGELOG.md` is not edited here.
  - Carrier-Declined: the release-notes workflow drafts changelog entries from the executed changes at release time.
- A project that already has a shadowing `.pubrun.toml` from an earlier Save keeps it.
  - Carrier-Declined: the file is user-owned configuration, and deleting or rewriting keys in it could discard a value the user meant to keep; after this fix the next Save no longer adds keys to it.
- The 3-OS by Python 3.8 to 3.14 CI run.
  - Carrier-Declined: the execution contract forbids pushing without a human request, so E-05 records the confirmation as outstanding.

## Scope check

- Over-scope: none.
- Under-scope: none. `tests/test_tui_widgets.py` is run by E-04 but not edited. `src/pubrun/config.py` is called but not edited.

## Required tests / validation

- `tests/test_tui_bugs.py`: the E-01 Save tests.
- `tests/test_sanitize_paths.py`: the E-02 line-ending tests and the E-03 boundary tests.
- E-04: the three-file `pytest` run.
- E-05: the full suite with coverage, `mypy` on three platforms, and `python3 scripts/sanitize_paths.py --check --all`.

## Spec / documentation sync

- N/A: no `.spec.md`, schema, CLI option, or config key changes. `docs/configuration.md` already documents that `.pubrun.toml` wins inside the local tier, which is the behavior E-01 stops Save from exploiting by accident. `CONTRIBUTING.md` describes the sanitizer's purpose and commands, which do not change.

## Open questions

None.

## Validation and cross-check (verify before reporting done)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'. Runtime-demonstration reachability rule: for each `V-*` item demanding the software be observed acting (such as a run, a dispatch, or a transition), as distinct from items demanding a diff, a file's content, or a test result, which are reachable by construction, name the code path that produces the observation or the sibling `E-*` that creates it, else the demand is UNDER-SCOPE.

- [ ] V-01 validates E-01
  - Required evidence: Paste the `git diff` hunks for `save_settings`, `load_settings`, `_should_write_key`, and `__init__`. Paste `pytest` output with exit code `0`, showing both new Save tests and the eight existing tests named in E-01 passing.
  - Observed evidence:
  - Result: pending

- [ ] V-02 validates E-02
  - Required evidence: Paste the `git diff` hunks for `_read_worktree`, `_read_staged`, and the write in `main`. Paste `pytest` output with exit code `0`, showing the CRLF, mixed-ending, and staged-mode tests and the five existing tests named in E-02 passing.
  - Observed evidence:
  - Result: pending

- [ ] V-03 validates E-03
  - Required evidence: Paste the `git diff` hunks for `_HOME_ANY_RE` and `build_rules`. Paste `pytest` output with exit code `0`, showing the `home-any` negative and positive tests, both hostname tests, and the six existing tests named in E-03 passing.
  - Observed evidence:
  - Result: pending

- [ ] V-04 validates E-04
  - Required evidence: Paste the E-04 `pytest` output summary line and its exit code `0`.
  - Observed evidence:
  - Result: pending

- [ ] V-05 validates E-05
  - Required evidence: Paste the full-suite summary line (passed and skipped counts), the coverage total line, and exit code `0`; the output of each `mypy` run (`Success: no issues found`); and the `sanitize_paths.py --check --all` exit code `0`. State that the CI matrix confirmation is outstanding until the maintainer pushes.
  - Observed evidence:
  - Result: pending

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

Execution contract (applies once a human approves):
1. **Open questions gate:** All open questions are resolved (zero open questions). Run this plan only after `92iawz`, `c63js0`, `ny80gv`, `xksu8b`, `pug9c6`, `ezehkk`, and `d8nsud` are `executed` (`- Item-Dependencies:`), because E-05 verifies their merged result.
2. **Scope fence:** Declared scope is the four paths in `- Scope-Paths:`. If another path must be edited to complete the task correctly, make the edit and justify it with `--scope-reason` at finalization, and acknowledge any declared but unmodified path with `--scope-ack`. If E-05 fails because of a sibling's change, record the failure in V-05 and report it rather than editing that sibling's files here. If a planned assertion fails because the code behaves differently than this plan states, record the observed behavior in the V-item and report it rather than weakening the test.
3. **Honesty rule:** Paste the actual command output in every `V-*` `Observed evidence:` field. Never claim that tests passed without running them, and report skipped tests as skipped.
4. **Path-scoped commits:** Commit only this plan's changed files with `aw commit a67a3m -- <paths>`. Never use `git add -A`, never commit unrelated files, and never push without an explicit human request.
5. **Lifecycle transition:** After every `E-*` item is `performed`, every `V-*` item is `pass`, and `aw ipd lint --phase pre-transition` passes: in a managed lane, report the completed work and evidence so the runner finalizes the transition; in a direct execution outside a managed lane, run `aw ipd finalize a67a3m`.
