# IPD: Record registered metadata and seeds in the run manifest

- Date: 2026-11-30
- Kind: child
- Concern: `docs/functional_spec.md` section `14.3 Deferred APIs (Future Work)` lists `register_metadata()` and `register_seed()` as planned but not implemented. Today a user can put structured data only in `events.jsonl` (`pubrun.annotate()`), in a separate run-directory file (`pubrun.report()`), or on one file record (`register_file(..., metadata=...)`). None of these writes into `manifest.json`. `schemas/manifest.schema.json` already defines the top-level `extensions` object and the `determinism` section (`$defs.determinism_section`, with `registered_seeds` items of `{name, value}`), but `Run.to_manifest_dict` in `src/pubrun/tracker.py` writes neither.
- Scope: Add the two functions to `src/pubrun/core.py`, add per-run storage and the manifest output to `src/pubrun/tracker.py`, and add behavior tests in a new `tests/test_register_metadata_seed.py`. Exporting the names from `pubrun` and the import-mode modules is child `uf51ef`; this plan's tests import them from `pubrun.core`.
- Scope-Paths: src/pubrun/core.py, src/pubrun/tracker.py, tests/test_register_metadata_seed.py
- Item-Dependencies: none
- Status: to-review
- Work-Kind: feature
- Priority: low
- From-Backlog: nwua8b
- Set: reg-meta
- Order: 1
- Highest E allocated: 05
- Author: Claude Opus 5.5
- Id: 7322ph

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md` (`.agents/workflows/technical-writing/technical-writing.md` in a legacy-layout install), including requirement 12 (diagrams).

## Workflow history

- 2026-12-01 draft (Claude Opus 5.5): created.

## Goal

Let a user record structured metadata and random seeds in the run's `manifest.json`, using manifest locations the schema already defines, so no schema change is needed:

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

- [ ] E-01 Add per-run storage to `Run` in `src/pubrun/tracker.py`.
  - In `Run.__init__`, next to `self.data_files` and `self._data_files_lock`, add `self.user_metadata: Dict[str, Any] = {}`, `self.registered_seeds: List[Dict[str, Any]] = []`, and `self._user_records_lock = threading.Lock()`.
  - In `_after_fork_in_child`, next to `run._data_files_lock = threading.Lock()`, add `run._user_records_lock = threading.Lock()`, so a forked child never inherits a held lock.
  - Make sure the ghost-mode path in `Run` (the code that fills uninitialized sections with a suppressed `capture_state`) leaves both attributes defined. If a ghost run can reach `to_manifest_dict` without `__init__` having set them, read them with `getattr(self, "user_metadata", None)` in E-02 instead.
  - Depends on: none
  - Expected outcome: A new `Run` has an empty `user_metadata` dict, an empty `registered_seeds` list, and its own lock.
  - Execution state: pending

- [ ] E-02 Write the two sections in `Run.to_manifest_dict` in `src/pubrun/tracker.py`.
  - Take a snapshot under the lock with the same bounded pattern the method uses for `data_files`: `with _get_dep("finalization_lock")(lock, 0.25):` copy `user_metadata` with `copy.deepcopy` (or `json.loads(json.dumps(...))`) and copy each seed dict.
  - After `manifest_out` is built and before `return manifest_out` (next to the `scheduler` addition), add `manifest_out["extensions"] = {"metadata": snapshot}` only when the metadata snapshot is non-empty, and `manifest_out["determinism"] = {"registered_seeds": seeds, "capture_state": {"status": "complete"}}` only when at least one seed is registered.
  - A run that registers nothing writes neither key, so existing manifests keep their exact shape.
  - Depends on: E-01
  - Expected outcome: A manifest from a run that registered metadata and seeds contains both sections and validates against `schemas/manifest.schema.json`; a manifest from a run that registered nothing contains neither key.
  - Execution state: pending

### Task group 2: Public functions

- [ ] E-03 Add `register_metadata` and `register_seed` to `src/pubrun/core.py`, after `register_output` in the `# -- Public API` block.
  - `register_metadata(data: Optional[Mapping[str, Any]] = None, **fields: Any) -> None`:
    - Merge `data` and then `fields` into one dict (a key in `fields` wins over the same key in `data`).
    - Raise `TypeError` if `data` is neither `None` nor a `Mapping`, or if any top-level key is not a non-empty `str`.
    - Normalize the merged dict with `json.loads(json.dumps(merged, allow_nan=False))`, as `pubrun.capture.file_io` does for `register_file(..., metadata=...)`. Convert a `TypeError` or `ValueError` from `json.dumps` into `ValueError("register_metadata() values must be JSON-serializable without NaN or Infinity: ...")`. The copy also protects the record from later mutation of the caller's objects.
    - Validate before looking up the run, as `register_file` does, so a programmer error raises even with no active run.
    - With no active run (`get_current_run()` is `None` or `run.is_active` is false, which includes ghost mode), call `_handle_inactive("pubrun.register_metadata()")` and return.
    - Otherwise call `_mark_run_activity(run)` and, under `run._user_records_lock`, update `run.user_metadata` key by key (a later call replaces an earlier value for the same top-level key and keeps the other keys).
  - `register_seed(value: Any, name: str = "seed") -> None`:
    - Raise `TypeError` if `name` is not a `str`, and `ValueError` if `name.strip()` is empty.
    - Raise `ValueError` if `value` is `None`: a `None` seed means "unseeded", and recording it would hide the `determinism_seeds_not_recorded` finding that `pubrun inspect` reports.
    - Normalize `value` with `json.loads(json.dumps(value, allow_nan=False))` and convert serialization errors to `ValueError`, as above.
    - Same inactive handling with the context string `"pubrun.register_seed()"`, then `_mark_run_activity(run)`.
    - Under `run._user_records_lock`: if an entry with the same `name` exists, replace its `value` in place (its position stays the same); otherwise append `{"name": name, "value": value}`.
  - Give each function a docstring with `Args:`, `Raises:`, and an `Example:` block containing `>>>` lines; `tests/test_api.py::TestPublicApiRuntimeHelp::test_public_api_symbols_expose_runtime_help_and_examples` requires an example for every name in `pubrun.__all__`, which child `uf51ef` extends. State in the `register_seed` docstring that it records only and does not seed any generator.
  - Depends on: E-01
  - Expected outcome: Both functions exist in `pubrun.core`, record into the active run, follow `[events].on_inactive_annotate` with no active run, and raise on invalid arguments.
  - Execution state: pending

### Task group 3: Tests and checks

- [ ] E-04 Add `tests/test_register_metadata_seed.py` with behavior tests that call `pubrun.core.register_metadata` and `pubrun.core.register_seed`, run real `start()`/`stop()` cycles in `tmp_path`, and read the written `manifest.json`.
  - Metadata merge: two calls with overlapping keys; the manifest's `extensions.metadata` has the merged dict, the later value wins, and nested values survive. Mutating the caller's dict after the call does not change the manifest.
  - Seeds: `register_seed(42)`, `register_seed(7, name="numpy")`, then `register_seed(43)`; the manifest's `determinism.registered_seeds` equals `[{"name": "seed", "value": 43}, {"name": "numpy", "value": 7}]` and `determinism.capture_state.status` is `"complete"`.
  - Absence: a run that registers nothing has no `extensions` and no `determinism` key.
  - Schema: both populated manifests validate with `jsonschema.validate` against `schemas/manifest.schema.json` (use `pytest.importorskip("jsonschema")`, as `tests/test_file_registration.py` does).
  - Invalid arguments raise with and without an active run: non-mapping `data`, a non-string or empty key, a `float("nan")` value, a non-serializable object (for example `object()`), `name=""`, `name=5`, and `value=None`.
  - Inactive policy: with no active run, `"ignore"` returns `None` silently, `"warn"` logs a `pubrun` warning naming the function, and `"error"` raises `RuntimeError`; use the `resolve_config` monkeypatch pattern from `tests/test_api.py::TestHandleInactivePolicy`.
  - Thread safety: eight threads each register 50 distinct metadata keys and 50 distinct seed names; the manifest has all 400 keys and all 400 seeds.
  - Ghost mode: with an unwritable output directory (the setup in `tests/test_file_registration.py::test_ghost_mode_and_closed_event_stream_safety`), both calls follow the inactive policy and do not raise under `"ignore"`.
  - Depends on: E-02, E-03
  - Expected outcome: Every case passes and each asserts on manifest contents, return values, raised exceptions, or log records, not on source text.
  - Execution state: pending

- [ ] E-05 Run the required tests 1 to 4.
  - Depends on: E-04
  - Expected outcome: All four commands pass.
  - Execution state: pending

## Project conventions discovered (Step 0)

- Public functions in `src/pubrun/core.py` validate programmer errors before the active-run check (`register_file` calls `_validate_file_registration_args` first), then call `_handle_inactive(context)` and return when no run is active, then `_mark_run_activity(run)`.
- `Run.to_manifest_dict` snapshots shared lists under `_get_dep("finalization_lock")(lock, 0.25)`, so finalization never blocks for long on a lock that another thread holds.
- `_after_fork_in_child` in `src/pubrun/tracker.py` replaces every per-run lock on the inherited `Run`.
- `schemas/manifest.schema.json` has `additionalProperties: false` at the top level; `extensions` and `determinism` are already declared properties, so this plan adds no schema keys. `extensions` accepts any top-level key that matches `^[A-Za-z0-9_.-]+$`, which `metadata` does.
- `AGENTS.md#Agent execution contract` forbids tests that read source code; every test here drives the API and reads `manifest.json`.
- `docs/architecture.md` section 22 principle 1 says capture must never crash the host script. Argument validation errors are programmer errors and raise, as `register_file` does; storage and manifest writing must not raise.
- The pending Set `a1130-docs` child `p577gc` also edits `src/pubrun/core.py` (the `start` docstring). The runner integrates each lane through its merge-and-revalidate gate; if a hunk conflicts, the later lane rebases its own edits.
- Cite code by symbol: `Run.to_manifest_dict`, `Run.__init__`, `_after_fork_in_child`, `register_file`, `_handle_inactive`, `_mark_run_activity`.

## Findings

| ID | Concerns | Severity | Remediation Risk | Persona | Summary |
|---|---|---|---|---|---|
| `RM-01` | functionality | Low | Low | Domain Expert | Users cannot record run-level structured metadata in `manifest.json`; `docs/functional_spec.md` 14.3 lists `register_metadata()` as planned. |
| `RM-02` | functionality | Low | Low | Domain Expert | Users cannot record seeds in the schema's `determinism.registered_seeds`, which `pubrun.report.reproducibility` already reads; `docs/functional_spec.md` 14.3 lists `register_seed()` as planned. |

## Proposed changes (ordered, validatable)

1. `E-01` (`src/pubrun/tracker.py`): per-run storage and fork-safe lock.
2. `E-02` (`src/pubrun/tracker.py`): conditional `extensions.metadata` and `determinism` output.
3. `E-03` (`src/pubrun/core.py`): the two public functions.
4. `E-04` (`tests/test_register_metadata_seed.py`): behavior, schema, policy, thread, and ghost-mode tests.
5. `E-05`: required tests.

## Deferred / out of scope (with reason)

- Automatic seed detection and seed locking.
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

1. `python3 -m pytest tests/test_register_metadata_seed.py -v -p no:randomly`
2. `python3 -m pytest tests/test_manifest_schema.py tests/test_file_registration.py tests/test_api.py tests/test_tracker.py -q -p no:randomly`
3. `python3 -m pytest tests/ -q -p no:randomly`
4. `for p in linux win32 darwin; do mypy --platform "$p" || exit 1; done`
5. CI matrix: this plan changes the manifest output shape, so `AGENTS.md#Matrix-validation discipline` requires the full matrix (3 operating systems by Python 3.8 to 3.14). The executor does not push; the maintainer pushes and confirms the matrix.

## Spec / documentation sync

No `.spec.md` governs the public Python API, so no spec is amended. The user-facing documentation is children `1t6oy6` (reference docs) and `yaubi3` (`README.md`, `CHANGELOG.md`, `TODO.md`).

## Open questions

### OQ-01: Where in the manifest does registered metadata go?

- Blocking: no
- Status: resolved
- Owner: maintainer
- Resolution or deferral rationale: Under `extensions.metadata`. The schema already declares `extensions` as free-form (`additionalProperties: true`), so no schema change is needed. Bundle redaction already treats `extensions` as free-form user data: `redact_manifest_for_bundle` in `src/pubrun/bundle/redact.py` scrubs it, and a probe run during authoring showed that a manifest with home paths, a token, and a username under `extensions.metadata` became schema-valid and share-safe after redaction. A new top-level `metadata` key would need a schema change. Plan review may choose a different location; E-02, E-04, and child `1t6oy6` would then change together.

### OQ-02: What happens when the same seed name is registered twice?

- Blocking: no
- Status: resolved
- Owner: none
- Resolution or deferral rationale: The later value replaces the earlier one in place, so each name appears once and keeps its first position. `pubrun diff` flattens the list by index (`determinism.registered_seeds.0.value`), so stable positions keep diffs between two runs readable.

## Validation and cross-check (verify before reporting done)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'. Runtime-demonstration reachability rule: for each `V-*` item demanding the software be observed acting (such as a run, a dispatch, or a transition), as distinct from items demanding a diff, a file's content, or a test result, which are reachable by construction, name the code path that produces the observation or the sibling `E-*` that creates it, else the demand is UNDER-SCOPE.

- [ ] V-01 validates E-01
  - Required evidence: Paste `git diff -- src/pubrun/tracker.py` hunks showing the three new attributes in `Run.__init__` and the new lock in `_after_fork_in_child`, and the `PASSED` line of the thread-safety test from required test 1.
  - Observed evidence:
  - Result: pending

- [ ] V-02 validates E-02
  - Required evidence: Paste the `git diff -- src/pubrun/tracker.py` hunk in `Run.to_manifest_dict`, and the `PASSED` lines from required test 1 for the schema-validation test and the absence test (a run that registers nothing writes neither key).
  - Observed evidence:
  - Result: pending

- [ ] V-03 validates E-03
  - Required evidence: Paste the `git diff -- src/pubrun/core.py` hunk with both functions, and the `PASSED` lines from required test 1 for the invalid-argument tests and the three inactive-policy tests.
  - Observed evidence:
  - Result: pending

- [ ] V-04 validates E-04
  - Required evidence: Paste the full output of required test 1, listing each test in `tests/test_register_metadata_seed.py` with `PASSED` and none failed or skipped (a `jsonschema` skip is a failure here, because `jsonschema` is a dev dependency in `pyproject.toml`).
  - Observed evidence:
  - Result: pending

- [ ] V-05 validates E-05
  - Required evidence: Paste the final summary line of required tests 2 and 3 with zero failed, and the output of required test 4 showing `Success: no issues found` for `linux`, `win32`, and `darwin`. State that the CI matrix confirmation (required test 5) is outstanding until the maintainer pushes.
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
5. **Lifecycle transition:** After every `E-*` item is `performed`, every `V-*` item is `pass`, and `aw ipd lint --phase pre-transition` conforms, report the result in a managed lane so the runner finalizes. Outside a managed lane, run `aw ipd finalize 7322ph --actor '<agent/model>' --message '<summary>' --apply`.
