# IPD: Update README, changelog, and roadmap notes, and validate the Set

- Date: 2026-11-30
- Kind: child
- Concern: After children `7322ph`, `uf51ef`, `jc08t4`, and `1t6oy6`, `pubrun.register_metadata()` and `pubrun.register_seed()` are shipped and documented in the reference docs. Three top-level files still describe them as future work or omit them: `README.md` lists "Custom metadata API: `register_metadata()`" as Roadmap Future item 3, `CHANGELOG.md` has no entry under `## [Unreleased]`, and `TODO.md` "Removed from Roadmap" / "Determinism Tracking" reason 4 recommends `pubrun.annotate(seed=42)` as the way to record a seed. Nothing has yet run the full suite with all four earlier children applied together.
- Scope: Update `README.md`, `CHANGELOG.md`, and `TODO.md`, then run the whole-Set validation: the full test suite, three-platform `mypy`, and the leak sanitizer.
- Scope-Paths: README.md, CHANGELOG.md, TODO.md
- Item-Dependencies: executed:1t6oy6
- Status: to-review
- Work-Kind: feature
- Priority: low
- From-Backlog: nwua8b
- Set: reg-meta
- Order: 5
- Highest E allocated: 04
- Author: Claude Opus 5.5
- Id: yaubi3

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md` (`.agents/workflows/technical-writing/technical-writing.md` in a legacy-layout install), including requirement 12 (diagrams).

## Workflow history

- 2026-12-01 draft (Claude Opus 5.5): created.

## Goal

Make the three top-level files agree with the shipped code, and prove that the whole Set works together:

| File | Change |
|---|---|
| `README.md` | Remove Roadmap Future item 3 ("Custom metadata API") and renumber nothing else (it is the last item). Add `pubrun.register_metadata()` and `pubrun.register_seed()` to the "Recently shipped" paragraph. |
| `CHANGELOG.md` | Add one `### Added` entry under `## [Unreleased]`. |
| `TODO.md` | Keep the "Removed from Roadmap" / "Determinism Tracking" decision (no automatic detection, no locking), and change reason 4 and the paragraph after it to name `pubrun.register_seed(42)` as the explicit way to record a seed. |

Then run the full suite, `mypy` for three platforms, and `aw sanitize --agent` with every child applied.

## Detailed Implementation Checklist (TODO)

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: write for a modest executor that cannot hold much in its head. Each E-item is one step (one concern, about one file, executable in one focused pass) and its V-item names each unit it covers with its own check; a plan stays at about 5 E-items and 8 work Scope-Paths, else split it into more child plans (guidance, `IPD-Z603`). Accepted execution states: blocked, failed, pending, performed; terminal gate demands 'performed'.

### Task group 1: Top-level documents

- [ ] E-01 Update `README.md`.
  - Under `## Roadmap` / `### Future`, delete item 3, "**Custom metadata API**: `register_metadata()` for injecting structured data into the manifest (...)". Items 1 and 2 keep their numbers.
  - In the paragraph that begins "Recently shipped (see the [Changelog](...))", add "the run metadata and seed API (`pubrun.register_metadata()` and `pubrun.register_seed()`, recorded in `manifest.json`)" to the list.
  - Write no em or en dashes in new text (`AGENTS.md#Agent execution contract`).
  - Depends on: none
  - Expected outcome: `README.md` no longer lists the metadata API as future work and names both functions as shipped.
  - Execution state: pending

- [ ] E-02 Update `CHANGELOG.md` and `TODO.md`.
  - `CHANGELOG.md`, `## [Unreleased]` / `### Added`: add one bullet in the style of the existing entries (bold lead sentence, then detail): `pubrun.register_metadata(data=None, **fields)` merges JSON-serializable values into `manifest.json` `extensions.metadata`; `pubrun.register_seed(value, name="seed")` records seeds in `determinism.registered_seeds` and does not seed any generator; both follow `[events].on_inactive_annotate`, both are exported from every import mode, and a run that registers nothing writes neither section. Add that `pubrun inspect` now suggests `pubrun.register_seed(...)` when no seed is recorded, and that `pubrun bundle` redacts both sections.
  - `TODO.md`, "Removed from Roadmap" / "Determinism Tracking (`[capture.determinism]`)": change reason 4 to say that one explicit `pubrun.register_seed(42)` call (or `pubrun.annotate(seed=42)`) is more explicit and safer and needs no detection. After the reasons, add one sentence that explicit recording shipped as `pubrun.register_seed()`, which writes `determinism.registered_seeds`, while automatic detection and locking stay rejected. Keep the sentence that `[capture.determinism].depth` is reserved.
  - Write no em or en dashes in new text in either file.
  - Depends on: none
  - Expected outcome: `CHANGELOG.md` has the entry, and `TODO.md` keeps the rejection of automatic tracking while naming the new API.
  - Execution state: pending

### Task group 2: Whole-Set validation

- [ ] E-03 Check the three files against the code.
  - Run `grep -n "register_metadata\|register_seed" README.md CHANGELOG.md TODO.md` and confirm that every claim matches `src/pubrun/core.py` (`register_metadata`, `register_seed`) and `src/pubrun/tracker.py` (`Run.to_manifest_dict`) on disk, including the manifest locations and the argument names.
  - Run `grep -n "Custom metadata API" README.md` and confirm it prints nothing.
  - Depends on: E-01, E-02
  - Expected outcome: Every claim matches the code, and the roadmap item is gone.
  - Execution state: pending

- [ ] E-04 Run the required tests 1 to 4 with all children of Set `reg-meta` applied.
  - If a test fails because of code from an earlier child, stop and report the failure with its output; do not fix code in this plan.
  - Depends on: E-03
  - Expected outcome: Required tests 1 to 4 pass. Required test 5 (the CI matrix) is recorded as outstanding.
  - Execution state: pending

## Project conventions discovered (Step 0)

- `CHANGELOG.md` follows Keep a Changelog; new entries go under `## [Unreleased]`, and each bullet starts with a bold summary sentence.
- `AGENTS.md#Agent execution contract` forbids em and en dashes in user-facing prose (`README.md`, `CHANGELOG.md`).
- `AGENTS.md` (the attention-view section) deprecates `TODO.md` as a work surface but keeps it for durable notes. The "Removed from Roadmap" section is such a note, and `docs/architecture.md` section 22 links to it, so this plan corrects it rather than moving it.
- The pending Set `a1130-docs` (orchestrator `236ru9`) also edits `README.md` (child `wjwssz`) and `CHANGELOG.md` (child `n853vh`) for other statements. The runner integrates each lane through its merge-and-revalidate gate; if a hunk conflicts, the later lane rebases its own edits.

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

- Automatic seed detection and seed locking.
  - Carrier-Declined: rejected in `TODO.md` "Removed from Roadmap" / "Determinism Tracking"; this plan keeps that decision.
- A remote experiment-tracking server and dataset versioning.
  - Carrier-Declined: listed as Non-Goals in `docs/architecture.md` section 20; `register_metadata()` only writes the local `manifest.json`.

## Scope check

- Over-scope: none.
- Under-scope: none. The search during authoring (`grep -n "register_metadata\|register_seed\|Custom metadata" README.md CHANGELOG.md TODO.md`) found only `README.md` Roadmap item 3; the `TODO.md` reason 4 and the missing changelog entry were found by reading those sections.

## Required tests / validation

1. `python3 -m pytest tests/ -q -p no:randomly`
2. `for p in linux win32 darwin; do mypy --platform "$p" || exit 1; done`
3. `aw sanitize --agent`
4. `python3 -m pytest tests/test_register_metadata_seed.py tests/test_import_modes.py tests/test_api.py tests/test_reproducibility_assessment.py tests/test_diff_regression.py tests/test_bundle_redact.py -v -p no:randomly`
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
  - Required evidence: Paste the output of both `grep` commands from E-03 (the second must be empty), and for each claim name the symbol in `src/pubrun/core.py` or `src/pubrun/tracker.py` that it was checked against.
  - Observed evidence:
  - Result: pending

- [ ] V-04 validates E-04
  - Required evidence: Paste the final summary line of required tests 1 and 4 with zero failed, the output of required test 2 showing `Success: no issues found` for `linux`, `win32`, and `darwin`, and the `result` record of required test 3 with status `pass`. State that the CI matrix confirmation (required test 5) is outstanding until the maintainer pushes.
  - Observed evidence:
  - Result: pending

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

Execution contract (applies once a human approves this plan):
1. **Open questions gate:** No open questions.
2. **Scope fence:** Edit only the three files in `- Scope-Paths:`. Do not change code, tests, or other documents; if a test fails or a claim does not match the code, stop and report. If another path must change, justify it with `--scope-reason` at finalization; stop only for a genuinely unsafe condition.
3. **Honesty rule:** Paste actual command output in every `V-*` `Observed evidence:` field. Never claim that tests passed without running them, and never report the CI matrix result before it exists.
4. **Path-scoped commits:** Commit only this plan's files with `aw commit yaubi3 -- <paths>`. Never use `git add -A`, and never push.
5. **Lifecycle transition:** After every `E-*` item is `performed`, every `V-*` item is `pass`, and `aw ipd lint --phase pre-transition` conforms, report the result in a managed lane so the runner finalizes. Outside a managed lane, run `aw ipd finalize yaubi3 --actor '<agent/model>' --message '<summary>' --apply`.
