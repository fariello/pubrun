# IPD: Document register_metadata and register_seed in the reference docs

- Date: 2026-11-30
- Kind: child
- Concern: After children `7322ph`, `uf51ef`, and `jc08t4`, `pubrun.register_metadata()` and `pubrun.register_seed()` are public Application Programming Interface (API) functions and write `extensions.metadata` and `determinism` into `manifest.json` (JavaScript Object Notation (JSON)). The reference documents still say the opposite: `docs/functional_spec.md` section `14.3 Deferred APIs (Future Work)` lists both as "planned but not implemented", `docs/manifest.md` says the schema defines `determinism` and `extensions` "which `pubrun` does not write", and four places list the seven functions that `[events].on_inactive_annotate` governs, which becomes nine.
- Scope: Document both functions and the two manifest sections in `docs/api.md`, `docs/functional_spec.md`, `docs/manifest.md`, `docs/configuration.md`, and `docs/architecture.md`, and update the `on_inactive_annotate` comment in `src/pubrun/resources/default.toml`. `README.md`, `CHANGELOG.md`, and `TODO.md` are child `yaubi3`.
- Scope-Paths: docs/api.md, docs/functional_spec.md, docs/manifest.md, docs/configuration.md, docs/architecture.md, src/pubrun/resources/default.toml
- Item-Dependencies: executed:7322ph, executed:uf51ef, executed:jc08t4
- Status: executed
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

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md`, including requirement 12 (diagrams).

## Workflow history

- 2026-12-02 executed (aw agy run model=Gemini-4-Neon-High): aw agy run self-finalize: 1t6oy6 verified (set reg-meta, attempt 1).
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

- [x] E-01 Document both functions in `docs/api.md`.
  - Section `docs/api.md#3. Custom Annotations`: add `` ### `pubrun.register_metadata(data=None, **fields)` `` and `` ### `pubrun.register_seed(value, name="seed")` `` subsections after the `annotate` subsection (matching the backticked heading style of `` ### `pubrun.annotate(message=None, **payload)` ``). Each gives the arguments, the merge or in-place replace rule (including stripped `name` matching and no-op empty `register_metadata()`), the errors, the inactive-run behavior, the manifest location, and a short example. Add a sentence that `annotate()` writes to `events.jsonl` while these two write into `manifest.json`. In `register_seed`, state that it records only, does not call `random.seed()` or any library function, and that automatic seed detection was declined (link `../TODO.md#removed-from-roadmap`).
  - Update the sentence "Despite its name, `on_inactive_annotate` governs all seven functions ..." to nine functions, listing `register_metadata()` and `register_seed()` after `register_output()`.
  - Add two rows to `docs/api.md#API Summary` (after `register_output(path, ...)`, with `Yes (configurable)` in the `Safe without active run?` column) and two rows to `docs/api.md#Threading Model` (`register_metadata()` and `register_seed()`, both `Safe from any thread.`).
  - Write no em or en dashes in new text; `AGENTS.md#Agent execution contract` forbids them in user-facing prose.
  - Depends on: none
  - Expected outcome: `docs/api.md` documents both functions in section 3, lists them in `## API Summary` and `## Threading Model`, and names nine functions in the inactive-policy sentence.
  - Execution state: performed

### Task group 2: Specification, manifest, configuration, and architecture

- [x] E-02 Update `docs/functional_spec.md` and `docs/manifest.md`.
  - `docs/functional_spec.md#5.2 Configured but Not Yet Implemented`: in the `Determinism` row, keep that `[capture.determinism]` has `depth = "off"` with no automatic capture engine implemented, and add that explicit seed recording uses `pubrun.register_seed()`.
  - `docs/functional_spec.md#14.1 Implemented Functions`: add a row for each function to the API table, and change "all seven inactive-guarded functions" in the `annotate` row to nine, listing `register_metadata()` and `register_seed()` after `register_output()`.
  - `docs/functional_spec.md#14.3 Deferred APIs (Future Work)`: remove the two bullets and the sentence "The following APIs are planned but not implemented:". Keep the paragraph about the retired `register_artifact()`. Because no deferred API remains, retitle the section `### 14.3 Retired APIs`.
  - `docs/manifest.md#Top-Level Fields`, the paragraph "The JSON Schema also defines `artifacts`, `determinism`, and `extensions`, which `pubrun` does not write ...": say that `pubrun` writes `extensions` and `determinism` only when a run calls `register_metadata()` or `register_seed()`, that it never writes `artifacts`, and that `[capture.determinism]` stays reserved.
  - `docs/manifest.md`: add `` ## `extensions` (optional) `` and `` ## `determinism` (optional) `` sections before `` ## `scheduler` (optional) `` (matching the backticked heading style of `docs/manifest.md`), each with a field table (`extensions.metadata` as an object; `determinism.registered_seeds[]` with `name` string and `value` any JSON value; `determinism.capture_state`), a short example, and a note that `pubrun bundle` scrubs home paths, usernames, secret-key values, and tokens in them. State that `determinism.python_hash_seed` is defined by the schema but not written.
  - Write no em or en dashes in new text (`AGENTS.md#Agent execution contract`).
  - Depends on: none
  - Expected outcome: Neither file says the two APIs are unimplemented or that `pubrun` never writes `extensions` or `determinism`, and both sections and tables are internally consistent.
  - Execution state: performed

- [x] E-03 Update `docs/configuration.md`, `docs/architecture.md`, and `src/pubrun/resources/default.toml`.
  - `docs/configuration.md`, `[events]` table, `on_inactive_annotate` row: add `register_metadata()` and `register_seed()` after `register_output()`.
  - `docs/configuration.md`, `[capture.determinism]` `depth` row: keep "Reserved (currently without effect)" and add that explicit seed recording through `pubrun.register_seed()` works regardless of this key.
  - `docs/architecture.md#16. Public API`: in the module-level function table (`Core primitives exposed at module level`), add two rows for `register_metadata()` and `register_seed()` after `register_output()`.
  - `src/pubrun/resources/default.toml`, the comment above `on_inactive_annotate = "ignore"`: add `register_metadata()` and `register_seed()` after `register_output()` in the function list. Do not change any key or value, and keep the `RESERVED (no effect)` comment of `[capture.determinism]`, which `tests/test_cli.py::TestCliErgonomicsAndCompat2ge0ea.test_default_toml_comments_accuracy_and_gpu_clock_active` checks for.
  - Write no em or en dashes in new text (`AGENTS.md#Agent execution contract`).
  - Depends on: none
  - Expected outcome: All three files list both functions where they list the other inactive-guarded or module-level functions, and `default.toml` keeps every key, value, and required `RESERVED (no effect)` comment intact.
  - Execution state: performed

### Task group 3: Check against the code

- [x] E-04 Check the documentation against the code and run the required tests.
  - Run ``grep -rn -E 'planned but not implemented|all seven|which .pubrun. does not write|register_input\(\)`?, and `?register_output\(\)|register_output\(\)\) are called' docs/ src/pubrun/resources/default.toml`` and fix every match in scope that refers to the inactive-guarded function list or the deferred APIs. During authoring it matched seven lines: `docs/configuration.md` (the `on_inactive_annotate` row), `docs/manifest.md` (the schema paragraph), `docs/api.md` (the inactive sentence), `docs/functional_spec.md` (the `annotate` row and section 14.3), `src/pubrun/resources/default.toml` (the `on_inactive_annotate` comment), and an unrelated `docs/functional_spec.md` line about "all seven read commands" of the Command-Line Interface (CLI), which stays. After E-01 to E-03, listing the new names after `register_output()` eliminates all six stale matches.
  - Confirm each documented behavior against `src/pubrun/core.py::register_metadata`, `src/pubrun/core.py::register_seed`, and `src/pubrun/tracker.py::Run.to_manifest_dict` on disk, and paste the verification probe that shows it: run `PYTHONPATH=src python3 -c "..."` using `tempfile.TemporaryDirectory()` as `output_dir` with `pubrun.noauto`, calling `start(output_dir=tmp)`, `register_metadata(a=1)`, `register_metadata(a=2, b=3)`, `register_seed(1)`, `register_seed(2)`, `register_seed(5, name="numpy")`, and `stop()` (inside `try ... finally`), then reading `manifest.json` from `run.run_dir` and printing its `extensions` and `determinism` sections (so no stray `runs/` directory is created in the checkout and the worktree's `src/` is imported).
  - Run required tests 1 to 3.
  - Depends on: E-01, E-02, E-03
  - Expected outcome: The `grep` finds only the unrelated CLI line, the printed manifest matches the documented rules (`{"metadata": {"a": 2, "b": 3}}` and seeds `[{"name": "seed", "value": 2}, {"name": "numpy", "value": 5}]`), no stray `runs/` directory is left in the checkout, and required tests 1 to 3 pass (collected test counts re-derived at execution time).
  - Execution state: performed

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

- [x] V-01 validates E-01
  - Required evidence: Paste `git diff -- docs/api.md`, showing both new subsections under `## 3. Custom Annotations`, the nine-function inactive-policy sentence, and both new rows in `## API Summary` and `## Threading Model`.
  - Observed evidence:
    ~~~~diff
    diff --git a/docs/api.md b/docs/api.md
    index 724a048..232bbac 100644
    --- a/docs/api.md
    +++ b/docs/api.md
    @@ -153,7 +153,7 @@ if run:

     ## 3. Custom Annotations

    -Inject custom key-value events into the `events.jsonl` stream during an active run.
    +Record custom runtime data during an active run. `annotate()` writes timestamped events to `events.jsonl`, while `register_metadata()` and `register_seed()` write run-level data into `manifest.json`.

     ### `pubrun.annotate(message=None, **payload)`

    @@ -175,7 +175,49 @@ enabled = true
     on_inactive_annotate = "ignore"
     ```

    -Despite its name, `on_inactive_annotate` governs all seven functions that handle inactive calls: `annotate()`, `phase()`, `report()`, `artifact()`, `register_file()`, `register_input()`, and `register_output()`.
    +Despite its name, `on_inactive_annotate` governs all nine functions that handle inactive calls: `annotate()`, `phase()`, `report()`, `artifact()`, `register_file()`, `register_input()`, `register_output()`, `register_metadata()`, and `register_seed()`.
    +
    +### `pubrun.register_metadata(data=None, **fields)`
    +
    +Records structured run-level metadata in `manifest.json` under `extensions.metadata`.
    +
    +*   **Arguments**:
    +    *   `data`: Optional `Mapping` (for example a `dict`) of non-empty string keys to JavaScript Object Notation (JSON)-serializable values, or `None`.
    +    *   `**fields`: Additional JSON-serializable key-value pairs merged on top of `data`.
    +*   **Merge rule**: Merges top-level keys from `data` and `fields` into `extensions.metadata`. When a key appears in both `data` and `fields`, `fields` wins. Repeated calls merge by top-level key, so a later call replaces an earlier value for the same key and keeps other keys. Values are copied via JSON serialization on registration, so later mutations to caller objects do not change the recorded manifest. An empty call (`pubrun.register_metadata()`, `pubrun.register_metadata({})`, or `pubrun.register_metadata(None)`) is a valid no-op and leaves `extensions` absent from `manifest.json` if nothing else is registered.
    +*   **Errors**: Argument validation runs before the active-run check, so invalid arguments raise even when no run is active. Raises `TypeError` if `data` is neither `None` nor a `Mapping` or if any top-level key is not a `str`. Raises `ValueError` if any top-level key is empty or whitespace-only, or if any value is not JSON-serializable without `NaN` or `Infinity`. Raises `RuntimeError` if no run is active and `[events].on_inactive_annotate` is `"error"`.
    +*   **Inactive-run behavior**: When no run is active (including in ghost mode), follows `[events].on_inactive_annotate` (`"ignore"`, `"warn"`, or `"error"`).
    +*   **Manifest location and safety**: Written to `extensions.metadata` in `manifest.json` when the run finalizes; a run that registers no metadata omits `extensions`. Safe from any thread and across `os.fork()`. `pubrun bundle` scrubs home paths, usernames, secret-key values, and tokens in `extensions.metadata` while keeping non-identifying values.
    +*   **Return value**: `None`.
    +*   **Example**:
    +    ```python
    +    import pubrun
    +
    +    pubrun.register_metadata({"dataset": "v3", "split": "train"}, lr=0.01)
    +    pubrun.register_metadata(lr=0.005, batch_size=64)  # replaces lr, keeps dataset and split
    +    ```
    +
    +### `pubrun.register_seed(value, name="seed")`
    +
    +Records a random seed in `manifest.json` under `determinism.registered_seeds`. This function records the supplied value only: it does not call `random.seed()` or seed any library random number generator. Automatic seed detection and seed locking were deliberately declined; see [Removed from Roadmap](../TODO.md#removed-from-roadmap).
    +
    +*   **Arguments**:
    +    *   `value`: JSON-serializable seed value (must not be `None`, `NaN`, or `Infinity`).
    +    *   `name`: Non-empty string identifying the generator or subsystem (default `"seed"`). Leading and trailing whitespace is stripped before matching and storage.
    +*   **Replacement rule**: Appends `{"name": <stripped name>, "value": <value>}` to `determinism.registered_seeds`. Registering the same stripped `name` again replaces its recorded value in place while keeping its position in the list. Values are copied via JSON serialization on registration, so later mutations to caller objects do not change the recorded manifest.
    +*   **Errors**: Argument validation runs before the active-run check, so invalid arguments raise even when no run is active. Raises `TypeError` if `name` is not a `str`. Raises `ValueError` if `name` is empty or whitespace-only, if `value` is `None`, or if `value` is not JSON-serializable without `NaN` or `Infinity`. Raises `RuntimeError` if no run is active and `[events].on_inactive_annotate` is `"error"`.
    +*   **Inactive-run behavior**: When no run is active (including in ghost mode), follows `[events].on_inactive_annotate` (`"ignore"`, `"warn"`, or `"error"`).
    +*   **Manifest location and safety**: Written to `determinism.registered_seeds` in `manifest.json` alongside `determinism.capture_state = {"status": "complete"}`; a run that registers no seeds omits `determinism`. Safe from any thread and across `os.fork()`. `pubrun inspect` counts registered seeds alongside `events.jsonl` seed annotations and suggests `pubrun.register_seed(...)` (or `pubrun.annotate(seed=...)`) when none are recorded. `pubrun bundle` scrubs home paths, usernames, secret-key values, and tokens in `determinism.registered_seeds` while keeping non-identifying values.
    +*   **Return value**: `None`.
    +*   **Example**:
    +    ```python
    +    import random
    +    import pubrun
    +
    +    random.seed(42)
    +    pubrun.register_seed(42)
    +    pubrun.register_seed(7, name="numpy")
    +    ```

     ---

    @@ -663,6 +705,8 @@ other `fail_on` value raises `ValueError`.
     | `register_file(path, role, ...)` | Record an external file read or written elsewhere | Yes (configurable; returns `None`) |
     | `register_input(path, ...)` | `register_file` with `role="input"` | Yes (configurable; returns `None`) |
     | `register_output(path, ...)` | `register_file` with `role="output"` | Yes (configurable; returns `None`) |
    +| `register_metadata(data=None, **fields)` | Record structured run-level metadata in `manifest.json` (`extensions.metadata`) | Yes (configurable) |
    +| `register_seed(value, name="seed")` | Record a random seed in `manifest.json` (`determinism.registered_seeds`) | Yes (configurable) |
     | `subprocess.run(...)` / `subprocess.Popen(...)` | Tracked subprocess execution | Yes (falls back to subprocess) |
     | `popen(cmd)` | Tracked os.popen replacement | Yes (falls back to popen) |
     | `tracked_run(**kw)` | Context manager lifecycle | N/A (creates run) |
    @@ -689,6 +733,8 @@ other `fail_on` value raises `ValueError`.
     | `paused()` | Safe from any thread; suspends recording only in the calling thread. |
     | `report()` | Safe from any thread. |
     | `artifact()` | Safe from any thread. |
    +| `register_metadata()` | Safe from any thread. |
    +| `register_seed()` | Safe from any thread. |
     | `get_current_run()` | Safe from any thread (read-only). |
     | `tracked_run` / `audit_run` | Should wrap main-thread code. |
    ~~~~
  - Result: pass

- [x] V-02 validates E-02
  - Required evidence: Paste `git diff -- docs/functional_spec.md docs/manifest.md`, showing the section 5.2 note, the two API rows, the changed `annotate` row, the retitled section 14.3, the changed schema paragraph, and the two new optional manifest sections (`extensions` and `determinism`).
  - Observed evidence:
    ~~~~diff
    diff --git a/docs/functional_spec.md b/docs/functional_spec.md
    index ee70e00..d8f3637 100644
    --- a/docs/functional_spec.md
    +++ b/docs/functional_spec.md
    @@ -236,7 +236,7 @@ Each category corresponds to a modular capture engine and a top-level manifest s

     | Category | Config Section | Status |
     |---|---|---|
    -| Determinism | `[capture.determinism]` | Config key exists (`depth = "off"`). No capture engine implemented. |
    +| Determinism | `[capture.determinism]` | Config key exists (`depth = "off"`). No automatic capture engine is implemented; explicit seed recording uses `pubrun.register_seed()`. |

     ### 5.3 Deferred (Future Work)

    @@ -849,7 +849,7 @@ Replay is **advisory, not guaranteed**. Environment differences between the orig
     | `start(**overrides)` | Returns `Run` | Begins tracking. If a run is already active, increments `ref_count` and merges overrides (re-entrant). |
     | `stop()` | Returns `None` | Finalizes the active run. Decrements `ref_count`; only writes artifacts when count reaches zero. Safe to call with no active run. |
     | `get_current_run()` | Returns `Run \| None` | Returns the active singleton tracker, or `None`. |
    -| `annotate(message=None, **kwargs)` | Returns `None` | Emits an `annotation` event (`message` is optional). When no run is active, `[events].on_inactive_annotate` (`ignore` default, `warn`, or `error`) governs behavior across all seven inactive-guarded functions: `annotate()`, `phase()`, `report()`, `artifact()`, `register_file()`, `register_input()`, and `register_output()` (`src/pubrun/core.py::_handle_inactive`). |
    +| `annotate(message=None, **kwargs)` | Returns `None` | Emits an `annotation` event (`message` is optional). When no run is active, `[events].on_inactive_annotate` (`ignore` default, `warn`, or `error`) governs behavior across all nine inactive-guarded functions: `annotate()`, `phase()`, `report()`, `artifact()`, `register_file()`, `register_input()`, `register_output()`, `register_metadata()`, and `register_seed()` (`src/pubrun/core.py::_handle_inactive`). |
     | `phase(name)` | Context manager | Emits `phase_start`/`phase_end` events; `phase_end` carries a monotonic `elapsed_seconds` and `duration_clock: "monotonic"`. Records error type in payload if an exception occurs. Subject to `[events].on_inactive_annotate` when no run is active. |
     | `paused()` | Context manager | Suspends *recording* (console tee + subprocess spy) on the calling thread for the block: output still prints, subprocesses still run, but are not recorded. Thread-local, ref-counted/nestable, resumes on exception. Does not pause `annotate()`/`phase()` or resource sampling. |
     | `tracked_run(**overrides)` | Context manager | Wraps `start()`/`stop()`. Exit outcome (`_classify_exit_outcome`, `_stop_for_exit`): `KeyboardInterrupt` sets `"interrupted"`, `SystemExit(0)` or `SystemExit(None)` sets `"completed"`, and other exceptions or non-zero `SystemExit` set `"failed"`; `SystemExit` also records its exit code on signal capture. |
    @@ -864,6 +864,8 @@ Replay is **advisory, not guaranteed**. Environment differences between the orig
     | `register_file(path, role="input", *, label, digest, digest_algorithm, level, verify_digest, defer, metadata)` | Returns `dict \| None` | Records an external file or directory dataset read or written by other code (for example a library) into `data_files.inputs`, `outputs`, or `mixed` without wrapping its I/O. Accepts `role="input" \| "output" \| "input_output"` (`"input_output"` records into `data_files.mixed`). At `sample_hash` or `hash`, regular files use `sampled_3x1mib_v1` or full-file hashing (with `on_over_budget = "sample_hash"` downgrade), and directories use bounded `mtime`-free `dir_fingerprint_v1` (Hive Parquet, Parquet, Zarr v2/v3, Apache Arrow, and general directories; `sha256 = null`). A caller digest is recorded as asserted unless `verify_digest=True` (which supports full-file hashes as well as `sampled_3x1mib_v1` and `dir_fingerprint_v1`). Outputs (including output directories) may be registered before they exist and are completed at finalization. Subject to `[events].on_inactive_annotate` when no run is active; returns `None` with no active run or at level `none`. |
     | `register_input(path, ...)` | Returns `dict \| None` | `register_file(path, role="input", ...)`, supporting both files and directory datasets. Subject to `[events].on_inactive_annotate` when no run is active. |
     | `register_output(path, ..., defer=False)` | Returns `dict \| None` | `register_file(path, role="output", ...)`, supporting both files and directory datasets (including deferred outputs). Subject to `[events].on_inactive_annotate` when no run is active. |
    +| `register_metadata(data=None, **fields)` | Returns `None` | Merges top-level keys from `data` (an optional `Mapping`) and `fields` (`fields` wins over `data`) into `manifest.json` under `extensions.metadata`; repeated calls replace earlier values by top-level key and preserve other keys. Empty calls are valid no-ops that leave `extensions` absent when nothing else is registered. Validates arguments before the active-run check (`TypeError` for non-mapping `data` or non-`str` keys; `ValueError` for blank keys or non-JSON-serializable, `NaN`, or `Infinity` values) and follows `[events].on_inactive_annotate` when no run is active. Thread-safe and fork-safe. |
    +| `register_seed(value, name="seed")` | Returns `None` | Records `{"name": <stripped name>, "value": <value>}` in `manifest.json` under `determinism.registered_seeds` (alongside `determinism.capture_state = {"status": "complete"}`); registering the same stripped `name` again replaces its value in place while keeping its position. Records only and never seeds any generator. Validates arguments before the active-run check (`TypeError` for non-`str` `name`; `ValueError` for blank `name`, `None` value, or non-JSON-serializable, `NaN`, or `Infinity` values) and follows `[events].on_inactive_annotate` when no run is active. Thread-safe and fork-safe. |

     ### 14.2 Re-Entrant Start Behavior

    @@ -872,12 +874,7 @@ If `start()` is called while a run is already active:
     2. If the override includes a new `output_dir`, the run directory is migrated via `shutil.move()`.
     3. The existing `Run` instance is returned (not a new one).

    -### 14.3 Deferred APIs (Future Work)
    -
    -The following APIs are planned but not implemented:
    -
    -- `register_metadata()`: Inject structured metadata into the manifest.
    -- `register_seed()`: Record pseudorandom seeds for determinism tracking.
    +### 14.3 Retired APIs

     The previously planned `register_artifact()` is retired and will not be added: use
     `pubrun.artifact()` to write a file into the run directory, and
    diff --git a/docs/manifest.md b/docs/manifest.md
    index 975aac4..ebf977a 100644
    --- a/docs/manifest.md
    +++ b/docs/manifest.md
    @@ -18,7 +18,7 @@ The formal JSON Schema is at [`schemas/manifest.schema.json`](../schemas/manifes

     Phase profiling (`[capture.profiling].enabled`) adds no top-level key to `manifest.json`. Each profiled phase writes `profile-<phase>.prof` in the run directory and emits a `profile_saved` event with the file name in `events.jsonl`.

    -The JSON Schema also defines `artifacts`, `determinism`, and `extensions`, which `pubrun` does not write (`[capture.determinism]` is not yet implemented). Every top-level key that `pubrun` writes has its own section below.
    +The JSON Schema also defines `artifacts`, `determinism`, and `extensions`. `pubrun` writes `extensions` only when a run calls `register_metadata()` and writes `determinism` only when a run calls `register_seed()`; a run that calls neither omits both keys. `pubrun` never writes `artifacts`, and `[capture.determinism]` stays reserved. Every top-level key that `pubrun` can write has its own section below.

     ---

    @@ -744,6 +744,62 @@ While a run is active, a `.pubrun.lock` JSON file exists in the run directory. I

     ---

    +## `extensions` (optional)
    +
    +Present only when the run called `pubrun.register_metadata()` with at least one key-value pair. Omitted completely when no metadata was registered.
    +
    +| Field | Type | Description |
    +|---|---|---|
    +| `metadata` | object | User-supplied top-level key-value map populated by `pubrun.register_metadata(data=None, **fields)`. Repeated calls merge by top-level key (later values replace earlier values for the same key). All values are strict RFC 8259 JSON without `NaN` or `Infinity`. |
    +
    +**Example:**
    +```json
    +{
    +  "metadata": {
    +    "dataset": "v3",
    +    "lr": 0.005,
    +    "batch_size": 64
    +  }
    +}
    +```
    +
    +When exporting a portable bundle, `pubrun bundle` scrubs home paths, usernames, secret-key values, and tokens inside `extensions.metadata` while keeping non-identifying values.
    +
    +---
    +
    +## `determinism` (optional)
    +
    +Present only when the run called `pubrun.register_seed()`. Omitted completely when no seeds were registered. `[capture.determinism]` stays reserved (no automatic seed capture is implemented).
    +
    +| Field | Type | Description |
    +|---|---|---|
    +| `registered_seeds` | list[object] | Ordered list of seeds recorded via `pubrun.register_seed(value, name="seed")`. Re-registering the same whitespace-stripped `name` replaces its value in place while preserving list order. |
    +| `capture_state` | object | Always `{"status": "complete"}` when seeds are recorded. See [Capture State](#capture-state). |
    +
    +### `determinism.registered_seeds[]`
    +
    +| Field | Type | Description |
    +|---|---|---|
    +| `name` | string | Non-empty seed label with leading and trailing whitespace stripped (defaults to `"seed"`). |
    +| `value` | any JSON value | Strict RFC 8259 JSON seed value (never `null`, `NaN`, or `Infinity`). |
    +
    +`schemas/manifest.schema.json` (`$defs.determinism_section`) also defines `determinism.python_hash_seed`; `pubrun` never writes this field.
    +
    +**Example:**
    +```json
    +{
    +  "registered_seeds": [
    +    {"name": "seed", "value": 42},
    +    {"name": "numpy", "value": 7}
    +  ],
    +  "capture_state": {"status": "complete"}
    +}
    +```
    +
    +`pubrun inspect` counts entries in `determinism.registered_seeds` alongside `events.jsonl` seed annotations and suggests `pubrun.register_seed(...)` (or `pubrun.annotate(seed=...)`) when none are recorded. When exporting a portable bundle, `pubrun bundle` scrubs home paths, usernames, secret-key values, and tokens inside `determinism.registered_seeds` while keeping non-identifying values.
    +
    +---
    +
     ## `scheduler` (optional)
    ~~~~
  - Result: pass

- [x] V-03 validates E-03
  - Required evidence: Paste `git diff -- docs/configuration.md docs/architecture.md src/pubrun/resources/default.toml` (showing the new rows in `docs/architecture.md#16. Public API` and the updated comments/tables) and the `PASSED` line of required test 1 (zero failed, zero skipped).
  - Observed evidence:
    ~~~~diff
    diff --git a/docs/architecture.md b/docs/architecture.md
    index e49ad69..2807478 100644
    --- a/docs/architecture.md
    +++ b/docs/architecture.md
    @@ -267,6 +267,8 @@ Core primitives exposed at module level:
     | `register_file()` | Record provenance for an external file with an explicit role. |
     | `register_input()` | Convenience wrapper for `register_file(..., role="input")`. |
     | `register_output()` | Convenience wrapper for `register_file(..., role="output")`. |
    +| `register_metadata()` | Record structured run-level metadata in `manifest.json` (`extensions.metadata`). |
    +| `register_seed()` | Record a random seed in `manifest.json` (`determinism.registered_seeds`). |
     | `subprocess` | Explicit tracked subprocess wrappers (`subprocess.run()` and `subprocess.Popen()`). |
     | `popen()` | Drop-in `os.popen()` replacement with provenance tracking. |
     | `tracked_run()` | Context manager for full run lifecycle. |
    diff --git a/docs/configuration.md b/docs/configuration.md
    index cc46331..0eb01ab 100644
    --- a/docs/configuration.md
    +++ b/docs/configuration.md
    @@ -119,7 +119,7 @@ Controls the real-time `events.jsonl` stream.
     | `enabled` | bool | `true` | Whether to write events (phases, annotations) to `events.jsonl`. |
     | `max_tracked_events` | int | `1000000` | Maximum number of regular events written per run. When exhausted, non-critical events are silently dropped. Critical events (annotations, phases) bypass this limit up to a secondary cap of 10x this value (minimum 10,000). |
     | `flush_interval_events` | int | `100` | Number of non-critical events to buffer before flushing to disk. Higher values improve throughput but increase data-loss window on hard crashes. Critical events (annotations, phases) always flush immediately regardless. |
    -| `on_inactive_annotate` | string | `"ignore"` | Behavior when an active-run API function is called with no active run: `"ignore"`, `"warn"`, or `"error"`. Applies to `annotate()`, `phase()`, `report()`, `artifact()`, `register_file()`, `register_input()`, and `register_output()`. |
    +| `on_inactive_annotate` | string | `"ignore"` | Behavior when an active-run API function is called with no active run: `"ignore"`, `"warn"`, or `"error"`. Applies to `annotate()`, `phase()`, `report()`, `artifact()`, `register_file()`, `register_input()`, `register_output()`, `register_metadata()`, and `register_seed()`. |

     ### `[redaction]`

    @@ -328,7 +328,7 @@ Controls executable and local container-image inspection defaults for `pubrun ex

     | Key | Type | Default | Description |
     |---|---|---|---|
    -| `depth` | string | `"off"` | **Reserved (currently without effect).** Intended to track or lock pseudorandom seeds (Python `random`, numpy). |
    +| `depth` | string | `"off"` | **Reserved (currently without effect).** Intended to track or lock pseudorandom seeds automatically (Python `random`, numpy). Explicit seed recording through `pubrun.register_seed()` works regardless of this key. |

     ---

    diff --git a/src/pubrun/resources/default.toml b/src/pubrun/resources/default.toml
    index ccc5449..e6eeae7 100644
    --- a/src/pubrun/resources/default.toml
    +++ b/src/pubrun/resources/default.toml
    @@ -174,8 +174,8 @@ max_tracked_events = 1000000
     flush_interval_events = 100

     # Behavior when inactive-guarded APIs (pubrun.annotate(), phase(), report(),
    -# artifact(), register_file(), register_input(), register_output()) are called
    -# with no active run.
    +# artifact(), register_file(), register_input(), register_output(),
    +# register_metadata(), register_seed()) are called with no active run.
     # Values: "ignore" (default, safest), "warn", "error" (raises RuntimeError)
     on_inactive_annotate = "ignore"
    ~~~~
    Required test 1 (`python3 -m pytest tests/test_cli.py -k "default_toml_comments" -v --no-cov -p randomly`):
    ```text
    tests/test_cli.py::TestCliErgonomicsAndCompat2ge0ea::test_default_toml_comments_accuracy_and_gpu_clock_active PASSED [100%]
    ====================== 1 passed, 123 deselected in 0.52s =======================
    ```
  - Result: pass

- [x] V-04 validates E-04
  - Required evidence: Paste the `grep` output (only the unrelated "all seven read commands" line in `docs/functional_spec.md`), the printed `extensions` and `determinism` from the isolated `PYTHONPATH=src python3 -c` run that E-04 performs (starting and stopping its own run inside `tempfile.TemporaryDirectory()` with `pubrun.noauto`), the final summary line of required test 2 (re-derived collected/passed count, zero failed, zero skipped), and the `result` record of required test 3 (`aw sanitize --agent`) showing `"outcome":"clean"`, `"exit":0`, and `"findings":0`.
  - Observed evidence:
    Code on disk (`src/pubrun/core.py::register_metadata`, `src/pubrun/core.py::register_seed`, `src/pubrun/tracker.py::Run.to_manifest_dict`, `src/pubrun/report/reproducibility.py::_assess_capture_completeness`, and `src/pubrun/bundle/redact.py::redact_manifest_for_bundle`) matches every item in the Goal section with no divergence.

    `grep` check:
    ```text
    docs/functional_spec.md:797:- Uniform machine-readable read output and exit codes: all seven read commands (`status`, `show`/`report`, `inspect`, `diff`, `methods`, `roots`, and `res`/`resources`/`cpu`/`mem`) share a strict RFC 8259 `--json`/`--jsonl` envelope (`schema_version: "1.0"`, `pubrun_version`) with zero ANSI color escapes on `stdout`, all warnings and notices routed to `stderr`, empty `stdout` for zero-record `--jsonl` streams, and a deterministic `0`/`1`/`2` exit-code contract (`0` success, `1` operational/data error or strict threshold trigger, `2` invalid arguments or incompatible flag combinations such as `--json` with `--jsonl`).
    ```
    Isolated `PYTHONPATH=src python3 -c` probe (`tempfile.TemporaryDirectory()` with `pubrun.noauto`, no `runs/` directory created):
    ```text
    extensions: {"metadata": {"a": 2, "b": 3}}
    determinism: {"registered_seeds": [{"name": "seed", "value": 2}, {"name": "numpy", "value": 5}], "capture_state": {"status": "complete"}}
    ```
    Required test 2 (`python3 -m pytest tests/test_api.py tests/test_register_metadata_seed.py -q --no-cov -p randomly`):
    ```text
    ....................................................................     [100%]
    68 passed in 6.45s
    ```
    Required test 3 (`aw sanitize --agent`):
    ```json
    {"schema":"aw.agent/v1","kind":"result","cmd":"check-local-leaks","outcome":"clean","exit":0,"verified":true,"complete":true,"checked":1422,"findings":0,"evidence":["leak-scan"],"next":null}
    ```
  - Result: pass

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

Execution contract (applies once a human approves this plan):
1. **Open questions gate:** No open questions.
2. **Scope fence:** Edit only the six files in `- Scope-Paths:`. Document the behavior of the code on disk; if it differs from the Goal list (for example a different manifest location chosen at plan review of `7322ph`), document the code and note the difference in `V-04`. Do not change code. If another path must change, justify it with `--scope-reason` at finalization; stop only for a genuinely unsafe condition.
3. **Honesty rule:** Paste actual command output in every `V-*` `Observed evidence:` field. Never claim that tests passed without running them.
4. **Path-scoped commits:** Commit only this plan's files with `aw commit 1t6oy6 -- <paths>`. Never use `git add -A`, and never push.
5. **Lifecycle transition:** After every `E-*` item is `performed`, every `V-*` item is `pass`, and `aw ipd lint --phase pre-transition` conforms, report the result in a managed lane so the runner finalizes. Outside a managed lane, run `aw ipd finalize 1t6oy6 --actor '<agent/model>' --message '<summary>' --apply`. Never hand-roll `git mv` to `executed/`.
