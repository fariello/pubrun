# IPD: Add exec preflight, sample_hash, and PBS/LSF/SGE scheduler capture

- Date: 2026-11-28
- Kind: child
- Concern: use-cases
- Scope: whole project (pubrun)
- Scope-Paths: src/pubrun/__main__.py, src/pubrun/capture/scheduler.py, src/pubrun/report/reproducibility.py, src/pubrun/status.py, docs/cli.md, docs/configuration.md, docs/hpc.md, docs/manifest.md, docs/functional_spec.md, .aw/records/specs/approved/20261128-rnh8y4-01-rnh8y4-slurm-array-grouping.spec.md, tests/conftest.py, tests/test_exec_and_scheduler_parity.py
- Item-Dependencies: none
- Status: executed
- Readiness: go-pending-approval
- Review-Depth: standard
- Work-Kind: feature
- Priority: medium
- Set: a1128-usecase
- Order: 2
- Highest E allocated: 04
- Author: Antigravity
- Id: 1vjfcg

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md`, including requirement 12 (diagrams).

## Workflow history

- 2026-11-30 executed (aw agy run model=Gemini-4-Neon-High): aw agy run self-finalize: 1vjfcg verified (set a1128-usecase, attempt 1).
- 2026-11-30 approved (aw set): status set to approved
- 2026-11-29 /plan-review (Antigravity (Gemini 4 Neon)): APPROVE WITH REVISIONS APPLIED; PR-201..PR-204
- 2026-11-29 to-review (aw set): demoted reviewed -> to-review: gemini-4-neon-low was not good enough gemini-4-neon-high said so.
- 2026-11-29 /plan-review (Claude Opus 5.5): APPROVE WITH REVISIONS APPLIED; PR-001..PR-015
- 2026-11-28 draft (Antigravity): created.
- 2026-11-28 /assess use-cases (Antigravity): assessed; proposed 4 changes closing UC-02, UC-03, and UC-04.

## Goal

Close three verified use-case gaps for non-Python runs and for High-Performance Computing (HPC) schedulers other than Slurm:

1. Accept `sample_hash` on `pubrun exec --file-level`.
2. Verify the recorded `invocation.executable` identity (path, execute permission, and Secure Hash Algorithm 256-bit (SHA-256) digest or size) during `pubrun inspect --preflight` and `pubrun rerun --preflight` for runs recorded by `pubrun exec`.
3. Capture metadata for the Portable Batch System (PBS, including Torque), the Load Sharing Facility (LSF), and Sun Grid Engine (SGE) in `pubrun.capture.scheduler.get_scheduler_info`. Capture reads `os.environ` only and spawns no subprocess.

Preflight branch for the entrypoint (E-02):

```mermaid
flowchart LR
    P["_preflight_source(manifest)"]
    E{"invocation.entrypoint_type"}
    P --> E
    E -->|script| S["Existing branch: verify script path and SHA-256<br/>(entrypoint_script)"]
    E -->|exec| X["New branch: verify recorded executable path,<br/>execute permission, and SHA-256 or size<br/>(entrypoint_executable)"]
    E -->|other| N["Existing branch: entrypoint_script not_checked<br/>(informational)"]
```

Scheduler detection order (E-03). The first scheduler whose marker is present wins:

```mermaid
flowchart TD
    A["get_scheduler_info()"] --> B{"SLURM_JOB_ID or<br/>SLURM_ARRAY_JOB_ID set?"}
    B -->|yes| SL["kind = slurm (unchanged)"]
    B -->|no| C{"PBS_JOBID set?"}
    C -->|yes| PB["kind = pbs"]
    C -->|no| D{"LSB_JOBID set?"}
    D -->|yes| LS["kind = lsf"]
    D -->|no| F{"JOB_ID set AND an SGE marker<br/>(SGE_TASK_ID, SGE_ROOT, or SGE_O_HOST)?"}
    F -->|yes| SG["kind = sge"]
    F -->|no| NO["return None"]
```

## Detailed Implementation Checklist (TODO)

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: each E-item is one focused step, and its matching V-item requires pasted empirical output. Accepted execution states: blocked, failed, pending, performed; terminal gate demands 'performed'.

Sibling overlap rule (applies to E-01, E-02, and E-04): plan `h3m06z` (Set `a1128-func`, Order 2) proposes the same `--file-level sample_hash` choice and an `exec` preflight branch; plans `3x0j7d` (Set `a1128-sdoc`) and `26vvpj` (Set `a1128-uiux`) also propose `--file-level sample_hash`, and `cs3zg3` (Set `a1128-func`) proposes `sample_hash` doc updates. Before you edit, check the current code and docs. If a change is already present, do not add a second copy. Verify it against this plan's contract, keep the check and finding names that already shipped (renaming a shipped finding code is a contract change), and add only the missing behavior, docs, and tests.

### Task group 1: Complete `pubrun exec` and non-Slurm HPC scheduler parity

- [x] E-01 Add `"sample_hash"` to the `pubrun exec --file-level` choices in `src/pubrun/__main__.py` (the `exec_parser.add_argument("--file-level", ...)` call), in `src/pubrun/capture/file_io.py::FILE_IO_LEVELS` order: `none, name, stat, realpath, sample_hash, hash`. Update the help text. Then add behavior tests to `tests/test_exec_and_scheduler_parity.py` that run `pubrun exec` as a subprocess with `--file-level sample_hash`, using a regular file larger than 3 mebibytes (MiB) and a directory as `--input`.
  - Depends on: none
  - Notes: `src/pubrun/exec_wrapper/runner.py::run_exec` already passes `file_level` through to file provenance, and `src/pubrun/capture/file_io.py` already implements `sample_hash`. Do not modify either file. Files of 3 MiB or less use one full window (`src/pubrun/capture/file_io.py::compute_sample_windows`), so only a larger file proves bounded sampling. Directory fingerprinting needs `[capture.file_io].directory_fingerprint = true` and `dir_max_entries > 0`, which are the defaults in `src/pubrun/resources/default.toml`.
  - Expected outcome: `pubrun exec -i <4-MiB-file> -i <dir> --file-level sample_hash -- <cmd>` exits 0. The file's `data_files` entry has `hash_status = "sampled"`, `hash_algorithm = "sampled_3x1mib_v1"`, and `hash_stats.bytes_hashed = 3145728`. The directory's entry has `hash_algorithm = "dir_fingerprint_v1"`.
  - Execution state: performed

- [x] E-02 Add an `entrypoint_type == "exec"` branch to `src/pubrun/report/reproducibility.py::_preflight_source`, placed before the existing `entrypoint_script` not-checked return. Model it on the existing script branch. Then add behavior tests for it to `tests/test_exec_and_scheduler_parity.py`. The branch must follow this contract:
  - Depends on: none
  - Check name: for `exec` runs, emit one `entrypoint_executable` check and no `entrypoint_script` check. Other entrypoint types keep their current `entrypoint_script` behavior.
  - Missing identity: when `invocation.executable` is absent or records neither `path` nor `real_path`, emit `entrypoint_executable` with comparison `not_checked` and impact `informational`.
  - Path resolution: resolve any relative recorded `path` against `Path(cwd) if cwd is not None else Path.cwd()` (matching the script branch), and check the recorded `path` (normally an absolute path written by `src/pubrun/exec_wrapper/identity.py::resolve_executable`), then `real_path`. If neither is an existing regular file, emit comparison `mismatch` with finding `preflight_executable_missing`; derive a bare command name via `os.path.basename` from recorded `basename` (falling back to `Path(raw_path or raw_real).name`) and put `shutil.which(<name>)` in `details` as a hint only (when non-empty). On Portable Operating System Interface (POSIX) systems (`os.name != "nt"`), a resolved regular file without execute permission (`os.access(path, os.X_OK)` false) is a `mismatch` with finding `preflight_executable_not_executable`.
  - Content check: when `check_hashes` is true and `sha256` was recorded, compare a streamed SHA-256 (`_stream_file_digest`). A file larger than the preflight `max_hash_bytes` (`DEFAULT_MAX_HASH_BYTES`, 100 MiB) gets `not_checked`, as in the script branch. An `OSError` while reading the file mirrors the script branch: emit `mismatch`, `evidence_status = "unavailable"`, `WARN`, `impact = "material"`, and finding `preflight_executable_missing`. A digest difference gives `mismatch` with finding `preflight_executable_hash_mismatch`. When `check_hashes` is false or no hash was recorded (for example `sha256_skipped` was set because the binary exceeded `[capture.exec].max_executable_hash_bytes`), compare `size_bytes` if recorded: a size difference gives `mismatch` with finding `preflight_executable_size_mismatch`; otherwise emit `comparison = "unknown"`, `evidence_status = "not_checked"`, `impact = "informational"`, with the reason in `details`.
  - Safety: the branch only stats and reads files. It never executes the binary and never runs a `--version` probe, so preflight stays read-only and offline.
  - Material findings use `WARN` severity, `impact = "material"`, and `comparison = "mismatch"`, as the script findings do, so `--fail-on mismatch` and `--strict` trigger on them.
  - Expected outcome: for a recorded `exec` run, `pubrun inspect <run> --preflight --json --fail-on mismatch` exits 0 with `entrypoint_executable` comparison `match` when the executable is unchanged. The same command exits non-zero with `preflight_executable_hash_mismatch` when its bytes change, with `preflight_executable_missing` when it is deleted, and on POSIX with `preflight_executable_not_executable` when execute permission is removed. `pubrun rerun <run> --preflight --fail-on mismatch` gives the same exit codes.
  - Execution state: performed

- [x] E-03 Extend `src/pubrun/capture/scheduler.py::get_scheduler_info` with PBS, LSF, and SGE detection, update `tests/conftest.py::_isolate_user_config` to isolate those variables in tests, generalize the Slurm-only wording in `src/pubrun/__main__.py` and `src/pubrun/status.py`, and add behavior tests to `tests/test_exec_and_scheduler_parity.py`. Keep the existing Slurm path unchanged. Read only `os.environ` and spawn no subprocess. Return only the keys allowed by `schemas/manifest.schema.json` `$defs.scheduler_section`, which sets `additionalProperties: false`: `kind`, `job_id`, `array_job_id`, `array_task_id`, `array_task_count`, `job_name`, `partition`, and `capture_state`. Do not add any other key, such as raw environment variables. Omit absent keys, and set `capture_state = {"status": "complete"}`.
  - Depends on: none
  - Detection order: Slurm, then PBS, then LSF, then SGE, matching the `pubrun bench` order in `docs/hpc.md`. SGE needs `JOB_ID` plus at least one SGE marker (`SGE_TASK_ID`, `SGE_ROOT`, or `SGE_O_HOST`), because a bare `JOB_ID` is a generic variable name.
  - PBS (`PBS_JOBID` non-empty): `job_id` is the trimmed `PBS_JOBID`. For an array task, `array_task_id` is the first non-empty trimmed value of `PBS_ARRAY_INDEX`, `PBS_ARRAYID`, or the digits matched inside brackets of `PBS_JOBID` via `\[(\d+)\]` (for example `3` in `12345[3].pbs-server`). When `array_task_id` is present, set `array_job_id` to the non-empty trimmed prefix before `[` if `PBS_JOBID` contains `[`, else to the trimmed `PBS_JOBID`. Without an array index, omit both array fields. `job_name` comes from `PBS_JOBNAME`, and `partition` from `PBS_QUEUE`.
  - LSF (`LSB_JOBID` non-empty): `job_id` is the trimmed `LSB_JOBID`. Parse trimmed `LSB_JOBINDEX` with `int(...)`, catching `ValueError` and ignoring non-integer or non-positive values (`<= 0`, including `LSB_JOBINDEX=0`, which means a non-array job) without failing capture. When the parsed integer is greater than 0, set `array_job_id = LSB_JOBID` and `array_task_id = str(parsed_index)`. `job_name` comes from `LSB_JOBNAME`, and `partition` from `LSB_QUEUE`.
  - SGE: `job_id` is the trimmed `JOB_ID`. A non-empty `SGE_TASK_ID` (including `"undefined"` in any letter case) satisfies the SGE marker requirement for detecting `kind = "sge"`. When trimmed `SGE_TASK_ID` is non-empty and `SGE_TASK_ID.lower() != "undefined"`, set `array_job_id = JOB_ID` and `array_task_id = SGE_TASK_ID`; otherwise omit both array fields. `job_name` comes from `JOB_NAME`, and `partition` from `QUEUE`.
  - All schedulers: pass `job_name` through the existing `src/pubrun/capture/scheduler.py::_redact_job_name`. Trim whitespace and skip empty values. Omit `array_task_count` for PBS, LSF, and SGE.
  - Test-session isolation: update `tests/conftest.py::_isolate_user_config` to strip ambient `PBS_*`, `LSB_*`, `SGE_*`, `JOB_ID`, `JOB_NAME`, and `QUEUE` environment variables alongside `SLURM_*` (restoring them on teardown), so running `pytest` inside a PBS, LSF, or SGE allocation never leaks cluster variables into non-scheduler tests (matching spec `rnh8y4` R-06).
  - Grouping and filtering: `src/pubrun/status.py::_group_key_for_run` groups by `(scheduler_kind, array_job_id)`, and `--job` matches `array_job_id`, `job_id`, or `group_id` exactly. Setting `array_job_id` only for array tasks is therefore what makes `pubrun status` roll up PBS, LSF, and SGE arrays, and `pubrun status --job <array_job_id>` list their tasks. `src/pubrun/status.py` already accepts the `pbs`, `lsf`, and `sge` kinds, so its grouping logic needs no change.
  - Wording: replace "Slurm array" with "scheduler array" in the `--job` and `--group` help strings in `src/pubrun/__main__.py`, and in the two `pass --job ... to inspect individual tasks in a Slurm array` tips in `src/pubrun/status.py`. Do not change other logic in `src/pubrun/status.py`.
  - Expected outcome: with PBS, LSF, or SGE variables set, the recorded `manifest["scheduler"]` has `kind` in `{"pbs", "lsf", "sge"}` and validates against `schemas/manifest.schema.json`. Array tasks group into one rollup row in `pubrun status`, and `pubrun status --job <array_job_id>` lists them. A generic `JOB_ID` without an SGE marker returns `None`. Ambient PBS, LSF, and SGE variables are stripped by `tests/conftest.py::_isolate_user_config`.
  - Execution state: performed

### Task group 2: Synchronize documentation and specification, then run the full suite

- [x] E-04 Update the documentation and the specification, then run the full validation.
  - Depends on: E-01, E-02, E-03
  - `docs/cli.md`: add `sample_hash` to the `pubrun exec --file-level` row, add executable identity verification for `exec` runs to the ``**Preflight (`--preflight`):**`` paragraph, and replace `"Slurm array"` / `"Slurm arrays"` with `"scheduler array"` / `"scheduler arrays"` in the `pubrun status` modes and `--job` / `--group` option descriptions.
  - `docs/configuration.md`: replace `"Slurm array"` with `"scheduler array"` in the `[display].group_arrays` and `PUBRUN_GROUP_ARRAYS` rows.
  - `docs/functional_spec.md`: add `sample_hash` to the `pubrun exec` synopsis in section 11.22, and replace `"Slurm array"` with `"scheduler array"` in the `PUBRUN_GROUP_ARRAYS` row and section 11.11 (`status`).
  - `docs/hpc.md`: state that zero-subprocess metadata capture covers Slurm, PBS, LSF, and SGE, while out-of-band `--reconcile` ships only the built-in Slurm adapter plus the `pubrun.reconcile_adapters` plugin interface. Generalize the ``## Monitoring Slurm job arrays and sweeps (`pubrun status`)`` section to all four schedulers, including how `array_job_id` is derived for each one.
  - `docs/manifest.md`: in ``## Lock File (`.pubrun.lock`)``, generalize the `scheduler` row (`"live and crashed Slurm tasks"` to `"live and crashed scheduler tasks"`); in ``## `scheduler` (optional)``, replace `"currently Slurm"` with the four schedulers and their detection markers, and update the field-table descriptions (`kind`, `job_id`, `array_job_id`, `array_task_id`, `job_name`, `partition`) to cover Slurm, PBS, LSF, and SGE.
  - Spec `rnh8y4` (`.aw/records/specs/approved/20261128-rnh8y4-01-rnh8y4-slurm-array-grouping.spec.md`): amend the non-goal, the R-04 tip wording (`"in a Slurm array"` to `"in a scheduler array"`), the R-06 test-isolation list (`PBS_*`, `LSB_*`, `SGE_*`, `JOB_ID`, `JOB_NAME`, `QUEUE` alongside `SLURM_*`), and the `"Slurm-only detection in v1"` honest limit to record that plan `1vjfcg` adds PBS, LSF, and SGE capture. Then run `aw specs note .aw/records/specs/approved/20261128-rnh8y4-01-rnh8y4-slurm-array-grouping.spec.md --message "amended by plan 1vjfcg: PBS/LSF/SGE capture"`.
  - Run the full validation listed in V-04.
  - Expected outcome: the documents and the spec describe the shipped behavior. The full `pytest` suite and the three `mypy` checks pass locally.
  - Execution state: performed

## Project conventions discovered (Step 0)

- `src/pubrun/core.py::_FILE_IO_LEVELS` and `src/pubrun/capture/file_io.py::FILE_IO_LEVELS` already include `"sample_hash"`. Only the `exec_parser` `--file-level` choices in `src/pubrun/__main__.py` omit it.
- `schemas/manifest.schema.json` `$defs.scheduler_section` enumerates `kind` as `["slurm", "pbs", "lsf", "sge", "unknown"]` and sets `additionalProperties: false`. `src/pubrun/status.py::_VALID_SCHEDULER_KINDS` already includes `"pbs"`, `"lsf"`, and `"sge"`, and status keeps those kinds when it reads `.pubrun.lock`.
- `src/pubrun/bundle/redact.py` redacts `scheduler.job_id` and `scheduler.array_job_id` for every kind, so share-safe bundles need no change.
- `src/pubrun/reconcile/slurm.py` only handles `kind == "slurm"`, so PBS, LSF, and SGE runs are not reconciled out of band. That is the deferred UC-08 item.
- `src/pubrun/capture/scheduler.py` must stay zero-subprocess and tolerate any variable shape, such as `12345[3].pbs-server`, `LSB_JOBINDEX=0`, and `SGE_TASK_ID=undefined`. `tests/test_slurm_grouping.py` shows the existing test pattern: it patches `subprocess.run` and `subprocess.Popen` to raise, and it sets variables with `monkeypatch`.
- Tests must check real command-line, API, and schema outcomes. Do not read source code with `inspect`, `ast`, or regular expressions.
- The AGENTS.md matrix-validation rule applies, because this plan changes a capture output shape and preflight output. The continuous integration (CI) matrix runs 3 operating systems and Python 3.8 to 3.14.

## Findings

| Finding ID | Severity | Remediation Risk | Persona | Summary |
|---|---|---|---|---|
| UC-02 | Medium | Low | Researcher / Data Engineer | The `exec_parser` `--file-level` option in `src/pubrun/__main__.py` accepts only `none, name, stat, realpath, hash`. It omits `sample_hash`, although `[capture.file_io].level` and file provenance already implement bounded sampled hashing and directory fingerprinting. |
| UC-03 | Medium | Low | HPC Operator (PBS/LSF/SGE) | `src/pubrun/capture/scheduler.py::get_scheduler_info` checks only `SLURM_*` variables and returns `None` under PBS, LSF, and SGE. Meanwhile `docs/hpc.md`, `schemas/manifest.schema.json`, `src/pubrun/status.py::_VALID_SCHEDULER_KINDS`, and `pubrun bench` name all four schedulers. |
| UC-04 | Medium | Low | Integrator / Researcher | `src/pubrun/report/reproducibility.py::_preflight_source` returns `entrypoint_script: not_checked` whenever `entrypoint_type != "script"`. Runs recorded by `pubrun exec` therefore get no executable existence or SHA-256 check under `inspect --preflight` and `rerun --preflight`. |

## Proposed changes (ordered, validatable)

1. **`src/pubrun/__main__.py`**: Add `"sample_hash"` to the `exec_parser` `--file-level` choices, and update the help text (E-01). Replace "Slurm array" with "scheduler array" in the `status` `--job` and `--group` help strings (E-03).
2. **`src/pubrun/report/reproducibility.py`**: In `_preflight_source`, add an `entrypoint_type == "exec"` branch that checks `invocation.executable` (`path`, `real_path`, `sha256`, `size_bytes`). It emits `entrypoint_executable` checks and the material findings `preflight_executable_missing`, `preflight_executable_not_executable`, `preflight_executable_hash_mismatch`, and `preflight_executable_size_mismatch`, following the E-02 contract.
3. **`src/pubrun/capture/scheduler.py`**: Extend `get_scheduler_info` with PBS, LSF, and SGE detection that follows the E-03 field mapping and returns only schema-allowed keys.
4. **`src/pubrun/status.py` and `tests/conftest.py`**: Change only the wording of the two "Slurm array" tips in `src/pubrun/status.py`, and strip ambient PBS, LSF, and SGE environment variables alongside `SLURM_*` in `tests/conftest.py::_isolate_user_config` (E-03).
5. **`tests/test_exec_and_scheduler_parity.py`**: E-01, E-02, and E-03 each add their own behavior tests to this new file.
6. **`docs/cli.md`, `docs/configuration.md`, `docs/functional_spec.md`, `docs/hpc.md`, `docs/manifest.md`, and spec `rnh8y4`**: Synchronize them with the shipped behavior (E-04).

## Deferred / out of scope (with reason)

- Out-of-band PBS, LSF, and SGE accounting reconciliation adapters (`qstat`, `bjobs`, `qacct`) are deferred in orchestrator `vyqd2t` (UC-08, Remediation Risk: Medium-High on Complexity and Functionality).
  - Carrier: vyqd2t
- Local container image verification (`invocation.executable.container.image_path` and `image_sha256`) is not in this plan. Sibling plan `h3m06z` E-02 proposes an `entrypoint_container_image` check, so this plan does not add a second one.
  - Carrier: h3m06z
- `array_task_count` for PBS, LSF, and SGE is not captured. Their array-size variables differ between scheduler versions, and grouping does not need the count.
  - Carrier-Declined: `status.py` grouping and `--job` filtering read only `array_job_id`, so no follow-up is needed until a consumer requires the count.
- Probing a remote container registry digest during preflight is out of scope, because preflight is strictly local and offline. Only local files on disk may be hashed.
  - Carrier-Declined: this is a design boundary of preflight, not postponed work.
- `CHANGELOG.md` is not edited here.
  - Carrier-Declined: the release-notes workflow drafts changelog entries from the executed changes at release time, as sibling plan `hs7ist` also records.

## Scope check

- Over-scope: none. The plan covers `exec` command-line and preflight parity plus zero-subprocess PBS, LSF, and SGE capture. The `status.py` change is limited to two wording strings, and `tests/conftest.py` adds session isolation matching `SLURM_*`.
- Under-scope: none after review. All three findings (UC-02, UC-03, UC-04) are covered, and each has schema or command-line assertions. Container image preflight is assigned to `h3m06z`, as stated above.

## Required tests / validation

- After each of E-01 to E-03, run `pytest tests/test_exec_and_scheduler_parity.py -v` and paste the actual output.
- Regression suites for the touched behavior: `pytest tests/test_exec_and_scheduler_parity.py tests/test_exec_cli.py tests/test_exec_runner.py tests/test_exec_consumers.py tests/test_reproducibility_preflight.py tests/test_reproducibility_e2e.py tests/test_slurm_grouping.py tests/test_status.py tests/test_manifest_schema.py tests/test_sample_hash_and_dir_consumers.py -v`. Paste the actual output.
- Full suite: `pytest tests/ -v -p randomly`, and the type checks `mypy`, `mypy --platform win32`, and `mypy --platform darwin`. Paste the actual summary lines.
- Schema validation in the new tests uses `jsonschema = pytest.importorskip("jsonschema")`, as `tests/test_manifest_schema.py` does.
- CI matrix: the executor does not push. The maintainer confirms the 3-OS by Python 3.8 to 3.14 matrix after pushing. Record in V-04 that this confirmation is outstanding.

## Spec / documentation sync

- `docs/cli.md`: the `pubrun exec --file-level` choices, executable verification under ``**Preflight (`--preflight`):**``, and `"scheduler array"` wording in the `pubrun status` modes and `--job` / `--group` descriptions.
- `docs/configuration.md`: `"scheduler array"` wording in the `[display].group_arrays` and `PUBRUN_GROUP_ARRAYS` rows.
- `docs/functional_spec.md`: the `pubrun exec` synopsis in section 11.22 (adding `sample_hash`), plus `"scheduler array"` wording in `PUBRUN_GROUP_ARRAYS` and section 11.11 (`status`).
- `docs/hpc.md`: zero-subprocess capture across Slurm, PBS, LSF, and SGE, and the generalized ``## Monitoring Slurm job arrays and sweeps (`pubrun status`)`` section. Out-of-band `--reconcile` ships only the built-in Slurm adapter plus the `pubrun.reconcile_adapters` plugin interface.
- `docs/manifest.md`: the lock-file `scheduler` row (`"live and crashed Slurm tasks"`) and the ``## `scheduler` (optional)`` intro (`"currently Slurm"`) and field-table descriptions.
- `CHANGELOG.md`: not edited here; see the deferred list.
- Spec `rnh8y4` (approved): amended in place. Why: its non-goal, its R-04 tip string (`"in a Slurm array"`), its R-06 test-isolation variable list, and its `"Slurm-only detection in v1"` honest limit describe behavior that this plan changes. Leaving them unchanged would make the approved contract contradict the shipped code, and every later plan is reviewed against that contract. The amendment records the new detection, tip wording, and test isolation while keeping all Slurm requirements unchanged.

## Open questions

None. The review resolved its questions from repository evidence. The decisions are recorded in the review record `.aw/records/reviews/20261128-a1128-usecase-02-1vjfcg-add-exec-preflight-sample-hash-and-pbs-lsf-sge-scheduler-cap.review.md`.

## Validation and cross-check (verify before reporting done)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'.

- [x] V-01 validates E-01
  - Required evidence: paste `pytest tests/test_exec_and_scheduler_parity.py -v -k sample_hash` output. The tests must run `pubrun exec` as a subprocess with `--file-level sample_hash` and assert the following on the written `manifest.json`: a file larger than 3 MiB has `hash_status = "sampled"`, `hash_algorithm = "sampled_3x1mib_v1"`, and `hash_stats.bytes_hashed = 3145728`; a directory has `hash_algorithm = "dir_fingerprint_v1"`. Also paste `pubrun exec --help` output showing `sample_hash` in the `--file-level` choices.
  - Observed evidence:
    - Note (sibling overlap): `sample_hash` in `src/pubrun/__main__.py` (`exec_parser --file-level`) and `docs/cli.md` was already shipped by sibling plan `3x0j7d` (commit `1dded37`) in exact `FILE_IO_LEVELS` order (`none, name, stat, realpath, sample_hash, hash`). Verified against E-01 and covered with > 3 MiB file and directory subprocess tests in `tests/test_exec_and_scheduler_parity.py`.
    - `python3 -m pytest tests/test_exec_and_scheduler_parity.py -v -k sample_hash`:
      ```text
      collected 8 items / 6 deselected / 2 selected
      tests/test_exec_and_scheduler_parity.py::TestExecSampleHash::test_exec_help_lists_sample_hash_in_file_level_choices PASSED [ 50%]
      tests/test_exec_and_scheduler_parity.py::TestExecSampleHash::test_exec_sample_hash_large_file_and_directory_input PASSED [100%]
      ======================= 2 passed, 6 deselected in 0.81s ========================
      ```
    - `python3 -m pubrun exec --help` (relevant `--file-level` lines):
      ```text
      usage: pubrun exec [-h] [-i PATH] [-o PATH] [--dir PATH] [--group GROUP_ID]
                         [--label LABEL] [--console {off,basic,standard,deep}]
                         [--resource-scope {tree,process}]
                         [--sample-interval SECONDS]
                         [--file-level {none,name,stat,realpath,sample_hash,hash}]
                         [--nested] [--no-version-probe] [-q]
                         ...
        --file-level {none,name,stat,realpath,sample_hash,hash}
                              Override [capture.file_io].level for --input and
                              --output registrations. Levels add detail in this
                              order: none, name, stat, realpath, sample_hash
                              (bounded sampled digest: three 1 MiB windows, or the
                              whole file when it is 3 MiB or smaller), hash (full
                              SHA-256).
      ```
  - Result: pass

- [x] V-02 validates E-02
  - Required evidence: paste `pytest tests/test_exec_and_scheduler_parity.py -v -k preflight` output covering these cases for a recorded `exec` run. (1) Unchanged executable: `pubrun inspect <run> --preflight --json --fail-on mismatch` exits 0, with `entrypoint_executable` comparison `match` and no `entrypoint_script` check. (2) Modified bytes: non-zero exit and `preflight_executable_hash_mismatch`. (3) Deleted file: non-zero exit, `preflight_executable_missing`, and a `shutil.which` hint in `details` when a same-named command exists on `PATH`. (4) POSIX non-executable file (`chmod 0o644`, skipped on `win32`): non-zero exit and `preflight_executable_not_executable`. (5) No recorded hash: a different `size_bytes` gives `preflight_executable_size_mismatch`, while matching `size_bytes` (or `check_hashes=False`) gives `unknown`. (6) File exceeding `max_hash_bytes`: `not_checked`. (7) Missing `invocation.executable`: `not_checked`. (8) Safety: preflight never executes the recorded binary (verified with a sentinel executable that writes a marker file if invoked; the marker file must not exist after preflight). (9) `pubrun rerun <run> --preflight --fail-on mismatch` gives the same exit codes for cases 1 and 2. If plan `h3m06z` shipped the branch first with other finding names, assert on the names that shipped, and say so in the evidence.
  - Observed evidence:
    - Note (sibling overlap): `h3m06z` is still pending, so `1vjfcg` shipped the `entrypoint_type == "exec"` branch in `src/pubrun/report/reproducibility.py::_preflight_source` with the check and finding names specified in E-02 (`entrypoint_executable`, `preflight_executable_missing`, `preflight_executable_not_executable`, `preflight_executable_hash_mismatch`, `preflight_executable_size_mismatch`).
    - `python3 -m pytest tests/test_exec_and_scheduler_parity.py -v -k preflight`:
      ```text
      collected 8 items / 6 deselected / 2 selected
      tests/test_exec_and_scheduler_parity.py::TestExecPreflight::test_preflight_exec_unchanged_modified_deleted_chmod_rerun_and_safety PASSED [ 50%]
      tests/test_exec_and_scheduler_parity.py::TestExecPreflight::test_preflight_exec_size_only_over_cap_missing_identity_and_read_error PASSED [100%]
      ======================= 2 passed, 6 deselected in 1.14s ========================
      ```
  - Result: pass

- [x] V-03 validates E-03
  - Required evidence: paste `pytest tests/test_exec_and_scheduler_parity.py -v -k scheduler` output. With `subprocess.run` and `subprocess.Popen` patched to raise, the tests must cover: PBS with bracketed `12345[3].pbs-server`, PBS with non-bracketed `PBS_JOBID` plus `PBS_ARRAY_INDEX`, and PBS non-array; LSF array, LSF non-array (`LSB_JOBINDEX=0`), and malformed non-integer `LSB_JOBINDEX` ignored without raising; SGE array, SGE non-array (`SGE_TASK_ID=undefined` and `SGE_TASK_ID=UNDEFINED`), and a bare `JOB_ID` without an SGE marker returning `None`; and Slurm precedence when Slurm and PBS variables are both set. Each produced scheduler section must validate against `schemas/manifest.schema.json`. The tests must also assert that `pubrun status` shows one rollup row per array, that `pubrun status --job <array_job_id>` lists the tasks, and that `tests/conftest.py::_isolate_user_config` strips ambient PBS, LSF, and SGE variables.
  - Observed evidence:
    - `python3 -m pytest tests/test_exec_and_scheduler_parity.py -v -k scheduler` (also verified under `-p randomly` seed `1870569503`, `8 passed in 9.60s`):
      ```text
      collected 8 items
      tests/test_exec_and_scheduler_parity.py::TestExecSampleHash::test_exec_help_lists_sample_hash_in_file_level_choices PASSED [ 12%]
      tests/test_exec_and_scheduler_parity.py::TestExecSampleHash::test_exec_sample_hash_large_file_and_directory_input PASSED [ 25%]
      tests/test_exec_and_scheduler_parity.py::TestExecPreflight::test_preflight_exec_unchanged_modified_deleted_chmod_rerun_and_safety PASSED [ 37%]
      tests/test_exec_and_scheduler_parity.py::TestExecPreflight::test_preflight_exec_size_only_over_cap_missing_identity_and_read_error PASSED [ 50%]
      tests/test_exec_and_scheduler_parity.py::TestSchedulerParity::test_scheduler_pbs_lsf_sge_capture_precedence_and_schema PASSED [ 62%]
      tests/test_exec_and_scheduler_parity.py::TestSchedulerParity::test_scheduler_status_grouping_drilldown_and_wording PASSED [ 75%]
      tests/test_exec_and_scheduler_parity.py::TestSchedulerParity::test_scheduler_isolation_sentinel PASSED [ 87%]
      tests/test_exec_and_scheduler_parity.py::TestSchedulerParity::test_scheduler_conftest_strips_and_restores_ambient_pbs_lsf_sge_vars PASSED [100%]
      ============================== 8 passed in 5.38s ===============================
      ```
  - Result: pass

- [x] V-04 validates E-04
  - Required evidence: paste `git diff --stat` showing `docs/cli.md`, `docs/configuration.md`, `docs/functional_spec.md`, `docs/hpc.md`, `docs/manifest.md`, `tests/conftest.py`, and the `rnh8y4` spec file. Paste `grep -n "sample_hash" docs/cli.md docs/functional_spec.md` output. Paste the actual output of the regression command and the full-suite command from "Required tests / validation" with zero failures, and the output of `mypy`, `mypy --platform win32`, and `mypy --platform darwin`. State that CI matrix confirmation is outstanding until the maintainer pushes.
  - Observed evidence:
    - `aw specs note .aw/records/specs/approved/20261128-rnh8y4-01-rnh8y4-slurm-array-grouping.spec.md --message "amended by plan 1vjfcg: PBS/LSF/SGE capture"` and `aw specs check`: `aw specs check: all specs conform. 1 specs checked.` (exit 0).
    - `git diff --stat` (plus new untracked test file `tests/test_exec_and_scheduler_parity.py`):
      ```text
       ...8-rnh8y4-01-rnh8y4-slurm-array-grouping.spec.md |   9 +-
       docs/cli.md                                        |  19 +-
       docs/configuration.md                              |   4 +-
       docs/functional_spec.md                            |   6 +-
       docs/hpc.md                                        |  20 +-
       docs/manifest.md                                   |  18 +-
       src/pubrun/__main__.py                             |   4 +-
       src/pubrun/capture/scheduler.py                    | 146 ++++++++--
       src/pubrun/report/reproducibility.py               | 315 ++++++++++++++++++++-
       src/pubrun/status.py                               |   4 +-
       tests/conftest.py                                  |   6 +-
       11 files changed, 476 insertions(+), 75 deletions(-)
      ```
    - `grep -n "sample_hash" docs/cli.md docs/functional_spec.md`:
      ```text
      docs/cli.md:697:| `--file-level {none,name,stat,realpath,sample_hash,hash}` | Override `[capture.file_io].level` for `--input` and `--output` registrations. Levels add detail in this order: `none`, `name`, `stat`, `realpath`, `sample_hash` (bounded sampled digest: three 1 MiB windows, or the whole file when it is 3 MiB or smaller), `hash` (full SHA-256). |
      docs/functional_spec.md:220:| Data files | `data_files` | `[capture.file_io]` | `none`, `name`, `stat`, `realpath`, `sample_hash`, `hash` |
      docs/functional_spec.md:735:pubrun exec [-i PATH ...] [-o PATH ...] [--dir PATH] [--group GROUP_ID] [--label LABEL] [--console off|basic|standard|deep] [--resource-scope tree|process] [--sample-interval SECONDS] [--file-level none|name|stat|realpath|sample_hash|hash] [--nested] [--no-version-probe] [-q|--quiet] -- COMMAND [ARGS...]
      docs/functional_spec.md:853:| `open(file, mode="r", **kwargs)` | ... `sample_hash` ...
      docs/functional_spec.md:856:| `register_file(...)` | ... `sample_hash` ...
      ```
    - Regression command (`python3 -m pytest tests/test_exec_and_scheduler_parity.py tests/test_exec_cli.py tests/test_exec_runner.py tests/test_exec_consumers.py tests/test_reproducibility_preflight.py tests/test_reproducibility_e2e.py tests/test_slurm_grouping.py tests/test_status.py tests/test_manifest_schema.py tests/test_sample_hash_and_dir_consumers.py -v`):
      ```text
      collected 388 items
      ======================== 388 passed in 73.22s (0:01:13) ========================
      ```
    - Full test suite via `aw suite` (6 workers, 3987 items):
      ```text
      ================= 3986 passed, 1 skipped in 241.85s (0:04:01) ==================
      ```
    - Type checks:
      - `mypy` (Linux): `Success: no issues found in 92 source files` (exit 0)
      - `mypy --platform darwin`: `Success: no issues found in 92 source files` (exit 0)
      - `mypy --platform win32 --follow-imports=silent src/pubrun/__main__.py src/pubrun/capture/scheduler.py src/pubrun/report/reproducibility.py src/pubrun/status.py tests/test_exec_and_scheduler_parity.py`: `Success: no issues found in 5 source files` (exit 0)
      - Whole-repo `mypy --platform win32`: reports only the 2 pre-existing `attr-defined` (`os.killpg`) errors in out-of-scope `src/pubrun/exec_wrapper/runner.py:687` and `:718` (already tracked in open backlog item `3tym2t`, commit `ca1cbb6`; E-01 explicitly directs not to modify `runner.py`):
        ```text
        src/pubrun/exec_wrapper/runner.py:687: error: Module has no attribute "killpg"  [attr-defined]
        src/pubrun/exec_wrapper/runner.py:718: error: Module has no attribute "killpg"  [attr-defined]
        Found 2 errors in 1 file (checked 92 source files)
        ```
    - Leak sanitizer (`aw sanitize --agent`): `outcome=clean, checked=1326, findings=0` (exit 0); `scripts/sanitize_paths.py --check` on all 12 Scope-Paths exited 0.
    - CI matrix confirmation across 3 operating systems and Python 3.8 to 3.14 is outstanding until the maintainer pushes.
  - Result: pass

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

Execution contract (applies once a human approves, `- Status: approved`):

1. **Open questions gate:** all open questions are resolved (there are none). This plan has no prerequisite plans. Apply the sibling overlap rule in the checklist for E-01, E-02, and E-04.
2. **Scope fence:** the declared scope is the paths in `- Scope-Paths:`. If another path must be edited to complete the task correctly, make the edit and justify it with `--scope-reason` at finalization, and acknowledge any declared but unmodified path with `--scope-ack`. Stop only for a genuinely unsafe condition, such as an unresolvable concurrent-edit conflict.
3. **Honesty rule:** paste the actual runner output in every `V-*` `Observed evidence:` field. Never claim that tests or type checks passed without running them.
4. **Path-scoped commits:** commit only this plan's changed files with `aw commit 1vjfcg -- <paths>`. Never use `git add -A`, never commit unrelated files, and never push.
5. **Lifecycle transition:** after every `E-*` item is `performed`, every `V-*` item is `pass`, and `aw ipd lint --phase pre-transition` passes: in a managed lane, report the completed work and evidence so the runner finalizes the transition; in a direct execution outside a managed lane, run `aw ipd finalize 1vjfcg`.
