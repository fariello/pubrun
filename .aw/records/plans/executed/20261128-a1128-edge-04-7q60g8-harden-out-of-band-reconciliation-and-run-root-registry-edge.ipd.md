# IPD: Harden out-of-band reconciliation and run-root registry edge cases

- Date: 2026-11-28
- Kind: child
- Concern: edge-cases
- Scope: whole project (pubrun)
- Scope-Paths: src/pubrun/reconcile/sidecar.py, src/pubrun/reconcile/slurm.py, src/pubrun/roots.py, docs/manifest.md, docs/hpc.md, tests/test_reconcile_core.py, tests/test_reconcile_slurm.py, tests/test_roots.py
- Item-Dependencies: none
- Status: executed
- Readiness: go-pending-approval
- Review-Depth: complex
- Work-Kind: bug
- Priority: medium
- Set: a1128-edge
- Order: 4
- Highest E allocated: 05
- Author: Antigravity
- Id: 7q60g8

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md`, including requirement 12 (diagrams).

## Workflow history

- 2026-11-30 executed (aw agy run model=Gemini-4-Neon-High): aw agy run self-finalize: 7q60g8 verified (set a1128-edge, attempt 1).
- 2026-11-30 approved (aw set): status set to approved
- 2026-11-29 /plan-review (Antigravity / Gemini 4 Neon (High)): APPROVE WITH REVISIONS APPLIED; PR-016, PR-017, PR-018, PR-019, PR-020
- 2026-11-29 to-review (aw set): demoted reviewed -> to-review: gemini-4-neon-low was not good enough gemini-4-neon-high said so.
- 2026-11-29 /plan-review (OpenCode / Claude Opus 5.5): APPROVE WITH REVISIONS APPLIED; PR-001, PR-002, PR-003, PR-004, PR-005, PR-006, PR-007, PR-008, PR-009, PR-010, PR-011, PR-012, PR-013, PR-014, PR-015
- 2026-11-28 /assess edge-cases (Antigravity): assessed; proposed 5 changes covering out-of-band reconciliation and run-root registry boundaries.

## Goal

Close the edge cases where `pubrun status --reconcile` (out-of-band reconciliation, which writes an immutable `reconciliation.json` sidecar for a run that died without finalizing) or the run-root registry (`pubrun roots`, one marker file per registered output directory) crashes, drops a whole batch, or accepts a record it should refuse. After this plan:

1. A non-UTF-8 byte in `squeue` or `sacct` output no longer makes the Slurm adapter fail for every candidate in the batch.
2. Adapter evidence that holds a value JSON cannot encode (for example a `pathlib.Path`) or keys of mixed types is stored as strings, so building and writing the sidecar never raises `TypeError`.
3. `load_reconciliation` refuses a sidecar whose `confidence` or `detail` does not match `schemas/reconciliation.schema.json`, so the engine reports it as malformed and never overwrites it.
4. `roots.register_root` called directly from Python with `source="manual"` expands `~` and `$VAR` (as `remove_root` already does) and refuses a blank path. A run root whose path cannot be encoded as UTF-8 is refused with a clear message by `register_root` and reported as not registered by `remove_root`, instead of raising `UnicodeEncodeError`.

Sibling plan `hm25wu` (Set `a1128-bugs`, Order 4) already owns four fixes the assessment also proposed here: the finalized-manifest skip and re-check before `write_reconciliation` in the engine, the engine's per-run `TypeError` catch, the `squeue` terminal fallback after an `.extern`-only `sacct` result, and `adapter`/`reason` validation in `load_reconciliation`. This plan does not repeat them (see Deferred).

Run-root registration in `register_root` after E-03:

```mermaid
flowchart TD
    START["register_root(path, source)"] --> EXP{"source is manual?"}
    EXP -->|Yes| EXPAND["expand tilde and $VAR"]
    EXP -->|No| RAW["keep raw path string"]
    EXPAND --> BLANK{"resulting path string is blank or whitespace?"}
    RAW --> BLANK
    BLANK -->|"Yes, manual"| ERR["raise ValueError"]
    BLANK -->|"Yes, auto"| SKIP["return False, no marker"]
    BLANK -->|No| CANON["canonicalize with realpath"]
    CANON --> UTF{"canonical path encodes as strict UTF-8?"}
    UTF -->|"No, manual"| ERR
    UTF -->|"No, auto"| SKIP
    UTF -->|Yes| REST["existing auto-mode checks, then write marker"]
```

## Detailed Implementation Checklist (TODO)

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: write for a modest executor that cannot hold much in its head. Each E-item is one step (one concern, about one file, executable in one focused pass) and its V-item names each unit it covers with its own check; a plan stays at about 5 E-items and 8 work Scope-Paths, else split it into more child plans (guidance, `IPD-Z603`). Accepted execution states: blocked, failed, pending, performed; terminal gate demands 'performed'.

### Task group 1: Reconciliation sidecar and Slurm adapter

- [x] E-01 Validate `confidence` and `detail` in `load_reconciliation` and normalize `evidence` in `build_reconciliation_record`, in `src/pubrun/reconcile/sidecar.py`; add regression tests to `tests/test_reconcile_core.py`.
  - Depends on: none
  - Expected outcome:
    1. `load_reconciliation` returns `None` when `confidence` is missing, is not a string, or is not in `CONFIDENCE_LEVELS` (`"high"`, `"medium"`, `"low"`, imported from `pubrun.reconcile.base` and already used by `build_reconciliation_record`), and when `detail` is missing, is not a string, or is longer than `_DETAIL_MAX_LENGTH` (500, the schema `maxLength`). Add these checks after the existing `reconciled_at_utc` check. Sibling plan `hm25wu` E-03 adds `adapter` and `reason` checks to the same function; keep both changes.
    2. Effect on callers: `reconcile_runs` in `src/pubrun/reconcile/engine.py` already treats a sidecar that `load_reconciliation` rejects as malformed ("is malformed or invalid; refusing to overwrite.") and never rewrites it. `pubrun status` reads sidecars through its own `_load_reconciliation_sidecar` in `src/pubrun/status.py`, which this item does not change.
    3. A new module-level helper `_normalize_evidence(value)` in `sidecar.py` is applied to the result of `_sanitize_json_value(observation.evidence)` in `build_reconciliation_record`. It returns `str`, `int`, `float`, `bool`, and `None` unchanged; turns a `list` or `tuple` into a list of normalized items; turns a `dict` into a dict whose keys are strings (checking `str` unchanged first, then `isinstance(k, bool)` before `int`/`float` so `True`/`False` become `"true"`/`"false"`, then `None` as `"null"`, then `int` or `float` as `json.dumps(k, allow_nan=False)` writes it with `"null"` fallback if non-finite, and any other key as `str(k)`) and whose values are normalized; and turns any other value into `str(value)`. When a converted non-string key equals a key that was already an explicit `str` key in the input dict, keep the entry with the explicit `str` key regardless of dict insertion order. A review probe showed that `json.dumps(..., sort_keys=True, allow_nan=False)`, as `write_reconciliation` calls it, raises `TypeError` for `{"p": Path("x")}` and for `{1: "a", "b": 2}`, because `_sanitize_json_value` in `src/pubrun/writer.py` returns non-float objects untouched. Do not change `writer.py`.
    4. The existing rule that a non-`dict` `evidence` raises `ValueError` stays.
    5. Tests in `tests/test_reconcile_core.py`:
       - A record from `build_reconciliation_record`, written to `reconciliation.json` with `json.dumps`, loads as not `None`. The same record with `confidence` removed, set to `"certain"`, or set to `1`, or with `detail` removed, set to `5`, or set to a 501-character string, loads as `None`.
       - `reconcile_runs` on a run directory holding `.pubrun.lock` and a sidecar whose `confidence` is `"certain"` returns an outcome with `action == "error"`, and the sidecar bytes are unchanged afterwards.
       - `build_reconciliation_record` with evidence `{"path": Path("x"), 1: "a", "b": 2, "nested": {"t": (1, Path("y"))}}` returns evidence `{"path": str(Path("x")), "1": "a", "b": 2, "nested": {"t": [1, str(Path("y"))]}}`; `write_reconciliation` with that record succeeds and `load_reconciliation` returns the same evidence. Both `{1: "int", "1": "str"}` and `{"1": "str", 1: "int"}` become `{"1": "str"}`.
       - Cross-plan compatibility with `hm25wu` E-01 (`BUG-26`): if `hm25wu` E-01 has already landed and added a `TypeError` isolation test in `tests/test_reconcile_core.py` that relies on `evidence={"p": Path("x")}` or `{1: "a", "b": 2}` raising `TypeError` during `reconcile_runs`, update that test to inject `TypeError` directly via a monkeypatched `write_reconciliation` (or `build_reconciliation_record`) for the failing run directories so `reconcile_runs`'s `TypeError` isolation continues to be verified alongside E-01's evidence normalization.
  - Execution state: performed

- [x] E-02 Decode Slurm command output as UTF-8 with replacement in `src/pubrun/reconcile/slurm.py` (`SlurmReconciliationAdapter._run_slurm_cmd`); add regression tests to `tests/test_reconcile_slurm.py`.
  - Depends on: none
  - Expected outcome:
    1. Both `self._runner(...)` calls in `_run_slurm_cmd` (with and without `disable_spy`) pass `encoding="utf-8", errors="replace"` beside the existing `text=True`. A review probe showed that `subprocess.run(..., capture_output=True, text=True)` on output containing byte `0xff` raises `UnicodeDecodeError`, a `ValueError` subclass that the `except subprocess.TimeoutExpired` and `except OSError` handlers around the calls do not catch; the engine's `except Exception` around `adapter.reconcile_batch` then logs a warning and leaves every Slurm candidate in the batch unresolved. With the two arguments the same output decoded to `"a\ufffdb"`. Naming UTF-8 is correct here: without it, `text=True` decodes with the pubrun process's own locale codec, which varies by host, while the child runs under `LC_ALL=C` and writes the job names and reasons Slurm stored, unchanged.
    2. Sibling plan `hm25wu` E-02 changes the `env` mapping in the same function (it pins `SLURM_TIME_FORMAT` and removes `SQUEUE_*`/`SACCT_*` variables); keep both changes.
    3. Tests in `tests/test_reconcile_slurm.py`, using the `fake_runner(cmd, **kwargs)` pattern already in that file. The fake builds its output as bytes and decodes it with `kwargs.get("encoding") or "utf-8"` and `kwargs.get("errors") or "strict"`, so it raises `UnicodeDecodeError` when no `errors` value is passed, as `subprocess.run` does:
       - With `squeue_bin=""` and a `sacct` line for job `70001` with state `FAILED`, exit code `2:0`, and byte `0xff` in the `Reason` field, `reconcile_batch` returns a terminal observation for that candidate with `status == "failed"` and `exit_code == 2`.
       - With a `squeue` line for job `70002` in state `RUNNING` with byte `0xff` in the reason field, `reconcile_batch` returns a non-terminal observation with `status == "running"` and the `sacct` fake is not called for that job.
  - Execution state: performed

### Task group 2: Run-root registry

- [x] E-03 Make `register_root` expand manual paths, refuse blank paths, and refuse paths that are not UTF-8-encodable, and make `remove_root` report such a path as not registered, in `src/pubrun/roots.py`; add regression tests to `tests/test_roots.py`.
  - Depends on: none
  - Expected outcome:
    1. In `register_root`, `_do_register` reads `raw = os.fspath(root_path)`, expands it via `_expand_path_str(raw)` when `source == "manual"` (leaving `raw` unchanged in `auto` mode), and checks `if not candidate_raw.strip(): raise ValueError("Run root path is empty")`. Checking after manual expansion ensures both blank inputs (`""`, `"   "`) and manual environment variables that expand to empty or whitespace (for example `"$PUBRUN_EMPTY_ROOT"` when `PUBRUN_EMPTY_ROOT=""`) are refused instead of canonicalizing to the current working directory. The existing `if is_auto:` wrapper turns that into a debug log and `False`; in manual mode it propagates.
    2. In `auto` mode, `_do_register` passes `raw` unchanged to `_canonical_path` (no `_expand_path_str`). Auto callers (`Run` in `src/pubrun/tracker.py` with `self.output_base_dir`, and `run_exec` in `src/pubrun/exec_wrapper/runner.py` with `base_dir`) pass a directory the configuration loader already expanded, so expanding again would register the wrong directory when a path contains a literal `$`. The CLI `pubrun roots add` already expands before it calls `register_root`, so its behavior does not change.
    3. A new helper `_is_utf8_encodable(text)` returns `True` when `text.encode("utf-8")` succeeds and `False` on `UnicodeEncodeError`. `_do_register` raises `ValueError(f"Run root path cannot be encoded as UTF-8: {canonical!r}")` when the canonical path fails it, before it reads the registry directory. In `remove_root`, the first loop skips `_marker_filename` for a candidate that fails it; the second loop, which compares paths read from existing markers, needs no change, so such a path returns `False` because no marker can hold it. A review probe with a POSIX directory whose name contains byte `0xff`: `pubrun roots add` exited `1` with "surrogates not allowed", and `pubrun roots remove` exited `1` with a `UnicodeEncodeError` traceback from `_marker_filename`. Do not make `_marker_filename` accept such paths: the same probe, with hashing made surrogate-safe, registered the root, and `pubrun roots` then exited `1` with a `UnicodeEncodeError` traceback from `print(render_roots_table(entries))`.
    4. Sibling plan `t2hiym` E-08 (`BUG-08`) changes `_is_auto_registration_enabled` in the same module; keep both changes.
    5. Tests in `tests/test_roots.py` `TestRootsRegistryStore`, setting `PUBRUN_STATE_DIR`, removing `PYTEST_CURRENT_TEST`, and patching `roots.is_ephemeral_root` to return `False`, as `test_register_root_markers_idempotency_and_permissions` does:
       - With `PUBRUN_TEST_ROOT` set to an existing directory, `register_root("$PUBRUN_TEST_ROOT", source="manual")` returns `True`, `list_roots()` holds one entry whose `path` equals `os.path.realpath` of that directory, and `remove_root("$PUBRUN_TEST_ROOT")` returns `True`.
       - `register_root(d, source="auto")` for an existing directory `d` whose name contains the literal text `$PUBRUN_TEST_ROOT` (with that variable set) records `os.path.realpath(d)` unchanged.
       - `register_root("", source="manual")`, `register_root("   ", source="manual")`, and `register_root("$PUBRUN_EMPTY_ROOT", source="manual")` (with `PUBRUN_EMPTY_ROOT=""`) raise `ValueError`; `register_root("   ", source="auto")` returns `False`; the registry directory holds no marker afterwards.
       - Skipped on Windows: for `bad = str(tmp_path / "runs") + "\udcff"`, `register_root(bad, source="manual")` raises `ValueError` whose message contains `"UTF-8"`, `register_root(bad, source="auto")` returns `False`, and, with one other root registered, `remove_root(bad)` returns `False` and `list_roots()` still holds that other root.
  - Execution state: performed

### Task group 3: Documentation and validation

- [x] E-04 Update the documented behavior in `docs/manifest.md` and `docs/hpc.md`.
  - Depends on: E-01, E-02
  - Expected outcome:
    1. `docs/manifest.md` reconciliation field table, `evidence` row: add that evidence keys are always strings and that a value JSON cannot represent is stored as its string form.
    2. `docs/hpc.md` "Out-of-band reconciliation" section, the "Batched Slurm queries" bullet: after the environment note (`TZ=UTC`, `LC_ALL=C`, preserving sibling plan `hm25wu` E-07's `SLURM_TIME_FORMAT` and `SQUEUE_*`/`SACCT_*` text if already present), add that command output is decoded as UTF-8 and bytes that are not valid UTF-8 are replaced, so one unusual job name or reason does not stop reconciliation.
    3. Write no em or en dashes (`—`, `–`) in any line added to `docs/manifest.md` or `docs/hpc.md` (user-facing prose contract).
    4. No change to `docs/cli.md`: its `pubrun roots add PATH` row and the CLI already expand and refuse blank paths, and E-03 changes only direct Python calls and the refusal of non-UTF-8 paths, which the CLI already reports as an error. No change to `docs/functional_spec.md`: it states the Slurm environment, not how output is decoded, and it lists no `load_reconciliation` field rules.
  - Execution state: performed

- [x] E-05 Run the targeted randomized test suites and the three `mypy` platform checks.
  - Depends on: E-01, E-02, E-03, E-04
  - Expected outcome: `python -m pytest tests/test_reconcile_core.py tests/test_reconcile_local.py tests/test_reconcile_slurm.py tests/test_reconcile_cli.py tests/test_roots.py tests/test_status.py tests/test_bundle_export.py --no-cov -p randomly` exits `0`, and `mypy`, `mypy --platform win32`, and `mypy --platform darwin` each exit `0`.
  - Execution state: performed

## Project conventions discovered (Step 0)

- `src/pubrun/reconcile/` is CLI-only, Python 3.8+ standard-library-only, never imported on `import pubrun`, and must never mutate `manifest.json`. Existing valid or malformed `reconciliation.json` files are never overwritten.
- `src/pubrun/roots.py` is standard-library-only and lock-free. In `auto` mode `register_root` fails open (debug log, returns `False`); in `manual` mode errors propagate.
- Executed plan `9w4aqx` defines the Slurm state map: a `COMPLETED` allocation with exit `0:0` stays `completed` even when a step reports `OUT_OF_MEMORY`, and `DerivedExitCode` is consulted only when the allocation `ExitCode` is missing or carries no signal under step OOM.
- `tests/test_reconcile_local.py` tests that `LocalReconciliationAdapter.can_handle` accepts a missing or blank `hostname`; this plan preserves that contract.
- `.github/workflows/ci.yml` runs `mypy`, `mypy --platform win32`, and `mypy --platform darwin`.
- Tests assert observable behavior and return values without code-pinning.

## Findings

| ID | Severity | Remediation Risk | Persona | Finding |
|---|---|---|---|---|
| EC-23 | High | Low (functionality) | QA / Software Engineer | `src/pubrun/reconcile/engine.py` (`reconcile_runs`): skips the finalized-manifest check when `.pubrun.lock` lingers and does not re-check `manifest.json` before `write_reconciliation()`, so a cleanly completed run can get an immutable false `crashed` sidecar. Owned by `hm25wu` E-01 (`BUG-25`); not fixed here. |
| EC-24 | Medium | Low (functionality) | QA Engineer | `src/pubrun/reconcile/slurm.py` (`SlurmReconciliationAdapter._run_slurm_cmd`): passes `text=True` without `encoding` or `errors`, so a non-UTF-8 byte raises `UnicodeDecodeError`, which the engine catches as an adapter failure, leaving every Slurm candidate in the batch unresolved (reproduced in review). Medium, not High: nothing crashes and no wrong sidecar is written. |
| EC-25 | Medium | Medium-High (functionality) | QA / Software Engineer | `src/pubrun/reconcile/slurm.py` (`_build_sacct_observation`, `reconcile_batch`): the assessment proposed using a non-zero `DerivedExitCode` for a `COMPLETED` `0:0` job with a step OOM, which reverses the executed `9w4aqx` contract and the tests that assert it; claimed that requeued jobs read a stale row, which the `sacct` command (no `--duplicates`) cannot return; and found that an `.extern`-only result skips the `squeue` fallback, owned by `hm25wu` E-02 (`BUG-28`). None is fixed here. |
| EC-26 | Low | Low (functionality) | QA Engineer | `src/pubrun/reconcile/sidecar.py` (`build_reconciliation_record`, `write_reconciliation`): evidence holding a non-JSON value or mixed-type keys raises `TypeError` from `json.dumps` (reproduced in review). Low because built-in adapters produce JSON-safe evidence; only a third-party adapter registered through the `pubrun.reconcile_adapters` entry point can trigger it. The engine's `TypeError` catch is owned by `hm25wu` E-01 (`BUG-26`). |
| EC-27 | Low | Low (functionality) | Security / QA Engineer | `src/pubrun/reconcile/sidecar.py` (`load_reconciliation`): accepts a corrupt or edited sidecar with missing or invalid `confidence` or `detail`. The `adapter` and `reason` checks are owned by `hm25wu` E-03 (`BUG-30`). |
| EC-28 | Low | Low (functionality) | QA Engineer | `src/pubrun/reconcile/local.py` (`LocalReconciliationAdapter.reconcile_batch`): skips `is_same_process` when `started_at_utc` is missing, so a recycled PID reads as `running`. Not fixed here (see Deferred): every lock writer records `started_at_utc`, and the result is non-terminal, so no sidecar is written. |
| EC-29 | Low | Low (functionality) | QA Engineer | `src/pubrun/roots.py` (`register_root`, `remove_root`, `_marker_filename`): direct Python calls to `register_root` do not expand `~`/`$VAR` (unlike `remove_root`) and accept a blank path as the current directory; a path that is not UTF-8-encodable makes `pubrun roots remove` exit with a `UnicodeEncodeError` traceback (reproduced in review). Low because the CLI already expands and refuses blank input. |

## Proposed changes (ordered, validatable)

1. **`src/pubrun/reconcile/sidecar.py` (E-01):** validate `confidence` and `detail` in `load_reconciliation`; normalize `evidence` to JSON-safe keys and values in `build_reconciliation_record`.
2. **`src/pubrun/reconcile/slurm.py` (E-02):** pass `encoding="utf-8", errors="replace"` in `_run_slurm_cmd`.
3. **`src/pubrun/roots.py` (E-03):** refuse blank paths; expand manual paths; refuse paths that are not UTF-8-encodable in `register_root` and skip them in `remove_root`.
4. **Documentation (E-04):** update `docs/manifest.md` and `docs/hpc.md`.
5. **Validation (E-05):** run the seven suites and three `mypy` platforms.

## Deferred / out of scope (with reason)

- **Finalized-manifest skip with a lingering lock and the re-check before `write_reconciliation` (`EC-23`):** not fixed here. Sibling plan `hm25wu` E-01 (`BUG-25`) makes exactly this change in `reconcile_runs`.
  - Carrier: hm25wu
  - Carrier-Evidence: .aw/records/plans/executed/20261128-a1128-bugs-04-hm25wu-fix-out-of-band-reconciliation-engine-sidecar-and-slurm-bugs.ipd.md
- **Engine per-run `TypeError` catch around `build_reconciliation_record`/`write_reconciliation` (`EC-26` part):** not fixed here. `hm25wu` E-01 (`BUG-26`) adds it. E-01 of this plan removes the cause for evidence values.
  - Carrier: hm25wu
  - Carrier-Evidence: .aw/records/plans/executed/20261128-a1128-bugs-04-hm25wu-fix-out-of-band-reconciliation-engine-sidecar-and-slurm-bugs.ipd.md
- **`squeue` terminal fallback after an `.extern`-only `sacct` result (`EC-25` part):** not fixed here. `hm25wu` E-02 (`BUG-28`) moves the `continue` in `reconcile_batch`.
  - Carrier: hm25wu
  - Carrier-Evidence: .aw/records/plans/executed/20261128-a1128-bugs-04-hm25wu-fix-out-of-band-reconciliation-engine-sidecar-and-slurm-bugs.ipd.md
- **`adapter` and `reason` validation in `load_reconciliation` (`EC-27` part):** not fixed here. `hm25wu` E-03 (`BUG-30`) adds it.
  - Carrier: hm25wu
  - Carrier-Evidence: .aw/records/plans/executed/20261128-a1128-bugs-04-hm25wu-fix-out-of-band-reconciliation-engine-sidecar-and-slurm-bugs.ipd.md
- **Use `DerivedExitCode` for a `COMPLETED` `0:0` job with a step OOM (`EC-25` part):**
  - Carrier-Declined: reverses an approved contract. Executed plan `9w4aqx` specifies that a `COMPLETED` allocation with exit `0:0` stays `completed`, and `tests/test_reconcile_slurm.py` asserts it (`_map_slurm_state("COMPLETED", exit_code=0, step_oom=True)` returns `completed`, and the `c_clean` case is commented "must stay completed"). Slurm reports `COMPLETED` with `0:0` when the batch script itself returned `0`, which means the script handled the failed step. Changing that classification is a product decision for a new spec or plan, not an edge-case fix.
- **Pick the latest allocation row for a requeued job (`EC-25` part):**
  - Carrier-Declined: not reproducible. The `sacct` call in `reconcile_batch` passes no `--duplicates` (`-D`) option, and `sacct` documents that without it only the most recent record of a requeued job is returned (`https://slurm.schedmd.com/sacct.html`, option `--duplicates`).
- **Verify script identity when `started_at_utc` is missing (`EC-28`):**
  - Carrier-Declined: unreachable through pubrun's own writers. `Run` (`src/pubrun/tracker.py`) and `_write_exec_lock_file` (`src/pubrun/exec_wrapper/runner.py`) always record `started_at_utc` in `.pubrun.lock`, and `engine` falls back to `manifest.json` `timing.started_at_utc`. The outcome is a non-terminal `still_running`, so no immutable record is written. A fix would call `is_same_process` with no start time, which is only safe after `kvwplo` E-03 makes a non-finite start inconclusive, adding a cross-plan dependency for an unreachable case.
- **`LocalReconciliationAdapter` refusing a blank or missing `hostname` outright (`EC-50`):**
  - Carrier-Declined: `tests/test_reconcile_local.py` intentionally accepts a blank or `None` hostname for single-host runs recorded before hostnames were captured; refusing them would leave those runs unreconcilable. The orchestrator `q0ncqb` lists this deferral without a carrier.
- **`CHANGELOG.md` is not edited here.**
  - Carrier-Declined: the release-notes workflow drafts changelog entries from the executed changes at release time, as sibling plans `hs7ist`, `piuxhc`, and `kvwplo` also record.

## Scope check

- Over-scope: none. Each E-item traces to one finding row (EC-26 and EC-27 to E-01, EC-24 to E-02, EC-29 to E-03) or to the documentation they change (E-04).
- Under-scope: none after review. Review removed `src/pubrun/reconcile/engine.py` and `src/pubrun/reconcile/local.py` (their fixes are carried by `hm25wu` or declined), and added `docs/manifest.md` and `docs/hpc.md` (E-04). `tests/test_reconcile_local.py`, `tests/test_reconcile_cli.py`, `tests/test_status.py`, and `tests/test_bundle_export.py` still run in E-05.

## Required tests / validation

1. Add the regression tests named in each E-item to its test file: E-01 to `tests/test_reconcile_core.py`, E-02 to `tests/test_reconcile_slurm.py`, E-03 to `tests/test_roots.py`. Every test calls the code and asserts returned values, records loaded from disk, file bytes, or raised exceptions.
2. Run the `python -m pytest` command in E-05.
3. Run `mypy`, `mypy --platform win32`, and `mypy --platform darwin`.
4. Report every skipped test as skipped, not as passed. The non-UTF-8 path test in E-03 is skipped on Windows.
5. Matrix validation: E-03 behaves differently on Windows (path encoding and `os.path.expandvars`). The executor does not push. After a human pushes the Set, the CI matrix must pass before the Set is complete. Child `386ej4` owns whole-Set verification.

## Spec / documentation sync

E-04 changes two user-facing documents:

- `docs/manifest.md`: the `evidence` row of the reconciliation field table (string keys, string form for non-JSON values).
- `docs/hpc.md`: the "Batched Slurm queries" bullet (UTF-8 decoding with replacement).

`docs/cli.md` and `docs/functional_spec.md` need no change (E-04 item 4). `schemas/reconciliation.schema.json` does not change: E-01 enforces rules the schema already states. No `.spec.md` file is amended.

## Open questions

None.

## Validation and cross-check (verify before reporting done)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands `pass`.

- [x] V-01 validates E-01
  - Required evidence: pasted `git diff src/pubrun/reconcile/sidecar.py`, and pasted `pytest` output for the E-01 tests with test names showing: (1) the unmodified record loads and each of the six `confidence`/`detail` variants loads as `None`; (2) `reconcile_runs` reports `action == "error"` and leaves the invalid sidecar's bytes unchanged; (3) the mixed evidence is returned, written, and reloaded with string keys and string paths; (4) both `{1: "int", "1": "str"}` and `{"1": "str", 1: "int"}` become `{"1": "str"}`; (5) if `hm25wu` E-01's `TypeError` isolation test was present, it was updated to inject `TypeError` directly and still passes. Also paste the passing result lines for `test_load_reconciliation_rejects_invalid_payloads_safely` and `test_builder_rejects_bools_ranges_non_terminal_and_non_dict_evidence`.
  - Observed evidence:
    ```diff
    diff --git a/src/pubrun/reconcile/sidecar.py b/src/pubrun/reconcile/sidecar.py
    index 3791745..39120c3 100644
    --- a/src/pubrun/reconcile/sidecar.py
    +++ b/src/pubrun/reconcile/sidecar.py
    @@ -77,6 +77,44 @@ def _validate_optional_epoch_float(value: Any, field_name: str) -> Optional[floa
         return float(value)


    +def _normalize_evidence_key(key: Any) -> str:
    +    if isinstance(key, str):
    +        return key
    +    if isinstance(key, bool):
    +        return "true" if key else "false"
    +    if key is None:
    +        return "null"
    +    if isinstance(key, (int, float)):
    +        if isinstance(key, float) and not math.isfinite(key):
    +            return "null"
    +        try:
    +            return json.dumps(key, allow_nan=False)
    +        except (TypeError, ValueError):
    +            return str(key)
    +    return str(key)
    +
    +
    +def _normalize_evidence(value: Any) -> Any:
    +    """Normalize evidence keys and values so strict ``json.dumps`` always succeeds."""
    +    if value is None or isinstance(value, (bool, int, float, str)):
    +        return value
    +    if isinstance(value, (list, tuple)):
    +        return [_normalize_evidence(item) for item in value]
    +    if isinstance(value, dict):
    +        explicit_str_keys = {k for k in value if isinstance(k, str)}
    +        normalized: Dict[str, Any] = {}
    +        for k, v in value.items():
    +            if isinstance(k, str):
    +                normalized[k] = _normalize_evidence(v)
    +            else:
    +                str_key = _normalize_evidence_key(k)
    +                if str_key in explicit_str_keys:
    +                    continue
    +                normalized[str_key] = _normalize_evidence(v)
    +        return normalized
    +    return str(value)
    +
    +
     def _sanitize_detail(detail: Any) -> str:
         if not isinstance(detail, str):
             raise ValueError(f"observation.detail must be a string, got {type(detail).__name__}")
    @@ -200,7 +238,9 @@ def build_reconciliation_record(
             )

         detail = _sanitize_detail(observation.detail)
    -    sanitized_evidence = _sanitize_json_value(observation.evidence)
    +    sanitized_evidence = _normalize_evidence(
    +        _sanitize_json_value(observation.evidence)
    +    )
         run_id = candidate.run_id if isinstance(candidate.run_id, str) else None

         return {
    @@ -254,6 +294,12 @@ def load_reconciliation(run_dir: Path) -> Optional[Dict[str, Any]]:
         reason = data.get("reason")
         if not isinstance(reason, str) or not _REASON_TOKEN_RE.match(reason):
             return None
    +    confidence = data.get("confidence")
    +    if not isinstance(confidence, str) or confidence not in CONFIDENCE_LEVELS:
    +        return None
    +    detail = data.get("detail")
    +    if not isinstance(detail, str) or len(detail) > _DETAIL_MAX_LENGTH:
    +        return None
         return data
    ```
    `python3 -m pytest tests/test_reconcile_core.py --no-cov -v`:
    ```text
    tests/test_reconcile_core.py::TestReconciliationSchemaAndBuilder::test_builder_rejects_bools_ranges_non_terminal_and_non_dict_evidence PASSED [ 25%]
    tests/test_reconcile_core.py::TestReconciliationSchemaAndBuilder::test_builder_normalizes_non_json_evidence_values_and_mixed_keys PASSED [ 29%]
    tests/test_reconcile_core.py::TestSidecarWriteOnceAndSymlinks::test_load_reconciliation_rejects_invalid_payloads_safely PASSED [ 43%]
    tests/test_reconcile_core.py::TestSidecarWriteOnceAndSymlinks::test_load_reconciliation_rejects_missing_or_invalid_confidence_and_detail PASSED [ 47%]
    tests/test_reconcile_core.py::TestReconciliationEngineAndRegistry::test_unserializable_evidence_type_error_is_isolated_per_run PASSED [ 70%]
    tests/test_reconcile_core.py::TestReconciliationEngineAndRegistry::test_engine_refuses_sidecar_with_invalid_confidence_without_overwriting PASSED [ 77%]
    ============================== 48 passed in 2.11s ==============================
    ```
    Updated `hm25wu` E-01's `test_unserializable_evidence_type_error_is_isolated_per_run` to inject `TypeError` directly via monkeypatched `build_reconciliation_record` and `write_reconciliation` on `pubrun.reconcile.engine`.
  - Result: pass

- [x] V-02 validates E-02
  - Required evidence: pasted `git diff src/pubrun/reconcile/slurm.py`, and pasted `pytest` output for the E-02 tests showing the non-UTF-8 `sacct` line yields a terminal `failed` observation with exit code `2`, and the non-UTF-8 `squeue` line yields a non-terminal `running` observation with no `sacct` call for that job.
  - Observed evidence:
    ```diff
    diff --git a/src/pubrun/reconcile/slurm.py b/src/pubrun/reconcile/slurm.py
    index 38217a8..d0e7983 100644
    --- a/src/pubrun/reconcile/slurm.py
    +++ b/src/pubrun/reconcile/slurm.py
    @@ -748,6 +748,8 @@ class SlurmReconciliationAdapter:
                         shell=False,
                         capture_output=True,
                         text=True,
    +                    encoding="utf-8",
    +                    errors="replace",
                         timeout=self.timeout_seconds,
                         env=env,
                     )
    @@ -756,6 +758,8 @@ class SlurmReconciliationAdapter:
                 shell=False,
                 capture_output=True,
                 text=True,
    +            encoding="utf-8",
    +            errors="replace",
                 timeout=self.timeout_seconds,
                 env=env,
             )
    ```
    `python3 -m pytest tests/test_reconcile_slurm.py --no-cov -v`:
    ```text
    tests/test_reconcile_slurm.py::TestSlurmTimestampsEnvAndFailures::test_non_utf8_sacct_output_is_decoded_with_replacement PASSED [ 96%]
    tests/test_reconcile_slurm.py::TestSlurmTimestampsEnvAndFailures::test_non_utf8_squeue_output_is_decoded_with_replacement PASSED [ 98%]
    ============================== 64 passed in 0.40s ==============================
    ```
  - Result: pass

- [x] V-03 validates E-03
  - Required evidence: pasted `git diff src/pubrun/roots.py`, and pasted `pytest` output for the E-03 tests showing: (1) the `$PUBRUN_TEST_ROOT` manual register, list, and remove round trip; (2) the auto path containing a literal `$PUBRUN_TEST_ROOT` is recorded unchanged; (3) blank manual paths (including `$PUBRUN_EMPTY_ROOT` expanding to `""`) raise `ValueError` and a blank auto path returns `False` with no marker; (4) the non-UTF-8 path is refused by `register_root` in both modes and `remove_root` returns `False` while the other root stays listed (or the skip line on Windows). Also paste the passing result line for `test_register_root_markers_idempotency_and_permissions`.
  - Observed evidence:
    ```diff
    diff --git a/src/pubrun/roots.py b/src/pubrun/roots.py
    index 82f2255..6a6c75e 100644
    --- a/src/pubrun/roots.py
    +++ b/src/pubrun/roots.py
    @@ -50,6 +50,14 @@ def _path_key(canonical: str) -> str:
         return canonical


    +def _is_utf8_encodable(text: str) -> bool:
    +    try:
    +        text.encode("utf-8")
    +        return True
    +    except UnicodeEncodeError:
    +        return False
    +
    +
     def _marker_filename(canonical: str) -> str:
         digest = hashlib.sha256(_path_key(canonical).encode("utf-8")).hexdigest()[:16]
         return f"{digest}.json"
    @@ -221,7 +229,15 @@ def register_root(
         is_auto = source == "auto"

         def _do_register() -> bool:
    -        canonical = _canonical_path(root_path)
    +        raw = os.fspath(root_path)
    +        candidate_raw = _expand_path_str(raw) if source == "manual" else raw
    +        if not candidate_raw.strip():
    +            raise ValueError("Run root path is empty")
    +        canonical = _canonical_path(candidate_raw)
    +        if not _is_utf8_encodable(canonical):
    +            raise ValueError(
    +                f"Run root path cannot be encoded as UTF-8: {canonical!r}"
    +            )
             if is_auto:
                 if not _is_auto_registration_enabled(config):
                     return False
    @@ -467,6 +483,8 @@ def remove_root(
         norm_abs = os.path.normpath(os.path.abspath(expanded))

         for candidate in (canonical, norm_abs):
    +        if not _is_utf8_encodable(candidate):
    +            continue
             marker_path = reg_dir / _marker_filename(candidate)
             if _safe_unlink_marker(marker_path, reg_dir):
                 return True
    ```
    `python3 -m pytest tests/test_roots.py --no-cov -v`:
    ```text
    tests/test_roots.py::TestRootsRegistryStore::test_register_root_markers_idempotency_and_permissions PASSED [ 15%]
    tests/test_roots.py::TestRootsRegistryStore::test_register_root_manual_expands_env_and_auto_preserves_literal_dollar PASSED [ 23%]
    tests/test_roots.py::TestRootsRegistryStore::test_register_root_refuses_blank_and_empty_expanded_paths PASSED [ 30%]
    tests/test_roots.py::TestRootsRegistryStore::test_register_and_remove_root_reject_non_utf8_paths PASSED [ 38%]
    ============================== 13 passed in 3.14s ==============================
    ```
  - Result: pass

- [x] V-04 validates E-04
  - Required evidence: pasted `git diff docs/manifest.md docs/hpc.md` showing the two changes listed in E-04 items 1 and 2. Also paste the command `git diff docs/manifest.md docs/hpc.md | grep -n "^+.*[–—]"` (or against `HEAD~1` after committing) showing empty output (exit code `1`), confirming no added line contains an em or en dash.
  - Observed evidence:
    ```diff
    diff --git a/docs/hpc.md b/docs/hpc.md
    index 6494c79..e8767d4 100644
    --- a/docs/hpc.md
    +++ b/docs/hpc.md
    @@ -217,7 +217,7 @@ retroactively from recorded `environment.variables` when `SLURM_*` variables wer

     Compute-node jobs killed by an Out of Memory (OOM) event, walltime timeout, preemption, node failure, or host reboot often exit without running Python finalization hooks, leaving `.pubrun.lock` behind on shared storage. Plain `pubrun status` refuses to guess about locks created on another host, so those runs appear stuck in `running`. Run `pubrun status --reconcile` from a login or compute node to resolve unfinalized runs out of band:

    -- **Batched Slurm queries (`<= 200` IDs per call):** The built-in Slurm adapter validates job and array task IDs strictly and executes two-phase batched `squeue` then `sacct` queries capped at 200 IDs per subprocess call (`TZ=UTC`, `LC_ALL=C`, `SLURM_TIME_FORMAT=%Y-%m-%dT%H:%M:%S` for ISO 8601 timestamps, with inherited `SQUEUE_*` and `SACCT_*` environment variables removed so shell settings cannot hide jobs or change timestamps), converting timestamps to Portable Operating System Interface (POSIX) epoch floats. Active jobs confirmed in `squeue` skip `sacct`. Multi-row `sacct` records elevate step-level `OUT_OF_MEMORY` (excluding `.extern` steps) over generic `FAILED` or non-zero `COMPLETED` allocation rows and aggregate peak `MaxRSS`. When `sacct` is unavailable, returns no row, or returns no usable allocation or `batch` row (for example only `.extern` rows), terminal `squeue` states act as a medium-confidence fallback. Trailing `by <uid|username>` suffixes on `CANCELLED` states are stripped before writing evidence. If `squeue` or `sacct` is absent, exits non-zero, or times out, reconciliation degrades non-fatally with a bounded warning on Standard Error (`stderr`) and leaves unresolved runs untouched.
    +- **Batched Slurm queries (`<= 200` IDs per call):** The built-in Slurm adapter validates job and array task IDs strictly and executes two-phase batched `squeue` then `sacct` queries capped at 200 IDs per subprocess call (`TZ=UTC`, `LC_ALL=C`, `SLURM_TIME_FORMAT=%Y-%m-%dT%H:%M:%S` for ISO 8601 timestamps, with inherited `SQUEUE_*` and `SACCT_*` environment variables removed so shell settings cannot hide jobs or change timestamps), converting timestamps to Portable Operating System Interface (POSIX) epoch floats. Command output is decoded as UTF-8, and bytes that are not valid UTF-8 are replaced so one unusual job name or reason does not stop reconciliation. Active jobs confirmed in `squeue` skip `sacct`. Multi-row `sacct` records elevate step-level `OUT_OF_MEMORY` (excluding `.extern` steps) over generic `FAILED` or non-zero `COMPLETED` allocation rows and aggregate peak `MaxRSS`. When `sacct` is unavailable, returns no row, or returns no usable allocation or `batch` row (for example only `.extern` rows), terminal `squeue` states act as a medium-confidence fallback. Trailing `by <uid|username>` suffixes on `CANCELLED` states are stripped before writing evidence. If `squeue` or `sacct` is absent, exits non-zero, or times out, reconciliation degrades non-fatally with a bounded warning on Standard Error (`stderr`) and leaves unresolved runs untouched.
    diff --git a/docs/manifest.md b/docs/manifest.md
    index 9dffd2b..327a2f0 100644
    --- a/docs/manifest.md
    +++ b/docs/manifest.md
    @@ -784,7 +784,7 @@ The formal JSON Schema is at [`schemas/reconciliation.schema.json`](../schemas/r
     | `started_at_utc` | float \| null | No | Run start time as a finite POSIX epoch float, or `null` when unavailable. |
     | `ended_at_utc` | float \| null | No | Observed terminal end time as a finite POSIX epoch float, or `null` when not reliably known. |
     | `elapsed_seconds` | float \| null | No | Observed non-negative elapsed duration in seconds, or `null` when unavailable. |
    -| `evidence` | object | Yes | Adapter-specific structured evidence supporting the classification. Built-in adapters omit raw host `boot_id` UUIDs, omit User Identifier (UID)-bearing cgroup paths, and strip trailing `by <uid|username>` suffixes from Slurm `CANCELLED` states. |
    +| `evidence` | object | Yes | Adapter-specific structured evidence supporting the classification. Evidence keys are always stored as strings, and any value that JSON cannot represent is stored as its string form. Built-in adapters omit raw host `boot_id` UUIDs, omit User Identifier (UID)-bearing cgroup paths, and strip trailing `by <uid|username>` suffixes from Slurm `CANCELLED` states. |
    ```
    `git diff docs/manifest.md docs/hpc.md | grep -n "^+.*[–—]"; echo "grep_exit=$?"`:
    ```text
    grep_exit=1
    ```
  - Result: pass

- [x] V-05 validates E-05
  - Required evidence: pasted final summary line (including randomized seed) of the `python -m pytest ... --no-cov -p randomly` command in E-05 with exit code `0` and the passed and skipped counts, plus the skip list; and the pasted final line of each of `mypy`, `mypy --platform win32`, and `mypy --platform darwin` with exit code `0`.
  - Observed evidence:
    `python -m pytest tests/test_reconcile_core.py tests/test_reconcile_local.py tests/test_reconcile_slurm.py tests/test_reconcile_cli.py tests/test_roots.py tests/test_status.py tests/test_bundle_export.py --no-cov -p randomly -rs` (exit code 0; 0 skipped on Linux):
    ```text
    Using --randomly-seed=2007768280
    ============================= 327 passed in 20.64s =============================
    ```
    Three-platform `mypy` checks (each exit code 0):
    ```text
    mypy: Success: no issues found in 92 source files
    mypy --platform win32: Success: no issues found in 92 source files
    mypy --platform darwin: Success: no issues found in 92 source files
    ```
  - Result: pass

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

Execution contract (applies once a human approves):

1. **Open questions gate:** all open questions are resolved (zero open questions). This plan has no prerequisite plans.
2. **Scope fence:** the declared scope is the eight paths in `- Scope-Paths:`. If another path must be edited to complete the task correctly, make the edit and justify it with `--scope-reason` at finalization. Acknowledge any declared but unmodified path with `--scope-ack`. Stop only for a genuinely unsafe condition, such as an unresolvable concurrent-edit conflict.
3. **Honesty rule:** paste the actual command output in every `V-*` `Observed evidence:` field. Never claim that tests or type checks passed without running them. Report tests skipped on a platform as skipped.
4. **Path-scoped commits:** commit only this plan's changed files with `aw commit 7q60g8 -- <paths>`. Never use `git add -A`, never commit unrelated files, and never push.
5. **Lifecycle transition:** after every `E-*` item is `performed`, every `V-*` item is `pass`, and `aw ipd lint --phase pre-transition` passes: in a managed lane, report the completed work and evidence so the runner finalizes the transition; in a direct execution outside a managed lane, run `aw ipd finalize 7q60g8`.
