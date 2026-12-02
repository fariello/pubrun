# IPD: Report registered seeds and metadata in checks, diffs, and bundles

- Date: 2026-11-30
- Kind: child
- Concern: Three readers of `manifest.json` meet the two new sections from child `7322ph`. First, `pubrun inspect` (`src/pubrun/report/reproducibility.py::_assess_capture_completeness`) already reads `determinism.registered_seeds`, but when no seed is recorded its finding `determinism_seeds_not_recorded` still suggests `pubrun.annotate(seed=...)` instead of the new dedicated Application Programming Interface (API). Second, `pubrun diff` flattens `extensions.metadata` and `determinism.registered_seeds`; no test pins that a changed seed or metadata value is reported. Third, `pubrun bundle` redacts `extensions` and `determinism` with `src/pubrun/bundle/redact.py::redact_manifest_for_bundle`; a probe during authoring showed that this already produces a schema-valid, share-safe manifest, but no test pins it for the new sections.
- Scope: Change the `determinism_seeds_not_recorded` suggestion text, update the existing Command-Line Interface (CLI) test that asserts it, and add a new reproducibility-assessment test covering seeded and unseeded runs. Add regression tests for the diff and bundle behavior of the new sections. No diff or bundle production code changes unless a new test fails, which E-04 handles by stopping.
- Scope-Paths: src/pubrun/report/reproducibility.py, tests/test_cli.py, tests/test_reproducibility_assessment.py, tests/test_diff_regression.py, tests/test_bundle_redact.py
- Item-Dependencies: executed:7322ph
- Status: executed
- Readiness: go-pending-approval
- Review-Depth: complex
- Work-Kind: feature
- Priority: low
- From-Backlog: nwua8b
- Set: reg-meta
- Order: 3
- Highest E allocated: 04
- Author: Claude Opus 5.5
- Id: jc08t4

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md`, including requirement 12 (diagrams).

## Workflow history

- 2026-12-02 executed (aw agy run model=Gemini-4-Neon-High): aw agy run self-finalize: jc08t4 verified (set reg-meta, attempt 1).
- 2026-12-02 approved (aw set): status set to approved
- 2026-12-01 /plan-review (Antigravity / Gemini 4 Neon (High)): APPROVE WITH REVISIONS APPLIED; PR-001..PR-003
- 2026-12-01 draft (Claude Opus 5.5): created.

## Goal

Make the three manifest readers handle the new sections correctly, and pin that behavior with tests:

| Reader | Behavior after this plan |
|---|---|
| `pubrun inspect` | A manifest with `determinism.registered_seeds` gets no `determinism_seeds_not_recorded` finding (unchanged). A manifest without seeds gets the finding with the suggestion `pubrun.register_seed(...)`, and the suggestion still names `pubrun.annotate(seed=...)` as an alternative, because `src/pubrun/report/reproducibility.py::_has_recorded_seed_annotation` still accepts seed annotations. |
| `pubrun diff` | A changed seed value is reported as `modified` under `determinism.registered_seeds.<index>.value`, and a changed metadata value as `modified` under `extensions.metadata.<key>`. During authoring, `src/pubrun/analysis/diff.py::compare_manifests` already produced exactly these keys at `depth="standard"` and `depth="basic"`; this plan adds the test. |
| `pubrun bundle` | `src/pubrun/bundle/redact.py::redact_manifest_for_bundle` scrubs home paths, usernames, secret-key values, and tokens inside `extensions.metadata` and `determinism.registered_seeds`, keeps non-identifying values such as `{"name": "numpy", "value": 42}` and `{"lr": 0.01}`, and produces output that validates against `schemas/manifest.schema.json` and passes `src/pubrun/bundle/share_safety.py::check_manifest_share_safe`. |

## Detailed Implementation Checklist (TODO)

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: write for a modest executor that cannot hold much in its head. Each E-item is one step (one concern, about one file, executable in one focused pass) and its V-item names each unit it covers with its own check; a plan stays at about 5 E-items and 8 work Scope-Paths, else split it into more child plans (guidance, `IPD-Z603`). Accepted execution states: blocked, failed, pending, performed; terminal gate demands 'performed'.

### Task group 1: Inspect suggestion

- [x] E-01 Change the `determinism_seeds_not_recorded` suggestion in `src/pubrun/report/reproducibility.py::_assess_capture_completeness`.
  - Replace the suggestion string "Record random seeds explicitly with `pubrun.annotate(seed=...)` if your workflow requires deterministic random state." with "Record random seeds explicitly with `pubrun.register_seed(...)` (or `pubrun.annotate(seed=...)`) if your workflow requires deterministic random state."
  - Do not change the finding code, severity (`INFO`), message, category, `evidence_status`, or `impact`, and do not change `src/pubrun/report/reproducibility.py::_has_recorded_seed_annotation`.
  - Depends on: none
  - Expected outcome: The finding's suggestion names `pubrun.register_seed(...)` first; everything else about the finding is unchanged.
  - Execution state: performed

- [x] E-02 Update the inspect tests.
  - `tests/test_cli.py::TestCliErgonomicsAndCompat2ge0ea.test_reproducibility_schema_version_seed_annotation_humanized_and_utf8_git`: change `assert "pubrun.annotate(seed=...)" in det_f[0]["suggestion"]` to also assert `"pubrun.register_seed(...)" in det_f[0]["suggestion"]`, and update the comment above it.
  - `tests/test_reproducibility_assessment.py`: add a test with two cases that build real manifests using child `7322ph`'s API (`src/pubrun/core.py::start(output_dir=str(tmp_path))`, `src/pubrun/core.py::register_seed(42)`, and `src/pubrun/core.py::stop()` inside a `try ... finally` block), read `Path(run.run_dir) / "manifest.json"`, and pass the loaded manifest and `manifest_path=str(manifest_path)` to `src/pubrun/report/reproducibility.py::assess_manifest_reproducibility`. In the seeded case, assert that no finding has code `determinism_seeds_not_recorded`. In the unseeded case (no `register_seed` call), assert that the finding is present and its suggestion contains both `"pubrun.register_seed(...)"` and `"pubrun.annotate(seed=...)"`.
  - Depends on: E-01
  - Expected outcome: Both tests pass, and the new test covers the path from the public API through the written `manifest.json` to the reproducibility assessment.
  - Execution state: performed

### Task group 2: Diff and bundle regression tests

- [x] E-03 Add regression tests for diff and bundle behavior.
  - `tests/test_diff_regression.py`: add a test that builds two manifests differing only in `extensions.metadata.lr` (`0.01` and `0.02`) and in `determinism.registered_seeds[0].value` (`1` and `2`, with matching `name` and `"capture_state": {"status": "complete"}`), calls `src/pubrun/analysis/diff.py::compare_manifests(a, b, _ignores("standard"), depth="standard")` (reusing `tests/test_diff_regression.py::_ignores`, which reads `src/pubrun/config.py::resolve_config`), and asserts that `added == {}`, `removed == {}`, and `modified` has exactly the keys `extensions.metadata.lr` and `determinism.registered_seeds.0.value` with the expected old and new values. Repeat at `depth="basic"` with `_ignores("basic")` and assert the same result, because neither section is in the basic ignore list and a user who changes a seed should see it at every depth.
  - `tests/test_bundle_redact.py`: add a test (using `jsonschema = pytest.importorskip("jsonschema")`) that starts from `tests/test_bundle_redact.py::_rich_unredacted_manifest()`, sets `extensions = {"metadata": {...}}` with an experiment name, a float (`"lr": 0.01`), a value under the user's home directory (built with `tests/test_bundle_redact.py::_linux_home`), a key named `api_token` with a synthetic non-marker secret value, a string containing the bare username, and a nested `tests/test_bundle_redact.py::_fake_tok("ghp_")` value, and sets `determinism = {"registered_seeds": [{"name": "numpy", "value": 42}, {"name": "data", "value": <home path>}, {"name": "owner_seed", "value": <string with bare username>}, {"name": "tok_seed", "value": _fake_tok("ghp_")}], "capture_state": {"status": "complete"}}`. Build `identity = IdentityContext.from_manifest_and_runtime(raw, include_runtime=False)` (`src/pubrun/bundle/share_safety.py::IdentityContext.from_manifest_and_runtime`) and run `src/pubrun/bundle/redact.py::redact_manifest_for_bundle(raw, identity=identity)`. Assert that the output validates against `tests/test_bundle_redact.py::_MANIFEST_SCHEMA`, that `src/pubrun/bundle/share_safety.py::check_manifest_share_safe(redacted, identity=identity).safe is True`, that the experiment name, the float, and `{"name": "numpy", "value": 42}` are preserved exactly, that `redacted["extensions"]["metadata"]["api_token"] == "[REDACTED]"` and its raw secret value is absent, and that no output string under either section contains the home path, the username, or the token.
  - Depends on: none
  - Expected outcome: Both tests pass against the unchanged diff and bundle code.
  - Execution state: performed

- [x] E-04 Run the required tests 1 to 4.
  - If a new E-03 test fails against the unchanged code, stop and report the failure with its output. A failure means `src/pubrun/analysis/diff.py` or `src/pubrun/bundle/redact.py` has an unreviewed defect in diff or privacy-redaction code, which requires a separate reviewed plan rather than an unreviewed production edit here.
  - Depends on: E-02, E-03
  - Expected outcome: All four commands pass (collected test counts and `mypy` source-file counts re-derived at execution time).
  - Execution state: performed

## Project conventions discovered (Step 0)

- `src/pubrun/report/reproducibility.py::_assess_capture_completeness` treats either a non-empty `determinism.registered_seeds` list or a seed annotation in `events.jsonl` (`src/pubrun/report/reproducibility.py::_has_recorded_seed_annotation`) as "seeds recorded". It excludes `determinism_seeds_not_recorded` when deciding whether an informational finding downgrades the category, so the finding stays a reminder only.
- `src/pubrun/bundle/redact.py::redact_manifest_for_bundle` scrubs `extensions` with `src/pubrun/bundle/redact.py::_redact_freeform_object(..., schema_extensions_top_level=True)` and then runs `src/pubrun/bundle/redact.py::_scrub_json_tree` over the whole manifest; `src/pubrun/bundle/share_safety.py::_SCHEMA_STRUCTURAL_KEYS` already includes `determinism`, `registered_seeds`, `name`, `value`, and `extensions`. Bare-username scrubbing in `src/pubrun/bundle/redact.py::_scrub_string` runs only when `identity` (`IdentityContext.from_manifest_and_runtime`) is passed.
- `tests/test_bundle_redact.py` builds credential-shaped strings at runtime with `tests/test_bundle_redact.py::_fake_tok` and home paths with `tests/test_bundle_redact.py::_linux_home`, so the repository holds no literal secrets or home paths. New tests must use the same helpers.
- `AGENTS.md#Agent execution contract` forbids tests that read source code; every test here calls the functions and asserts on their output.
- Approved pending Set `a1130-bugs` also edits `tests/test_bundle_redact.py` (child `xksu8b`) and `src/pubrun/report/reproducibility.py` plus `tests/test_diff_regression.py` (child `d8nsud`, in `_preflight_source`, `_preflight_inputs`, and `path_split` tests, disjoint from `_assess_capture_completeness` and our new tests). The runner integrates each lane through its merge-and-revalidate gate; if a hunk conflicts, the later lane rebases its own edits.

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
  - Carrier-Declined: not part of backlog item `nwua8b`; the data is in `manifest.json` (JavaScript Object Notation (JSON)), which `pubrun show --json` already prints.
- Adding a Research Object Crate (RO-Crate) property for registered seeds in `src/pubrun/bundle/rocrate.py`.
  - Carrier-Declined: not part of backlog item `nwua8b`; the redacted manifest inside the bundle already carries the values.

## Scope check

- Over-scope: none.
- Under-scope: none. The only production change is the suggestion text; diff and bundle behavior was confirmed correct during authoring and is pinned by E-03.

## Required tests / validation

1. `python3 -m pytest tests/test_reproducibility_assessment.py tests/test_diff_regression.py tests/test_bundle_redact.py -v --no-cov -p randomly`
2. `python3 -m pytest tests/test_cli.py -k "seed_annotation" -v --no-cov -p randomly`
3. `python3 -m pytest tests/ -q --no-cov -p randomly`
4. `mypy && mypy --python-version 3.10 && mypy --platform win32 && mypy --platform darwin`

## Spec / documentation sync

No `.spec.md` governs `pubrun inspect` findings. The `pubrun inspect` description in `docs/cli.md` names seeds only in general terms ("Capture Completeness ... and seeds"), so it stays accurate. The new suggestion is documented by child `1t6oy6`.

## Open questions

- none.

## Validation and cross-check (verify before reporting done)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'. Runtime-demonstration reachability rule: for each `V-*` item demanding the software be observed acting (such as a run, a dispatch, or a transition), as distinct from items demanding a diff, a file's content, or a test result, which are reachable by construction, name the code path that produces the observation or the sibling `E-*` that creates it, else the demand is UNDER-SCOPE.

- [x] V-01 validates E-01
  - Required evidence: Paste `git diff -- src/pubrun/report/reproducibility.py`, showing that only the suggestion string changed.
  - Observed evidence:
    ```diff
    diff --git a/src/pubrun/report/reproducibility.py b/src/pubrun/report/reproducibility.py
    index 393f612..2215c84 100644
    --- a/src/pubrun/report/reproducibility.py
    +++ b/src/pubrun/report/reproducibility.py
    @@ -1715,7 +1715,7 @@ def _assess_capture_completeness(
                     INFO,
                     "determinism_seeds_not_recorded",
                     "No random seeds were registered; nondeterminism in numerical or ML libraries is not tracked automatically.",
    -                "Record random seeds explicitly with `pubrun.annotate(seed=...)` if your workflow requires deterministic random state.",
    +                "Record random seeds explicitly with `pubrun.register_seed(...)` (or `pubrun.annotate(seed=...)`) if your workflow requires deterministic random state.",
                     category="capture_completeness",
                     evidence_status="not_checked",
                     impact="informational",
    ```
  - Result: pass

- [x] V-02 validates E-02
  - Required evidence: Paste the `PASSED` line of required test 2 (zero failed, zero skipped) and the `PASSED` lines of both new cases in `tests/test_reproducibility_assessment.py` from required test 1. The new cases create their own runs through `src/pubrun/core.py::start` and `src/pubrun/core.py::stop` (E-02).
  - Observed evidence:
    Required test 2 (`python3 -m pytest tests/test_cli.py -k "seed_annotation" -v --no-cov -p randomly`, `--randomly-seed=3436088077`):
    ```text
    tests/test_cli.py::TestCliErgonomicsAndCompat2ge0ea::test_reproducibility_schema_version_seed_annotation_humanized_and_utf8_git PASSED [100%]

    ====================== 1 passed, 123 deselected in 0.35s =======================
    ```
    Required test 1 (`python3 -m pytest tests/test_reproducibility_assessment.py tests/test_diff_regression.py tests/test_bundle_redact.py -v --no-cov -p randomly`, `--randomly-seed=581816661`):
    ```text
    tests/test_reproducibility_assessment.py::TestRegisteredSeedReproducibilityAssessment::test_assess_manifest_reproducibility_registered_seed_presence_and_suggestion[unseeded] PASSED [ 40%]
    tests/test_reproducibility_assessment.py::TestRegisteredSeedReproducibilityAssessment::test_assess_manifest_reproducibility_registered_seed_presence_and_suggestion[seeded] PASSED [ 41%]
    ```
  - Result: pass

- [x] V-03 validates E-03
  - Required evidence: Paste `git diff --stat -- src/pubrun/analysis src/pubrun/bundle` (empty, showing that no diff or bundle production code changed) and the `PASSED` lines of the new tests in `tests/test_diff_regression.py` and `tests/test_bundle_redact.py` from required test 1, with zero skipped (a `jsonschema` skip is a failure here, because `jsonschema` is a dev dependency in `pyproject.toml`).
  - Observed evidence:
    `git diff --stat -- src/pubrun/analysis src/pubrun/bundle`:
    ```text
    (empty output, exit code 0)
    ```
    Required test 1 (`collected 121 items`, `121 passed in 15.79s`, zero failed, zero skipped):
    ```text
    tests/test_diff_regression.py::TestRegisteredMetadataAndSeedsDiff::test_changed_metadata_and_registered_seed_reported_at_standard_and_basic_depths PASSED [ 22%]
    tests/test_bundle_redact.py::TestRegisteredMetadataAndSeedsBundleRedaction::test_registered_metadata_and_seeds_redaction_preserves_safe_values_and_scrubs_secrets PASSED [ 80%]
    ```
  - Result: pass

- [x] V-04 validates E-04
  - Required evidence: Paste the final summary lines of required tests 1 and 3 (re-derived collected/passed counts, zero failed), and the output of required test 4 showing `Success: no issues found in <N> source files` (`<N>` re-derived at execution time) for default `mypy`, `mypy --python-version 3.10`, `mypy --platform win32`, and `mypy --platform darwin`.
  - Observed evidence:
    Required test 1 (`collected 121 items`, `--randomly-seed=581816661`):
    ```text
    ============================= 121 passed in 15.79s =============================
    ```
    Required test 3 (`python3 -m pytest tests/ -q --no-cov -p randomly`):
    ```text
    4637 passed, 3 skipped in 781.86s (0:13:01)
    ```
    Required test 4 (`mypy && mypy --python-version 3.10 && mypy --platform win32 && mypy --platform darwin`):
    ```text
    Success: no issues found in 98 source files
    Success: no issues found in 98 source files
    Success: no issues found in 98 source files
    Success: no issues found in 98 source files
    ```
  - Result: pass

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

Execution contract (applies once a human approves this plan):
1. **Open questions gate:** No open questions.
2. **Scope fence:** Edit only the five files in `- Scope-Paths:`. Do not change `src/pubrun/analysis/` or `src/pubrun/bundle/`; if a new diff or bundle test fails against the unchanged code, stop and report that unexpected contract violation rather than editing unreviewed diff or privacy-redaction code. If another path must change, justify it with `--scope-reason` at finalization; stop only for a genuinely unsafe condition.
3. **Honesty rule:** Paste actual command output in every `V-*` `Observed evidence:` field. Never claim that tests passed without running them.
4. **Path-scoped commits:** Commit only this plan's files with `aw commit jc08t4 -- <paths>`. Never use `git add -A`, and never push.
5. **Lifecycle transition:** After every `E-*` item is `performed`, every `V-*` item is `pass`, and `aw ipd lint --phase pre-transition` conforms, report the result in a managed lane so the runner finalizes. Outside a managed lane, run `aw ipd finalize jc08t4 --actor '<agent/model>' --message '<summary>' --apply`. Never hand-roll `git mv` to `executed/`.
