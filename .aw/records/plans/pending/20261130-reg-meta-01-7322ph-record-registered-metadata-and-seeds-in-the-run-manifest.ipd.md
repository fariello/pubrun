# IPD: Record registered metadata and seeds in the run manifest

- Date: 2026-11-30
- Kind: child
- Concern: `docs/functional_spec.md` section `14.3 Deferred APIs (Future Work)` lists `register_metadata()` and `register_seed()` as planned but not implemented. Today a user can put structured data only in `events.jsonl` (`pubrun.annotate()`), in a separate run-directory file (`pubrun.report()`), or on one file record (`register_file(..., metadata=...)`). None of these writes into `manifest.json`. `schemas/manifest.schema.json` already defines the top-level `extensions` object and the `determinism` section (`$defs.determinism_section`, with `registered_seeds` items of `{name, value}`), but `Run.to_manifest_dict` in `src/pubrun/tracker.py` writes neither.
- Scope: Add the two functions to `src/pubrun/core.py`, add per-run storage and the manifest output to `src/pubrun/tracker.py`, and add behavior tests in a new `tests/test_register_metadata_seed.py`. Exporting the names from `pubrun` and the import-mode modules is child `uf51ef`; this plan's tests import them from `pubrun.core`.
- Scope-Paths: src/pubrun/core.py, src/pubrun/tracker.py, tests/test_register_metadata_seed.py
- Item-Dependencies: none
- Status: approved
- Readiness: go-pending-approval
- Review-Depth: complex
- Work-Kind: feature
- Priority: low
- From-Backlog: nwua8b
- Set: reg-meta
- Order: 1
- Highest E allocated: 05
- Author: Claude Opus 5.5
- Id: 7322ph
- Approval: 2026-12-02, recorded via aw ipd set: status set to approved

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md`, including requirement 12 (diagrams).

## Workflow history

- 2026-12-02 approved (aw set): status set to approved
- 2026-12-01 /plan-review (Antigravity / Gemini 4 Neon (High)): APPROVE WITH REVISIONS APPLIED; PR-001..PR-004
- 2026-12-01 draft (Claude Opus 5.5): created.

## Goal

Let a user record structured metadata and random seeds in the run's `manifest.json` through two new public Application Programming Interface (API) functions, using manifest locations that `schemas/manifest.schema.json` already defines so no schema change is needed:

| Call | Stored on the `Run` | Written to `manifest.json` as |
|---|---|---|
| `register_metadata({"dataset": "v3"}, lr=0.01)` | `Run.user_metadata` (a dict, merged key by key) | `extensions.metadata` = `{"dataset": "v3", "lr": 0.01}` |
| `register_seed(42)` then `register_seed(7, name="numpy")` | `Run.registered_seeds` (a list of `{name, value}`) | `determinism` = `{"registered_seeds": [{"name": "seed", "value": 42}, {"name": "numpy", "value": 7}], "capture_state": {"status": "complete"}}` |

Both functions only record. `register_seed()` never calls `random.seed()` or any library seeding function, and nothing detects seeds automatically; `TODO.md` "Removed from Roadmap" / "Determinism Tracking" rejects locking and detection, and this plan keeps that decision.

```mermaid
flowchart LR
    A["register_metadata(data, **fields)"] --> V{"arguments valid?"}
    B["register_seed(value, name)"] --> V
    V -->|no| E["raise TypeError or ValueError"]
    V -->|yes| R{"active run?"}
    R -->|no| I["_handle_inactive: ignore, warn, or error"]
    R -->|yes| S["Run.user_metadata / Run.registered_seeds (under Run._user_records_lock)"]
    S --> M["Run.to_manifest_dict"]
    M --> X["manifest.json: extensions.metadata and determinism (only when non-empty)"]
```

## Detailed Implementation Checklist (TODO)

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: write for a modest executor that cannot hold much in its head. Each E-item is one step (one concern, about one file, executable in one focused pass) and its V-item names each unit it covers with its own check; a plan stays at about 5 E-items and 8 work Scope-Paths, else split it into more child plans (guidance, `IPD-Z603`). Accepted execution states: blocked, failed, pending, performed; terminal gate demands 'performed'.

### Task group 1: Per-run storage and manifest output

- [ ] E-01 Add per-run storage to `src/pubrun/tracker.py::Run`.
  - In `src/pubrun/tracker.py::Run.__init__`, next to `self.data_files` and `self._data_files_lock`, add `self.user_metadata: Dict[str, Any] = {}`, `self.registered_seeds: List[Dict[str, Any]] = []`, and `self._user_records_lock = threading.Lock()`. (This sits before the first `self._enter_ghost_mode(...)` call, so ghost-mode runs also initialize all three attributes.)
  - In `src/pubrun/tracker.py::_after_fork_in_child`, next to `run._data_files_lock = threading.Lock()`, add `run._user_records_lock = threading.Lock()`, so a forked child never inherits a held lock.
  - Depends on: none
  - Expected outcome: A new `Run` has an empty `user_metadata` dict, an empty `registered_seeds` list, and its own lock, and `_after_fork_in_child` replaces `_user_records_lock` with a fresh unlocked lock.
  - Execution state: pending

- [ ] E-02 Write the two sections in `src/pubrun/tracker.py::Run.to_manifest_dict`.
  - Mirror the defensive `data_files` snapshot pattern (`getattr(self, "_user_records_lock", None)`, `getattr(self, "user_metadata", None)`, and `getattr(self, "registered_seeds", None)` so synthetic or partial `Run` instances never raise `AttributeError`): when the lock is present, enter `with _get_dep("finalization_lock")(user_records_lock, 0.25):`, otherwise run the same copy block directly.
  - Inside a `try / except Exception:` guard (so a lock-free timeout during lethal-signal finalization can never crash `to_manifest_dict` with `RuntimeError: dictionary changed size during iteration` or similar), take a shallow copy first (`dict(raw_meta)` when `isinstance(raw_meta, dict)`, and `list(raw_seeds)` when `isinstance(raw_seeds, list)`), then deep-copy the metadata dict and seed dicts (`copy.deepcopy(...)`, keeping only `dict` items in seeds).
  - After `manifest_out` is built and before `return manifest_out` (next to the `scheduler` addition), add `manifest_out["extensions"] = {"metadata": metadata_snapshot}` only when `metadata_snapshot` is non-empty, and `manifest_out["determinism"] = {"registered_seeds": seeds_snapshot, "capture_state": {"status": "complete"}}` only when `seeds_snapshot` is non-empty.
  - A run that registers nothing writes neither key, so existing manifests keep their exact shape.
  - Depends on: E-01
  - Expected outcome: A manifest from a run that registered metadata and seeds contains both sections and validates against `schemas/manifest.schema.json`; a manifest from a run that registered nothing contains neither key.
  - Execution state: pending

### Task group 2: Public functions

- [ ] E-03 Add `register_metadata` and `register_seed` to `src/pubrun/core.py`, after `src/pubrun/core.py::register_output` in the `# -- Public API` block.
  - Import `Mapping` from `typing` on the existing `from typing import ...` line in `src/pubrun/core.py` (do NOT import `collections.abc.Mapping` for subscripted annotations, because `src/pubrun/core.py` does not use `from __future__ import annotations` and Python 3.8 cannot subscript `collections.abc.Mapping` at runtime).
  - `register_metadata(data: Optional[Mapping[str, Any]] = None, **fields: Any) -> None`:
    - Validate before looking up the run, as `src/pubrun/core.py::register_file` does, so programmer errors raise even with no active run.
    - Raise `TypeError` if `data` is neither `None` nor a `Mapping`.
    - Merge `data` (if provided) and then `fields` into one dict (a key in `fields` wins over the same key in `data`).
    - For each top-level key in the merged dict: raise `TypeError` if the key is not a `str`, and raise `ValueError` if `not key.strip()` (empty or whitespace-only key).
    - Normalize the merged dict with `json.loads(json.dumps(merged, allow_nan=False))` (JavaScript Object Notation (JSON)), as `src/pubrun/capture/file_io.py` does for `register_file(..., metadata=...)`. Convert a `TypeError` or `ValueError` from `json.dumps` into `ValueError("register_metadata() values must be JSON-serializable without NaN or Infinity: ...")`. The round-trip copy also protects the record from later mutation of the caller's objects.
    - With no active run (`get_current_run()` is `None` or `run.is_active` is false, which includes ghost mode), call `src/pubrun/core.py::_handle_inactive("pubrun.register_metadata()")` and return.
    - Otherwise call `src/pubrun/core.py::_mark_run_activity(run)` and, under `run._user_records_lock`, update `run.user_metadata` key by key (a later call replaces an earlier value for the same top-level key and keeps the other keys; an empty call `register_metadata()` or `register_metadata({})` is a valid no-op that leaves `extensions` absent if nothing else is registered).
  - `register_seed(value: Any, name: str = "seed") -> None`:
    - Raise `TypeError` if `name` is not a `str`, and `ValueError` if `not name.strip()`. Normalize `norm_name = name.strip()` so surrounding whitespace does not create duplicate entries for the same seed name.
    - Raise `ValueError` if `value` is `None`: a `None` seed means "unseeded", and recording it would hide the `determinism_seeds_not_recorded` finding that `pubrun inspect` reports.
    - Normalize `value` with `json.loads(json.dumps(value, allow_nan=False))` and convert serialization errors to `ValueError`, as above.
    - Same inactive handling with the context string `"pubrun.register_seed()"`, then `_mark_run_activity(run)`.
    - Under `run._user_records_lock`: if an entry with `"name" == norm_name` exists, replace its `"value"` in place (its position stays the same); otherwise append `{"name": norm_name, "value": normalized_value}`.
  - Give each function a docstring with `Args:`, `Raises:`, and an `Example:` block containing `>>>` lines; `tests/test_api.py::TestPublicApiRuntimeHelp::test_public_api_symbols_expose_runtime_help_and_examples` requires an example for every name in `pubrun.__all__`, which child `uf51ef` extends. State in the `register_seed` docstring that it records only and does not seed any generator.
  - Depends on: E-01
  - Expected outcome: Both functions exist in `src/pubrun/core.py`, record into the active run, follow `[events].on_inactive_annotate` with no active run, and raise `TypeError` or `ValueError` on invalid arguments.
  - Execution state: pending

### Task group 3: Tests and checks

- [ ] E-04 Add `tests/test_register_metadata_seed.py` with behavior tests that call `src/pubrun/core.py::register_metadata` and `src/pubrun/core.py::register_seed`, run real `start()`/`stop()` cycles in `tmp_path`, and read the written `manifest.json`.
  - Metadata merge and isolation: two calls with overlapping keys plus one call passing both `data={"a": 1}` and `a=2, b=3` (confirming `fields` wins over `data`); the manifest's `extensions.metadata` has the merged dict, later values win, and nested values survive. Mutating the caller's dict after the call does not change the manifest. Calling `register_metadata()` or `register_metadata({})` on a clean run writes no `extensions` key.
  - Seeds: `register_seed(42)`, `register_seed(7, name="numpy")`, `register_seed(8, name=" numpy ")`, then `register_seed(43)`; the manifest's `determinism.registered_seeds` equals `[{"name": "seed", "value": 43}, {"name": "numpy", "value": 8}]` and `determinism.capture_state.status` is `"complete"`. Also assert `register_seed(999)` does not alter Python's `random` generator state.
  - Absence: a run that registers nothing has no `extensions` and no `determinism` key.
  - Schema: populated manifests validate with `jsonschema.validate` against `schemas/manifest.schema.json` (use `pytest.importorskip("jsonschema")`, as `tests/test_file_registration.py` does).
  - Invalid arguments raise with and without an active run: non-mapping `data` (`TypeError`), non-string top-level key (`TypeError`), empty `""` or whitespace-only `"   "` top-level key (`ValueError`), `float("nan")` and `float("inf")` values (`ValueError`), non-serializable object such as `object()` (`ValueError`), `name=5` (`TypeError`), `name=""` and `name="   "` (`ValueError`), and `value=None` (`ValueError`).
  - Inactive policy: with no active run, `"ignore"` returns `None` silently, `"warn"` logs a `pubrun` warning naming the function, and `"error"` raises `RuntimeError`; use the `resolve_config` monkeypatch pattern from `tests/test_api.py::TestHandleInactivePolicy`.
  - Thread safety and fork safety: eight threads each register 50 distinct metadata keys and 50 distinct seed names; the manifest has all 400 keys and all 400 seeds. Also verify `src/pubrun/tracker.py::_after_fork_in_child` replaces a held `_user_records_lock` on the active run with a fresh unlocked lock (cross-platform without requiring `os.fork()`).
  - Ghost mode: with an unwritable output directory (the setup in `tests/test_file_registration.py::test_ghost_mode_and_closed_event_stream_safety`), both calls follow the inactive policy and do not raise under `"ignore"`.
  - Depends on: E-02, E-03
  - Expected outcome: Every case passes and each asserts on manifest contents, return values, raised exceptions, lock state, or log records, not on source text.
  - Execution state: pending

- [ ] E-05 Run the required tests 1 to 4.
  - Depends on: E-04
  - Expected outcome: All four commands pass (collected test counts and `mypy` source-file counts re-derived at execution time).
  - Execution state: pending

## Project conventions discovered (Step 0)

- Public functions in `src/pubrun/core.py` validate programmer errors before the active-run check (`src/pubrun/core.py::register_file` calls `src/pubrun/core.py::_validate_file_registration_args` first), then call `src/pubrun/core.py::_handle_inactive` and return when no run is active, then call `src/pubrun/core.py::_mark_run_activity`.
- `src/pubrun/core.py` does not use `from __future__ import annotations`, so runtime type annotations must import `Mapping` from `typing` (compatible with Python 3.8 through 3.14).
- `src/pubrun/tracker.py::Run.to_manifest_dict` snapshots shared collections under `_get_dep("finalization_lock")(lock, 0.25)`, so lethal-signal finalization never blocks indefinitely on a lock that another thread holds.
- `src/pubrun/tracker.py::_after_fork_in_child` replaces every per-run lock on the inherited `Run`.
- `schemas/manifest.schema.json` has `additionalProperties: false` at the top level; `extensions` and `determinism` are already declared properties, so this plan adds no schema keys. `extensions` accepts any top-level key that matches `^[A-Za-z0-9_.-]+$`, which `metadata` does.
- `AGENTS.md#Agent execution contract` forbids tests that read source code; every test here drives the API and reads `manifest.json`.
- `docs/architecture.md` section 22 principle 1 says capture must never crash the host script. Argument validation errors are programmer errors and raise, as `register_file` does; storage and manifest writing must not raise.
- Pending Set `a1130-docs` (`p577gc`) also edits `src/pubrun/core.py` (`start` docstring), and pending Set `a1130-bugs` (`92iawz`, `c63js0`) also edits `src/pubrun/core.py` and `src/pubrun/tracker.py` in disjoint functions. The runner integrates each lane through its merge-and-revalidate gate; if a hunk conflicts, the later lane rebases its own edits.
- Cite code in `path::Symbol` form (for example `src/pubrun/tracker.py::Run.to_manifest_dict`, `src/pubrun/tracker.py::Run.__init__`, `src/pubrun/tracker.py::_after_fork_in_child`, `src/pubrun/core.py::register_file`, `src/pubrun/core.py::_handle_inactive`, `src/pubrun/core.py::_mark_run_activity`).

## Findings

| ID | Concerns | Severity | Remediation Risk | Persona | Summary |
|---|---|---|---|---|---|
| `RM-01` | functionality | Low | Low | Domain Expert | Users cannot record run-level structured metadata in `manifest.json`; `docs/functional_spec.md` 14.3 lists `register_metadata()` as planned. |
| `RM-02` | functionality | Low | Low | Domain Expert | Users cannot record seeds in the schema's `determinism.registered_seeds`, which `src/pubrun/report/reproducibility.py` already reads; `docs/functional_spec.md` 14.3 lists `register_seed()` as planned. |

## Proposed changes (ordered, validatable)

1. `E-01` (`src/pubrun/tracker.py`): per-run storage and fork-safe lock.
2. `E-02` (`src/pubrun/tracker.py`): defensive conditional `extensions.metadata` and `determinism` output.
3. `E-03` (`src/pubrun/core.py`): the two public functions with `typing.Mapping` import and consistent `TypeError`/`ValueError` validation.
4. `E-04` (`tests/test_register_metadata_seed.py`): behavior, schema, policy, thread, fork, and ghost-mode tests.
5. `E-05`: required tests and `mypy` checks.

## Deferred / out of scope (with reason)

- Automatic Random Number Generator (RNG) seed detection and seed locking.
  - Carrier-Declined: rejected in `TODO.md` "Removed from Roadmap" / "Determinism Tracking"; `docs/architecture.md` section 22 links to that decision.
- Giving `[capture.determinism].depth` an effect. The key stays reserved; `register_seed()` works regardless of it.
  - Carrier-Declined: the key exists for the rejected automatic tracking, not for explicit registration.
- A size cap on registered metadata.
  - Carrier-Declined: `annotate()` and `report()` have no cap either; the user chooses what to record.
- Recording `PYTHONHASHSEED` in `determinism.python_hash_seed`.
  - Carrier-Declined: not part of backlog item `nwua8b`, which asks for the two explicit APIs only.

## Scope check

- Over-scope: none.
- Under-scope: none. Exports are child `uf51ef`; inspect, diff, and bundle behavior is child `jc08t4`; documentation is children `1t6oy6` and `yaubi3`.

## Required tests / validation

1. `python3 -m pytest tests/test_register_metadata_seed.py -v --no-cov -p randomly`
2. `python3 -m pytest tests/test_manifest_schema.py tests/test_file_registration.py tests/test_api.py tests/test_tracker.py -q --no-cov -p randomly`
3. `python3 -m pytest tests/ -q --no-cov -p randomly`
4. `mypy && mypy --python-version 3.10 && mypy --platform win32 && mypy --platform darwin`
5. Continuous Integration (CI) matrix: this plan changes the manifest output shape, so `AGENTS.md#Matrix-validation discipline` requires the full matrix (3 operating systems by Python 3.8 to 3.14). The executor does not push; the maintainer pushes and confirms the matrix.

## Spec / documentation sync

No `.spec.md` governs the public Python API, so no spec is amended. The user-facing documentation is children `1t6oy6` (reference docs) and `yaubi3` (`README.md`, `CHANGELOG.md`, `TODO.md`).

## Open questions

### OQ-01: Where in the manifest does registered metadata go?

- Blocking: no
- Status: resolved
- Owner: plan author
- Resolution or deferral rationale: Under `extensions.metadata`. `schemas/manifest.schema.json` already declares `extensions` as free-form (`additionalProperties: true`) while setting `additionalProperties: false` at the top level, so no schema change is needed. Bundle redaction (`src/pubrun/bundle/redact.py::redact_manifest_for_bundle`) already treats `extensions` as free-form user data, scrubbing paths, usernames, and tokens while preserving schema validity and share-safety. Confirmed during plan review (recorded as decision `D-1`).

### OQ-02: What happens when the same seed name is registered twice?

- Blocking: no
- Status: resolved
- Owner: plan author
- Resolution or deferral rationale: The later value replaces the earlier one in place (matching on stripped seed name), so each name appears once and keeps its first position. `pubrun diff` flattens the list by index (`determinism.registered_seeds.0.value`), so stable positions keep diffs between two runs readable. Confirmed during plan review (recorded as decision `D-2`).

## Validation and cross-check (verify before reporting done)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'. Runtime-demonstration reachability rule: for each `V-*` item demanding the software be observed acting (such as a run, a dispatch, or a transition), as distinct from items demanding a diff, a file's content, or a test result, which are reachable by construction, name the code path that produces the observation or the sibling `E-*` that creates it, else the demand is UNDER-SCOPE.

- [ ] V-01 validates E-01
  - Required evidence: Paste `git diff -- src/pubrun/tracker.py` hunks showing the three new attributes in `src/pubrun/tracker.py::Run.__init__` and the new lock in `src/pubrun/tracker.py::_after_fork_in_child`, plus the `PASSED` lines from required test 1 covering thread safety and fork-lock reset.
  - Observed evidence:
  - Result: pending

- [ ] V-02 validates E-02
  - Required evidence: Paste the `git diff -- src/pubrun/tracker.py` hunk in `src/pubrun/tracker.py::Run.to_manifest_dict` (confirming defensive `getattr`, `finalization_lock`, `try / except Exception` copy guard, and conditional emission), plus the `PASSED` lines from required test 1 covering schema validation and absence when nothing is registered.
  - Observed evidence:
  - Result: pending

- [ ] V-03 validates E-03
  - Required evidence: Paste the `git diff -- src/pubrun/core.py` hunks showing `typing.Mapping` import and both functions, plus the `PASSED` lines from required test 1 covering invalid-argument validation (`TypeError`/`ValueError`, with and without an active run), seed-name stripping and in-place replacement, no-RNG-mutation, and the three inactive policies (`ignore`, `warn`, `error`).
  - Observed evidence:
  - Result: pending

- [ ] V-04 validates E-04
  - Required evidence: Paste the full output of required test 1 (re-derived collected/passed count), showing every test in `tests/test_register_metadata_seed.py` passed with zero failed and zero skipped (a `jsonschema` skip is a failure here, because `jsonschema` is a dev dependency in `pyproject.toml`).
  - Observed evidence:
  - Result: pending

- [ ] V-05 validates E-05
  - Required evidence: Paste the final summary lines of required tests 2 and 3 (re-derived counts, zero failed), and the output of required test 4 showing `Success: no issues found in <N> source files` (`<N>` re-derived at execution time) for default `mypy`, `mypy --python-version 3.10`, `mypy --platform win32`, and `mypy --platform darwin`. State that the CI matrix confirmation (required test 5) is outstanding until the maintainer pushes.
  - Observed evidence:
  - Result: pending

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

Execution contract (applies once a human approves this plan):
1. **Open questions gate:** OQ-01 and OQ-02 are resolved. No question blocks execution.
2. **Scope fence:** Edit only the three files in `- Scope-Paths:`. Do not edit `schemas/manifest.schema.json`; if a populated manifest fails schema validation, stop and report rather than changing the schema. Do not export the names from `pubrun` (child `uf51ef`). If another path must change, justify it with `--scope-reason` at finalization; stop only for a genuinely unsafe condition.
3. **Honesty rule:** Paste actual command output in every `V-*` `Observed evidence:` field. Never claim that tests passed without running them, and never report the CI matrix result before it exists.
4. **Path-scoped commits:** Commit only this plan's files with `aw commit 7322ph -- <paths>`. Never use `git add -A`, and never push.
5. **Lifecycle transition:** After every `E-*` item is `performed`, every `V-*` item is `pass`, and `aw ipd lint --phase pre-transition` conforms, report the result in a managed lane so the runner finalizes. Outside a managed lane, run `aw ipd finalize 7322ph --actor '<agent/model>' --message '<summary>' --apply`. Never hand-roll `git mv` to `executed/`.
