# IPD: Align bundle redaction and share-safety with manifest schema

- Date: 2026-11-28
- Kind: child
- Concern: compatibility
- Scope: whole project (pubrun)
- Scope-Paths: src/pubrun/bundle/share_safety.py, src/pubrun/bundle/redact.py, tests/test_bundle_share_safety.py, tests/test_bundle_redact.py
- Item-Dependencies: none
- Status: executed
- Readiness: go-pending-approval
- Review-Depth: standard
- Short-Description: Sync bundle schema keys, schema-enum values, identity extraction, and structural redaction with invocation.executable and directory_fingerprint.
- Work-Kind: bug
- Priority: high
- Set: a1128-compat
- Order: 1
- Highest E allocated: 05
- Author: Antigravity
- Id: lmu6rh

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md`, including requirement 12 (diagrams).

## Workflow history

- 2026-11-30 executed (aw agy run model=Gemini-4-Neon-High): aw agy run self-finalize: lmu6rh verified (set a1128-compat, attempt 1).
- 2026-11-30 approved (aw set): status set to approved
- 2026-11-29 /plan-review (Antigravity / Gemini 4 Neon (High)): APPROVE WITH REVISIONS APPLIED; PR-201, PR-202, PR-203, PR-204
- 2026-11-29 to-review (aw set): demoted reviewed -> to-review: gemini-4-neon-low was not good enough gemini-4-neon-high said so.
- 2026-11-28 /plan-review (Antigravity / Claude Opus 5.5): APPROVE WITH REVISIONS APPLIED; PR-001, PR-002, PR-003, PR-004, PR-005, PR-006, PR-007, PR-008, PR-009, PR-010
- 2026-11-28 /assess compatibility (Antigravity): assessed; proposed 1 finding (`COMPAT-01`) with 4 execution items

## Goal

Restore schema v1.0 compatibility between `pubrun bundle` redaction, the share-safety gate, and two newer manifest areas: `invocation.executable` (written by `pubrun exec`, `$defs.executable_identity`) and directory fingerprints (`data_files` records' `directory_fingerprint` object, `$defs.directory_fingerprint_summary`, plus the fingerprint counters in `data_files.hashing_summary`). After this plan:

1. A bundled manifest never has a valid schema key, or a schema-enumerated value in these areas, rewritten to `"<redacted>"` when a username or hostname equals that key or value.
2. The host paths that `pubrun exec` resolves (`invocation.executable.path`, `invocation.executable.real_path`, `invocation.executable.container.image_path`) are replaced with `REDACTED` (`"<redacted>"`), and the share-safety gate rejects any non-null value other than `REDACTED` in those fields.
3. Absolute local paths in the user-typed tokens `invocation.executable.invoked` and `invocation.executable.container.image` are replaced with `REDACTED`. Bare command names, relative paths, and container registry references are kept after identity scrubbing.
4. `invocation.executable.shebang` gets identity scrubbing only (home paths, usernames, hostnames, tokens), because interpreter directives such as `#!/usr/bin/env python3` are provenance.

The bundle pipeline that this plan changes, with the owning execution items:

```mermaid
flowchart LR
    M["Raw manifest (invocation.executable + directory_fingerprint)"] --> IC["IdentityContext.from_manifest_and_runtime (E-05)"]
    IC --> R["redact_manifest_for_bundle (E-02)"]
    R --> SS["check_manifest_share_safe (E-01, E-05)"]
    SS --> S["jsonschema validation against schemas/manifest.schema.json (E-04 test)"]
```

How E-02 treats `invoked` and `container.image`:

```mermaid
flowchart TD
    V["invoked or container.image value"] --> Q{"Absolute local path? (leading slash, backslash, tilde, file: scheme, or Windows drive prefix)"}
    Q -->|Yes| X["Replace with REDACTED"]
    Q -->|No| Y["Scrub with _scrub_string after _redact_value_string_heuristics"]
```

## Detailed Implementation Checklist (TODO)

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: write for a modest executor that cannot hold much in its head. Each E-item is one step (one concern, about one file, executable in one focused pass) and its V-item names each unit it covers with its own check. Accepted execution states: blocked, failed, pending, performed; terminal gate demands 'performed'.

### Task group 1: Sync share-safety constants and host-path enforcement

- [x] E-01 Add schema-preservation entries to `_SCHEMA_STRUCTURAL_KEYS` and `_SCRUB_SKIP_KEYS` in `src/pubrun/bundle/share_safety.py`
  - Depends on: none
  - Expected outcome: `src/pubrun/bundle/share_safety.py::_SCHEMA_STRUCTURAL_KEYS` contains all 33 property keys from `schemas/manifest.schema.json` that it currently lacks. Eleven come from `$defs.executable_identity` and its `container` object: `invoked`, `shebang`, `container`, `runtime`, `subcommand`, `image`, `image_path`, `image_size_bytes`, `image_mtime`, `image_sha256`, `image_sha256_skipped`. Twenty-two come from `$defs.directory_fingerprint_summary` (with its `bounds` object), `$defs.file_provenance_record`, and `data_files.hashing_summary`: `bounds`, `content_bytes_hashed`, `content_sampled_files`, `content_truncated`, `dataset_format`, `dir_count`, `directories_fingerprinted`, `directory_fingerprint`, `excludes_mtime`, `file_count`, `files_sampled`, `max_content_files`, `max_depth`, `max_depth_observed`, `max_entries`, `max_seconds`, `on_over_budget`, `special_count`, `symlink_count`, `total_size_bytes`, `truncated`, `truncation_reason`. `src/pubrun/bundle/share_safety.py::_SCRUB_SKIP_KEYS` also contains the two schema-enum value keys in these areas that it lacks: `dataset_format` (enum `hive_parquet`, `parquet`, `zarr`, `arrow`, `directory`) and `on_over_budget` (enum `skip`, `sample_hash`). The other enum or const values in these areas (`format`, `algorithm`) are already covered.
  - Execution state: performed
- [x] E-05 Extract identity from and enforce redaction of `invocation.executable` host paths in `src/pubrun/bundle/share_safety.py`
  - Depends on: none
  - Expected outcome: `src/pubrun/bundle/share_safety.py::IdentityContext.from_manifest_and_runtime` passes `invocation.executable.path`, `real_path`, `invoked`, `shebang`, `container.image`, and `container.image_path` to its local `_collect_paths` helper, so home-directory prefixes in those values become identity needles. It tolerates an absent `executable`, a `null` `executable`, and a `null` `container`. `src/pubrun/bundle/share_safety.py::_REQUIRED_REDACTED_MANIFEST_FIELDS` contains `"invocation.executable.path"`, `"invocation.executable.real_path"`, and `"invocation.executable.container.image_path"`. `_check_manifest_structural` therefore reports `unredacted_manifest_field` for a non-null value other than `REDACTED`, and reports nothing for an absent or `null` value (existing `_get_dotted` and `_MISSING` handling).
  - Execution state: performed

### Task group 2: Redact `invocation.executable` in bundle export

- [x] E-02 Redact `invocation.executable` in `redact_manifest_for_bundle` in `src/pubrun/bundle/redact.py`
  - Depends on: E-05
  - Expected outcome: In the `# 5. Invocation` block of `src/pubrun/bundle/redact.py::redact_manifest_for_bundle`, when `invocation.executable` is a dict: (a) `path` and `real_path`, and `container.image_path` when `container` is a dict, become `REDACTED` when non-null and not already `REDACTED`, bumping the `structural` count as the existing fields do; (b) when `invoked` or `container.image` is a `str` (`isinstance(value, str)`), it becomes `REDACTED` (bumping `structural` when `value != REDACTED`) if the value is an absolute local path, defined as a value that starts with `/`, `\`, or `~`, starts with `file:` (case-insensitive), or matches `share_safety._WINDOWS_DRIVE_RE`; otherwise it is scrubbed with `_scrub_string(_redact_value_string_heuristics(value, norm_cfg), ...)`, the treatment `invocation.script` fields already get; (c) `shebang` (when `isinstance(..., str)`) is scrubbed the same way and never replaced wholesale; (d) `basename`, `format`, `sha256`, `sha256_skipped`, `size_bytes`, `mtime`, `ctime`, `version`, `capture_state`, `container.runtime`, `container.subcommand`, `container.image_size_bytes`, `container.image_mtime`, `container.image_sha256`, and `container.image_sha256_skipped` are left for the existing whole-manifest scrub pass (`# 19.`) only. Under this rule, `python3`, `./run.sh`, `img.sif`, `alpine:3.20`, `ghcr.io/org/img:1.0`, `docker://alpine:3.20`, and `library://lab/col/img:1` are kept. `/opt/site/bin/solver`, `~/bin/x`, `C:\tools\x.exe`, `C:/tools/x.exe`, and `file:///scratch/img.sif` are replaced.
  - Execution state: performed

### Task group 3: Behavioral tests for bundled `invocation.executable` and `directory_fingerprint` schema conformance

- [x] E-03 Add behavioral share-safety tests in `tests/test_bundle_share_safety.py`
  - Depends on: E-01, E-05
  - Expected outcome: Tests drive the public functions and assert on their results, without reading production source, and build synthetic home paths with the file's `_linux_home`/`_win_home`/`_mac_home` helpers (no static `/home/...` or `C:\Users\...` literals). They show that: (1) `IdentityContext.from_manifest_and_runtime` returns the home prefix found in each of `invocation.executable.path`, `real_path`, `invoked`, `shebang`, `container.image`, and `container.image_path`; (2) `check_manifest_share_safe` reports `unredacted_manifest_field` at each of `invocation.executable.path`, `invocation.executable.real_path`, and `invocation.executable.container.image_path` when it holds a non-home host path such as `/opt/site/bin/tool`; (3) it reports no such finding when `invocation.executable` is absent, when `container` is `null`, or when the three fields are `REDACTED`; (4) it reports no `key_identity_username` or `key_identity_hostname` finding on a share-safe manifest when the username or hostname equals a schema key in these areas (at least `container`, `runtime`, `image`, `bounds`, `truncated`); (5) it reports no `identity_username` finding on `dataset_format` when the username equals that field's value (`parquet`) or on `data_files.hashing_summary.on_over_budget` when the username equals that field's value (`sample_hash` or `skip`).
  - Execution state: performed
- [x] E-04 Add behavioral redaction and JSON-Schema validation tests in `tests/test_bundle_redact.py`
  - Depends on: E-01, E-02, E-05
  - Expected outcome: Tests start from a schema-valid unredacted manifest (using `_linux_home`/`_win_home` for synthetic home paths) that holds `invocation.executable` (with a `shebang` and a container object whose `image` and `image_path` are an absolute non-home path), a `data_files` record with a `directory_fingerprint` object, and `data_files.hashing_summary.on_over_budget`. Each test runs `redact_manifest_for_bundle`, then `check_manifest_share_safe`, then `jsonschema.validate` against `schemas/manifest.schema.json`. With the username or hostname set to each of `container`, `runtime`, `bounds`, `truncated`, `parquet`, and `sample_hash`, each test asserts that: no key in `invocation.executable`, `directory_fingerprint`, or `hashing_summary` equals `"<redacted>"`; `dataset_format` and `on_over_budget` keep their original values; the share-safety report is safe; and schema validation passes. Further tests assert that: `path`, `real_path`, `container.image_path`, and absolute local `invoked`/`container.image` forms (`/opt/site/bin/solver`, `~/bin/x`, `C:\tools\x.exe`, `file:///scratch/img.sif`) become `"<redacted>"`; a bare `invoked` such as `apptainer`, a relative `./run.sh`, and registry references (`alpine:3.20`, `ghcr.io/org/img:1.0`, `docker://alpine:3.20`) are kept; `shebang` keeps `#!/usr/bin/env python3` verbatim and scrubs a home-embedded shebang (`#!<home>/venv/bin/python` -> `#!<redacted>/venv/bin/python`) without replacing it wholesale; and `basename` and `sha256` are unchanged.
  - Execution state: performed

## Project conventions discovered (Step 0)

- `src/pubrun/bundle/share_safety.py::_SCHEMA_STRUCTURAL_KEYS` lists fixed schema keys. Inside schema objects (`in_schema_object=True`, outside `_FREEFORM_DICT_KEYS`), `_walk_json_value` and `redact.py::_scrub_dict_key` skip the bare username and hostname match on these keys, while still flagging free-form dictionary keys.
- `src/pubrun/bundle/share_safety.py::_SCRUB_SKIP_KEYS` lists keys whose string values are fixed contract or schema-enum values. `_is_scrub_skip_key` makes both the gate (`_walk_json_value`) and the redactor (`redact.py::_scrub_json_tree`) skip the bare username and hostname match on those values.
- `src/pubrun/bundle/redact.py::redact_manifest_for_bundle` replaces host paths such as `python.executable` and `invocation.working_directory.{path,real_path}` with `REDACTED` (`share_safety.py::REDACTED`, the string `"<redacted>"`). `check_manifest_share_safe` enforces those fields through `_REQUIRED_REDACTED_MANIFEST_FIELDS`. User-typed values (`invocation.argv`, `invocation.script.*`, `invocation.inputs[].path`, `subprocesses[].resolved_executable`) are scrubbed rather than replaced.
- `schemas/manifest.schema.json` sets `"additionalProperties": false` on `$defs.executable_identity`, on its `container` object, on `$defs.directory_fingerprint_summary`, on `$defs.file_provenance_record`, and on `data_files.hashing_summary`. Rewriting any of their property keys to `"<redacted>"` therefore fails schema validation. `dataset_format` is an enum, so rewriting its value fails as well.
- `pubrun exec` and directory fingerprints are unreleased. Commits `18b0b5b` (`pubrun.exec_wrapper` identity) and `81fc492` (`dir_fingerprint_v1` schema) are not ancestors of tag `v1.4.0`. No released bundle carries these sections.
- All behavioral tests must test observable inputs and outputs, without AST or regex inspection of production source files.
- `tests/test_bundle_share_safety.py` and `tests/test_bundle_redact.py` build synthetic home paths and tokens at runtime via `_linux_home`, `_win_home`, `_mac_home`, and `_fake_tok` so the repository's pre-commit path sanitizer never rejects static `/home/...` or `C:\Users\...` literals.

## Findings

| ID | Severity | Remediation Risk | Persona | Summary |
|---|---|---|---|---|
| `COMPAT-01` | High | Low (Functionality) | Power User / Integrator | `_SCHEMA_STRUCTURAL_KEYS` omits 33 property keys from `invocation.executable` and the directory-fingerprint objects, and `_SCRUB_SKIP_KEYS` omits the enum value keys `dataset_format` and `on_over_budget`. A username or hostname that equals one of those keys or values makes `redact_manifest_for_bundle` rewrite it to `"<redacted>"`, which breaks `schemas/manifest.schema.json` validation. Separately, the host paths under `invocation.executable` are missing from `IdentityContext` extraction, structural redaction, and `_REQUIRED_REDACTED_MANIFEST_FIELDS`, so non-home host paths such as `/opt/site/bin/tool` pass the share-safety gate unredacted. |

## Proposed changes (ordered, validatable)

1. In `src/pubrun/bundle/share_safety.py` (E-01):
   - Add the 33 missing property keys to `_SCHEMA_STRUCTURAL_KEYS`.
   - Add `dataset_format` and `on_over_budget` to `_SCRUB_SKIP_KEYS`.
2. In `src/pubrun/bundle/share_safety.py` (E-05):
   - In `IdentityContext.from_manifest_and_runtime`, pass `invocation.executable` `path`, `real_path`, `invoked`, `shebang`, `container.image`, and `container.image_path` to `_collect_paths`.
   - Add `"invocation.executable.path"`, `"invocation.executable.real_path"`, and `"invocation.executable.container.image_path"` to `_REQUIRED_REDACTED_MANIFEST_FIELDS`.
3. In `src/pubrun/bundle/redact.py` (E-02):
   - In `redact_manifest_for_bundle` under `# 5. Invocation`, replace `executable.path`, `executable.real_path`, and `executable.container.image_path` with `REDACTED` when non-null. Replace `executable.invoked` and `executable.container.image` with `REDACTED` only when they are absolute local paths, using the rule in E-02. Scrub them otherwise, and always scrub `executable.shebang`. Import `_WINDOWS_DRIVE_RE` from `share_safety` rather than defining a second pattern.
4. In `tests/test_bundle_share_safety.py` (E-03) and `tests/test_bundle_redact.py` (E-04):
   - Add behavioral tests for identity extraction, required-field enforcement, absent and `null` tolerance, key-collision and enum-value immunity, the absolute-path rule, and `jsonschema` validation against `schemas/manifest.schema.json` after redaction.

## Deferred / out of scope (with reason)

None in this child plan; `COMPAT-10` is documented in the orchestrator (`d6gyw9`).

## Scope check

- Over-scope: none. Changes are confined to bundle share-safety, bundle redaction, and their unit test modules.
- Under-scope: none. The plan covers key preservation, schema-enum value preservation, identity extraction, structural redaction, validator enforcement, and JSON-Schema validation.
- Boundary: `invocation.argv`, `invocation.command_line`, `invocation.rerun_command`, and the bundled `methods.md` text (which renders `container.image` through `src/pubrun/report/methods.py::_extract_exec_summary_parts`) can carry the same user-typed tokens as `invoked` and `container.image`. This plan does not change them. They keep the existing documented project-wide policy, which scrubs home paths, identity needles, and tokens but keeps other absolute paths, and which applies to every run type, not only `pubrun exec`.

## Required tests / validation

Run `python -m pytest tests/test_bundle_share_safety.py tests/test_bundle_redact.py tests/test_bundle_export.py tests/test_bundle_cli.py -v -p randomly` and three-platform `mypy` (`python -m mypy src/pubrun/bundle/share_safety.py src/pubrun/bundle/redact.py`, `python -m mypy --platform win32 src/pubrun/bundle/share_safety.py src/pubrun/bundle/redact.py`, and `python -m mypy --platform darwin src/pubrun/bundle/share_safety.py src/pubrun/bundle/redact.py`), and paste the exact runner output.

## Spec / documentation sync

N/A, for three reasons. First, `docs/architecture.md#19. Redaction Model` text "keeping bundled `manifest.json` files conforming to `schemas/manifest.schema.json`" already states the schema-preserving contract that this plan restores. Second, `docs/cli.md` already describes bundle redaction in general terms ("strips home/user-profile paths, masks observed and live usernames and hostnames") and lists no individual structural fields, so it needs no new field. Third, `pubrun exec` and directory fingerprints are unreleased and not yet in `CHANGELOG.md`, so this fix belongs to their pending changelog entries and needs no separate `### Fixed` line.

## Open questions

None.

## Validation and cross-check (verify before reporting done)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'.

- [x] V-01 validates E-01
  - Required evidence: Paste `git diff src/pubrun/bundle/share_safety.py` showing the 33 keys added to `_SCHEMA_STRUCTURAL_KEYS` and `dataset_format` and `on_over_budget` added to `_SCRUB_SKIP_KEYS`. Also paste the output of a one-off script, run at execution time, that walks every `properties` map in `schemas/manifest.schema.json` and prints each property key absent from `share_safety._SCHEMA_STRUCTURAL_KEYS`. The expected output is an empty list. Do not commit this script.
  - Observed evidence:
    1. `git diff src/pubrun/bundle/share_safety.py` (schema-key and scrub-skip hunks):
       ```diff
       @@ -150,6 +150,8 @@ _SCRUB_SKIP_KEYS: FrozenSet[str] = frozenset(
                "library_version",
                "library_commit",
                "sha256",
       +        "dataset_format",
       +        "on_over_budget",
            }
        )
       @@ -417,6 +419,41 @@ _SCHEMA_STRUCTURAL_KEYS: FrozenSet[str] = frozenset(
                "files_skipped_over_budget",
                "files_changed",
                "files_failed",
       +        # invocation.executable and container fields
       +        "invoked",
       +        "shebang",
       +        "container",
       +        "runtime",
       +        "subcommand",
       +        "image",
       +        "image_path",
       +        "image_size_bytes",
       +        "image_mtime",
       +        "image_sha256",
       +        "image_sha256_skipped",
       +        # directory_fingerprint_summary, bounds, and hashing_summary fields
       +        "bounds",
       +        "content_bytes_hashed",
       +        "content_sampled_files",
       +        "content_truncated",
       +        "dataset_format",
       +        "dir_count",
       +        "directories_fingerprinted",
       +        "directory_fingerprint",
       +        "excludes_mtime",
       +        "file_count",
       +        "files_sampled",
       +        "max_content_files",
       +        "max_depth",
       +        "max_depth_observed",
       +        "max_entries",
       +        "max_seconds",
       +        "on_over_budget",
       +        "special_count",
       +        "symlink_count",
       +        "total_size_bytes",
       +        "truncated",
       +        "truncation_reason",
                "job_id",
       ```
    2. One-off schema-walk script against `schemas/manifest.schema.json` with `PYTHONPATH=src` (exit 0):
       ```text
       []
       ```
  - Result: pass
- [x] V-02 validates E-02
  - Required evidence: Paste `git diff src/pubrun/bundle/redact.py` showing the `invocation.executable` handling in the `# 5. Invocation` block of `redact_manifest_for_bundle`, including the `isinstance(..., str)` guard, conditional `structural` bump, and absolute-path rule. Also paste the passing `python -m pytest tests/test_bundle_redact.py tests/test_bundle_export.py -v -p randomly` output.
  - Observed evidence:
    1. `git diff src/pubrun/bundle/redact.py`:
       ```diff
       @@ -24,6 +24,7 @@ from pubrun.bundle.share_safety import (
            _SAFE_CONFIG_FILENAMES,
            _SAFE_CONSOLE_FILENAMES,
            _SCHEMA_STRUCTURAL_KEYS,
       +    _WINDOWS_DRIVE_RE,
            _is_bundle_secret_key,
            _is_safe_git_remote_url_value,
            _is_safe_redacted_value,
       @@ -53,6 +54,15 @@ def _bump(counts: Dict[str, int], category: str, delta: int = 1) -> None:
                counts[category] = counts.get(category, 0) + delta


       +def _is_absolute_local_path(value: str) -> bool:
       +    """Return True when `value` is an absolute local path or file URI."""
       +    return (
       +        value.startswith(("/", "\\", "~"))
       +        or value.lower().startswith("file:")
       +        or _WINDOWS_DRIVE_RE.match(value) is not None
       +    )
       +
       +
        def _apply_marker_safe(text: str, transform: Callable[[str], str]) -> str:
            """Apply `transform` only to segments outside `<redacted>` and `[REDACTED]` markers."""
            if not text or text in _REDACTION_MARKERS:
       @@ -513,6 +523,51 @@ def redact_manifest_for_bundle(
                                        identity=identity,
                                        counts=counts,
                                    )
       +        executable = invocation.get("executable")
       +        if isinstance(executable, dict):
       +            for field in ("path", "real_path"):
       +                if executable.get(field) is not None and executable[field] != REDACTED:
       +                    executable[field] = REDACTED
       +                    _bump(counts, "structural")
       +            invoked_val = executable.get("invoked")
       +            if isinstance(invoked_val, str):
       +                if _is_absolute_local_path(invoked_val):
       +                    if invoked_val != REDACTED:
       +                        executable["invoked"] = REDACTED
       +                        _bump(counts, "structural")
       +                else:
       +                    executable["invoked"] = _scrub_string(
       +                        _redact_value_string_heuristics(invoked_val, norm_cfg),
       +                        identity=identity,
       +                        counts=counts,
       +                    )
       +            shebang_val = executable.get("shebang")
       +            if isinstance(shebang_val, str):
       +                executable["shebang"] = _scrub_string(
       +                    _redact_value_string_heuristics(shebang_val, norm_cfg),
       +                    identity=identity,
       +                    counts=counts,
       +                )
       +            container = executable.get("container")
       +            if isinstance(container, dict):
       +                if (
       +                    container.get("image_path") is not None
       +                    and container["image_path"] != REDACTED
       +                ):
       +                    container["image_path"] = REDACTED
       +                    _bump(counts, "structural")
       +                image_val = container.get("image")
       +                if isinstance(image_val, str):
       +                    if _is_absolute_local_path(image_val):
       +                        if image_val != REDACTED:
       +                            container["image"] = REDACTED
       +                            _bump(counts, "structural")
       +                    else:
       +                        container["image"] = _scrub_string(
       +                            _redact_value_string_heuristics(image_val, norm_cfg),
       +                            identity=identity,
       +                            counts=counts,
       +                        )
       ```
    2. `python -m pytest tests/test_bundle_redact.py tests/test_bundle_export.py -v -p randomly --no-header` (exit 0):
       ```text
       collected 64 items
       tests/test_bundle_redact.py::TestExecutableAndDirectoryFingerprintRedaction::test_win_home_in_executable_invoked_is_redacted_and_extracted PASSED
       tests/test_bundle_redact.py::TestExecutableAndDirectoryFingerprintRedaction::test_absolute_local_invoked_and_container_image_and_host_paths_are_redacted[file:///scratch/img.sif] PASSED
       tests/test_bundle_redact.py::TestExecutableAndDirectoryFingerprintRedaction::test_schema_key_and_enum_collisions_preserve_schema_validity_and_share_safety[container-username] PASSED
       tests/test_bundle_redact.py::TestExecutableAndDirectoryFingerprintRedaction::test_schema_key_and_enum_collisions_preserve_schema_validity_and_share_safety[parquet-hostname] PASSED
       tests/test_bundle_redact.py::TestExecutableAndDirectoryFingerprintRedaction::test_schema_key_and_enum_collisions_preserve_schema_validity_and_share_safety[truncated-username] PASSED
       tests/test_bundle_redact.py::TestExecutableAndDirectoryFingerprintRedaction::test_schema_key_and_enum_collisions_preserve_schema_validity_and_share_safety[runtime-hostname] PASSED
       tests/test_bundle_redact.py::TestExecutableAndDirectoryFingerprintRedaction::test_absolute_local_invoked_and_container_image_and_host_paths_are_redacted[C:\\tools\\x.exe] PASSED
       tests/test_bundle_redact.py::TestExecutableAndDirectoryFingerprintRedaction::test_schema_key_and_enum_collisions_preserve_schema_validity_and_share_safety[bounds-username] PASSED
       tests/test_bundle_redact.py::TestExecutableAndDirectoryFingerprintRedaction::test_schema_key_and_enum_collisions_preserve_schema_validity_and_share_safety[sample_hash-hostname] PASSED
       tests/test_bundle_redact.py::TestExecutableAndDirectoryFingerprintRedaction::test_bare_relative_and_registry_executable_tokens_are_preserved[apptainer-img.sif] PASSED
       tests/test_bundle_redact.py::TestExecutableAndDirectoryFingerprintRedaction::test_bare_relative_and_registry_executable_tokens_are_preserved[python3-docker://alpine:3.20] PASSED
       tests/test_bundle_redact.py::TestExecutableAndDirectoryFingerprintRedaction::test_schema_key_and_enum_collisions_preserve_schema_validity_and_share_safety[container-hostname] PASSED
       tests/test_bundle_redact.py::TestExecutableAndDirectoryFingerprintRedaction::test_absolute_local_invoked_and_container_image_and_host_paths_are_redacted[/opt/site/bin/solver] PASSED
       tests/test_bundle_redact.py::TestExecutableAndDirectoryFingerprintRedaction::test_bare_relative_and_registry_executable_tokens_are_preserved[apptainer-alpine:3.20] PASSED
       tests/test_bundle_redact.py::TestExecutableAndDirectoryFingerprintRedaction::test_bare_relative_and_registry_executable_tokens_are_preserved[./run.sh-ghcr.io/org/img:1.0] PASSED
       tests/test_bundle_redact.py::TestExecutableAndDirectoryFingerprintRedaction::test_absolute_local_invoked_and_container_image_and_host_paths_are_redacted[\\\\server\\share\\solver.exe] PASSED
       tests/test_bundle_redact.py::TestExecutableAndDirectoryFingerprintRedaction::test_absolute_local_invoked_and_container_image_and_host_paths_are_redacted[~/bin/x] PASSED
       tests/test_bundle_redact.py::TestExecutableAndDirectoryFingerprintRedaction::test_absolute_local_invoked_and_container_image_and_host_paths_are_redacted[FILE:///scratch/img.sif] PASSED
       tests/test_bundle_redact.py::TestExecutableAndDirectoryFingerprintRedaction::test_schema_key_and_enum_collisions_preserve_schema_validity_and_share_safety[runtime-username] PASSED
       tests/test_bundle_redact.py::TestExecutableAndDirectoryFingerprintRedaction::test_absolute_local_invoked_and_container_image_and_host_paths_are_redacted[C:/tools/x.exe] PASSED
       tests/test_bundle_redact.py::TestExecutableAndDirectoryFingerprintRedaction::test_schema_key_and_enum_collisions_preserve_schema_validity_and_share_safety[bounds-hostname] PASSED
       tests/test_bundle_redact.py::TestExecutableAndDirectoryFingerprintRedaction::test_schema_key_and_enum_collisions_preserve_schema_validity_and_share_safety[sample_hash-username] PASSED
       tests/test_bundle_redact.py::TestExecutableAndDirectoryFingerprintRedaction::test_shebang_preserved_for_standard_interpreter_and_scrubbed_for_home_path PASSED
       tests/test_bundle_redact.py::TestExecutableAndDirectoryFingerprintRedaction::test_schema_key_and_enum_collisions_preserve_schema_validity_and_share_safety[parquet-username] PASSED
       tests/test_bundle_redact.py::TestExecutableAndDirectoryFingerprintRedaction::test_bare_relative_and_registry_executable_tokens_are_preserved[apptainer-library://lab/col/img:1] PASSED
       tests/test_bundle_redact.py::TestExecutableAndDirectoryFingerprintRedaction::test_schema_key_and_enum_collisions_preserve_schema_validity_and_share_safety[truncated-hostname] PASSED
       ============================= 64 passed in 16.67s ==============================
       ```
  - Result: pass
- [x] V-03 validates E-03
  - Required evidence: Paste the `python -m pytest tests/test_bundle_share_safety.py -v -p randomly` output. For each of the five behaviors listed in E-03 (including both `dataset_format` and `on_over_budget` in behavior (5)), name the passing test that pins it. Test names are pointers only; the behavior is the bar.
  - Observed evidence:
    1. `python -m pytest tests/test_bundle_share_safety.py -v -p randomly --no-header` (exit 0): `collected 116 items`, `============================= 116 passed in 0.52s ==============================`.
    2. `python -m pytest tests/test_bundle_share_safety.py -k TestExecutableAndDirectoryFingerprintShareSafety -v -p randomly --no-header` (exit 0, all 24 new cases):
       ```text
       collected 116 items / 92 deselected / 24 selected
       tests/test_bundle_share_safety.py::TestExecutableAndDirectoryFingerprintShareSafety::test_schema_key_colliding_identity_produces_no_key_findings[bounds-hostname] PASSED [  4%]
       tests/test_bundle_share_safety.py::TestExecutableAndDirectoryFingerprintShareSafety::test_schema_key_colliding_identity_produces_no_key_findings[runtime-hostname] PASSED [  8%]
       tests/test_bundle_share_safety.py::TestExecutableAndDirectoryFingerprintShareSafety::test_executable_absent_null_container_and_redacted_fields_pass PASSED [ 12%]
       tests/test_bundle_share_safety.py::TestExecutableAndDirectoryFingerprintShareSafety::test_enum_colliding_username_allowed_on_dataset_format_and_on_over_budget[on_over_budget-skip] PASSED [ 16%]
       tests/test_bundle_share_safety.py::TestExecutableAndDirectoryFingerprintShareSafety::test_identity_context_tolerates_absent_and_null_executable_or_container PASSED [ 20%]
       tests/test_bundle_share_safety.py::TestExecutableAndDirectoryFingerprintShareSafety::test_identity_context_extracts_home_prefix_from_executable_fields[invoked] PASSED [ 25%]
       tests/test_bundle_share_safety.py::TestExecutableAndDirectoryFingerprintShareSafety::test_schema_key_colliding_identity_produces_no_key_findings[container-username] PASSED [ 29%]
       tests/test_bundle_share_safety.py::TestExecutableAndDirectoryFingerprintShareSafety::test_schema_key_colliding_identity_produces_no_key_findings[image-hostname] PASSED [ 33%]
       tests/test_bundle_share_safety.py::TestExecutableAndDirectoryFingerprintShareSafety::test_identity_context_extracts_home_prefix_from_executable_fields[container.image_path] PASSED [ 37%]
       tests/test_bundle_share_safety.py::TestExecutableAndDirectoryFingerprintShareSafety::test_schema_key_colliding_identity_produces_no_key_findings[truncated-username] PASSED [ 41%]
       tests/test_bundle_share_safety.py::TestExecutableAndDirectoryFingerprintShareSafety::test_identity_context_extracts_home_prefix_from_executable_fields[container.image] PASSED [ 45%]
       tests/test_bundle_share_safety.py::TestExecutableAndDirectoryFingerprintShareSafety::test_enum_colliding_username_allowed_on_dataset_format_and_on_over_budget[on_over_budget-sample_hash] PASSED [ 50%]
       tests/test_bundle_share_safety.py::TestExecutableAndDirectoryFingerprintShareSafety::test_identity_context_extracts_home_prefix_from_executable_fields[shebang] PASSED [ 54%]
       tests/test_bundle_share_safety.py::TestExecutableAndDirectoryFingerprintShareSafety::test_unredacted_executable_host_paths_rejected_without_echo[executable.path] PASSED [ 58%]
       tests/test_bundle_share_safety.py::TestExecutableAndDirectoryFingerprintShareSafety::test_schema_key_colliding_identity_produces_no_key_findings[container-hostname] PASSED [ 62%]
       tests/test_bundle_share_safety.py::TestExecutableAndDirectoryFingerprintShareSafety::test_schema_key_colliding_identity_produces_no_key_findings[bounds-username] PASSED [ 66%]
       tests/test_bundle_share_safety.py::TestExecutableAndDirectoryFingerprintShareSafety::test_unredacted_executable_host_paths_rejected_without_echo[executable.container.image_path] PASSED [ 70%]
       tests/test_bundle_share_safety.py::TestExecutableAndDirectoryFingerprintShareSafety::test_enum_colliding_username_allowed_on_dataset_format_and_on_over_budget[dataset_format-parquet] PASSED [ 75%]
       tests/test_bundle_share_safety.py::TestExecutableAndDirectoryFingerprintShareSafety::test_schema_key_colliding_identity_produces_no_key_findings[runtime-username] PASSED [ 79%]
       tests/test_bundle_share_safety.py::TestExecutableAndDirectoryFingerprintShareSafety::test_identity_context_extracts_home_prefix_from_executable_fields[real_path] PASSED [ 83%]
       tests/test_bundle_share_safety.py::TestExecutableAndDirectoryFingerprintShareSafety::test_schema_key_colliding_identity_produces_no_key_findings[image-username] PASSED [ 87%]
       tests/test_bundle_share_safety.py::TestExecutableAndDirectoryFingerprintShareSafety::test_unredacted_executable_host_paths_rejected_without_echo[executable.real_path] PASSED [ 91%]
       tests/test_bundle_share_safety.py::TestExecutableAndDirectoryFingerprintShareSafety::test_identity_context_extracts_home_prefix_from_executable_fields[path] PASSED [ 95%]
       tests/test_bundle_share_safety.py::TestExecutableAndDirectoryFingerprintShareSafety::test_schema_key_colliding_identity_produces_no_key_findings[truncated-hostname] PASSED [100%]
       ====================== 24 passed, 92 deselected in 0.20s =======================
       ```
    3. Behavior-to-test mapping (all under `tests/test_bundle_share_safety.py::TestExecutableAndDirectoryFingerprintShareSafety`):
       - Behavior (1) identity extraction from all six fields: `test_identity_context_extracts_home_prefix_from_executable_fields[path|real_path|invoked|shebang|container.image|container.image_path]` and `test_identity_context_tolerates_absent_and_null_executable_or_container`.
       - Behavior (2) `unredacted_manifest_field` on non-home host paths: `test_unredacted_executable_host_paths_rejected_without_echo[executable.path|executable.real_path|executable.container.image_path]`.
       - Behavior (3) no finding on absent `executable`, `null` `container`, or `REDACTED` fields: `test_executable_absent_null_container_and_redacted_fields_pass`.
       - Behavior (4) no `key_identity_username`/`key_identity_hostname` on schema keys (`container`, `runtime`, `image`, `bounds`, `truncated`): `test_schema_key_colliding_identity_produces_no_key_findings[{container,runtime,image,bounds,truncated}-{username,hostname}]`.
       - Behavior (5) no `identity_username` on `dataset_format` (`parquet`) or `on_over_budget` (`sample_hash`, `skip`): `test_enum_colliding_username_allowed_on_dataset_format_and_on_over_budget[dataset_format-parquet]`, `test_enum_colliding_username_allowed_on_dataset_format_and_on_over_budget[on_over_budget-sample_hash]`, `test_enum_colliding_username_allowed_on_dataset_format_and_on_over_budget[on_over_budget-skip]`.
  - Result: pass
- [x] V-04 validates E-04
  - Required evidence: Paste the `python -m pytest tests/test_bundle_redact.py tests/test_bundle_export.py tests/test_bundle_cli.py -v -p randomly` output, and for each collision value (`container`, `runtime`, `bounds`, `truncated`, `parquet`, `sample_hash`), each absolute-path form (`/`, `~`, Windows drive, `file:`), bare/relative/registry preservation, and `shebang` preservation plus home-path scrubbing in E-04, name the passing test that pins it. Also paste the output of `python -m mypy src/pubrun/bundle/share_safety.py src/pubrun/bundle/redact.py`, `python -m mypy --platform win32 src/pubrun/bundle/share_safety.py src/pubrun/bundle/redact.py`, and `python -m mypy --platform darwin src/pubrun/bundle/share_safety.py src/pubrun/bundle/redact.py` showing exit 0.
  - Observed evidence:
    1. `python -m pytest tests/test_bundle_redact.py tests/test_bundle_export.py tests/test_bundle_cli.py -v -p randomly --no-header` (exit 0):
       ```text
       collected 91 items
       ============================= 91 passed in 25.85s ==============================
       ```
       (All 26 new test cases in `TestExecutableAndDirectoryFingerprintRedaction` passed; see full verbose lines in V-02 above.)
    2. Behavior-to-test mapping (all under `tests/test_bundle_redact.py::TestExecutableAndDirectoryFingerprintRedaction`):
       - Collision values (`container`, `runtime`, `bounds`, `truncated`, `parquet`, `sample_hash`) for both username and hostname: `test_schema_key_and_enum_collisions_preserve_schema_validity_and_share_safety[{container,runtime,bounds,truncated,parquet,sample_hash}-{username,hostname}]`.
       - Absolute-path forms (`/`, `~`, Windows drive `\`, Windows drive `/`, `file:`, `FILE:`, UNC `\\`): `test_absolute_local_invoked_and_container_image_and_host_paths_are_redacted[/opt/site/bin/solver|~/bin/x|C:\\tools\\x.exe|C:/tools/x.exe|file:///scratch/img.sif|FILE:///scratch/img.sif|\\\\server\\share\\solver.exe]` and `test_win_home_in_executable_invoked_is_redacted_and_extracted`.
       - Bare, relative, and registry preservation: `test_bare_relative_and_registry_executable_tokens_are_preserved[apptainer-alpine:3.20|./run.sh-ghcr.io/org/img:1.0|python3-docker://alpine:3.20|apptainer-library://lab/col/img:1|apptainer-img.sif]`.
       - `shebang` verbatim preservation for `#!/usr/bin/env python3` and home-path scrubbing without wholesale replacement: `test_shebang_preserved_for_standard_interpreter_and_scrubbed_for_home_path`.
    3. Three-platform `mypy` (all exit 0):
       ```text
       $ python -m mypy src/pubrun/bundle/share_safety.py src/pubrun/bundle/redact.py
       Success: no issues found in 2 source files
       $ python -m mypy --platform win32 src/pubrun/bundle/share_safety.py src/pubrun/bundle/redact.py
       Success: no issues found in 2 source files
       $ python -m mypy --platform darwin src/pubrun/bundle/share_safety.py src/pubrun/bundle/redact.py
       Success: no issues found in 2 source files
       ```
  - Result: pass
- [x] V-05 validates E-05
  - Required evidence: Paste `git diff src/pubrun/bundle/share_safety.py` showing the `invocation.executable` collection in `IdentityContext.from_manifest_and_runtime` and the three new `_REQUIRED_REDACTED_MANIFEST_FIELDS` entries. Also paste the passing `python -m pytest tests/test_bundle_share_safety.py -v -p randomly` lines for E-03 behaviors (1), (2), and (3).
  - Observed evidence:
    1. `git diff src/pubrun/bundle/share_safety.py` (identity extraction and required-redacted hunks):
       ```diff
       @@ -870,6 +907,14 @@ class IdentityContext:
                        if isinstance(script, Mapping):
                            _collect_paths(script.get("path"))
                            _collect_paths(script.get("real_path"))
       +                executable = invocation.get("executable")
       +                if isinstance(executable, Mapping):
       +                    for key in ("path", "real_path", "invoked", "shebang"):
       +                        _collect_paths(executable.get(key))
       +                    container = executable.get("container")
       +                    if isinstance(container, Mapping):
       +                        _collect_paths(container.get("image"))
       +                        _collect_paths(container.get("image_path"))
       @@ -1333,6 +1378,9 @@ _REQUIRED_REDACTED_MANIFEST_FIELDS: Tuple[str, ...] = (
            "capture.run_dir",
            "invocation.working_directory.path",
            "invocation.working_directory.real_path",
       +    "invocation.executable.path",
       +    "invocation.executable.real_path",
       +    "invocation.executable.container.image_path",
            "git.repo_root",
       ```
    2. Passing `python -m pytest tests/test_bundle_share_safety.py -v -p randomly` lines for E-03 behaviors (1), (2), and (3):
       ```text
       tests/test_bundle_share_safety.py::TestExecutableAndDirectoryFingerprintShareSafety::test_identity_context_extracts_home_prefix_from_executable_fields[path] PASSED
       tests/test_bundle_share_safety.py::TestExecutableAndDirectoryFingerprintShareSafety::test_identity_context_extracts_home_prefix_from_executable_fields[real_path] PASSED
       tests/test_bundle_share_safety.py::TestExecutableAndDirectoryFingerprintShareSafety::test_identity_context_extracts_home_prefix_from_executable_fields[invoked] PASSED
       tests/test_bundle_share_safety.py::TestExecutableAndDirectoryFingerprintShareSafety::test_identity_context_extracts_home_prefix_from_executable_fields[shebang] PASSED
       tests/test_bundle_share_safety.py::TestExecutableAndDirectoryFingerprintShareSafety::test_identity_context_extracts_home_prefix_from_executable_fields[container.image] PASSED
       tests/test_bundle_share_safety.py::TestExecutableAndDirectoryFingerprintShareSafety::test_identity_context_extracts_home_prefix_from_executable_fields[container.image_path] PASSED
       tests/test_bundle_share_safety.py::TestExecutableAndDirectoryFingerprintShareSafety::test_identity_context_tolerates_absent_and_null_executable_or_container PASSED
       tests/test_bundle_share_safety.py::TestExecutableAndDirectoryFingerprintShareSafety::test_unredacted_executable_host_paths_rejected_without_echo[executable.path] PASSED
       tests/test_bundle_share_safety.py::TestExecutableAndDirectoryFingerprintShareSafety::test_unredacted_executable_host_paths_rejected_without_echo[executable.real_path] PASSED
       tests/test_bundle_share_safety.py::TestExecutableAndDirectoryFingerprintShareSafety::test_unredacted_executable_host_paths_rejected_without_echo[executable.container.image_path] PASSED
       tests/test_bundle_share_safety.py::TestExecutableAndDirectoryFingerprintShareSafety::test_executable_absent_null_container_and_redacted_fields_pass PASSED
       ```
  - Result: pass

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

Execution contract (applies once a human approves):
1. **Open questions gate:** All open questions are resolved (zero open questions). This plan has no prerequisite plans.
2. **Scope fence:** Declared scope is the four paths in `- Scope-Paths:`. If another path must be edited to complete the task correctly, make the edit and justify it with `--scope-reason` at finalization, and acknowledge any declared but unmodified path with `--scope-ack`. Stop only for a genuinely unsafe condition, such as an unresolvable concurrent-edit conflict.
3. **Honesty rule:** Paste the actual command output in every `V-*` `Observed evidence:` field. Never claim that tests or type checks passed without running them.
4. **Path-scoped commits:** Commit only this plan's changed files with `aw commit lmu6rh -- <paths>`. Never use `git add -A`, never commit unrelated files, and never push.
5. **Lifecycle transition:** After every `E-*` item is `performed`, every `V-*` item is `pass`, and `aw ipd lint --phase pre-transition` passes: in a managed lane, report the completed work and evidence so the runner finalizes the transition; in a direct execution outside a managed lane, run `aw ipd finalize lmu6rh`.
