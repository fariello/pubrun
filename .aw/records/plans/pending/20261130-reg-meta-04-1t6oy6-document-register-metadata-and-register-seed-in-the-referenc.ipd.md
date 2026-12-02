# IPD: Document register_metadata and register_seed in the reference docs

- Date: 2026-11-30
- Kind: child
- Concern: After children `7322ph`, `uf51ef`, and `jc08t4`, `pubrun.register_metadata()` and `pubrun.register_seed()` are public Application Programming Interface (API) functions and write `extensions.metadata` and `determinism` into `manifest.json` (JavaScript Object Notation (JSON)). The reference documents still say the opposite: `docs/functional_spec.md` section `14.3 Deferred APIs (Future Work)` lists both as "planned but not implemented", `docs/manifest.md` says the schema defines `determinism` and `extensions` "which `pubrun` does not write", and four places list the seven functions that `[events].on_inactive_annotate` governs, which becomes nine.
- Scope: Document both functions and the two manifest sections in `docs/api.md`, `docs/functional_spec.md`, `docs/manifest.md`, `docs/configuration.md`, and `docs/architecture.md`, and update the `on_inactive_annotate` comment in `src/pubrun/resources/default.toml`. `README.md`, `CHANGELOG.md`, and `TODO.md` are child `yaubi3`.
- Scope-Paths: docs/api.md, docs/functional_spec.md, docs/manifest.md, docs/configuration.md, docs/architecture.md, src/pubrun/resources/default.toml
- Item-Dependencies: executed:7322ph, executed:uf51ef, executed:jc08t4
- Status: approved
- Readiness: go-pending-approval
- Review-Depth: complex
- Work-Kind: feature
- Priority: low
- From-Backlog: nwua8b
- Set: reg-meta
- Order: 4
- Highest E allocated: 04
- Author: Claude Opus 5.5
- Id: 1t6oy6
- Approval: 2026-12-02, recorded via aw ipd set: status set to approved

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md`, including requirement 12 (diagrams).

## Workflow history

- 2026-12-02 approved (aw set): status set to approved
- 2026-12-01 /plan-review (Antigravity / Gemini 4 Neon (High)): APPROVE WITH REVISIONS APPLIED; PR-001..PR-004
- 2026-12-01 draft (Claude Opus 5.5): created.

## Goal

Make the reference documents describe the behavior that the code has after children `7322ph`, `uf51ef`, and `jc08t4`:

- `register_metadata(data=None, **fields)` merges top-level keys into `extensions.metadata` (`fields` wins over `data` for the same key, and a later call replaces an earlier value for the same top-level key); values must be JSON-serializable without `NaN` or `Infinity`; an empty call (`register_metadata()` or `register_metadata({})`) is a valid no-op.
- `register_seed(value, name="seed")` strips surrounding whitespace from `name` and records `{name, value}` in `determinism.registered_seeds`; registering the same stripped name again replaces its value in place (keeping its position); `None` is rejected; it records only and never seeds a generator.
- Both raise `TypeError` or `ValueError` on invalid arguments, with or without an active run, follow `[events].on_inactive_annotate` when no run is active (including ghost mode), and are thread-safe and fork-safe.
- A run that registers nothing writes neither `extensions` nor `determinism`.
- `pubrun inspect` counts registered seeds (alongside `events.jsonl` seed annotations) and suggests `pubrun.register_seed(...)` (or `pubrun.annotate(seed=...)`) when none are recorded.
- `pubrun bundle` scrubs home paths, usernames, secret-key values, and tokens in both `extensions.metadata` and `determinism.registered_seeds` while preserving non-identifying values.

The executor reads the code on disk before writing, and the code wins over this list if they differ (see the scope fence).

## Detailed Implementation Checklist (TODO)

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: write for a modest executor that cannot hold much in its head. Each E-item is one step (one concern, about one file, executable in one focused pass) and its V-item names each unit it covers with its own check; a plan stays at about 5 E-items and 8 work Scope-Paths, else split it into more child plans (guidance, `IPD-Z603`). Accepted execution states: blocked, failed, pending, performed; terminal gate demands 'performed'.

### Task group 1: API reference

- [ ] E-01 Document both functions in `docs/api.md`.
  - Section `docs/api.md#3. Custom Annotations`: add `` ### `pubrun.register_metadata(data=None, **fields)` `` and `` ### `pubrun.register_seed(value, name="seed")` `` subsections after the `annotate` subsection (matching the backticked heading style of `` ### `pubrun.annotate(message=None, **payload)` ``). Each gives the arguments, the merge or in-place replace rule (including stripped `name` matching and no-op empty `register_metadata()`), the errors, the inactive-run behavior, the manifest location, and a short example. Add a sentence that `annotate()` writes to `events.jsonl` while these two write into `manifest.json`. In `register_seed`, state that it records only, does not call `random.seed()` or any library function, and that automatic seed detection was declined (link `../TODO.md#removed-from-roadmap`).
  - Update the sentence "Despite its name, `on_inactive_annotate` governs all seven functions ..." to nine functions, listing `register_metadata()` and `register_seed()` after `register_output()`.
  - Add two rows to `docs/api.md#API Summary` (after `register_output(path, ...)`, with `Yes (configurable)` in the `Safe without active run?` column) and two rows to `docs/api.md#Threading Model` (`register_metadata()` and `register_seed()`, both `Safe from any thread.`).
  - Write no em or en dashes in new text; `AGENTS.md#Agent execution contract` forbids them in user-facing prose.
  - Depends on: none
  - Expected outcome: `docs/api.md` documents both functions in section 3, lists them in `## API Summary` and `## Threading Model`, and names nine functions in the inactive-policy sentence.
  - Execution state: pending

### Task group 2: Specification, manifest, configuration, and architecture

- [ ] E-02 Update `docs/functional_spec.md` and `docs/manifest.md`.
  - `docs/functional_spec.md#5.2 Configured but Not Yet Implemented`: in the `Determinism` row, keep that `[capture.determinism]` has `depth = "off"` with no automatic capture engine implemented, and add that explicit seed recording uses `pubrun.register_seed()`.
  - `docs/functional_spec.md#14.1 Implemented Functions`: add a row for each function to the API table, and change "all seven inactive-guarded functions" in the `annotate` row to nine, listing `register_metadata()` and `register_seed()` after `register_output()`.
  - `docs/functional_spec.md#14.3 Deferred APIs (Future Work)`: remove the two bullets and the sentence "The following APIs are planned but not implemented:". Keep the paragraph about the retired `register_artifact()`. Because no deferred API remains, retitle the section `### 14.3 Retired APIs`.
  - `docs/manifest.md#Top-Level Fields`, the paragraph "The JSON Schema also defines `artifacts`, `determinism`, and `extensions`, which `pubrun` does not write ...": say that `pubrun` writes `extensions` and `determinism` only when a run calls `register_metadata()` or `register_seed()`, that it never writes `artifacts`, and that `[capture.determinism]` stays reserved.
  - `docs/manifest.md`: add `` ## `extensions` (optional) `` and `` ## `determinism` (optional) `` sections before `` ## `scheduler` (optional) `` (matching the backticked heading style of `docs/manifest.md`), each with a field table (`extensions.metadata` as an object; `determinism.registered_seeds[]` with `name` string and `value` any JSON value; `determinism.capture_state`), a short example, and a note that `pubrun bundle` scrubs home paths, usernames, secret-key values, and tokens in them. State that `determinism.python_hash_seed` is defined by the schema but not written.
  - Write no em or en dashes in new text (`AGENTS.md#Agent execution contract`).
  - Depends on: none
  - Expected outcome: Neither file says the two APIs are unimplemented or that `pubrun` never writes `extensions` or `determinism`, and both sections and tables are internally consistent.
  - Execution state: pending

- [ ] E-03 Update `docs/configuration.md`, `docs/architecture.md`, and `src/pubrun/resources/default.toml`.
  - `docs/configuration.md`, `[events]` table, `on_inactive_annotate` row: add `register_metadata()` and `register_seed()` after `register_output()`.
  - `docs/configuration.md`, `[capture.determinism]` `depth` row: keep "Reserved (currently without effect)" and add that explicit seed recording through `pubrun.register_seed()` works regardless of this key.
  - `docs/architecture.md#16. Public API`: in the module-level function table (`Core primitives exposed at module level`), add two rows for `register_metadata()` and `register_seed()` after `register_output()`.
  - `src/pubrun/resources/default.toml`, the comment above `on_inactive_annotate = "ignore"`: add `register_metadata()` and `register_seed()` after `register_output()` in the function list. Do not change any key or value, and keep the `RESERVED (no effect)` comment of `[capture.determinism]`, which `tests/test_cli.py::TestCliErgonomicsAndCompat2ge0ea.test_default_toml_comments_accuracy_and_gpu_clock_active` checks for.
  - Write no em or en dashes in new text (`AGENTS.md#Agent execution contract`).
  - Depends on: none
  - Expected outcome: All three files list both functions where they list the other inactive-guarded or module-level functions, and `default.toml` keeps every key, value, and required `RESERVED (no effect)` comment intact.
  - Execution state: pending

### Task group 3: Check against the code

- [ ] E-04 Check the documentation against the code and run the required tests.
  - Run ``grep -rn -E 'planned but not implemented|all seven|which .pubrun. does not write|register_input\(\)`?, and `?register_output\(\)|register_output\(\)\) are called' docs/ src/pubrun/resources/default.toml`` and fix every match in scope that refers to the inactive-guarded function list or the deferred APIs. During authoring it matched seven lines: `docs/configuration.md` (the `on_inactive_annotate` row), `docs/manifest.md` (the schema paragraph), `docs/api.md` (the inactive sentence), `docs/functional_spec.md` (the `annotate` row and section 14.3), `src/pubrun/resources/default.toml` (the `on_inactive_annotate` comment), and an unrelated `docs/functional_spec.md` line about "all seven read commands" of the Command-Line Interface (CLI), which stays. After E-01 to E-03, listing the new names after `register_output()` eliminates all six stale matches.
  - Confirm each documented behavior against `src/pubrun/core.py::register_metadata`, `src/pubrun/core.py::register_seed`, and `src/pubrun/tracker.py::Run.to_manifest_dict` on disk, and paste the verification probe that shows it: run `PYTHONPATH=src python3 -c "..."` using `tempfile.TemporaryDirectory()` as `output_dir` with `pubrun.noauto`, calling `start(output_dir=tmp)`, `register_metadata(a=1)`, `register_metadata(a=2, b=3)`, `register_seed(1)`, `register_seed(2)`, `register_seed(5, name="numpy")`, and `stop()` (inside `try ... finally`), then reading `manifest.json` from `run.run_dir` and printing its `extensions` and `determinism` sections (so no stray `runs/` directory is created in the checkout and the worktree's `src/` is imported).
  - Run required tests 1 to 3.
  - Depends on: E-01, E-02, E-03
  - Expected outcome: The `grep` finds only the unrelated CLI line, the printed manifest matches the documented rules (`{"metadata": {"a": 2, "b": 3}}` and seeds `[{"name": "seed", "value": 2}, {"name": "numpy", "value": 5}]`), no stray `runs/` directory is left in the checkout, and required tests 1 to 3 pass (collected test counts re-derived at execution time).
  - Execution state: pending

## Project conventions discovered (Step 0)

- `AGENTS.md#Doc-sync discipline` asks for documentation to match the code after a user-visible change, checked against the code.
- `AGENTS.md#Agent execution contract` forbids em and en dashes in user-facing prose such as `docs/`.
- `docs/functional_spec.md` is a reference document, not a lifecycle `.spec.md`.
- `tests/test_cli.py::TestCliErgonomicsAndCompat2ge0ea.test_default_toml_comments_accuracy_and_gpu_clock_active` runs `pubrun show default config` and checks the shipped `default.toml` comments, including the text `RESERVED (no effect)`.
- Approved pending plans in other Sets also edit some of these six files for unrelated sections: Set `a1130-docs` (`p577gc` on `docs/api.md`, `pymiot` on `docs/manifest.md`, `mwjvg3` on `docs/configuration.md` and `src/pubrun/resources/default.toml`, `th06j4` on `docs/architecture.md` and `docs/functional_spec.md`), Set `a1130-bugs` (`92iawz`, `c63js0`, `ny80gv`, `pug9c6`, `d8nsud`), Set `sched-recon` (`qdem95`), Set `win-tree` (`20ickl`), and Set `uu8jmp` (`ev5v7m`). The runner integrates each lane through its merge-and-revalidate gate; if a hunk conflicts, the later lane rebases its own edits.

## Findings

| ID | Concerns | Severity | Remediation Risk | Persona | Summary |
|---|---|---|---|---|---|
| `RM-07` | documentation | Medium | Low | Naive User | After the Set, five reference documents and one shipped comment would still call the APIs unimplemented, say `pubrun` never writes `extensions` or `determinism`, or omit the two functions from the inactive-policy lists. |

## Proposed changes (ordered, validatable)

1. `E-01` (`docs/api.md`): function reference, `## API Summary`, and `## Threading Model`.
2. `E-02` (`docs/functional_spec.md`, `docs/manifest.md`): section 5.2 note, API table, retired-API section, schema paragraph, and manifest sections.
3. `E-03` (`docs/configuration.md`, `docs/architecture.md`, `src/pubrun/resources/default.toml`): inactive-policy lists, section 16 API table, and determinism note.
4. `E-04`: check against the code and run the required tests.

## Deferred / out of scope (with reason)

- A new worked example under `examples/`.
  - Carrier-Declined: not required by backlog item `nwua8b`; the `docs/api.md` examples cover the calls.

## Scope check

- Over-scope: none.
- Under-scope: none. The Step 0 search of `docs/` and `src/pubrun/resources/default.toml` for the deferred-API text, the "does not write" text, and the inactive-guarded function lists found only the places listed in E-01 to E-03. `README.md`, `CHANGELOG.md`, and `TODO.md` are child `yaubi3`.

## Required tests / validation

1. `python3 -m pytest tests/test_cli.py -k "default_toml_comments" -v --no-cov -p randomly`
2. `python3 -m pytest tests/test_api.py tests/test_register_metadata_seed.py -q --no-cov -p randomly`
3. `aw sanitize --agent`

## Spec / documentation sync

This plan is the reference documentation sync for the Set. No `.spec.md` governs the public API, so no spec is amended.

## Open questions

- none.

## Validation and cross-check (verify before reporting done)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'. Runtime-demonstration reachability rule: for each `V-*` item demanding the software be observed acting (such as a run, a dispatch, or a transition), as distinct from items demanding a diff, a file's content, or a test result, which are reachable by construction, name the code path that produces the observation or the sibling `E-*` that creates it, else the demand is UNDER-SCOPE.

- [ ] V-01 validates E-01
  - Required evidence: Paste `git diff -- docs/api.md`, showing both new subsections under `## 3. Custom Annotations`, the nine-function inactive-policy sentence, and both new rows in `## API Summary` and `## Threading Model`.
  - Observed evidence:
  - Result: pending

- [ ] V-02 validates E-02
  - Required evidence: Paste `git diff -- docs/functional_spec.md docs/manifest.md`, showing the section 5.2 note, the two API rows, the changed `annotate` row, the retitled section 14.3, the changed schema paragraph, and the two new optional manifest sections (`extensions` and `determinism`).
  - Observed evidence:
  - Result: pending

- [ ] V-03 validates E-03
  - Required evidence: Paste `git diff -- docs/configuration.md docs/architecture.md src/pubrun/resources/default.toml` (showing the new rows in `docs/architecture.md#16. Public API` and the updated comments/tables) and the `PASSED` line of required test 1 (zero failed, zero skipped).
  - Observed evidence:
  - Result: pending

- [ ] V-04 validates E-04
  - Required evidence: Paste the `grep` output (only the unrelated "all seven read commands" line in `docs/functional_spec.md`), the printed `extensions` and `determinism` from the isolated `PYTHONPATH=src python3 -c` run that E-04 performs (starting and stopping its own run inside `tempfile.TemporaryDirectory()` with `pubrun.noauto`), the final summary line of required test 2 (re-derived collected/passed count, zero failed, zero skipped), and the `result` record of required test 3 (`aw sanitize --agent`) showing `"outcome":"clean"`, `"exit":0`, and `"findings":0`.
  - Observed evidence:
  - Result: pending

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

Execution contract (applies once a human approves this plan):
1. **Open questions gate:** No open questions.
2. **Scope fence:** Edit only the six files in `- Scope-Paths:`. Document the behavior of the code on disk; if it differs from the Goal list (for example a different manifest location chosen at plan review of `7322ph`), document the code and note the difference in `V-04`. Do not change code. If another path must change, justify it with `--scope-reason` at finalization; stop only for a genuinely unsafe condition.
3. **Honesty rule:** Paste actual command output in every `V-*` `Observed evidence:` field. Never claim that tests passed without running them.
4. **Path-scoped commits:** Commit only this plan's files with `aw commit 1t6oy6 -- <paths>`. Never use `git add -A`, and never push.
5. **Lifecycle transition:** After every `E-*` item is `performed`, every `V-*` item is `pass`, and `aw ipd lint --phase pre-transition` conforms, report the result in a managed lane so the runner finalizes. Outside a managed lane, run `aw ipd finalize 1t6oy6 --actor '<agent/model>' --message '<summary>' --apply`. Never hand-roll `git mv` to `executed/`.
