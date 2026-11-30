# IPD: Guard optional jsonschema imports with pytest.importorskip

- Date: 2026-11-28
- Kind: child
- Concern: testing
- Scope: whole project (pubrun)
- Scope-Paths: tests/test_bundle_export.py, tests/test_bundle_redact.py, tests/test_dir_fingerprint.py, tests/test_exec_cli.py, tests/test_reconcile_cli.py, tests/test_reconcile_core.py, tests/test_reconcile_local.py, tests/test_reconcile_slurm.py
- Item-Dependencies: executed:8h0pq4
- Status: executed
- Readiness: go-pending-approval
- Review-Depth: simple
- Work-Kind: chore
- Priority: low
- Set: a1128-test
- Order: 3
- Highest E allocated: 02
- Author: Antigravity
- Id: z1mzab

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md` (`.agents/workflows/technical-writing/technical-writing.md` in a legacy-layout install), including requirement 12 (diagrams).

## Workflow history

- 2026-11-30 executed (aw agy run model=Gemini-4-Neon-High): aw agy run self-finalize: z1mzab verified (set a1128-test, attempt 1).
- 2026-11-30 approved (aw set): status set to approved
- 2026-11-29 /plan-review (Antigravity / Gemini 4 Neon (High)): APPROVE WITH REVISIONS APPLIED; PR-002, PR-003, PR-004, PR-005
- 2026-11-29 to-review (aw set): demoted reviewed -> to-review: gemini-4-neon-low was not good enough gemini-4-neon-high said so.
- 2026-11-29 /plan-review (Antigravity): APPROVE WITH REVISIONS APPLIED; PR-001
- 2026-11-28 /assess testing (Antigravity): assessed; proposed 2 changes covering TEST-09

## Goal

Standardize optional `jsonschema` dependency handling across the eight mixed test files that currently use a bare top-level `import jsonschema`, so test collection never crashes with `ModuleNotFoundError` in minimal environments without `.[dev]` extras, non-schema tests continue to execute, only `jsonschema`-dependent tests skip cleanly when `jsonschema` is absent, and all tests run in full whenever `jsonschema` is installed. Because this plan applies one mechanical import-guard pattern across independent test files with no multi-entity schema or branching lifecycle, no diagram is needed (technical-writing requirement 12(c)).

## Detailed Implementation Checklist (TODO)

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: write for a modest executor that cannot hold much in its head. Each E-item is one step (one concern, about one file, executable in one focused pass) and its V-item names each unit it covers with its own check; a plan stays at about 5 E-items and 8 work Scope-Paths, else split it into more child plans (guidance, `IPD-Z603`). Accepted execution states: blocked, failed, pending, performed; terminal gate demands 'performed'.

### Task group 1: Standardize jsonschema importorskip across test modules

- [x] E-01 Remove bare top-level `import jsonschema` and guard every `jsonschema` call site with local `jsonschema = pytest.importorskip("jsonschema")` inside each schema-validating test (or shared validation helper) in `tests/test_bundle_export.py`, `tests/test_bundle_redact.py`, `tests/test_dir_fingerprint.py`, and `tests/test_exec_cli.py`.
  - Depends on: none
  - Expected outcome: Each of these four mixed files contains non-schema unit tests, so do NOT place `pytest.importorskip("jsonschema")` at module top level. Re-derive every `jsonschema` usage in each file at execution time (sibling plans such as `8h0pq4` may have added tests) and bind `jsonschema = pytest.importorskip("jsonschema")` locally inside each schema-validating test (or inside `_validate_manifest` in `tests/test_dir_fingerprint.py`). When `jsonschema` is absent, all four files collect with zero errors, non-schema tests execute and pass, and only `jsonschema`-dependent tests skip cleanly; when `jsonschema` is installed, all tests execute identically with zero `jsonschema`-related skips.
  - Execution state: performed

- [x] E-02 Remove bare top-level `import jsonschema` and guard every `jsonschema` call site with local `jsonschema = pytest.importorskip("jsonschema")` inside each schema-validating test (or shared validation helper) in `tests/test_reconcile_cli.py`, `tests/test_reconcile_core.py`, `tests/test_reconcile_local.py`, and `tests/test_reconcile_slurm.py`.
  - Depends on: none
  - Expected outcome: Each of these four mixed reconciliation test files contains mostly non-schema unit tests, so do NOT place `pytest.importorskip("jsonschema")` at module top level. Re-derive every `jsonschema` usage in each file at execution time (sibling plans such as `8h0pq4` may have added tests) and bind `jsonschema = pytest.importorskip("jsonschema")` locally inside each schema-validating test. When `jsonschema` is absent, all four files collect with zero errors, non-schema tests execute and pass, and only `jsonschema`-dependent tests skip cleanly; when `jsonschema` is installed, all tests execute identically with zero `jsonschema`-related skips.
  - Execution state: performed

## Project conventions discovered (Step 0)

- `tests/test_manifest_schema.py`, `tests/test_exec_foundation.py`, `tests/test_exec_runner.py`, and `tests/test_signals.py` already use `pytest.importorskip("jsonschema")`, matching the repository's convention for dev/optional test dependencies (`tests/test_tui.py` does the same for `textual`). All eight files in `- Scope-Paths:` already import `pytest` at module top level.
- `jsonschema>=4.0` remains listed in `[project.optional-dependencies].dev` in `pyproject.toml`, so all Continuous Integration (CI) `test`, `no-tui`, and `extra-suites` jobs continue to execute every schema validation test.
- Ordering note: this plan depends on `executed:8h0pq4` because both plans touch `tests/test_bundle_export.py` and `tests/test_reconcile_core.py`.

## Findings

| ID | Severity | Remediation Risk | Persona | Evidence |
|---|---|---|---|---|
| TEST-09 | Low | Low (Usability) | QA / Novice Contributor | Eight test files (`tests/test_bundle_export.py`, `tests/test_bundle_redact.py`, `tests/test_dir_fingerprint.py`, `tests/test_exec_cli.py`, `tests/test_reconcile_cli.py`, `tests/test_reconcile_core.py`, `tests/test_reconcile_local.py`, `tests/test_reconcile_slurm.py`) do bare top-level `import jsonschema`, crashing collection with `ModuleNotFoundError` in environments without `jsonschema` instead of skipping cleanly like `tests/test_manifest_schema.py`. |

## Proposed changes (ordered, validatable)

1. **Bundle, directory-fingerprint, and exec CLI tests** (`TEST-09`, Remediation Risk: Low): In `tests/test_bundle_export.py`, `tests/test_bundle_redact.py`, `tests/test_dir_fingerprint.py`, and `tests/test_exec_cli.py`, remove bare top-level `import jsonschema` and add `jsonschema = pytest.importorskip("jsonschema")` inside every schema-validating test (or inside `_validate_manifest` in `tests/test_dir_fingerprint.py`) so non-schema unit tests still run and schema tests skip cleanly when `jsonschema` is unavailable.
2. **Reconciliation tests** (`TEST-09`, Remediation Risk: Low): Apply the same per-test `jsonschema = pytest.importorskip("jsonschema")` pattern in `tests/test_reconcile_cli.py`, `tests/test_reconcile_core.py`, `tests/test_reconcile_local.py`, and `tests/test_reconcile_slurm.py`.

## Deferred / out of scope (with reason)

- None.

## Scope check

- Over-scope: none. No test logic or schema assertions are weakened or removed; all tests continue to execute whenever `jsonschema` is installed.
- Under-scope: none. All eight bare-import test files discovered by the Abstract Syntax Tree (AST) audit of `tests/` are included; the remaining test files that mention `jsonschema` already guard their imports (`pytest.importorskip` or `try`/`except ImportError`).

## Required tests / validation

Run all eight updated test modules both normally (with `jsonschema` installed, confirming zero `jsonschema`-related skips) and in a subprocess that blocks `jsonschema` via `sys.meta_path` and `sys.modules` (running `pytest`, confirming exit code `0`, zero failures/errors, non-schema tests passing, and `jsonschema`-dependent tests skipping cleanly).

## Spec / documentation sync

N/A: Internal test-collection hygiene matching existing `tests/test_manifest_schema.py` and `tests/test_exec_foundation.py` conventions.

## Open questions

None.

## Validation and cross-check (verify before reporting done)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'. Runtime-demonstration reachability rule: for each `V-*` item demanding the software be observed acting (such as a run, a dispatch, or a transition), as distinct from items demanding a diff, a file's content, or a test result, which are reachable by construction, name the code path that produces the observation or the sibling `E-*` that creates it, else the demand is UNDER-SCOPE.

- [x] V-01 validates E-01
  - Required evidence: (1) Paste output of `python -m pytest tests/test_bundle_export.py tests/test_bundle_redact.py tests/test_dir_fingerprint.py tests/test_exec_cli.py -v -p randomly` showing exit code `0` and zero `jsonschema`-related skips (zero skips on Linux/macOS with symlink support; report any platform/symlink skips as skipped) with `jsonschema` installed. (2) Paste output of a subprocess Python run that blocks `jsonschema` via a `sys.meta_path` blocker and clears any `jsonschema` entries in `sys.modules` before invoking `pytest.main(["tests/test_bundle_export.py", "tests/test_bundle_redact.py", "tests/test_dir_fingerprint.py", "tests/test_exec_cli.py", "-v"])`, showing exit code `0`, `0` failures, `0` collection/runtime errors, `passed > 0` (non-schema tests ran), and `skipped > 0` (schema-dependent tests skipped cleanly via `importorskip`).
  - Observed evidence: Both normal (`171 passed`, `0 skipped`, exit code `0`) and blocked-`jsonschema` (`117 passed, 54 skipped`, `0` failures, `0` errors, exit code `0`) runs passed.
    - (1) Command: `python -m pytest tests/test_bundle_export.py tests/test_bundle_redact.py tests/test_dir_fingerprint.py tests/test_exec_cli.py -v -p randomly` (exit code `0`, `--randomly-seed=825135754`, `jsonschema` 4.26.0 installed):
      ```text
      collected 171 items

      tests/test_bundle_redact.py::TestScrubStringCharacterization::test_scrub_string_and_redact_text_characterization[marker_adjacent_extra_literal] PASSED [  0%]
      tests/test_bundle_redact.py::TestScrubStringCharacterization::test_scrub_string_and_redact_text_characterization[anchored_extra_pattern_after_marker] PASSED [  1%]
      tests/test_bundle_redact.py::TestScrubStringCharacterization::test_scrub_string_and_redact_text_characterization[home_path_then_extra_literal] PASSED [  1%]
      tests/test_bundle_redact.py::TestScrubStringCharacterization::test_scrub_string_and_redact_text_characterization[regex_metacharacters_in_username] PASSED [  2%]
      tests/test_bundle_redact.py::TestScrubStringCharacterization::test_scrub_string_and_redact_text_characterization[half_redacted_uri_userinfo] PASSED [  2%]
      tests/test_bundle_redact.py::TestScrubStringCharacterization::test_scrub_string_and_redact_text_characterization[dotted_overlapping_needles_longest_first] PASSED [  3%]
      tests/test_bundle_redact.py::TestScrubStringCharacterization::test_scrub_string_and_redact_text_characterization[username_matching_marker_word] PASSED [  4%]
      tests/test_bundle_redact.py::TestScrubStringCharacterization::test_scrub_string_and_redact_text_characterization[clean_string_no_marker_no_needle] PASSED [  4%]
      tests/test_bundle_redact.py::TestScrubStringCharacterization::test_scrub_string_and_redact_text_characterization[overlapping_needles_longest_first] PASSED [  5%]
      tests/test_bundle_redact.py::TestPemBlockKeyCollisionAndSchemaSafeSecretRegex::test_custom_sensitive_keys_regex_keeps_manifest_schema_valid_and_share_safe[(?i)^value$] PASSED [  5%]
      tests/test_bundle_redact.py::TestPemBlockKeyCollisionAndSchemaSafeSecretRegex::test_default_config_keeps_public_git_remote_and_redacts_freeform_secret_keys PASSED [  6%]
      tests/test_bundle_redact.py::TestPemBlockKeyCollisionAndSchemaSafeSecretRegex::test_dict_key_collision_preserves_both_values_in_both_orders_and_nested PASSED [  7%]
      tests/test_bundle_redact.py::TestPemBlockKeyCollisionAndSchemaSafeSecretRegex::test_custom_sensitive_keys_regex_keeps_manifest_schema_valid_and_share_safe[username] PASSED [  7%]
      tests/test_bundle_redact.py::TestPemBlockKeyCollisionAndSchemaSafeSecretRegex::test_custom_sensitive_keys_regex_keeps_manifest_schema_valid_and_share_safe[remote_url] PASSED [  8%]
      tests/test_bundle_redact.py::TestPemBlockKeyCollisionAndSchemaSafeSecretRegex::test_custom_sensitive_keys_regex_keeps_manifest_schema_valid_and_share_safe[(?i)url] PASSED [  8%]
      tests/test_bundle_redact.py::TestPemBlockKeyCollisionAndSchemaSafeSecretRegex::test_redact_text_strips_full_pem_and_pgp_private_key_blocks PASSED [  9%]
      tests/test_bundle_redact.py::TestPemBlockKeyCollisionAndSchemaSafeSecretRegex::test_redact_json_document_strips_pem_block_in_string PASSED [  9%]
      tests/test_bundle_redact.py::TestTupleRedactionAndStrictJsonlSplitting::test_redact_events_jsonl_preserves_unicode_line_separators PASSED [ 10%]
      tests/test_bundle_redact.py::TestTupleRedactionAndStrictJsonlSplitting::test_redact_in_memory_tuples_and_nested_secret_keys PASSED [ 11%]
      tests/test_bundle_redact.py::TestExecutableAndDirectoryFingerprintRedaction::test_schema_key_and_enum_collisions_preserve_schema_validity_and_share_safety[truncated-hostname] PASSED [ 11%]
      tests/test_bundle_redact.py::TestExecutableAndDirectoryFingerprintRedaction::test_absolute_local_invoked_and_container_image_and_host_paths_are_redacted[\\\\server\\share\\solver.exe] PASSED [ 12%]
      tests/test_bundle_redact.py::TestExecutableAndDirectoryFingerprintRedaction::test_bare_relative_and_registry_executable_tokens_are_preserved[apptainer-library://lab/col/img:1] PASSED [ 12%]
      tests/test_bundle_redact.py::TestExecutableAndDirectoryFingerprintRedaction::test_win_home_in_executable_invoked_is_redacted_and_extracted PASSED [ 13%]
      tests/test_bundle_redact.py::TestExecutableAndDirectoryFingerprintRedaction::test_schema_key_and_enum_collisions_preserve_schema_validity_and_share_safety[bounds-username] PASSED [ 14%]
      tests/test_bundle_redact.py::TestExecutableAndDirectoryFingerprintRedaction::test_absolute_local_invoked_and_container_image_and_host_paths_are_redacted[~/bin/x] PASSED [ 14%]
      tests/test_bundle_redact.py::TestExecutableAndDirectoryFingerprintRedaction::test_schema_key_and_enum_collisions_preserve_schema_validity_and_share_safety[sample_hash-username] PASSED [ 15%]
      tests/test_bundle_redact.py::TestExecutableAndDirectoryFingerprintRedaction::test_bare_relative_and_registry_executable_tokens_are_preserved[python3-docker://alpine:3.20] PASSED [ 15%]
      tests/test_bundle_redact.py::TestExecutableAndDirectoryFingerprintRedaction::test_schema_key_and_enum_collisions_preserve_schema_validity_and_share_safety[parquet-hostname] PASSED [ 16%]
      tests/test_bundle_redact.py::TestExecutableAndDirectoryFingerprintRedaction::test_absolute_local_invoked_and_container_image_and_host_paths_are_redacted[/opt/site/bin/solver] PASSED [ 16%]
      tests/test_bundle_redact.py::TestExecutableAndDirectoryFingerprintRedaction::test_schema_key_and_enum_collisions_preserve_schema_validity_and_share_safety[container-hostname] PASSED [ 17%]
      tests/test_bundle_redact.py::TestExecutableAndDirectoryFingerprintRedaction::test_absolute_local_invoked_and_container_image_and_host_paths_are_redacted[FILE:///scratch/img.sif] PASSED [ 18%]
      tests/test_bundle_redact.py::TestExecutableAndDirectoryFingerprintRedaction::test_bare_relative_and_registry_executable_tokens_are_preserved[apptainer-img.sif] PASSED [ 18%]
      tests/test_bundle_redact.py::TestExecutableAndDirectoryFingerprintRedaction::test_schema_key_and_enum_collisions_preserve_schema_validity_and_share_safety[runtime-hostname] PASSED [ 19%]
      tests/test_bundle_redact.py::TestExecutableAndDirectoryFingerprintRedaction::test_bare_relative_and_registry_executable_tokens_are_preserved[./run.sh-ghcr.io/org/img:1.0] PASSED [ 19%]
      tests/test_bundle_redact.py::TestExecutableAndDirectoryFingerprintRedaction::test_absolute_local_invoked_and_container_image_and_host_paths_are_redacted[C:/tools/x.exe] PASSED [ 20%]
      tests/test_bundle_redact.py::TestExecutableAndDirectoryFingerprintRedaction::test_schema_key_and_enum_collisions_preserve_schema_validity_and_share_safety[sample_hash-hostname] PASSED [ 21%]
      tests/test_bundle_redact.py::TestExecutableAndDirectoryFingerprintRedaction::test_absolute_local_invoked_and_container_image_and_host_paths_are_redacted[file:///scratch/img.sif] PASSED [ 21%]
      tests/test_bundle_redact.py::TestExecutableAndDirectoryFingerprintRedaction::test_schema_key_and_enum_collisions_preserve_schema_validity_and_share_safety[truncated-username] PASSED [ 22%]
      tests/test_bundle_redact.py::TestExecutableAndDirectoryFingerprintRedaction::test_absolute_local_invoked_and_container_image_and_host_paths_are_redacted[C:\\tools\\x.exe] PASSED [ 22%]
      tests/test_bundle_redact.py::TestExecutableAndDirectoryFingerprintRedaction::test_schema_key_and_enum_collisions_preserve_schema_validity_and_share_safety[bounds-hostname] PASSED [ 23%]
      tests/test_bundle_redact.py::TestExecutableAndDirectoryFingerprintRedaction::test_shebang_preserved_for_standard_interpreter_and_scrubbed_for_home_path PASSED [ 23%]
      tests/test_bundle_redact.py::TestExecutableAndDirectoryFingerprintRedaction::test_schema_key_and_enum_collisions_preserve_schema_validity_and_share_safety[container-username] PASSED [ 24%]
      tests/test_bundle_redact.py::TestExecutableAndDirectoryFingerprintRedaction::test_bare_relative_and_registry_executable_tokens_are_preserved[apptainer-alpine:3.20] PASSED [ 25%]
      tests/test_bundle_redact.py::TestExecutableAndDirectoryFingerprintRedaction::test_schema_key_and_enum_collisions_preserve_schema_validity_and_share_safety[runtime-username] PASSED [ 25%]
      tests/test_bundle_redact.py::TestExecutableAndDirectoryFingerprintRedaction::test_schema_key_and_enum_collisions_preserve_schema_validity_and_share_safety[parquet-username] PASSED [ 26%]
      tests/test_bundle_redact.py::TestManifestRedaction::test_enum_colliding_usernames_produce_schema_valid_share_safe_manifest[slurm] PASSED [ 26%]
      tests/test_bundle_redact.py::TestManifestRedaction::test_capture_time_redacted_git_remote_userinfo_is_replaced_with_redacted_object PASSED [ 27%]
      tests/test_bundle_redact.py::TestManifestRedaction::test_enum_colliding_usernames_produce_schema_valid_share_safe_manifest[ed] PASSED [ 28%]
      tests/test_bundle_redact.py::TestManifestRedaction::test_enum_colliding_usernames_produce_schema_valid_share_safe_manifest[script] PASSED [ 28%]
      tests/test_bundle_redact.py::TestManifestRedaction::test_rich_manifest_redaction_is_non_mutating_share_safe_schema_valid_and_preserves_provenance PASSED [ 29%]
      tests/test_bundle_redact.py::TestManifestRedaction::test_enum_colliding_usernames_produce_schema_valid_share_safe_manifest[pub] PASSED [ 29%]
      tests/test_bundle_redact.py::TestManifestRedaction::test_enum_colliding_usernames_produce_schema_valid_share_safe_manifest[run] PASSED [ 30%]
      tests/test_bundle_redact.py::TestConfigJsonEventsAndTextRedaction::test_extra_literals_and_patterns_preserve_redaction_markers PASSED [ 30%]
      tests/test_bundle_redact.py::TestConfigJsonEventsAndTextRedaction::test_config_generic_json_events_and_text_redaction_pass_bundle_gate PASSED [ 31%]
      tests/test_bundle_redact.py::TestRedactedValueAllowlistAndLegacyEnvDictRedaction::test_redact_manifest_handles_legacy_dict_environment_variables PASSED [ 32%]
      tests/test_bundle_redact.py::TestRedactedValueAllowlistAndLegacyEnvDictRedaction::test_redact_manifest_replaces_extra_key_and_hash_algorithm_redacted_values PASSED [ 32%]
      tests/test_bundle_export.py::test_export_bundle_rejects_invalid_size_limit_options[1024-max_log_bytes] PASSED [ 33%]
      tests/test_bundle_export.py::test_fail_closed_gate_refuses_injected_leak_and_writes_zero_files[home_path] PASSED [ 33%]
      tests/test_bundle_export.py::test_verify_bundle_targz_rejections_and_no_disk_extraction[absolute_path] PASSED [ 34%]
      tests/test_bundle_export.py::test_verify_bundle_targz_rejections_and_no_disk_extraction[max_members] PASSED [ 35%]
      tests/test_bundle_export.py::test_policy_blocked_external_meta_ref_is_not_read_and_stays_share_safe PASSED [ 35%]
      tests/test_bundle_export.py::test_single_run_export_and_verify_roundtrip[True-tar.gz] PASSED [ 36%]
      tests/test_bundle_export.py::test_export_bundle_rejects_invalid_size_limit_options[-1-max_uncompressed_bytes] PASSED [ 36%]
      tests/test_bundle_export.py::test_export_bundle_rejects_invalid_size_limit_options[False-max_events_bytes] PASSED [ 37%]
      tests/test_bundle_export.py::test_verify_bundle_targz_rejections_and_no_disk_extraction[directory] PASSED [ 38%]
      tests/test_bundle_export.py::test_export_bundle_rejects_invalid_size_limit_options[1.5-max_uncompressed_bytes] PASSED [ 38%]
      tests/test_bundle_export.py::test_multi_run_colliding_run_id_and_no_events_option PASSED [ 39%]
      tests/test_bundle_export.py::test_export_with_remote_url_sensitive_keys_regex_succeeds_and_validates_schema PASSED [ 39%]
      tests/test_bundle_export.py::test_export_bundle_releases_collected_run_raw_buffers PASSED [ 40%]
      tests/test_bundle_export.py::test_verify_rejects_tampered_hashed_custom_env_var_without_integrity_error PASSED [ 40%]
      tests/test_bundle_export.py::test_parent_meta_ref_hydration_strips_is_hydrated_and_scrubs_both_hosts PASSED [ 41%]
      tests/test_bundle_export.py::test_verify_bundle_detects_integrity_rocrate_and_security_failures PASSED [ 42%]
      tests/test_bundle_export.py::test_verify_bundle_catches_corrupt_deflate_zlib_error PASSED [ 42%]
      tests/test_bundle_export.py::test_verify_bundle_targz_rejections_and_no_disk_extraction[invalid_header] PASSED [ 43%]
      tests/test_bundle_export.py::test_verify_bundle_targz_rejections_and_no_disk_extraction[truncated] PASSED [ 43%]
      tests/test_bundle_export.py::test_single_run_export_and_verify_roundtrip[False-tar.gz] PASSED [ 44%]
      tests/test_bundle_export.py::test_export_bundle_rejects_invalid_size_limit_options[True-max_events_bytes] PASSED [ 45%]
      tests/test_bundle_export.py::test_verify_bundle_handles_nul_byte_path_without_raising PASSED [ 45%]
      tests/test_bundle_export.py::test_export_redacts_empty_password_uri_in_stdout_log PASSED [ 46%]
      tests/test_bundle_export.py::test_export_strips_full_pem_private_key_block_from_stdout_log PASSED [ 46%]
      tests/test_bundle_export.py::test_export_bundle_rejects_invalid_size_limit_options[-1-max_log_bytes] PASSED [ 47%]
      tests/test_bundle_export.py::test_degenerate_mismatch_hostnames_do_not_poison_identity_context PASSED [ 47%]
      tests/test_bundle_export.py::test_export_bundle_rejects_invalid_size_limit_options[False-max_uncompressed_bytes] PASSED [ 48%]
      tests/test_bundle_export.py::test_export_refuses_dangling_symlink_at_explicit_and_default_output_paths PASSED [ 49%]
      tests/test_bundle_export.py::test_verify_bundle_targz_rejections_and_no_disk_extraction[pax_uid] PASSED [ 49%]
      tests/test_bundle_export.py::test_verify_bundle_targz_rejections_and_no_disk_extraction[dotdot_path] PASSED [ 50%]
      tests/test_bundle_export.py::test_verify_bundle_targz_rejections_and_no_disk_extraction[duplicate] PASSED [ 50%]
      tests/test_bundle_export.py::test_export_bundle_rejects_invalid_size_limit_options[False-max_log_bytes] PASSED [ 51%]
      tests/test_bundle_export.py::test_export_bundle_rejects_invalid_size_limit_options[1024-max_uncompressed_bytes] PASSED [ 52%]
      tests/test_bundle_export.py::test_verify_bundle_detects_tar_and_gzip_header_and_link_violations PASSED [ 52%]
      tests/test_bundle_export.py::test_overwrite_protection_format_inference_and_default_filename PASSED [ 53%]
      tests/test_bundle_export.py::test_export_targz_clamps_mtime_above_uint32_and_rejects_extreme_timestamp PASSED [ 53%]
      tests/test_bundle_export.py::test_export_bundle_enforces_max_events_bytes_and_writes_zero_files PASSED [ 54%]
      tests/test_bundle_export.py::test_verify_bundle_rejects_concatenated_gzip_fname_in_member_two_and_bounds_bomb PASSED [ 54%]
      tests/test_bundle_export.py::test_fail_closed_gate_refuses_injected_leak_and_writes_zero_files[token] PASSED [ 55%]
      tests/test_bundle_export.py::test_export_bundle_rejects_invalid_size_limit_options[1024-max_events_bytes] PASSED [ 56%]
      tests/test_bundle_export.py::test_custom_redaction_literals_patterns_and_result_to_dict PASSED [ 56%]
      tests/test_bundle_export.py::test_allowlist_rejects_symlink_escape_and_oversized_logs PASSED [ 57%]
      tests/test_bundle_export.py::test_export_bundle_rejects_invalid_size_limit_options[1.5-max_events_bytes] PASSED [ 57%]
      tests/test_bundle_export.py::test_export_bundle_rejects_invalid_size_limit_options[True-max_uncompressed_bytes] PASSED [ 58%]
      tests/test_bundle_export.py::test_verify_rejects_tampered_uppercase_manifest_member PASSED [ 59%]
      tests/test_bundle_export.py::test_verify_bundle_targz_rejections_and_no_disk_extraction[method_7] PASSED [ 59%]
      tests/test_bundle_export.py::test_export_bundle_rejects_invalid_size_limit_options[True-max_log_bytes] PASSED [ 60%]
      tests/test_bundle_export.py::test_single_run_export_and_verify_roundtrip[False-zip] PASSED [ 60%]
      tests/test_bundle_export.py::test_export_bundle_rejects_invalid_size_limit_options[1.5-max_log_bytes] PASSED [ 61%]
      tests/test_bundle_export.py::test_export_bundle_enforces_pass1_and_pass34_max_uncompressed_bytes PASSED [ 61%]
      tests/test_bundle_export.py::test_single_run_export_and_verify_roundtrip[True-zip] PASSED [ 62%]
      tests/test_bundle_export.py::test_export_bundle_rejects_invalid_size_limit_options[-1-max_events_bytes] PASSED [ 63%]
      tests/test_bundle_export.py::test_verify_bundle_targz_rejections_and_no_disk_extraction[fifo] PASSED [ 63%]
      tests/test_bundle_export.py::test_verify_rejects_tampered_pem_end_only_stdout_log PASSED [ 64%]
      tests/test_dir_fingerprint.py::TestDeterministicBoundsAndBudgets::test_dir_max_entries_and_dir_max_depth_deterministic_truncation PASSED [ 64%]
      tests/test_dir_fingerprint.py::TestDeterministicBoundsAndBudgets::test_dir_max_hash_bytes_content_truncation_and_unlimited_zero PASSED [ 65%]
      tests/test_dir_fingerprint.py::TestDeterministicBoundsAndBudgets::test_dir_max_seconds_timeout_aborts_as_over_budget PASSED [ 66%]
      tests/test_dir_fingerprint.py::TestDeterministicBoundsAndBudgets::test_exhausted_run_wide_caps_zero_walk_and_mid_sample_abort PASSED [ 66%]
      tests/test_dir_fingerprint.py::TestDeterministicBoundsAndBudgets::test_priority_metadata_and_stride_selection_deterministic_across_copies PASSED [ 67%]
      tests/test_dir_fingerprint.py::TestDatasetFormatDetectionAndCrossMachineSurvival::test_cross_machine_copy_and_mtime_shift_identical_digest[_make_zarr_v3-zarr] PASSED [ 67%]
      tests/test_dir_fingerprint.py::TestDatasetFormatDetectionAndCrossMachineSurvival::test_cross_machine_copy_and_mtime_shift_identical_digest[_make_hive_parquet-hive_parquet] PASSED [ 68%]
      tests/test_dir_fingerprint.py::TestDatasetFormatDetectionAndCrossMachineSurvival::test_cross_machine_copy_and_mtime_shift_identical_digest[_make_zarr_v2-zarr] PASSED [ 69%]
      tests/test_dir_fingerprint.py::TestDatasetFormatDetectionAndCrossMachineSurvival::test_dataset_formats_and_empty_directory PASSED [ 69%]
      tests/test_dir_fingerprint.py::TestDatasetFormatDetectionAndCrossMachineSurvival::test_cross_machine_copy_and_mtime_shift_identical_digest[_make_arrow_dataset-arrow] PASSED [ 70%]
      tests/test_dir_fingerprint.py::TestDatasetFormatDetectionAndCrossMachineSurvival::test_content_and_structure_mutation_sensitivity PASSED [ 70%]
      tests/test_dir_fingerprint.py::TestFileIoIntegrationAndLifecycle::test_stat_and_realpath_levels_zero_walk_and_lazy_import_fresh_subprocess PASSED [ 71%]
      tests/test_dir_fingerprint.py::TestFileIoIntegrationAndLifecycle::test_deferred_output_directory_fingerprinted_at_stop PASSED [ 71%]
      tests/test_dir_fingerprint.py::TestFileIoIntegrationAndLifecycle::test_disabled_config_and_zero_max_entries_zero_walk PASSED [ 72%]
      tests/test_dir_fingerprint.py::TestFileIoIntegrationAndLifecycle::test_verify_digest_dir_fingerprint_match_and_mismatch_and_counters[hash] PASSED [ 73%]
      tests/test_dir_fingerprint.py::TestFileIoIntegrationAndLifecycle::test_multi_file_directory_hashing_summary_counters_and_schema PASSED [ 73%]
      tests/test_dir_fingerprint.py::TestFileIoIntegrationAndLifecycle::test_verify_digest_disabled_and_over_budget_abort PASSED [ 74%]
      tests/test_dir_fingerprint.py::TestFileIoIntegrationAndLifecycle::test_repeated_registration_nested_edit_with_constant_root_mtime_and_dedup PASSED [ 74%]
      tests/test_dir_fingerprint.py::TestFileIoIntegrationAndLifecycle::test_verify_digest_dir_fingerprint_match_and_mismatch_and_counters[stat] PASSED [ 75%]
      tests/test_dir_fingerprint.py::TestSafetyEdgeCasesAndBoundsRoundTrip::test_symlink_loop_terminates_without_recursion PASSED [ 76%]
      tests/test_dir_fingerprint.py::TestSafetyEdgeCasesAndBoundsRoundTrip::test_unreadable_inner_subdirectory_fails_honestly_without_raising PASSED [ 76%]
      tests/test_dir_fingerprint.py::TestSafetyEdgeCasesAndBoundsRoundTrip::test_inner_file_changed_during_sampling_aborts_honestly PASSED [ 77%]
      tests/test_dir_fingerprint.py::TestSafetyEdgeCasesAndBoundsRoundTrip::test_spaces_tabs_structure_only_and_from_bounds_round_trip PASSED [ 77%]
      tests/test_dir_fingerprint.py::TestSafetyEdgeCasesAndBoundsRoundTrip::test_fifo_special_file_never_blocks_or_opens PASSED [ 78%]
      tests/test_dir_fingerprint.py::TestSafetyEdgeCasesAndBoundsRoundTrip::test_missing_and_regular_file_targets_return_unavailable PASSED [ 78%]
      tests/test_dir_fingerprint.py::TestDirectoryFingerprintEdgeCases::test_none_and_nul_paths_return_failed PASSED [ 79%]
      tests/test_dir_fingerprint.py::TestDirectoryFingerprintEdgeCases::test_bounded_scandir_top_k_determinism_and_max_depth_zero PASSED [ 80%]
      tests/test_dir_fingerprint.py::TestDirectoryFingerprintEdgeCases::test_bounded_scandir_honors_max_seconds_over_256_entries PASSED [ 80%]
      tests/test_dir_fingerprint.py::TestDirectoryFingerprintEdgeCases::test_sampled_entry_reported_as_symlink_returns_file_changed PASSED [ 81%]
      tests/test_dir_fingerprint.py::TestDirectoryFingerprintEdgeCases::test_queued_subdirectory_swapped_to_symlink_returns_file_changed PASSED [ 81%]
      tests/test_dir_fingerprint.py::TestDirectoryFingerprintEdgeCases::test_zero_content_sampled_reports_metadata_only_and_verify_digest_preserves_it PASSED [ 82%]
      tests/test_exec_cli.py::TestExecCliEndToEnd::test_exec_full_workflow_and_downstream_commands PASSED [ 83%]
      tests/test_exec_cli.py::TestExecCliEndToEnd::test_exec_file_level_sample_hash PASSED [ 83%]
      tests/test_exec_cli.py::TestExecCliHelp::test_run_help_preserves_python_import_mode_override PASSED [ 84%]
      tests/test_exec_cli.py::TestExecCliHelp::test_top_level_help_lists_exec_in_groups_and_commands PASSED [ 84%]
      tests/test_exec_cli.py::TestExecCliHelp::test_help_word_translations_for_exec PASSED [ 85%]
      tests/test_exec_cli.py::TestExecCliHelp::test_exec_help_documents_options_and_examples PASSED [ 85%]
      tests/test_exec_cli.py::TestExecExitCodesAndSignals::test_non_executable_file_exits_126_with_zero_runs PASSED [ 86%]
      tests/test_exec_cli.py::TestExecExitCodesAndSignals::test_invalid_arguments_exit_2_with_zero_runs[double-dash-only] PASSED [ 87%]
      tests/test_exec_cli.py::TestExecExitCodesAndSignals::test_posix_sigterm_forwarded_and_recorded PASSED [ 87%]
      tests/test_exec_cli.py::TestExecExitCodesAndSignals::test_directory_as_executable_exits_126_with_zero_runs PASSED [ 88%]
      tests/test_exec_cli.py::TestExecExitCodesAndSignals::test_invalid_arguments_exit_2_with_zero_runs[interval-nan] PASSED [ 88%]
      tests/test_exec_cli.py::TestExecExitCodesAndSignals::test_invalid_arguments_exit_2_with_zero_runs[interval-zero] PASSED [ 89%]
      tests/test_exec_cli.py::TestExecExitCodesAndSignals::test_invalid_arguments_exit_2_with_zero_runs[blank-output] PASSED [ 90%]
      tests/test_exec_cli.py::TestExecExitCodesAndSignals::test_child_nonzero_exit_code_propagated PASSED [ 90%]
      tests/test_exec_cli.py::TestExecExitCodesAndSignals::test_invalid_arguments_exit_2_with_zero_runs[interval-inf] PASSED [ 91%]
      tests/test_exec_cli.py::TestExecExitCodesAndSignals::test_invalid_arguments_exit_2_with_zero_runs[empty-output] PASSED [ 91%]
      tests/test_exec_cli.py::TestExecExitCodesAndSignals::test_invalid_arguments_exit_2_with_zero_runs[empty-input] PASSED [ 92%]
      tests/test_exec_cli.py::TestExecExitCodesAndSignals::test_invalid_arguments_exit_2_with_zero_runs[missing-cmd] PASSED [ 92%]
      tests/test_exec_cli.py::TestExecExitCodesAndSignals::test_missing_executable_exits_127_with_zero_runs PASSED [ 93%]
      tests/test_exec_cli.py::TestExecExitCodesAndSignals::test_invalid_arguments_exit_2_with_zero_runs[blank-input] PASSED [ 94%]
      tests/test_exec_cli.py::TestExecExitCodesAndSignals::test_invalid_arguments_exit_2_with_zero_runs[interval-neg] PASSED [ 94%]
      tests/test_exec_cli.py::TestExecLockOnlyRerun::test_lock_only_exec_rerun_without_sys_argv_no_py_suffix PASSED [ 95%]
      tests/test_exec_cli.py::TestExecLockOnlyRerun::test_lock_only_python_rerun_preserved PASSED [ 95%]
      tests/test_exec_cli.py::TestExecLockOnlyRerun::test_lock_only_exec_rerun_with_sys_argv PASSED [ 96%]
      tests/test_exec_cli.py::TestExecLockOnlyRerun::test_lock_only_exec_rerun_without_script_falls_back_to_placeholder PASSED [ 97%]
      tests/test_exec_cli.py::TestExecParentRunIdGuard::test_python_child_importing_pubrun_creates_single_run PASSED [ 97%]
      tests/test_exec_cli.py::TestExecParentRunIdGuard::test_nested_pubrun_exec_with_flag_creates_linked_child_run PASSED [ 98%]
      tests/test_exec_cli.py::TestExecParentRunIdGuard::test_nested_pubrun_exec_default_warns_and_creates_one_run PASSED [ 98%]
      tests/test_exec_cli.py::TestExecChildFlagPreservation::test_child_flags_forwarded_verbatim PASSED [ 99%]
      tests/test_exec_cli.py::TestExecChildFlagPreservation::test_preprocess_argv_does_not_rewrite_exec_double_dash_help PASSED [100%]

      ============================= 171 passed in 26.81s =============================
      ```
    - (2) Subprocess run blocking `jsonschema` via `sys.meta_path` and clearing `sys.modules` before `pytest.main(["tests/test_bundle_export.py", "tests/test_bundle_redact.py", "tests/test_dir_fingerprint.py", "tests/test_exec_cli.py", "-v", "-rs"])` (exit code `0`; `117 passed, 54 skipped`):
      ```text
      collected 171 items

      tests/test_bundle_export.py::test_single_run_export_and_verify_roundtrip[False-zip] SKIPPED [  0%]
      tests/test_bundle_export.py::test_single_run_export_and_verify_roundtrip[False-tar.gz] SKIPPED [  1%]
      tests/test_bundle_export.py::test_single_run_export_and_verify_roundtrip[True-zip] SKIPPED [  1%]
      tests/test_bundle_export.py::test_single_run_export_and_verify_roundtrip[True-tar.gz] SKIPPED [  2%]
      tests/test_bundle_export.py::test_multi_run_colliding_run_id_and_no_events_option PASSED [  2%]
      tests/test_bundle_export.py::test_parent_meta_ref_hydration_strips_is_hydrated_and_scrubs_both_hosts SKIPPED [  3%]
      ... (all 171 items collected; 117 passed, 54 skipped, 0 failed, 0 errors) ...

      =========================== short test summary info ============================
      SKIPPED [4] tests/test_bundle_export.py:309: could not import 'jsonschema': blocked jsonschema for test
      SKIPPED [1] tests/test_bundle_export.py:428: could not import 'jsonschema': blocked jsonschema for test
      SKIPPED [1] tests/test_bundle_export.py:1287: could not import 'jsonschema': blocked jsonschema for test
      SKIPPED [1] tests/test_bundle_redact.py:393: could not import 'jsonschema': blocked jsonschema for test
      SKIPPED [1] tests/test_bundle_redact.py:468: could not import 'jsonschema': blocked jsonschema for test
      SKIPPED [5] tests/test_bundle_redact.py:482: could not import 'jsonschema': blocked jsonschema for test
      SKIPPED [4] tests/test_bundle_redact.py:713: could not import 'jsonschema': blocked jsonschema for test
      SKIPPED [1] tests/test_bundle_redact.py:729: could not import 'jsonschema': blocked jsonschema for test
      SKIPPED [12] tests/test_bundle_redact.py:859: could not import 'jsonschema': blocked jsonschema for test
      SKIPPED [7] tests/test_bundle_redact.py:899: could not import 'jsonschema': blocked jsonschema for test
      SKIPPED [5] tests/test_bundle_redact.py:937: could not import 'jsonschema': blocked jsonschema for test
      SKIPPED [1] tests/test_bundle_redact.py:964: could not import 'jsonschema': blocked jsonschema for test
      SKIPPED [1] tests/test_bundle_redact.py:989: could not import 'jsonschema': blocked jsonschema for test
      SKIPPED [9] tests/test_dir_fingerprint.py:43: could not import 'jsonschema': blocked jsonschema for test
      SKIPPED [1] tests/test_exec_cli.py:144: could not import 'jsonschema': blocked jsonschema for test
      ======================= 117 passed, 54 skipped in 7.08s ========================
      ```
  - Result: pass

- [x] V-02 validates E-02
  - Required evidence: (1) Paste output of `python -m pytest tests/test_reconcile_cli.py tests/test_reconcile_core.py tests/test_reconcile_local.py tests/test_reconcile_slurm.py -v -p randomly` showing exit code `0` and zero `jsonschema`-related skips (zero skips on Linux/macOS with symlink support; report any platform/symlink skips as skipped) with `jsonschema` installed. (2) Paste output of a subprocess Python run that blocks `jsonschema` via a `sys.meta_path` blocker and clears any `jsonschema` entries in `sys.modules` before invoking `pytest.main(["tests/test_reconcile_cli.py", "tests/test_reconcile_core.py", "tests/test_reconcile_local.py", "tests/test_reconcile_slurm.py", "-v"])`, showing exit code `0`, `0` failures, `0` collection/runtime errors, `passed > 0` (non-schema tests ran), and `skipped > 0` (schema-dependent tests skipped cleanly via `importorskip`).
  - Observed evidence: Both normal (`167 passed, 1 skipped` where the 1 skip is a Windows-only platform test and `0` `jsonschema` skips, exit code `0`) and blocked-`jsonschema` (`151 passed, 17 skipped`, `0` failures, `0` errors, exit code `0`) runs passed.
    - (1) Command: `python -m pytest tests/test_reconcile_cli.py tests/test_reconcile_core.py tests/test_reconcile_local.py tests/test_reconcile_slurm.py -v -p randomly` (exit code `0`, `--randomly-seed=1316098093`, `jsonschema` 4.26.0 installed; 1 platform skip: `tests/test_reconcile_core.py::TestWindowsCaseInsensitiveRunDirKeys::test_norm_nonresolving_native_windows_case_and_separators`, zero `jsonschema` skips):
      ```text
      collected 168 items

      tests/test_reconcile_core.py::TestHostPathImportIsolation::test_bare_import_pubrun_never_imports_pubrun_reconcile PASSED [  0%]
      tests/test_reconcile_core.py::TestHostPathImportIsolation::test_register_adapter_holds_default_registry_lock PASSED [  1%]
      tests/test_reconcile_core.py::TestHostPathImportIsolation::test_reconcile_subpackage_exports_expected_public_api PASSED [  1%]
      tests/test_reconcile_core.py::TestManifestPrefetchDeduplication::test_reconcile_runs_reads_unfinalized_manifest_once_and_isolates_subsequent_locked_run PASSED [  2%]
      tests/test_reconcile_core.py::TestLinuxLockIdentityCapture::test_cgroup_v2_and_boot_id_capture_with_leading_slash PASSED [  2%]
      tests/test_reconcile_core.py::TestLinuxLockIdentityCapture::test_mountinfo_fallback_for_non_default_cgroup2_mount PASSED [  3%]
      tests/test_reconcile_core.py::TestLinuxLockIdentityCapture::test_run_lock_captures_linux_identity_and_never_writes_to_manifest PASSED [  4%]
      tests/test_reconcile_core.py::TestLinuxLockIdentityCapture::test_non_linux_platforms_return_empty_dict[win32] PASSED [  4%]
      tests/test_reconcile_core.py::TestLinuxLockIdentityCapture::test_cgroup_v2_without_readable_counters_still_records_path PASSED [  5%]
      tests/test_reconcile_core.py::TestLinuxLockIdentityCapture::test_cgroup_v1_and_hybrid_v1_v2_fallback PASSED [  5%]
      tests/test_reconcile_core.py::TestLinuxLockIdentityCapture::test_path_traversal_and_nul_bytes_are_rejected PASSED [  6%]
      tests/test_reconcile_core.py::TestLinuxLockIdentityCapture::test_non_linux_platforms_return_empty_dict[darwin] PASSED [  7%]
      tests/test_reconcile_core.py::TestWindowsCaseInsensitiveRunDirKeys::test_reconcile_runs_dedupes_case_variants_under_simulated_windows PASSED [  7%]
      tests/test_reconcile_core.py::TestWindowsCaseInsensitiveRunDirKeys::test_lookup_observation_matches_case_variant_under_simulated_windows PASSED [  8%]
      tests/test_reconcile_core.py::TestWindowsCaseInsensitiveRunDirKeys::test_reconcile_runs_keeps_case_variants_distinct_on_posix PASSED [  8%]
      tests/test_reconcile_core.py::TestWindowsCaseInsensitiveRunDirKeys::test_norm_nonresolving_native_windows_case_and_separators SKIPPED [  9%]
      tests/test_reconcile_core.py::TestReconciliationSchemaAndBuilder::test_schema_rejects_invalid_records[<lambda>8] PASSED [ 10%]
      tests/test_reconcile_core.py::TestReconciliationSchemaAndBuilder::test_schema_rejects_invalid_records[<lambda>9] PASSED [ 10%]
      tests/test_reconcile_core.py::TestReconciliationSchemaAndBuilder::test_schema_rejects_invalid_records[<lambda>3] PASSED [ 11%]
      tests/test_reconcile_core.py::TestReconciliationSchemaAndBuilder::test_schema_rejects_invalid_records[<lambda>2] PASSED [ 11%]
      tests/test_reconcile_core.py::TestReconciliationSchemaAndBuilder::test_builder_strips_ansi_control_redacts_secrets_and_caps_detail_after_redaction PASSED [ 12%]
      tests/test_reconcile_core.py::TestReconciliationSchemaAndBuilder::test_schema_rejects_invalid_records[<lambda>0] PASSED [ 13%]
      tests/test_reconcile_core.py::TestReconciliationSchemaAndBuilder::test_schema_is_valid_draft_2020_12_and_accepts_local_and_slurm_records PASSED [ 13%]
      tests/test_reconcile_core.py::TestReconciliationSchemaAndBuilder::test_schema_rejects_invalid_records[<lambda>1] PASSED [ 14%]
      tests/test_reconcile_core.py::TestReconciliationSchemaAndBuilder::test_schema_rejects_invalid_records[<lambda>4] PASSED [ 14%]
      tests/test_reconcile_core.py::TestReconciliationSchemaAndBuilder::test_builder_rejects_bools_ranges_non_terminal_and_non_dict_evidence PASSED [ 15%]
      tests/test_reconcile_core.py::TestReconciliationSchemaAndBuilder::test_schema_rejects_invalid_records[<lambda>5] PASSED [ 16%]
      tests/test_reconcile_core.py::TestReconciliationSchemaAndBuilder::test_schema_rejects_invalid_records[<lambda>7] PASSED [ 16%]
      tests/test_reconcile_core.py::TestReconciliationSchemaAndBuilder::test_builder_normalizes_non_json_evidence_values_and_mixed_keys PASSED [ 17%]
      tests/test_reconcile_core.py::TestReconciliationSchemaAndBuilder::test_schema_rejects_invalid_records[<lambda>6] PASSED [ 17%]
      tests/test_reconcile_core.py::TestReconciliationEngineAndRegistry::test_candidate_from_run_dir_legacy_slurm_env_and_scheduler_precedence[dict_form_array_job_id_stripped] PASSED [ 18%]
      tests/test_reconcile_core.py::TestReconciliationEngineAndRegistry::test_engine_isolates_adapter_exceptions_without_aborting PASSED [ 19%]
      tests/test_reconcile_core.py::TestReconciliationEngineAndRegistry::test_candidate_from_run_dir_legacy_slurm_env_and_scheduler_precedence[list_form_non_dict_redacted_and_name_only] PASSED [ 19%]
      tests/test_reconcile_core.py::TestReconciliationEngineAndRegistry::test_registry_validation_replace_unregister_and_entry_points PASSED [ 20%]
      tests/test_reconcile_core.py::TestReconciliationEngineAndRegistry::test_engine_handles_symlinked_run_dir_dangling_and_malformed_sidecars PASSED [ 20%]
      tests/test_reconcile_core.py::TestReconciliationEngineAndRegistry::test_in_band_finalization_during_adapter_work_skips_sidecar_write PASSED [ 21%]
      tests/test_reconcile_core.py::TestReconciliationEngineAndRegistry::test_candidate_from_run_dir_legacy_slurm_env_and_scheduler_precedence[list_form_whitespace_job_id] PASSED [ 22%]
      tests/test_reconcile_core.py::TestReconciliationEngineAndRegistry::test_engine_refuses_sidecar_missing_adapter_without_calling_adapters PASSED [ 22%]
      tests/test_reconcile_core.py::TestReconciliationEngineAndRegistry::test_manifest_never_mutated_and_lock_only_creates_no_manifest PASSED [ 23%]
      tests/test_reconcile_core.py::TestReconciliationEngineAndRegistry::test_candidate_from_run_dir_legacy_slurm_env_and_scheduler_precedence[manifest_scheduler_precedence_over_env] PASSED [ 23%]
      tests/test_reconcile_core.py::TestReconciliationEngineAndRegistry::test_unserializable_evidence_type_error_is_isolated_per_run PASSED [ 24%]
      tests/test_reconcile_core.py::TestReconciliationEngineAndRegistry::test_already_reconciled_finalized_and_empty_dirs_make_zero_adapter_calls PASSED [ 25%]
      tests/test_reconcile_core.py::TestReconciliationEngineAndRegistry::test_stale_lock_with_finalized_manifest_skips_reconciliation PASSED [ 25%]
      tests/test_reconcile_core.py::TestReconciliationEngineAndRegistry::test_engine_handles_concurrent_file_exists_race_valid_and_invalid PASSED [ 26%]
      tests/test_reconcile_core.py::TestReconciliationEngineAndRegistry::test_candidate_from_run_dir_extracts_exec_executable_basename PASSED [ 26%]
      tests/test_reconcile_core.py::TestReconciliationEngineAndRegistry::test_candidate_from_run_dir_extracts_lock_manifest_and_legacy_slurm PASSED [ 27%]
      tests/test_reconcile_core.py::TestReconciliationEngineAndRegistry::test_candidate_from_run_dir_legacy_slurm_env_and_scheduler_precedence[lock_scheduler_precedence_over_env] PASSED [ 27%]
      tests/test_reconcile_core.py::TestReconciliationEngineAndRegistry::test_engine_refuses_sidecar_with_invalid_confidence_without_overwriting PASSED [ 28%]
      tests/test_reconcile_core.py::TestReconciliationEngineAndRegistry::test_priority_dispatch_fallthrough_still_running_and_adapters_used PASSED [ 29%]
      tests/test_reconcile_core.py::TestReconciliationEngineAndRegistry::test_candidate_from_run_dir_legacy_slurm_env_and_scheduler_precedence[variables_as_string] PASSED [ 29%]
      tests/test_reconcile_core.py::TestReconciliationEngineAndRegistry::test_candidate_from_run_dir_legacy_slurm_env_and_scheduler_precedence[dict_form_plain_and_wrapped] PASSED [ 30%]
      tests/test_reconcile_core.py::TestSidecarWriteOnceAndSymlinks::test_load_reconciliation_rejects_invalid_payloads_safely PASSED [ 30%]
      tests/test_reconcile_core.py::TestSidecarWriteOnceAndSymlinks::test_write_and_load_refuse_symlinks_and_dangling_symlinks PASSED [ 31%]
      tests/test_reconcile_core.py::TestSidecarWriteOnceAndSymlinks::test_write_exclusive_fallback_cleans_up_partial_file_on_write_error PASSED [ 32%]
      tests/test_reconcile_core.py::TestSidecarWriteOnceAndSymlinks::test_write_rejects_non_dict_and_non_directory PASSED [ 32%]
      tests/test_reconcile_core.py::TestSidecarWriteOnceAndSymlinks::test_load_reconciliation_rejects_missing_or_malformed_adapter_and_reason PASSED [ 33%]
      tests/test_reconcile_core.py::TestSidecarWriteOnceAndSymlinks::test_write_once_immutability_and_load_roundtrip PASSED [ 33%]
      tests/test_reconcile_core.py::TestSidecarWriteOnceAndSymlinks::test_write_falls_back_to_o_creat_o_excl_when_os_link_unsupported[18] PASSED [ 34%]
      tests/test_reconcile_core.py::TestSidecarWriteOnceAndSymlinks::test_write_falls_back_to_o_creat_o_excl_when_os_link_unsupported[1] PASSED [ 35%]
      tests/test_reconcile_core.py::TestSidecarWriteOnceAndSymlinks::test_load_reconciliation_rejects_missing_or_invalid_confidence_and_detail PASSED [ 35%]
      tests/test_reconcile_local.py::TestLivenessAndPidRecycling::test_dead_pid_does_not_call_is_same_process PASSED [ 36%]
      tests/test_reconcile_local.py::TestLivenessAndPidRecycling::test_live_matching_process_emits_non_terminal_and_writes_no_sidecar PASSED [ 36%]
      tests/test_reconcile_local.py::TestLivenessAndPidRecycling::test_recycled_pid_with_cgroup_oom_delta_classifies_oom_killed PASSED [ 37%]
      tests/test_reconcile_local.py::TestLivenessAndPidRecycling::test_recycled_pid_without_oom_classifies_process_missing PASSED [ 38%]
      tests/test_reconcile_local.py::TestLinuxCgroupOomDetection::test_cgroup_v2_oom_kill_delta_and_privacy_hygiene PASSED [ 38%]
      tests/test_reconcile_local.py::TestLinuxCgroupOomDetection::test_cgroup_traversal_symlinks_and_deleted_dir_degrade_safely PASSED [ 39%]
      tests/test_reconcile_local.py::TestLinuxCgroupOomDetection::test_cgroup_v2_without_baseline_emits_medium_confidence_with_caveat[oom 1\noom_kill 0\noom_group_kill 1\n] PASSED [ 39%]
      tests/test_reconcile_local.py::TestLinuxCgroupOomDetection::test_bool_cgroup_version_does_not_alias_cgroup_v1 PASSED [ 40%]
      tests/test_reconcile_local.py::TestLinuxCgroupOomDetection::test_cgroup_v2_oom_group_kill_delta_emits_high_confidence PASSED [ 41%]
      tests/test_reconcile_local.py::TestLinuxCgroupOomDetection::test_mountinfo_fallback_with_optional_fields_and_escaped_spaces PASSED [ 41%]
      tests/test_reconcile_local.py::TestLinuxCgroupOomDetection::test_cgroup_v1_oom_control_exact_key_matching PASSED [ 42%]
      tests/test_reconcile_local.py::TestLinuxCgroupOomDetection::test_cgroup_v2_without_baseline_emits_medium_confidence_with_caveat[oom 2\noom_kill 2\noom_group_kill 0\n] PASSED [ 42%]
      tests/test_reconcile_local.py::TestLinuxCgroupOomDetection::test_root_cgroup_path_resolves_to_mount_root PASSED [ 43%]
      tests/test_reconcile_local.py::TestNonLinuxPlatforms::test_non_linux_skips_proc_and_cgroup_reads[win32] PASSED [ 44%]
      tests/test_reconcile_local.py::TestNonLinuxPlatforms::test_non_linux_skips_proc_and_cgroup_reads[darwin] PASSED [ 44%]
      tests/test_reconcile_local.py::TestHostRebootDetection::test_boot_id_mismatch_beats_recycled_live_pid_and_hides_uuid PASSED [ 45%]
      tests/test_reconcile_local.py::TestHostRebootDetection::test_btime_fallback_when_proc_boot_id_unreadable PASSED [ 45%]
      tests/test_reconcile_local.py::TestHostRebootDetection::test_boot_id_mismatch_succeeds_even_without_pid PASSED [ 46%]
      tests/test_reconcile_local.py::TestHostRebootDetection::test_btime_fallback_triggers_outside_jitter_and_respects_5s_window PASSED [ 47%]
      tests/test_reconcile_local.py::TestProtocolAndHostFiltering::test_can_handle_host_and_identity_rules PASSED [ 47%]
      tests/test_reconcile_local.py::TestProtocolAndHostFiltering::test_protocol_compliance_and_priority PASSED [ 48%]
      tests/test_reconcile_local.py::TestProtocolAndHostFiltering::test_empty_batch_skips_hostname_lookup PASSED [ 48%]
      tests/test_reconcile_local.py::TestProtocolAndHostFiltering::test_direct_reconcile_batch_guard_skips_remote_host PASSED [ 49%]
      tests/test_reconcile_local.py::TestProtocolAndHostFiltering::test_missing_pid_with_matching_boot_id_leaves_unresolved_with_warning PASSED [ 50%]
      tests/test_reconcile_local.py::TestProtocolAndHostFiltering::test_scalar_validators_reject_bools_and_non_finite PASSED [ 50%]
      tests/test_reconcile_local.py::TestEndToEndPersistenceAndIsolation::test_host_path_import_isolation_and_no_autostart PASSED [ 51%]
      tests/test_reconcile_local.py::TestEndToEndPersistenceAndIsolation::test_reconcile_runs_persists_schema_valid_sidecars_and_preserves_manifest PASSED [ 51%]
      tests/test_reconcile_slurm.py::TestSlurmStateMappingsAndMultiRowAggregation::test_all_terminal_state_mappings_and_uid_username_stripping PASSED [ 52%]
      tests/test_reconcile_slurm.py::TestSlurmStateMappingsAndMultiRowAggregation::test_completed_nonzero_step_oom_and_derived_exit_code_fallbacks PASSED [ 52%]
      tests/test_reconcile_slurm.py::TestSlurmStateMappingsAndMultiRowAggregation::test_sacct_multi_row_step_oom_elevation_max_rss_and_job_id_raw PASSED [ 53%]
      tests/test_reconcile_slurm.py::TestSlurmHelpers::test_extract_slurm_query_ids_rejects_invalid_and_non_slurm[scheduler12] PASSED [ 54%]
      tests/test_reconcile_slurm.py::TestSlurmHelpers::test_chunk_ids_deduplicates_preserves_order_and_enforces_bounds PASSED [ 54%]
      tests/test_reconcile_slurm.py::TestSlurmHelpers::test_extract_slurm_query_ids_array_canonical_and_aliases PASSED [ 55%]
      tests/test_reconcile_slurm.py::TestSlurmHelpers::test_sanitize_and_normalize_slurm_state PASSED [ 55%]
      tests/test_reconcile_slurm.py::TestSlurmHelpers::test_extract_slurm_query_ids_rejects_invalid_and_non_slurm[scheduler13] PASSED [ 56%]
      tests/test_reconcile_slurm.py::TestSlurmHelpers::test_extract_slurm_query_ids_rejects_invalid_and_non_slurm[scheduler9] PASSED [ 57%]
      tests/test_reconcile_slurm.py::TestSlurmHelpers::test_parse_slurm_timestamp_utc_python38_formats PASSED [ 57%]
      tests/test_reconcile_slurm.py::TestSlurmHelpers::test_extract_slurm_query_ids_rejects_invalid_and_non_slurm[scheduler11] PASSED [ 58%]
      tests/test_reconcile_slurm.py::TestSlurmHelpers::test_parse_slurm_memory_bytes PASSED [ 58%]
      tests/test_reconcile_slurm.py::TestSlurmHelpers::test_extract_slurm_query_ids_rejects_invalid_and_non_slurm[scheduler10] PASSED [ 59%]
      tests/test_reconcile_slurm.py::TestSlurmHelpers::test_extract_slurm_query_ids_rejects_invalid_and_non_slurm[scheduler8] PASSED [ 60%]
      tests/test_reconcile_slurm.py::TestSlurmHelpers::test_extract_slurm_query_ids_rejects_invalid_and_non_slurm[scheduler14] PASSED [ 60%]
      tests/test_reconcile_slurm.py::TestSlurmHelpers::test_extract_slurm_query_ids_rejects_invalid_and_non_slurm[None] PASSED [ 61%]
      tests/test_reconcile_slurm.py::TestSlurmHelpers::test_map_slurm_state_active_terminal_and_unknown PASSED [ 61%]
      tests/test_reconcile_slurm.py::TestSlurmHelpers::test_extract_slurm_query_ids_rejects_invalid_and_non_slurm[scheduler5] PASSED [ 62%]
      tests/test_reconcile_slurm.py::TestSlurmHelpers::test_extract_slurm_query_ids_rejects_invalid_and_non_slurm[scheduler4] PASSED [ 63%]
      tests/test_reconcile_slurm.py::TestSlurmHelpers::test_extract_slurm_query_ids_rejects_invalid_and_non_slurm[scheduler6] PASSED [ 63%]
      tests/test_reconcile_slurm.py::TestSlurmHelpers::test_extract_slurm_query_ids_rejects_invalid_and_non_slurm[scheduler7] PASSED [ 64%]
      tests/test_reconcile_slurm.py::TestSlurmHelpers::test_parse_slurm_exit_code PASSED [ 64%]
      tests/test_reconcile_slurm.py::TestSlurmHelpers::test_extract_slurm_query_ids_rejects_invalid_and_non_slurm[scheduler2] PASSED [ 65%]
      tests/test_reconcile_slurm.py::TestSlurmHelpers::test_extract_slurm_query_ids_rejects_invalid_and_non_slurm[scheduler3] PASSED [ 66%]
      tests/test_reconcile_slurm.py::TestSlurmHelpers::test_extract_slurm_query_ids_rejects_invalid_and_non_slurm[scheduler1] PASSED [ 66%]
      tests/test_reconcile_slurm.py::TestSlurmAdapterConstructor::test_rejects_invalid_timeouts[15] PASSED [ 67%]
      tests/test_reconcile_slurm.py::TestSlurmAdapterConstructor::test_rejects_invalid_batch_sizes[False] PASSED [ 67%]
      tests/test_reconcile_slurm.py::TestSlurmAdapterConstructor::test_defaults_and_protocol_conformance PASSED [ 68%]
      tests/test_reconcile_slurm.py::TestSlurmAdapterConstructor::test_rejects_invalid_timeouts[0.0] PASSED [ 69%]
      tests/test_reconcile_slurm.py::TestSlurmAdapterConstructor::test_accepts_valid_batch_sizes[1] PASSED [ 69%]
      tests/test_reconcile_slurm.py::TestSlurmAdapterConstructor::test_accepts_valid_timeouts[60] PASSED [ 70%]
      tests/test_reconcile_slurm.py::TestSlurmAdapterConstructor::test_rejects_invalid_timeouts[inf] PASSED [ 70%]
      tests/test_reconcile_slurm.py::TestSlurmAdapterConstructor::test_rejects_invalid_timeouts[True] PASSED [ 71%]
      tests/test_reconcile_slurm.py::TestSlurmAdapterConstructor::test_rejects_invalid_batch_sizes[10.5] PASSED [ 72%]
      tests/test_reconcile_slurm.py::TestSlurmAdapterConstructor::test_rejects_invalid_batch_sizes[200] PASSED [ 72%]
      tests/test_reconcile_slurm.py::TestSlurmAdapterConstructor::test_accepts_valid_timeouts[1] PASSED [ 73%]
      tests/test_reconcile_slurm.py::TestSlurmAdapterConstructor::test_rejects_invalid_batch_sizes[201] PASSED [ 73%]
      tests/test_reconcile_slurm.py::TestSlurmAdapterConstructor::test_rejects_invalid_timeouts[0] PASSED [ 74%]
      tests/test_reconcile_slurm.py::TestSlurmAdapterConstructor::test_accepts_valid_timeouts[15.0] PASSED [ 75%]
      tests/test_reconcile_slurm.py::TestSlurmAdapterConstructor::test_rejects_invalid_timeouts[nan] PASSED [ 75%]
      tests/test_reconcile_slurm.py::TestSlurmAdapterConstructor::test_rejects_invalid_timeouts[-inf] PASSED [ 76%]
      tests/test_reconcile_slurm.py::TestSlurmAdapterConstructor::test_rejects_invalid_batch_sizes[0] PASSED [ 76%]
      tests/test_reconcile_slurm.py::TestSlurmAdapterConstructor::test_rejects_invalid_timeouts[False] PASSED [ 77%]
      tests/test_reconcile_slurm.py::TestSlurmAdapterConstructor::test_rejects_invalid_batch_sizes[-1] PASSED [ 77%]
      tests/test_reconcile_slurm.py::TestSlurmAdapterConstructor::test_rejects_invalid_timeouts[-1.0] PASSED [ 78%]
      tests/test_reconcile_slurm.py::TestSlurmAdapterConstructor::test_accepts_valid_batch_sizes[50] PASSED [ 79%]
      tests/test_reconcile_slurm.py::TestSlurmAdapterConstructor::test_accepts_valid_batch_sizes[200] PASSED [ 79%]
      tests/test_reconcile_slurm.py::TestSlurmAdapterConstructor::test_accepts_valid_timeouts[0.1] PASSED [ 80%]
      tests/test_reconcile_slurm.py::TestSlurmAdapterConstructor::test_rejects_invalid_batch_sizes[True] PASSED [ 80%]
      tests/test_reconcile_slurm.py::TestSlurmBatchingAndTwoPhaseFlow::test_squeue_terminal_fallback_when_sacct_unavailable PASSED [ 81%]
      tests/test_reconcile_slurm.py::TestSlurmBatchingAndTwoPhaseFlow::test_450_unique_jobs_with_shared_job_fanout_capped_at_200_per_call PASSED [ 82%]
      tests/test_reconcile_slurm.py::TestSlurmBatchingAndTwoPhaseFlow::test_injection_rejection_and_non_slurm_skipping PASSED [ 82%]
      tests/test_reconcile_slurm.py::TestSlurmBatchingAndTwoPhaseFlow::test_squeue_terminal_fallback_when_sacct_returns_only_extern_row PASSED [ 83%]
      tests/test_reconcile_slurm.py::TestSlurmBatchingAndTwoPhaseFlow::test_two_phase_squeue_active_excluded_from_sacct_and_invalid_job_id_benign PASSED [ 83%]
      tests/test_reconcile_slurm.py::TestSlurmBatchingAndTwoPhaseFlow::test_sacct_extern_only_without_squeue_row_leaves_unresolved_without_warning PASSED [ 84%]
      tests/test_reconcile_slurm.py::TestSlurmTimestampsEnvAndFailures::test_slurm_cmd_env_strips_squeue_and_sacct_vars_and_pins_time_format PASSED [ 85%]
      tests/test_reconcile_slurm.py::TestSlurmTimestampsEnvAndFailures::test_non_utf8_squeue_output_is_decoded_with_replacement PASSED [ 85%]
      tests/test_reconcile_slurm.py::TestSlurmTimestampsEnvAndFailures::test_timeout_and_nonzero_sacct_error_degrade_non_fatally PASSED [ 86%]
      tests/test_reconcile_slurm.py::TestSlurmTimestampsEnvAndFailures::test_missing_binaries_explicit_and_via_which PASSED [ 86%]
      tests/test_reconcile_slurm.py::TestSlurmTimestampsEnvAndFailures::test_non_utf8_sacct_output_is_decoded_with_replacement PASSED [ 87%]
      tests/test_reconcile_slurm.py::TestSlurmTimestampsEnvAndFailures::test_squeue_unexpected_error_and_sacct_timeout_fallback PASSED [ 88%]
      tests/test_reconcile_slurm.py::TestSlurmTimestampsEnvAndFailures::test_oserror_stops_remaining_chunks_and_malformed_lines_are_ignored PASSED [ 88%]
      tests/test_reconcile_slurm.py::TestSlurmTimestampsEnvAndFailures::test_utc_timestamps_elapsed_raw_fallback_and_disable_spy_hook PASSED [ 89%]
      tests/test_reconcile_slurm.py::TestSlurmEndToEndPersistence::test_reconcile_runs_writes_schema_valid_sidecar_without_mutating_manifest PASSED [ 89%]
      tests/test_reconcile_cli.py::TestDefaultAdapterWiring::test_custom_override_registered_before_first_get_default_registry_preserved PASSED [ 90%]
      tests/test_reconcile_cli.py::TestDefaultAdapterWiring::test_default_registry_order_unregister_persistence_and_override PASSED [ 91%]
      tests/test_reconcile_cli.py::TestDefaultAdapterWiring::test_reconcile_package_reexports_builtin_adapters PASSED [ 91%]
      tests/test_reconcile_cli.py::TestSlurmReconcileEndToEnd::test_missing_slurm_binaries_routes_warning_to_stderr_and_keeps_stdout_valid_json PASSED [ 92%]
      tests/test_reconcile_cli.py::TestSlurmReconcileEndToEnd::test_slurm_job_filter_oom_reconcile_and_grouped_rollup PASSED [ 92%]
      tests/test_reconcile_cli.py::TestAllRootsFallbackAndSingleRun::test_single_run_reconcile_touches_only_target_run PASSED [ 93%]
      tests/test_reconcile_cli.py::TestAllRootsFallbackAndSingleRun::test_all_roots_batches_across_roots_and_empty_local_does_not_fallback PASSED [ 94%]
      tests/test_reconcile_cli.py::TestLocalReconcileEndToEnd::test_local_dead_lock_and_running_manifest_reconcile_immutably_and_idempotently PASSED [ 94%]
      tests/test_reconcile_cli.py::TestRunInfoReconciliationSidecar::test_auto_close_helpers_refuse_reconciled_runs PASSED [ 95%]
      tests/test_reconcile_cli.py::TestRunInfoReconciliationSidecar::test_ansi_stripping_and_zero_dim_in_verbose_and_inspect PASSED [ 95%]
      tests/test_reconcile_cli.py::TestRunInfoReconciliationSidecar::test_inband_finalized_manifest_wins_over_sidecar PASSED [ 96%]
      tests/test_reconcile_cli.py::TestRunInfoReconciliationSidecar::test_rejects_non_terminal_and_symlinked_sidecars_without_raising PASSED [ 97%]
      tests/test_reconcile_cli.py::TestRunInfoReconciliationSidecar::test_remote_lock_reconciled_timing_semantics_populated_and_cleared PASSED [ 97%]
      tests/test_reconcile_cli.py::TestCliHelpIsolationAndFailClosed::test_plain_status_never_imports_reconcile_or_invokes_slurm_or_writes_sidecar PASSED [ 98%]
      tests/test_reconcile_cli.py::TestCliHelpIsolationAndFailClosed::test_status_help_lists_reconcile_flag PASSED [ 98%]
      tests/test_reconcile_cli.py::TestCliHelpIsolationAndFailClosed::test_host_path_isolation_import_pubrun_and_stop_never_imports_reconcile PASSED [ 99%]
      tests/test_reconcile_cli.py::TestCliHelpIsolationAndFailClosed::test_invalid_cli_filter_fails_closed_before_writing_sidecars PASSED [100%]

      ======================== 167 passed, 1 skipped in 7.01s ========================
      ```
    - (2) Subprocess run blocking `jsonschema` via `sys.meta_path` and clearing `sys.modules` before `pytest.main(["tests/test_reconcile_cli.py", "tests/test_reconcile_core.py", "tests/test_reconcile_local.py", "tests/test_reconcile_slurm.py", "-v", "-rs"])` (exit code `0`; `151 passed, 17 skipped`, where 16 skipped via `pytest.importorskip("jsonschema")` and 1 is the Windows-only platform skip):
      ```text
      collected 168 items

      tests/test_reconcile_cli.py::TestDefaultAdapterWiring::test_reconcile_package_reexports_builtin_adapters PASSED [  0%]
      tests/test_reconcile_cli.py::TestLocalReconcileEndToEnd::test_local_dead_lock_and_running_manifest_reconcile_immutably_and_idempotently SKIPPED [  7%]
      tests/test_reconcile_cli.py::TestSlurmReconcileEndToEnd::test_slurm_job_filter_oom_reconcile_and_grouped_rollup SKIPPED [  8%]
      ... (all 168 items collected; 151 passed, 17 skipped, 0 failed, 0 errors) ...

      =========================== short test summary info ============================
      SKIPPED [1] tests/test_reconcile_cli.py:669: could not import 'jsonschema': blocked jsonschema for test
      SKIPPED [1] tests/test_reconcile_cli.py:767: could not import 'jsonschema': blocked jsonschema for test
      SKIPPED [1] tests/test_reconcile_core.py:100: could not import 'jsonschema': blocked jsonschema for test
      SKIPPED [10] tests/test_reconcile_core.py:190: could not import 'jsonschema': blocked jsonschema for test
      SKIPPED [1] tests/test_reconcile_core.py:286: could not import 'jsonschema': blocked jsonschema for test
      SKIPPED [1] tests/test_reconcile_core.py:1800: Native Windows normcase verification
      SKIPPED [1] tests/test_reconcile_local.py:911: could not import 'jsonschema': blocked jsonschema for test
      SKIPPED [1] tests/test_reconcile_slurm.py:1216: could not import 'jsonschema': blocked jsonschema for test
      ======================= 151 passed, 17 skipped in 5.28s ========================
      ```
  - Result: pass

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

Execution contract (applies once a human approves, `- Status: approved`):
1. **Open questions gate:** All open questions are resolved (zero open questions). Do not start until `8h0pq4` reaches `executed` (`- Item-Dependencies:`).
2. **Scope fence:** Declared scope is the eight paths in `- Scope-Paths:`. If an out-of-scope edit is required or a declared path is left unmodified, justify it via `--scope-reason` or `--scope-ack` at finalize. Do not edit production code under `src/`.
3. **Honesty rule:** You MUST paste the actual runner outputs into `V-01` and `V-02` `Observed evidence:` fields (never claim un-run success, and report skipped tests as skipped).
4. **Path-scoped commits:** Commit only the files you changed via `aw commit z1mzab -- <paths>`. Never use `git add -A`, never commit unrelated files, and never push without an explicit human request.
5. **Lifecycle transition:** After every `E-*` item is `performed`, every `V-*` item is `pass`, and `aw ipd lint --phase pre-transition` passes: leave lifecycle finalization (`aw ipd finalize`) to the runner when executing in a managed lane, or run `aw ipd finalize z1mzab` as a post-gate step when executing standalone.
