---
id: 59qut-giv82
status: reviewed
---
<!-- aw-managed: metadata lives in .aw/records/meta/59qut-giv82.jsonl; use `aw show 59qut-giv82`; agents read .aw/AGENT_QUICKSTART.md -->
# IPD: Remediate repository documentation audit findings

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md`, including requirement 12 (diagrams).

## Concern

A repository-wide `/assess-documentation` audit (originating local run `20261204-004249`, whose `.aw/workflow-artifacts/` directory is gitignored and local-only per `.aw/.gitignore`) verified 11 documentation findings against the live codebase (`src/pubrun/`), schemas (`schemas/`), and runnable examples (`examples/`). The highest-harm defects are factual inaccuracies around `[capture.*].depth` behavior, `pubrun meta` depth flags, `src/pubrun/resources/default.toml` inline comments, and `examples/13_hpc_array_meta_ref.py` calling `pubrun meta --basic` (which suppresses `packages` in the parent snapshot).

Reference-completeness and onboarding gaps include:

- The undocumented `pubrun.reconcile` / `pubrun.reconcile_adapters` plugin Application Programming Interface (API).
- Incomplete `docs/api.md` threading and `pubrun.print()`/`report()`/`artifact()` rules.
- The undocumented `pubrun exec` non-hydration exception in `meta_ref` hydration and ten missing `File provenance record` table rows in `docs/manifest.md`.
- Missing `README.md` Quick Start, Troubleshooting, and Contributing guidance, plus legacy or internal patterns in numbered examples.

## Scope

Four child Implementation Plan Documents (IPDs) in Set `doc-audit` cover all 9 in-scope documentation and example findings (`DOC-01` through `DOC-09`). `DOC-10` (in-product Command-Line Interface (CLI) help text in `src/pubrun/__main__.py::meta_parser`) is out of scope for the repository-documentation lens, cross-referenced to `assess-self-documentation`, and carried by open backlog item `51fef-vuv84`. `DOC-11` (maintainer email split between `CODE_OF_CONDUCT.md`/`CONTRIBUTING.md` and `pyproject.toml`/`CITATION.cff`) was recorded as non-blocking Open Question `OQ-01`, resolved by the maintainer on 2026-12-06 (`Make everything use gfariello@uri.edu for now`), and remains out of scope for Set `doc-audit` with open backlog item `64gab-kis86` carrying the follow-up edit. This orchestrator edits no project file; its declared `scope_paths` in `.aw/records/meta/59qut-giv82.jsonl` (inspected with `aw show 59qut-giv82`) are the exact 21-path union of the four children's disjoint `scope_paths`.

## Goal

Bring the repository documentation, shipped default configuration comments, and runnable examples into full factual alignment with the live `pubrun` implementation, close reference-completeness gaps for operators and novices, and verify every link and example end to end. Four child IPDs perform all work:

1. `93ton-fej55` (Order 01): Correct factual inaccuracies in capture depth documentation, `pubrun meta` depth documentation, `src/pubrun/resources/default.toml` comments, `docs/functional_spec.md` `pubrun exec` hydration rules, and cross-document CLI and environment-variable references (`DOC-01`, `DOC-02` docs, `DOC-04`, `DOC-07` spec, `DOC-08`).
2. `67wop-pik16` (Order 02): Document the `pubrun.reconcile` / `pubrun.reconcile_adapters` plugin API, complete the `docs/api.md#Threading Model` and `print()`/`report()`/`artifact()` behavior, and add the `pubrun exec` `meta_ref` non-hydration rule and ten missing `File provenance record` table rows (`DOC-03`, `DOC-06`, `DOC-07`).
3. `95yaf-vir94` (Order 03): Improve `README.md` onboarding, Troubleshooting, and contributor links, fix `examples/13_hpc_array_meta_ref.py` so it hydrates real package records, align `examples/10_hardware_probe.py` with actual hardware depth behavior, and migrate `examples/06`, `07`, and `12` from legacy `PUBRUN_AUTO_START` to `import pubrun.noauto as pubrun` (`DOC-01` ex 10, `DOC-02` ex 13, `DOC-05`, `DOC-09` part 1).
4. `96jag-qus13` (Order 04): Simplify `run_dir` access across the remaining numbered examples (`01` through `05`, `08`, and `14`) to the public `run_dir` API and execute whole-Set link, dash-hygiene, legacy-pattern, example, and test validation (`DOC-09` part 2 and whole-Set verification).

```mermaid
flowchart LR
    A["93ton-fej55 (Order 01): Depth, meta, default.toml inaccuracies"] --> D["96jag-qus13 (Order 04): Remaining examples + whole-Set validation"]
    B["67wop-pik16 (Order 02): Reconcile plugin API, API & manifest gaps"] --> D
    C["95yaf-vir94 (Order 03): README onboarding, troubleshooting & key examples"] --> D
    D --> E["59qut-giv82 (Order 00): Set retired as executed"]
```

## Detailed Implementation Checklist (TODO)

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: write for a modest executor that cannot hold much in its head. Each E-item is one step (one concern, about one file, executable in one focused pass) and its V-item names each unit it covers with its own check; a plan stays at about 5 E-items and 8 work Scope-Paths, else split it into more child plans (guidance, `IPD-Z603`). Accepted execution states: blocked, failed, pending, performed; terminal gate demands 'performed'.

### Task group 1: Confirm child IPD execution in dependency order

- [ ] E-01 CONFIRM 93ton-fej55 REACHED executed
  - Depends on: none
  - Expected outcome: `.aw/records/plans/executed/20261204-doc-audit-01-93ton-fej55-fix-depth-meta-and-default-toml-documentation-inaccuracies.ipd.md` exists with YAML front matter `status: executed` and `aw show 93ton-fej55` reporting `status executed`.
  - Execution state: pending

- [ ] E-02 CONFIRM 67wop-pik16 REACHED executed
  - Depends on: none
  - Expected outcome: `.aw/records/plans/executed/20261204-doc-audit-02-67wop-pik16-document-reconcile-plugin-api-api-completeness-and-manifest.ipd.md` exists with YAML front matter `status: executed` and `aw show 67wop-pik16` reporting `status executed`.
  - Execution state: pending

- [ ] E-03 CONFIRM 95yaf-vir94 REACHED executed
  - Depends on: none
  - Expected outcome: `.aw/records/plans/executed/20261204-doc-audit-03-95yaf-vir94-improve-readme-onboarding-troubleshooting-and-key-examples.ipd.md` exists with YAML front matter `status: executed` and `aw show 95yaf-vir94` reporting `status executed`.
  - Execution state: pending

- [ ] E-04 CONFIRM 96jag-qus13 REACHED executed
  - Depends on: E-01, E-02, E-03
  - Expected outcome: `.aw/records/plans/executed/20261204-doc-audit-04-96jag-qus13-simplify-run-dir-access-in-remaining-numbered-examples.ipd.md` exists with YAML front matter `status: executed` and `aw show 96jag-qus13` reporting `status executed`.
  - Execution state: pending

## Child IPDs, sequence, and dependencies

| Order | Id | File | What it does | Depends on |
|---|---|---|---|---|
| 01 | `93ton-fej55` | `20261204-doc-audit-01-93ton-fej55-fix-depth-meta-and-default-toml-documentation-inaccuracies.ipd.md` | Fixes `[capture.*].depth`, `pubrun meta`, `default.toml` inline comments, `docs/functional_spec.md` hydration rules, and spec/config cross-reference inaccuracies (`DOC-01`, `DOC-02` docs, `DOC-04`, `DOC-07` spec, `DOC-08`). | none |
| 02 | `67wop-pik16` | `20261204-doc-audit-02-67wop-pik16-document-reconcile-plugin-api-api-completeness-and-manifest.ipd.md` | Documents `pubrun.reconcile` adapter plugin API, completes `docs/api.md` threading/`print`/`report`/`artifact` rules, and adds `pubrun exec` non-hydration and ten `File provenance record` fields (`DOC-03`, `DOC-06`, `DOC-07`). | none |
| 03 | `95yaf-vir94` | `20261204-doc-audit-03-95yaf-vir94-improve-readme-onboarding-troubleshooting-and-key-examples.ipd.md` | Improves `README.md` onboarding, Troubleshooting, and contributor links; fixes `examples/13_hpc_array_meta_ref.py`, `examples/10_hardware_probe.py`, and legacy `PUBRUN_AUTO_START` in `examples/06`, `07`, `12` (`DOC-01` ex 10, `DOC-02` ex 13, `DOC-05`, `DOC-09` part 1). | none |
| 04 | `96jag-qus13` | `20261204-doc-audit-04-96jag-qus13-simplify-run-dir-access-in-remaining-numbered-examples.ipd.md` | Simplifies `run_dir` access in `examples/01` through `05`, `08`, and `14`, and runs whole-Set markdown link/anchor verification, Set-wide Unicode dash hygiene, legacy-pattern verification, `examples/verify_all.py`, and regression tests (`DOC-09` part 2 + whole-Set validation). | `executed:93ton-fej55`, `executed:67wop-pik16`, `executed:95yaf-vir94` |

## Completion criteria (the whole Set is done only when)

- Capture depth behavior, `pubrun meta` depth flags, `src/pubrun/resources/default.toml` comments, `docs/functional_spec.md` hydration rules, and CLI/environment-variable docs match the live implementation. Owner: `93ton-fej55`
- The `pubrun.reconcile` / `pubrun.reconcile_adapters` plugin API, complete `docs/api.md` threading and input/output (I/O) rules, `pubrun exec` `meta_ref` non-hydration exception, and complete `File provenance record` field table are documented. Owner: `67wop-pik16`
- `README.md` provides complete novice onboarding, Troubleshooting, and contributor links, `examples/13_hpc_array_meta_ref.py` verifies real hydrated package records, and `examples/06`, `07`, `10`, and `12` reflect current idiomatic API usage. Owner: `95yaf-vir94`
- Remaining numbered examples use public `run_dir` access and the whole-Set markdown link/anchor check, Set-wide Unicode dash check, legacy-pattern check, `examples/verify_all.py`, and `pytest` regression checks pass with zero errors. Owner: `96jag-qus13`

## Cross-IPD validation

- Whole-project markdown link and heading-anchor check across all tracked project `.md` files (excluding `.aw/`, `.agents/`, `.claude/`, and `.opencode/`) confirms zero broken links or anchors after all four children complete. Performed by `96jag-qus13`.
- Set-wide Unicode em/en dash check across all nine Set-edited user-facing files (`README.md`, `docs/architecture.md`, `docs/configuration.md`, `docs/cli.md`, `docs/functional_spec.md`, `docs/api.md`, `docs/manifest.md`, `docs/hpc.md`, `src/pubrun/resources/default.toml`) and whole-examples legacy-pattern check (`_run_dir`, `run_tracker`, `PUBRUN_AUTO_START`) across all `examples/[0-9]*.py` confirm zero hits. Performed by `96jag-qus13`.
- End-to-end execution of `python3 examples/verify_all.py` and `python3 -m pytest tests/test_examples_smoke.py tests/test_example_minimal_research_workflow.py tests/test_config.py tests/test_show_config.py tests/test_cli.py` confirms all edited examples and `src/pubrun/resources/default.toml` comments pass without regressions. Performed by `96jag-qus13`.

## Findings summary (from run record `.aw/workflow-artifacts/assess-documentation/20261204-004249/`)

Provenance note: `.aw/workflow-artifacts/` is gitignored and local-only (`.aw/.gitignore`); every finding below is independently verified against the tracked codebase, `schemas/manifest.schema.json`, and the four reviewed child plans (`93ton-fej55`, `67wop-pik16`, `95yaf-vir94`, `96jag-qus13`).

| ID | Severity | Remediation Risk | Persona | Finding | Owner / Disposition |
|---|---|---|---|---|---|
| `DOC-01` | High | Low | Software Engineer, Novice | Docs claim `[capture.*].depth` (`basic`/`standard`/`deep`) changes capture depth (including Graphics Processing Unit (GPU) clock speeds), but code only checks `"off"` for `hardware`, `resources`, `process`, `host`, `python`, `git`, and `environment`. | `93ton-fej55`, `95yaf-vir94` |
| `DOC-02` | High | Low | Operator, Novice | `docs/cli.md` omits `pubrun meta` depth matrix (`--basic` suppresses `packages`/`environment`), and `examples/13_hpc_array_meta_ref.py` uses `--basic` so zero packages are captured or hydrated. | `93ton-fej55`, `95yaf-vir94` |
| `DOC-03` | High | Low | Architect, Operator | `pubrun.reconcile` / `pubrun.reconcile_adapters` plugin API is advertised in four docs but undocumented in `docs/api.md` and `docs/hpc.md`. | `67wop-pik16` |
| `DOC-04` | Medium | Low | Software Engineer, Operator | `src/pubrun/resources/default.toml` comments omit `"standard"`/`"deep"` on `non_tty_mode`, claim `allowlist` is unconditionally case-sensitive (it is case-insensitive on Windows), and omit Windows/`XDG_CONFIG_HOME` user config paths. | `93ton-fej55` |
| `DOC-05` | Medium | Low | Complete Novice, Operator | `README.md` lacks a Troubleshooting section, omits `pubrun status`/`show` from Quick Start, omits `[tui]`/`[bench]` extras from Installation, omits `CONTRIBUTING.md`/`CODE_OF_CONDUCT.md` links, and has minor wording drift on `minimal-research-workflow` and `--version`. | `95yaf-vir94` |
| `DOC-06` | Medium | Low | Software Engineer | `docs/api.md#Threading Model` omits 7 public I/O functions, `pubrun.print()` omits `src/pubrun/core.py::_should_log_pubrun_print` skip/dedup rules, and `docs/api.md` Section 7 omits `report()`/`artifact()` inactive-run and annotation-event behavior. | `67wop-pik16` |
| `DOC-07` | Medium | Low | Software Engineer, Operator | `pubrun exec` `python`/`packages` non-hydration rule in `src/pubrun/report/utils.py::hydrate_manifest_with_report` is undocumented, and `docs/manifest.md` (`### File provenance record (\`$defs.file_provenance_record\`)`) omits ten `stat`/`realpath`/`sha256` fields. | `67wop-pik16`, `93ton-fej55` |
| `DOC-08` | Low | Low | Software Engineer, Quality Assurance (QA) | `docs/functional_spec.md#11.9 Semantic Differ (\`diff\`)` and `docs/functional_spec.md#11.25 Global CLI Options and Aliases` omit `--color`, `docs/functional_spec.md#20. Failure Behavior` names hidden alias `pubrun report`, and `docs/configuration.md#Environment Variables` omits standard X Desktop Group (XDG) and Windows env vars. | `93ton-fej55` |
| `DOC-09` | Low | Low | Complete Novice, Software Engineer | Examples `06`, `07`, and `12` use legacy `PUBRUN_AUTO_START="false"`, and examples `01` through `14` use private `_run_dir` / `run_tracker` fallbacks instead of public `run_dir`. | `95yaf-vir94`, `96jag-qus13` |
| `DOC-10` | Low | Low | Stakeholder, Software Engineer | In-product `pubrun meta --help` (`src/pubrun/__main__.py::meta_parser`) says `"pip dependency snapshot"` instead of `importlib.metadata` and omits 4 hydrating commands. | Out of scope (cross-referenced to `assess-self-documentation`; carrier `51fef-vuv84`) |
| `DOC-11` | Low | Low | Stakeholder | `CODE_OF_CONDUCT.md` and `CONTRIBUTING.md` list `gfariello@uri.edu` while `pyproject.toml` and `CITATION.cff` list `gfariello@fariel.com`. | Open Question `OQ-01` (resolved 2026-12-06: use `gfariello@uri.edu`; follow-up carried by `64gab-kis86`) |

## Deferred / out of scope (with reason)

- `DOC-10` (`pubrun meta --help` string in `src/pubrun/__main__.py::meta_parser`): out of scope for the repository-documentation lens (`assess-documentation` explicitly excludes in-product CLI help text and routes it to `assess-self-documentation`). Tracked in `.aw/records/backlog/open/20261205-metahelpdoc-01-51fef-vuv84-pubrun-meta-help-text.backlog.md`.
  - Carrier: 51fef-vuv84
- `DOC-11` (email split between `gfariello@uri.edu` and `gfariello@fariel.com`): out of scope for Set `doc-audit`; non-blocking `OQ-01` was resolved by the maintainer on 2026-12-06 (`Make everything use gfariello@uri.edu for now`), and the follow-up edit is tracked in `.aw/records/backlog/open/20261205-maintemail-01-64gab-kis86-maintainer-email-split.backlog.md`.
  - Carrier: 64gab-kis86

## Scope check

- Over-scope: none. Every E-item traces directly to the verified documentation and example defects documented across the four reviewed child plans (`93ton-fej55`, `67wop-pik16`, `95yaf-vir94`, `96jag-qus13`) and originating audit run `20261204-004249`.
- Under-scope: none. Every in-scope finding (`DOC-01` through `DOC-09`) is assigned to a specific child IPD, and `96jag-qus13` owns whole-Set link, dash-hygiene, legacy-pattern, example, and regression test verification.

## Required tests / validation

This orchestrator runs no tests directly. Child `96jag-qus13` performs the whole-project markdown link and anchor check, Set-wide Unicode dash check, whole-examples legacy-pattern check, `python3 examples/verify_all.py`, and `python3 -m pytest tests/test_examples_smoke.py tests/test_example_minimal_research_workflow.py tests/test_config.py tests/test_show_config.py tests/test_cli.py`, and each child validates its own edits before finalization.

## Open questions

### OQ-01: Keep the two maintainer email addresses split by purpose, or unify them to one address?

- Blocking: no
- Status: resolved
- Owner: maintainer
- Carrier: 64gab-kis86
- Subject and purpose: Four repository files publish a maintainer email address for `pubrun`. Two community-governance documents (`CODE_OF_CONDUCT.md` and `CONTRIBUTING.md`) tell contributors where to report Code of Conduct violations, and two package and academic-citation metadata files (`pyproject.toml` and `CITATION.cff`) identify the software author.
- Current situation: `CODE_OF_CONDUCT.md` (Enforcement) and `CONTRIBUTING.md` (Code of conduct) list `gfariello@uri.edu`. `pyproject.toml` (`[project].authors`) and `CITATION.cff` (`authors`, alongside affiliation `University of Rhode Island`) list `gfariello@fariel.com`. None of the four child plans in Set `doc-audit` modifies any email address. This question does not block `doc-audit` execution (`Blocking: no`) and is tracked for follow-up in backlog item `64gab-kis86`.
- Decision: Choose whether the split between `gfariello@uri.edu` (governance reports) and `gfariello@fariel.com` (package and citation authorship) is intentional, or whether a follow-up edit should unify all four files onto one address. Your choice determines whether backlog item `64gab-kis86` is closed with no file edits or executed as a small contact-update change.
- Options and consequences: (1) Keep the current split (`gfariello@uri.edu` for governance reports; `gfariello@fariel.com` for package and citation authorship): changes no files and closes `64gab-kis86` as intentional; Code of Conduct reports stay in the university inbox while PyPI and Zenodo metadata stay on the personal address. (2) Unify all four files to `gfariello@fariel.com`: updates `CODE_OF_CONDUCT.md` and `CONTRIBUTING.md` via `64gab-kis86`; gives contributors one personal contact independent of university affiliation and stops routing conduct reports to the university inbox. (3) Unify all four files to `gfariello@uri.edu`: updates `pyproject.toml` and `CITATION.cff` via `64gab-kis86`; aligns package and citation metadata with the University of Rhode Island affiliation on future PyPI and Zenodo releases, but ties published software-authorship email to an institutional account.
- Recommendation: Option 1 (keep the current split), strength: weak. `CHANGELOG.md` records an earlier pass that aligned PyPI and `CITATION.cff` author metadata onto `gfariello@fariel.com`, which is consistent with keeping institutional governance reports separate. The recommendation is weak because repository history does not prove whether `CODE_OF_CONDUCT.md` and `CONTRIBUTING.md` were intentionally left on `gfariello@uri.edu` or missed during that alignment.
- Uncertainty: Whether you want Code of Conduct reports routed to your university account (for institutional oversight or inbox separation) or to a personal address you control long-term, and whether both addresses are actively monitored.
- Resolution or deferral rationale: Deferred to non-blocking backlog item `64gab-kis86` awaiting maintainer choice among Options 1-3 above. RESOLVED 2026-12-06 by maintainer via aw agy run pre-flight: Make everything use gfariello@uri.edu for now.

## Validation and cross-check (verify before reporting the Set complete)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'. Runtime-demonstration reachability rule: for each `V-*` item demanding the software be observed acting (such as a run, a dispatch, or a transition), name the code path that produces the observation or the sibling `E-*` that creates it, else the demand is UNDER-SCOPE.

- [ ] V-01 validates E-01
  - Required evidence: Confirm `.aw/records/plans/executed/20261204-doc-audit-01-93ton-fej55-fix-depth-meta-and-default-toml-documentation-inaccuracies.ipd.md` exists, YAML front matter and `aw show 93ton-fej55` report `status: executed`, and all `V-*` items in `93ton-fej55` record `Result: pass`.
  - Observed evidence:
  - Result: pending

- [ ] V-02 validates E-02
  - Required evidence: Confirm `.aw/records/plans/executed/20261204-doc-audit-02-67wop-pik16-document-reconcile-plugin-api-api-completeness-and-manifest.ipd.md` exists, YAML front matter and `aw show 67wop-pik16` report `status: executed`, and all `V-*` items in `67wop-pik16` record `Result: pass`.
  - Observed evidence:
  - Result: pending

- [ ] V-03 validates E-03
  - Required evidence: Confirm `.aw/records/plans/executed/20261204-doc-audit-03-95yaf-vir94-improve-readme-onboarding-troubleshooting-and-key-examples.ipd.md` exists, YAML front matter and `aw show 95yaf-vir94` report `status: executed`, and all `V-*` items in `95yaf-vir94` record `Result: pass`.
  - Observed evidence:
  - Result: pending

- [ ] V-04 validates E-04
  - Required evidence: Confirm `.aw/records/plans/executed/20261204-doc-audit-04-96jag-qus13-simplify-run-dir-access-in-remaining-numbered-examples.ipd.md` exists, YAML front matter and `aw show 96jag-qus13` report `status: executed`, and all `V-*` items in `96jag-qus13` record `Result: pass` (including pasted outputs for whole-project link/anchor validation, Set-wide Unicode dash validation, whole-examples legacy-pattern validation, `examples/verify_all.py`, and all five `pytest` modules).
  - Observed evidence:
  - Result: pending

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

Human approval is required before executing this Set or any of its child IPDs (status must be `approved` via `aw ipd set approved <id6> --by-human`; `OQ-01` is resolved and no blocking open questions remain on this orchestrator or any child). Follow the agent execution contract:

- **Scope fence:** This orchestrator edits no project files. Its declared `scope_paths` (`aw show 59qut-giv82`) are the 21-path union of the four children's disjoint `scope_paths`. Each child keeps edits within its own declared `scope_paths`, justifying any required out-of-scope edit or unmodified declared path via `--scope-reason` or `--scope-ack` at finalize rather than stopping over a scope question (stop only for a genuinely unsafe condition such as an unresolvable concurrent-edit conflict or absent prerequisite symbols).
- **Honesty rule:** Each child MUST execute every required validation command and paste the actual runner output into `Observed evidence:`; never claim unrun checks or passes.
- **Commits and push:** Each child commits only files modified for its plan through `aw commit <child-id6> -- <paths>` (never `git add -A` or `git commit -a`). Never push or tag without explicit human instruction.
- **Lifecycle transition:** This orchestrator is not agent-executed. When all four children (`93ton-fej55`, `67wop-pik16`, `95yaf-vir94`, `96jag-qus13`) reach `executed/` on disk, the runner (`aw oc run` or `aw agy run`) retires `59qut-giv82` to `.aw/records/plans/executed/`; outside a runner, a maintainer completes the terminal transition via `aw ipd finalize 59qut-giv82`. Never hand-roll `git mv` to `executed/`.
