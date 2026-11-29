# IPD: Move misplaced .pubrun.lock JSON example back under Lock File and add scheduler example in docs/manifest.md

- Date: 2026-11-28
- Kind: child
- Concern: Backlog item `vyj8ag` reports that commit `9eaeb824` inserted the ``## `scheduler` (optional)`` section in `docs/manifest.md` between the field table of ``## Lock File (`.pubrun.lock`)`` and its `**Example:**` JavaScript Object Notation (JSON) block (`pid`, `started_at_utc`, `script`, `run_id`, `hostname`, `git_commit`, `cwd`, `argv`, `sys_argv`, `import_mode`, and `import_selected_by`). As a result, ``## Lock File (`.pubrun.lock`)`` has no JSON example, and ``## `scheduler` (optional)`` displays a `.pubrun.lock` payload instead of a `scheduler` manifest object.
- Scope: Move the misplaced `.pubrun.lock` `**Example:**` JSON block from ``## `scheduler` (optional)`` back under ``## Lock File (`.pubrun.lock`)`` in `docs/manifest.md`, and add a dedicated, schema-valid `scheduler` `**Example:**` JSON block under ``## `scheduler` (optional)`` that matches `src/pubrun/capture/scheduler.py::get_scheduler_info` and `$defs.scheduler_section` in `schemas/manifest.schema.json`.
- Scope-Paths: docs/manifest.md
- Item-Dependencies: none
- Status: executed
- Readiness: go-pending-approval
- Review-Depth: simple
- Short-Description: Restore the misplaced .pubrun.lock JSON example under ## Lock File (.pubrun.lock) and add a schema-valid scheduler JSON example under ## scheduler (optional) in docs/manifest.md
- Work-Kind: bug
- Priority: low
- From-Backlog: vyj8ag
- Blocks-Release: next
- Set: vyj8ag
- Order: 1
- Highest E allocated: 01
- Author: Antigravity
- Id: 4lqi6v

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md` (`.agents/workflows/technical-writing/technical-writing.md` in a legacy-layout install), including requirement 12 (diagrams).

## Workflow history

- 2026-11-29 executed (aw agy run model=Gemini-4-Neon-High): aw agy run self-finalize: 4lqi6v verified (set vyj8ag, attempt 1).
- 2026-11-29 approved (aw set): status set to approved
- 2026-11-29 /plan-review (Antigravity): APPROVE; no findings
- 2026-11-29 to-review (aw set): Authored review-ready IPD graduating backlog item vyj8ag
- 2026-11-29 draft (Antigravity): created.

## Goal

Restore the misplaced `.pubrun.lock` JSON example to the end of ``## Lock File (`.pubrun.lock`)`` in `docs/manifest.md`, and add a dedicated schema-valid JSON example to the end of ``## `scheduler` (optional)``. After this change, each section illustrates the exact object defined by its field table.

## Detailed Implementation Checklist (TODO)

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: write for a modest executor that cannot hold much in its head. Each E-item is one step (one concern, about one file, executable in one focused pass) and its V-item names each unit it covers with its own check; a plan stays at about 5 E-items and 8 work Scope-Paths, else split it into more child plans (guidance, `IPD-Z603`). Accepted execution states: blocked, failed, pending, performed; terminal gate demands 'performed'.

### Task group 1: Restore the `.pubrun.lock` example and add the `scheduler` example in `docs/manifest.md`

- [x] E-01 Update `docs/manifest.md` so ``## Lock File (`.pubrun.lock`)`` and ``## `scheduler` (optional)`` each end with their matching `**Example:**` JSON block:
  - Move the existing `**Example:**` JSON block (`pid`, `started_at_utc`, `script`, `run_id`, `hostname`, `git_commit`, `cwd`, `argv`, `sys_argv`, `import_mode`, and `import_selected_by`) verbatim from the bottom of ``## `scheduler` (optional)`` to the bottom of ``## Lock File (`.pubrun.lock`)``. Place it after the `cgroup_oom_group_kill_start` table row and before the `---` horizontal rule preceding ``## `scheduler` (optional)``.
  - Add a dedicated `**Example:**` JSON block at the bottom of ``## `scheduler` (optional)``, after the `capture_state` table row and before the `---` horizontal rule preceding ``## Reconciliation Sidecar (`reconciliation.json`)``. Use this Slurm array task object, which conforms to `$defs.scheduler_section` in `schemas/manifest.schema.json` and matches `src/pubrun/capture/scheduler.py::get_scheduler_info`:
    ```json
    {
      "kind": "slurm",
      "job_id": "2352979_42",
      "array_job_id": "2352979",
      "array_task_id": "42",
      "array_task_count": 500,
      "job_name": "train-sweep",
      "partition": "gpu",
      "capture_state": {"status": "complete"}
    }
    ```
  - Keep all existing headings, field table rows, horizontal rules, and surrounding sections in `docs/manifest.md` unchanged. Do not introduce em dashes or en dashes into user-facing prose.
  - Run all commands in `## Required tests / validation`.
  - Depends on: none
  - Expected outcome: In `docs/manifest.md`, ``## Lock File (`.pubrun.lock`)`` contains the 11-key `.pubrun.lock` JSON example, ``## `scheduler` (optional)`` contains the dedicated 8-key `scheduler` JSON example conforming to `$defs.scheduler_section` in `schemas/manifest.schema.json`, and all commands in `## Required tests / validation` exit `0`.
  - Execution state: performed

## Project conventions discovered (Step 0)

- `docs/manifest.md` formats section examples as `**Example:**` immediately followed by a fenced `json` code block (matching ``## `signals` ``).
- Commit `9eaeb824` appended the `scheduler` and `group_id` rows to ``## Lock File (`.pubrun.lock`)`` and inserted `---` plus ``## `scheduler` (optional)`` directly above the pre-existing `**Example:**` block belonging to ``## Lock File (`.pubrun.lock`)``. That insertion orphaned the `.pubrun.lock` example under ``## `scheduler` (optional)``.
- `src/pubrun/tracker.py::Run._write_lock_file` writes the 11 base keys shown in the moved `.pubrun.lock` example (`pid`, `started_at_utc`, `script`, `run_id`, `hostname`, `git_commit`, `cwd`, `argv`, `sys_argv`, `import_mode`, and `import_selected_by`) on every run, plus optional fields (`module_name`, `inline_code`, `scheduler`, `group_id`, `parent_run_id`, and Linux identity fields) when present.
- `src/pubrun/capture/scheduler.py::get_scheduler_info` emits the 8 keys shown in the new `scheduler` example (`kind`, `job_id`, `array_job_id`, `array_task_id`, `array_task_count`, `job_name`, `partition`, and `capture_state`). `schemas/manifest.schema.json` (`$defs.scheduler_section`) enforces `additionalProperties: false` with `required: ["kind", "capture_state"]` and `array_task_count` minimum `0`.
- `tests/test_manifest_schema.py::test_scheduler_and_group_id_conform_to_schema` and `tests/test_slurm_grouping.py` verify `scheduler` schema validation and Slurm capture behavior.
- No other file in `docs/` or `tests/` links to `#lock-file-pubrunlock` or `#scheduler-optional`.

## Findings

| ID | Concerns | Severity | Remediation Risk | Persona | Summary |
|---|---|---|---|---|---|
| `DOC-01` | documentation-accuracy | Low | Low (`docs`) | Maintainer | In `docs/manifest.md`, commit `9eaeb824` inserted ``## `scheduler` (optional)`` between the ``## Lock File (`.pubrun.lock`)`` field table and its `**Example:**` JSON block. That left ``## Lock File (`.pubrun.lock`)`` without an example and placed a `.pubrun.lock` payload under ``## `scheduler` (optional)``. |

## Proposed changes (ordered, validatable)

1. `E-01` (`docs/manifest.md`): Move the misplaced 11-key `.pubrun.lock` `**Example:**` JSON block back to the end of ``## Lock File (`.pubrun.lock`)``, add the dedicated 8-key schema-valid `scheduler` `**Example:**` JSON block to the end of ``## `scheduler` (optional)``, and run all commands in `## Required tests / validation`.

## Deferred / out of scope (with reason)

None of backlog item `vyj8ag`'s requirements are deferred. Relocating the ``## `scheduler` (optional)`` section itself into the top-level manifest sections (above `## Common Objects`) is out of scope, and modifying `src/pubrun/` or `schemas/manifest.schema.json` is out of scope. Backlog item `vyj8ag` scopes strictly to moving the misplaced `.pubrun.lock` example back under ``## Lock File (`.pubrun.lock`)`` and adding a dedicated `scheduler` example (or removing the misplaced example) in `docs/manifest.md`.

## Scope check

- Over-scope: none. Only `docs/manifest.md` is modified, and only the `**Example:**` JSON blocks for ``## Lock File (`.pubrun.lock`)`` and ``## `scheduler` (optional)`` change.
- Under-scope: none. Both requirements of backlog item `vyj8ag` (restoring the `.pubrun.lock` example under ``## Lock File (`.pubrun.lock`)`` and providing a dedicated, schema-valid `scheduler` example under ``## `scheduler` (optional)``) are implemented and verified.

## Required tests / validation

1. Verify section placement, JSON syntax, exact `.pubrun.lock` example keys, and `$defs.scheduler_section` schema conformance in `docs/manifest.md`:
   ```sh
   python3 -c '
   import json, re, jsonschema
   from pathlib import Path

   text = Path("docs/manifest.md").read_text(encoding="utf-8")
   schema = json.loads(Path("schemas/manifest.schema.json").read_text(encoding="utf-8"))

   def extract_section_json(heading: str) -> dict:
       m = re.search(rf"^{re.escape(heading)}\n(.*?)(?=^## |\Z)", text, flags=re.M | re.S)
       assert m, f"Missing heading: {heading}"
       blocks = re.findall(r"```json\n(.*?)\n```", m.group(1), flags=re.S)
       assert len(blocks) == 1, f"Expected 1 JSON example under {heading}, found {len(blocks)}"
       return json.loads(blocks[0])

   lock_ex = extract_section_json("## Lock File (`.pubrun.lock`)")
   expected_lock_keys = {
       "pid", "started_at_utc", "script", "run_id", "hostname", "git_commit",
       "cwd", "argv", "sys_argv", "import_mode", "import_selected_by",
   }
   assert set(lock_ex) == expected_lock_keys, f"Unexpected lock keys: {sorted(lock_ex)}"

   sched_ex = extract_section_json("## `scheduler` (optional)")
   jsonschema.validate(sched_ex, {"$ref": "#/$defs/scheduler_section", "$defs": schema["$defs"]})
   assert sched_ex["kind"] == "slurm"
   assert sched_ex["capture_state"] == {"status": "complete"}
   print("OK: lock_keys=", len(lock_ex), "scheduler_keys=", len(sched_ex))
   '
   ```
2. Inspect the exact diff in `docs/manifest.md` and confirm no em dashes or en dashes were added:
   ```sh
   git diff -- docs/manifest.md
   ```
3. Run the manifest schema and Slurm scheduler test suites:
   ```sh
   python3 -m pytest tests/test_manifest_schema.py tests/test_slurm_grouping.py -v
   ```

## Spec / documentation sync

`docs/manifest.md` is the target documentation file updated directly by `E-01`. No other documentation file (`README.md`, `docs/hpc.md`, `docs/functional_spec.md`, `docs/cli.md`, `docs/api.md`, `docs/configuration.md`, or `docs/architecture.md`) or schema file requires updates because no heading text, field name, or runtime contract changes.

## Open questions

None. Backlog item `vyj8ag` names the target file (`docs/manifest.md`), the offending commit (`9eaeb824`), and the two target sections (``## Lock File (`.pubrun.lock`)`` and ``## `scheduler` (optional)``). Both `src/pubrun/capture/scheduler.py::get_scheduler_info` and `schemas/manifest.schema.json` (`$defs.scheduler_section`) define the exact `scheduler` fields.

## Validation and cross-check (verify before reporting done)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'. Runtime-demonstration reachability rule: for each `V-*` item demanding the software be observed acting (such as a run, a dispatch, or a transition), as distinct from items demanding a diff, a file's content, or a test result (which are reachable by construction), name the code path that produces the observation or the sibling `E-*` that creates it, else the demand is UNDER-SCOPE.

- [x] V-01 validates E-01
  - Required evidence: Pasted output from all three commands in `## Required tests / validation`: (1) Command 1 exiting `0` and printing `OK: lock_keys= 11 scheduler_keys= 8`, confirming that ``## Lock File (`.pubrun.lock`)`` holds the 11-key `.pubrun.lock` JSON example and ``## `scheduler` (optional)`` holds the 8-key `scheduler` JSON example valid against `$defs.scheduler_section` in `schemas/manifest.schema.json`; (2) Command 2 (`git diff -- docs/manifest.md`) showing only the relocated `.pubrun.lock` example and the new `scheduler` example, with no unrelated edits and no em or en dashes introduced; and (3) Command 3 (`python3 -m pytest tests/test_manifest_schema.py tests/test_slurm_grouping.py -v`) exiting `0` with all tests `PASSED`.
  - Observed evidence:
    1. Command 1 (section extraction and JSON Schema validation, exit `0`):
       ```text
       OK: lock_keys= 11 scheduler_keys= 8
       ```
    2. Command 2 (`git diff -- docs/manifest.md`, exit `0`; verified 0 em or en dashes in added lines):
       ````diff
       diff --git a/docs/manifest.md b/docs/manifest.md
       index 8945232..f646fdf 100644
       --- a/docs/manifest.md
       +++ b/docs/manifest.md
       @@ -704,6 +704,23 @@ While a run is active, a `.pubrun.lock` JSON file exists in the run directory. I
        | `cgroup_oom_kill_start` | int | Optional Linux-only startup baseline `oom_kill` counter read from cgroup v2 `memory.events` or cgroup v1 `memory.oom_control` (with `/proc/self/mountinfo` mount lookup fallback). Stored solely in ephemeral `.pubrun.lock` (never in `manifest.json`). |
        | `cgroup_oom_group_kill_start` | int | Optional Linux-only startup baseline `oom_group_kill` counter read from cgroup v2 `memory.events`. Stored solely in ephemeral `.pubrun.lock` (never in `manifest.json`). |

       +**Example:**
       +```json
       +{
       +  "pid": 12345,
       +  "started_at_utc": 1780250544.068,
       +  "script": "train",
       +  "run_id": "a1b2c3d4",
       +  "hostname": "gpu-node-07",
       +  "git_commit": "3df16cf",
       +  "cwd": "/home/user/project",
       +  "argv": ["--epochs", "100", "--lr", "0.001"],
       +  "sys_argv": ["train.py", "--epochs", "100", "--lr", "0.001"],
       +  "import_mode": "auto",
       +  "import_selected_by": "pubrun"
       +}
       +```
       +
        ---

        ## `scheduler` (optional)
       @@ -724,17 +741,14 @@ Present only when a supported batch scheduler environment (currently Slurm, when
        **Example:**
        ```json
        {
       -  "pid": 12345,
       -  "started_at_utc": 1780250544.068,
       -  "script": "train",
       -  "run_id": "a1b2c3d4",
       -  "hostname": "gpu-node-07",
       -  "git_commit": "3df16cf",
       -  "cwd": "/home/user/project",
       -  "argv": ["--epochs", "100", "--lr", "0.001"],
       -  "sys_argv": ["train.py", "--epochs", "100", "--lr", "0.001"],
       -  "import_mode": "auto",
       -  "import_selected_by": "pubrun"
       +  "kind": "slurm",
       +  "job_id": "2352979_42",
       +  "array_job_id": "2352979",
       +  "array_task_id": "42",
       +  "array_task_count": 500,
       +  "job_name": "train-sweep",
       +  "partition": "gpu",
       +  "capture_state": {"status": "complete"}
        }
        ```
       ````
    3. Command 3 (`python3 -m pytest tests/test_manifest_schema.py tests/test_slurm_grouping.py -v`, exit `0`):
       ```text
       collected 87 items

       tests/test_manifest_schema.py::test_config_section_conforms_including_notices PASSED [  1%]
       tests/test_manifest_schema.py::test_config_section_conforms_without_notices PASSED [  2%]
       tests/test_manifest_schema.py::test_schema_is_valid_draft PASSED         [  3%]
       tests/test_manifest_schema.py::test_full_manifest_conforms_to_schema PASSED [  4%]
       tests/test_manifest_schema.py::test_manifest_variants_conform_to_schema[default] PASSED [  5%]
       tests/test_manifest_schema.py::test_manifest_variants_conform_to_schema[profile-notice] PASSED [  6%]
       tests/test_manifest_schema.py::test_manifest_variants_conform_to_schema[console-on] PASSED [  8%]
       tests/test_manifest_schema.py::test_manifest_variants_conform_to_schema[tree-scope] PASSED [  9%]
       tests/test_manifest_schema.py::test_manifest_variants_conform_to_schema[packages-transitive] PASSED [ 10%]
       tests/test_manifest_schema.py::test_packages_mode_written_to_manifest_is_in_schema_enum PASSED [ 11%]
       tests/test_manifest_schema.py::test_committed_sample_fixture_conforms_to_schema PASSED [ 12%]
       tests/test_manifest_schema.py::test_transient_capture_states_are_valid[pending] PASSED [ 13%]
       tests/test_manifest_schema.py::test_transient_capture_states_are_valid[timeout] PASSED [ 14%]
       tests/test_manifest_schema.py::test_startup_manifest_conforms_to_schema PASSED [ 16%]
       tests/test_manifest_schema.py::test_populated_data_files_manifest_conforms_across_levels[name] PASSED [ 17%]
       tests/test_manifest_schema.py::test_populated_data_files_manifest_conforms_across_levels[stat] PASSED [ 18%]
       tests/test_manifest_schema.py::test_populated_data_files_manifest_conforms_across_levels[realpath] PASSED [ 19%]
       tests/test_manifest_schema.py::test_populated_data_files_manifest_conforms_across_levels[sample_hash] PASSED [ 20%]
       tests/test_manifest_schema.py::test_populated_data_files_manifest_conforms_across_levels[hash] PASSED [ 21%]
       tests/test_manifest_schema.py::test_populated_data_files_on_over_budget_sample_hash_conforms PASSED [ 22%]
       tests/test_manifest_schema.py::test_directory_fingerprint_summary_manifest_conforms_and_rejects_invalid PASSED [ 24%]
       tests/test_manifest_schema.py::test_populated_data_files_over_budget_and_file_changed_conform PASSED [ 25%]
       tests/test_manifest_schema.py::test_legacy_data_files_manifest_without_mixed_or_hashing_summary_conforms PASSED [ 26%]
       tests/test_manifest_schema.py::test_finalized_manifest_timing_fields_conform_to_schema PASSED [ 27%]
       tests/test_manifest_schema.py::test_legacy_v1_timing_manifest_without_new_fields_conforms PASSED [ 28%]
       tests/test_manifest_schema.py::test_ghost_run_timing_subschema_conforms PASSED [ 29%]
       tests/test_manifest_schema.py::test_partial_manifest_under_engine_fault_conforms_to_schema[invocation] PASSED [ 31%]
       tests/test_manifest_schema.py::test_partial_manifest_under_engine_fault_conforms_to_schema[git] PASSED [ 32%]
       tests/test_manifest_schema.py::test_partial_manifest_under_engine_fault_conforms_to_schema[packages] PASSED [ 33%]
       tests/test_manifest_schema.py::test_partial_manifest_under_engine_fault_conforms_to_schema[hardware] PASSED [ 34%]
       tests/test_manifest_schema.py::test_partial_manifest_under_engine_fault_conforms_to_schema[console] PASSED [ 35%]
       tests/test_manifest_schema.py::test_partial_manifest_under_engine_fault_conforms_to_schema[resources] PASSED [ 36%]
       tests/test_manifest_schema.py::test_partial_manifest_under_engine_fault_conforms_to_schema[signals] PASSED [ 37%]
       tests/test_manifest_schema.py::test_error_record_schema_accepts_legacy_and_extended_shapes PASSED [ 39%]
       tests/test_manifest_schema.py::test_timing_and_subprocess_schema_constraints PASSED [ 40%]
       tests/test_manifest_schema.py::test_packages_extended_fields_and_legacy_v1_conform PASSED [ 41%]
       tests/test_manifest_schema.py::test_packages_schema_rejects_invalid_enums_and_unknown_keys[invalid-snapshot-stage] PASSED [ 42%]
       tests/test_manifest_schema.py::test_packages_schema_rejects_invalid_enums_and_unknown_keys[invalid-observed-at] PASSED [ 43%]
       tests/test_manifest_schema.py::test_packages_schema_rejects_invalid_enums_and_unknown_keys[invalid-unresolved-reason] PASSED [ 44%]
       tests/test_manifest_schema.py::test_packages_schema_rejects_invalid_enums_and_unknown_keys[unknown-section-key] PASSED [ 45%]
       tests/test_manifest_schema.py::test_packages_schema_rejects_invalid_enums_and_unknown_keys[unknown-record-key] PASSED [ 47%]
       tests/test_manifest_schema.py::test_packages_schema_rejects_invalid_enums_and_unknown_keys[unknown-unresolved-key] PASSED [ 48%]
       tests/test_manifest_schema.py::test_populated_meta_ref_manifest_conforms PASSED [ 49%]
       tests/test_manifest_schema.py::test_populated_determinism_and_artifacts_sections_conform PASSED [ 50%]
       tests/test_manifest_schema.py::test_import_mode_manifest_selected_behavior_conforms[auto] PASSED [ 51%]
       tests/test_manifest_schema.py::test_import_mode_manifest_selected_behavior_conforms[full] PASSED [ 52%]
       tests/test_manifest_schema.py::test_import_mode_manifest_selected_behavior_conforms[minimal] PASSED [ 54%]
       tests/test_manifest_schema.py::test_import_mode_manifest_selected_behavior_conforms[noauto] PASSED [ 55%]
       tests/test_manifest_schema.py::test_import_mode_manifest_selected_behavior_conforms[noconsole] PASSED [ 56%]
       tests/test_manifest_schema.py::test_import_mode_manifest_selected_behavior_conforms[nopatch] PASSED [ 57%]
       tests/test_manifest_schema.py::test_selected_behavior_schema_accepts_null_legacy_and_partial_shapes[null] PASSED [ 58%]
       tests/test_manifest_schema.py::test_selected_behavior_schema_accepts_null_legacy_and_partial_shapes[legacy-two-keys] PASSED [ 59%]
       tests/test_manifest_schema.py::test_selected_behavior_schema_accepts_null_legacy_and_partial_shapes[empty-object] PASSED [ 60%]
       tests/test_manifest_schema.py::test_selected_behavior_schema_rejects_bad_values[string-auto_start] PASSED [ 62%]
       tests/test_manifest_schema.py::test_selected_behavior_schema_rejects_bad_values[string-global_hooks] PASSED [ 63%]
       tests/test_manifest_schema.py::test_selected_behavior_schema_rejects_bad_values[string-patch_subprocesses] PASSED [ 64%]
       tests/test_manifest_schema.py::test_selected_behavior_schema_rejects_bad_values[string-patch_console] PASSED [ 65%]
       tests/test_manifest_schema.py::test_selected_behavior_schema_rejects_bad_values[string-signal_hooks] PASSED [ 66%]
       tests/test_manifest_schema.py::test_selected_behavior_schema_rejects_bad_values[string-force_console] PASSED [ 67%]
       tests/test_manifest_schema.py::test_selected_behavior_schema_rejects_bad_values[int-force_console] PASSED [ 68%]
       tests/test_manifest_schema.py::test_selected_behavior_schema_rejects_bad_values[undeclared-bogus_flag] PASSED [ 70%]
       tests/test_manifest_schema.py::test_hashed_redaction_and_nested_hash_both_conform_to_schema PASSED [ 71%]
       tests/test_manifest_schema.py::test_crashed_closeout_existing_and_fallback_conform_and_trigger_inspect_warn PASSED [ 72%]
       tests/test_manifest_schema.py::test_large_script_sha256_skipped_and_early_ghost_and_resources_conform PASSED [ 73%]
       tests/test_manifest_schema.py::test_crashed_run_sanitizes_invalid_pid_and_populates_started_at_utc PASSED [ 74%]
       tests/test_manifest_schema.py::test_harness_dumps_compact_strict_sanitizes_non_finite_floats PASSED [ 75%]
       tests/test_manifest_schema.py::test_scheduler_and_group_id_conform_to_schema PASSED [ 77%]
       tests/test_manifest_schema.py::test_exec_manifest_contract_conforms_to_schema[native-elf] PASSED [ 78%]
       tests/test_manifest_schema.py::test_exec_manifest_contract_conforms_to_schema[native-mach-o-skipped-hash] PASSED [ 79%]
       tests/test_manifest_schema.py::test_exec_manifest_contract_conforms_to_schema[native-pe] PASSED [ 80%]
       tests/test_manifest_schema.py::test_exec_manifest_contract_conforms_to_schema[script-with-shebang] PASSED [ 81%]
       tests/test_manifest_schema.py::test_exec_manifest_contract_conforms_to_schema[container-apptainer-sif] PASSED [ 82%]
       tests/test_manifest_schema.py::test_exec_manifest_contract_conforms_to_schema[container-docker-image] PASSED [ 83%]
       tests/test_manifest_schema.py::test_exec_manifest_schema_rejects_unknown_keys_and_invalid_values[unknown-executable-key] PASSED [ 85%]
       tests/test_manifest_schema.py::test_exec_manifest_schema_rejects_unknown_keys_and_invalid_values[unknown-container-key] PASSED [ 86%]
       tests/test_manifest_schema.py::test_exec_manifest_schema_rejects_unknown_keys_and_invalid_values[negative-size-bytes] PASSED [ 87%]
       tests/test_manifest_schema.py::test_exec_manifest_schema_rejects_unknown_keys_and_invalid_values[negative-container-image-size-bytes] PASSED [ 88%]
       tests/test_manifest_schema.py::test_exec_manifest_schema_rejects_unknown_keys_and_invalid_values[invalid-format-enum] PASSED [ 89%]
       tests/test_manifest_schema.py::test_exec_manifest_schema_rejects_unknown_keys_and_invalid_values[missing-executable-capture-state] PASSED [ 90%]
       tests/test_manifest_schema.py::test_exec_manifest_schema_rejects_unknown_keys_and_invalid_values[non-object-container] PASSED [ 91%]
       tests/test_manifest_schema.py::test_exec_manifest_schema_rejects_unknown_keys_and_invalid_values[non-integer-image-size-bytes] PASSED [ 93%]
       tests/test_slurm_grouping.py::TestSchedulerCaptureAndCrashCloseout::test_zero_subprocess_slurm_capture_redaction_and_non_slurm_none PASSED [ 94%]
       tests/test_slurm_grouping.py::TestSchedulerCaptureAndCrashCloseout::test_tracker_lock_manifest_group_id_and_crashed_closeout PASSED [ 95%]
       tests/test_slurm_grouping.py::TestSchedulerCaptureAndCrashCloseout::test_legacy_environment_variables_list_dict_and_redacted_ignored PASSED [ 96%]
       tests/test_slurm_grouping.py::TestSlurmStatusGroupingAndDrillDown::test_group_arrays_config_precedence_and_invalid_warning PASSED [ 97%]
       tests/test_slurm_grouping.py::TestSlurmStatusGroupingAndDrillDown::test_grouped_rollup_ascii_sanitization_last_flag_wins_and_json_limit PASSED [ 98%]
       tests/test_slurm_grouping.py::TestSlurmStatusGroupingAndDrillDown::test_universal_group_id_rollup_and_drill_down PASSED [100%]

       ============================= 87 passed in 26.68s ==============================
       ```
  - Result: pass

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

1. **Open questions and approval:** This Implementation Plan Document (IPD) is a proposal and must not be executed until all blocking open questions are resolved (none remain) and explicit human approval is recorded (`aw ipd set approved 4lqi6v --by-human`).
2. **Scope declaration:** `- Scope-Paths:` declares `docs/manifest.md` as the only file this plan modifies. Keep changes within this scope; if execution genuinely requires editing another file, justify the delta at finalization with `--scope-reason` rather than stopping mid-run. Stop and report only on an unsafe condition, such as an unresolvable concurrent-edit conflict.
3. **Validation honesty (hard requirement):** `V-01` must paste actual command output from this workspace confirming exit `0` and all required assertions. Never claim passing checks that were not run.
4. **Commits and push policy:** Commit only `docs/manifest.md` using `aw commit 4lqi6v -- docs/manifest.md` (never `git add -A`, bare `git add`, `git commit -a`, or raw `git commit`). Never push, tag, or publish.
5. **Lifecycle finalization:** On completion, finalize this plan to `.aw/records/plans/executed/` only after `E-01` is `performed` and `V-01` is `pass`. When run under `aw oc run` or `aw agy run`, the runner owns `aw ipd finalize 4lqi6v`. When executed manually outside a runner, the executor runs `aw ipd finalize 4lqi6v` (never hand-roll `git mv` to `executed/`).
