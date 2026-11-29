# IPD: Align bundle redaction and share-safety with manifest schema

- Date: 2026-11-28
- Kind: child
- Concern: compatibility
- Scope: whole project (pubrun)
- Scope-Paths: src/pubrun/bundle/share_safety.py, src/pubrun/bundle/redact.py, tests/test_bundle_share_safety.py, tests/test_bundle_redact.py
- Item-Dependencies: none
- Status: to-review
- Short-Description: Sync bundle schema keys, identity extraction, and structural redaction with invocation.executable and directory_fingerprint.
- Work-Kind: bug
- Priority: high
- Set: a1128-compat
- Order: 1
- Highest E allocated: 04
- Author: Antigravity
- Id: lmu6rh

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md`, including requirement 12 (diagrams).

## Workflow history

- 2026-11-28 /assess compatibility (Antigravity): assessed; proposed 1 finding (`COMPAT-01`) with 4 execution items

## Goal

Restore full schema v1.0 compatibility between `pubrun bundle` redaction/share-safety gating and the newer `invocation.executable` (`pubrun exec`) and `directory_fingerprint` manifest sections so bundled manifests never have valid schema keys rewritten to `"<redacted>"` and never leak host paths recorded under `invocation.executable`.

```mermaid
flowchart LR
    M["Raw manifest (exec + directory_fingerprint)"] --> IC["IdentityContext.from_manifest_and_runtime"]
    IC --> R["redact_manifest_for_bundle"]
    R --> SS["check_manifest_share_safe"]
    SS --> S["schemas/manifest.schema.json validation"]
```

## Detailed Implementation Checklist (TODO)

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: write for a modest executor that cannot hold much in its head. Each E-item is one step (one concern, about one file, executable in one focused pass) and its V-item names each unit it covers with its own check. Accepted execution states: blocked, failed, pending, performed; terminal gate demands 'performed'.

### Task group 1: Sync share-safety schema keys, identity extraction, and required-redacted fields

- [ ] E-01 Update `_SCHEMA_STRUCTURAL_KEYS`, `IdentityContext.from_manifest_and_runtime`, and `_REQUIRED_REDACTED_MANIFEST_FIELDS` in `src/pubrun/bundle/share_safety.py`
  - Depends on: none
  - Expected outcome: All 33 manifest schema keys from `invocation.executable` (`invoked`, `shebang`, `container`, `runtime`, `subcommand`, `image`, `image_path`, `image_size_bytes`, `image_mtime`, `image_sha256`, `image_sha256_skipped`) and `directory_fingerprint` (`bounds`, `content_bytes_hashed`, `content_sampled_files`, `content_truncated`, `dataset_format`, `dir_count`, `directories_fingerprinted`, `directory_fingerprint`, `excludes_mtime`, `file_count`, `files_sampled`, `max_content_files`, `max_depth`, `max_depth_observed`, `max_entries`, `max_seconds`, `on_over_budget`, `special_count`, `symlink_count`, `total_size_bytes`, `truncated`, `truncation_reason`) are present in `_SCHEMA_STRUCTURAL_KEYS`; `IdentityContext.from_manifest_and_runtime` extracts home-directory prefixes from `invocation.executable.path`, `invocation.executable.real_path`, `invocation.executable.invoked`, `invocation.executable.shebang`, and `invocation.executable.container.image_path`; `_REQUIRED_REDACTED_MANIFEST_FIELDS` enforces redaction of `invocation.executable.path`, `invocation.executable.real_path`, and `invocation.executable.container.image_path`.
  - Execution state: pending

### Task group 2: Structurally redact `invocation.executable` paths in bundle export

- [ ] E-02 Update `redact_manifest_for_bundle` in `src/pubrun/bundle/redact.py` to redact `invocation.executable` host paths while preserving scientific provenance
  - Depends on: E-01
  - Expected outcome: `redact_manifest_for_bundle` structurally redacts `invocation.executable.path`, `invocation.executable.real_path`, and `invocation.executable.container.image_path` to `REDACTED` when non-null, redacts path-like values in `invocation.executable.invoked` and `invocation.executable.container.image` (preserving bare command names and container registry references such as `alpine:3.20` after scrubbing), scrubs `invocation.executable.shebang`, and preserves non-identifying provenance fields (`basename`, `format`, `sha256`, `size_bytes`, `version`, `container.runtime`, `container.subcommand`, `container.image_sha256`).
  - Execution state: pending

### Task group 3: Behavioral tests for bundled `exec` and `directory_fingerprint` schema conformance

- [ ] E-03 Add behavioral share-safety tests in `tests/test_bundle_share_safety.py`
  - Depends on: E-01
  - Expected outcome: Tests verify that `IdentityContext.from_manifest_and_runtime` extracts home prefixes from `invocation.executable`, that `check_manifest_share_safe` rejects unredacted `invocation.executable.{path,real_path,container.image_path}`, and that usernames or hostnames colliding with `invocation.executable` or `directory_fingerprint` schema keys (such as `container`, `runtime`, `image`, `bounds`, `truncated`) do not cause false key-leak rejections on schema-valid manifests.
  - Execution state: pending
- [ ] E-04 Add behavioral redaction and JSON-Schema validation tests in `tests/test_bundle_redact.py`
  - Depends on: E-02
  - Expected outcome: Tests run `redact_manifest_for_bundle` followed by `check_manifest_share_safe` and `jsonschema` validation against `schemas/manifest.schema.json` on manifests containing both `invocation.executable` (including container metadata) and `directory_fingerprint` when username/hostname match schema key names (`container`, `runtime`, `bounds`, `truncated`), confirming zero rewritten schema keys, full redaction of host paths, preservation of `basename`/`sha256`/registry image tags, and strict JSON-Schema conformance.
  - Execution state: pending

## Project conventions discovered (Step 0)

- `src/pubrun/bundle/share_safety.py` maintains `_SCHEMA_STRUCTURAL_KEYS` so `_walk_json_value` skips bare username/hostname matching on fixed schema keys inside `in_schema_object=True` documents while still flagging free-form dictionary keys.
- `src/pubrun/bundle/redact.py::redact_manifest_for_bundle` structurally redacts host paths such as `python.executable` and `invocation.working_directory.{path,real_path}` to `REDACTED` (`"[REDACTED]"`), and `check_manifest_share_safe` enforces those fields via `_REQUIRED_REDACTED_MANIFEST_FIELDS`.
- `schemas/manifest.schema.json` enforces `"additionalProperties": false` on `executable_identity`, `container_image_identity`, and `directory_fingerprint`, so rewriting any schema property key to `"<redacted>"` breaks schema validation.
- All behavioral tests must test observable inputs/outputs without AST or regex inspection of production source files.

## Findings

| ID | Severity | Remediation Risk | Persona | Summary |
|---|---|---|---|---|
| `COMPAT-01` | High | Low (Functionality) | Power User / Integrator | `_SCHEMA_STRUCTURAL_KEYS` omits 33 property keys from `invocation.executable` and `directory_fingerprint`; usernames/hostnames colliding with those keys cause `redact_manifest_for_bundle` to rewrite schema keys to `"<redacted>"` (breaking `schemas/manifest.schema.json`), while `invocation.executable` host paths are omitted from `IdentityContext` extraction, structural redaction, and `_REQUIRED_REDACTED_MANIFEST_FIELDS`. |

## Proposed changes (ordered, validatable)

1. In `src/pubrun/bundle/share_safety.py`:
   - Add all 33 missing property keys from `schemas/manifest.schema.json` (`invocation.executable` and `directory_fingerprint`) to `_SCHEMA_STRUCTURAL_KEYS`.
   - In `IdentityContext.from_manifest_and_runtime`, inspect `invocation.executable` (`path`, `real_path`, `invoked`, `shebang`, and `container.image_path`) with `_collect_paths`.
   - Add `"invocation.executable.path"`, `"invocation.executable.real_path"`, and `"invocation.executable.container.image_path"` to `_REQUIRED_REDACTED_MANIFEST_FIELDS`.
2. In `src/pubrun/bundle/redact.py`:
   - In `redact_manifest_for_bundle` under section `5. Invocation`, structurally redact `executable.path`, `executable.real_path`, and `executable.container.image_path` to `REDACTED` when non-null; redact path-like values in `executable.invoked` and `executable.container.image` (detecting POSIX/Windows path separators or drive prefixes) while scrubbing non-path command names and registry references; scrub `executable.shebang`.
3. In `tests/test_bundle_share_safety.py` and `tests/test_bundle_redact.py`:
   - Add behavioral tests validating identity extraction, structural path enforcement, schema-key collision immunity, and `jsonschema` validation against `schemas/manifest.schema.json` after redaction.

## Deferred / out of scope (with reason)

None in this child plan; `COMPAT-10` is documented in the orchestrator (`d6gyw9`).

## Scope check

- Over-scope: none. Changes are confined to bundle share-safety, bundle redaction, and their unit test modules.
- Under-scope: none. Covers key preservation, identity extraction, structural redaction, validator enforcement, and JSON-Schema validation.

## Required tests / validation

Run `pytest tests/test_bundle_share_safety.py tests/test_bundle_redact.py tests/test_bundle_export.py tests/test_bundle_cli.py -v` and `mypy src/pubrun/bundle/share_safety.py src/pubrun/bundle/redact.py`, pasting exact runner output.

## Spec / documentation sync

N/A: `docs/architecture.md` already states that bundle redaction is schema-preserving and redacts host paths; this plan aligns the implementation with that documented contract.

## Open questions

None.

## Validation and cross-check (verify before reporting done)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'.

- [ ] V-01 validates E-01
  - Required evidence: Paste `git diff src/pubrun/bundle/share_safety.py` showing the 33 added keys in `_SCHEMA_STRUCTURAL_KEYS`, the `invocation.executable` path collection in `IdentityContext.from_manifest_and_runtime`, and the 3 new entries in `_REQUIRED_REDACTED_MANIFEST_FIELDS`, plus the passing `pytest tests/test_bundle_share_safety.py -v` output.
  - Observed evidence:
  - Result: pending
- [ ] V-02 validates E-02
  - Required evidence: Paste `git diff src/pubrun/bundle/redact.py` showing `invocation.executable` redaction in `redact_manifest_for_bundle`, plus the passing `pytest tests/test_bundle_redact.py tests/test_bundle_export.py -v` output.
  - Observed evidence:
  - Result: pending
- [ ] V-03 validates E-03
  - Required evidence: Paste the `pytest tests/test_bundle_share_safety.py -v` runner output naming the newly added `invocation.executable` and `directory_fingerprint` tests passing.
  - Observed evidence:
  - Result: pending
- [ ] V-04 validates E-04
  - Required evidence: Paste the `pytest tests/test_bundle_redact.py tests/test_bundle_export.py tests/test_bundle_cli.py -v` output naming the new schema-conformance tests passing, plus `mypy src/pubrun/bundle/share_safety.py src/pubrun/bundle/redact.py` exit 0 output.
  - Observed evidence:
  - Result: pending

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

Execution requires human approval. Commit only modified Scope-Paths through `aw commit`, paste actual test runner output in Observed evidence, and transition this IPD to `.aw/records/plans/executed/` only after all `E-*` and `V-*` gates pass.
