---
id: 93ton-fej55
status: reviewed
---
<!-- aw-managed: metadata lives in .aw/records/meta/93ton-fej55.jsonl; use `aw show 93ton-fej55`; agents read .aw/AGENT_QUICKSTART.md -->
# IPD: Fix depth, meta, and default.toml documentation inaccuracies

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md`, including requirement 12 (diagrams).

## Concern

Repository documentation and the shipped Tom's Obvious Minimal Language (TOML) template (`src/pubrun/resources/default.toml`) contain five factual inaccuracies and omissions verified against `src/pubrun/`:

1. **Capture depth tiers:** `docs/architecture.md#10. Capture Categories`, `docs/architecture.md#11. Progressive Depth Model`, `docs/functional_spec.md#5.1 Implemented Categories`, `docs/functional_spec.md#6. Profiles`, `docs/configuration.md` (`### \`[capture.hardware]\``, `### \`[capture.resources]\``, and `### \`[capture.environment]\``), and `src/pubrun/resources/default.toml` imply that `[capture.*].depth` values (`basic`, `standard`, `deep`) implement progressive capture tiers such as Graphics Processing Unit (GPU) clock queries. In code, `src/pubrun/capture/hardware.py::get_hardware`, `src/pubrun/capture/environment.py::get_environment`, `src/pubrun/capture/git.py::get_git`, `src/pubrun/capture/host.py::get_host`, `src/pubrun/capture/process.py::get_process_info`, `src/pubrun/capture/python_runtime.py::get_python_runtime`, `src/pubrun/tracker.py::Run.__init__`, and `src/pubrun/exec_wrapper/runner.py::run_exec` treat only `depth == "off"` as distinct (`hardware.py` also honors `enabled = false`, undocumented in `docs/configuration.md`, while `tracker.py::Run.__init__` checks `depth == "off"` to skip spawning the background `pubrun-hw` thread).
2. **`pubrun meta` depth flags:** `docs/cli.md` (`### \`meta\`: Global Environment Snapshot`) and `docs/functional_spec.md#11.5 Global Context Generation (\`meta\`)` omit what `--basic`, `--standard`, and `--deep` include or suppress per `src/pubrun/report/meta_snapshot.py::_DEPTH_CAPTURE_OVERRIDES`.
3. **Shipped `default.toml` comments:** Inline comments in `src/pubrun/resources/default.toml` omit `"standard"` and `"deep"` on `[console].non_tty_mode`, claim `[capture.environment].allowlist` is unconditionally case-sensitive (Windows is case-insensitive), use `capture={"hardware": {"depth": "deep"}}` in the header example, imply `"basic"`/`"standard"` differ from `"deep"` under `[capture.hardware]`, and omit `$XDG_CONFIG_HOME` and `%APPDATA%` on user home config.
4. **Functional specification CLI and hydration drift:** `docs/functional_spec.md` omits `--color` in Sections 11.9 and 11.25, omits `XDG_DATA_HOME` (and completion uses of `XDG_CONFIG_HOME`/`LOCALAPPDATA`) in Section 10.3, omits the `pubrun exec` `python`/`packages` non-hydration rule in Section 18.3, and names hidden alias `pubrun report` instead of `pubrun show` in Section 20.
5. **Configuration environment variables table:** `docs/configuration.md#Environment Variables` omits standard X Desktop Group (XDG) and Windows environment variables (`XDG_CONFIG_HOME`, `XDG_DATA_HOME`, `XDG_STATE_HOME`, `APPDATA`, and `LOCALAPPDATA`).

## Scope

Correct these factual inaccuracies and cross-document omissions across five declared files: `docs/architecture.md`, `docs/configuration.md`, `src/pubrun/resources/default.toml`, `docs/cli.md`, and `docs/functional_spec.md`. Make no Python runtime code changes and change no TOML keys or default values.

```mermaid
erDiagram
    RUNTIME_CAPTURE ||--o{ DOCS_ARCHITECTURE_MD : governs
    RUNTIME_CAPTURE ||--o{ DOCS_CONFIGURATION_MD : governs
    RUNTIME_CAPTURE ||--o{ DEFAULT_TOML : governs
    RUNTIME_CAPTURE ||--o{ DOCS_FUNCTIONAL_SPEC_MD : governs
    META_AND_CLI_CODE ||--o{ DOCS_CLI_MD : governs
    META_AND_CLI_CODE ||--o{ DOCS_FUNCTIONAL_SPEC_MD : governs
    CONFIG_AND_COMPLETION_CODE ||--o{ DOCS_CONFIGURATION_MD : governs
    CONFIG_AND_COMPLETION_CODE ||--o{ DEFAULT_TOML : governs
    CONFIG_AND_COMPLETION_CODE ||--o{ DOCS_FUNCTIONAL_SPEC_MD : governs
```

## Goal

Eliminate verified factual inaccuracies in capture-depth documentation, `pubrun meta` Command-Line Interface (CLI) documentation, shipped `default.toml` comments, and cross-document CLI and environment-variable tables so every statement matches the current `pubrun` implementation.

## Detailed Implementation Checklist (TODO)

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: write for a modest executor that cannot hold much in its head. Each E-item is one step (one concern, about one file, executable in one focused pass) and its V-item names each unit it covers with its own check; a plan stays at about 5 E-items and 8 work Scope-Paths, else split it into more child plans (guidance, `IPD-Z603`). Accepted execution states: blocked, failed, pending, performed; terminal gate demands 'performed'.

### Task group 1: Correct capture depth, meta snapshot, and default.toml inaccuracies

- [ ] E-01 Update `docs/architecture.md#10. Capture Categories` and `docs/architecture.md#11. Progressive Depth Model` so they state accurately where `off`, `basic`, `standard`, and `deep` differ (`[console].capture_mode`, `pubrun meta`, `pubrun show`, and `pubrun diff`) versus per-category `[capture.*].depth` keys where only `"off"` disables capture (`hardware`, `resources`, `process`, `host`, `python`, `git`, and `environment`; `hardware`/`git`/`process`/`host`/`python` also honor `enabled = false`) and dedicated keys such as `[capture.hardware].capture_gpu_clock_speed`, `[capture.packages].mode`, `[capture.resources].scope`, and `[capture.file_io].level` control detail.
  - Depends on: none
  - Expected outcome: `docs/architecture.md#10. Capture Categories` and `docs/architecture.md#11. Progressive Depth Model` align with each other, no longer claim `[capture.hardware].depth = "deep"` triggers GPU clock speed queries, and no longer imply that non-`"off"` `[capture.*].depth` values differ across `hardware`, `resources`, `process`, `host`, `python`, `git`, or `environment`.
  - Execution state: pending

- [ ] E-02 Update `docs/configuration.md` to: (a) under `### \`[capture.hardware]\``, document `enabled` (bool, default `true`, not listed in `default.toml`, matching `process`/`host`/`python`/`git`, noting that both `enabled = false` and `depth = "off"` suppress the `hardware` section with `capture_state.status = "suppressed"` while `depth = "off"` also skips spawning the background `pubrun-hw` thread per `src/pubrun/tracker.py::Run.__init__`), and state that only `"off"` changes `[capture.hardware].depth` behavior while every other value captures the same fields; (b) under `### \`[capture.resources]\``, state that only `"off"` changes `[capture.resources].depth` behavior (`src/pubrun/tracker.py::Run.__init__` and `src/pubrun/exec_wrapper/runner.py::run_exec`) while every other value enables background resource sampling identically; (c) under `### \`[capture.environment]\``, clarify that every non-`"off"` value of `depth` behaves identically; and (d) add `XDG_CONFIG_HOME`, `XDG_DATA_HOME`, `XDG_STATE_HOME`, `APPDATA`, and `LOCALAPPDATA` to `docs/configuration.md#Environment Variables` matching `src/pubrun/config.py::get_global_config_dir`, `src/pubrun/completion.py::default_install_path`, and `src/pubrun/roots.py`.
  - Depends on: none
  - Expected outcome: `docs/configuration.md` accurately documents `[capture.hardware]`, `[capture.resources]`, `[capture.environment].depth`, and all operating-system and XDG environment variables read by `pubrun`.
  - Execution state: pending

- [ ] E-03 Update comments only in `src/pubrun/resources/default.toml` (copied verbatim by `pubrun init` and `pubrun --create-config`) to: (a) list all five accepted `[console].non_tty_mode` values (`"inherit"`, `"off"`, `"basic"`, `"standard"`, `"deep"`) matching `src/pubrun/capture/console.py::_NON_TTY_MODES`; (b) state that `[capture.environment].allowlist` glob matching is case-sensitive on Portable Operating System Interface (POSIX) systems and case-insensitive on Windows (`win32`), matching `src/pubrun/capture/environment.py::get_environment`; (c) clarify in the header API example (replacing `capture={"hardware": {"depth": "deep"}}` with a real detail key such as `capture={"hardware": {"capture_gpu_clock_speed": True}}` or `capture={"packages": {"mode": "full-environment"}}`), `[capture]`, and `[capture.hardware]` comments that only `"off"` suppresses capture on `depth`-only sections while specific keys (`capture_gpu_clock_speed`, `mode`, `scope`, `level`) control detail; and (d) note `$XDG_CONFIG_HOME/pubrun/config.toml` and Windows `%APPDATA%\pubrun\config.toml` alongside `~/.config/pubrun/config.toml` in the header resolution-order comment.
  - Depends on: none
  - Expected outcome: `src/pubrun/resources/default.toml` remains valid TOML with identical parsed keys and default values, passes existing configuration and CLI tests, and contains zero comments contradicting runtime code.
  - Execution state: pending

- [ ] E-04 Update `docs/cli.md` (`### \`meta\`: Global Environment Snapshot`) to add an Options table (`--out`, `--basic`, `--standard`, `--deep`) and a concise capture matrix showing exactly what each depth captures or suppresses per `src/pubrun/report/meta_snapshot.py::_DEPTH_CAPTURE_OVERRIDES`: `--basic` sets `packages` and `environment` to `"off"` (suppressed), `git.check_dirty = false`, and `hardware.capture_gpu_clock_speed = false`; `--standard` uses `packages.mode = "top-level-installed"`, `environment.mode = "filtered"`, `git.check_dirty = true`, and `hardware.capture_gpu_clock_speed = false`; `--deep` (default) uses `packages.mode = "full-environment"`, `environment.mode = "filtered"` (still redacted, never `"full"`, because the snapshot is shared with child runs), `git.check_dirty = true`, and `hardware.capture_gpu_clock_speed = true`; all three capture `host` and `python`.
  - Depends on: none
  - Expected outcome: A user reading `docs/cli.md` for `pubrun meta` sees every option and exact per-depth capture matrix and will not run `--basic` expecting parent package hydration.
  - Execution state: pending

- [ ] E-05 Synchronize `docs/functional_spec.md` with live capture, hydration, environment-variable, and CLI behavior across: (a) `docs/functional_spec.md#5.1 Implemented Categories` and `docs/functional_spec.md#6. Profiles` (`[capture.*].depth` checks only `"off"`, and only `capture_gpu_clock_speed` is active under `[capture.hardware]` while the other three GPU/CPU flags are reserved); (b) `docs/functional_spec.md#10.3 Supported Environment Variables` (add `XDG_DATA_HOME` for bash/zsh completion install paths and note `XDG_CONFIG_HOME`/`LOCALAPPDATA` completion paths per `src/pubrun/completion.py::default_install_path`); (c) `docs/functional_spec.md#11.5 Global Context Generation (\`meta\`)` (add the `--basic`/`--standard`/`--deep` capture matrix matching `src/pubrun/report/meta_snapshot.py::_DEPTH_CAPTURE_OVERRIDES`); (d) `docs/functional_spec.md#11.9 Semantic Differ (\`diff\`)` and `docs/functional_spec.md#11.25 Global CLI Options and Aliases` (add `--color` alongside `--no-color`, stating last-flag-wins precedence and that `--color` forces ANSI color even when piped or `NO_COLOR` is set except on `--json`/`--jsonl` `stdout`, per `src/pubrun/__main__.py::_preprocess_argv_with_color` and `src/pubrun/__main__.py::_apply_global_flags`); (e) `docs/functional_spec.md#18.3 Hydration Rules` (add the `pubrun exec` `python`/`packages` non-hydration rule when `invocation.entrypoint_type == "exec"` and the child section is `"suppressed"`, per `src/pubrun/report/utils.py::hydrate_manifest_with_report`); and (f) `docs/functional_spec.md#20. Failure Behavior` (name `pubrun show` with hidden alias `report` instead of bare `pubrun report`).
  - Depends on: none
  - Expected outcome: `docs/functional_spec.md` matches the live implementation and sibling reference docs across all updated sections.
  - Execution state: pending

## Project conventions discovered (Step 0)

- Guiding principles live in `docs/architecture.md#22. Guiding Principles and Design Decisions`, emphasizing honest documentation, zero required dependencies on Python 3.11+, and bounded diagnostics.
- User-facing prose must contain no Unicode em dashes (`U+2014`) or en dashes (`U+2013`), per `AGENTS.md`.
- Cite code by symbol (`path::Symbol`, `path::Class.method`, `path::CONSTANT`) and Markdown sections by exact heading (`path#Heading text`) or quoted text (`` `path` "text" ``), never by bare line numbers (`IPD-C801`).
- `src/pubrun/resources/default.toml` is parsed at runtime by `src/pubrun/config.py::load_default_config` and copied verbatim by `pubrun init` and `pubrun --create-config`.
- Sibling child plans in Set `doc-audit` edit disjoint files (`67wop-pik16` edits `docs/api.md`, `docs/manifest.md`, `docs/hpc.md`; `95yaf-vir94` edits `README.md` and `examples/`); `96jag-qus13` runs after `93ton-fej55` completes.

## Findings

| ID | Severity | Remediation Risk | Persona | Evidence | Proposed Action |
|---|---|---|---|---|---|
| `DOC-01` | High | Low | Software Engineer, Novice | `src/pubrun/capture/hardware.py::get_hardware` checks only `enabled is False or depth == "off"`; `src/pubrun/tracker.py::Run.__init__` checks only `hw_depth == "off"` and `res_cfg.get("depth", "off") != "off"`; `src/pubrun/capture/environment.py::get_environment` checks only `mode == "off" or cfg.get("depth") == "off"`. Yet `docs/architecture.md#10. Capture Categories`, `docs/architecture.md#11. Progressive Depth Model`, `docs/functional_spec.md#5.1 Implemented Categories`, and `docs/functional_spec.md#6. Profiles` imply progressive capture tiers such as GPU clock queries, and `docs/configuration.md` omits `"off"`-only notes for `hardware`, `resources`, and `environment` as well as `[capture.hardware].enabled`. | `E-01`, `E-02`, `E-03`, `E-05` |
| `DOC-02` (docs) | High | Low | Operator, Novice | `src/pubrun/report/meta_snapshot.py::_DEPTH_CAPTURE_OVERRIDES` suppresses `packages` and `environment` and disables `git.check_dirty` under `--basic`, yet `docs/cli.md` (`### \`meta\`: Global Environment Snapshot`) and `docs/functional_spec.md#11.5 Global Context Generation (\`meta\`)` lack a depth breakdown table. | `E-04`, `E-05` |
| `DOC-04` | Medium | Low | Software Engineer, Operator | `src/pubrun/resources/default.toml` comments omit `"standard"` and `"deep"` for `non_tty_mode` (`src/pubrun/capture/console.py::_NON_TTY_MODES`), state `allowlist` is unconditionally case-sensitive (`src/pubrun/capture/environment.py::get_environment`), use `capture={"hardware": {"depth": "deep"}}` in the header example, imply `"deep"` differs under `[capture.hardware]`, and omit Windows/`XDG_CONFIG_HOME` user config paths (`src/pubrun/config.py::get_global_config_dir`). | `E-03` |
| `DOC-07` (spec) | Medium | Low | Software Engineer, Operator | `src/pubrun/report/utils.py::hydrate_manifest_with_report` skips hydrating `python` and `packages` for `pubrun exec` runs (`entrypoint_type == "exec"` when child status is `"suppressed"`), omitted in `docs/functional_spec.md#18.3 Hydration Rules`. | `E-05` |
| `DOC-08` | Low | Low | Software Engineer, QA | `docs/functional_spec.md` Sections 11.9 and 11.25 omit `--color` (`src/pubrun/__main__.py::_preprocess_argv_with_color`, `_apply_global_flags`), Section 10.3 omits `XDG_DATA_HOME` (`src/pubrun/completion.py::default_install_path`), and Section 20 names `pubrun report` instead of `pubrun show`; `docs/configuration.md#Environment Variables` omits `XDG_CONFIG_HOME`, `XDG_DATA_HOME`, `XDG_STATE_HOME`, `APPDATA`, and `LOCALAPPDATA`. | `E-02`, `E-05` |

## Proposed changes (ordered, validatable)

1. `docs/architecture.md` (`E-01`, Remediation Risk: Low): Update Section 10 (`Capture Categories`) and rewrite Section 11 (`Progressive Depth Model`) to distinguish true tiered surfaces (`[console].capture_mode`, `pubrun meta`, `pubrun show`, `pubrun diff`) from `"off"`-only `[capture.*].depth` keys.
2. `docs/configuration.md` (`E-02`, Remediation Risk: Low): Document `[capture.hardware].enabled` (including the `depth == "off"` background-thread distinction), clarify `"off"`-only `depth` on `hardware`, `resources`, and `environment`, and add OS/XDG environment variables to `## Environment Variables`.
3. `src/pubrun/resources/default.toml` (`E-03`, Remediation Risk: Low): Fix inline comments for `non_tty_mode`, `allowlist`, header example and user-config paths, and `[capture]`/`[capture.hardware]` depth without changing any TOML keys or default values.
4. `docs/cli.md` (`E-04`, Remediation Risk: Low): Add an options table and `--basic`/`--standard`/`--deep` capture matrix to `### \`meta\`: Global Environment Snapshot`.
5. `docs/functional_spec.md` (`E-05`, Remediation Risk: Low): Synchronize Sections 5.1, 6, 10.3, 11.5, 11.9, 11.25, 18.3, and 20 with runtime code and sibling reference docs.

## Deferred / out of scope (with reason)

- In-product `pubrun meta --help` text (`src/pubrun/__main__.py`): out of scope for the repository-documentation lens; cross-referenced to `assess-self-documentation` in orchestrator `59qut-giv82`.
  - Carrier: 51fef-vuv84
- `examples/10_hardware_probe.py` and `examples/13_hpc_array_meta_ref.py`: handled in child `95yaf-vir94` (if `95yaf-vir94` reaches `executed/` before this plan finalizes, replace `- Carrier: 95yaf-vir94` with `- Carrier-Evidence: <executed path>` per `.aw/system/workflows/templates/plans-README.md`).
  - Carrier: 95yaf-vir94

## Scope check

- Over-scope: none. Only comments in `src/pubrun/resources/default.toml` and four markdown reference files are modified; zero runtime logic, TOML keys, or default values change.
- Under-scope: none. Every finding assigned to this child (plus internal contradictions in `docs/architecture.md#10. Capture Categories`, `docs/functional_spec.md#5.1 Implemented Categories`, and `docs/functional_spec.md#10.3 Supported Environment Variables` within the same five files) has an explicit E-item and falsifiable V-item.

## Required tests / validation

- Run `python3 -m pytest tests/test_config.py tests/test_show_config.py tests/test_cli.py` and paste the actual output to confirm `src/pubrun/resources/default.toml` parses cleanly with unchanged defaults and all config/CLI assertions pass.
- Confirm `git diff src/pubrun/resources/default.toml` modifies only `#` comment lines and leaves the parsed `tomllib.loads` mapping identical before and after the edit.
- Run a deterministic Unicode dash check over all five edited files and paste the output confirming zero matches for `U+2013` or `U+2014`:
  `python3 -c 'import pathlib; files = ["docs/architecture.md", "docs/configuration.md", "src/pubrun/resources/default.toml", "docs/cli.md", "docs/functional_spec.md"]; hits = [(f, i) for f in files for i, l in enumerate(pathlib.Path(f).read_text(encoding="utf-8").splitlines(), 1) if "\u2013" in l or "\u2014" in l]; print("dash_hits:", hits); assert not hits'`
- Verify every edited file's claims against `src/pubrun/capture/hardware.py::get_hardware`, `src/pubrun/tracker.py::Run.__init__`, `src/pubrun/exec_wrapper/runner.py::run_exec`, `src/pubrun/capture/console.py::_NON_TTY_MODES`, `src/pubrun/capture/environment.py::get_environment`, `src/pubrun/config.py::get_global_config_dir`, `src/pubrun/completion.py::default_install_path`, `src/pubrun/roots.py`, `src/pubrun/report/meta_snapshot.py::_DEPTH_CAPTURE_OVERRIDES`, `src/pubrun/report/utils.py::hydrate_manifest_with_report`, and `src/pubrun/__main__.py::_preprocess_argv_with_color` / `_apply_global_flags`.

## Spec / documentation sync

This plan directly synchronizes `docs/architecture.md`, `docs/configuration.md`, `docs/cli.md`, `docs/functional_spec.md`, and `src/pubrun/resources/default.toml` with the existing implementation; no runtime behavior changes. Sibling child `67wop-pik16` covers `docs/api.md`, `docs/manifest.md`, and `docs/hpc.md`.

## Open questions

None. (Orchestrator `59qut-giv82`'s separate non-blocking email question `OQ-01` was resolved by the maintainer on 2026-12-06 and is tracked in backlog item `64gab-kis86`.)

## Validation and cross-check (verify before reporting done)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'. Runtime-demonstration reachability rule: for each `V-*` item demanding the software be observed acting (such as a run, a dispatch, or a transition), name the code path that produces the observation or the sibling `E-*` that creates it, else the demand is UNDER-SCOPE.

- [ ] V-01 validates E-01
  - Required evidence: Diff of `docs/architecture.md#10. Capture Categories` and `docs/architecture.md#11. Progressive Depth Model` confirming both sections align, distinguish true tiered surfaces (`[console].capture_mode`, `pubrun meta`, `pubrun show`, `pubrun diff`) from `"off"`-only `[capture.*].depth` keys, and state that GPU clock speed is controlled by `capture_gpu_clock_speed`, plus zero em/en dashes in the edited sections.
  - Observed evidence:
  - Result: pending

- [ ] V-02 validates E-02
  - Required evidence: Diff of `docs/configuration.md` confirming `### \`[capture.hardware]\`` documents `enabled` (including the `depth == "off"` background-thread distinction) and `"off"`-only `depth`, `### \`[capture.resources]\`` and `### \`[capture.environment]\`` document `"off"`-only `depth`, and `docs/configuration.md#Environment Variables` documents `XDG_CONFIG_HOME`, `XDG_DATA_HOME`, `XDG_STATE_HOME`, `APPDATA`, and `LOCALAPPDATA`, plus zero em/en dashes.
  - Observed evidence:
  - Result: pending

- [ ] V-03 validates E-03
  - Required evidence: Diff of `src/pubrun/resources/default.toml` confirming all four comment fixes (header example/user-config paths, `non_tty_mode`, `allowlist`, and `[capture]`/`[capture.hardware]` depth) touch `#` comment lines only with zero key or default-value changes, plus pasted passing output of `python3 -m pytest tests/test_config.py tests/test_show_config.py tests/test_cli.py`.
  - Observed evidence:
  - Result: pending

- [ ] V-04 validates E-04
  - Required evidence: Diff of `docs/cli.md` (`### \`meta\`: Global Environment Snapshot`) confirming `--out`, `--basic`, `--standard`, and `--deep` (including `packages`, `environment` redaction, `git.check_dirty`, `hardware.capture_gpu_clock_speed`, `host`, and `python`) match `src/pubrun/report/meta_snapshot.py::_DEPTH_CAPTURE_OVERRIDES`, plus zero em/en dashes.
  - Observed evidence:
  - Result: pending

- [ ] V-05 validates E-05
  - Required evidence: Diff of `docs/functional_spec.md` confirming Sections 5.1, 6, 10.3, 11.5, 11.9, 11.25, 18.3, and 20 match `hardware.py`, `tracker.py`, `completion.py`, `meta_snapshot.py`, `__main__.py`, `utils.py`, and `docs/cli.md`, plus pasted output of the Unicode dash check confirming `dash_hits: []` across all five edited files.
  - Observed evidence:
  - Result: pending

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

Human approval is required before executing this plan (status must be `approved` via `aw ipd set approved 93ton-fej55 --by-human`; no blocking open questions remain). Follow the agent execution contract:

- **Scope fence:** Declared `scope_paths` (`aw show 93ton-fej55`) are `docs/architecture.md`, `docs/configuration.md`, `src/pubrun/resources/default.toml`, `docs/cli.md`, and `docs/functional_spec.md`. Keep edits within those paths; if an out-of-scope edit is required or a declared path needs no edit, justify it via `--scope-reason` or `--scope-ack` at finalize rather than stopping over a scope question (stop only for a genuinely unsafe condition such as an unresolvable concurrent-edit conflict or absent prerequisite symbols).
- **Honesty rule:** You MUST execute every required validation command and paste the actual runner output into `Observed evidence:`; never claim unrun test passes or checks.
- **Commits and push:** Commit only files modified for this plan through `aw commit 93ton-fej55 -- <paths>` (never `git add -A` or `git commit -a`). Never push without explicit human instruction.
- **Lifecycle transition:** When running under `aw oc run` or `aw agy run`, the runner owns `aw ipd begin` and `aw ipd finalize`. When executing directly without a runner, run `aw ipd begin` before edits and complete the terminal transition via `aw ipd finalize` once every `E-*` is `performed` and every `V-*` is `pass` (never hand-run `git mv` to `executed/`).
