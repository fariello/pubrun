# IPD: Update README, changelog, and roadmap notes, and validate the Set

- Date: 2026-11-30
- Kind: child
- Concern: After children `7322ph`, `uf51ef`, `jc08t4`, and `1t6oy6`, `pubrun.register_metadata()` and `pubrun.register_seed()` are shipped Application Programming Interface (API) functions and documented in the reference docs. Three top-level files still describe them as future work or omit them: `README.md` lists "Custom metadata API: `register_metadata()`" as Roadmap Future item 3, `CHANGELOG.md` has no entry under `## [Unreleased]`, and `TODO.md` "Removed from Roadmap" / "Determinism Tracking" reason 4 recommends `pubrun.annotate(seed=42)` as the way to record a seed. Nothing has yet run the full suite with all four earlier children applied together.
- Scope: Update `README.md`, `CHANGELOG.md`, and `TODO.md`, then run the whole-Set validation: the full test suite, Continuous Integration (CI)-parity `mypy` checks, and the leak sanitizer.
- Scope-Paths: README.md, CHANGELOG.md, TODO.md
- Item-Dependencies: executed:1t6oy6
- Status: approved
- Readiness: go-pending-approval
- Review-Depth: complex
- Work-Kind: feature
- Priority: low
- From-Backlog: nwua8b
- Set: reg-meta
- Order: 5
- Highest E allocated: 04
- Author: Claude Opus 5.5
- Id: yaubi3
- Approval: 2026-12-02, recorded via aw ipd set: status set to approved

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md`, including requirement 12 (diagrams).

## Workflow history

- 2026-12-02 approved (aw set): status set to approved
- 2026-12-01 /plan-review (Antigravity / Gemini 4 Neon (High)): APPROVE WITH REVISIONS APPLIED; PR-001..PR-003
- 2026-12-01 draft (Claude Opus 5.5): created.

## Goal

Make the three top-level files agree with the shipped code, and prove that the whole Set works together:

| File | Change |
|---|---|
| `README.md` | Remove Roadmap Future item 3 ("Custom metadata API") and renumber nothing else (it is the last item). Add `pubrun.register_metadata()` and `pubrun.register_seed()` to the "Recently shipped" paragraph. |
| `CHANGELOG.md` | Add one `### Added` entry under `## [Unreleased]`. |
| `TODO.md` | Keep the "Removed from Roadmap" / "Determinism Tracking" decision (no automatic detection, no locking), and change reason 4 and the paragraph after it to name `pubrun.register_seed(42)` as the explicit way to record a seed. |

Then run the full suite, CI-parity `mypy` checks (default, Python 3.10, `win32`, `darwin`, and Python Enhancement Proposal 561 (PEP 561) mode submodules), and `aw sanitize --agent` with every child applied.

## Detailed Implementation Checklist (TODO)

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: write for a modest executor that cannot hold much in its head. Each E-item is one step (one concern, about one file, executable in one focused pass) and its V-item names each unit it covers with its own check; a plan stays at about 5 E-items and 8 work Scope-Paths, else split it into more child plans (guidance, `IPD-Z603`). Accepted execution states: blocked, failed, pending, performed; terminal gate demands 'performed'.

### Task group 1: Top-level documents

- [ ] E-01 Update `README.md`.
  - Under `README.md#Roadmap` / `README.md#Future`, delete item 3, "**Custom metadata API**: `register_metadata()` for injecting structured data into the manifest (...)". Items 1 and 2 keep their numbers.
  - In the paragraph that begins "Recently shipped (see the [Changelog](...))", add "the run metadata and seed API (`pubrun.register_metadata()` and `pubrun.register_seed()`, recorded in `manifest.json`)" to the list.
  - Write no em or en dashes in new text (`AGENTS.md#Agent execution contract`).
  - Depends on: none
  - Expected outcome: `README.md` no longer lists the metadata API as future work and names both functions as shipped.
  - Execution state: pending

- [ ] E-02 Update `CHANGELOG.md` and `TODO.md`.
  - `CHANGELOG.md`, `## [Unreleased]` / `### Added`: add one bullet in the style of the existing entries (bold lead sentence, then detail): `pubrun.register_metadata(data=None, **fields)` merges JavaScript Object Notation (JSON)-serializable values into `manifest.json` `extensions.metadata`; `pubrun.register_seed(value, name="seed")` strips whitespace from `name`, records seeds in `determinism.registered_seeds` (replacing duplicate names in place), and does not seed any generator; both follow `[events].on_inactive_annotate`, both are exported from every import mode, and a run that registers nothing writes neither section. Add that `pubrun inspect` now suggests `pubrun.register_seed(...)` (or `pubrun.annotate(seed=...)`) when no seed is recorded, and that `pubrun bundle` scrubs home paths, usernames, secret-key values, and tokens in both sections while keeping non-identifying values.
  - `TODO.md`, `TODO.md#Removed from Roadmap` / `Determinism Tracking ([capture.determinism])`: change reason 4 to say that one explicit `pubrun.register_seed(42)` call (or `pubrun.annotate(seed=42)`) is more explicit and safer and needs no detection. After the reasons, add one sentence that explicit recording shipped as `pubrun.register_seed()`, which writes `determinism.registered_seeds`, while automatic detection and locking stay rejected. Keep the sentence that `[capture.determinism].depth` is reserved.
  - Write no em or en dashes in new text in either file (`AGENTS.md#Agent execution contract`).
  - Depends on: none
  - Expected outcome: `CHANGELOG.md` has the entry, and `TODO.md` keeps the rejection of automatic tracking while naming the new API.
  - Execution state: pending

### Task group 2: Whole-Set validation

- [ ] E-03 Check the three files against the code.
  - Run `grep -n "register_metadata\|register_seed" README.md CHANGELOG.md TODO.md` and confirm that every claim matches `src/pubrun/core.py::register_metadata`, `src/pubrun/core.py::register_seed`, `src/pubrun/tracker.py::Run.to_manifest_dict`, `src/pubrun/__init__.py::__all__`, and `src/pubrun/report/reproducibility.py::_assess_capture_completeness` on disk, including the manifest locations, export parity, inspect suggestion, and argument names.
  - Run `grep -n "Custom metadata API" README.md` and confirm it prints nothing (exit code 1 with empty output is expected).
  - Depends on: E-01, E-02
  - Expected outcome: Every claim matches the code on disk, and the roadmap item is gone.
  - Execution state: pending

- [ ] E-04 Run the required tests 1 to 4 with all children of Set `reg-meta` applied.
  - If a test fails because of code from an earlier child, stop and report the failure with its output; do not fix code in this plan.
  - Depends on: E-03
  - Expected outcome: Required tests 1 to 4 pass (collected test counts and `mypy` source-file counts re-derived at execution time). Required test 5 (the CI matrix) is recorded as outstanding.
  - Execution state: pending

## Project conventions discovered (Step 0)

- `CHANGELOG.md` follows Keep a Changelog; new entries go under `## [Unreleased]`, and each bullet starts with a bold summary sentence.
- `AGENTS.md#Agent execution contract` forbids em and en dashes in user-facing prose (`README.md`, `CHANGELOG.md`).
- `AGENTS.md` (the attention-view section) deprecates `TODO.md` as a work surface but keeps it for durable notes. The "Removed from Roadmap" section is such a note, and `docs/architecture.md` section 22 links to it, so this plan corrects it rather than moving it.
- Approved pending plans in other Sets also edit `README.md` and `CHANGELOG.md` for unrelated changes: Set `a1130-docs` (`wjwssz` on `README.md`, `n853vh` on `CHANGELOG.md`), Set `sched-recon` (`qdem95`), Set `win-tree` (`20ickl`), and Set `uu8jmp` (`ev5v7m` on `CHANGELOG.md`). The runner integrates each lane through its merge-and-revalidate gate; if a hunk conflicts, the later lane rebases its own edits.

## Findings

| ID | Concerns | Severity | Remediation Risk | Persona | Summary |
|---|---|---|---|---|---|
| `RM-08` | documentation | Low | Low | Naive User | `README.md` lists a shipped API as future work, `CHANGELOG.md` lacks the entry, and `TODO.md` recommends `annotate(seed=...)` over the dedicated API. |
| `RM-09` | testing | Medium | Low | Skeptic | No plan earlier in the Set runs the full suite and the sanitizer with all children applied. |

## Proposed changes (ordered, validatable)

1. `E-01` (`README.md`): roadmap and "Recently shipped".
2. `E-02` (`CHANGELOG.md`, `TODO.md`): changelog entry and roadmap note.
3. `E-03`: check against the code.
4. `E-04`: whole-Set validation.

## Deferred / out of scope (with reason)

- Automatic Random Number Generator (RNG) seed detection and seed locking.
  - Carrier-Declined: rejected in `TODO.md` "Removed from Roadmap" / "Determinism Tracking"; this plan keeps that decision.
- A remote experiment-tracking server and dataset versioning.
  - Carrier-Declined: listed as Non-Goals in `docs/architecture.md` section 20; `register_metadata()` only writes the local `manifest.json`.

## Scope check

- Over-scope: none.
- Under-scope: none. The search during authoring (`grep -n "register_metadata\|register_seed\|Custom metadata" README.md CHANGELOG.md TODO.md`) found only `README.md` Roadmap item 3; the `TODO.md` reason 4 and the missing changelog entry were found by reading those sections.

## Required tests / validation

1. `python3 -m pytest tests/ -q --no-cov -p randomly`
2. `mypy && mypy --python-version 3.10 && mypy --platform win32 && mypy --platform darwin && MYPYPATH=src python3 -m mypy --config-file /dev/null --strict --no-implicit-reexport --follow-imports=silent -c "import pubrun.auto, pubrun.full, pubrun.noauto, pubrun.nopatch, pubrun.noconsole, pubrun.minimal; _ = (pubrun.auto.register_metadata, pubrun.auto.register_seed, pubrun.full.register_metadata, pubrun.full.register_seed, pubrun.noauto.register_metadata, pubrun.noauto.register_seed, pubrun.nopatch.register_metadata, pubrun.nopatch.register_seed, pubrun.noconsole.register_metadata, pubrun.noconsole.register_seed, pubrun.minimal.register_metadata, pubrun.minimal.register_seed)"`
3. `aw sanitize --agent`
4. `python3 -m pytest tests/test_register_metadata_seed.py tests/test_import_modes.py tests/test_api.py tests/test_reproducibility_assessment.py tests/test_diff_regression.py tests/test_bundle_redact.py -v --no-cov -p randomly`
5. CI matrix: the Set changes the manifest output shape and the import-mode export lists, so `AGENTS.md#Matrix-validation discipline` requires the full matrix (3 operating systems by Python 3.8 to 3.14). The executor does not push; the maintainer pushes and confirms the matrix.

## Spec / documentation sync

No `.spec.md` governs the public API, so no spec is amended. This plan completes the user-facing documentation that child `1t6oy6` began.

## Open questions

- none.

## Validation and cross-check (verify before reporting done)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'. Runtime-demonstration reachability rule: for each `V-*` item demanding the software be observed acting (such as a run, a dispatch, or a transition), as distinct from items demanding a diff, a file's content, or a test result, which are reachable by construction, name the code path that produces the observation or the sibling `E-*` that creates it, else the demand is UNDER-SCOPE.

- [ ] V-01 validates E-01
  - Required evidence: Paste `git diff -- README.md`, showing Roadmap item 3 removed and both functions added to the "Recently shipped" paragraph.
  - Observed evidence:
  - Result: pending

- [ ] V-02 validates E-02
  - Required evidence: Paste `git diff -- CHANGELOG.md TODO.md`, showing the new `### Added` bullet under `## [Unreleased]` and the changed reason 4 plus the added sentence in "Determinism Tracking".
  - Observed evidence:
  - Result: pending

- [ ] V-03 validates E-03
  - Required evidence: Paste the output of both `grep` commands from E-03 (the second must be empty with exit code 1), and for each claim name the symbol in `src/pubrun/core.py`, `src/pubrun/tracker.py`, `src/pubrun/__init__.py`, or `src/pubrun/report/reproducibility.py` that it was checked against.
  - Observed evidence:
  - Result: pending

- [ ] V-04 validates E-04
  - Required evidence: Paste the final summary lines of required tests 1 and 4 (re-derived collected/passed counts, zero failed; required test 4 must also have zero skipped so `jsonschema` validation ran), the output of required test 2 showing `Success: no issues found in <N> source files` (`<N>` re-derived at execution time) for default `mypy`, `mypy --python-version 3.10`, `mypy --platform win32`, `mypy --platform darwin`, and the PEP 561 mode-submodule check, and the `result` record of required test 3 (`aw sanitize --agent`) showing `"outcome":"clean"`, `"exit":0`, and `"findings":0`. State that the CI matrix confirmation (required test 5) is outstanding until the maintainer pushes.
  - Observed evidence:
  - Result: pending

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

Execution contract (applies once a human approves this plan):
1. **Open questions gate:** No open questions.
2. **Scope fence:** Edit only the three files in `- Scope-Paths:`. Do not edit production code, tests, or other documents; if a test fails or a claim does not match the code on disk, stop and report that unexpected defect in an earlier child rather than patching unreviewed code here. If another path must change, justify it with `--scope-reason` at finalization; stop only for a genuinely unsafe condition.
3. **Honesty rule:** Paste actual command output in every `V-*` `Observed evidence:` field. Never claim that tests passed without running them, and never report the CI matrix result before it exists.
4. **Path-scoped commits:** Commit only this plan's files with `aw commit yaubi3 -- <paths>`. Never use `git add -A`, and never push.
5. **Lifecycle transition:** After every `E-*` item is `performed`, every `V-*` item is `pass`, and `aw ipd lint --phase pre-transition` conforms, report the result in a managed lane so the runner finalizes. Outside a managed lane, run `aw ipd finalize yaubi3 --actor '<agent/model>' --message '<summary>' --apply`. Never hand-roll `git mv` to `executed/`.
