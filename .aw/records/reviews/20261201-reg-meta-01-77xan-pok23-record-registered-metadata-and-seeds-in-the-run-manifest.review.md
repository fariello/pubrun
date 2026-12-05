---
subject: 77xan-pok23
subject_type: ipd
---
<!-- aw-managed: review metadata lives in .aw/records/meta/77xan-pok23.jsonl; use aw show 77xan-pok23; agents read .aw/AGENT_QUICKSTART.md -->
# Review findings: ipd 77xan-pok23

## Round 1

### Step P

- Checked: `.aw/records/plans/pending/20261130-reg-meta-01-77xan-pok23-record-registered-metadata-and-seeds-in-the-run-manifest.ipd.md` against `.aw/system/workflows/technical-writing/technical-writing.md` requirements 1 through 12 and `.aw/system/workflows/plan-review/steps/p-proofread.md`.
- Found: line 19 carried legacy `.agents/workflows/` fallback boilerplate; `API`, `JSON`, `RNG`, and `CI` were unexpanded on first prose use; line 120 recommended bare symbol names instead of `path::Symbol` citations (and several body citations omitted file paths); line 119 omitted cross-Set overlap with `a1130-bugs` (`69wuq-teb39`, `61gob-gez53`); and gate clause 5 did not explicitly forbid hand-rolled `git mv` to `executed/` (`PR-004`). The Mermaid flowchart accurately matches the validation, inactive-run, storage, and manifest flow.

### Proofreading

#### Changes
| Location | Old text summary | New text summary | Reason |
|---|---|---|---|
| Line 19 (now line 21), `## Goal`, `E-01`..`E-04`, `## Project conventions`, `## Deferred`, `## Required tests`, gate clause 5 | Legacy `.agents/workflows/` parenthetical; unexpanded `API`, `JSON`, `RNG`, `CI`; bare symbol citations; omitted `a1130-bugs` overlap; gate clause 5 omitted hand-rolled `git mv` ban | Clean technical-writing standard pointer; expanded acronyms on first prose use; standardized code citations to `path::Symbol`; noted `a1130-bugs` (`69wuq-teb39`, `61gob-gez53`) overlap; added `Never hand-roll git mv to executed/.` | `p-proofread.md` Section 11.1, technical writing Reqs 1 and 11, and S7 execution contract (`PR-004`) |
| `E-01`, `E-02`, `E-03`, `## Project conventions` | Omitted `from typing import Mapping` requirement (Python 3.8 runtime crash risk without `from __future__ import annotations`); raised `TypeError` for empty `register_metadata` keys without rejecting whitespace-only keys; left `register_seed` whitespace normalization ambiguous; omitted `getattr` and `try / except Exception` guard for lock-free timeout in `Run.to_manifest_dict` | Required `from typing import Mapping`; aligned both functions (`TypeError` for wrong type, `ValueError` for empty/whitespace-only key or seed name, stripping `name` in `register_seed`, documenting empty `register_metadata()` no-op); mirrored `data_files_lock` `getattr` pattern with shallow-then-deepcopy inside `try / except Exception` in `Run.to_manifest_dict` | Prevents Python 3.8 import crash, API exception inconsistency, duplicate whitespace seed names, and lethal-signal finalization crash (`PR-001`) |
| `## Open questions` (`OQ-01`, `OQ-02`) | `OQ-01` carried `- Owner: maintainer` (although the maintainer had not answered it) and a stale "Plan review may choose a different location" note; `OQ-02` carried `- Owner: none` | Updated both to `- Owner: plan author`, confirmed both during plan review, and recorded `D-1` and `D-2` in `### Decisions` | `s5-questions.md` Section 3.1 `Owner` accuracy rule (`PR-002`) |
| `E-04`, `E-05`, `## Required tests / validation`, `V-01`..`V-05` | Used `-p no:randomly` instead of CI's `-p randomly`; omitted `mypy --python-version 3.10`; omitted empty-dict metadata, `fields`-over-`data`, whitespace key/name, fork-lock reset, and no-RNG-mutation tests; lacked execution-time count re-derivation | Switched targeted/full pytest runs to `--no-cov -p randomly`, added `mypy --python-version 3.10`, added all five missing test cases to `E-04`, and required execution-time count re-derivation in `V-01`..`V-05` | `.github/workflows/ci.yml:45-48,260`, `r2-executability.md`, and `r4-engineering.md` E Testing (`PR-003`) |

#### Issues
| ID | Location | Ambiguity | Information needed | Recommended answer | Recommendation strength |
|---|---|---|---|---|---|

### Step T

- Checked: `.aw/records/plans/pending/20261130-reg-meta-01-77xan-pok23-record-registered-metadata-and-seeds-in-the-run-manifest.ipd.md` front matter, `E-01`..`E-05`, `- Scope-Paths:` (3 paths), backlog `36joq-vun20`, and Set `reg-meta` orchestrator `29fiy-wut15` plus siblings `58dix-fam85`, `93wog-yof21`, `22giq-pif52`, `46sax-nus49`.
1. Yes. Adds two public Python API functions (`register_metadata` and `register_seed`) and populates two new optional `manifest.json` sections (`extensions.metadata` and `determinism`) that four downstream Set `reg-meta` children (`58dix-fam85`, `93wog-yof21`, `22giq-pif52`, `46sax-nus49`) and end users rely on.
2. No. Does not modify redaction, leak-sanitizing, commit, worktree-isolation, or sandbox code (bundle redaction is unchanged and pinned by child `93wog-yof21`).
3. No. Declares 3 `Scope-Paths`, 5 E-items, and 3 task groups (`Size assessment: standard`).
4. Yes. `- Scope-Paths:` lists all 3 files (`src/pubrun/core.py`, `src/pubrun/tracker.py`, `tests/test_register_metadata_seed.py`).
5. Yes. Modifies `Run.__init__`, `Run.to_manifest_dict`, and `_after_fork_in_child` on the core finalization and fork-safety paths for every run, and establishes a public manifest/API contract that is hard to change once released.

AW-TIER: complex

### Step R1

- Checked: `.aw/records/backlog/graduated/20261129-a1128-usecase-01-36joq-vun20-register-metadata-seed-apis.backlog.md`, `schemas/manifest.schema.json` (`extensions`, `determinism`, `$defs.determinism_section`), `src/pubrun/tracker.py` (`Run.__init__`, `_after_fork_in_child`, `_enter_ghost_mode`, `Run.to_manifest_dict`), `src/pubrun/core.py` (imports, `_handle_inactive`, `_mark_run_activity`, `_validate_file_registration_args`, `register_file`, `register_output`), `src/pubrun/capture/signals.py` (`finalization_lock`), `src/pubrun/capture/file_io.py` (`allow_nan=False`), `src/pubrun/bundle/redact.py` (`_scrub_json_tree`, `extensions` handling), `src/pubrun/report/reproducibility.py` (`determinism_seeds_not_recorded`), `docs/functional_spec.md` (section 14.3), `tests/test_api.py` (`TestHandleInactivePolicy`, `TestPublicApiRuntimeHelp`), `tests/test_file_registration.py` (`test_ghost_mode_and_closed_event_stream_safety`), and Set `reg-meta` orchestrator `29fiy-wut15` plus children `58dix-fam85`, `93wog-yof21`, `22giq-pif52`, `46sax-nus49`.
- Verified: every cited schema property, file, symbol, and existing test resolves accurately. Found that `src/pubrun/core.py` does not use `from __future__ import annotations` and does not currently import `Mapping` (`PR-001`), and that `a1130-bugs` (`69wuq-teb39`, `61gob-gez53`) also overlaps `src/pubrun/core.py` and `src/pubrun/tracker.py` (`PR-004`).

### Step R2

- Checked: `aw ipd lint --phase author --agent` (clean, exit 0, 0 findings), 1:1 E/V bijection (`E-01`..`E-05` <-> `V-01`..`V-05`, `Highest E allocated: 05`), `- Scope-Paths:` (3 paths), `- Item-Dependencies: none`, `- From-Backlog: 36joq-vun20`, runtime-demonstration reachability (all V-items demand diffs and test/mypy outputs), carrier declarations on all 4 deferred items, `OQ-01`/`OQ-02` owner accuracy, CI test/mypy commands, and S7 execution contract.
- Found: `OQ-01` falsely recorded `- Owner: maintainer` and `OQ-02` recorded `- Owner: none` (`PR-002`); `E-05`/`## Required tests`/`V-05` used `-p no:randomly` instead of `-p randomly`, omitted `mypy --python-version 3.10`, and omitted execution-time count re-derivation (`PR-003`); and gate clause 5 omitted an explicit prohibition on hand-rolled `git mv` (`PR-004`).

### Step R3

- Checked: security and privacy across `E-01`..`E-05` (full form), including untrusted user-supplied keys/values serialized into `manifest.json`, `allow_nan=False` strict JSON validation, deep-copy isolation against post-call mutation, `redact_manifest_for_bundle` coverage of `extensions.metadata` and `determinism.registered_seeds` (verified `src/pubrun/bundle/redact.py::_scrub_dict_key` and `_scrub_json_tree` handle `extensions` with `schema_extensions_top_level=True` and scrub nested values/keys; pinned by sibling `93wog-yof21`), and fork-lock safety in `_after_fork_in_child`.
- Found: no security or privacy regressions; `try / except Exception` around the lock-free snapshot in `Run.to_manifest_dict` (`PR-001`) prevents a concurrent writer from crashing finalization during lethal-signal handling.

### Step R4

- Checked: Engineering Rubric (A correctness/data integrity, C architecture/operability, D anti-regression/domain invariants, E testing/verification, F KISS/UX, right-sizing/conceptual density, and spec/documentation sync).
- Found: Python 3.8 `typing.Mapping` import requirement, `TypeError`/`ValueError` consistency and `name.strip()` normalization in `E-03`, and defensive `getattr` + `try / except Exception` lock-free snapshot in `E-02` (`PR-001`); `OQ-01`/`OQ-02` owner accuracy (`PR-002`); and missing `-p randomly`, `mypy --python-version 3.10`, and 5 targeted edge-case tests (`PR-003`). Confirmed `## Spec / documentation sync` is truthful (no `.spec.md` governs the Python API; user docs are owned by children `22giq-pif52` and `46sax-nus49`).

### Step R5

- Checked: all eight reviewer personas (`QA/QC`, `Testing and regression`, `UI/UX`, `Architect`, `Software engineer`, `Power user`, `Novice`, `Stakeholder`) per `.aw/system/workflows/release-review/00-run-protocol.md#Review mindset: the eight reviewer personas`.
- Findings surfaced across personas: Software Engineer and Architect caught the Python 3.8 `collections.abc.Mapping` import-crash trap, lock-free finalization `RuntimeError` risk in `Run.to_manifest_dict`, and `TypeError`/`ValueError` + `name.strip()` inconsistencies (`PR-001`); QA/QC and Testing and Regression caught `-p no:randomly`, missing `mypy --python-version 3.10`, and missing empty-dict, `fields`-precedence, whitespace, fork-lock, and no-RNG-mutation tests (`PR-003`); Stakeholder/Auditor caught false `- Owner: maintainer` on `OQ-01` and `- Owner: none` on `OQ-02` (`PR-002`); Novice caught unexpanded acronyms and bare symbol citations (`PR-004`).

### Step R6

- Checked: decomposition and splitting against `IPD-Z603` (5 E-items, 3 `Scope-Paths`, 3 task groups, `- Size assessment: standard`).
- Assessed: `77xan-pok23` is already Order 01 of the 5-child Set `reg-meta` (orchestrator `29fiy-wut15`). Each E-item is one focused, right-sized unit (storage/fork lock, manifest serialization, public functions, behavior tests, validation). No split is needed or recommended.

### Step R7

- Checked: Set `reg-meta` orchestrator `29fiy-wut15` and all four downstream children (`58dix-fam85`, `93wog-yof21`, `22giq-pif52`, `46sax-nus49`).
- Verified: `- Scope-Paths:` (`src/pubrun/core.py`, `src/pubrun/tracker.py`, `tests/test_register_metadata_seed.py`) are strictly disjoint from `58dix-fam85`, `93wog-yof21`, `22giq-pif52`, and `46sax-nus49` and appear verbatim in `29fiy-wut15`'s union; downstream dependencies (`58dix-fam85` and `93wog-yof21` depend on `executed:77xan-pok23`; `22giq-pif52` depends on `executed:77xan-pok23, executed:58dix-fam85, executed:93wog-yof21`; `46sax-nus49` depends on `executed:22giq-pif52`) match `29fiy-wut15`; the aligned `TypeError`/`ValueError` contract and `extensions.metadata` / `determinism.registered_seeds` shapes match `58dix-fam85`, `93wog-yof21`, `22giq-pif52`, and `46sax-nus49`; and `E-03`'s `Example:` docstrings satisfy `58dix-fam85` `E-04`'s runtime-help check. Cross-Set overlap with `a1130-docs` (`68yin-pof52`) and `a1130-bugs` (`69wuq-teb39`, `61gob-gez53`) is in disjoint functions.

### Step S5

- Checked: `## Open questions` (`OQ-01`, `OQ-02`, both resolved by `plan author` and confirmed during review), `## Deferred / out of scope` (all 4 entries carry `- Carrier-Declined:`), and findings `PR-001`..`PR-004` (all Low Remediation Risk and fixed in place). Zero blocking open questions or human decisions remain.

### Decisions

| ID | Question | Chosen | Alternatives considered | Basis | Reversible |
|---|---|---|---|---|---|
| D-1 | Where in `manifest.json` does `register_metadata()` store user metadata (`OQ-01`)? | `extensions.metadata` (written only when non-empty). | Adding a new top-level `metadata` property to `schemas/manifest.schema.json`. | `schemas/manifest.schema.json:102-110` already defines `extensions` (`additionalProperties: true`, `propertyNames` `^[A-Za-z0-9_.-]+$`) while top-level has `additionalProperties: false`; `src/pubrun/bundle/redact.py:239-301` already scrubs `extensions` as free-form user data; avoids a breaking schema change. | yes |
| D-2 | How does `register_seed()` handle re-registering an existing seed name (`OQ-02`)? | Normalize `name = name.strip()` and replace `"value"` in place at the original list index. | Appending duplicate entries with the same `name`, or raising `ValueError` on duplicate name. | `schemas/manifest.schema.json:2216-2233` defines `determinism.registered_seeds` as a list of `{name, value}` objects; `pubrun diff` (`93wog-yof21` E-03) flattens by index (`determinism.registered_seeds.0.value`), so in-place replacement keeps diff keys stable across runs. | yes |

### Findings

| ID | Severity | Scope | Area | Evidence | Finding | Remediation Risk | Decision | Resolution |
|---|---|---|---|---|---|---|---|---|
| PR-001 | HIGH | IN-SCOPE | `r4-engineering.md` A Correctness & C Operability / `r5-personas.md` | `.aw/records/plans/pending/20261130-reg-meta-01-77xan-pok23-record-registered-metadata-and-seeds-in-the-run-manifest.ipd.md:62-88` (`E-02`, `E-03`) vs `src/pubrun/core.py:1-25`, `src/pubrun/tracker.py:2721-2738`, `src/pubrun/capture/signals.py:101-110` | Three runtime/correctness defects: (1) `src/pubrun/core.py` has no `from __future__ import annotations` and does not import `Mapping`, so importing `collections.abc.Mapping` for `Optional[Mapping[str, Any]]` crashes Python 3.8 at import time; (2) `register_metadata` raised `TypeError` for empty string keys without rejecting whitespace-only keys (inconsistent with `register_seed`), and `register_seed` checked `name.strip()` without stripping `name` on storage/lookup; (3) `Run.to_manifest_dict` omitted defensive `getattr` on `_user_records_lock`/collections and omitted a `try / except Exception` guard around `copy.deepcopy` during lock-free timeout in lethal-signal finalization. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Required `from typing import Mapping` in `E-03`; aligned both functions (`TypeError` for wrong type, `ValueError` for empty/whitespace-only key or seed name, stripping `name` in `register_seed`, documenting empty `register_metadata()` no-op); and specified `getattr` + shallow-then-deepcopy inside `try / except Exception` in `E-02` (recommendation strength: `very strong`). |
| PR-002 | MEDIUM | IN-SCOPE | `s5-questions.md` Section 3.1 `Owner` discipline / `r2-executability.md` | `.aw/records/plans/pending/20261130-reg-meta-01-77xan-pok23-record-registered-metadata-and-seeds-in-the-run-manifest.ipd.md:167-180` (`OQ-01`, `OQ-02`) vs `.aw/system/workflows/plan-review/steps/s5-questions.md:21` | `OQ-01` carried `- Owner: maintainer` even though the plan author resolved it without maintainer input (and retained a stale "Plan review may choose a different location" clause), while `OQ-02` carried `- Owner: none`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Updated both `OQ-01` and `OQ-02` to `- Owner: plan author`, removed the stale clause from `OQ-01`, and recorded decisions `D-1` and `D-2` in `### Decisions` (recommendation strength: `very strong`). |
| PR-003 | MEDIUM | UNDER-SCOPE | `r2-executability.md` / `r4-engineering.md` E Testing / `AGENTS.md` | `.aw/records/plans/pending/20261130-reg-meta-01-77xan-pok23-record-registered-metadata-and-seeds-in-the-run-manifest.ipd.md:93-109,153-160,185-208` (`E-04`, `E-05`, `## Required tests`, `V-01`..`V-05`) vs `.github/workflows/ci.yml:45-48,260` | Required tests 1 to 3 passed `-p no:randomly` (disabling CI's order-randomization check), required test 4 omitted `mypy --python-version 3.10`, `E-04` omitted tests for empty `register_metadata()`, `fields`-over-`data` precedence, whitespace key/name handling, `_after_fork_in_child` lock reset, and no-RNG-mutation, and `V-01`..`V-05` lacked execution-time count re-derivation. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Switched required tests 1 to 3 to `--no-cov -p randomly`, added `mypy --python-version 3.10` to required test 4, added all five edge-case tests to `E-04`, and required execution-time count re-derivation in `V-01`..`V-05` (recommendation strength: `very strong`). |
| PR-004 | LOW | IN-SCOPE | `p-proofread.md` / `technical-writing.md` Reqs 1, 11 / `s7-finalize.md` | `.aw/records/plans/pending/20261130-reg-meta-01-77xan-pok23-record-registered-metadata-and-seeds-in-the-run-manifest.ipd.md:19,27,76,119-120,139,159,220` | Line 19 carried legacy `.agents/workflows/` boilerplate; `API`, `JSON`, `RNG`, and `CI` were unexpanded on first prose use; line 120 recommended bare symbol citations instead of `path::Symbol`; line 119 omitted cross-Set overlap with `a1130-bugs` (`69wuq-teb39`, `61gob-gez53`); and gate clause 5 did not explicitly forbid hand-rolled `git mv` to `executed/`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Cleaned line 19, expanded acronyms on first prose use, standardized code citations to `path::Symbol`, noted `a1130-bugs` overlap, and added `Never hand-roll git mv to executed/.` to gate clause 5 (recommendation strength: `strong`). |

### Step S6

- Checked: Round 1 made no additions or removals of `E-*`/`V-*` items and no changes to `- Scope-Paths:` or `- Item-Dependencies:`. Re-read the complete revised plan and confirmed zero stale wording (`-p no:randomly`, false `- Owner: maintainer` / `- Owner: none`, missing `typing.Mapping`, missing `mypy --python-version 3.10`, legacy `.agents/workflows/` boilerplate) and zero new questions or ambiguities. Ready to finalize (`Step S7`).

AW-REVIEW: DONE
