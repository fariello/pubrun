# IPD: Ship the register_metadata() and register_seed() APIs

- Date: 2026-11-30
- Kind: orchestrator
- Concern: Backlog item `nwua8b` (`.aw/records/backlog/graduated/20261129-a1128-usecase-01-nwua8b-register-metadata-seed-apis.backlog.md`) asks for two public Application Programming Interface (API) functions that `docs/functional_spec.md` section `14.3 Deferred APIs (Future Work)` lists as planned but not implemented: `pubrun.register_metadata()`, which writes structured user data into `manifest.json` (JavaScript Object Notation (JSON)), and `pubrun.register_seed()`, which records random seeds. Today a user can record structured data only in `events.jsonl` (`pubrun.annotate()`), in a separate file (`pubrun.report()`), or on one file record (`register_file(..., metadata=...)`), and `README.md` still lists "Custom metadata API" as Roadmap Future item 3. `schemas/manifest.schema.json` already defines the `extensions` object and the `determinism` section, but `src/pubrun/tracker.py::Run.to_manifest_dict` writes neither.
- Scope: Five child plans in Set `reg-meta`: the functions and manifest output, the exports from every import mode, the `pubrun inspect` suggestion plus diff and bundle regression tests, the reference documentation, and the top-level notes with whole-Set validation. This orchestrator edits no file; the list below is the union of the children's `- Scope-Paths:`.
- Scope-Paths: src/pubrun/core.py, src/pubrun/tracker.py, tests/test_register_metadata_seed.py, src/pubrun/__init__.py, src/pubrun/auto.py, src/pubrun/full.py, src/pubrun/noauto.py, src/pubrun/nopatch.py, src/pubrun/noconsole.py, src/pubrun/minimal.py, tests/test_import_modes.py, src/pubrun/report/reproducibility.py, tests/test_cli.py, tests/test_reproducibility_assessment.py, tests/test_diff_regression.py, tests/test_bundle_redact.py, docs/api.md, docs/functional_spec.md, docs/manifest.md, docs/configuration.md, docs/architecture.md, src/pubrun/resources/default.toml, README.md, CHANGELOG.md, TODO.md
- Item-Dependencies: none
- Status: executed
- Readiness: go-pending-approval
- Review-Depth: orchestrator
- Coverage: pass
- Coverage-Fingerprint: 30b9e78e642bd4f0314554def0dffbda11aae8b77b6e812cb2e04355b0bcabef
- Coverage-Checked: 2026-12-01 by uri/its_direct/pt3-claude-opus-5.5-1m-us
- Work-Kind: feature
- Priority: low
- From-Backlog: nwua8b
- Set: reg-meta
- Order: 0
- Highest E allocated: 05
- Author: Claude Opus 5.5
- Id: e8e2tr

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md`, including requirement 12 (diagrams).

## Workflow history

- 2026-12-02 executed (aw agy run model=Gemini-4-Neon-High): RETIRED as the orchestrator rollup step of a runner Set completion, not executed by an agent: every child of Set reg-meta reached executed, so the runner (run run-20261202T015705Z-1379134) retired this Order-0 plan as bookkeeping. Its own E-*/V-* items were NOT performed; the runner superseded them by enforcing the ordering, the isolation and the per-child merge gate. Justifying children: 7322ph, uf51ef, jc08t4, 1t6oy6, yaubi3.
- 2026-12-02 approved (aw set): status set to approved
- 2026-12-01 /plan-review (Antigravity / Gemini 4 Neon (High)): APPROVE WITH REVISIONS APPLIED; PR-001..PR-003
- 2026-12-01 coverage pass (aw oc run): fingerprint 30b9e78e642b, model uri/its_direct/pt3-claude-opus-5.5-1m-us
- 2026-12-01 coverage pass (aw oc run): fingerprint e69dfe22ecba, model uri/its_direct/pt3-claude-opus-5.5-1m-us
- 2026-12-01 coverage pass (aw oc run): fingerprint 0c2f415ed22d, model uri/its_direct/pt3-claude-opus-5.5-1m-us
- 2026-12-01 draft (Claude Opus 5.5): created.

## Goal

Ship `pubrun.register_metadata(data=None, **fields)` and `pubrun.register_seed(value, name="seed")`. The first merges JSON-serializable values into `manifest.json` under `extensions.metadata`; the second records `{name, value}` entries in `determinism.registered_seeds`. Both record only: `register_seed()` never seeds a generator, and nothing detects seeds automatically, which keeps the decision in `TODO.md` "Removed from Roadmap" / "Determinism Tracking". Both use manifest locations the schema already defines, so `schemas/manifest.schema.json` does not change, and a run that registers nothing writes the same manifest as before. Five child Implementation Plan Documents (IPDs) do the work:

1. `7322ph`: the two functions in `src/pubrun/core.py`, per-run storage and conditional manifest output in `src/pubrun/tracker.py`, and behavior tests in `tests/test_register_metadata_seed.py`.
2. `uf51ef`: the exports from `import pubrun` and the six import-mode modules, and their tests.
3. `jc08t4`: the `pubrun inspect` suggestion `pubrun.register_seed(...)`, and regression tests for `pubrun inspect`, `pubrun diff`, and `pubrun bundle` redaction of the new sections.
4. `1t6oy6`: the reference documentation in `docs/` and the shipped `default.toml` comment.
5. `yaubi3`: `README.md`, `CHANGELOG.md`, `TODO.md`, and the whole-Set validation.

This orchestrator does no implementation work. The runner retires it once all five children are executed.

```mermaid
flowchart LR
    C1["7322ph (Order 1): functions and manifest output"]
    C2["uf51ef (Order 2): exports from every import mode"]
    C3["jc08t4 (Order 3): inspect, diff, and bundle"]
    C4["1t6oy6 (Order 4): reference docs"]
    C5["yaubi3 (Order 5): README, changelog, TODO, whole-Set validation"]
    O["e8e2tr (Order 0): retired when all five are executed"]
    C1 -->|"executed:7322ph"| C2
    C1 -->|"executed:7322ph"| C3
    C1 -->|"executed:7322ph"| C4
    C2 -->|"executed:uf51ef"| C4
    C3 -->|"executed:jc08t4"| C4
    C4 -->|"executed:1t6oy6"| C5
    C5 --> O
```

## Detailed Implementation Checklist (TODO)


> Its own E-*/V-* items were NOT performed; the runner superseded them by enforcing the ordering, the isolation and the per-child merge gate.

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: this orchestrator owns no direct implementation work; every code, test, and documentation change is assigned to one of the five child IPDs below. Accepted execution states: blocked, failed, pending, performed; terminal gate demands 'performed'.

### Task group 1: Confirm child IPD completions

- [ ] E-01 CONFIRM 7322ph REACHED executed
  - Depends on: none
  - Expected outcome: Child IPD `7322ph` (`20261130-reg-meta-01-7322ph-record-registered-metadata-and-seeds-in-the-run-manifest.ipd.md`) reaches terminal status `executed` with all `E-*` and `V-*` items passed and its test evidence recorded.
  - Execution state: pending

- [ ] E-02 CONFIRM uf51ef REACHED executed
  - Depends on: E-01
  - Expected outcome: Child IPD `uf51ef` (`20261130-reg-meta-02-uf51ef-export-register-metadata-and-register-seed-from-every-import.ipd.md`) reaches terminal status `executed` after `7322ph`, with all `E-*` and `V-*` items passed and its test evidence recorded.
  - Execution state: pending

- [ ] E-03 CONFIRM jc08t4 REACHED executed
  - Depends on: E-01
  - Expected outcome: Child IPD `jc08t4` (`20261130-reg-meta-03-jc08t4-report-registered-seeds-and-metadata-in-checks-diffs-and-bun.ipd.md`) reaches terminal status `executed` after `7322ph`, with all `E-*` and `V-*` items passed and its test evidence recorded.
  - Execution state: pending

- [ ] E-04 CONFIRM 1t6oy6 REACHED executed
  - Depends on: E-02, E-03
  - Expected outcome: Child IPD `1t6oy6` (`20261130-reg-meta-04-1t6oy6-document-register-metadata-and-register-seed-in-the-referenc.ipd.md`) reaches terminal status `executed` after `uf51ef` and `jc08t4`, with all `E-*` and `V-*` items passed and its evidence recorded.
  - Execution state: pending

- [ ] E-05 CONFIRM yaubi3 REACHED executed
  - Depends on: E-04
  - Expected outcome: Child IPD `yaubi3` (`20261130-reg-meta-05-yaubi3-update-readme-changelog-and-roadmap-notes-and-validate-the-s.ipd.md`) reaches terminal status `executed` after `1t6oy6`, with all `E-*` and `V-*` items passed and its evidence recorded.
  - Execution state: pending

## Child IPDs, sequence, and dependencies

| Order | Id | File | What it does | Depends on |
|---|---|---|---|---|
| 01 | `7322ph` | `20261130-reg-meta-01-7322ph-record-registered-metadata-and-seeds-in-the-run-manifest.ipd.md` | Adds `src/pubrun/core.py::register_metadata` and `src/pubrun/core.py::register_seed`; adds `user_metadata`, `registered_seeds`, and `_user_records_lock` on `src/pubrun/tracker.py::Run` (reset in `src/pubrun/tracker.py::_after_fork_in_child`) and conditional `extensions.metadata` and `determinism` output in `src/pubrun/tracker.py::Run.to_manifest_dict`; adds behavior, schema, inactive-policy, thread, fork, and ghost-mode tests in `tests/test_register_metadata_seed.py`. | none |
| 02 | `uf51ef` | `20261130-reg-meta-02-uf51ef-export-register-metadata-and-register-seed-from-every-import.ipd.md` | Adds both names to `src/pubrun/__init__.py` and the six mode modules (`__all__` grows from 20 to 22), and updates `tests/test_import_modes.py`, including lazy `__getattr__` and one end-to-end run through `pubrun.noauto`. | `executed:7322ph` |
| 03 | `jc08t4` | `20261130-reg-meta-03-jc08t4-report-registered-seeds-and-metadata-in-checks-diffs-and-bun.ipd.md` | Changes the `determinism_seeds_not_recorded` suggestion in `src/pubrun/report/reproducibility.py::_assess_capture_completeness` to name `pubrun.register_seed(...)` (keeping `pubrun.annotate(seed=...)` as an alternative); updates `tests/test_cli.py`; adds tests to `tests/test_reproducibility_assessment.py`, `tests/test_diff_regression.py`, and `tests/test_bundle_redact.py`. | `executed:7322ph` |
| 04 | `1t6oy6` | `20261130-reg-meta-04-1t6oy6-document-register-metadata-and-register-seed-in-the-referenc.ipd.md` | Documents both functions and both manifest sections in `docs/api.md`, `docs/functional_spec.md`, `docs/manifest.md`, `docs/configuration.md`, and `docs/architecture.md`, and adds both names to the `on_inactive_annotate` comment in `src/pubrun/resources/default.toml`; checks each claim against the code. | `executed:7322ph`, `executed:uf51ef`, `executed:jc08t4` |
| 05 | `yaubi3` | `20261130-reg-meta-05-yaubi3-update-readme-changelog-and-roadmap-notes-and-validate-the-s.ipd.md` | Removes Roadmap item 3 from `README.md`, adds a `CHANGELOG.md` entry, corrects the `TODO.md` determinism note; runs the full suite, Python 3.10 plus three-platform and Python Enhancement Proposal 561 (PEP 561) `mypy` checks, and the leak sanitizer. | `executed:1t6oy6` |

## Completion criteria (the whole Set is done only when)

- `src/pubrun/core.py::register_metadata` and `src/pubrun/core.py::register_seed` record into the active run, raise `TypeError` or `ValueError` on invalid arguments with or without an active run, follow `[events].on_inactive_annotate` when no run is active, and are thread-safe and fork-safe. A run that registered values writes `extensions.metadata` and `determinism` in a form that validates against the unchanged `schemas/manifest.schema.json`; a run that registered nothing writes neither key. Owner: `7322ph`.
- `pubrun.register_metadata` and `pubrun.register_seed` are the same objects as the `pubrun.core` functions through `import pubrun` and all six import modes, and `pubrun.__all__` has 22 names. Owner: `uf51ef`.
- `pubrun inspect` reports no `determinism_seeds_not_recorded` finding for a run that called `register_seed()`, and suggests `pubrun.register_seed(...)` (or `pubrun.annotate(seed=...)`) for a run that did not. Owner: `jc08t4`.
- `pubrun diff` reports changed registered seeds and metadata, and `pubrun bundle` scrubs home paths, usernames, secret-key values, and tokens in both sections while keeping non-identifying values. Owner: `jc08t4`.
- No document in `docs/` or `src/pubrun/resources/default.toml` calls the APIs unimplemented, says `pubrun` never writes `extensions` or `determinism`, or omits the two functions from the `on_inactive_annotate` lists. Owner: `1t6oy6`.
- `README.md` no longer lists the metadata API as future work, `CHANGELOG.md` has an `Added` entry, and `TODO.md` keeps the rejection of automatic seed tracking while naming `register_seed()`. Owner: `yaubi3`.

## Cross-IPD validation

- Children `uf51ef`, `jc08t4`, and `1t6oy6` call or document the functions from `7322ph` and do not re-implement them; `uf51ef` and `jc08t4` stop and report if prerequisite symbols are missing or an unexpected contract violation occurs, while `1t6oy6` documents the code on disk and notes any divergence in `V-04`. Owners: `uf51ef`, `jc08t4`, `1t6oy6`.
- The new docstrings that `7322ph` writes pass `tests/test_api.py::TestPublicApiRuntimeHelp.test_public_api_symbols_expose_runtime_help_and_examples` once `uf51ef` adds the names to `pubrun.__all__`; `uf51ef` runs that test in its `V-04`. Owner: `uf51ef`.
- The documented behavior matches the code: `1t6oy6` runs an isolated `PYTHONPATH=src` start-register-stop cycle in `tempfile.TemporaryDirectory()` and pastes the manifest sections in its `V-04`, and `yaubi3` checks each top-level claim against the code symbols in its `V-03`. Owners: `1t6oy6`, `yaubi3`.
- The full suite passes with all five children applied: `yaubi3` runs `python3 -m pytest tests/ -q --no-cov -p randomly`, Python 3.10 plus three-platform and PEP 561 `mypy`, and `aw sanitize --agent` (its required tests 1 to 3 and `V-04`). Owner: `yaubi3`.
- The Continuous Integration (CI) matrix (3 operating systems by Python 3.8 to 3.14) is required by `AGENTS.md#Matrix-validation discipline` because the Set changes the manifest output shape and the import-mode export lists. Children `7322ph`, `uf51ef`, and `yaubi3` each record in their last `V-*` item that this confirmation is outstanding until the maintainer pushes. Owners: `7322ph`, `uf51ef`, `yaubi3`.
- All five children have strictly disjoint `- Scope-Paths:` (25 paths total); approved pending plans in other Sets (`a1130-bugs`, `a1130-docs`, `sched-recon`, `win-tree`, `uu8jmp`) touch disjoint regions of several shared code, test, and documentation files, which the runner integrates through its merge-and-revalidate gate. Owners: `7322ph`, `uf51ef`, `jc08t4`, `1t6oy6`, `yaubi3`.

## Deferred / out of scope (with reason)

- Automatic Random Number Generator (RNG) seed detection and seed locking.
  - Carrier-Declined: rejected in `TODO.md` "Removed from Roadmap" / "Determinism Tracking"; `register_seed()` records only.
- A remote experiment-tracking server and dataset versioning.
  - Carrier-Declined: listed as Non-Goals in `docs/architecture.md` section 20; `register_metadata()` only writes the local `manifest.json`.
- Showing registered values in `pubrun show` or `pubrun methods` text output, and a Research Object Crate (RO-Crate) property for seeds.
  - Carrier-Declined: not part of backlog item `nwua8b`; child `jc08t4` records the reasons.

## Scope check

- Over-scope: none. Every child serves the two APIs that backlog item `nwua8b` names, or the exports, readers, tests, and documentation they need.
- Under-scope: none. Every completion criterion and cross-IPD check names its owning child.

## Required tests / validation

This orchestrator runs no tests. Each child runs its own with `--no-cov -p randomly`: `7322ph` runs the new tests, the related existing tests, the full suite, and Python 3.10 plus three-platform `mypy`; `uf51ef` runs the import-mode and API tests, the full suite, and Python 3.10 plus three-platform and PEP 561 `mypy`; `jc08t4` runs the inspect, diff, and bundle tests, the full suite, and Python 3.10 plus three-platform `mypy`; `1t6oy6` runs the `default.toml` comment test, the API tests, and `aw sanitize --agent`; `yaubi3` runs the full suite, Python 3.10 plus three-platform and PEP 561 `mypy`, `aw sanitize --agent`, and the Set's targeted tests. Children `7322ph`, `uf51ef`, and `yaubi3` record the outstanding CI matrix confirmation.

## Open questions

### OQ-01: Where in the manifest does registered metadata go?

- Blocking: no
- Status: resolved
- Owner: plan author
- Resolution or deferral rationale: Under `extensions.metadata`, which needs no schema change and which bundle redaction already treats as free-form user data. Child `7322ph` OQ-01 records the evidence. A new top-level key would need a schema change, because the schema's top level has `additionalProperties: false`. Confirmed during plan review across `7322ph`, `jc08t4`, `1t6oy6`, and `yaubi3` (recorded as decision `D-1`).

## Validation and cross-check (verify before reporting the Set complete)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'. Runtime-demonstration reachability rule: for each `V-*` item demanding the software be observed acting (such as a run, a dispatch, or a transition), as distinct from items demanding a diff, a file's content, or a test result, which are reachable by construction, name the code path that produces the observation or the sibling `E-*` that creates it, else the demand is UNDER-SCOPE.

- [ ] V-01 validates E-01
  - Required evidence: Paste the output of `ls .aw/records/plans/executed/ | grep 7322ph` and of `grep -E "^- Status:" <that file>`, showing `20261130-reg-meta-01-7322ph-record-registered-metadata-and-seeds-in-the-run-manifest.ipd.md` in `.aw/records/plans/executed/` with `- Status: executed`.
  - Observed evidence:
  - Result: pending

- [ ] V-02 validates E-02
  - Required evidence: Paste the output of `ls .aw/records/plans/executed/ | grep uf51ef` and of `grep -E "^- Status:" <that file>`, showing `20261130-reg-meta-02-uf51ef-export-register-metadata-and-register-seed-from-every-import.ipd.md` in `.aw/records/plans/executed/` with `- Status: executed`.
  - Observed evidence:
  - Result: pending

- [ ] V-03 validates E-03
  - Required evidence: Paste the output of `ls .aw/records/plans/executed/ | grep jc08t4` and of `grep -E "^- Status:" <that file>`, showing `20261130-reg-meta-03-jc08t4-report-registered-seeds-and-metadata-in-checks-diffs-and-bun.ipd.md` in `.aw/records/plans/executed/` with `- Status: executed`.
  - Observed evidence:
  - Result: pending

- [ ] V-04 validates E-04
  - Required evidence: Paste the output of `ls .aw/records/plans/executed/ | grep 1t6oy6` and of `grep -E "^- Status:" <that file>`, showing `20261130-reg-meta-04-1t6oy6-document-register-metadata-and-register-seed-in-the-referenc.ipd.md` in `.aw/records/plans/executed/` with `- Status: executed`.
  - Observed evidence:
  - Result: pending

- [ ] V-05 validates E-05
  - Required evidence: Paste the output of `ls .aw/records/plans/executed/ | grep yaubi3` and of `grep -E "^- Status:" <that file>`, showing `20261130-reg-meta-05-yaubi3-update-readme-changelog-and-roadmap-notes-and-validate-the-s.ipd.md` in `.aw/records/plans/executed/` with `- Status: executed`.
  - Observed evidence:
  - Result: pending

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

Execution contract (applies once a human approves this plan and each child):
1. **Open questions gate:** OQ-01 is resolved. No child has an open blocking question. Children run in the dependency order shown in the child table.
2. **Scope fence:** This orchestrator edits no files. Each child declares its own `- Scope-Paths:`; the list above is their union, for reference.
3. **Honesty rule:** Each child MUST paste its actual runner output in its `V-*` items. The `V-*` items above MUST paste the actual directory listing and status lines. No one may report the CI matrix result before it exists.
4. **Path-scoped commits:** Each child commits only its own files with `aw commit <child-id6> -- <paths>`, and nobody pushes or tags without an explicit human request.
5. **Lifecycle transition:** This orchestrator is not agent-executed. Once all five children are `executed` on disk, the runner retires `e8e2tr` to `executed`; outside a runner, a maintainer runs `aw ipd finalize e8e2tr`. Never hand-roll `git mv` to `executed/`.
