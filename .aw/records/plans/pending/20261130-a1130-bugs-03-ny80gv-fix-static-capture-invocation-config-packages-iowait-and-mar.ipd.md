# IPD: Fix static capture invocation, config, packages, iowait, and marker bugs

- Date: 2026-11-30
- Kind: child
- Concern: bugs
- Scope: whole project (pubrun)
- Scope-Paths: src/pubrun/capture/invocation.py, src/pubrun/capture/git.py, src/pubrun/capture/packages.py, src/pubrun/capture/system_metrics.py, src/pubrun/capture/_markers.py, tests/test_invocation.py, tests/test_config_capture_modes.py, tests/test_platform_capture_seams.py, tests/test_package_transitive.py, docs/configuration.md
- Item-Dependencies: none
- Status: to-review
- Work-Kind: bug
- Priority: high
- Set: a1130-bugs
- Order: 3
- Highest E allocated: 06
- Author: OpenCode Claude Opus 5.5
- Id: ny80gv

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md` (`.agents/workflows/technical-writing/technical-writing.md` in a legacy-layout install), including requirement 12 (diagrams).

## Workflow history

- 2026-12-01 to-review (aw set): status set to to-review
- 2026-11-30 /assess bugs (OpenCode Claude Opus 5.5): assessed; proposed 5 changes

## Goal

The static capture engines record facts about a run when it starts: `get_invocation` (how the script was launched and the command that reruns it), `get_git`, `get_packages` (installed distributions, using a built-in PEP 508 marker evaluator in `src/pubrun/capture/_markers.py` to follow declared dependencies), and `read_proc_stat_cpu_times` (node CPU counters for the iowait percentage). This plan fixes five defects, each reproduced at HEAD `2d7c8c3`:

1. `BUG-09` (Medium): `python -m mypkg data.csv --epochs 3`, where `mypkg/__init__.py` imports pubrun, records `module_name: null` and `rerun_command: "cd ... && python3 -m data.csv --epochs 3"`, which runs the wrong module. During the package import, `sys.argv` is `['-m', 'data.csv', '--epochs', '3']` and `__main__.__spec__` is not yet set, but `sys.orig_argv` holds `['python3', '-m', 'mypkg', 'data.csv', ...]`.
2. `BUG-10` (Low): `[capture] git = false` or `inputs = false` in `.pubrun.toml` makes the git section, or the whole invocation section, `failed` with `AttributeError: 'bool' object has no attribute 'get'`. `get_git` and `get_invocation` call `.get` on the raw config value; `src/pubrun/capture/hardware.py` already uses `pubrun.config._section` for this.
3. `BUG-11` (Low): an unknown `[capture.packages] mode` such as `"full_environment"` is applied as `full-environment` but written verbatim to `packages.mode`, so the manifest fails `schemas/manifest.schema.json`, with `capture_state.status: "complete"` and no warning.
4. `BUG-12` (Low): `read_proc_stat_cpu_times` sums all `/proc/stat` cpu fields, including `guest` and `guest_nice`, which the kernel already counts in `user` and `nice`. Measured on synthetic counters: iowait 16.67 percent where the correct value is 25.0.
5. `BUG-13` (Low): `_compare_versions` in `_markers.py` compares raw sort keys for `<` and `>`, ignoring the PEP 440 exclusive-ordering rules that `packaging` (and therefore pip) applies. Measured against `packaging` 26.2: `python_full_version < "3.15"` with `3.15.0a2` gives pubrun `True`, `packaging` `False`; `3.10.post1 > "3.10"` gives pubrun `True`, `packaging` `False`. On a pre-release interpreter, transitive package capture therefore follows dependencies pip did not install.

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

- [ ] E-01 Recover the module name of `python -m <pkg>` from the original interpreter argv in `src/pubrun/capture/invocation.py` (`BUG-09`), with tests in `tests/test_invocation.py`.
  - Depends on: none
  - Change 1: add a helper `_module_name_from_orig_argv() -> Optional[str]` that walks `_get_orig_argv()` from index 1 the way `_extract_inline_code` does (skip the value of each option in `_PYTHON_OPTS_WITH_ARG` other than `-m`, skip `--long` options and combined no-argument short flags) and returns the token after `-m`, or the remainder of a `-mNAME` token. It returns `None` when it meets a `-c`, a script path, or the end first.
  - Change 2: in `get_invocation`, after the `__main__.__spec__` detection, when `main_file == "-m"` and `module_name` is still `None`, set `module_name` from the helper.
  - Change 3: in both rerun branches (Windows `list2cmdline` and POSIX `shlex.join`), when `entrypoint_type == "module"` and `module_name` is still `None`, set `redacted_rerun = None` instead of falling through to `exe + redacted_cmdline`, which would emit `-m <first user argument>`.
  - Tests to add (class `TestEntrypointClassification` or a new class):
    - Subprocess: write `tmp_path/mypkg/__init__.py` containing `import json; from pubrun.capture.invocation import get_invocation; r = get_invocation(); print(json.dumps({"m": r["module_name"], "rerun": r["rerun_command"]}))` and an empty `mypkg/__main__.py`; run `[sys.executable, "-m", "mypkg", "a.csv", "--epochs", "3"]` with `cwd=tmp_path` and `PYTHONPATH` set to the repo `src` directory. Expect `m == "mypkg"` and `rerun` ending with `-m mypkg a.csv --epochs 3`. HEAD: `m` is `None` and `rerun` ends with `-m a.csv --epochs 3`.
    - In process: monkeypatch `sys.argv` to `["-m", "x"]`, `sys.modules["__main__"]` to an object with `__spec__ = None`, and `sys.orig_argv` to `["python3", "-c", "pass"]`: `rerun_command is None`. HEAD: ends with `-m x`.
  - Expected outcome: the new tests pass, and `test_python_m_module_and_package_detection_and_origin_guard` and `test_dash_c_and_interactive_rerun_command_is_none` still pass.
  - Execution state: pending

- [ ] E-02 Read `capture.git` and `capture.inputs` through `pubrun.config._section` in `src/pubrun/capture/git.py` and `src/pubrun/capture/invocation.py` (`BUG-10`), with tests in `tests/test_config_capture_modes.py`.
  - Depends on: E-01
  - Change 1 (`git.py`, `get_git`): replace `cfg = config.get("capture", {}).get("git", {})` with `cfg = _section(_section(config, "capture") if isinstance(config, dict) else {}, "git")`, or the equivalent two-step `_section` call. When the raw value is the boolean `False`, return `{"capture_state": {"status": "suppressed"}}`, because `git = false` plainly means "do not capture git".
  - Change 2 (`invocation.py`, `get_invocation`): read `input_cfg` the same way; when the raw value is `False`, skip input discovery as `enabled = false` does.
  - Tests to add (new class in `tests/test_config_capture_modes.py`, using the `isolated_home` fixture and `resolve_config()`):
    - `cfg["capture"]["git"] = False`: `get_git(cfg)["capture_state"]["status"] == "suppressed"`. HEAD: `"failed"` with an `AttributeError` detail.
    - `cfg["capture"]["git"] = "yes"` (a non-table, non-boolean value): the status is not `"failed"`.
    - `cfg["capture"]["inputs"] = False`: `get_invocation(cfg)` has a non-failed `capture_state`, a non-empty `argv` list, and `inputs == []`. HEAD: `capture_state.status == "failed"`.
  - Expected outcome: the new tests pass, and `TestCollectorDepthOff` still passes.
  - Execution state: pending

### Task group 2: Packages mode, iowait, and marker ordering (`BUG-11`, `BUG-12`, `BUG-13`)

- [ ] E-03 Normalize an unknown packages mode to `full-environment` with a warning in `src/pubrun/capture/packages.py` (`BUG-11`), with a test in `tests/test_config_capture_modes.py` and the docs sync.
  - Depends on: E-02
  - Change 1: add `_KNOWN_PACKAGE_MODES = ("off", "imported-only", "imported-transitive", "top-level-installed", "full-environment")` and a helper that maps a non-string or unknown mode to `"full-environment"` (the behavior already applied by the `else` branch commented "full-environment (or unrecognized mode treated as full-environment)") and returns the warning text `Unrecognized [capture.packages].mode '<value>'; using 'full-environment'.`, quoting the value with `repr` truncated to 80 characters.
  - Change 2: call the helper in `resolve_packages_snapshot` (append the warning to its `warnings` list) and in `merge_package_snapshots` (for the `effective_mode` read from config, so the merged `mode` is the normalized value and the warning survives the merge).
  - Change 3: add one sentence to the `mode` row of the `[capture.packages]` table in `docs/configuration.md`: an unrecognized value is treated as `"full-environment"`, recorded as that, and noted in `packages.capture_state.warnings`. Write no em or en dashes.
  - Test to add: `get_packages({"capture": {"packages": {"mode": "bogus"}}})` returns `mode == "full-environment"`, a `capture_state.warnings` entry containing `bogus`, and validates against `$defs.packages_section` of `schemas/manifest.schema.json` with `jsonschema` (`pytest.importorskip("jsonschema")`). HEAD: `mode == "bogus"`, no warning, schema error. Also start and stop a run with that config and assert the final manifest's `packages.mode == "full-environment"` and the warning is present.
  - Expected outcome: the new test passes, and `tests/test_capture_engines.py` `test_default_mode_is_imported_only` and `tests/test_package_lifecycle.py` `test_mode_switch_mid_run_and_suppressed_startup_merge` still pass.
  - Execution state: pending

- [ ] E-04 Exclude `guest` and `guest_nice` from the `/proc/stat` total in `read_proc_stat_cpu_times` in `src/pubrun/capture/system_metrics.py` (`BUG-12`), with a test in `tests/test_platform_capture_seams.py`.
  - Depends on: none
  - Change 1: replace `total = sum(fields)` with `total = sum(fields[:8])` (user through steal). Lines with 5 to 8 fields keep today's sum.
  - Test to add, beside `test_read_proc_stat_cpu_times_seam_and_edge_cases`: two fixture files `cpu  1000 0 0 1000 0 0 0 0 1000 0` and `cpu  2500 0 0 2000 500 0 0 0 2000 0` (guest ticks inside `user`). `read_proc_stat_cpu_times` returns `(0, 2000)` and `(500, 5000)`, and `iowait_pct_between` of the two is `16.67` (500 of 3000 non-guest ticks). HEAD: totals `3000` and `7000`, iowait `12.5`.
  - Expected outcome: the new test passes, and the existing seam test still returns `(5, 100)` for its fixture (its guest fields are zero).
  - Execution state: pending

- [ ] E-05 Apply PEP 440 exclusive ordering to `<` and `>` in `_compare_versions` in `src/pubrun/capture/_markers.py` (`BUG-13`), with tests in `tests/test_package_transitive.py`.
  - Depends on: none
  - Change 1: give `_Pep440Version` the fields needed by the rules (`is_prerelease`: has a pre or dev segment; `is_postrelease`: has a post segment; `base_key`: `(epoch, normalized release)`), set by `_parse_pep440_version`.
  - Change 2: mirror `packaging.specifiers.Specifier._compare_less_than` and `_compare_greater_than`. For `<`: return False unless `lhs.cmp_key < rhs.cmp_key`; and when `rhs` is not a pre-release and `lhs` is a pre-release with `lhs.base_key == rhs.base_key`, return False. For `>`: return False unless `lhs.cmp_key > rhs.cmp_key`; when `rhs` is not a post-release and `lhs` is a post-release with `lhs.base_key == rhs.base_key`, return False. `<=`, `>=`, `==`, `!=`, `~=`, and the wildcard paths stay unchanged.
  - Change 3: update the existing assertion `evaluate_marker('implementation_version < "3.14.0"', env=env_314_rc).matched is True` in `test_marker_pep440_version_comparisons_wildcards_and_compatible_release` to `is False`. It asserts the defect: `packaging` 26.2 evaluates that marker to `False` for `3.14.0c1` (measured). Keep the `== "3.14.0rc1"` and `> "3.14.0b9"` assertions, which `packaging` agrees with.
  - Tests to add (parametrized over `python_full_version` unless noted, comparing with the `packaging` results measured at assessment time): `3.15.0a2 < "3.15"` False; `3.13.0rc1 < "3.13.0"` False; `3.10.dev0 < "3.10"` False; `3.15.0a2 < "3.15.0a3"` True; `3.14.9 < "3.15"` True; `3.10.post1 > "3.10"` False; `3.10.post1 > "3.10.post0"` True; `3.10.1 > "3.10"` True; `implementation_version` `3.14.0c1 <= "3.14.0"` True. HEAD returns True for each of the four False cases.
  - Expected outcome: the new tests and the updated test pass, and `test_marker_evaluator_works_without_packaging_installed` still passes.
  - Execution state: pending

### Task group 3: Child validation

- [ ] E-06 Run the affected test files and three-platform `mypy`.
  - Depends on: E-01, E-02, E-03, E-04, E-05
  - Commands: `python -m pytest tests/test_invocation.py tests/test_config_capture_modes.py tests/test_platform_capture_seams.py tests/test_package_transitive.py tests/test_capture_engines.py tests/test_package_lifecycle.py -v --no-cov -p randomly`, then `mypy`, `mypy --platform win32`, and `mypy --platform darwin`.
  - Expected outcome: every command exits `0`.
  - Execution state: pending

## Project conventions discovered (Step 0)

- `pyproject.toml` sets `addopts = "-p no:randomly"`; CI runs `pytest tests/ -v -p randomly --cov=src --cov-report=term-missing --cov-fail-under=82` on Python 3.8 to 3.14 and three operating systems. Targeted commands here add `--no-cov -p randomly`.
- `pubrun.config._section(cfg, key)` returns `cfg[key]` only when both are dicts, else `{}`; `src/pubrun/capture/hardware.py` imports it (`from pubrun.config import _section`).
- `_get_orig_argv` already reads `sys.orig_argv` (3.10+) with `/proc/self/cmdline` and Windows `GetCommandLineW` fallbacks, so E-01 works on Python 3.8 and 3.9 on Linux and Windows.
- `_markers.py` must keep working without `packaging` installed (`test_marker_evaluator_works_without_packaging_installed`), so E-05 must not import `packaging`.
- `AGENTS.md` forbids tests that read production source.
- Cite code by SYMBOL (`module.function`) or by a quoted content string, with a line number only appended to one of those and never alone: an offset expires before this plan executes (advisory `IPD-C801`).

## Findings

| ID | Severity | Remediation Risk (Axis) | Persona | Symbol & Summary |
|---|---|---|---|---|
| BUG-09 | Medium | Low (Functionality) | Software Engineer | `src/pubrun/capture/invocation.py` (`get_invocation`, module detection and rerun construction): `python -m pkg` with pubrun imported in `pkg/__init__` records `module_name: null` and a rerun command for the wrong module. Reproduced at HEAD. |
| BUG-10 | Low | Low (Functionality) | QA Engineer | `src/pubrun/capture/git.py` (`get_git`) and `src/pubrun/capture/invocation.py` (`input_cfg`): a scalar `git`/`inputs` value fails the section with `AttributeError`. Reproduced at HEAD. |
| BUG-11 | Low | Low (Functionality) | Data Integrity | `src/pubrun/capture/packages.py` (`resolve_packages_snapshot`, `merge_package_snapshots`): an unknown mode is stored verbatim, the manifest fails its schema, and no warning is recorded. Reproduced at HEAD. |
| BUG-12 | Low | Low (Functionality) | QA Engineer | `src/pubrun/capture/system_metrics.py` (`read_proc_stat_cpu_times`): `sum(fields)` double counts guest time and under-reports iowait. Reproduced at HEAD with synthetic counters. |
| BUG-13 | Low | Low (Functionality) | Software Engineer | `src/pubrun/capture/_markers.py` (`_compare_versions`, `<` and `>`): ignores PEP 440 exclusive ordering for pre- and post-releases. Reproduced at HEAD against `packaging` 26.2. |

## Proposed changes (ordered, validatable)

1. **`src/pubrun/capture/invocation.py` (E-01, Remediation Risk: Low, Functionality):** recover the module name from the original argv; emit no rerun command when the module is unknown.
2. **`src/pubrun/capture/git.py` and `src/pubrun/capture/invocation.py` (E-02, Remediation Risk: Low, Functionality):** read `capture.git` and `capture.inputs` with `_section`; treat `False` as disabled.
3. **`src/pubrun/capture/packages.py` (E-03, Remediation Risk: Low, Functionality):** normalize an unknown mode to `full-environment` and warn; update `docs/configuration.md`.
4. **`src/pubrun/capture/system_metrics.py` (E-04, Remediation Risk: Low, Functionality):** sum only the first eight cpu fields.
5. **`src/pubrun/capture/_markers.py` (E-05, Remediation Risk: Low, Functionality):** add the PEP 440 exclusive-ordering checks to `<` and `>`, and correct the one existing assertion that encodes the defect.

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
- E-06: the six-file `pytest` run, `mypy`, `mypy --platform win32`, and `mypy --platform darwin`.

## Spec / documentation sync

- `docs/configuration.md` (`[capture.packages]` `mode` row): E-03.
- No `.spec.md`, schema, CLI option, or output format changes. `rerun_command` is already nullable.

## Open questions

None.

## Validation and cross-check (verify before reporting done)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'. Runtime-demonstration reachability rule: for each `V-*` item demanding the software be observed acting (such as a run, a dispatch, or a transition), as distinct from items demanding a diff, a file's content, or a test result, which are reachable by construction, name the code path that produces the observation or the sibling `E-*` that creates it, else the demand is UNDER-SCOPE.

- [ ] V-01 validates E-01
  - Required evidence: Paste the `git diff src/pubrun/capture/invocation.py` hunks for `_module_name_from_orig_argv` and both rerun branches. Paste `python -m pytest tests/test_invocation.py -v --no-cov -p randomly` output with exit code `0`, showing the subprocess `python -m mypkg` test, the unknown-module test, and the two existing tests named in E-01 passing.
  - Observed evidence:
  - Result: pending

- [ ] V-02 validates E-02
  - Required evidence: Paste the `git diff` hunks for `get_git` and the `input_cfg` read. Paste `pytest` output with exit code `0`, showing the three scalar-config tests and `TestCollectorDepthOff` passing.
  - Observed evidence:
  - Result: pending

- [ ] V-03 validates E-03
  - Required evidence: Paste the `git diff` hunks in `src/pubrun/capture/packages.py` and `docs/configuration.md`. Paste `pytest` output with exit code `0`, showing the unknown-mode test passing, including its schema validation.
  - Observed evidence:
  - Result: pending

- [ ] V-04 validates E-04
  - Required evidence: Paste the `git diff` hunk for `read_proc_stat_cpu_times`. Paste `pytest` output with exit code `0`, showing the guest-time test and `test_read_proc_stat_cpu_times_seam_and_edge_cases` passing.
  - Observed evidence:
  - Result: pending

- [ ] V-05 validates E-05
  - Required evidence: Paste the `git diff` hunks for `_Pep440Version`, `_parse_pep440_version`, `_compare_versions`, and the corrected assertion in `tests/test_package_transitive.py`. Paste `pytest` output with exit code `0`, showing each parametrized ordering case and `test_marker_evaluator_works_without_packaging_installed` passing.
  - Observed evidence:
  - Result: pending

- [ ] V-06 validates E-06
  - Required evidence: Paste the output and exit code of every E-06 command: the six-file `pytest` run (exit `0`) and each `mypy` run (`Success: no issues found`).
  - Observed evidence:
  - Result: pending

## Approval and execution gate

- Size assessment: exception
- Cohesion rationale: Scope-Paths lists 10 paths against the 8-path guidance (`IPD-Z603` advisory); there are 6 E-items. Five paths are source files under `src/pubrun/capture/`, each with a small, local fix; four are the test files that already test those functions; one is a one-sentence docs edit. All five defects are in startup capture engines that share the same test conventions, and none of the fixes touches another's code.

Execution contract (applies once a human approves):
1. **Open questions gate:** All open questions are resolved (zero open questions). This plan has no prerequisite plans.
2. **Scope fence:** Declared scope is the ten paths in `- Scope-Paths:`. If another path must be edited to complete the task correctly, make the edit and justify it with `--scope-reason` at finalization, and acknowledge any declared but unmodified path with `--scope-ack`. If a planned assertion fails because the code behaves differently than this plan states, record the observed behavior in the V-item and report it rather than weakening the test.
3. **Honesty rule:** Paste the actual command output in every `V-*` `Observed evidence:` field. Never claim that tests passed without running them, and report skipped tests as skipped.
4. **Path-scoped commits:** Commit only this plan's changed files with `aw commit ny80gv -- <paths>`. Never use `git add -A`, never commit unrelated files, and never push without an explicit human request.
5. **Lifecycle transition:** After every `E-*` item is `performed`, every `V-*` item is `pass`, and `aw ipd lint --phase pre-transition` passes: in a managed lane, report the completed work and evidence so the runner finalizes the transition; in a direct execution outside a managed lane, run `aw ipd finalize ny80gv`.
