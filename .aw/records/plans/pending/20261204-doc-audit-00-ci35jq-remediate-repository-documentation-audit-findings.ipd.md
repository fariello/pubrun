# IPD: Remediate repository documentation audit findings

- Date: 2026-12-04
- Kind: orchestrator
- Concern: A repository-wide `/assess-documentation` audit (run record `.aw/workflow-artifacts/assess-documentation/20261204-004249/`) verified 11 documentation findings against the live codebase (`src/pubrun/`), schemas (`schemas/`), and runnable examples (`examples/`). The highest-harm defects are factual inaccuracies around `[capture.*].depth` behavior, `pubrun meta` depth flags, `src/pubrun/resources/default.toml` inline comments, and `examples/13_hpc_array_meta_ref.py` running `pubrun meta --basic` (which suppresses `packages` in the parent snapshot). Reference completeness gaps include the undocumented `pubrun.reconcile` / `pubrun.reconcile_adapters` plugin API, incomplete `docs/api.md` threading and `pubrun.print()`/`report()`/`artifact()` rules, the undocumented `pubrun exec` non-hydration exception in `meta_ref` hydration, missing `README.md` Quick Start / Troubleshooting / Contributing guidance, and legacy/internal patterns in numbered examples.
- Scope: Four child Implementation Plan Documents (IPDs) in Set `doc-audit` covering all 9 in-scope documentation and example findings (`DOC-01` through `DOC-09`). `DOC-10` (in-product CLI help text in `src/pubrun/__main__.py`) is cross-referenced to `assess-self-documentation` as out of scope for the repository-documentation lens. `DOC-11` (maintainer email split between `CODE_OF_CONDUCT.md`/`CONTRIBUTING.md` and `pyproject.toml`/`CITATION.cff`) is recorded as non-blocking Open Question `OQ-01` pending maintainer confirmation. This orchestrator edits no project file; `- Scope-Paths:` below is the union of the four children's paths.
- Scope-Paths: docs/architecture.md, docs/configuration.md, src/pubrun/resources/default.toml, docs/cli.md, docs/functional_spec.md, docs/api.md, docs/manifest.md, docs/hpc.md, README.md, examples/01_minimal_start_stop.py, examples/02_context_manager.py, examples/03_audit_decorator.py, examples/04_annotate_events.py, examples/05_execution_phases.py, examples/06_subprocess_spy.py, examples/07_file_capture.py, examples/08_diff_engine.py, examples/10_hardware_probe.py, examples/12_external_file_provenance.py, examples/13_hpc_array_meta_ref.py, examples/14_ml_train_eval.py
- Item-Dependencies: none
- Status: to-review
- Work-Kind: chore
- Priority: medium
- Set: doc-audit
- Order: 0
- Highest E allocated: 04
- Author: Antigravity model=Gemini
- Id: ci35jq

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md`, including requirement 12 (diagrams).

## Workflow history

- 2026-12-04 /assess documentation (Antigravity model=Gemini): assessed repository documentation; proposed 4 right-sized child IPDs covering 9 findings (DOC-01 through DOC-09), 1 lens cross-reference (DOC-10), and 1 open question (DOC-11).

## Goal

Bring the repository documentation, shipped default configuration comments, and runnable examples into full factual alignment with the live `pubrun` implementation, close reference-completeness gaps for operators and novices, and verify every link and example end to end. Four child IPDs perform all work:

1. `v1dd6x` (Order 01): Correct factual inaccuracies in capture depth documentation, `pubrun meta` depth documentation, `src/pubrun/resources/default.toml` comments, and cross-document Command-Line Interface (CLI) and environment-variable references (`DOC-01`, `DOC-02` docs, `DOC-04`, `DOC-08`).
2. `tlpmpl` (Order 02): Document the `pubrun.reconcile` / `pubrun.reconcile_adapters` plugin Application Programming Interface (API), complete the `docs/api.md` Threading Model and `print()`/`report()`/`artifact()` behavior, and add the `pubrun exec` `meta_ref` non-hydration rule and missing `File provenance record` table rows (`DOC-03`, `DOC-06`, `DOC-07`).
3. `5om37y` (Order 03): Improve `README.md` onboarding, Troubleshooting, and contributor links, fix `examples/13_hpc_array_meta_ref.py` so it hydrates real package records, align `examples/10_hardware_probe.py` with actual hardware depth behavior, and migrate `examples/06`, `07`, and `12` from legacy `PUBRUN_AUTO_START` to `import pubrun.noauto as pubrun` (`DOC-02` example 13, `DOC-05`, `DOC-09` part 1).
4. `1ms03j` (Order 04): Simplify `run_dir` access across the remaining numbered examples (`01` through `05`, `08`, and `14`) to the public `run_dir` API and execute whole-Set link, example, and test validation (`DOC-09` part 2 and whole-Set verification).

```mermaid
flowchart LR
    A["v1dd6x (Order 01): Depth, meta, default.toml inaccuracies"] --> D["1ms03j (Order 04): Remaining examples + whole-Set validation"]
    B["tlpmpl (Order 02): Reconcile plugin API, API & manifest gaps"] --> D
    C["5om37y (Order 03): README onboarding, troubleshooting & key examples"] --> D
    D --> E["ci35jq (Order 00): Set retired as executed"]
```

## Detailed Implementation Checklist (TODO)

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: write for a modest executor that cannot hold much in its head. Each E-item is one step (one concern, about one file, executable in one focused pass) and its V-item names each unit it covers with its own check; a plan stays at about 5 E-items and 8 work Scope-Paths, else split it into more child plans (guidance, `IPD-Z603`). Accepted execution states: blocked, failed, pending, performed; terminal gate demands 'performed'.

### Task group 1: Confirm child IPD execution in dependency order

- [ ] E-01 CONFIRM `v1dd6x` REACHED `executed`
  - Depends on: none
  - Expected outcome: `.aw/records/plans/executed/20261204-doc-audit-01-v1dd6x-fix-depth-meta-and-default-toml-documentation-inaccuracies.ipd.md` exists with `- Status: executed`.
  - Execution state: pending

- [ ] E-02 CONFIRM `tlpmpl` REACHED `executed`
  - Depends on: none
  - Expected outcome: `.aw/records/plans/executed/20261204-doc-audit-02-tlpmpl-document-reconcile-plugin-api-api-completeness-and-manifest.ipd.md` exists with `- Status: executed`.
  - Execution state: pending

- [ ] E-03 CONFIRM `5om37y` REACHED `executed`
  - Depends on: none
  - Expected outcome: `.aw/records/plans/executed/20261204-doc-audit-03-5om37y-improve-readme-onboarding-troubleshooting-and-key-examples.ipd.md` exists with `- Status: executed`.
  - Execution state: pending

- [ ] E-04 CONFIRM `1ms03j` REACHED `executed`
  - Depends on: E-01, E-02, E-03
  - Expected outcome: `.aw/records/plans/executed/20261204-doc-audit-04-1ms03j-simplify-run-dir-access-in-remaining-numbered-examples.ipd.md` exists with `- Status: executed`.
  - Execution state: pending

## Child IPDs, sequence, and dependencies

| Order | Id | File | What it does | Depends on |
|---|---|---|---|---|
| 01 | `v1dd6x` | `20261204-doc-audit-01-v1dd6x-fix-depth-meta-and-default-toml-documentation-inaccuracies.ipd.md` | Fixes `[capture.*].depth`, `pubrun meta`, `default.toml` inline comments, and spec/config cross-reference inaccuracies (`DOC-01`, `DOC-02` docs, `DOC-04`, `DOC-08`). | none |
| 02 | `tlpmpl` | `20261204-doc-audit-02-tlpmpl-document-reconcile-plugin-api-api-completeness-and-manifest.ipd.md` | Documents `pubrun.reconcile` adapter plugin API, completes `docs/api.md` threading/`print`/`report`/`artifact` rules, and adds `pubrun exec` non-hydration and `File provenance record` fields (`DOC-03`, `DOC-06`, `DOC-07`). | none |
| 03 | `5om37y` | `20261204-doc-audit-03-5om37y-improve-readme-onboarding-troubleshooting-and-key-examples.ipd.md` | Improves `README.md` onboarding, Troubleshooting, and contributor links; fixes `examples/13_hpc_array_meta_ref.py`, `examples/10_hardware_probe.py`, and legacy `PUBRUN_AUTO_START` in `examples/06`, `07`, `12` (`DOC-02` ex 13, `DOC-05`, `DOC-09` part 1). | none |
| 04 | `1ms03j` | `20261204-doc-audit-04-1ms03j-simplify-run-dir-access-in-remaining-numbered-examples.ipd.md` | Simplifies `run_dir` access in `examples/01` through `05`, `08`, and `14`, and runs whole-Set markdown link verification, `examples/verify_all.py`, and regression tests (`DOC-09` part 2 + whole-Set validation). | `executed:v1dd6x`, `executed:tlpmpl`, `executed:5om37y` |

## Completion criteria (the whole Set is done only when)

- Capture depth behavior, `pubrun meta` depth flags, `src/pubrun/resources/default.toml` comments, and CLI/environment-variable docs match the live implementation. Owner: `v1dd6x`
- The `pubrun.reconcile` / `pubrun.reconcile_adapters` plugin API, complete `docs/api.md` threading and I/O rules, `pubrun exec` `meta_ref` non-hydration exception, and `File provenance record` field table are documented. Owner: `tlpmpl`
- `README.md` provides complete novice onboarding, Troubleshooting, and contributor links, `examples/13_hpc_array_meta_ref.py` verifies real hydrated package records, and `examples/06`, `07`, `10`, and `12` reflect current idiomatic API usage. Owner: `5om37y`
- Remaining numbered examples use public `run_dir` access and the whole-Set markdown link check, `examples/verify_all.py`, and `pytest` regression checks pass with zero errors. Owner: `1ms03j`

## Cross-IPD validation

- Whole-repository markdown link and heading-anchor check across `README.md`, `CONTRIBUTING.md`, `CHANGELOG.md`, `docs/`, `benchmarks/`, and `examples/` confirms zero broken links or anchors after all four children complete. Performed by `1ms03j`.
- End-to-end execution of `python3 examples/verify_all.py` and `python3 -m pytest tests/test_examples_smoke.py tests/test_example_minimal_research_workflow.py tests/test_config.py tests/test_cli.py` confirms all edited examples and `default.toml` comments pass without regressions. Performed by `1ms03j`.

## Findings summary (from run record `.aw/workflow-artifacts/assess-documentation/20261204-004249/`)

| ID | Severity | Remediation Risk | Persona | Finding | Owner / Disposition |
|---|---|---|---|---|---|
| `DOC-01` | High | Low | Software Engineer, Novice | Docs claim `[capture.*].depth` (`basic`/`standard`/`deep`) changes capture depth (including GPU clock speeds), but code only checks `"off"` for `hardware`, `resources`, `process`, `host`, `python`, `git`, and `environment`. | `v1dd6x`, `5om37y` |
| `DOC-02` | High | Low | Operator, Novice | `docs/cli.md` omits `pubrun meta` depth matrix (`--basic` suppresses `packages`/`environment`), and `examples/13_hpc_array_meta_ref.py` uses `--basic` so zero packages are captured or hydrated. | `v1dd6x`, `5om37y` |
| `DOC-03` | High | Low | Architect, Operator | `pubrun.reconcile` / `pubrun.reconcile_adapters` plugin API is advertised in four docs but undocumented in `docs/api.md` and `docs/hpc.md`. | `tlpmpl` |
| `DOC-04` | Medium | Low | Software Engineer, Operator | `src/pubrun/resources/default.toml` comments omit `"standard"`/`"deep"` on `non_tty_mode`, claim `allowlist` is unconditionally case-sensitive (it is case-insensitive on Windows), and omit Windows/`XDG_CONFIG_HOME` user config paths. | `v1dd6x` |
| `DOC-05` | Medium | Low | Complete Novice, Operator | `README.md` lacks a Troubleshooting section, omits `pubrun status`/`show` from Quick Start, omits `[tui]`/`[bench]` extras from Installation, omits `CONTRIBUTING.md`/`CODE_OF_CONDUCT.md` links, and has minor wording drift on `minimal-research-workflow` and `--version`. | `5om37y` |
| `DOC-06` | Medium | Low | Software Engineer | `docs/api.md` Threading Model omits 7 public I/O functions, `pubrun.print()` omits `_should_log_pubrun_print` skip/dedup rules, and Section 7 omits `report()`/`artifact()` inactive-run and annotation-event behavior. | `tlpmpl` |
| `DOC-07` | Medium | Low | Software Engineer, Operator | `pubrun exec` `python`/`packages` non-hydration rule in `hydrate_manifest_with_report` is undocumented, and `docs/manifest.md` `File provenance record` table omits `stat`/`realpath`/`sha256` rows. | `tlpmpl`, `v1dd6x` |
| `DOC-08` | Low | Low | Software Engineer, QA | `docs/functional_spec.md` omits `--color` in Sections 11.9 and 11.25 and names hidden alias `pubrun report` in Section 20; `docs/configuration.md` omits standard XDG/Windows env vars from its table. | `v1dd6x` |
| `DOC-09` | Low | Low | Complete Novice, Software Engineer | Examples `06`, `07`, and `12` use legacy `PUBRUN_AUTO_START="false"`, and examples `01` through `14` use private `_run_dir` / `run_tracker` fallbacks instead of public `run_dir`. | `5om37y`, `1ms03j` |
| `DOC-10` | Low | Low | Stakeholder, Software Engineer | In-product `pubrun meta --help` says `"pip dependency snapshot"` instead of `importlib.metadata` and omits 4 hydrating commands. | Out of scope (cross-referenced to `assess-self-documentation`) |
| `DOC-11` | Low | Low | Stakeholder | `CODE_OF_CONDUCT.md` and `CONTRIBUTING.md` list `gfariello@uri.edu` while `pyproject.toml` and `CITATION.cff` list `gfariello@fariel.com`. | Open Question `OQ-01` (no edit without maintainer confirmation) |

## Deferred / out of scope (with reason)

- `DOC-10` (`pubrun meta --help` string in `src/pubrun/__main__.py`): out of scope for the repository-documentation lens (`assess-documentation` explicitly excludes in-product CLI help text and routes it to `assess-self-documentation`). Cross-referenced for a future `/assess-self-documentation` pass.
- `DOC-11` (email split between `gfariello@uri.edu` and `gfariello@fariel.com`): deferred to non-blocking `OQ-01` because changing an intentional institutional governance contact carries Usability/governance risk without explicit maintainer direction.

## Scope check

- Over-scope: none. Every E-item traces directly to a verified documentation or example defect recorded in `.aw/workflow-artifacts/assess-documentation/20261204-004249/findings.csv`.
- Under-scope: none. Every in-scope finding (`DOC-01` through `DOC-09`) is assigned to a specific child IPD, and `1ms03j` owns whole-Set link and example verification.

## Required tests / validation

This orchestrator runs no tests directly. Child `1ms03j` performs the whole-Set markdown link and anchor check, `python3 examples/verify_all.py`, and `python3 -m pytest tests/test_examples_smoke.py tests/test_example_minimal_research_workflow.py tests/test_config.py tests/test_cli.py`, and each child validates its own edits before finalization.

## Open questions

### OQ-01: Is the maintainer email split between `gfariello@uri.edu` and `gfariello@fariel.com` intentional?

- Blocking: no
- Status: open
- Owner: maintainer
- Resolution or deferral rationale: `CODE_OF_CONDUCT.md` and `CONTRIBUTING.md` direct Code of Conduct reports to `gfariello@uri.edu`, while `pyproject.toml` and `CITATION.cff` list `gfariello@fariel.com`. This split may be deliberate (university address for governance reports, personal address for software authorship). No child IPD modifies either address; confirm if you want them unified in a follow-up edit.

## Validation and cross-check (verify before reporting the Set complete)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'. Runtime-demonstration reachability rule: for each `V-*` item demanding the software be observed acting (such as a run, a dispatch, or a transition), name the code path that produces the observation or the sibling `E-*` that creates it, else the demand is UNDER-SCOPE.

- [ ] V-01 validates E-01
  - Required evidence: Confirm `.aw/records/plans/executed/20261204-doc-audit-01-v1dd6x-fix-depth-meta-and-default-toml-documentation-inaccuracies.ipd.md` exists and records `- Status: executed` with all `V-*` items `pass`.
  - Observed evidence:
  - Result: pending

- [ ] V-02 validates E-02
  - Required evidence: Confirm `.aw/records/plans/executed/20261204-doc-audit-02-tlpmpl-document-reconcile-plugin-api-api-completeness-and-manifest.ipd.md` exists and records `- Status: executed` with all `V-*` items `pass`.
  - Observed evidence:
  - Result: pending

- [ ] V-03 validates E-03
  - Required evidence: Confirm `.aw/records/plans/executed/20261204-doc-audit-03-5om37y-improve-readme-onboarding-troubleshooting-and-key-examples.ipd.md` exists and records `- Status: executed` with all `V-*` items `pass`.
  - Observed evidence:
  - Result: pending

- [ ] V-04 validates E-04
  - Required evidence: Confirm `.aw/records/plans/executed/20261204-doc-audit-04-1ms03j-simplify-run-dir-access-in-remaining-numbered-examples.ipd.md` exists and records `- Status: executed` with all `V-*` items `pass`, including whole-Set link and example suite output.
  - Observed evidence:
  - Result: pending

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

Human approval is required before executing this Set or any of its child IPDs (optionally review with `/plan-review` first). This workflow (`/assess-documentation`) proposes plans only and does not execute them. When all four children (`v1dd6x`, `tlpmpl`, `5om37y`, `1ms03j`) reach `executed/`, the runner or maintainer retires this Order-0 orchestrator to `.aw/records/plans/executed/` as the post-gate lifecycle transition via `aw ipd finalize` (or runner Set retirement).
