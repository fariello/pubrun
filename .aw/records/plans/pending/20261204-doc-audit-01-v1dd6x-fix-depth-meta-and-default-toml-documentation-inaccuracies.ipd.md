# IPD: Fix depth, meta, and default.toml documentation inaccuracies

- Date: 2026-12-04
- Kind: child
- Concern: Repository documentation and the shipped `default.toml` template contain factual inaccuracies verified against `src/pubrun/`: (1) `docs/architecture.md` (Section 11), `docs/functional_spec.md` (Section 6), `docs/configuration.md` (`[capture.hardware]` and `[capture.resources]`), and `src/pubrun/resources/default.toml` imply that `[capture.*].depth` values (`basic`, `standard`, `deep`) implement progressive capture tiers such as GPU clock queries, whereas `src/pubrun/capture/hardware.py::get_hardware` and `src/pubrun/tracker.py` check only `depth == "off"` (and `hardware.py` also honors `enabled = false`, undocumented in `docs/configuration.md`); (2) `docs/cli.md` (`pubrun meta`) and `docs/functional_spec.md` (Section 11.5) omit what `--basic`, `--standard`, and `--deep` actually include or suppress (`src/pubrun/report/meta_snapshot.py::_DEPTH_CAPTURE_OVERRIDES`); (3) `src/pubrun/resources/default.toml` comments omit `"standard"`/`"deep"` on `[console].non_tty_mode`, claim `[capture.environment].allowlist` is unconditionally case-sensitive (Windows is case-insensitive), and omit `$XDG_CONFIG_HOME` / `%APPDATA%` on user config; (4) `docs/functional_spec.md` omits `--color` in Sections 11.9 and 11.25, names hidden alias `pubrun report` in Section 20, and omits the `pubrun exec` `python`/`packages` non-hydration rule in Section 18.3; and (5) `docs/configuration.md` omits standard XDG/Windows environment variables (`XDG_CONFIG_HOME`, `XDG_DATA_HOME`, `XDG_STATE_HOME`, `APPDATA`, `LOCALAPPDATA`) from its Environment Variables table.
- Scope: Correct these factual inaccuracies and cross-doc omissions across `docs/architecture.md`, `docs/configuration.md`, `src/pubrun/resources/default.toml`, `docs/cli.md`, and `docs/functional_spec.md`. No Python runtime code changes.
- Scope-Paths: docs/architecture.md, docs/configuration.md, src/pubrun/resources/default.toml, docs/cli.md, docs/functional_spec.md
- Item-Dependencies: none
- Status: to-review
- Work-Kind: chore
- Priority: high
- Set: doc-audit
- Order: 1
- Highest E allocated: 05
- Author: Antigravity model=Gemini
- Id: v1dd6x

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md`, including requirement 12 (diagrams).

## Workflow history

- 2026-12-04 /assess documentation (Antigravity model=Gemini): assessed; proposed 5 accuracy fixes covering DOC-01, DOC-02 (docs), DOC-04, DOC-07 (functional spec), and DOC-08.

## Goal

Eliminate verified factual inaccuracies in capture-depth docs, `pubrun meta` CLI docs, shipped `default.toml` comments, and cross-doc CLI/environment-variable tables so every statement matches the current `pubrun` implementation.

## Detailed Implementation Checklist (TODO)

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: write for a modest executor that cannot hold much in its head. Each E-item is one step (one concern, about one file, executable in one focused pass) and its V-item names each unit it covers with its own check; a plan stays at about 5 E-items and 8 work Scope-Paths, else split it into more child plans (guidance, `IPD-Z603`). Accepted execution states: blocked, failed, pending, performed; terminal gate demands 'performed'.

### Task group 1: Correct capture depth, meta snapshot, and default.toml inaccuracies

- [ ] E-01 Update `docs/architecture.md` Section 11 (`## 11. Progressive Depth Model`) so it states honestly where `off` / `basic` / `standard` / `deep` actually differ (`[console].capture_mode`, `pubrun meta`, `pubrun show`, and `pubrun diff`) versus per-category `[capture.*].depth` keys where only `"off"` disables capture and specific flags such as `[capture.hardware].capture_gpu_clock_speed` or `[capture.packages].mode` control detail.
  - Depends on: none
  - Expected outcome: `docs/architecture.md` Section 11 no longer claims `[capture.hardware].depth = "deep"` triggers GPU clock speed queries or that non-`off` `[capture.*].depth` values differ across `hardware`/`resources`/`process`/`host`/`python`/`git`.
  - Execution state: pending

- [ ] E-02 Update `docs/configuration.md` to: (a) document `enabled` (default `true`, not listed in `default.toml`, matching `process`/`host`/`python`/`git`) and state that only `"off"` changes `[capture.hardware].depth` behavior in `### [capture.hardware]`; (b) state that only `"off"` changes `[capture.resources].depth` behavior in `### [capture.resources]`; and (c) add `XDG_CONFIG_HOME`, `XDG_DATA_HOME`, `XDG_STATE_HOME`, `APPDATA`, and `LOCALAPPDATA` to `## Environment Variables` (matching `docs/functional_spec.md` Section 10.3 and `src/pubrun/completion.py`).
  - Depends on: none
  - Expected outcome: `docs/configuration.md` accurately documents `[capture.hardware]`, `[capture.resources]`, and all OS/XDG environment variables read by `pubrun`.
  - Execution state: pending

- [ ] E-03 Update comments in `src/pubrun/resources/default.toml` (copied verbatim by `pubrun init` and `pubrun --create-config`) to: (a) list all five accepted `[console].non_tty_mode` values (`"inherit"`, `"off"`, `"basic"`, `"standard"`, `"deep"`) matching `src/pubrun/capture/console.py::_NON_TTY_MODES`; (b) state that `[capture.environment].allowlist` glob matching is case-sensitive on POSIX and case-insensitive on Windows (`win32`), matching `src/pubrun/capture/environment.py::get_environment`; (c) clarify in `[capture]` and `[capture.hardware]` comments that only `"off"` suppresses capture on `depth`-only sections while specific keys (`capture_gpu_clock_speed`, `mode`, `scope`, `level`) control detail; and (d) note `$XDG_CONFIG_HOME/pubrun/config.toml` and Windows `%APPDATA%\pubrun\config.toml` alongside `~/.config/pubrun/config.toml` in the header resolution-order comment.
  - Depends on: none
  - Expected outcome: `src/pubrun/resources/default.toml` remains valid TOML, passes existing config tests, and has zero comments contradicting runtime code.
  - Execution state: pending

- [ ] E-04 Update `docs/cli.md` `### meta: Global Environment Snapshot` to add an Options table (`--out`, `--basic`, `--standard`, `--deep`) and a concise matrix showing exactly what each depth captures or suppresses per `src/pubrun/report/meta_snapshot.py::_DEPTH_CAPTURE_OVERRIDES` (specifically calling out that `--basic` sets `packages` and `environment` to `"off"`, `--standard` uses `top-level-installed` + `filtered`, and `--deep` (default) uses `full-environment` + `filtered` + `capture_gpu_clock_speed = true`).
  - Depends on: none
  - Expected outcome: A user reading `docs/cli.md` for `pubrun meta` knows what each flag captures and will not run `--basic` expecting parent package hydration.
  - Execution state: pending

- [ ] E-05 Synchronize `docs/functional_spec.md` with the runtime capture, hydration, and CLI behavior across Sections 6 (`[capture.*].depth` checks only `"off"`), 11.5 (`pubrun meta` depth matrix), 11.9 and 11.25 (add `--color` alongside `--no-color`), 18.3 (`pubrun exec` `python`/`packages` non-hydration rule per `src/pubrun/report/utils.py::hydrate_manifest_with_report`), and 20 (name `pubrun show` with hidden alias `report`).
  - Depends on: none
  - Expected outcome: `docs/functional_spec.md` matches the live implementation and sibling reference docs.
  - Execution state: pending

## Project conventions discovered (Step 0)

- Guiding principles live in `docs/architecture.md` Section 22 (`Guiding Principles and Design Decisions`), emphasizing honest documentation, zero required dependencies on Python 3.11+, and bounded diagnostics.
- User-facing prose must contain no Unicode em dashes (`U+2014`) or en dashes (`U+2013`), per `AGENTS.md`.
- Cite code by symbol (`module.function`) or quoted content string, never by bare line numbers (advisory `IPD-C801`).
- `src/pubrun/resources/default.toml` is parsed at runtime by `src/pubrun/config.py::load_default_config` and copied verbatim by `pubrun init` and `pubrun --create-config`.

## Findings

| ID | Severity | Remediation Risk | Persona | Evidence | Proposed Action |
|---|---|---|---|---|---|
| `DOC-01` | High | Low | Software Engineer, Novice | `src/pubrun/capture/hardware.py::get_hardware` checks only `enabled is False or depth == "off"`; `src/pubrun/tracker.py` checks only `res_cfg.get("depth", "off") != "off"`. Yet `docs/architecture.md` Section 11 and `docs/functional_spec.md` Section 6 claim `deep` enables slow queries such as GPU clock speed, and `docs/configuration.md` omits `"off"`-only notes for `hardware`/`resources` and omits `[capture.hardware].enabled`. | `E-01`, `E-02`, `E-03`, `E-05` |
| `DOC-02` (docs) | High | Low | Operator, Novice | `src/pubrun/report/meta_snapshot.py::_DEPTH_CAPTURE_OVERRIDES` suppresses `packages` and `environment` under `--basic`, yet `docs/cli.md` and `docs/functional_spec.md` Section 11.5 have no depth breakdown table. | `E-04`, `E-05` |
| `DOC-04` | Medium | Low | Software Engineer, Operator | `src/pubrun/resources/default.toml` comments omit `"standard"`/`"deep"` for `non_tty_mode` (vs `src/pubrun/capture/console.py::_NON_TTY_MODES`), state `allowlist` is unconditionally case-sensitive (vs `src/pubrun/capture/environment.py::get_environment`), and omit Windows/`XDG_CONFIG_HOME` user config paths. | `E-03` |
| `DOC-07` (spec) | Medium | Low | Software Engineer, Operator | `src/pubrun/report/utils.py::hydrate_manifest_with_report` skips hydrating `python` and `packages` for `pubrun exec` runs (`entrypoint_type == "exec"`), omitted in `docs/functional_spec.md` Section 18.3. | `E-05` |
| `DOC-08` | Low | Low | Software Engineer, QA | `docs/functional_spec.md` Sections 11.9 and 11.25 omit `--color` and Section 20 names `pubrun report` instead of `pubrun show`; `docs/configuration.md` omits `XDG_*`/`APPDATA`/`LOCALAPPDATA` env vars. | `E-02`, `E-05` |

## Proposed changes (ordered, validatable)

1. `docs/architecture.md` (`E-01`, Remediation Risk: Low): Rewrite Section 11 to state accurately where `basic`/`standard`/`deep` are distinct tiers vs where `[capture.*].depth` only checks `"off"`.
2. `docs/configuration.md` (`E-02`, Remediation Risk: Low): Document `[capture.hardware].enabled`, clarify `"off"`-only `depth` on `hardware` and `resources`, and add OS/XDG env vars to `## Environment Variables`.
3. `src/pubrun/resources/default.toml` (`E-03`, Remediation Risk: Low): Fix inline comments for `non_tty_mode`, `allowlist`, `[capture]`/`[capture.hardware]` depth, and header user-config paths without changing any default values.
4. `docs/cli.md` (`E-04`, Remediation Risk: Low): Add options table and `--basic`/`--standard`/`--deep` capture matrix to `### meta: Global Environment Snapshot`.
5. `docs/functional_spec.md` (`E-05`, Remediation Risk: Low): Synchronize Sections 6, 11.5, 11.9, 11.25, 18.3, and 20 with runtime code and sibling docs.

## Deferred / out of scope (with reason)

- In-product `pubrun meta --help` text (`src/pubrun/__main__.py`): out of scope for the repository-documentation lens; cross-referenced to `assess-self-documentation` in orchestrator `ci35jq`.
- `examples/10_hardware_probe.py` and `examples/13_hpc_array_meta_ref.py`: handled in child `5om37y`.

## Scope check

- Over-scope: none. Only comments in `src/pubrun/resources/default.toml` and four markdown reference files are modified; zero runtime logic or default values change.
- Under-scope: none. Every finding assigned to this child has an explicit E-item and falsifiable V-item.

## Required tests / validation

- Run `python3 -m pytest tests/test_config.py tests/test_show_config.py tests/test_cli.py` to confirm `src/pubrun/resources/default.toml` parses cleanly with unchanged defaults and all config/CLI assertions pass.
- Verify zero Unicode em/en dashes (`U+2014`/`U+2013`) were introduced in any edited file.
- Verify every edited file's claims against `src/pubrun/capture/hardware.py::get_hardware`, `src/pubrun/capture/console.py::_NON_TTY_MODES`, `src/pubrun/capture/environment.py::get_environment`, `src/pubrun/report/meta_snapshot.py::_DEPTH_CAPTURE_OVERRIDES`, and `src/pubrun/report/utils.py::hydrate_manifest_with_report`.

## Spec / documentation sync

This plan directly synchronizes `docs/architecture.md`, `docs/configuration.md`, `docs/cli.md`, `docs/functional_spec.md`, and `src/pubrun/resources/default.toml` with the existing implementation; no behavior changes.

## Open questions

None (non-blocking email question `OQ-01` is tracked on orchestrator `ci35jq`).

## Validation and cross-check (verify before reporting done)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'. Runtime-demonstration reachability rule: for each `V-*` item demanding the software be observed acting (such as a run, a dispatch, or a transition), name the code path that produces the observation or the sibling `E-*` that creates it, else the demand is UNDER-SCOPE.

- [ ] V-01 validates E-01
  - Required evidence: Diff of `docs/architecture.md` Section 11 confirming it distinguishes true tiered surfaces (`[console].capture_mode`, `pubrun meta`, `pubrun show`, `pubrun diff`) from `"off"`-only `[capture.*].depth` keys and states that GPU clock speed is controlled by `capture_gpu_clock_speed`, plus zero em/en dashes in the edited section.
  - Observed evidence:
  - Result: pending

- [ ] V-02 validates E-02
  - Required evidence: Diff of `docs/configuration.md` confirming `[capture.hardware]` documents `enabled` and `"off"`-only `depth`, `[capture.resources]` documents `"off"`-only `depth`, and `## Environment Variables` documents `XDG_CONFIG_HOME`, `XDG_DATA_HOME`, `XDG_STATE_HOME`, `APPDATA`, and `LOCALAPPDATA`, plus zero em/en dashes.
  - Observed evidence:
  - Result: pending

- [ ] V-03 validates E-03
  - Required evidence: Diff of `src/pubrun/resources/default.toml` confirming all four comment fixes with zero key/default value changes, plus pasted passing output of `python3 -m pytest tests/test_config.py tests/test_show_config.py`.
  - Observed evidence:
  - Result: pending

- [ ] V-04 validates E-04
  - Required evidence: Diff of `docs/cli.md` `### meta: Global Environment Snapshot` confirming `--out`, `--basic`, `--standard`, and `--deep` are documented accurately against `src/pubrun/report/meta_snapshot.py::_DEPTH_CAPTURE_OVERRIDES`, plus zero em/en dashes.
  - Observed evidence:
  - Result: pending

- [ ] V-05 validates E-05
  - Required evidence: Diff of `docs/functional_spec.md` confirming Sections 6, 11.5, 11.9, 11.25, 18.3, and 20 match `hardware.py`, `meta_snapshot.py`, `utils.py`, and `docs/cli.md`, plus pasted check showing zero em/en dashes across all five edited files.
  - Observed evidence:
  - Result: pending

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

Human approval is required before executing this plan (optionally run `/plan-review` first). Follow the agent execution contract: run `aw ipd begin` before edits, commit only files modified for this plan through `aw commit v1dd6x -- <paths>`, paste actual validation command outputs into `Observed evidence:`, and complete the terminal lifecycle transition via `aw ipd finalize` once every `E-*` is `performed` and every `V-*` is `pass`.
