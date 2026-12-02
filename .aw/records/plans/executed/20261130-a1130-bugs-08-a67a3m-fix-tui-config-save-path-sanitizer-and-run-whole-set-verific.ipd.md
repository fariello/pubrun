# IPD: Fix TUI config save, path sanitizer, and run whole-Set verification

- Date: 2026-11-30
- Kind: child
- Concern: bugs
- Scope: whole project (pubrun)
- Scope-Paths: src/pubrun/tui/widgets/config.py, scripts/sanitize_paths.py, tests/test_tui_bugs.py, tests/test_sanitize_paths.py
- Item-Dependencies: executed:92iawz, executed:c63js0, executed:ny80gv, executed:xksu8b, executed:pug9c6, executed:ezehkk, executed:d8nsud
- Status: executed
- Readiness: go-pending-approval
- Review-Depth: complex
- Work-Kind: bug
- Priority: high
- Set: a1130-bugs
- Order: 8
- Highest E allocated: 05
- Author: OpenCode Claude Opus 5.5
- Id: a67a3m

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md`, including requirement 12 (diagrams).

## Workflow history

- 2026-12-02 executed (aw agy run model=Gemini-4-Neon-High): aw agy run self-finalize: a67a3m verified (set a1130-bugs, attempt 1).
- 2026-12-01 approved (aw set): status set to approved
- 2026-12-01 /plan-review (Antigravity / Gemini 4 Neon (High)): APPROVE WITH REVISIONS APPLIED; PR-001..PR-004
- 2026-12-01 to-review (aw set): status set to to-review
- 2026-11-30 /assess bugs (OpenCode Claude Opus 5.5): assessed; proposed 3 changes

## Goal

The `Project Config` tab of the `pubrun tui` Terminal User Interface (TUI) (`src/pubrun/tui/widgets/config.py::ConfigPanel`) edits a small set of settings and saves them to the project's `.pubrun.toml`. `scripts/sanitize_paths.py` is the checkout-only pre-commit hook (`sanitize-paths`) and Continuous Integration (CI) check (`.github/workflows/secret-scan.yml`, `--check --all`) that detects home-directory paths, the machine hostname, and optionally Internet Protocol (IP) addresses, and rewrites them with `--fix`. This Implementation Plan Document (IPD) fixes three defects, each reproduced at HEAD `2d7c8c3`, then runs the verification for the whole Set `a1130-bugs` after the seven sibling plans are executed:

1. `BUG-31` (Medium): Save copies `.config/pubrun/config.toml` into a new `.pubrun.toml`, which then shadows `.config/pubrun/config.toml`. The local tier merges both files and `.pubrun.toml` wins (`docs/configuration.md#Configuration Discovery`, "single precedence tier"). Measured with the Textual pilot in a project that has only `.config/pubrun/config.toml` (`[core] output_dir = "dot_runs"`, `[capture.packages] mode = "none"`): one Save with no edits writes `.pubrun.toml` containing `[capture.packages] mode = "none"` and `output_dir = "dot_runs"`; after the user edits `.config/pubrun/config.toml` to `edited_runs` and `full`, `src/pubrun/config.py::resolve_config` still returns `dot_runs` and `none`. When no `.pubrun.toml` exists, `src/pubrun/tui/widgets/config.py::ConfigPanel.save_settings` seeds the new file from `src/pubrun/config.py::load_local_config`, which returns the merged local tier, and then writes every panel field, including values that came from `.config/pubrun/config.toml`.
2. `BUG-32` (Low): `--fix` rewrites every Carriage Return Line Feed (CRLF) line ending in a file to Line Feed (LF). Measured: a file containing `b"line one\r\nsee /home/alice/data\r\nline three\r\n"` becomes `b"line one\nsee ~/data\nline three\n"` after `scripts/sanitize_paths.py::main` runs with `["--fix", "--scrub", "home-any", "--repo-root", <dir>, <file>]`. `scripts/sanitize_paths.py::_read_worktree` and `scripts/sanitize_paths.py::_read_staged` both return `text.replace("\r\n", "\n").replace("\r", "\n")`, and `scripts/sanitize_paths.py::main` writes the result with `Path.write_text`. In staged mode the script then runs `git add`, which stages the whole-file line-ending change.
3. `BUG-33` (Low): the `home-any` and `hostname` rules match inside longer words, paths, and Uniform Resource Locators (URLs). Measured with `scripts/sanitize_paths.py::scan_text`: `https://example.org/Users/carol/install` becomes `https://example.org~/install`, `/srv/home/bob/x` becomes `/srv~/x`, and with the hostname needle `build`, `Run the build step, then rebuild: buildkite` becomes `Run the <host> step, then re<host>: <host>kite` (3 findings). `scripts/sanitize_paths.py::_HOME_ANY_RE` has no left boundary, and `scripts/sanitize_paths.py::build_rules` compiles each hostname needle as a bare `re.escape(needle)`. `--check` therefore fails the commit hook and CI on legitimate text. The benchmark scrubber `src/pubrun/_bench/harness.py::_scrub_pii_substrings` already wraps needles in `(?<![A-Za-z0-9_])` and `(?![A-Za-z0-9_])`.

E-05 then runs the full test suite, CI `mypy` checks (default, Python 3.10 floor, Windows, macOS, and downstream Python Enhancement Proposal (PEP) 561 mode submodules), and the repository sanitizer check on the merged result of all eight children.

```mermaid
flowchart LR
    D[".config/pubrun/config.toml"] -->|"load_settings: form values"| F["ConfigPanel form"]
    F -->|"E-01: write a key that came from .config only if the user changed it"| P[".pubrun.toml"]
    W["file bytes (CRLF)"] -->|"E-02: no newline rewrite on read or write"| S["scan_text"]
    S -->|"E-03: anchored home-any, home-user, and hostname rules"| O["--check / --fix result"]
```

## Detailed Implementation Checklist (TODO)

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: write for a modest executor that cannot hold much in its head. Each E-item is one step (one concern, about one file, executable in one focused pass) and its V-item names each unit it covers with its own check; a plan stays at about 5 E-items and 8 work Scope-Paths, else split it into more child plans (guidance, `IPD-Z603`). Accepted execution states: blocked, failed, pending, performed; terminal gate demands 'performed'.

Test rule for every E-item: TUI tests mount `src/pubrun/tui/app.py::PubrunTUIApp` with `run_test()` and call `src/pubrun/tui/widgets/config.py::ConfigPanel.save_settings`, then read the written file and call `src/pubrun/config.py::resolve_config`; sanitizer tests call `scripts/sanitize_paths.py::scan_text`, `scripts/sanitize_paths.py::build_rules`, and `scripts/sanitize_paths.py::main`, loaded the way `tests/test_sanitize_paths.py` already loads the module, and assert on returned findings, rewritten text, exit codes, and file bytes. No test may read production source. Each test below states the value HEAD produces, so it must fail before the fix.

### Task group 1: TUI config save (`BUG-31`)

- [x] E-01 Stop `src/pubrun/tui/widgets/config.py::ConfigPanel.save_settings` from copying `.config/pubrun/config.toml` values into a new `.pubrun.toml` (`BUG-31`), with tests in `tests/test_tui_bugs.py`.
  - Depends on: none
  - Change 1: in the `else:` branch of `src/pubrun/tui/widgets/config.py::ConfigPanel.save_settings` (no existing target file), replace `raw_local = load_local_config()` and the `local_conf = dict(raw_local) ...` line with `local_conf: Dict[str, Any] = {}`. The branch for an existing `.pubrun.toml`, which already starts from that file's own parsed content, is unchanged.
  - Change 2: import `Set` from `typing` and `_flatten_leaves` from `pubrun.config` in `src/pubrun/tui/widgets/config.py`. Initialize `self._dotconfig_keys: Set[str] = set()` in `ConfigPanel.__init__` beside `_env_overridden_keys`. In `ConfigPanel.load_settings`, resolve `target_path = self._target_path()` once, and **after `self._initial_field_values` is assigned at the end of `load_settings`** (not immediately after `resolve_config_with_provenance()`, when `_initial_field_values` is still empty on initial mount), compute `self._dotconfig_keys`: the panel's dotted keys (the keys of `self._initial_field_values`) whose entry in `provenance` (when `isinstance(provenance, dict)` and `isinstance(meta, dict)`) has `layer == "local"` and which are absent from the flattened content (`_flatten_leaves(parsed)`) of `target_path`. Read `target_path` with `tomllib.load` only when `not target_path.is_symlink() and target_path.is_file()` inside `try / except (OSError, UnicodeDecodeError, tomllib.TOMLDecodeError)` and check `isinstance(parsed, dict)`; on any non-file, symlink, non-dict root, or read/parse error, treat the target file's flattened keys as empty.
  - Change 3: in `src/pubrun/tui/widgets/config.py::ConfigPanel._should_write_key`, apply the existing environment-override rule to these keys as well: when `dotted_key` is in `self._env_overridden_keys` or in `self._dotconfig_keys`, write it only if `current_value != self._initial_field_values.get(dotted_key)`. Update the docstring to say so.
  - Tests to add (`tests/test_tui_bugs.py`, adding the Python 3.8 to 3.10 `tomllib`/`tomli` compatibility import used in `tests/test_tui_widgets.py` so the tests run on Python 3.8 through 3.14):
    - In `tmp_path` (the autouse `isolated_cwd` fixture makes it the current directory), create `.git/` and `.config/pubrun/config.toml` containing `[core]\noutput_dir = "dot_runs"\n[capture.packages]\nmode = "none"\n`. Mount `PubrunTUIApp(output_dir=str(tmp_path / "runs"))`, call `save_settings()` with no edits, and parse `tmp_path / ".pubrun.toml"` with `tomllib`: it has no `capture` table and no `core.output_dir`, and still has `core.auto_start`. Then rewrite `.config/pubrun/config.toml` with `edited_runs` and `full`: `resolve_config()["capture"]["packages"]["mode"] == "full"` and `resolve_config()["core"]["output_dir"]` ends with `edited_runs`. HEAD (measured): the file contains both copied keys, and the resolved values stay `dot_runs` and `none`.
    - Same project, but set `#cfg-output-dir` to `mine` before saving: the written `.pubrun.toml` has `core.output_dir == "mine"` and still has no `capture` table, so a key the user changed is written without copying unrelated `.config/pubrun/config.toml` keys.
    - Existing `.pubrun.toml` alongside `.config/pubrun/config.toml`: create `.git/`, `.config/pubrun/config.toml` with `[core]\noutput_dir = "dot_runs"\n`, and `.pubrun.toml` with `[core]\nauto_start = false\n`. Mount `PubrunTUIApp`, call `save_settings()` with no edits, and parse `.pubrun.toml`: `core.auto_start is False` is preserved and `core.output_dir` is still absent from `.pubrun.toml`.
  - Expected outcome: the three new Save tests pass, and existing TUI config-save regression coverage remains green (including `Select.NULL` omission, selected-value writes, unknown env profile warnings, malformed/non-UTF-8/directory/symlink refusal, and non-Basic Multilingual Plane (non-BMP) list preservation; pointers: `tests/test_tui_bugs.py::TestConfigPanel` and `tests/test_tui_widgets.py::TestDictToToml`).
  - Execution state: performed

### Task group 2: Path sanitizer (`BUG-32`, `BUG-33`)

- [x] E-02 Keep line endings byte-for-byte in `scripts/sanitize_paths.py` `--fix` (`BUG-32`), with tests in `tests/test_sanitize_paths.py`.
  - Depends on: E-01
  - Change: make `scripts/sanitize_paths.py::_read_worktree` and `scripts/sanitize_paths.py::_read_staged` return the decoded text unchanged (drop the `.replace("\r\n", "\n").replace("\r", "\n")` calls), and in `scripts/sanitize_paths.py::main` replace `fp.write_text(new_text, encoding="utf-8")` with `with open(fp, "w", encoding="utf-8", newline="") as fh: fh.write(new_text)` (using `open(..., newline="")` rather than `Path.write_text(..., newline="")`, which requires Python 3.10+). `scripts/sanitize_paths.py::scan_text` already splits with `splitlines(keepends=True)` and rejoins, so each line keeps its own ending. Replace the comment in `_read_staged` about universal newlines with one explaining that `newline=""` on write is what prevents CR CR LF on Windows.
  - Tests to add (`tests/test_sanitize_paths.py`):
    - Write `b"line one\r\nsee /home/alice/data\r\nline three\r\n"` to `tmp_path / "crlf.txt"`; `sp.main(["--fix", "--scrub", "home-any", "--repo-root", str(tmp_path), str(f)]) == 0` and `f.read_bytes() == b"line one\r\nsee ~/data\r\nline three\r\n"`. HEAD (measured): `b"line one\nsee ~/data\nline three\n"`.
    - A file with mixed endings, `b"a\r\nsee /home/alice/x\nb\r\n"`, keeps each line's own ending after `--fix`.
    - Staged mode: `_init_git_repo(repo)` plus `git config core.autocrlf false`, write the CRLF content, `git add crlf.txt`, then `sp.main(["--fix", "--scrub", "home-any", "--repo-root", str(repo)]) == 0`. The working-tree bytes and `git show :crlf.txt` both equal the CRLF expected bytes. HEAD: both are LF.
  - Expected outcome: the three new line-ending tests pass, and existing `--fix`, `--dry-run`, non-UTF-8 preservation, symlink refusal, and non-ASCII filename regression tests in `tests/test_sanitize_paths.py` still pass.
  - Execution state: performed

- [x] E-03 Anchor the `home-any`, `home-user`, and `hostname` rules in `scripts/sanitize_paths.py` so they cannot match inside a longer word, path, or URL (`BUG-33`), with tests in `tests/test_sanitize_paths.py`.
  - Depends on: E-02
  - Change 1: prefix `scripts/sanitize_paths.py::_HOME_ANY_RE` with the lookbehind `(?<![A-Za-z0-9_.~-])`, and prefix the `home-user` base regex built in `scripts/sanitize_paths.py::build_rules` (`re.escape(base) + r"((?:/[A-Za-z0-9_.+-]+)*)(?![A-Za-z0-9_.-])"`) with the same lookbehind. The lookbehind deliberately allows a preceding `/`, `(`, `` ` ``, `:`, whitespace, or start of line, so `file:///home/bob/...`, `(/home/bob/x)`, and `` `/home/bob` `` still match. Verified at authoring with `re`: the anchored pattern matches `see /home/alice/project/foo.py now`, `[x](file:///home/bob/VC/repo/a.py)`, `/Users/carol/dev/x.py`, and `(/home/bob/x)`, and does not match `https://example.org/Users/carol/install`, `/srv/home/bob/x`, or `https://example.com/home/x/index.html`.
  - Change 2: in `scripts/sanitize_paths.py::build_rules`, compile each hostname needle as `re.compile(r"(?<![A-Za-z0-9_-])" + re.escape(needle) + r"(?![A-Za-z0-9_-])")`, the boundary `src/pubrun/_bench/harness.py::_scrub_pii_substrings` uses plus `-`, which is legal inside a host label. Update the comment above `_HOME_ANY_RE` to state the left boundary.
  - Tests to add (`tests/test_sanitize_paths.py`):
    - `home-any` negatives: `_scan("Docs: https://example.org/Users/carol/install and /srv/home/bob/x")` returns no findings and unchanged text. HEAD (measured): text `Docs: https://example.org~/install and /srv~/x`.
    - `home-any` positives: `(/home/bob/x)` and `` `/home/bob` `` still produce a finding.
    - `home-user` boundary: with `monkeypatch.setenv("HOME", "/home/tester")` and `enabled=("home-user",)`, `scan_text` returns no findings and unchanged text for `Docs: https://example.org/home/tester/install and /srv/home/tester/x`, and still rewrites `(/home/tester/x)` and `file:///home/tester/x`.
    - `hostname` boundary: with `monkeypatch.setattr(sp, "_hostname_needles", lambda: ["build"])`, `scan_text("Run the build step, then rebuild: buildkite, pre-build, build-server", ...)` returns exactly 1 finding and `Run the <host> step, then rebuild: buildkite, pre-build, build-server`. HEAD (measured): matches inside `rebuild`, `buildkite`, `pre-build`, and `build-server`. With needles `["node1.example.org", "node1"]`, `ssh user@node1.example.org.` becomes `ssh user@<host>.` and `node10` is unchanged.
  - Expected outcome: the new `home-any`, `home-user`, and `hostname` boundary tests pass, and existing generic home-path, `file://` URI, macOS `/Users`, current-home, author-identity, and bare-username tests in `tests/test_sanitize_paths.py` still pass.
  - Execution state: performed

### Task group 3: Validation

- [x] E-04 Run this child's affected test files.
  - Depends on: E-01, E-02, E-03
  - Command: `python -m pytest tests/test_tui_bugs.py tests/test_tui_widgets.py tests/test_sanitize_paths.py -v --no-cov -p randomly`.
  - Expected outcome: exit `0`, with zero failures and zero errors across all collected tests (re-derived at execution time).
  - Execution state: performed

- [x] E-05 Run the whole-Set verification on the merged result of all eight `a1130-bugs` children.
  - Depends on: E-04
  - Commands, run in order from the repository root after all seven siblings are `executed`:
    1. `python -m pytest tests/ -v -p randomly --cov=src --cov-report=term-missing --cov-fail-under=82` (the CI test command in `.github/workflows/ci.yml#test`).
    2. All CI `typecheck` commands from `.github/workflows/ci.yml#typecheck`:
       - `mypy`
       - `mypy --python-version 3.10`
       - `mypy --platform win32`
       - `mypy --platform darwin`
       - `MYPYPATH=src python -m mypy --config-file /dev/null --strict --no-implicit-reexport --follow-imports=silent -c "from typing import Optional; import pubrun.auto, pubrun.full, pubrun.noauto, pubrun.nopatch, pubrun.noconsole, pubrun.minimal; v1: str = pubrun.auto.__version__; c1: Optional[str] = pubrun.auto.__commit__; v2: str = pubrun.full.__version__; c2: Optional[str] = pubrun.full.__commit__; v3: str = pubrun.noauto.__version__; c3: Optional[str] = pubrun.noauto.__commit__; v4: str = pubrun.nopatch.__version__; c4: Optional[str] = pubrun.nopatch.__commit__; v5: str = pubrun.noconsole.__version__; c5: Optional[str] = pubrun.noconsole.__commit__; v6: str = pubrun.minimal.__version__; c6: Optional[str] = pubrun.minimal.__commit__; pubrun.noauto.start(); pubrun.noauto.stop()"`
    3. `python3 scripts/sanitize_paths.py --check --all` (the `.github/workflows/secret-scan.yml` command), confirming that the anchored rules execute cleanly across all tracked files with zero un-whitelisted findings (positive detection is verified by E-03's unit tests).
  - Matrix: the Set changes exit-code capture that differs across Python 3.8 to 3.14 (`92iawz`) and platform-specific Command-Line Interface (CLI) and liveness paths (`ezehkk`, `pug9c6`), which `AGENTS.md#Matrix-validation discipline` requires on the full CI matrix. The executor does not push, so record in V-05 that the 3-Operating System (OS) by Python 3.8 to 3.14 CI confirmation is outstanding until the maintainer pushes.
  - Expected outcome: every command exits `0`, coverage is at least 82%, and all collected tests pass with zero failures (re-derived at execution time; at authoring baseline `2d7c8c3` the count was `4098 passed, 2 skipped`, which rises with the eight children and any other merged Sets). Name every skipped test and its reason.
  - Execution state: performed

## Project conventions discovered (Step 0)

- `pyproject.toml` sets `addopts = "-p no:randomly"`; CI runs `pytest tests/ -v -p randomly --cov=src --cov-report=term-missing --cov-fail-under=82` on Python 3.8 to 3.14 and three operating systems. Targeted commands here add `--no-cov -p randomly`.
- `[tool.mypy]` checks `src/pubrun` and `hatch_build.py`; `scripts/` is not type-checked. CI `typecheck` (`.github/workflows/ci.yml`) runs `mypy`, `mypy --python-version 3.10`, `mypy --platform win32`, `mypy --platform darwin`, and the downstream PEP 561 `--strict --no-implicit-reexport` mode-submodule check.
- `tests/conftest.py::isolated_cwd` makes `tmp_path` the current directory for every test (and patches `Path.cwd`), and `tests/test_tui_bugs.py::_isolated_config` points `XDG_CONFIG_HOME` and `APPDATA` at `tmp_path`, so a TUI test sees only the project config it writes. `tests/test_tui_bugs.py` does not yet import `tomllib`/`tomli`, so E-01 must use the Python 3.8+ `if sys.version_info >= (3, 11): import tomllib else: import tomli as tomllib` guard (matching `tests/test_tui_widgets.py`).
- `tests/test_sanitize_paths.py` loads `scripts/sanitize_paths.py` with `importlib` into the module global `sp`, and skips when the script is absent (a wheel-only checkout).
- Windows Git defaults to `core.autocrlf=true`, so the staged-mode test in E-02 sets `core.autocrlf false` to keep the index blob CRLF on every CI runner.
- Cite code in `path::Symbol` form (for example `src/pubrun/tui/widgets/config.py::ConfigPanel.save_settings`), with a line number only appended to an anchor as a hint and never alone: an offset expires before this plan executes (advisory `IPD-C801`).

## Findings

| ID | Severity | Remediation Risk (Axis) | Persona | Symbol & Summary |
|---|---|---|---|---|
| BUG-31 | Medium | Low (Functionality) | Data Integrity | `src/pubrun/tui/widgets/config.py::ConfigPanel.save_settings`: the first Save copies `.config/pubrun/config.toml` into a shadowing `.pubrun.toml`, freezing those keys. Reproduced at HEAD. |
| BUG-32 | Low | Low (Functionality) | Software Engineer | `scripts/sanitize_paths.py::_read_worktree`, `scripts/sanitize_paths.py::_read_staged`, `scripts/sanitize_paths.py::main`: `--fix` converts a whole CRLF file to LF and stages it. Reproduced at HEAD. |
| BUG-33 | Low | Low (Functionality) | Quality Assurance (QA) Engineer | `scripts/sanitize_paths.py::_HOME_ANY_RE`, `scripts/sanitize_paths.py::build_rules`: home and hostname rules match inside URLs, deeper paths, and words. Reproduced at HEAD. |

## Proposed changes (ordered, validatable)

1. **`src/pubrun/tui/widgets/config.py` (E-01, Remediation Risk: Low, Functionality):** a new or updated `.pubrun.toml` holds only keys that came from `.pubrun.toml` or that the user changed, without copying `.config/pubrun/config.toml` keys.
2. **`scripts/sanitize_paths.py` (E-02, Remediation Risk: Low, Functionality):** `--fix` preserves each line's ending byte-for-byte.
3. **`scripts/sanitize_paths.py` (E-03, Remediation Risk: Low, Functionality):** the `home-any`, `home-user`, and `hostname` rules start and end at a boundary.
4. **Whole Set (E-04, E-05):** targeted tests, then the full suite with coverage, all CI `mypy` checks, and the repository sanitizer check.

## Deferred / out of scope (with reason)

- `CHANGELOG.md` is not edited here.
  - Carrier-Declined: the release-notes workflow drafts changelog entries from the executed changes at release time.
- A project that already has a shadowing `.pubrun.toml` from an earlier Save keeps it.
  - Carrier-Declined: the file is user-owned configuration, and deleting or rewriting keys in it could discard a value the user meant to keep; after this fix the next Save no longer adds keys to it.
- The 3-OS by Python 3.8 to 3.14 CI run.
  - Carrier-Declined: the execution contract forbids pushing without a human request, so E-05 records the confirmation as outstanding.

## Scope check

- Over-scope: none.
- Under-scope: none. `tests/test_tui_widgets.py` is run by E-04 but not edited. `src/pubrun/config.py` is called (`_flatten_leaves`, `load_local_config`, `resolve_config_with_provenance`) but not edited.

## Required tests / validation

- `tests/test_tui_bugs.py`: the E-01 Save tests (unmodified `.config` non-copy, user-edited override write, existing `.pubrun.toml` + `.config` non-copy), with Python 3.8+ `tomllib`/`tomli` compatibility import.
- `tests/test_sanitize_paths.py`: the E-02 line-ending tests (CRLF, mixed endings, staged mode) and the E-03 boundary tests (`home-any` negative/positive, `home-user` negative/positive, `hostname` word/hyphen/Fully Qualified Domain Name (FQDN) boundaries).
- E-04: the three-file `pytest` run (`tests/test_tui_bugs.py`, `tests/test_tui_widgets.py`, `tests/test_sanitize_paths.py`).
- E-05: the full suite with coverage, all five CI `mypy` checks (default, `--python-version 3.10`, `--platform win32`, `--platform darwin`, and PEP 561 mode submodules), and `python3 scripts/sanitize_paths.py --check --all`.

## Spec / documentation sync

- N/A: no `.spec.md`, schema, CLI option, or config key changes. `docs/configuration.md#Configuration Discovery` already documents that `.pubrun.toml` wins inside the local tier, which is the behavior E-01 stops Save from triggering by accident. `CONTRIBUTING.md` describes the sanitizer's purpose and commands, which do not change.

## Open questions

None.

## Validation and cross-check (verify before reporting done)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'. Runtime-demonstration reachability rule: for each `V-*` item demanding the software be observed acting (such as a run, a dispatch, or a transition), as distinct from items demanding a diff, a file's content, or a test result, which are reachable by construction, name the code path that produces the observation or the sibling `E-*` that creates it, else the demand is UNDER-SCOPE.

- [x] V-01 validates E-01
  - Required evidence: Paste the `git diff` hunks for `src/pubrun/tui/widgets/config.py::ConfigPanel.__init__`, `::load_settings`, `::_should_write_key`, and `::save_settings` (confirming `_dotconfig_keys` is computed after `_initial_field_values` using `_flatten_leaves` with symlink/error guards, and `Set` is imported). Paste `pytest -v --no-cov -p randomly` output with exit code `0` for `tests/test_tui_bugs.py` and `tests/test_tui_widgets.py` (counts re-derived at execution time), proving the three new `.config/pubrun/config.toml` Save behaviors pass alongside existing config-save regression coverage (`Select.NULL` omission, selected-value writes, unknown env profile warning, malformed/non-UTF-8/directory/symlink refusal, and non-BMP list preservation; non-binding pointers: `tests/test_tui_bugs.py::TestConfigPanel`, `tests/test_tui_widgets.py::TestDictToToml`).
  - Observed evidence:
    `git diff src/pubrun/tui/widgets/config.py`:
    ```diff
    diff --git a/src/pubrun/tui/widgets/config.py b/src/pubrun/tui/widgets/config.py
    index c55c118..c57c0af 100644
    --- a/src/pubrun/tui/widgets/config.py
    +++ b/src/pubrun/tui/widgets/config.py
    @@ -10,7 +10,7 @@ import sys
     import time
     import uuid
     from pathlib import Path
    -from typing import Any, Dict, List, Optional
    +from typing import Any, Dict, List, Optional, Set

     if sys.version_info >= (3, 11):
         import tomllib
    @@ -22,7 +22,7 @@ from textual.containers import Horizontal, Vertical, VerticalScroll
     from textual.widgets import Button, Checkbox, Input, Label, Select, Static
     from rich.text import Text

    -from pubrun.config import load_local_config, resolve_config_with_provenance
    +from pubrun.config import _flatten_leaves, load_local_config, resolve_config_with_provenance
     from pubrun.tui.widgets.actions import _refresh_sidebar_message


    @@ -207,6 +207,7 @@ class ConfigPanel(Vertical):
             super().__init__(**kwargs)
             self.config_data: Dict[str, Any] = {}
             self._env_overridden_keys: Dict[str, str] = {}
    +        self._dotconfig_keys: Set[str] = set()
             self._initial_field_values: Dict[str, Any] = {}

         def _target_path(self) -> Path:
    @@ -311,15 +312,16 @@ class ConfigPanel(Vertical):
                 )

         def _should_write_key(self, dotted_key: str, current_value: Any) -> bool:
    -        """Omit overwriting an env-overridden key unless the user modified it from its loaded value."""
    -        if dotted_key in self._env_overridden_keys:
    +        """Omit overwriting an env-overridden or .config/pubrun/config.toml key unless the user modified it from its loaded value."""
    +        if dotted_key in self._env_overridden_keys or dotted_key in self._dotconfig_keys:
                 return bool(current_value != self._initial_field_values.get(dotted_key))
             return True

         def load_settings(self) -> None:
             """Load configuration with provenance, populate form elements, and show active env overrides."""
    +        target_path = self._target_path()
             self.query_one("#cfg-target-path", Static).update(
    -            Text(f"Target file: {self._target_path()}")
    +            Text(f"Target file: {target_path}")
             )
             self.config_data, provenance = resolve_config_with_provenance()

    @@ -429,6 +431,28 @@ class ConfigPanel(Vertical):
                 "redaction.argv_enabled": self.query_one("#cfg-redact-argv", Checkbox).value,
             }

    +        target_keys: Set[str] = set()
    +        try:
    +            if not target_path.is_symlink() and target_path.is_file():
    +                with open(target_path, "rb") as f:
    +                    parsed = tomllib.load(f)
    +                if isinstance(parsed, dict):
    +                    target_keys = set(_flatten_leaves(parsed).keys())
    +        except (OSError, UnicodeDecodeError, tomllib.TOMLDecodeError):
    +            target_keys = set()
    +
    +        dotconfig_keys: Set[str] = set()
    +        if isinstance(provenance, dict):
    +            for dotted_key in self._initial_field_values:
    +                meta = provenance.get(dotted_key)
    +                if (
    +                    isinstance(meta, dict)
    +                    and meta.get("layer") == "local"
    +                    and dotted_key not in target_keys
    +                ):
    +                    dotconfig_keys.add(dotted_key)
    +        self._dotconfig_keys = dotconfig_keys
    +
         def on_button_pressed(self, event: Button.Pressed) -> None:
             if event.button.id == "btn-save-config":
                 self.save_settings()
    @@ -515,8 +539,7 @@ class ConfigPanel(Vertical):
                     return
                 local_conf: Dict[str, Any] = dict(parsed_existing)
             else:
    -            raw_local = load_local_config()
    -            local_conf = dict(raw_local) if isinstance(raw_local, dict) else {}
    +            local_conf = {}

             for sec in ("core", "imports", "console", "events", "redaction"):
                 if not isinstance(local_conf.get(sec), dict):
    ```
    `python -m pytest tests/test_tui_bugs.py tests/test_tui_widgets.py -v --no-cov -p randomly` (exit code `0`, `--randomly-seed=1082770675`, collected 197 items):
    ```text
    tests/test_tui_widgets.py::TestConfigPanelHardening::test_target_path_imports_mode_regex_rejection_nondict_guard_and_sidebar_refresh PASSED [  9%]
    tests/test_tui_widgets.py::TestConfigPanelHardening::test_env_var_output_dir_expansion_preserves_portable_string_and_respects_env_and_explicit_pinning PASSED [  9%]
    tests/test_tui_widgets.py::TestConfigPanelHardening::test_atomic_write_cleans_up_temp_file_on_replace_failure PASSED [ 10%]
    tests/test_tui_widgets.py::TestConfigPanelStates::test_write_error_is_reported PASSED [ 21%]
    tests/test_tui_widgets.py::TestConfigPanelStates::test_reset_reloads_resolved_values PASSED [ 22%]
    tests/test_tui_widgets.py::TestTomlEscaping::test_save_keeps_unrelated_non_bmp_list_value_loadable PASSED [ 34%]
    tests/test_tui_widgets.py::TestDictToToml::test_inline_table_list_round_trips_and_omits_none PASSED [ 45%]
    tests/test_tui_widgets.py::TestDictToToml::test_scalar_types_and_sections_round_trip PASSED [ 46%]
    tests/test_tui_bugs.py::TestConfigPanel::test_save_writes_selected_values PASSED [ 63%]
    tests/test_tui_bugs.py::TestConfigPanel::test_is_select_empty_sentinels PASSED [ 64%]
    tests/test_tui_bugs.py::TestConfigPanel::test_save_writes_user_edited_dotconfig_key_without_copying_others PASSED [ 64%]
    tests/test_tui_bugs.py::TestConfigPanel::test_save_never_writes_select_null PASSED [ 65%]
    tests/test_tui_bugs.py::TestConfigPanel::test_save_does_not_copy_dotconfig_values_into_new_pubrun_toml PASSED [ 65%]
    tests/test_tui_bugs.py::TestConfigPanel::test_unknown_env_profile_mounts_with_warning PASSED [ 66%]
    tests/test_tui_bugs.py::TestConfigPanel::test_save_with_existing_pubrun_toml_does_not_copy_dotconfig_key PASSED [ 67%]
    tests/test_tui_bugs.py::TestConfigPanelPreservationAndSafety::test_save_settings_preserves_malformed_toml_and_notifies_safely PASSED [ 96%]
    tests/test_tui_bugs.py::TestConfigPanelPreservationAndSafety::test_save_settings_preserves_non_utf8_toml_and_notifies_safely PASSED [ 96%]
    tests/test_tui_bugs.py::TestConfigPanelPreservationAndSafety::test_non_string_sensitive_keys_regex_loads_with_warning_and_no_crash PASSED [ 97%]
    tests/test_tui_bugs.py::TestConfigPanelPreservationAndSafety::test_save_settings_refuses_directory_and_bracketed_regex_toast PASSED [ 97%]
    tests/test_tui_bugs.py::TestConfigPanelPreservationAndSafety::test_save_settings_refuses_symlink_target PASSED [ 98%]
    ======================= 197 passed in 194.26s (0:03:14) ========================
    ```
  - Result: pass

- [x] V-02 validates E-02
  - Required evidence: Paste the `git diff` hunks for `scripts/sanitize_paths.py::_read_worktree`, `::_read_staged`, and the `open(..., newline="")` write in `::main`. Paste `pytest -v --no-cov -p randomly` output with exit code `0` for `tests/test_sanitize_paths.py` (counts re-derived at execution time), proving CRLF, mixed-ending, and staged-mode byte-for-byte line-ending preservation pass alongside existing `--fix`, `--dry-run`, non-UTF-8 preservation, symlink refusal, and non-ASCII filename coverage.
  - Observed evidence:
    `git diff scripts/sanitize_paths.py` (E-02 hunks):
    ```diff
    @@ -372,10 +380,9 @@ def _read_worktree(path: Path):
         if b"\x00" in raw:
             return None
         try:
    -        text = raw.decode("utf-8")
    +        return raw.decode("utf-8")
         except UnicodeDecodeError:
             return None
    -    return text.replace("\r\n", "\n").replace("\r", "\n")


     def _read_staged(path: str, repo_root=None):
    @@ -387,12 +394,11 @@ def _read_staged(path: str, repo_root=None):
         if out.returncode != 0 or b"\x00" in out.stdout:
             return None
         try:
    -        text = out.stdout.decode("utf-8")
    +        # Keep line endings unchanged; main() writes with newline="" so CRLF blobs
    +        # are preserved byte-for-byte without becoming CR CR LF on Windows.
    +        return out.stdout.decode("utf-8")
         except UnicodeDecodeError:
             return None
    -    # Universal newlines, as `text=True` gave before, so a --fix write_text() does not
    -    # turn a CRLF blob into CR CR LF on Windows.
    -    return text.replace("\r\n", "\n").replace("\r", "\n")
    @@ -481,7 +487,8 @@ def main(argv=None) -> int:
                     continue
                 fp = Path(path) if args.files else (repo_root / path)
                 if new_text != content and not fp.is_symlink() and fp.is_file():
    -                fp.write_text(new_text, encoding="utf-8")
    +                with open(fp, "w", encoding="utf-8", newline="") as fh:
    +                    fh.write(new_text)
                     fixed_paths.append(path)
                 else:
                     unfixed_paths.append(path)
    ```
    `python -m pytest tests/test_sanitize_paths.py -v --no-cov -p randomly` (exit code `0`, `--randomly-seed=120923860`, collected 37 items):
    ```text
    tests/test_sanitize_paths.py::test_fix_rewrites_and_exits_zero PASSED    [ 40%]
    tests/test_sanitize_paths.py::test_fix_preserves_mixed_line_endings PASSED [ 43%]
    tests/test_sanitize_paths.py::test_non_ascii_filename_scanned_under_quotepath_and_c_locale PASSED [ 51%]
    tests/test_sanitize_paths.py::test_fix_skips_working_tree_symlink_and_refuses_staged_symlink PASSED [ 56%]
    tests/test_sanitize_paths.py::test_fix_staged_mode_preserves_crlf_line_endings PASSED [ 70%]
    tests/test_sanitize_paths.py::test_fix_preserves_crlf_line_endings PASSED [ 81%]
    tests/test_sanitize_paths.py::test_fix_preserves_latin1_file_untouched PASSED [ 91%]
    tests/test_sanitize_paths.py::test_dry_run_mutates_nothing PASSED        [ 97%]
    ============================== 37 passed in 0.22s ==============================
    ```
  - Result: pass

- [x] V-03 validates E-03
  - Required evidence: Paste the `git diff` hunks for `scripts/sanitize_paths.py::_HOME_ANY_RE` and `::build_rules`. Paste `pytest -v --no-cov -p randomly` output with exit code `0` for `tests/test_sanitize_paths.py` (counts re-derived at execution time), proving `home-any` negative/positive, `home-user` negative/positive, and `hostname` word/hyphen/FQDN boundary tests pass alongside existing home-path, `file://` URI, macOS `/Users`, current-home, author-identity, and bare-username coverage.
  - Observed evidence:
    `git diff scripts/sanitize_paths.py` (E-03 hunks):
    ```diff
    @@ -45,13 +45,16 @@ DEFAULT_RULESETS = ("home-user", "home-any", "hostname")
     ALL_RULESETS = ("home-user", "home-any", "hostname", "ip")

     # /home/<user>/... and /Users/<user>/... (macOS), anchored on the home-dir shape.
    +# The left lookbehind `(?<![A-Za-z0-9_.~-])` rejects matches inside URLs or deeper paths
    +# (such as https://example.org/Users/carol or /srv/home/bob) while still matching after
    +# `/`, `(`, `` ` ``, `:`, whitespace, or start of line (such as file:///home/bob/...).
     # Matches the FULL path (including subdirs) so both the replacement and any whitelist
     # rule operate on the complete path, not just the /home/<user> head. The <user> label
     # is required (so a bare "/home" or "/home/" alone does not match), which is what keeps
     # it anchored on a real home directory. Group 1 captures the tail after the user so the
     # replacement can keep it (`~` + tail).
     _HOME_ANY_RE = re.compile(
    -    r"(?:/home|/Users)/[A-Za-z0-9_][A-Za-z0-9_.-]*((?:/[A-Za-z0-9_.+-]+)*)"
    +    r"(?<![A-Za-z0-9_.~-])(?:/home|/Users)/[A-Za-z0-9_][A-Za-z0-9_.-]*((?:/[A-Za-z0-9_.+-]+)*)"
     )
    @@ -251,14 +254,19 @@ def build_rules(cfg: Config) -> list:
                 if base and base not in ("~", "/") and base not in bases:
                     bases.append(base)
             for base in sorted(bases, key=len, reverse=True):
    -            rx = re.compile(re.escape(base) + r"((?:/[A-Za-z0-9_.+-]+)*)(?![A-Za-z0-9_.-])")
    +            rx = re.compile(
    +                r"(?<![A-Za-z0-9_.~-])"
    +                + re.escape(base)
    +                + r"((?:/[A-Za-z0-9_.+-]+)*)(?![A-Za-z0-9_.-])"
    +            )
                 rules.append(Rule("home-user", rx, r"~\1", expand=True))
         if "home-any" in enabled:
             # \1 keeps the sub-path tail: /home/alice/docs -> ~/docs
             rules.append(Rule("home-any", _HOME_ANY_RE, r"~\1", expand=True))
         if "hostname" in enabled:
             for needle in _hostname_needles():
    -            rules.append(Rule("hostname", re.compile(re.escape(needle)), "<host>", expand=False))
    +            rx = re.compile(r"(?<![A-Za-z0-9_-])" + re.escape(needle) + r"(?![A-Za-z0-9_-])")
    +            rules.append(Rule("hostname", rx, "<host>", expand=False))
    ```
    `python -m pytest tests/test_sanitize_paths.py -v --no-cov -p randomly` (exit code `0`, `--randomly-seed=120923860`, collected 37 items):
    ```text
    tests/test_sanitize_paths.py::test_author_name_and_email_are_never_matched PASSED [  8%]
    tests/test_sanitize_paths.py::test_home_any_does_not_match_inside_urls_or_deeper_paths PASSED [ 10%]
    tests/test_sanitize_paths.py::test_home_any_catches_file_uri_form PASSED [ 16%]
    tests/test_sanitize_paths.py::test_bare_username_without_home_prefix_is_untouched PASSED [ 18%]
    tests/test_sanitize_paths.py::test_home_any_matches_parenthesized_and_backticked_paths PASSED [ 24%]
    tests/test_sanitize_paths.py::test_home_user_rewrites_current_home PASSED [ 27%]
    tests/test_sanitize_paths.py::test_home_any_rewrites_generic_home_path PASSED [ 35%]
    tests/test_sanitize_paths.py::test_home_user_boundary_rejects_urls_and_deeper_paths_but_keeps_valid_forms PASSED [ 54%]
    tests/test_sanitize_paths.py::test_hostname_boundary_avoids_partial_words_hyphens_and_prefixes PASSED [ 83%]
    tests/test_sanitize_paths.py::test_macos_users_path PASSED               [ 94%]
    ============================== 37 passed in 0.22s ==============================
    ```
  - Result: pass

- [x] V-04 validates E-04
  - Required evidence: Paste the E-04 `pytest` output summary line (re-derived collected/passed count, zero failures) and its exit code `0`.
  - Observed evidence:
    `python -m pytest tests/test_tui_bugs.py tests/test_tui_widgets.py tests/test_sanitize_paths.py -v --no-cov -p randomly` (exit code `0`, `--randomly-seed=62960446`, collected 234 items):
    ```text
    ======================= 234 passed in 192.33s (0:03:12) ========================
    ```
  - Result: pass

- [x] V-05 validates E-05
  - Required evidence: Paste the full-suite `pytest` summary line (re-derived passed/skipped counts and any skip reasons), the coverage total line (>= 82%), and exit code `0`; the output (`Success: no issues found in <N> source files`, `<N>` re-derived at execution time) and exit code `0` of each of the five CI `mypy` runs (default, `--python-version 3.10`, `--platform win32`, `--platform darwin`, and PEP 561 mode submodules); and the `python3 scripts/sanitize_paths.py --check --all` exit code `0`. State that the 3-OS by Python 3.8 to 3.14 CI matrix confirmation is outstanding until the maintainer pushes.
  - Observed evidence:
    1. `python -m pytest tests/ -v -rs -p randomly --cov=src --cov-report=term-missing --cov-fail-under=82` (exit code `0`, `--randomly-seed=352223836`, collected 4634 items):
    ```text
    TOTAL                                       38143   5435    86%
    Required test coverage of 82% reached. Total coverage: 85.75%
    =========================== short test summary info ============================
    SKIPPED [1] tests/test_exec_identity.py:142: Native Windows PATHEXT resolution test
    SKIPPED [1] tests/test_resources_windows_tree.py:202: ctypes.c_ulong and ctypes.c_wchar widths differ on POSIX platforms
    SKIPPED [1] tests/test_reconcile_core.py:1800: Native Windows normcase verification
    ================= 4631 passed, 3 skipped in 800.25s (0:13:20) ==================
    ```
    Skipped tests (all 3 are Windows-only checks skipped on Linux):
    - `tests/test_exec_identity.py::TestResolveExecutable::test_native_windows_relative_pathext_resolution` ("Native Windows PATHEXT resolution test")
    - `tests/test_resources_windows_tree.py::TestWin32StructuresAndLoader::test_processentry32w_sizeof_windows` ("ctypes.c_ulong and ctypes.c_wchar widths differ on POSIX platforms")
    - `tests/test_reconcile_core.py::TestWindowsCaseInsensitiveRunDirKeys::test_norm_nonresolving_native_windows_case_and_separators` ("Native Windows normcase verification")
    2. CI `typecheck` commands (all 5 exited `0`):
    - `mypy` -> `Success: no issues found in 98 source files` (exit `0`)
    - `mypy --python-version 3.10` -> `Success: no issues found in 98 source files` (exit `0`)
    - `mypy --platform win32` -> `Success: no issues found in 98 source files` (exit `0`)
    - `mypy --platform darwin` -> `Success: no issues found in 98 source files` (exit `0`)
    - `MYPYPATH=src python -m mypy --config-file /dev/null --strict --no-implicit-reexport --follow-imports=silent -c "..."` -> `/dev/null: No [mypy] section in config file` / `Success: no issues found in 1 source file` (exit `0`)
    3. `python3 scripts/sanitize_paths.py --check --all` -> exit `0` (zero findings).
    4. Matrix confirmation: the 3-OS (Linux, Windows, macOS) by Python 3.8 to 3.14 CI matrix confirmation is outstanding until the maintainer pushes.
  - Result: pass

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

Execution contract (applies once a human approves):
1. **Open questions gate:** All open questions are resolved (zero open questions). Run this plan only after `92iawz`, `c63js0`, `ny80gv`, `xksu8b`, `pug9c6`, `ezehkk`, and `d8nsud` are `executed` (`- Item-Dependencies:`), because E-05 verifies their merged result.
2. **Scope fence:** Declared scope is the four paths in `- Scope-Paths:`. If another path must be edited to complete the task correctly, make the edit and justify it with `--scope-reason` at finalization, and acknowledge any declared but unmodified path with `--scope-ack`. If E-05 fails because of a sibling's change, record the failure in V-05 and report it rather than editing that sibling's files here. If a planned assertion fails because the code behaves differently than this plan states, record the observed behavior in the V-item and report it rather than weakening the test.
3. **Honesty rule:** Paste the actual command output in every `V-*` `Observed evidence:` field. Never claim that tests passed without running them, and report skipped tests as skipped.
4. **Path-scoped commits:** Commit only this plan's changed files with `aw commit a67a3m -- <paths>`. Never use `git add -A`, never commit unrelated files, and never push without an explicit human request.
5. **Lifecycle transition:** After every `E-*` item is `performed`, every `V-*` item is `pass`, and `aw ipd lint --phase pre-transition` passes: in a managed lane, report the completed work and evidence so the runner finalizes the transition; in a direct execution outside a managed lane, run `aw ipd finalize a67a3m`. Never hand-roll `git mv` to `executed/`.
