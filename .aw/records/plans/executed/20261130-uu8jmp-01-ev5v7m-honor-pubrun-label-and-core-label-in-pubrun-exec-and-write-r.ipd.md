# IPD: Honor PUBRUN_LABEL and [core].label in pubrun exec and write run_label to .pubrun.lock

- Date: 2026-11-30
- Kind: child
- Concern: `pubrun exec` ignores the `PUBRUN_LABEL` environment variable and the `[core].label` configuration key, and it never writes `run_label` to `.pubrun.lock`, so an `exec` run labeled through configuration carries no label, and a lock-only `exec` run (one that has a lock file but no finalized `manifest.json`) shows no label in `pubrun status`.
- Scope: `pubrun exec` run-label resolution and lock-file writing in `src/pubrun/exec_wrapper/runner.py`, the matching configuration metadata in `src/pubrun/tui/widgets/config.py` and `src/pubrun/resources/default.toml`, behavior tests, and the user documentation (`docs/cli.md`, `docs/configuration.md`, `docs/manifest.md`) and changelog rows that describe `--label`, `[core].label`, and `.pubrun.lock["run_label"]`.
- Scope-Paths: src/pubrun/exec_wrapper/runner.py, src/pubrun/tui/widgets/config.py, src/pubrun/resources/default.toml, tests/test_label_and_tui_parity.py, docs/cli.md, docs/configuration.md, docs/manifest.md, CHANGELOG.md
- Item-Dependencies: none
- Status: executed
- Readiness: go-pending-approval
- Review-Depth: standard
- Short-Description: Make pubrun exec resolve run_label through config precedence and record it in .pubrun.lock
- Work-Kind: followup
- Priority: low
- From-Backlog: uu8jmp
- Set: uu8jmp
- Order: 1
- Highest E allocated: 05
- Author: OpenCode Claude Opus 5.5
- Id: ev5v7m

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md`, including requirement 12 (diagrams).

## Workflow history

- 2026-12-01 executed (aw agy run model=Gemini-4-Neon-High): aw agy run self-finalize: ev5v7m verified (set uu8jmp, attempt 1).
- 2026-12-01 approved (aw set): status set to approved
- 2026-12-01 /plan-review (Antigravity / Gemini 4 Neon (High)): APPROVE WITH REVISIONS APPLIED; PR-001..PR-005
- 2026-12-01 to-review (aw set): Authored from backlog uu8jmp
- 2026-12-01 draft (OpenCode Claude Opus 5.5): created.

## Goal

Make `pubrun exec` resolve its run label with the same precedence that it already uses for its run group: `--label` first, then `PUBRUN_LABEL`, then `[core].label` from project and user configuration files. Record the resolved label in both `manifest.json` and `.pubrun.lock`, so `pubrun status` shows the label for live and crashed `exec` runs.

## Detailed Implementation Checklist (TODO)

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: write for a modest executor that cannot hold much in its head. Each E-item is one step (one concern, about one file, executable in one focused pass) and its V-item names each unit it covers with its own check; a plan stays at about 5 E-items and 8 work Scope-Paths, else split it into more child plans (guidance, `IPD-Z603`). Accepted execution states: blocked, failed, pending, performed; terminal gate demands 'performed'.

Edit rule for every E-item: read the current file before you edit it. Other pending plans may have changed it since this plan was written. Change only the function, table row, or block that the E-item names.

### Task group 1: Write the behavior tests first

- [x] E-01 Add a test class `TestExecRunLabelParity` to `tests/test_label_and_tui_parity.py`. Run it before any production change and record which tests fail. The class must contain the following tests:
  - **Lock-capture helper.** Add a module-level helper that writes a small Python child script to `tmp_path`. The child script must not import `pubrun`. It reads `PUBRUN_PARENT_RUN_ID` from its environment (`run_exec` sets it to the new run's `run_id`), polls for up to 10 seconds for `<runs_dir>/*<run_id>/.pubrun.lock`, copies that file's text to a destination path given on its command line, and exits non-zero if the lock does not appear before timeout. The helper returns the command list `[sys.executable, <script>, <runs_dir>, <dest>]`. The test runs this command under `run_exec` and reads the copied lock after `run_exec` returns, because `run_exec` deletes `.pubrun.lock` at finalization.
  - **`PUBRUN_LABEL` only.** Set `PUBRUN_LABEL` to `"  env-label  "` with `monkeypatch.setenv`, call `src/pubrun/exec_wrapper/runner.py::run_exec` with `output_dir` and no `label`, and assert that `manifest["run"]["run_label"] == "env-label"` and that the copied lock has `run_label == "env-label"`.
  - **`--label` beats `PUBRUN_LABEL` and sanitizes.** Keep `PUBRUN_LABEL` set and pass `label="\x1b[31m  cli-label\nline2  \x1b[0m"`. Assert `"cli-label line2"` in both the manifest and the copied lock (proving both precedence and `src/pubrun/tracker.py::_sanitize_run_label` sanitization).
  - **`[core].label` from `.pubrun.toml`.** With `PUBRUN_LABEL` unset, `monkeypatch.chdir(tmp_path)`, and `tmp_path / ".pubrun.toml"` containing `[core]` and `label = "toml-label"`, assert `"toml-label"` in both files. Then set `PUBRUN_LABEL="env-wins"` and run a second `run_exec` into a distinct output subdirectory (or locate its manifest by `lock_data["run_id"]`), asserting `"env-wins"` in both files.
  - **No label from any source.** With no `PUBRUN_LABEL`, no `label` argument, and no `.pubrun.toml` label, assert that `"run_label"` is absent from `manifest["run"]` and from the copied lock.
  - **Lock-only status.** Write the copied lock from the `PUBRUN_LABEL` case into a new run directory that has no `manifest.json`. Before writing, replace `hostname` with `"other-host-remote"` and `pid` with `999999`, as the lock-only fixture in `tests/test_label_and_tui_parity.py::TestStatusLabelParity.test_status_filter_not_filter_json_inspect_and_verbose_labels` does, so that `RunInfo` does not close the run out as a local crash. Assert `RunInfo(<dir>).run_label == "env-label"`.
  - **Command-line interface (CLI).** Run `[sys.executable, "-m", "pubrun", "exec", "--dir", <runs>, "-q", "--", *<lock-capture command>]` with `subprocess.run`, passing a copy of `os.environ` with `PUBRUN_LABEL="cli-env-label"`. Assert return code `0`, manifest `run_label == "cli-env-label"`, and copied lock `run_label == "cli-env-label"`.
  - **Text-based user interface (TUI) environment banner.** Call `pytest.importorskip("textual")` as the other TUI tests in this file do. Set `PUBRUN_LABEL="tui-label"`, call `monkeypatch.chdir(tmp_path)`, start `PubrunTUIApp(output_dir=...)` with `app.run_test()`, set `TabbedContent` `#workspace-tabs` `.active = "tab-config"` (the method used by `tests/test_tui_widgets.py::_show_tab`), pause twice, and assert that the rendered `#cfg-env-notice` text contains `"PUBRUN_LABEL (core.label=tui-label)"`.
  - Every test that validates a manifest must call the existing `_validate_manifest_schema` helper.
  - Every test must call `monkeypatch.delenv` for `PUBRUN_PARENT_RUN_ID`, `PUBRUN_ALLOW_NESTED`, and `PUBRUN_LABEL` (with `raising=False`) before it sets anything. Otherwise `run_exec` falls into passthrough mode or reads a stale label. The CLI test builds its environment as the existing status subprocess checks in this file do (`env = dict(os.environ)`), and then sets `PUBRUN_LABEL` in that copy.
  - Depends on: none
  - Expected outcome: The new tests exist. Before E-02 through E-04, the `PUBRUN_LABEL` only, `--label` precedence and sanitization, `[core].label`, lock-only status, CLI, and TUI banner tests all fail. The no-label test passes.
  - Execution state: performed

### Task group 2: Fix `pubrun exec`

- [x] E-02 In `src/pubrun/exec_wrapper/runner.py`, function `run_exec`: (1) in the block that builds `core_ov`, add `core_ov["label"] = label` when `label is not None`, next to the existing `if group is not None: core_ov["group"] = group`; (2) replace the line `run_label = label.strip() if isinstance(label, str) and label.strip() else None` with `run_label = _sanitize_run_label(core_cfg.get("label"))`; (3) extend the existing `from pubrun.tracker import _read_linux_lock_identity` import to also import `_sanitize_run_label`.
  - Depends on: E-01
  - Expected outcome: `resolve_config` applies its normal layer order to `label` (explicit override, then the `PUBRUN_LABEL` environment layer, then local and user configuration files, then defaults), and `run_label` uses the same sanitizer as the Python Application Programming Interface (API) path in `src/pubrun/tracker.py::Run.__init__`.
  - Execution state: performed

- [x] E-03 In `src/pubrun/exec_wrapper/runner.py`, function `_write_exec_lock_file`: after the existing `if run_rec.group_id: lock_data["group_id"] = run_rec.group_id` block, add `if run_rec.run_label: lock_data["run_label"] = run_rec.run_label`.
  - Depends on: E-02
  - Expected outcome: Every `exec` run whose resolved label is non-empty writes `run_label` to `.pubrun.lock`. A run with no label writes no `run_label` key.
  - Execution state: performed

### Task group 3: Configuration metadata and documentation

- [x] E-04 Add configuration metadata for `[core].label`: (1) in `src/pubrun/tui/widgets/config.py`, add `"core.label": "PUBRUN_LABEL",` to `_ENV_KEY_LABELS` directly after `"core.group": "PUBRUN_GROUP",`; (2) in `src/pubrun/resources/default.toml`, under `[core]` directly after the `group = ""` entry and its comment, add a comment block and `label = ""`. The comment must say: optional user-supplied human-readable run label, recorded in `manifest["run"]["run_label"]` and `.pubrun.lock`, trimmed with control characters removed, omitted when blank, and overridden by `PUBRUN_LABEL`, `pubrun.start(label="...")`, or `pubrun exec --label`. Do not edit the file's `# Resolution Order` header; plan `mwjvg3` owns that header.
  - Depends on: E-03
  - Expected outcome: The TUI Project Config environment banner names `PUBRUN_LABEL` for `core.label`, and `src/pubrun/config.py::load_default_config()["core"]["label"] == ""`.
  - Execution state: performed

- [x] E-05 Update user documentation and the changelog. Write no em dash or en dash in these edits (`AGENTS.md`, agent execution contract). (1) `docs/cli.md`, `pubrun exec` flag table, `--label LABEL` row: state that the flag sets `manifest["run"]["run_label"]` and `.pubrun.lock["run_label"]`, and that it overrides `PUBRUN_LABEL` and `[core].label`. (2) `docs/configuration.md`, `[core]` table `label` row: change the default from `*(none)*` to `""`, and add `pubrun exec --label` to its override list. In the same file, add `pubrun exec --label` to the override sentence of the `PUBRUN_LABEL` environment-variable row. (3) `docs/manifest.md#Lock File (.pubrun.lock)`: inspect the table on disk; if a `run_label` row is absent, add it (`string`; optional user-supplied human-readable label for the run, omitted when unset; written by both in-process Python and `pubrun exec` runs); if a `run_label` row is already present (for example from plan `pymiot` stating "in-process Python runs only"), update it to state that both in-process Python and `pubrun exec` runs write `run_label`. (4) `CHANGELOG.md`, `## [Unreleased]` `### Fixed`: add one entry stating that `pubrun exec` now honors `PUBRUN_LABEL` and `[core].label` (with `--label` taking precedence) and writes `run_label` to `.pubrun.lock`, so `pubrun status` shows the label for live and crashed `exec` runs.
  - Depends on: E-04
  - Expected outcome: The four documents describe the behavior that E-02 through E-04 implement.
  - Execution state: performed

## Project conventions discovered (Step 0)

- `pubrun exec` already resolves its group through configuration: `src/pubrun/exec_wrapper/runner.py::run_exec` puts `--group` into `overrides["core"]["group"]` only when the flag is given, then reads `core_cfg.get("group")` after `resolve_config(overrides)`. This plan copies that pattern for `label`.
- `src/pubrun/config.py::_resolve_layers_with_anchor` already adds `("env", {"core": {"label": env_label}})` when `PUBRUN_LABEL` is non-blank, and `src/pubrun/config.py::_CORE_SHORTCUTS` already contains `"label"`. Plan `ogpfbh` (executed) added both. No change to `config.py` is needed.
- The Python API path sanitizes the label with `src/pubrun/tracker.py::_sanitize_run_label` ("Return a trimmed, control-character-free run label, or None when empty"). `src/pubrun/exec_wrapper/runner.py` already imports `_read_linux_lock_identity` from `pubrun.tracker`, so importing `_sanitize_run_label` from the same module adds no new dependency edge.
- `src/pubrun/status.py::RunInfo._load_from_lock` already reads `run_label` from `.pubrun.lock` (`raw_label = data.get("run_label")`). No change to `status.py` is needed.
- `tests/conftest.py::_isolate_user_config` removes every ambient `PUBRUN_*` variable and points `XDG_CONFIG_HOME` at an empty directory for the whole session, so user configuration files cannot leak into the new tests.
- Tests verify observable outcomes only (`AGENTS.md`, "TEST OUTCOMES, NOT CODE STRUCTURE"): the new tests drive `run_exec`, the CLI, and the TUI, and they assert on written files and rendered text.
- Cite code by symbol or quoted string, not by line number (advisory `IPD-C801`).

## Findings

| ID | Location | Observation | Evidence |
| --- | --- | --- | --- |
| F-01 | `src/pubrun/exec_wrapper/runner.py::run_exec` | `run_label` comes only from the `label` argument (`run_label = label.strip() if isinstance(label, str) and label.strip() else None`), so `PUBRUN_LABEL` and `[core].label` are ignored. `group` is resolved through `core_cfg.get("group")`. | Observed at authoring time: `PUBRUN_LABEL=env-lab PYTHONPATH=src python3 -m pubrun exec --dir <tmp>/runs -q -- python3 -c <copy lock>` printed `lock run_label: None` and `manifest run_label: None`. |
| F-02 | `src/pubrun/exec_wrapper/runner.py::_write_exec_lock_file` | `lock_data` receives `group_id` and `parent_run_id` but never `run_label`. A lock-only `exec` run therefore has no label in `pubrun status`. | Same probe: `lock run_label: None`. Code: no `run_label` key in `_write_exec_lock_file`. |
| F-03 | `src/pubrun/tui/widgets/config.py::_ENV_KEY_LABELS` | `core.group` maps to `PUBRUN_GROUP`, but `core.label` has no entry, so the TUI banner shows the raw key `core.label` instead of `PUBRUN_LABEL`. | `src/pubrun/tui/widgets/config.py::ConfigPanel.load_settings` uses `_ENV_KEY_LABELS.get(dotted_key, dotted_key)`. |
| F-04 | `src/pubrun/resources/default.toml` `[core]` | The table defines `group = ""` but no `label` key. `load_default_config()["core"]` keys are `artifact_durability`, `auto_start`, `group`, `output_dir`, `profile`. | Probe: `sorted(load_default_config()['core'])`. |
| F-05 | `docs/configuration.md` `[core]` table | The `label` row documents default `*(none)*`. After F-04 is fixed, the default is `""`. | Row text: "`label` \| string \| *(none)* \|". |

The following diagram shows how `run_exec` resolves the label after this plan, and where the label is written. The text above is normative.

```mermaid
flowchart TD
    A[run_exec receives label argument] --> B{label is not None?}
    B -->|Yes| C["core_ov['label'] = label"]
    B -->|No| D[no label override]
    C --> E["resolve_config(overrides)"]
    D --> E
    E --> F["core_cfg.get('label'): override, then PUBRUN_LABEL, then .pubrun.toml / user config, then default.toml"]
    F --> G["_sanitize_run_label(...)"]
    G --> H{non-empty?}
    H -->|Yes| I["manifest.json run.run_label and .pubrun.lock run_label"]
    H -->|No| J[run_label omitted from both files]
    I --> K["pubrun status (RunInfo) shows the label"]
```

## Proposed changes (ordered, validatable)

1. E-01: add behavior tests that fail on the current code (F-01, F-02, F-03).
2. E-02: resolve `run_label` in `run_exec` through `resolve_config`, with `--label` as an explicit `core` override (F-01).
3. E-03: write `run_label` to `.pubrun.lock` in `_write_exec_lock_file` (F-02).
4. E-04: add `core.label` to `_ENV_KEY_LABELS` and `label = ""` to `default.toml` (F-03, F-04).
5. E-05: update `docs/cli.md`, `docs/configuration.md`, `docs/manifest.md`, and `CHANGELOG.md` (F-05 and the new `exec` behavior).

## Deferred / out of scope (with reason)

- The `# Resolution Order` header of `src/pubrun/resources/default.toml` omits `PUBRUN_LABEL`. Pending plan `mwjvg3` (Set `a1130-docs`, finding CFG-11) owns that header edit.
  - Carrier: mwjvg3
  - Carrier-Evidence: .aw/records/plans/executed/20261130-a1130-docs-03-mwjvg3-fix-configuration-reference-import-mode-redaction-env-var-an.ipd.md
- `--group` has the same explicit-blank behavior described in OQ-02. Changing either flag's blank handling is out of scope.
  - Carrier-Declined: OQ-02 resolves that an explicit blank flag clearing the label is the intended behavior, matching `--group` and `pubrun.start(label="   ")`, so no work remains.

## Scope check

- Over-scope: none. Each declared path maps to one finding or to required user documentation.
- Under-scope: none. `src/pubrun/config.py` and `src/pubrun/status.py` already implement their part (see Project conventions), and `docs/manifest.md` is synced in E-05 so `.pubrun.lock["run_label"]` stays accurate whether or not plan `pymiot` runs first.

## Required tests / validation

Run these commands after the final edit and paste the actual output into the matching `V-*` items:

1. `python3 -m pytest tests/test_label_and_tui_parity.py -v -k "ExecRunLabelParity" --no-cov` (before E-02 for V-01, and again after E-05).
2. `python3 -m pytest tests/test_label_and_tui_parity.py tests/test_exec_runner.py tests/test_exec_cli.py tests/test_exec_consumers.py tests/test_tui_widgets.py tests/test_config.py tests/test_cli.py -q --no-cov -p randomly`.
3. `python3 -m pytest tests/ -q --no-cov -p randomly` (full suite; paste the summary line and any failures).
4. `mypy`, `mypy --python-version 3.10`, `mypy --platform win32`, and `mypy --platform darwin` (paste each result line).
5. `PYTHONPATH=src python3 -c "from pubrun.config import load_default_config; print(repr(load_default_config()['core']['label']))"`.
6. Dash check on lines this plan adds to user-facing files: `git diff -U0 -- docs/cli.md docs/configuration.md docs/manifest.md CHANGELOG.md src/pubrun/resources/default.toml | grep '^+' | grep -nP '[\x{2013}\x{2014}]'; echo "exit=$?"` must print `exit=1`.
7. `aw sanitize --agent` (paste the `result` record; it must not report `fail`).

Cross-platform note: the change is platform-neutral dictionary logic, and it does not change `schemas/manifest.schema.json`. The new tests use `sys.executable` children, so they also run on Windows. The local Linux run is the gate for this plan. The full continuous integration (CI) matrix (3 operating systems by Python 3.8 to 3.14) runs the new tests after the maintainer pushes. The executor must not push and must not claim matrix results.

## Spec / documentation sync

- No specification under `.aw/records/specs/` governs `pubrun exec` labeling. None of the three approved specs (`oef89t` run-root registry, `rnh8y4` Slurm array grouping, `y06otn` config-relative output directory) covers it, so no spec changes.
- User documentation: E-05 updates `docs/cli.md`, `docs/configuration.md`, and `docs/manifest.md`, and adds a `CHANGELOG.md` entry.
- After execution, the `AGENTS.md` doc-sync discipline applies: this plan changes a default (`[core].label`) and CLI behavior, so `/assess documentation` should be run afterward.

## Open questions

### OQ-01: Should `pubrun exec` sanitize the label as the Python API does, or only trim it?

- Blocking: no
- Status: resolved
- Owner: plan author
- Resolution or deferral rationale: Sanitize with `src/pubrun/tracker.py::_sanitize_run_label`. `docs/configuration.md` already documents `[core].label` as "trimmed and sanitized; blank values are omitted". Plan `ogpfbh` applies that sanitizer to the same configuration key in `src/pubrun/tracker.py::Run.__init__`, and `exec` now reads that key. For a plain label the sanitizer only trims, so the backlog's "trimmed non-empty `run_label`" criterion holds. It also removes American National Standards Institute (ANSI) escape sequences and control characters, which `pubrun status` already strips at display time.

### OQ-02: What does an explicit blank `--label ""` do when `PUBRUN_LABEL` is set?

- Blocking: no
- Status: resolved
- Owner: plan author
- Resolution or deferral rationale: The explicit override wins and the sanitized value is empty, so no label is recorded. This matches `--group ""` in `src/pubrun/exec_wrapper/runner.py::run_exec` (`if group is not None: core_ov["group"] = group`) and explicit `overrides` precedence in `src/pubrun/config.py::_resolve_layers_with_anchor` (where the `api` override layer merges after the `env` layer; blank omission itself is tested in `tests/test_label_and_tui_parity.py::TestPythonRunLabelParity.test_pubrun_label_env_api_precedence_and_sanitization`, case 3, with `PUBRUN_LABEL` unset). The backlog requires the same precedence order as `--group` / `PUBRUN_GROUP`. No test is required for this case.

## Validation and cross-check (verify before reporting done)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'. Runtime-demonstration reachability rule: for each `V-*` item demanding the software be observed acting (such as a run, a dispatch, or a transition), as distinct from items demanding a diff, a file's content, or a test result (which are reachable by construction), name the code path that produces the observation or the sibling `E-*` that creates it, else the demand is UNDER-SCOPE.

- [x] V-01 validates E-01
  - Required evidence: Pasted output of Required-tests command 1, run after E-01 and before E-02, listing every `TestExecRunLabelParity` test with its PASSED or FAILED result. The failing set must match E-01's expected outcome: the `PUBRUN_LABEL` only, `--label` precedence and sanitization, `[core].label`, lock-only status, CLI, and TUI banner tests fail, and the no-label test passes. If the TUI test is SKIPPED because `textual` is missing, paste the skip reason. Paste `git diff --stat -- tests/test_label_and_tui_parity.py`.
  - Observed evidence:
    - Required-tests command 1 before E-02 (`python3 -m pytest tests/test_label_and_tui_parity.py -v -k "ExecRunLabelParity" --no-cov`, exit 1):
      ```text
      collected 17 items / 10 deselected / 7 selected
      tests/test_label_and_tui_parity.py::TestExecRunLabelParity::test_exec_pubrun_label_only FAILED [ 14%]
      tests/test_label_and_tui_parity.py::TestExecRunLabelParity::test_exec_label_flag_beats_pubrun_label_and_sanitizes FAILED [ 28%]
      tests/test_label_and_tui_parity.py::TestExecRunLabelParity::test_exec_core_label_from_toml_and_env_override FAILED [ 42%]
      tests/test_label_and_tui_parity.py::TestExecRunLabelParity::test_exec_no_label_omits_run_label PASSED [ 57%]
      tests/test_label_and_tui_parity.py::TestExecRunLabelParity::test_exec_lock_only_status_reads_run_label FAILED [ 71%]
      tests/test_label_and_tui_parity.py::TestExecRunLabelParity::test_exec_cli_honors_pubrun_label FAILED [ 85%]
      tests/test_label_and_tui_parity.py::TestExecRunLabelParity::test_tui_config_env_banner_shows_pubrun_label FAILED [100%]
      ================== 6 failed, 1 passed, 10 deselected in 3.06s ==================
      ```
    - `git diff --stat -- tests/test_label_and_tui_parity.py`:
      ```text
       tests/test_label_and_tui_parity.py | 255 +++++++++++++++++++++++++++++++++++++
       1 file changed, 255 insertions(+)
      ```
  - Result: pass

- [x] V-02 validates E-02
  - Required evidence: Pasted `git diff -- src/pubrun/exec_wrapper/runner.py` hunks for the `core_ov["label"]` override, the `_sanitize_run_label(core_cfg.get("label"))` line, and the import. Pasted Required-tests command 1 output, run after E-03, in which the `PUBRUN_LABEL` only, `--label` precedence and sanitization, `[core].label`, no-label, and CLI tests all PASS. These tests exercise the code path `run_exec` -> `resolve_config` -> `_ExecRunRecord.to_manifest_dict`.
  - Observed evidence:
    - `git diff -- src/pubrun/exec_wrapper/runner.py` (E-02 hunks):
      ```diff
      @@ -48,7 +48,7 @@ from pubrun.exec_wrapper.identity import (
       from pubrun.exec_wrapper.signals import ExecSignalForwarder
       from pubrun.report import output as cli_output
       from pubrun.roots import register_root
      -from pubrun.tracker import _read_linux_lock_identity
      +from pubrun.tracker import _read_linux_lock_identity, _sanitize_run_label
       from pubrun.writer import ArtifactWriter, _atomic_json_write
      @@ -807,6 +809,8 @@ def run_exec(
               core_ov["output_dir"] = output_dir
           if group is not None:
               core_ov["group"] = group
      +    if label is not None:
      +        core_ov["label"] = label
           if core_ov:
               overrides["core"] = core_ov
      @@ -886,7 +890,7 @@ def run_exec(
               if isinstance(raw_group, str) and raw_group.strip()
               else None
           )
      -    run_label = label.strip() if isinstance(label, str) and label.strip() else None
      +    run_label = _sanitize_run_label(core_cfg.get("label"))
           effective_console_mode = resolve_console_mode(config)
      ```
    - Required-tests command 1 run after E-03 (before E-04):
      ```text
      collected 17 items / 10 deselected / 7 selected
      tests/test_label_and_tui_parity.py::TestExecRunLabelParity::test_exec_pubrun_label_only PASSED [ 14%]
      tests/test_label_and_tui_parity.py::TestExecRunLabelParity::test_exec_label_flag_beats_pubrun_label_and_sanitizes PASSED [ 28%]
      tests/test_label_and_tui_parity.py::TestExecRunLabelParity::test_exec_core_label_from_toml_and_env_override PASSED [ 42%]
      tests/test_label_and_tui_parity.py::TestExecRunLabelParity::test_exec_no_label_omits_run_label PASSED [ 57%]
      tests/test_label_and_tui_parity.py::TestExecRunLabelParity::test_exec_lock_only_status_reads_run_label PASSED [ 71%]
      tests/test_label_and_tui_parity.py::TestExecRunLabelParity::test_exec_cli_honors_pubrun_label PASSED [ 85%]
      tests/test_label_and_tui_parity.py::TestExecRunLabelParity::test_tui_config_env_banner_shows_pubrun_label FAILED [100%]
      ================== 1 failed, 6 passed, 10 deselected in 3.00s ==================
      ```
  - Result: pass

- [x] V-03 validates E-03
  - Required evidence: Pasted `git diff -- src/pubrun/exec_wrapper/runner.py` hunk adding `lock_data["run_label"]` in `_write_exec_lock_file`. Pasted Required-tests command 1 output in which every copied-lock assertion and the lock-only status test PASS. The lock is produced by `_write_exec_lock_file`, which `run_exec` calls after spawning the child; the lock-capture child script from E-01 copies it.
  - Observed evidence:
    - `git diff -- src/pubrun/exec_wrapper/runner.py` (E-03 hunk):
      ```diff
      @@ -634,6 +634,8 @@ def _write_exec_lock_file(
                       lock_data["scheduler"] = sched_subset
               if run_rec.group_id:
                   lock_data["group_id"] = run_rec.group_id
      +        if run_rec.run_label:
      +            lock_data["run_label"] = run_rec.run_label
               if run_rec.parent_run_id:
                   lock_data["parent_run_id"] = run_rec.parent_run_id
      ```
    - Required-tests command 1 after E-05 (every copied-lock assertion and `test_exec_lock_only_status_reads_run_label` PASS):
      ```text
      collected 17 items / 10 deselected / 7 selected
      tests/test_label_and_tui_parity.py::TestExecRunLabelParity::test_exec_pubrun_label_only PASSED [ 14%]
      tests/test_label_and_tui_parity.py::TestExecRunLabelParity::test_exec_label_flag_beats_pubrun_label_and_sanitizes PASSED [ 28%]
      tests/test_label_and_tui_parity.py::TestExecRunLabelParity::test_exec_core_label_from_toml_and_env_override PASSED [ 42%]
      tests/test_label_and_tui_parity.py::TestExecRunLabelParity::test_exec_no_label_omits_run_label PASSED [ 57%]
      tests/test_label_and_tui_parity.py::TestExecRunLabelParity::test_exec_lock_only_status_reads_run_label PASSED [ 71%]
      tests/test_label_and_tui_parity.py::TestExecRunLabelParity::test_exec_cli_honors_pubrun_label PASSED [ 85%]
      tests/test_label_and_tui_parity.py::TestExecRunLabelParity::test_tui_config_env_banner_shows_pubrun_label PASSED [100%]
      ======================= 7 passed, 10 deselected in 2.88s =======================
      ```
  - Result: pass

- [x] V-04 validates E-04
  - Required evidence: Pasted `git diff -- src/pubrun/tui/widgets/config.py src/pubrun/resources/default.toml`. Pasted output of Required-tests command 5 printing `''`. Pasted Required-tests command 1 output in which the TUI banner test PASSES (code path `ConfigPanel.load_settings`), or its skip reason if `textual` is not installed. If it is skipped, the result is `blocked`, not `pass`.
  - Observed evidence:
    - `git diff -- src/pubrun/tui/widgets/config.py src/pubrun/resources/default.toml`:
      ```diff
      diff --git a/src/pubrun/resources/default.toml b/src/pubrun/resources/default.toml
      index d14f441..8db6b2b 100644
      --- a/src/pubrun/resources/default.toml
      +++ b/src/pubrun/resources/default.toml
      @@ -46,6 +46,12 @@ output_dir = ""
       # `pubrun status`. Overridden by PUBRUN_GROUP or pubrun.start(group="...").
       group = ""

      +# Optional user-supplied human-readable run label recorded in
      +# manifest["run"]["run_label"] and .pubrun.lock (trimmed with control
      +# characters removed, omitted when blank). Overridden by PUBRUN_LABEL,
      +# pubrun.start(label="..."), or `pubrun exec --label`.
      +label = ""
      +
       # Legacy fallback when [imports].mode is unset. When [imports].mode is set
       # (the default is "auto"), [imports].mode takes precedence over core.auto_start;
       # to disable auto-start, set [imports].mode = "noauto" or "minimal".
      diff --git a/src/pubrun/tui/widgets/config.py b/src/pubrun/tui/widgets/config.py
      index 91bd9cc..c55c118 100644
      --- a/src/pubrun/tui/widgets/config.py
      +++ b/src/pubrun/tui/widgets/config.py
      @@ -189,6 +189,7 @@ _ENV_KEY_LABELS: Dict[str, str] = {
           "core.profile": "PUBRUN_PROFILE",
           "core.meta_ref": "PUBRUN_META_REF",
           "core.group": "PUBRUN_GROUP",
      +    "core.label": "PUBRUN_LABEL",
           "display.color": "PUBRUN_COLOR",
           "display.icons": "PUBRUN_ICONS",
           "display.elapsed_format": "PUBRUN_ELAPSED_FORMAT",
      ```
    - Required-tests command 5 (`PYTHONPATH=src python3 -c "from pubrun.config import load_default_config; print(repr(load_default_config()['core']['label']))"`):
      ```text
      ''
      ```
    - Required-tests command 1 after E-05 (`test_tui_config_env_banner_shows_pubrun_label` PASSED):
      ```text
      tests/test_label_and_tui_parity.py::TestExecRunLabelParity::test_tui_config_env_banner_shows_pubrun_label PASSED [100%]
      ======================= 7 passed, 10 deselected in 2.88s =======================
      ```
  - Result: pass

- [x] V-05 validates E-05
  - Required evidence: Pasted `git diff -- docs/cli.md docs/configuration.md docs/manifest.md CHANGELOG.md` showing the `--label LABEL` row, the `[core]` `label` row with default `""`, the `PUBRUN_LABEL` row, the `.pubrun.lock` `run_label` row naming both in-process Python and `pubrun exec` runs, and the new `### Fixed` entry. Pasted dash-check output (Required-tests command 6) ending `exit=1`. Pasted output of Required-tests commands 2, 3, and 4 (summary lines with zero failures, and four mypy `Success` lines covering default, Python 3.10, `win32`, and `darwin`) and of command 7 (no `fail`).
  - Observed evidence:
    - `git diff -U0 -- docs/cli.md docs/configuration.md docs/manifest.md CHANGELOG.md`:
      ```diff
      diff --git a/CHANGELOG.md b/CHANGELOG.md
      index fd058f4..8042c86 100644
      --- a/CHANGELOG.md
      +++ b/CHANGELOG.md
      @@ -26,0 +27 @@ The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).
      +- **`pubrun exec` run-label precedence and lock-file recording.** `pubrun exec` now honors `PUBRUN_LABEL` and `[core].label` (with `--label` taking precedence), sanitizes the resolved label, and writes `run_label` to `.pubrun.lock`, so `pubrun status` shows the label for live and crashed `exec` runs.
      diff --git a/docs/cli.md b/docs/cli.md
      index cfbe050..5dd213d 100644
      --- a/docs/cli.md
      +++ b/docs/cli.md
      @@ -702 +702 @@ pubrun exec [OPTIONS] -- COMMAND [ARGS...]
      -| `--label LABEL` | Set `manifest["run"]["run_label"]` for human-readable run labeling. |
      +| `--label LABEL` | Set `manifest["run"]["run_label"]` and `.pubrun.lock["run_label"]` for human-readable run labeling. Overrides `PUBRUN_LABEL` and `[core].label`. |
      diff --git a/docs/configuration.md b/docs/configuration.md
      index a26499e..ea1f862 100644
      --- a/docs/configuration.md
      +++ b/docs/configuration.md
      @@ -57 +57 @@ Core behaviors governing run initialization and storage.
      -| `label` | string | *(none)* | Optional user-supplied human-readable run label recorded in `manifest["run"]["run_label"]` and `.pubrun.lock["run_label"]` (trimmed and sanitized; blank values are omitted). Overridden by `PUBRUN_LABEL` or `pubrun.start(label="...")`. |
      +| `label` | string | `""` | Optional user-supplied human-readable run label recorded in `manifest["run"]["run_label"]` and `.pubrun.lock["run_label"]` (trimmed and sanitized; blank values are omitted). Overridden by `PUBRUN_LABEL`, `pubrun.start(label="...")`, or `pubrun exec --label`. |
      @@ -435 +435 @@ Controls the lock-free user-level run-root registry (`pubrun roots` and `pubrun
      -| `PUBRUN_LABEL` | Set optional user-supplied `run.run_label` (`[core].label`) for human-readable run labeling. Overridden by `pubrun.start(label="...")`. |
      +| `PUBRUN_LABEL` | Set optional user-supplied `run.run_label` (`[core].label`) for human-readable run labeling. Overridden by `pubrun.start(label="...")` or `pubrun exec --label`. |
      diff --git a/docs/manifest.md b/docs/manifest.md
      index 00b31f4..3965e62 100644
      --- a/docs/manifest.md
      +++ b/docs/manifest.md
      @@ -720 +720 @@ While a run is active, a `.pubrun.lock` JSON file exists in the run directory. I
      -| `run_label` | string | Optional user-supplied human-readable label for the run, omitted when unset; in-process Python runs only. |
      +| `run_label` | string | Optional user-supplied human-readable label for the run, omitted when unset; written by both in-process Python and `pubrun exec` runs. |
      ```
    - Dash check (Required-tests command 6):
      ```text
      exit=1
      ```
    - Required-tests command 2 (`python3 -m pytest tests/test_label_and_tui_parity.py tests/test_exec_runner.py tests/test_exec_cli.py tests/test_exec_consumers.py tests/test_tui_widgets.py tests/test_config.py tests/test_cli.py -q --no-cov -p randomly`):
      ```text
      410 passed in 177.57s (0:02:57)
      ```
    - Full test suite (Required-tests command 3, run through `aw suite --thorough` per driver bounded-worker policy):
      ```text
      6 workers [4376 items]
      ================= 4374 passed, 2 skipped in 168.04s (0:02:48) ==================
      ```
    - Required-tests command 4 (`mypy`, `mypy --python-version 3.10`, `mypy --platform win32`, `mypy --platform darwin`):
      ```text
      Success: no issues found in 95 source files
      Success: no issues found in 95 source files
      Success: no issues found in 95 source files
      Success: no issues found in 95 source files
      ```
    - Required-tests command 7 (`aw sanitize --agent`):
      ```json
      {"schema":"aw.agent/v1","kind":"result","cmd":"check-local-leaks","outcome":"clean","exit":0,"verified":true,"complete":true,"checked":1414,"findings":0,"evidence":["leak-scan"],"next":null}
      ```
  - Result: pass

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

Execution begins only after a human approves this plan (`- Status: approved`). This authoring turn does not execute it.

Execution contract:
1. Precondition: wait for human approval (`- Status: approved`). No blocking open questions exist, and `- Item-Dependencies:` is `none`.
2. Scope fence: `- Scope-Paths:` declares the eight paths this plan changes. If an out-of-scope edit proves necessary, make it and justify it at finalize (`--scope-reason <path>=<why>`). Acknowledge any declared path left unmodified (`--scope-ack`).
3. Validation honesty: run every command in `## Required tests / validation` and paste the actual output into each `V-*` item. Never claim that a check passed without pasting its output. Report skipped tests as skipped.
4. Commit discipline: commit through `aw commit ev5v7m -- <paths>`. Never use `git add -A` or raw `git commit`, and never push without an explicit human instruction.
5. Lifecycle transition: the plan reaches `executed/` through `aw ipd finalize ev5v7m`, never through a hand-run `git mv`. When a runner (`aw oc run` or `aw agy run`) drives execution, the runner finalizes. Otherwise the executor runs it. Finalize only when every `E-*` is `performed`, every `V-*` is `pass`, and `aw ipd lint --phase pre-transition` reports `conforming`.
