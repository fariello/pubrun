# IPD: Remediate documentation drift found by the 2026-11-30 documentation assessment

- Date: 2026-11-30
- Kind: orchestrator
- Concern: The 2026-11-30 `/assess documentation` run at `HEAD` `2d7c8c3` verified 63 documentation findings (3 High, 10 Medium, 50 Low) across `README.md`, the `docs/` references, `CHANGELOG.md`, the examples, and a few docstrings. The three High findings can cost a user data or a log without warning: the `README.md` comment on `pubrun clean --older-than 7d --yes` says it removes completed runs when it removes every non-running run, failed and crashed ones included (CLI-01); `console=` passed to `pubrun.start()` or `@audit_run()` under the default auto import mode leaves console capture off (API-01); and under that mode one `pubrun.stop()` does not finalize the run (API-02).
- Scope: Coordination of eight child plans (`wjwssz`, `0q73e8`, `mwjvg3`, `p577gc`, `pymiot`, `th06j4`, `n853vh`, `ykopkz`), split by file area, that carry every verified documentation-only fix. This orchestrator changes no product code, tests, or documentation.
- Scope-Paths: .aw/records/plans/pending/20261130-a1130-docs-00-236ru9-remediate-documentation-drift-found-by-the-2026-11-30-docume.ipd.md
- Item-Dependencies: executed:wjwssz, executed:0q73e8, executed:mwjvg3, executed:p577gc, executed:pymiot, executed:th06j4, executed:n853vh, executed:ykopkz
- Status: executed
- Readiness: go-pending-approval
- Review-Depth: orchestrator
- Coverage: pass
- Coverage-Fingerprint: 16688af5ded7843244256e99cf8319f906772a2a00ed6c79a10cc5ccebbcea4b
- Coverage-Checked: 2026-12-01 by uri/its_direct/pt3-claude-opus-5.5-1m-us
- Work-Kind: chore
- Priority: medium
- Set: a1130-docs
- Order: 0
- Highest E allocated: 08
- Author: OpenCode Claude Opus 5.5
- Id: 236ru9

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md`, including requirement 12 (diagrams).

## Workflow history

- 2026-12-02 executed (aw agy run model=Gemini-4-Neon-High): RETIRED as the orchestrator rollup step of a runner Set completion, not executed by an agent: every child of Set a1130-docs reached executed, so the runner (run run-20261202T202345Z-2800730) retired this Order-0 plan as bookkeeping. Its own E-*/V-* items were NOT performed; the runner superseded them by enforcing the ordering, the isolation and the per-child merge gate. Justifying children: wjwssz, 0q73e8, mwjvg3, p577gc, pymiot, th06j4, n853vh, ykopkz.
- 2026-12-02 approved (aw set): status set to approved
- 2026-12-01 /plan-review (Antigravity / Gemini 4 Neon (High)): APPROVE WITH REVISIONS APPLIED; PR-001..PR-005
- 2026-12-01 coverage pass (aw oc run): fingerprint 16688af5ded7, model uri/its_direct/pt3-claude-opus-5.5-1m-us
- 2026-12-01 review progress (Antigravity / Gemini 4 Neon (High)): fixed PR-002..PR-004; halted at IPD-S408 coverage-fail and escalated blocking OQ-02 (PR-001) for human scope decision on TODO.md migration
- 2026-12-01 coverage fail (aw oc run): fingerprint 4f79e428ce11, model uri/its_direct/pt3-claude-opus-5.5-1m-us
- 2026-12-01 to-review (aw set): Authored from /assess documentation
- 2026-12-01 coverage pass (aw oc run): fingerprint b1870011e9d4, model uri/its_direct/pt3-claude-opus-5.5-1m-us
- 2026-11-30 /assess documentation (OpenCode Claude Opus 5.5): assessed at `2d7c8c3`; proposed 8 disjoint child plans (38 execution items) for 63 verified documentation findings.
- 2026-11-30 draft (OpenCode Claude Opus 5.5): created.

## Goal

Bring the repository's documentation back into agreement with the shipped code, so a user who follows a documented command, Application Programming Interface (API) call, or configuration key gets the documented result. Eight child Implementation Plan Documents (IPDs) split the work by file so each stays small, and no two children edit the same file.

### Set dependency architecture

The children have no edges between them; each depends only on the code as it is. The orchestrator retires once all eight reach `executed`.

```mermaid
flowchart TD
    C1["01 wjwssz: README, CONTRIBUTING, bug issue template, CITATION.cff"]
    C2["02 0q73e8: docs/cli.md"]
    C3["03 mwjvg3: docs/configuration.md, default.toml comments"]
    C4["04 p577gc: docs/api.md, core.start docstring"]
    C5["05 pymiot: docs/manifest.md"]
    C6["06 th06j4: architecture, functional spec, HPC, performance, design records"]
    C7["07 n853vh: CHANGELOG.md"]
    C8["08 ykopkz: example expected outputs, intake docstring"]
    ORCH["00 236ru9: orchestrator retirement"]

    C1 --> ORCH
    C2 --> ORCH
    C3 --> ORCH
    C4 --> ORCH
    C5 --> ORCH
    C6 --> ORCH
    C7 --> ORCH
    C8 --> ORCH
```

## Detailed Implementation Checklist (TODO)


> Its own E-*/V-* items were NOT performed; the runner superseded them by enforcing the ordering, the isolation and the per-child merge gate.

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: write for a modest executor that cannot hold much in its head. Each E-item is one step (one concern, about one file, executable in one focused pass) and its V-item names each unit it covers with its own check; a plan stays at about 5 E-items and 8 work Scope-Paths, else split it into more child plans (guidance, `IPD-Z603`). Accepted execution states: blocked, failed, pending, performed; terminal gate demands 'performed'.

### Task group 1: Child plan execution confirmation

- [ ] E-01 CONFIRM wjwssz REACHED executed
  - Depends on: none
  - Expected outcome: `.aw/records/plans/executed/20261130-a1130-docs-01-wjwssz-fix-readme-contributor-guide-issue-template-and-citation-met.ipd.md` exists with `- Status: executed`, every `E-*` `performed`, and every `V-*` `pass`.
  - Execution state: pending

- [ ] E-02 CONFIRM 0q73e8 REACHED executed
  - Depends on: none
  - Expected outcome: `.aw/records/plans/executed/20261130-a1130-docs-02-0q73e8-fix-cli-reference-non-interactive-filter-show-exit-code-and.ipd.md` exists with `- Status: executed`, every `E-*` `performed`, and every `V-*` `pass`.
  - Execution state: pending

- [ ] E-03 CONFIRM mwjvg3 REACHED executed
  - Depends on: none
  - Expected outcome: `.aw/records/plans/executed/20261130-a1130-docs-03-mwjvg3-fix-configuration-reference-import-mode-redaction-env-var-an.ipd.md` exists with `- Status: executed`, every `E-*` `performed`, and every `V-*` `pass`.
  - Execution state: pending

- [ ] E-04 CONFIRM p577gc REACHED executed
  - Depends on: none
  - Expected outcome: `.aw/records/plans/executed/20261130-a1130-docs-04-p577gc-fix-api-reference-auto-mode-examples-and-incomplete-signatur.ipd.md` exists with `- Status: executed`, every `E-*` `performed`, and every `V-*` `pass`.
  - Execution state: pending

- [ ] E-05 CONFIRM pymiot REACHED executed
  - Depends on: none
  - Expected outcome: `.aw/records/plans/executed/20261130-a1130-docs-05-pymiot-fix-manifest-reference-exec-run-shapes-lock-fields-and-fallb.ipd.md` exists with `- Status: executed`, every `E-*` `performed`, and every `V-*` `pass`.
  - Execution state: pending

- [ ] E-06 CONFIRM th06j4 REACHED executed
  - Depends on: none
  - Expected outcome: `.aw/records/plans/executed/20261130-a1130-docs-06-th06j4-fix-architecture-functional-spec-hpc-performance-and-design.ipd.md` exists with `- Status: executed`, every `E-*` `performed`, and every `V-*` `pass`.
  - Execution state: pending

- [ ] E-07 CONFIRM n853vh REACHED executed
  - Depends on: none
  - Expected outcome: `.aw/records/plans/executed/20261130-a1130-docs-07-n853vh-fix-changelog-link-targets-and-stale-release-entries.ipd.md` exists with `- Status: executed`, every `E-*` `performed`, and every `V-*` `pass`.
  - Execution state: pending

- [ ] E-08 CONFIRM ykopkz REACHED executed
  - Depends on: none
  - Expected outcome: `.aw/records/plans/executed/20261130-a1130-docs-08-ykopkz-fix-example-expected-outputs-and-benchmark-intake-docstring.ipd.md` exists with `- Status: executed`, every `E-*` `performed`, and every `V-*` `pass`.
  - Execution state: pending

## Child IPDs, sequence, and dependencies

| Order | Id | File | What it does | Depends on |
|---|---|---|---|---|
| 01 | `wjwssz` | `.aw/records/plans/executed/20261130-a1130-docs-01-wjwssz-fix-readme-contributor-guide-issue-template-and-citation-met.ipd.md` | Fixes `README.md` (what `pubrun clean --older-than` deletes, run selectors, auto-start legacy keys, config precedence, `meta_ref` policy, argv redaction, console-capture advice, Methods reference line), `CONTRIBUTING.md`, `.github/ISSUE_TEMPLATE/bug.yml`, and `CITATION.cff`. 11 findings. | none |
| 02 | `0q73e8` | `.aw/records/plans/executed/20261130-a1130-docs-02-0q73e8-fix-cli-reference-non-interactive-filter-show-exit-code-and.ipd.md` | Fixes `docs/cli.md`: non-interactive refusals of `clean`, `combined`, and `--create-config`, the `-f`/`-F` filter semantics, `show` argument handling, exit codes, and default values. 11 findings. | none |
| 03 | `mwjvg3` | `.aw/records/plans/pending/20261130-a1130-docs-03-mwjvg3-fix-configuration-reference-import-mode-redaction-env-var-an.ipd.md` | Fixes `docs/configuration.md` (import-mode precedence, argv redaction, display environment variables, caller-frame filter, `depth` keys) and comments in `src/pubrun/resources/default.toml`. 10 findings. | none |
| 04 | `p577gc` | `.aw/records/plans/pending/20261130-a1130-docs-04-p577gc-fix-api-reference-auto-mode-examples-and-incomplete-signatur.ipd.md` | Fixes `docs/api.md` auto-mode examples (API-01, API-02), `src/pubrun/core.py::diff` exception and entry shape, `assess_run()` keywords, `HydrationReport.to_dict()` keys, and the `src/pubrun/core.py::start` docstring. 7 findings. | none |
| 05 | `pymiot` | `.aw/records/plans/pending/20261130-a1130-docs-05-pymiot-fix-manifest-reference-exec-run-shapes-lock-fields-and-fallb.ipd.md` | Fixes `docs/manifest.md`: `pubrun exec` status, signals, console, timing, and `pubrun_imports` shapes; `library_version` fallback; lock-file fields; relative `run_dir`; reserved schema fields. 10 findings. | none |
| 06 | `th06j4` | `.aw/records/plans/pending/20261130-a1130-docs-06-th06j4-fix-architecture-functional-spec-hpc-performance-and-design.ipd.md` | Fixes `docs/architecture.md` and the `src/pubrun/_config_boot.py` module docstring, `docs/functional_spec.md`, `docs/hpc.md` (High-Performance Computing (HPC)), `docs/performance.md`, and two `docs/design/` records (including generalizing both `- Author:` lines per resolved `th06j4` `OQ-01`). 11 findings. | none |
| 07 | `n853vh` | `.aw/records/plans/pending/20261130-a1130-docs-07-n853vh-fix-changelog-link-targets-and-stale-release-entries.ipd.md` | Adds link reference definitions to `CHANGELOG.md` and completes its `[Unreleased]` section. 4 findings. | none |
| 08 | `ykopkz` | `.aw/records/plans/pending/20261130-a1130-docs-08-ykopkz-fix-example-expected-outputs-and-benchmark-intake-docstring.ipd.md` | Fixes `examples/minimal-research-workflow/expected_methods.md` and `manifest_excerpt.json`, and the docstrings of `examples/07_file_capture.py` and `benchmarks/pull_submissions.py`. 4 findings. | none |

The eight children declare 22 work Scope-Paths, and no path appears in two children. Five findings span two files and are split by file: EX-01, CFG-01, CFG-02, and API-01 each have a `README.md` part in `wjwssz` and a reference-doc part in `ykopkz`, `mwjvg3`, `mwjvg3`, and `p577gc`; CFG-06 likewise appears in both `wjwssz` and `mwjvg3`. The per-child finding counts above add to 68 rows for those 63 findings.

## Completion criteria (the whole Set is done only when)

- `README.md`, `CONTRIBUTING.md`, `.github/ISSUE_TEMPLATE/bug.yml`, and `CITATION.cff` match the code, including what `pubrun clean --older-than` deletes and a console-capture recommendation that works under the default auto import mode. Owner: `wjwssz`.
- `docs/cli.md` states which commands refuse to prompt on a non-interactive stream, how `-f`/`-F` match, and the exit codes, argument forms, and defaults the Command-Line Interface (CLI) implements. Owner: `0q73e8`.
- `docs/configuration.md` and the `default.toml` comments describe import-mode precedence, argv redaction, and display environment variables as `src/pubrun/_config_boot.py::resolve_import_mode`, `src/pubrun/capture/redaction.py::redact_argv`, and the display resolvers implement them. Owner: `mwjvg3`.
- Every example in `docs/api.md` produces the documented result when pasted into a fresh script, and the documented signatures match the code. Owner: `p577gc`.
- `docs/manifest.md` describes the fields of both `import pubrun` and `pubrun exec` manifests. Owner: `pymiot`.
- `docs/architecture.md`, `docs/functional_spec.md`, `docs/hpc.md`, `docs/performance.md`, and the two design records match the code and the committed benchmark data. Owner: `th06j4`.
- Every tagged `CHANGELOG.md` heading resolves to a link, and `[Unreleased]` covers the Continuous Integration (CI) changes since `v1.4.0`. Owner: `n853vh`.
- The minimal research workflow's representative outputs match a real run. Owner: `ykopkz`.

## Cross-IPD validation

- Every child validates its own edits with: (1) zero em or en dashes (U+2013, U+2014) in added lines of user-facing files, per `AGENTS.md`; (2) no changed heading line, so existing anchors keep resolving; (3) the link script from executed plan `pqcx6o` reporting `broken=0` on the Markdown it edits; and (4) `python3 scripts/sanitize_paths.py --check --all` exiting 0. Owners: `wjwssz`, `0q73e8`, `mwjvg3`, `p577gc`, `pymiot`, `th06j4`, `n853vh`, `ykopkz`.
- Facts stated in more than one file use the same wording, and each owning child names its sibling: console-capture advice (`wjwssz` with `p577gc`); auto-start legacy keys, configuration precedence, and argv redaction (`wjwssz` with `mwjvg3`); `pubrun clean` scope and run-selector forms (`wjwssz` with `0q73e8`); the Methods `[1]` reference line (`wjwssz` with `ykopkz`). Owners: `wjwssz`, `0q73e8`, `mwjvg3`, `p577gc`, `ykopkz`.

## Deferred / out of scope (with reason)

Every item below is a code, schema, behavior, or non-documentation backlog-housekeeping change outside this documentation-only Set. Each child documents the current behavior honestly instead.

- **Clearer errors for an invalid option value and for extra `pubrun show` arguments** (from `0q73e8`; CLI-04 and the choice-error finding; already implemented by executed plan `ezehkk`): `pubrun cite --style foo` reports "unknown command 'foo'", and `pubrun show RUN SECTION EXTRA` ignores `EXTRA`. Remediation Risk Medium-High on Functionality.
  - Carrier-Evidence: .aw/records/plans/executed/20261130-a1130-bugs-06-ezehkk-fix-cli-broken-pipe-exit-choice-errors-show-arguments-and-se.ipd.md
- **Migrating the three actionable or deferred `TODO.md` subsections to `.aw/records/backlog/`** (from resolved `OQ-01` and `OQ-02`): move the release-time Python Package Index (PyPI)/Zenodo checklist item and the two `Deferred ideas` subsections (`Historical CHANGELOG em/en-dash cleanup` and `Runs directory index for fast pubrun status`) out of `TODO.md` into tracked backlog records while retaining the two `Removed from Roadmap` notes (`Determinism Tracking` and `summary.txt` Generation) in `TODO.md` as durable notes. Intentionally kept outside Set `a1130-docs` per maintainer resolution (`Option 1`, 2026-12-01) so this Set remains strictly documentation-drift remediation.
  - Carrier: t9vqol
- **Applying `console=` when `start()` joins an active auto-mode run** (from `p577gc`; API-01 code option): Remediation Risk Medium-High on Functionality, because it installs stream wrapping in a live process.
  - Carrier-Declined: Runtime console-capture behavior change outside this documentation-only Set.
- **Validating `PUBRUN_COLOR`, `PUBRUN_ICONS`, and `PUBRUN_ELAPSED_FORMAT`** (from `mwjvg3`; CFG-03): an invalid value currently overrides the config file with a default. Remediation Risk Medium on Functionality.
  - Carrier-Declined: Runtime display-variable validation outside this documentation-only Set.
- **Narrowing the `src/pubrun/_bootstrap.py::_get_caller_info` frame filter** (from `mwjvg3`; CFG-07): a user path containing `pubrun` is skipped. Remediation Risk Medium on Functionality.
  - Carrier-Declined: Runtime provenance behavior change outside this documentation-only Set.
- **Removing the dead legacy `[diff].ignore` key read by `src/pubrun/core.py::diff`** (from `mwjvg3`): never consulted, because the shipped `default.toml` always defines `ignore_standard`. Remediation Risk Low, but it is a code change.
  - Carrier-Declined: Dead-key removal is a code change outside this documentation-only Set.
- **Letting `[core].auto_start = false` win over a default `[imports].mode = "auto"`, or omitting `mode` from `--create-config`** (from `wjwssz`; CFG-01 code option): Remediation Risk Medium-High on Functionality, because it changes which mode existing config files select.
  - Carrier-Declined: Runtime import-mode behavior change outside this documentation-only Set.
- **Making argv redaction honor `[redaction].representation = "hashed"`** (from `wjwssz`; CFG-02 code option): Remediation Risk Medium-High on Security, because hashes of command-line secrets widen what a manifest reveals.
  - Carrier-Declined: Redaction behavior change outside this documentation-only Set.
- **Removing or populating the never-written `run.session_id`, `run.profile`, and three `$defs.cpu_record` fields in `schemas/manifest.schema.json`** (from `pymiot`; MAN-08 and MAN-09 schema option): Remediation Risk Medium on Compatibility, because a schema change needs the full CI matrix and may affect external validators.
  - Carrier-Declined: Schema change outside this documentation-only Set.
- **Creating the run directory with `exist_ok=False` and retrying on collision** (from `th06j4`; ARC-04 code option): Remediation Risk Medium on Reliability.
  - Carrier-Declined: Run-directory creation behavior change outside this documentation-only Set.
- **Excluding `pubrun` and build tools from the methods dependency sentence** (from `ykopkz`; EX-01 code option): Remediation Risk Medium on Functionality, because it changes generated publication text.
  - Carrier-Declined: Methods-generation behavior change outside this documentation-only Set.
- **The `--help` lead "zero-dependency (Python 3.11+)" in `src/pubrun/__main__.py`**: accurate for Python 3.11 and later, where `tomli` is not installed, but silent about 3.8 to 3.10 (`pyproject.toml` `requires-python = ">=3.8"`). `tests/test_tui.py` asserts the related "pubrun is by default zero-dependency (Python 3.11+)" string, so rewording is a code and test change. Remediation Risk Low.
  - Carrier-Declined: CLI help-text and test change outside this documentation-only Set.
- **Renaming non-standard `###` section names in released `CHANGELOG.md` entries** (from `n853vh`; CHG-03): rewrites released notes; `n853vh` documents the names instead.
  - Carrier-Declined: Rewriting released changelog sections is a maintainer decision, not drift.

## Scope check

- Over-scope: none. This orchestrator changes only its own file. Children change documentation, four docstrings (`src/pubrun/core.py::start`, the `src/pubrun/_config_boot.py` module docstring, and the module docstrings of `examples/07_file_capture.py` and `benchmarks/pull_submissions.py`), and comments in `src/pubrun/resources/default.toml`; each child carries a docstring-only or comment-only check.
- Under-scope: none. Every verified documentation-drift finding is assigned to a child (`wjwssz` through `ykopkz`) or deferred above with its Remediation Risk axis and carrier. The maintainer's `OQ-01` and `OQ-02` decision to migrate the three actionable or deferred `TODO.md` subsections to backlog (while keeping the two `Removed from Roadmap` notes in `TODO.md`) is explicitly outside this documentation-only Set and is tracked by standalone backlog item `t9vqol` (`.aw/records/backlog/open/20261201-t9vqol-01-t9vqol-migrate-actionable-todo-md-items-to-backlog.backlog.md`).
- Sibling Set `a1130-bugs` (orchestrator `0omt72`) overlaps `a1130-docs` on five files: `src/pubrun/core.py` (`92iawz` with `p577gc`), `docs/api.md` (`92iawz` with `p577gc`), `docs/manifest.md` (`92iawz`, `c63js0`, `pug9c6`, `d8nsud` with `pymiot`), `docs/functional_spec.md` (`92iawz` with `th06j4`), and `docs/configuration.md` (`ny80gv`, `d8nsud` with `mwjvg3`). Each plan runs in an isolated worktree through the runner's merge-and-revalidate gate.

## Required tests / validation

This orchestrator runs no tests. Each child owns its own validation: diff inspection, the dash, heading, table, and link checks from executed plan `pqcx6o`, runtime probes where a finding is behavioral (`0q73e8` CLI exit codes, `p577gc` console capture, `pymiot` exec manifest shape, `ykopkz` methods output), the focused pytest commands each names, and `python3 scripts/sanitize_paths.py --check --all`. `ykopkz` runs `python3 examples/verify_all.py`.

## Open questions

### OQ-01: Move the work items in `TODO.md` into the backlog?

- Blocking: no
- Status: resolved
- Owner: maintainer
- Resolution or deferral rationale: `AGENTS.md` deprecates `TODO.md` as a work surface: nothing there reaches `aw attention` or `/whatnext`. Filing backlog items is a prioritization decision for the maintainer, not documentation drift, so no child of Set `a1130-docs` carries it. Default if unanswered: leave `TODO.md` unchanged. RESOLVED 2026-12-01 by maintainer via aw agy run pre-flight: Yes. Move them to backlog items and retire the TODO.md items. Superseded in scope and carrier assignment by resolved `OQ-02` below, which assigned the three actionable or deferred subsections to standalone backlog item `t9vqol` outside Set `a1130-docs` and retained the two `Removed from Roadmap` notes in `TODO.md`.

### OQ-02: Where should the `TODO.md` backlog migration from `OQ-01` be carried, and which entries should move?

- Blocking: no
- Status: resolved
- Owner: maintainer
- Finding: PR-001
- Resolution or deferral rationale: `OQ-01` originally described `TODO.md` as holding five work items, whereas `TODO.md` holds one release-time operator checklist item (`Confirm prior PyPI releases (0.1.1-1.3.0) are yanked and Zenodo DOI refreshed`), two deferred ideas (`Historical CHANGELOG em/en-dash cleanup`, `Runs directory index for fast pubrun status`), and two explicitly rejected `## Removed from Roadmap` decision notes (`Determinism Tracking ([capture.determinism])` and `summary.txt Generation ([logging].write_summary)`). RESOLVED 2026-12-01 by maintainer via terminal (`Option 1`): track the three actionable or deferred `TODO.md` subsections in standalone backlog item `t9vqol` (`.aw/records/backlog/open/20261201-t9vqol-01-t9vqol-migrate-actionable-todo-md-items-to-backlog.backlog.md`) outside Set `a1130-docs`, and keep the two `Removed from Roadmap` notes in `TODO.md` as durable notes. `- Blocking:` lowered from `yes` to `no` because the maintainer resolved the scope decision and standalone carrier `t9vqol` now owns the migration outside this Set.

## Validation and cross-check (verify before reporting the Set complete)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'. Runtime-demonstration reachability rule: for each `V-*` item demanding the software be observed acting (such as a run, a dispatch, or a transition), as distinct from items demanding a diff, a file's content, or a test result, which are reachable by construction, name the code path that produces the observation or the sibling `E-*` that creates it, else the demand is UNDER-SCOPE.

- [ ] V-01 validates E-01
  - Required evidence: Pasted output of `aw ipd lint --phase post-transition` on the executed `wjwssz` file showing `executed` and exit 0.
  - Observed evidence:
  - Result: pending

- [ ] V-02 validates E-02
  - Required evidence: Pasted output of `aw ipd lint --phase post-transition` on the executed `0q73e8` file showing `executed` and exit 0.
  - Observed evidence:
  - Result: pending

- [ ] V-03 validates E-03
  - Required evidence: Pasted output of `aw ipd lint --phase post-transition` on the executed `mwjvg3` file showing `executed` and exit 0.
  - Observed evidence:
  - Result: pending

- [ ] V-04 validates E-04
  - Required evidence: Pasted output of `aw ipd lint --phase post-transition` on the executed `p577gc` file showing `executed` and exit 0.
  - Observed evidence:
  - Result: pending

- [ ] V-05 validates E-05
  - Required evidence: Pasted output of `aw ipd lint --phase post-transition` on the executed `pymiot` file showing `executed` and exit 0.
  - Observed evidence:
  - Result: pending

- [ ] V-06 validates E-06
  - Required evidence: Pasted output of `aw ipd lint --phase post-transition` on the executed `th06j4` file showing `executed` and exit 0.
  - Observed evidence:
  - Result: pending

- [ ] V-07 validates E-07
  - Required evidence: Pasted output of `aw ipd lint --phase post-transition` on the executed `n853vh` file showing `executed` and exit 0.
  - Observed evidence:
  - Result: pending

- [ ] V-08 validates E-08
  - Required evidence: Pasted output of `aw ipd lint --phase post-transition` on the executed `ykopkz` file showing `executed` and exit 0.
  - Observed evidence:
  - Result: pending

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

Execution begins only after a human approves this orchestrator and its eight child plans (`- Status: approved`). This assessment workflow does not execute any plan.

Execution contract:
1. Open-questions precondition: all open questions on this orchestrator (`OQ-01`, `OQ-02`) and its eight child plans (`wjwssz`..`ykopkz`) are resolved (`OQ-01` and `OQ-02` routed the three actionable or deferred `TODO.md` subsections to standalone backlog item `t9vqol` outside Set `a1130-docs`; `th06j4` `OQ-01` was resolved on 2026-12-01 and wired into `th06j4` `E-05`).
2. Scope declaration: this Order-0 orchestrator changes only its own file, which `- Scope-Paths:` declares. Justify any out-of-scope edit with `--scope-reason` (and any declared but unmodified path with `--scope-ack`) at finalize.
3. Validation honesty: every `V-*` item must paste the actual `aw ipd lint --phase post-transition` output observed on disk. Never claim a child is executed without reading its executed file.
4. Commit discipline: commit only this orchestrator's retirement change through `aw commit 236ru9 -- <paths>` (or the runner's bookkeeping transaction). Never use `git add -A` or `-a`, and never push without explicit human instruction.
5. Lifecycle transition: inside `aw oc run` or `aw agy run`, the runner retires this orchestrator once all eight children are `executed`, spending no agent turn. Outside a runner, once all eight are executed and `aw ipd lint --phase pre-transition` reports `conforming`, run `aw ipd finalize 236ru9` (never a hand-run `git mv`).
