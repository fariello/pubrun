# IPD: Fix static capture invocation, config, packages, iowait, and marker bugs

- Date: 2026-11-30
- Kind: child
- Concern: bugs
- Scope: whole project (pubrun)
- Scope-Paths: src/pubrun/capture/invocation.py, src/pubrun/capture/git.py, src/pubrun/capture/packages.py, src/pubrun/capture/system_metrics.py, src/pubrun/capture/_markers.py, tests/test_invocation.py, tests/test_config_capture_modes.py, tests/test_platform_capture_seams.py, tests/test_package_transitive.py, docs/configuration.md
- Item-Dependencies: none
- Status: executed
- Readiness: go-pending-approval
- Review-Depth: complex
- Work-Kind: bug
- Priority: high
- Set: a1130-bugs
- Order: 3
- Highest E allocated: 06
- Author: OpenCode Claude Opus 5.5
- Id: ny80gv

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md`, including requirement 12 (diagrams).

## Workflow history

- 2026-12-01 executed (aw agy run model=Gemini-4-Neon-High): aw agy run self-finalize: ny80gv verified (set a1130-bugs, attempt 1).
- 2026-12-01 approved (aw set): status set to approved
- 2026-12-01 /plan-review (Antigravity / Gemini 4 Neon (High)): APPROVE WITH REVISIONS APPLIED; PR-001..PR-004
- 2026-12-01 to-review (aw set): status set to to-review
- 2026-11-30 /assess bugs (OpenCode Claude Opus 5.5): assessed; proposed 5 changes

## Goal

The static capture engines record facts about a run when it starts: `src/pubrun/capture/invocation.py::get_invocation` (how the script was launched and the command that reruns it), `src/pubrun/capture/git.py::get_git`, `src/pubrun/capture/packages.py::get_packages` (installed distributions, using a built-in Python Enhancement Proposal (PEP) 508 marker evaluator in `src/pubrun/capture/_markers.py` to follow declared dependencies), and `src/pubrun/capture/system_metrics.py::read_proc_stat_cpu_times` (node Central Processing Unit (CPU) counters for the iowait percentage). This plan fixes five defects, each reproduced at HEAD `2d7c8c3`:

1. `BUG-09` (Medium): `python -m mypkg data.csv --epochs 3`, where `mypkg/__init__.py` imports pubrun, records `module_name: null` and `rerun_command: "cd ... && python3 -m data.csv --epochs 3"`, which runs the wrong module. During the package import, `sys.argv` is `['-m', 'data.csv', '--epochs', '3']` and `__main__.__spec__` is not yet set, but `sys.orig_argv` holds `['python3', '-m', 'mypkg', 'data.csv', ...]`.
2. `BUG-10` (Low): `[capture] git = false` or `inputs = false` in `.pubrun.toml` makes the git section, or the whole invocation section, `failed` with `AttributeError: 'bool' object has no attribute 'get'`. `get_git` and `get_invocation` call `.get` on the raw config value; `src/pubrun/capture/hardware.py` already uses `src/pubrun/config.py::_section` for this.
3. `BUG-11` (Low): an unknown `[capture.packages] mode` such as `"full_environment"` is applied as `full-environment` but written verbatim to `packages.mode`, so the manifest fails `schemas/manifest.schema.json`, with `capture_state.status: "complete"` and no warning.
4. `BUG-12` (Low): `read_proc_stat_cpu_times` sums all `/proc/stat` cpu fields, including `guest` and `guest_nice`, which the kernel already counts in `user` and `nice`. Measured on synthetic counters: iowait 16.67 percent where the correct value is 25.0.
5. `BUG-13` (Low): `src/pubrun/capture/_markers.py::_compare_versions` compares raw sort keys for `<` and `>`, ignoring the PEP 440 exclusive-ordering rules that `packaging` (and therefore pip) applies. Measured against `packaging` 26.2: `python_full_version < "3.15"` with `3.15.0a2` gives pubrun `True`, `packaging` `False`; `3.10.post1 > "3.10"` gives pubrun `True`, `packaging` `False`. On a pre-release interpreter, transitive package capture therefore follows dependencies pip did not install.

```mermaid
flowchart LR
    I["get_invocation (E-01: module name from sys.orig_argv; E-02: _section for inputs)"] --> M["manifest.json"]
    G["get_git (E-02: _section for git)"] --> M
    P["get_packages / merge_package_snapshots (E-03: normalize unknown mode, warn)"] --> M
    K["_compare_versions (E-05: PEP 440 exclusive < and >)"] --> P
    S["read_proc_stat_cpu_times (E-04: first 8 fields)"] --> R["resources iowait percent"] --> M
```

## Detailed Implementation Checklist (TODO)

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: write for a modest executor that cannot hold much in its head. Each E-item is one step (one concern, about one file, executable in one focused pass) and its V-item names each unit it covers with its own check; a plan stays at about 5 E-items and 8 work Scope-Paths, else split it into more child plans (guidance, `IPD-Z603`). Accepted execution states: blocked, failed, pending, performed; terminal gate demands 'performed'.

Test rule for every E-item: tests call the engine functions with constructed config, argv, files, or marker environments, or run a subprocess, and assert on returned values. No test may read production source. Each test below states the value HEAD produces, so it must fail before the fix.

### Task group 1: Invocation and config shape (`BUG-09`, `BUG-10`)

- [x] E-01 Recover the module name of `python -m <pkg>` from the original interpreter argv in `src/pubrun/capture/invocation.py` (`BUG-09`), with tests in `tests/test_invocation.py`.
  - Depends on: none
  - Change 1: add a helper `_module_name_from_orig_argv() -> Optional[str]` that walks `_get_orig_argv()` from index 1 the way `src/pubrun/capture/invocation.py::_extract_inline_code` does: return the next token on `tok == "-m"` or `tok[2:]` on `-mNAME`; handle combined short flags ending in `m` (such as `-um mypkg` or `-umNAME`, checking `m_idx = tok.find("m", 1)` with `all(ch in _PYTHON_NOARG_SHORT_FLAGS for ch in tok[1:m_idx])`); skip the value of each option in `_PYTHON_OPTS_WITH_ARG` other than `-m`; skip `--long` options (stopping on bare `"--"`); and return `None` when meeting `-c` (including `-c...` or combined `-uc`), bare `"--"`, a script path, or the end first.
  - Change 2: in `get_invocation`, after the `__main__.__spec__` detection, when `main_file == "-m"` and `module_name` is still `None`, set `module_name` from the helper.
  - Change 3: in both rerun branches (Windows `list2cmdline` and Portable Operating System Interface (POSIX) `shlex.join`), when `entrypoint_type == "module"` and `module_name` is still `None`, set `redacted_rerun = None` instead of falling through to `exe + redacted_cmdline`, which would emit `-m <first user argument>`.
  - Tests to add (`tests/test_invocation.py::TestEntrypointClassification` or a new class):
    - Subprocess: write `tmp_path/mypkg/__init__.py` containing `import json; from pubrun.capture.invocation import get_invocation; r = get_invocation(); print(json.dumps({"m": r["module_name"], "rerun": r["rerun_command"]}))` and an empty `mypkg/__main__.py`; run `[sys.executable, "-m", "mypkg", "a.csv", "--epochs", "3"]` (and also `[sys.executable, "-um", "mypkg", "a.csv"]`) with `cwd=tmp_path` and `PYTHONPATH` set to the repo `src` directory. Expect `m == "mypkg"` and `rerun` ending with `-m mypkg a.csv --epochs 3` (and `-m mypkg a.csv`). HEAD: `m` is `None` and `rerun` ends with `-m a.csv --epochs 3`.
    - In process: monkeypatch `sys.argv` to `["-m", "x"]`, `sys.modules["__main__"]` to an object with `__spec__ = None`, and `sys.orig_argv` to `["python3", "-c", "pass"]`: `rerun_command is None`. HEAD: ends with `-m x`.
  - Expected outcome: the new tests pass, and existing module/package detection and `-c`/interactive rerun tests in `tests/test_invocation.py` still pass.
  - Execution state: performed

- [x] E-02 Read `capture.git` and `capture.inputs` through `src/pubrun/config.py::_section` in `src/pubrun/capture/git.py` and `src/pubrun/capture/invocation.py` (`BUG-10`), with tests in `tests/test_config_capture_modes.py`.
  - Depends on: E-01
  - Change 1 (`src/pubrun/capture/git.py::get_git`): replace `cfg = config.get("capture", {}).get("git", {})` with two-step `_section` reads (`capture_cfg = _section(config, "capture")`, `cfg = _section(capture_cfg, "git")`). When `capture_cfg.get("git") is False`, return `{"capture_state": {"status": "suppressed"}}`, because `git = false` plainly means "do not capture git".
  - Change 2 (`src/pubrun/capture/invocation.py::get_invocation`): read `input_cfg` the same way; when `capture_cfg.get("inputs") is False`, skip input discovery as `enabled = false` does.
  - Tests to add (new class in `tests/test_config_capture_modes.py`, using the `isolated_home` fixture and `resolve_config()`):
    - `cfg["capture"]["git"] = False`: `get_git(cfg)["capture_state"]["status"] == "suppressed"`. HEAD: `"failed"` with an `AttributeError` detail.
    - `cfg["capture"]["git"] = "yes"` (a non-table, non-boolean value): the status is not `"failed"`.
    - `cfg["capture"]["inputs"] = False`: `get_invocation(cfg)` has a non-failed `capture_state`, a non-empty `argv` list, and `inputs == []`. HEAD: `capture_state.status == "failed"`.
  - Expected outcome: the new tests pass, and `TestCollectorDepthOff` in `tests/test_config_capture_modes.py` still passes.
  - Execution state: performed

### Task group 2: Packages mode, iowait, and marker ordering (`BUG-11`, `BUG-12`, `BUG-13`)

- [x] E-03 Normalize an unknown packages mode to `full-environment` with a warning in `src/pubrun/capture/packages.py` (`BUG-11`), with a test in `tests/test_config_capture_modes.py` and the docs sync.
  - Depends on: E-02
  - Change 1: add `_KNOWN_PACKAGE_MODES = ("off", "imported-only", "imported-transitive", "top-level-installed", "full-environment")` and a helper `_normalize_package_mode(raw_mode: Any) -> Tuple[str, Optional[str]]` that maps a non-string or unknown mode to `"full-environment"` (the behavior already applied by the `else` branch commented "full-environment (or unrecognized mode treated as full-environment)") and returns the warning text `f"Unrecognized [capture.packages].mode {repr(raw_mode)[:80]}; using 'full-environment'."` (avoiding extra outer quotes around `repr`).
  - Change 2: read `capture.packages` via `pubrun.config._section` and call `_normalize_package_mode` in `src/pubrun/capture/packages.py::resolve_packages_snapshot` (append any warning to `warnings`) and in `src/pubrun/capture/packages.py::merge_package_snapshots` (for `effective_mode` read from config or `final_data`, appending any warning to `non_import_warnings` so both direct `merge_package_snapshots` calls and merged runs keep the normalized mode and warning).
  - Change 3: add one sentence to the `mode` row of the `[capture.packages]` table in `docs/configuration.md`: an unrecognized value is treated as `"full-environment"`, recorded as that, and noted in `packages.capture_state.warnings`. Write no em or en dashes.
  - Test to add: `get_packages({"capture": {"packages": {"mode": "bogus"}}})` returns `mode == "full-environment"`, a `capture_state.warnings` entry containing `bogus` (without doubled quotes), and validates against `$defs.packages_section` of `schemas/manifest.schema.json` with `jsonschema` (`pytest.importorskip("jsonschema")`). HEAD: `mode == "bogus"`, no warning, schema error. Also start and stop a run with that config and assert the final manifest's `packages.mode == "full-environment"` and the warning is present.
  - Expected outcome: the new test passes, and existing default-mode and mid-run-mode-switch package tests in `tests/test_capture_engines.py` and `tests/test_package_lifecycle.py` still pass.
  - Execution state: performed

- [x] E-04 Exclude `guest` and `guest_nice` from the `/proc/stat` total in `src/pubrun/capture/system_metrics.py::read_proc_stat_cpu_times` (`BUG-12`), with a test in `tests/test_platform_capture_seams.py`.
  - Depends on: none
  - Change 1: replace `total = sum(fields)` with `total = sum(fields[:8])` (user through steal). Lines with 5 to 8 fields keep today's sum.
  - Test to add, beside `tests/test_platform_capture_seams.py::test_read_proc_stat_cpu_times_seam_and_edge_cases`: monkeypatch `sys.platform` to `"linux"` (so the test passes on macOS and Windows Continuous Integration (CI) as well as Linux), write two fixture files `cpu  1000 0 0 1000 0 0 0 0 1000 0` and `cpu  2500 0 0 2000 500 0 0 0 2000 0` (guest ticks inside `user`), and assert `read_proc_stat_cpu_times` returns `(0, 2000)` and `(500, 5000)` and `iowait_pct_between` of the two is `16.67` (500 of 3000 non-guest ticks). HEAD: totals `3000` and `7000`, iowait `12.5`.
  - Expected outcome: the new test passes, and the existing `/proc/stat` seam test in `tests/test_platform_capture_seams.py` still returns `(5, 100)` for its fixture (its guest fields are zero).
  - Execution state: performed

- [x] E-05 Apply PEP 440 exclusive ordering to `<` and `>` in `src/pubrun/capture/_markers.py::_compare_versions` (`BUG-13`), with tests in `tests/test_package_transitive.py`.
  - Depends on: none
  - Change 1: give `_Pep440Version` the fields needed by the rules (`is_prerelease`: has a pre or dev segment; `is_postrelease`: has a post segment; `base_key`: `(epoch, norm_release)`; `pre`: normalized `(pre_tag, pre_num)` tuple or `None`), set by `_parse_pep440_version`.
  - Change 2: mirror `packaging.specifiers.Specifier._compare_less_than` and `_compare_greater_than`. For `<`: return False unless `lhs.cmp_key < rhs.cmp_key`; and when `not rhs.is_prerelease` and `lhs.is_prerelease` with `lhs.base_key == rhs.base_key`, return False. For `>`: return False unless `lhs.cmp_key > rhs.cmp_key`; and when `not rhs.is_postrelease` and `lhs.is_postrelease` with `(lhs.base_key, lhs.pre) == (rhs.base_key, rhs.pre)`, return False (so `3.10.post1 > "3.10"` and `3.10.0a1.post1 > "3.10.0a1"` are False, while `3.10.0.post1 > "3.10.0a1"` and `3.10.0a2.post1 > "3.10.0a1"` stay True, matching `packaging` 26.2). `<=`, `>=`, `==`, `!=`, `~=`, and the wildcard paths stay unchanged.
  - Change 3: update the existing assertion `evaluate_marker('implementation_version < "3.14.0"', env=env_314_rc).matched is True` in `tests/test_package_transitive.py::test_marker_pep440_version_comparisons_wildcards_and_compatible_release` to `is False`. It asserts the defect: `packaging` 26.2 evaluates that marker to `False` for `3.14.0c1` (measured). Keep the `== "3.14.0rc1"` and `> "3.14.0b9"` assertions, which `packaging` agrees with.
  - Tests to add (parametrized over `python_full_version` unless noted, comparing with the `packaging` 26.2 results measured at assessment/review time): `3.15.0a2 < "3.15"` False; `3.13.0rc1 < "3.13.0"` False; `3.10.dev0 < "3.10"` False; `3.15.0a2 < "3.15.0a3"` True; `3.14.9 < "3.15"` True; `3.10.post1 > "3.10"` False; `3.10.0a1.post1 > "3.10.0a1"` False; `3.10.0.post1 > "3.10.0a1"` True; `3.10.0a2.post1 > "3.10.0a1"` True; `3.10.post1 > "3.10.post0"` True; `3.10.1 > "3.10"` True; `implementation_version` `3.14.0c1 <= "3.14.0"` True. HEAD returns True for each of the five False cases.
  - Expected outcome: the new tests and the updated test pass, and the no-`packaging`-installed marker test in `tests/test_package_transitive.py` still passes.
  - Execution state: performed

### Task group 3: Child validation

- [x] E-06 Run the affected test files, four-way `mypy`, and a user-facing docs dash check.
  - Depends on: E-01, E-02, E-03, E-04, E-05
  - Commands: `python -m pytest tests/test_invocation.py tests/test_config_capture_modes.py tests/test_platform_capture_seams.py tests/test_package_transitive.py tests/test_capture_engines.py tests/test_package_lifecycle.py -v --no-cov -p randomly`, then `mypy`, `mypy --python-version 3.10`, `mypy --platform win32`, and `mypy --platform darwin`, then a portable Python check confirming zero em/en dashes (`U+2013`/`U+2014`) in added lines of `docs/configuration.md`. Record that full CI matrix confirmation across three Operating Systems (OS) and Python 3.8 to 3.14 remains outstanding until a maintainer pushes.
  - Expected outcome: every command exits `0`, zero em/en dashes appear in added `docs/configuration.md` lines, and the CI-matrix follow-up note is recorded.
  - Execution state: performed

## Project conventions discovered (Step 0)

- `pyproject.toml` sets `addopts = "-p no:randomly"`; CI runs `pytest tests/ -v -p randomly --cov=src --cov-report=term-missing --cov-fail-under=82` on Python 3.8 to 3.14 and three operating systems. Targeted commands here add `--no-cov -p randomly`.
- `.github/workflows/ci.yml` (`typecheck` job) runs `mypy`, `mypy --python-version 3.10`, `mypy --platform win32`, and `mypy --platform darwin`.
- `src/pubrun/config.py::_section(cfg, key)` returns `cfg[key]` only when both are dicts, else `{}`; `src/pubrun/capture/hardware.py` imports it (`from pubrun.config import _section`).
- `src/pubrun/capture/invocation.py::_get_orig_argv` already reads `sys.orig_argv` (3.10+) with `/proc/self/cmdline` and Windows `GetCommandLineW` fallbacks, so E-01 works on Python 3.8 and 3.9 on Linux and Windows.
- `src/pubrun/capture/_markers.py` must keep working without `packaging` installed, so E-05 must not import `packaging`.
- `AGENTS.md` forbids tests that read production source.
- Cite code by `path::Symbol` (for example `src/pubrun/capture/invocation.py::get_invocation`) or by a quoted content string, with a line number only appended to one of those and never alone: an offset expires before this plan executes (advisory `IPD-C801`).

## Findings

| ID | Severity | Remediation Risk (Axis) | Persona | Symbol & Summary |
|---|---|---|---|---|
| BUG-09 | Medium | Low (Functionality) | Software Engineer | `src/pubrun/capture/invocation.py::get_invocation` (module detection and rerun construction): `python -m pkg` with pubrun imported in `pkg/__init__` records `module_name: null` and a rerun command for the wrong module. Reproduced at HEAD. |
| BUG-10 | Low | Low (Functionality) | QA Engineer | `src/pubrun/capture/git.py::get_git` and `src/pubrun/capture/invocation.py::get_invocation` (`input_cfg`): a scalar `git`/`inputs` value fails the section with `AttributeError`. Reproduced at HEAD. |
| BUG-11 | Low | Low (Functionality) | Data Integrity | `src/pubrun/capture/packages.py` (`resolve_packages_snapshot`, `merge_package_snapshots`): an unknown mode is stored verbatim, the manifest fails its schema, and no warning is recorded. Reproduced at HEAD. |
| BUG-12 | Low | Low (Functionality) | QA Engineer | `src/pubrun/capture/system_metrics.py::read_proc_stat_cpu_times`: `sum(fields)` double counts guest time and under-reports iowait. Reproduced at HEAD with synthetic counters. |
| BUG-13 | Low | Low (Functionality) | Software Engineer | `src/pubrun/capture/_markers.py::_compare_versions` (`<` and `>`): ignores PEP 440 exclusive ordering for pre- and post-releases. Reproduced at HEAD against `packaging` 26.2. |

## Proposed changes (ordered, validatable)

1. **`src/pubrun/capture/invocation.py` (E-01, Remediation Risk: Low, Functionality):** recover the module name from the original argv (including combined short flags like `-um`); emit no rerun command when the module is unknown.
2. **`src/pubrun/capture/git.py` and `src/pubrun/capture/invocation.py` (E-02, Remediation Risk: Low, Functionality):** read `capture.git` and `capture.inputs` with `_section`; treat `False` as disabled.
3. **`src/pubrun/capture/packages.py` (E-03, Remediation Risk: Low, Functionality):** read `capture.packages` via `_section`, normalize an unknown mode to `full-environment` in both `resolve_packages_snapshot` and `merge_package_snapshots`, and warn cleanly without doubled quotes; update `docs/configuration.md`.
4. **`src/pubrun/capture/system_metrics.py` (E-04, Remediation Risk: Low, Functionality):** sum only the first eight cpu fields.
5. **`src/pubrun/capture/_markers.py` (E-05, Remediation Risk: Low, Functionality):** add the PEP 440 exclusive-ordering checks to `<` and `>` (comparing `(base_key, pre)` on `>`), and correct the one existing assertion that encodes the defect.

## Deferred / out of scope (with reason)

- `CHANGELOG.md` is not edited here.
  - Carrier-Declined: the release-notes workflow drafts changelog entries from the executed changes at release time.
- A general type validation of every config key is not added.
  - Carrier-Declined: E-02 fixes the two keys that were reproduced; a schema-driven config validator is a separate design.

## Scope check

- Over-scope: none. The `docs/configuration.md` sentence describes the E-03 behavior.
- Under-scope: none. `tests/test_capture_engines.py` and `tests/test_package_lifecycle.py` are run by E-06 but not edited.

## Required tests / validation

- `tests/test_invocation.py`: the E-01 tests.
- `tests/test_config_capture_modes.py`: the E-02 and E-03 tests.
- `tests/test_platform_capture_seams.py`: the E-04 test.
- `tests/test_package_transitive.py`: the E-05 tests and the corrected assertion.
- E-06: the six-file `pytest` run, `mypy`, `mypy --python-version 3.10`, `mypy --platform win32`, `mypy --platform darwin`, and a zero-em/en-dash check on added lines of `docs/configuration.md`. Full 3-OS by Python 3.8 to 3.14 CI matrix confirmation remains outstanding until a maintainer pushes.

## Spec / documentation sync

- `docs/configuration.md` (`[capture.packages]` `mode` row): E-03.
- No `.spec.md`, schema, CLI option, or output format changes. `rerun_command` is already nullable.

## Open questions

None.

## Validation and cross-check (verify before reporting done)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'. Runtime-demonstration reachability rule: for each `V-*` item demanding the software be observed acting (such as a run, a dispatch, or a transition), as distinct from items demanding a diff, a file's content, or a test result, which are reachable by construction, name the code path that produces the observation or the sibling `E-*` that creates it, else the demand is UNDER-SCOPE.

- [x] V-01 validates E-01
  - Required evidence: Paste the `git diff src/pubrun/capture/invocation.py` hunks for `_module_name_from_orig_argv` and both rerun branches. Paste `python -m pytest tests/test_invocation.py -v --no-cov -p randomly` output with exit code `0`, showing the subprocess `python -m mypkg` / `-um mypkg` test, the unknown-module test, and the existing module/package detection and `-c`/interactive rerun regression tests (currently `test_python_m_module_and_package_detection_and_origin_guard` and `test_dash_c_and_interactive_rerun_command_is_none`, re-derived at execution time) passing.
  - Observed evidence:
    ```diff
    diff --git a/src/pubrun/capture/invocation.py b/src/pubrun/capture/invocation.py
    @@ -140,6 +142,51 @@ def _extract_inline_code(config: Optional[Dict[str, Any]] = None) -> Optional[st
         return snippet


    +def _module_name_from_orig_argv() -> Optional[str]:
    +    """Recover the module name from ``python -m <mod>`` via original interpreter argv."""
    +    orig = _get_orig_argv()
    +    if len(orig) < 2:
    +        return None
    +    i = 1
    +    while i < len(orig):
    +        tok = orig[i]
    +        if tok == "-m":
    +            if i + 1 < len(orig) and orig[i + 1]:
    +                return orig[i + 1]
    +            return None
    +        if tok.startswith("-m") and len(tok) > 2:
    +            return tok[2:] or None
    +        if tok == "-c" or (tok.startswith("-c") and len(tok) > 2):
    +            return None
    +        if tok == "--":
    +            return None
    +        if tok in _PYTHON_OPTS_WITH_ARG:
    +            i += 2
    +            continue
    +        if tok.startswith("--"):
    +            i += 1
    +            continue
    +        if tok.startswith("-") and len(tok) > 1:
    +            c_idx = tok.find("c", 1)
    +            if c_idx != -1 and all(
    +                ch in _PYTHON_NOARG_SHORT_FLAGS for ch in tok[1:c_idx]
    +            ):
    +                return None
    +            m_idx = tok.find("m", 1)
    +            if m_idx != -1 and all(
    +                ch in _PYTHON_NOARG_SHORT_FLAGS for ch in tok[1:m_idx]
    +            ):
    +                if m_idx + 1 < len(tok):
    +                    return tok[m_idx + 1:] or None
    +                if i + 1 < len(orig) and orig[i + 1]:
    +                    return orig[i + 1]
    +                return None
    +            i += 1
    +            continue
    +        return None
    +    return None
    @@ -303,6 +350,9 @@ def get_invocation(config: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
                     if stripped_name:
                         entrypoint_type = "module"
                         module_name = stripped_name
    +
    +            if main_file == "-m" and module_name is None:
    +                module_name = _module_name_from_orig_argv()
    @@ -428,14 +479,17 @@ def get_invocation(config: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
                 quoted_exe = _sp.list2cmdline([exe])
                 if is_jupyter or main_file in ("-c", "-") or not main_file:
                     redacted_rerun: Optional[str] = None
    -            elif entrypoint_type == "module" and module_name:
    -                extra_args = (
    -                    redacted_argv[2:]
    -                    if main_file == "-m" and len(redacted_argv) > 1 and redacted_argv[1] == module_name
    -                    else redacted_argv[1:]
    -                )
    -                mod_tokens = ["-m", module_name] + extra_args
    -                redacted_rerun = f"cd {quoted_cwd}\n{quoted_exe} {_sp.list2cmdline(mod_tokens)}"
    +            elif entrypoint_type == "module":
    +                if module_name:
    +                    extra_args = (
    +                        redacted_argv[2:]
    +                        if main_file == "-m" and len(redacted_argv) > 1 and redacted_argv[1] == module_name
    +                        else redacted_argv[1:]
    +                    )
    +                    mod_tokens = ["-m", module_name] + extra_args
    +                    redacted_rerun = f"cd {quoted_cwd}\n{quoted_exe} {_sp.list2cmdline(mod_tokens)}"
    +                else:
    +                    redacted_rerun = None
                 else:
                     redacted_rerun = f"cd {quoted_cwd}\n{quoted_exe} {redacted_cmdline}"
             else:
    @@ -444,14 +498,17 @@ def get_invocation(config: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
                 quoted_exe = shlex.quote(exe)
                 if is_jupyter or main_file in ("-c", "-") or not main_file:
                     redacted_rerun = None
    -            elif entrypoint_type == "module" and module_name:
    -                extra_args = (
    -                    redacted_argv[2:]
    -                    if main_file == "-m" and len(redacted_argv) > 1 and redacted_argv[1] == module_name
    -                    else redacted_argv[1:]
    -                )
    -                mod_tokens = ["-m", module_name] + extra_args
    -                redacted_rerun = f"cd {quoted_cwd} && {quoted_exe} {shlex.join(mod_tokens)}"
    +            elif entrypoint_type == "module":
    +                if module_name:
    +                    extra_args = (
    +                        redacted_argv[2:]
    +                        if main_file == "-m" and len(redacted_argv) > 1 and redacted_argv[1] == module_name
    +                        else redacted_argv[1:]
    +                    )
    +                    mod_tokens = ["-m", module_name] + extra_args
    +                    redacted_rerun = f"cd {quoted_cwd} && {quoted_exe} {shlex.join(mod_tokens)}"
    +                else:
    +                    redacted_rerun = None
                 else:
                     redacted_rerun = f"cd {quoted_cwd} && {quoted_exe} {redacted_cmdline}"
    ```
    `python3 -m pytest tests/test_invocation.py -v --no-cov -p randomly` (exit code `0`, seed `377135023`):
    ```text
    tests/test_invocation.py::TestModuleNameFromOrigArgv::test_subprocess_python_m_from_package_init PASSED [ 42%]
    tests/test_invocation.py::TestModuleNameFromOrigArgv::test_unknown_module_name_sets_rerun_command_to_none PASSED [ 52%]
    tests/test_invocation.py::TestModuleNotebookAndInputHardening::test_dash_c_and_interactive_rerun_command_is_none PASSED [ 89%]
    tests/test_invocation.py::TestModuleNotebookAndInputHardening::test_python_m_module_and_package_detection_and_origin_guard PASSED [ 93%]
    59 passed in 0.48s
    ```
  - Result: pass

- [x] V-02 validates E-02
  - Required evidence: Paste the `git diff` hunks for `get_git` and the `input_cfg` read. Paste `pytest` output with exit code `0`, showing the three scalar-config tests and `TestCollectorDepthOff` passing.
  - Observed evidence:
    ```diff
    diff --git a/src/pubrun/capture/git.py b/src/pubrun/capture/git.py
    @@ -6,6 +6,8 @@ import sys
     import time
     from typing import Any, Dict, Optional, Tuple

    +from pubrun.config import _section
    +
    @@ -58,7 +60,10 @@ def get_git(config: Dict[str, Any]) -> Dict[str, Any]:
         Args:
             config: Resolved pubrun configuration.
         """
    -    cfg = config.get("capture", {}).get("git", {})
    +    capture_cfg = _section(config, "capture")
    +    if capture_cfg.get("git") is False:
    +        return {"capture_state": {"status": "suppressed"}}
    +    cfg = _section(capture_cfg, "git")
    diff --git a/src/pubrun/capture/invocation.py b/src/pubrun/capture/invocation.py
    @@ -317,8 +367,9 @@ def get_invocation(config: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
             inputs_data: List[Dict[str, Any]] = []
    -        input_cfg = config.get("capture", {}).get("inputs", {})
    -        if input_cfg.get("enabled", True):
    +        capture_cfg = _section(config, "capture")
    +        input_cfg = _section(capture_cfg, "inputs")
    +        if capture_cfg.get("inputs") is not False and input_cfg.get("enabled", True):
    ```
    `python3 -m pytest tests/test_config_capture_modes.py -v --no-cov -p randomly` (exit code `0`, seed `2111806764`):
    ```text
    tests/test_config_capture_modes.py::TestCollectorDepthOff::test_default_depth_still_collects[get_host-host] PASSED [ 12%]
    tests/test_config_capture_modes.py::TestCollectorDepthOff::test_python_depth_off PASSED [ 13%]
    tests/test_config_capture_modes.py::TestCollectorDepthOff::test_process_depth_off PASSED [ 14%]
    tests/test_config_capture_modes.py::TestCollectorDepthOff::test_default_depth_still_collects[get_environment-environment] PASSED [ 15%]
    tests/test_config_capture_modes.py::TestCollectorDepthOff::test_suppressed_payloads_validate_against_schema PASSED [ 16%]
    tests/test_config_capture_modes.py::TestCollectorDepthOff::test_default_depth_still_collects[get_process_info-process] PASSED [ 17%]
    tests/test_config_capture_modes.py::TestCollectorDepthOff::test_default_depth_still_collects[get_python_runtime-python] PASSED [ 18%]
    tests/test_config_capture_modes.py::TestCollectorDepthOff::test_git_depth_off_runs_no_subprocess PASSED [ 19%]
    tests/test_config_capture_modes.py::TestCollectorDepthOff::test_host_depth_off PASSED [ 20%]
    tests/test_config_capture_modes.py::TestScalarCaptureSectionConfig::test_git_non_table_scalar_does_not_fail PASSED [ 56%]
    tests/test_config_capture_modes.py::TestScalarCaptureSectionConfig::test_git_false_suppresses_without_error PASSED [ 57%]
    tests/test_config_capture_modes.py::TestScalarCaptureSectionConfig::test_inputs_false_skips_input_discovery_without_error PASSED [ 58%]
    91 passed in 1.47s
    ```
  - Result: pass

- [x] V-03 validates E-03
  - Required evidence: Paste the `git diff` hunks in `src/pubrun/capture/packages.py` and `docs/configuration.md`. Paste `pytest` output with exit code `0`, showing the unknown-mode test passing (including schema validation and the start/stop merged-manifest check), plus existing package default-mode and mid-run mode-switch tests (`tests/test_capture_engines.py`, `tests/test_package_lifecycle.py`) passing.
  - Observed evidence:
    ```diff
    diff --git a/src/pubrun/capture/packages.py b/src/pubrun/capture/packages.py
    @@ -22,6 +22,7 @@ from pubrun._pep503 import (
         _PEP503_RE as _PEP503_RE,
         normalize_package_name as normalize_package_name,
     )
    +from pubrun.config import _section
    @@ -38,6 +39,13 @@ _MISSING = object()
     _VALID_STAGES = frozenset({"startup", "final", "single"})
     _VALID_OBSERVED_AT = frozenset({"startup", "final", "startup_and_final"})
    +_KNOWN_PACKAGE_MODES: Tuple[str, ...] = (
    +    "off",
    +    "imported-only",
    +    "imported-transitive",
    +    "top-level-installed",
    +    "full-environment",
    +)
    @@ -1662,6 +1670,16 @@ def _build_capture_state(
         return state


    +def _normalize_package_mode(raw_mode: Any) -> Tuple[str, Optional[str]]:
    +    """Validate ``[capture.packages].mode``, normalizing unknown values to ``full-environment``."""
    +    if isinstance(raw_mode, str) and raw_mode in _KNOWN_PACKAGE_MODES:
    +        return raw_mode, None
    +    return (
    +        "full-environment",
    +        f"Unrecognized [capture.packages].mode {repr(raw_mode)[:80]}; using 'full-environment'.",
    +    )
    @@ -1683,8 +1701,9 @@ def resolve_packages_snapshot(
    -    cfg = (config.get("capture") or {}).get("packages") or {}
    -    mode = cfg.get("mode", "imported-only")
    +    cfg = _section(_section(config, "capture"), "packages")
    +    raw_mode = cfg.get("mode", "imported-only")
    +    mode, mode_warning = _normalize_package_mode(raw_mode)
    @@ -1695,7 +1714,7 @@ def resolve_packages_snapshot(
    -    warnings: List[str] = []
    +    warnings: List[str] = [mode_warning] if mode_warning else []
    @@ -1803,15 +1822,16 @@ def merge_package_snapshots(
    -    effective_mode: Optional[str] = None
    -    if isinstance(config, dict):
    -        cfg_pkg = (config.get("capture") or {}).get("packages")
    -        if isinstance(cfg_pkg, dict) and cfg_pkg.get("mode") is not None:
    -            effective_mode = cfg_pkg.get("mode")
    -    if effective_mode is None and isinstance(final_data, dict):
    -        effective_mode = final_data.get("mode")
    -    if effective_mode is None:
    -        effective_mode = "imported-only"
    +    raw_effective_mode: Any = None
    +    cfg_pkg = _section(_section(config, "capture"), "packages")
    +    if cfg_pkg.get("mode") is not None:
    +        raw_effective_mode = cfg_pkg.get("mode")
    +    if raw_effective_mode is None and isinstance(final_data, dict):
    +        raw_effective_mode = final_data.get("mode")
    +    if raw_effective_mode is None:
    +        raw_effective_mode = "imported-only"
    +
    +    effective_mode, mode_warning = _normalize_package_mode(raw_effective_mode)
    @@ -2050,6 +2070,8 @@ def merge_package_snapshots(
         non_import_warnings = list(startup_warnings) + list(final_warnings)
    +    if mode_warning:
    +        non_import_warnings.append(mode_warning)
    diff --git a/docs/configuration.md b/docs/configuration.md
    @@ -154,7 +154,7 @@ Security policies for preventing secret leakage into manifest files.
    -| `mode` | string | `"imported-only"` | `"off"`: disable package capture (the `packages` section records `capture_state.status = "suppressed"` and omits `mode`). `"imported-only"`: resolve modules loaded in `sys.modules` to their installed distributions. `"imported-transitive"`: imported distributions plus the recursive, cycle-safe closure of their declared dependencies whose Python Enhancement Proposal (PEP) 508 markers apply; optional extras of imported distributions are not guessed, and extras a parent requests (`pkg[extra]`) are followed. `"top-level-installed"`: installed distributions that no other installed distribution requires. `"full-environment"`: every installed distribution in the environment. All modes read metadata through `importlib.metadata` (offline, no subprocesses). |
    +| `mode` | string | `"imported-only"` | `"off"`: disable package capture (the `packages` section records `capture_state.status = "suppressed"` and omits `mode`). `"imported-only"`: resolve modules loaded in `sys.modules` to their installed distributions. `"imported-transitive"`: imported distributions plus the recursive, cycle-safe closure of their declared dependencies whose Python Enhancement Proposal (PEP) 508 markers apply; optional extras of imported distributions are not guessed, and extras a parent requests (`pkg[extra]`) are followed. `"top-level-installed"`: installed distributions that no other installed distribution requires. `"full-environment"`: every installed distribution in the environment. All modes read metadata through `importlib.metadata` (offline, no subprocesses). An unrecognized value is treated as `"full-environment"`, recorded as `"full-environment"` in `packages.mode`, and noted in `packages.capture_state.warnings`. |
    ```
    `python3 -m pytest tests/test_config_capture_modes.py tests/test_capture_engines.py tests/test_package_lifecycle.py -v --no-cov -p randomly` (exit code `0`, seed `3817954641`):
    ```text
    tests/test_config_capture_modes.py::TestPackagesUnknownModeNormalization::test_unknown_package_mode_normalizes_warns_and_validates_schema PASSED
    tests/test_capture_engines.py::TestPackages::test_default_mode_is_imported_only PASSED [ 67%]
    tests/test_package_lifecycle.py::test_mode_switch_mid_run_and_suppressed_startup_merge PASSED [ 93%]
    148 passed in 9.03s
    ```
  - Result: pass

- [x] V-04 validates E-04
  - Required evidence: Paste the `git diff` hunk for `read_proc_stat_cpu_times`. Paste `pytest` output with exit code `0`, showing the guest-time test (monkeypatching `sys.platform` to `"linux"`) and the existing `/proc/stat` seam regression test (currently `test_read_proc_stat_cpu_times_seam_and_edge_cases`, re-derived at execution time) passing.
  - Observed evidence:
    ```diff
    diff --git a/src/pubrun/capture/system_metrics.py b/src/pubrun/capture/system_metrics.py
    @@ -72,7 +72,9 @@ def read_proc_stat_cpu_times(path: str = "/proc/stat") -> Optional[Tuple[int, in
             if len(fields) < 5:
                 return None
             iowait = fields[4]
    -        total = sum(fields)
    +        # Exclude guest and guest_nice (fields[8:]); the Linux kernel already
    +        # accounts for them in user and nice.
    +        total = sum(fields[:8])
             return iowait, total
    ```
    `python3 -m pytest tests/test_platform_capture_seams.py -v --no-cov -p randomly` (exit code `0`, seed `1235076997`):
    ```text
    tests/test_platform_capture_seams.py::TestProcPathSeams::test_read_proc_stat_cpu_times_seam_and_edge_cases PASSED [ 28%]
    tests/test_platform_capture_seams.py::TestProcPathSeams::test_read_proc_stat_cpu_times_excludes_guest_and_guest_nice PASSED [ 33%]
    21 passed in 0.17s
    ```
  - Result: pass

- [x] V-05 validates E-05
  - Required evidence: Paste the `git diff` hunks for `_Pep440Version`, `_parse_pep440_version`, `_compare_versions`, and the corrected assertion in `tests/test_package_transitive.py`. Paste `pytest` output with exit code `0`, showing each parametrized ordering case (including `3.10.0.post1 > "3.10.0a1"` and `3.10.0a1.post1 > "3.10.0a1"`) and the existing no-`packaging`-installed marker regression test (currently `test_marker_evaluator_works_without_packaging_installed`, re-derived at execution time) passing.
  - Observed evidence:
    ```diff
    diff --git a/src/pubrun/capture/_markers.py b/src/pubrun/capture/_markers.py
    @@ -180,6 +180,10 @@ class _Pep440Version:
         epoch: int
         release: Tuple[int, ...]
         cmp_key: Tuple[Any, ...]
    +    base_key: Tuple[int, Tuple[int, ...]]
    +    pre: Optional[Tuple[int, int]]
    +    is_prerelease: bool
    +    is_postrelease: bool
    @@ -408,6 +412,10 @@ def _parse_pep440_version(raw: str) -> Optional[_Pep440Version]:
             epoch=epoch,
             release=release,
             cmp_key=(epoch, norm_release, pre_key, post_key, dev_key),
    +        base_key=(epoch, norm_release),
    +        pre=pre,
    +        is_prerelease=(pre is not None or dev is not None),
    +        is_postrelease=(post is not None),
         )
    @@ -474,11 +482,31 @@ def _compare_versions(lhs: str, op: str, rhs: str) -> MarkerEvalResult:
         if op == "!=":
             return MarkerEvalResult(matched=(v_lhs.cmp_key != v_rhs.cmp_key))
         if op == "<":
    -        return MarkerEvalResult(matched=(v_lhs.cmp_key < v_rhs.cmp_key))
    +        if not (v_lhs.cmp_key < v_rhs.cmp_key):
    +            return MarkerEvalResult(matched=False)
    +        # PEP 440 exclusive ordered comparison: pre-/dev-releases of V are
    +        # excluded from `< V` when V itself is not a pre-/dev-release.
    +        if (
    +            not v_rhs.is_prerelease
    +            and v_lhs.is_prerelease
    +            and v_lhs.base_key == v_rhs.base_key
    +        ):
    +            return MarkerEvalResult(matched=False)
    +        return MarkerEvalResult(matched=True)
         if op == "<=":
             return MarkerEvalResult(matched=(v_lhs.cmp_key <= v_rhs.cmp_key))
         if op == ">":
    -        return MarkerEvalResult(matched=(v_lhs.cmp_key > v_rhs.cmp_key))
    +        if not (v_lhs.cmp_key > v_rhs.cmp_key):
    +            return MarkerEvalResult(matched=False)
    +        # PEP 440 exclusive ordered comparison: post-releases of V are
    +        # excluded from `> V` when V itself is not a post-release.
    +        if (
    +            not v_rhs.is_postrelease
    +            and v_lhs.is_postrelease
    +            and (v_lhs.base_key, v_lhs.pre) == (v_rhs.base_key, v_rhs.pre)
    +        ):
    +            return MarkerEvalResult(matched=False)
    +        return MarkerEvalResult(matched=True)
    diff --git a/tests/test_package_transitive.py b/tests/test_package_transitive.py
    @@ -210,8 +210,9 @@ def test_marker_pep440_version_comparisons_wildcards_and_compatible_release():
    -    # Pre-release ordering including PEP 508 'c' alias for 'rc'.
    -    assert evaluate_marker('implementation_version < "3.14.0"', env=env_314_rc).matched is True
    +    # Pre-release ordering including PEP 508 'c' alias for 'rc' and PEP 440
    +    # exclusive `<` exclusion of pre-releases sharing the same base release.
    +    assert evaluate_marker('implementation_version < "3.14.0"', env=env_314_rc).matched is False
    ```
    `python3 -m pytest tests/test_package_transitive.py -v --no-cov -p randomly` (exit code `0`, seed `1893457620`):
    ```text
    tests/test_package_transitive.py::test_marker_pep440_exclusive_ordering[3.13.0rc1 < "3.13.0"] PASSED [  8%]
    tests/test_package_transitive.py::test_marker_pep440_exclusive_ordering[3.10.0a2.post1 > "3.10.0a1"] PASSED [ 20%]
    tests/test_package_transitive.py::test_marker_pep440_exclusive_ordering[3.10.post1 > "3.10.post0"] PASSED [ 24%]
    tests/test_package_transitive.py::test_marker_pep440_exclusive_ordering[3.14.9 < "3.15"] PASSED [ 28%]
    tests/test_package_transitive.py::test_marker_pep440_exclusive_ordering[3.10.post1 > "3.10"] PASSED [ 32%]
    tests/test_package_transitive.py::test_marker_pep440_exclusive_ordering[3.15.0a2 < "3.15.0a3"] PASSED [ 36%]
    tests/test_package_transitive.py::test_marker_pep440_exclusive_ordering[3.10.0.post1 > "3.10.0a1"] PASSED [ 40%]
    tests/test_package_transitive.py::test_marker_pep440_exclusive_ordering[3.10.0a1.post1 > "3.10.0a1"] PASSED [ 44%]
    tests/test_package_transitive.py::test_marker_pep440_exclusive_ordering[3.10.1 > "3.10"] PASSED [ 52%]
    tests/test_package_transitive.py::test_marker_pep440_version_comparisons_wildcards_and_compatible_release PASSED [ 56%]
    tests/test_package_transitive.py::test_marker_pep440_exclusive_ordering[3.15.0a2 < "3.15"] PASSED [ 60%]
    tests/test_package_transitive.py::test_marker_pep440_exclusive_ordering[3.14.0c1 <= "3.14.0"] PASSED [ 80%]
    tests/test_package_transitive.py::test_marker_pep440_exclusive_ordering[3.10.dev0 < "3.10"] PASSED [ 84%]
    tests/test_package_transitive.py::test_marker_evaluator_works_without_packaging_installed PASSED [ 96%]
    25 passed in 1.04s
    ```
  - Result: pass

- [x] V-06 validates E-06
  - Required evidence: Paste the output and exit code of every E-06 command: the six-file `pytest` run (exit `0`), each of `mypy`, `mypy --python-version 3.10`, `mypy --platform win32`, and `mypy --platform darwin` (each exit `0` and `Success: no issues found in <N> source files` with `<N>` re-derived at execution time), and the zero-em/en-dash check on added lines of `docs/configuration.md`. State that full 3-OS by Python 3.8 to 3.14 CI matrix confirmation remains outstanding until a maintainer pushes.
  - Observed evidence:
    1. Six-file `pytest` (`python3 -m pytest tests/test_invocation.py tests/test_config_capture_modes.py tests/test_platform_capture_seams.py tests/test_package_transitive.py tests/test_capture_engines.py tests/test_package_lifecycle.py -v --no-cov -p randomly`, exit code `0`, seed `1759113182`):
    ```text
    collected 253 items
    253 passed in 9.83s
    ```
    2. Four-way `mypy`:
    ```text
    mypy                          -> Success: no issues found in 94 source files (exit 0)
    mypy --python-version 3.10    -> Success: no issues found in 94 source files (exit 0)
    mypy --platform win32         -> Success: no issues found in 94 source files (exit 0)
    mypy --platform darwin        -> Success: no issues found in 94 source files (exit 0)
    ```
    3. Zero em/en dash check on added lines of `docs/configuration.md` (exit code `0`):
    ```text
    checked_added_lines=1 em_or_en_dashes=0
    ```
    4. Full 3-OS (Linux, macOS, Windows) by Python 3.8 to 3.14 CI matrix confirmation remains outstanding until a maintainer pushes.
  - Result: pass

## Approval and execution gate

- Size assessment: exception
- Cohesion rationale: Scope-Paths lists 10 paths against the 8-path guidance (`IPD-Z603` advisory); there are 6 E-items. Five paths are source files under `src/pubrun/capture/`, each with a small, local fix; four are the test files that already test those functions; one is a one-sentence docs edit. All five defects are in startup capture engines that share the same test conventions, and none of the fixes touches another's code.

Execution contract (applies once a human approves):
1. **Open questions gate:** All open questions are resolved (zero open questions). This plan has no prerequisite plans.
2. **Scope fence:** Declared scope is the ten paths in `- Scope-Paths:`. If another path must be edited to complete the task correctly, make the edit and justify it with `--scope-reason` at finalization, and acknowledge any declared but unmodified path with `--scope-ack`. If a planned assertion fails because the code behaves differently than this plan states, record the observed behavior in the V-item and report it rather than weakening the test.
3. **Honesty rule:** Paste the actual command output in every `V-*` `Observed evidence:` field. Never claim that tests passed without running them, and report skipped tests as skipped.
4. **Path-scoped commits:** Commit only this plan's changed files with `aw commit ny80gv -- <paths>`. Never use `git add -A`, never commit unrelated files, and never push without an explicit human request.
5. **Lifecycle transition:** After every `E-*` item is `performed`, every `V-*` item is `pass`, and `aw ipd lint --phase pre-transition` passes: in a managed lane, report the completed work and evidence so the runner finalizes the transition; in a direct execution outside a managed lane, run `aw ipd finalize ny80gv`. Never hand-roll `git mv` to `executed/`.
