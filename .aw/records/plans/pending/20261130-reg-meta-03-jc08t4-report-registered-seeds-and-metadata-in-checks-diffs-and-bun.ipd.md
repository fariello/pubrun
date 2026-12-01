# IPD: Report registered seeds and metadata in checks, diffs, and bundles

- Date: 2026-11-30
- Kind: child
- Concern: Three readers of `manifest.json` meet the two new sections from child `7322ph`. First, `pubrun inspect` (`_assess_capture_completeness` in `src/pubrun/report/reproducibility.py`) already reads `determinism.registered_seeds`, but when no seed is recorded its finding `determinism_seeds_not_recorded` still suggests `pubrun.annotate(seed=...)` instead of the new dedicated API. Second, `pubrun diff` flattens `extensions.metadata` and `determinism.registered_seeds`; no test pins that a changed seed or metadata value is reported. Third, `pubrun bundle` redacts `extensions` and `determinism` with `redact_manifest_for_bundle` in `src/pubrun/bundle/redact.py`; a probe during authoring showed that this already produces a schema-valid, share-safe manifest, but no test pins it for the new sections.
- Scope: Change the `determinism_seeds_not_recorded` suggestion text and update the two tests that assert it. Add regression tests for the diff and bundle behavior of the new sections. No diff or bundle production code changes unless a new test fails, which E-04 handles by stopping.
- Scope-Paths: src/pubrun/report/reproducibility.py, tests/test_cli.py, tests/test_reproducibility_assessment.py, tests/test_diff_regression.py, tests/test_bundle_redact.py
- Item-Dependencies: executed:7322ph
- Status: to-review
- Work-Kind: feature
- Priority: low
- From-Backlog: nwua8b
- Set: reg-meta
- Order: 3
- Highest E allocated: 04
- Author: Claude Opus 5.5
- Id: jc08t4

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md` (`.agents/workflows/technical-writing/technical-writing.md` in a legacy-layout install), including requirement 12 (diagrams).

## Workflow history

- 2026-12-01 draft (Claude Opus 5.5): created.

## Goal

Make the three manifest readers handle the new sections correctly, and pin that with tests:

| Reader | Behavior after this plan |
|---|---|
| `pubrun inspect` | A manifest with `determinism.registered_seeds` gets no `determinism_seeds_not_recorded` finding (unchanged). A manifest without seeds gets the finding with the suggestion `pubrun.register_seed(...)`, and the suggestion still names `pubrun.annotate(seed=...)` as an alternative, because `_has_recorded_seed_annotation` still accepts seed annotations. |
| `pubrun diff` | A changed seed value is reported as `modified` under `determinism.registered_seeds.<index>.value`, and a changed metadata value as `modified` under `extensions.metadata.<key>`. During authoring, `compare_manifests` already produced exactly these keys at `depth="standard"`; this plan adds the test. |
| `pubrun bundle` | `redact_manifest_for_bundle` scrubs home paths, usernames, and tokens inside `extensions.metadata` and `determinism.registered_seeds`, keeps non-identifying values such as `{"name": "numpy", "value": 42}` and `{"lr": 0.01}`, and its output validates against the schema and passes `check_manifest_share_safe`. |

## Detailed Implementation Checklist (TODO)

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: write for a modest executor that cannot hold much in its head. Each E-item is one step (one concern, about one file, executable in one focused pass) and its V-item names each unit it covers with its own check; a plan stays at about 5 E-items and 8 work Scope-Paths, else split it into more child plans (guidance, `IPD-Z603`). Accepted execution states: blocked, failed, pending, performed; terminal gate demands 'performed'.

### Task group 1: Inspect suggestion

- [ ] E-01 Change the `determinism_seeds_not_recorded` suggestion in `_assess_capture_completeness` in `src/pubrun/report/reproducibility.py`.
  - Replace the suggestion string "Record random seeds explicitly with `pubrun.annotate(seed=...)` if your workflow requires deterministic random state." with "Record random seeds explicitly with `pubrun.register_seed(...)` (or `pubrun.annotate(seed=...)`) if your workflow requires deterministic random state."
  - Do not change the finding code, severity (`INFO`), message, category, `evidence_status`, or `impact`, and do not change `_has_recorded_seed_annotation`.
  - Depends on: none
  - Expected outcome: The finding's suggestion names `pubrun.register_seed(...)` first; everything else about the finding is unchanged.
  - Execution state: pending

- [ ] E-02 Update the inspect tests.
  - `tests/test_cli.py::test_reproducibility_schema_version_seed_annotation_humanized_and_utf8_git`: change `assert "pubrun.annotate(seed=...)" in det_f[0]["suggestion"]` to also assert `"pubrun.register_seed(...)" in det_f[0]["suggestion"]`, and update the comment above it.
  - `tests/test_reproducibility_assessment.py`: add a test that builds a real manifest with child `7322ph`'s API (`pubrun.core.start()`, `pubrun.core.register_seed(42)`, `pubrun.core.stop()` in `tmp_path`), reads `manifest.json`, and passes it to `assess_manifest_reproducibility`; assert that no finding has code `determinism_seeds_not_recorded`. Add a second case without the `register_seed` call and assert that the finding is present with `register_seed` in its suggestion.
  - Depends on: E-01
  - Expected outcome: Both tests pass, and the new test covers the path from the public API through the written manifest to the assessment.
  - Execution state: pending

### Task group 2: Diff and bundle regression tests

- [ ] E-03 Add regression tests for diff and bundle behavior.
  - `tests/test_diff_regression.py`: add a test that builds two manifests differing only in `extensions.metadata.lr` (`0.01` and `0.02`) and in `determinism.registered_seeds[0].value` (`1` and `2`), calls `pubrun.analysis.diff.compare_manifests(a, b, ignores, depth="standard")` with `ignores` taken from `resolve_config()["diff"]["ignore_standard"]`, and asserts that `modified` has exactly the keys `extensions.metadata.lr` and `determinism.registered_seeds.0.value` with the expected old and new values. Repeat at `depth="basic"` with `ignore_basic` and assert the same two keys, because neither section is in the basic ignore list and a user who changes a seed should see it at every depth.
  - `tests/test_bundle_redact.py`: add a test that starts from `_rich_unredacted_manifest()`, sets `extensions = {"metadata": {...}}` with an experiment name, a float, a value under the user's home directory (built with `_linux_home`), a key named `api_token`, the bare username, and a nested `_fake_tok("ghp_")` value, and sets `determinism = {"registered_seeds": [{"name": "numpy", "value": 42}, {"name": "data", "value": <home path>}], "capture_state": {"status": "complete"}}`. Run `redact_manifest_for_bundle`; assert that the output validates against `_MANIFEST_SCHEMA`, that `check_manifest_share_safe(...).safe is True`, that the experiment name, the float, and `{"name": "numpy", "value": 42}` are preserved exactly, and that no output string under either section contains the home path, the username, or the token.
  - Depends on: none
  - Expected outcome: Both tests pass against the unchanged diff and bundle code.
  - Execution state: pending

- [ ] E-04 Run the required tests 1 to 4.
  - If a new E-03 test fails, stop and report the failure with its output. A failure means `src/pubrun/analysis/diff.py` or `src/pubrun/bundle/redact.py` needs a production fix, which is outside this plan's scope and needs a corrective plan or a reviewed scope change.
  - Depends on: E-02, E-03
  - Expected outcome: All four commands pass.
  - Execution state: pending

## Project conventions discovered (Step 0)

- `_assess_capture_completeness` treats either a non-empty `determinism.registered_seeds` list or a seed annotation in `events.jsonl` (`_has_recorded_seed_annotation`) as "seeds recorded". `assess_manifest_reproducibility` excludes `determinism_seeds_not_recorded` when deciding whether an informational finding downgrades the category, so the finding stays a reminder only.
- `redact_manifest_for_bundle` scrubs `extensions` with `_redact_freeform_object(..., schema_extensions_top_level=True)` and then runs `_scrub_json_tree` over the whole manifest; `_SCHEMA_STRUCTURAL_KEYS` in `src/pubrun/bundle/share_safety.py` already includes `determinism`, `registered_seeds`, `name`, `value`, and `extensions`.
- `tests/test_bundle_redact.py` builds credential-shaped strings at runtime with `_fake_tok` and home paths with `_linux_home`, so the repository holds no literal secrets or home paths. New tests must use the same helpers.
- `AGENTS.md#Agent execution contract` forbids tests that read source code; every test here calls the functions and asserts on their output.

## Findings

| ID | Concerns | Severity | Remediation Risk | Persona | Summary |
|---|---|---|---|---|---|
| `RM-04` | self-documentation | Low | Low | Naive User | `pubrun inspect` suggests `pubrun.annotate(seed=...)` for unrecorded seeds even though a dedicated API will exist. |
| `RM-05` | testing | Low | Low | Skeptic | No test pins how `pubrun diff` reports changed registered seeds and metadata. |
| `RM-06` | privacy | Medium | Low | Red Teamer | User-registered values can contain paths, usernames, or tokens; no test pins that `pubrun bundle` scrubs them in the two new sections. |

## Proposed changes (ordered, validatable)

1. `E-01` (`src/pubrun/report/reproducibility.py`): suggestion text.
2. `E-02` (`tests/test_cli.py`, `tests/test_reproducibility_assessment.py`): inspect tests.
3. `E-03` (`tests/test_diff_regression.py`, `tests/test_bundle_redact.py`): diff and bundle regression tests.
4. `E-04`: required tests.

## Deferred / out of scope (with reason)

- Showing registered metadata and seeds in `pubrun show` or `pubrun methods` text output.
  - Carrier-Declined: not part of backlog item `nwua8b`; the data is in `manifest.json`, which `pubrun show --json` already prints.
- Adding an RO-Crate property for registered seeds in `src/pubrun/bundle/rocrate.py`.
  - Carrier-Declined: not part of backlog item `nwua8b`; the redacted manifest inside the bundle already carries the values.

## Scope check

- Over-scope: none.
- Under-scope: none. The only production change is the suggestion text; diff and bundle behavior was confirmed correct during authoring and is pinned by E-03.

## Required tests / validation

1. `python3 -m pytest tests/test_reproducibility_assessment.py tests/test_diff_regression.py tests/test_bundle_redact.py -v -p no:randomly`
2. `python3 -m pytest tests/test_cli.py -k "seed_annotation" -v -p no:randomly`
3. `python3 -m pytest tests/ -q -p no:randomly`
4. `for p in linux win32 darwin; do mypy --platform "$p" || exit 1; done`

## Spec / documentation sync

No `.spec.md` governs `pubrun inspect` findings. The `pubrun inspect` description in `docs/cli.md` names seeds only in general terms ("Capture Completeness ... and seeds"), so it stays accurate. The new suggestion is documented by child `1t6oy6`.

## Open questions

- none.

## Validation and cross-check (verify before reporting done)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'. Runtime-demonstration reachability rule: for each `V-*` item demanding the software be observed acting (such as a run, a dispatch, or a transition), as distinct from items demanding a diff, a file's content, or a test result, which are reachable by construction, name the code path that produces the observation or the sibling `E-*` that creates it, else the demand is UNDER-SCOPE.

- [ ] V-01 validates E-01
  - Required evidence: Paste `git diff -- src/pubrun/report/reproducibility.py`, showing that only the suggestion string changed.
  - Observed evidence:
  - Result: pending

- [ ] V-02 validates E-02
  - Required evidence: Paste the `PASSED` line of required test 2 and the `PASSED` lines of both new cases in `tests/test_reproducibility_assessment.py` from required test 1. The new cases create their own runs through `pubrun.core.start()` and `pubrun.core.stop()` (E-02).
  - Observed evidence:
  - Result: pending

- [ ] V-03 validates E-03
  - Required evidence: Paste `git diff --stat -- src/pubrun/analysis src/pubrun/bundle` (empty, showing that no diff or bundle production code changed) and the `PASSED` lines of the new tests in `tests/test_diff_regression.py` and `tests/test_bundle_redact.py` from required test 1.
  - Observed evidence:
  - Result: pending

- [ ] V-04 validates E-04
  - Required evidence: Paste the final summary line of required tests 1 and 3 with zero failed, and the output of required test 4 showing `Success: no issues found` for `linux`, `win32`, and `darwin`.
  - Observed evidence:
  - Result: pending

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

Execution contract (applies once a human approves this plan):
1. **Open questions gate:** No open questions.
2. **Scope fence:** Edit only the five files in `- Scope-Paths:`. Do not change `src/pubrun/analysis/` or `src/pubrun/bundle/`; if a new diff or bundle test fails, stop and report. If another path must change, justify it with `--scope-reason` at finalization; stop only for a genuinely unsafe condition.
3. **Honesty rule:** Paste actual command output in every `V-*` `Observed evidence:` field. Never claim that tests passed without running them.
4. **Path-scoped commits:** Commit only this plan's files with `aw commit jc08t4 -- <paths>`. Never use `git add -A`, and never push.
5. **Lifecycle transition:** After every `E-*` item is `performed`, every `V-*` item is `pass`, and `aw ipd lint --phase pre-transition` conforms, report the result in a managed lane so the runner finalizes. Outside a managed lane, run `aw ipd finalize jc08t4 --actor '<agent/model>' --message '<summary>' --apply`.
