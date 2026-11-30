# IPD: Harden portable bundle redaction share-safety export and RO-Crate edge cases

- Date: 2026-11-28
- Kind: child
- Concern: edge-cases
- Scope: whole project (pubrun)
- Scope-Paths: src/pubrun/bundle/share_safety.py, src/pubrun/bundle/redact.py, src/pubrun/bundle/export.py, src/pubrun/bundle/rocrate.py, tests/test_bundle_share_safety.py, tests/test_bundle_redact.py, tests/test_bundle_export.py, tests/test_bundle_rocrate.py
- Item-Dependencies: none
- Status: executed
- Readiness: go-pending-approval
- Review-Depth: complex
- Work-Kind: bug
- Priority: high
- Set: a1128-edge
- Order: 6
- Highest E allocated: 05
- Author: Antigravity
- Id: wr3nlm

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md`, including requirement 12 (diagrams).

## Workflow history

- 2026-11-30 executed (aw agy run model=Gemini-4-Neon-High): aw agy run self-finalize: wr3nlm verified (set a1128-edge, attempt 1).
- 2026-11-30 approved (aw set): status set to approved
- 2026-11-29 /plan-review (Antigravity / Gemini 4 Neon (High)): APPROVE WITH REVISIONS APPLIED; PR-001, PR-002, PR-003, PR-004, PR-005, PR-006, PR-007
- 2026-11-29 to-review (aw set): demoted reviewed -> to-review: gemini-4-neon-low was not good enough gemini-4-neon-high said so.
- 2026-11-29 /plan-review (Antigravity): APPROVE WITH REVISIONS APPLIED; PR-001, PR-002, PR-003
- 2026-11-28 /assess edge-cases (Antigravity): assessed; proposed 5 changes covering portable bundle redaction, fail-closed share-safety validation, archive export/verification, and RO-Crate naming boundaries.

## Goal

Close nine verified edge-case and security defects in `src/pubrun/bundle/` (`EC-44` through `EC-48`, `EC-50b`, `EC-51b`, `EC-54`, and `EC-55`):

1. Tighten `_is_safe_redacted_value` to a strict schema-aligned key allowlist and handle legacy dict-shaped `environment.variables` across identity extraction, redaction, and structural share-safety validation (`EC-44`, `EC-45`).
2. Traverse `tuple` containers identically to `list` in bundle redaction and share-safety scanning, and split JavaScript Object Notation Lines (JSONL) strictly on `\n` (stripping trailing `\r`) so valid Request for Comments (RFC) 8259 U+2028/U+2029 strings are not split mid-record (`EC-47`, `EC-48`).
3. Harden archive export and in-memory verification in `src/pubrun/bundle/export.py` against `zlib.error`, NUL-byte paths, out-of-range Coordinated Universal Time (UTC) timestamps and gzip 32-bit `mtime` overflow, concatenated multi-member gzip `FNAME` headers (with bounded decompression and member limits), and dangling symlinks at both explicit and default output paths (`EC-46`, `EC-50b`, `EC-51b`, `EC-54`).
4. Prevent Research Object Crate (RO-Crate) contextual file-name derivation in `src/pubrun/bundle/rocrate.py` from leaking path segments or raw slash-containing labels ending in `/.` or `/..` (`EC-55`).

Sibling plan `gjtlc8` (Set `a1128-bugs`, Order 3, reviewed `go-pending-approval`) already owns multi-line Privacy-Enhanced Mail (PEM) private-key block redaction and `END` / Pretty Good Privacy (PGP) detection (`EC-43` / `BUG-17`), which is deferred to `gjtlc8` below.

```mermaid
flowchart TD
    START[_inspect_gzip_header with stream_cap and max_members] --> HDR{Valid 10-byte gzip header?}
    HDR -->|No, member 0| ERR1[Return Invalid gzip header error]
    HDR -->|No, member > 0| NUL{Trailing NUL padding only?}
    NUL -->|Yes| DONE[Return collected errors]
    NUL -->|No| ERR2[Record invalid trailing member header and stop]
    HDR -->|Yes| CM{Compression method == 8?}
    CM -->|No| ERR3[Record Unsupported gzip compression method and stop]
    CM -->|Yes| FNAME{FLG & 0x08 set?}
    FNAME -->|Yes| REC[Record FNAME metadata violation]
    FNAME -->|No| WALK[Bounded zlib.decompressobj walk up to stream_cap]
    REC --> WALK
    WALK --> CAP{Exceeds stream_cap, max_members, or zlib.error?}
    CAP -->|Yes| ERR4[Record bounded error and stop]
    CAP -->|No| MORE{More bytes in unused_data or file?}
    MORE -->|Yes| HDR
    MORE -->|No| DONE
```

## Detailed Implementation Checklist (TODO)

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: write for a modest executor that cannot hold much in its head. Each E-item is one step (one concern, about one file, executable in one focused pass) and its V-item names each unit it covers with its own check; a plan stays at about 5 E-items and 8 work Scope-Paths, else split it into more child plans (guidance, `IPD-Z603`). Accepted execution states: blocked, failed, pending, performed; terminal gate demands `performed`.

### Task group 1: Share-safety and redaction boundary hardening

- [x] E-01 Tighten `_is_safe_redacted_value` to a schema-aligned key allowlist and handle legacy dict-shaped `environment.variables` in `src/pubrun/bundle/share_safety.py` and `src/pubrun/bundle/redact.py`, with behavior tests in `tests/test_bundle_share_safety.py` and `tests/test_bundle_redact.py`.
  - Depends on: none
  - Expected outcome:
    1. In `src/pubrun/bundle/share_safety.py::_is_safe_redacted_value`, enforce `set(obj.keys()) <= {"representation", "value", "hash", "hash_algorithm", "hash_value"}`, `obj.get("representation") in ("redacted", "suppressed", "unavailable")`, and `value`, `hash`, `hash_algorithm`, and `hash_value` all `None` (matching `schemas/manifest.schema.json` `$defs.redacted_value`). Extra keys such as `{"representation": "redacted", "raw": "secret"}` or non-null `hash_algorithm` return `False`, while `{"representation": "redacted"}` and `{"representation": "unavailable", "value": None}` remain `True`.
    2. In `src/pubrun/bundle/share_safety.py::IdentityContext.from_manifest_and_runtime`, handle `isinstance(variables, Mapping)` in addition to `list` for `environment.variables`, extracting `home_dirs`, `usernames`, and `hostnames` from both plain `str` values and `Mapping` values with `representation == "plain"` and string `value`.
    3. In `src/pubrun/bundle/redact.py::redact_manifest_for_bundle` (step `# 14. Environment variables`), handle `isinstance(env_sec.get("variables"), dict)` in addition to `list`: for secret (`_is_bundle_secret_key`) or identifying (`env_name.upper() in _IDENTIFYING_ENV_VARS`) keys, replace any value failing `_is_safe_redacted_value` with `{"representation": "redacted"}` (bumping `"environment"`); for other keys, scrub plain string values or `{"representation": "plain", "value": str}` via `_redact_value_string_heuristics` + `_scrub_string`, and replace hashed or non-safe dicts and non-null non-strings with `{"representation": "redacted"}`.
    4. In `src/pubrun/bundle/share_safety.py::_check_manifest_structural` (Rule group 2), handle `isinstance(env_vars, Mapping)` in addition to `list`: emit `unredacted_env_var` for any secret or identifying key whose value fails `_is_safe_redacted_value`, and for any other key whose mapping value has `representation == "hashed"` or non-null `hash`/`hash_value`/`hash_algorithm`. Never echo sensitive keys in `location` (use `environment.variables.<redacted-key>` if `_scan_string_rules(env_name, identity=identity)` reports any issue, else `environment.variables.{env_name}`).
    5. Preserve any sibling edits from `gjtlc8`, `lmu6rh`, or `d30p1u` in `share_safety.py` and `redact.py`. Add behavior tests in `tests/test_bundle_share_safety.py` and `tests/test_bundle_redact.py` (building synthetic home paths and tokens dynamically without static literals) verifying extra-key rejection, `{"representation": "unavailable", "value": None}` acceptance, non-null `hash_algorithm` rejection, and legacy dict-shaped `environment.variables` identity extraction, redaction, and fail-closed rejection (with `_assert_no_raw_echo`).
  - Execution state: performed

- [x] E-02 Traverse `tuple` containers and split JSONL strictly on `\n` in `src/pubrun/bundle/share_safety.py` and `src/pubrun/bundle/redact.py`, with behavior tests in `tests/test_bundle_share_safety.py` and `tests/test_bundle_redact.py`.
  - Depends on: E-01
  - Expected outcome:
    1. In `src/pubrun/bundle/redact.py::_scrub_json_tree`, match `isinstance(obj, (list, tuple))` (returning a scrubbed `list` matching JSON array serialization).
    2. In `src/pubrun/bundle/share_safety.py::_walk_json_value`, match `isinstance(obj, (list, tuple))` on sequence recursion and `if not isinstance(v, (dict, list, tuple)):` in the secret-key container recursion guard so in-memory tuples are scanned identically to lists.
    3. In `src/pubrun/bundle/redact.py::redact_events_jsonl_for_bundle` and `src/pubrun/bundle/share_safety.py::check_bundle_members_share_safe` (`suffix == ".jsonl"`), split on `"\n"` and strip a single trailing `"\r"` (`raw_line[:-1] if raw_line.endswith("\r") else raw_line`) instead of calling `str.splitlines()`, so valid RFC 8259 JSON strings containing literal `U+2028`, `U+2029`, or `U+0085` are not split mid-record.
    4. Preserve sibling edits in `share_safety.py` and `redact.py`. Add behavior tests in `tests/test_bundle_share_safety.py` and `tests/test_bundle_redact.py` verifying in-memory `tuple` redaction and leak detection (including nested tuples under secret keys) and JSONL round-tripping + share-safety validation of records containing literal `U+2028`, `U+2029`, and `U+0085` (both clean and containing a leak).
  - Execution state: performed

### Task group 2: Archive export, verification, and RO-Crate boundaries

- [x] E-03 Harden `src/pubrun/bundle/export.py` against `zlib.error`, NUL-byte paths, out-of-range timestamps, concatenated multi-member gzip `FNAME` headers, and dangling symlinks, with behavior tests in `tests/test_bundle_export.py`.
  - Depends on: none
  - Expected outcome:
    1. Add `import zlib` to `src/pubrun/bundle/export.py`. Expand exception handlers in `_read_zip_in_memory` and `_read_targz_in_memory` to catch `zlib.error` so corrupt DEFLATE streams return `BundleVerifyResult(valid=False, ...)` instead of raising.
    2. In `src/pubrun/bundle/export.py::verify_bundle`, catch `(OSError, ValueError)` around `os.stat(path)` so NUL-containing paths return `BundleVerifyResult(valid=False, ...)` without raising.
    3. In `src/pubrun/bundle/export.py::_resolve_created_timestamp`, validate that `datetime.fromtimestamp(val, tz=timezone.utc)` succeeds, catching `(ValueError, OverflowError, OSError)` and raising `ValueError`. In `src/pubrun/bundle/export.py::_write_archive_atomically`, clamp `gz_mtime = min(0xFFFFFFFF, max(0, int(created_at_ts)))` for `gzip.GzipFile(mtime=gz_mtime)` (and `tar_mtime = gz_mtime`) so timestamps `>= 2**32` (such as `4300000000`) export `.tar.gz` cleanly without `struct.error`.
    4. In `src/pubrun/bundle/export.py::_inspect_gzip_header(archive_path: Path, *, stream_cap: int = _DEFAULT_MAX_UNCOMPRESSED_BYTES) -> List[str]`, walk concatenated gzip members in bounded chunks using `zlib.decompressobj(16 + zlib.MAX_WBITS)`: check every member's 10-byte header (`\x1f\x8b`, compression method `8`, and `FLG & 0x08` `FNAME`), preserve the exact existing error substrings (`"Invalid gzip header in .tar.gz archive"`, `"Unsupported gzip compression method: ..."`, `"Gzip header embeds FNAME filename metadata (flags & 0x08 is set)"`), drain `decomp.unconsumed_tail` while tracking cumulative decompressed bytes against `stream_cap`, cap member count at `_MAX_GZIP_MEMBERS = 1000`, ignore RFC 1952 trailing NUL padding after a valid member, catch `zlib.error` cleanly, and pass `stream_cap=stream_cap` from `_read_targz_in_memory` (computing `stream_cap` before calling `_inspect_gzip_header` and avoiding a second bomb decompression when `_inspect_gzip_header` already exceeded `stream_cap`).
    5. In `src/pubrun/bundle/export.py::export_bundle`, check `exists() or is_symlink()` at BOTH overwrite-protection gates (explicit `output_path` and auto-derived default `output_path`) when `not options.force` so dangling symlinks raise `FileExistsError`.
    6. Preserve any sibling edits from `15v5mh` or `8h0pq4` in `export.py` and `tests/test_bundle_export.py`. Add behavior tests in `tests/test_bundle_export.py` covering corrupt DEFLATE zip (`zlib.error`), NUL-byte path in `verify_bundle`, `created_at_utc=4300000000` `.tar.gz` export and `created_at_utc=1e15` `ValueError`, concatenated 2-member gzip with `FNAME` in member 2 rejected, oversized gzip bomb bounded by `stream_cap`, and dangling symlink raising `FileExistsError` when `force=False` (skipping cleanly if `os.symlink` raises `(OSError, NotImplementedError)` on unprivileged Windows).
  - Execution state: performed

- [x] E-04 Harden `src/pubrun/bundle/rocrate.py::_safe_contextual_file_name` against `/.` and `/..` segments, trailing slashes, and unsafe `label` fallthrough, with behavior tests in `tests/test_bundle_rocrate.py`.
  - Depends on: none
  - Expected outcome:
    1. In `src/pubrun/bundle/rocrate.py::_safe_contextual_file_name`, for both `raw_path` and slash-containing `raw_label`, inspect the final non-empty raw segment (`stripped = norm.rstrip("/"); raw_last = stripped.rsplit("/", 1)[-1]`) BEFORE calling `PurePosixPath(norm).name`, rejecting `""`, `"."`, `".."`, `"<redacted>"`, and `"[REDACTED]"` (and stripping `_WINDOWS_DRIVE_PREFIX_RE`).
    2. When `raw_label` contains `"/"` (or `"\\"` normalized to `"/"`) and does not yield a valid safe basename, return `fallback` directly instead of falling through to `raw_label.strip()`. For non-slash `raw_label`, also strip `_WINDOWS_DRIVE_PREFIX_RE` and reject `""`, `"."`, `".."`, `"<redacted>"`, and `"[REDACTED]"`, returning `fallback`.
    3. Preserve any sibling edits from `8h0pq4` in `tests/test_bundle_rocrate.py`. Add behavior tests in `tests/test_bundle_rocrate.py` (using dynamic home paths) covering `path` ending in `/.`, `/./`, `/..`, and `C:\Users\alice\.`, `label="/var/secret/.."`, `label="/home/alice/."`, `label=".."`, and `label="<redacted>"`, confirming safe `fallback` return with zero leaked path or username segments.
  - Execution state: performed

### Task group 3: Combined regression and cross-platform type validation

- [x] E-05 Run all targeted bundle `pytest` suites and all three CI `mypy` platform checks.
  - Depends on: E-01, E-02, E-03, E-04
  - Expected outcome: `python -m pytest tests/test_bundle_share_safety.py tests/test_bundle_redact.py tests/test_bundle_export.py tests/test_bundle_rocrate.py tests/test_bundle_cli.py -v -p randomly` and all three CI `mypy` platform forms (`mypy`, `mypy --platform win32`, `mypy --platform darwin`) pass with exit code `0`.
  - Execution state: performed

## Project conventions discovered (Step 0)

- `src/pubrun/bundle/` is Python 3.8+ standard-library-only, CLI-only (never loaded on `import pubrun`), and enforces a fail-closed pre-write gate (`BundleShareSafetyError` with non-echoing findings and zero bytes written on failure).
- `schemas/manifest.schema.json` `$defs.redacted_value` sets `additionalProperties: false` and permits keys `representation`, `value`, `hash`, `hash_algorithm`, and `hash_value`.
- `verify_bundle()` must never raise on archive, format, integrity, RO-Crate, or share-safety failures; it always returns `BundleVerifyResult(valid=False, ...)`.
- Bundle tests construct synthetic home paths and fake tokens dynamically (`_linux_home`, `_win_home`, `_fake_tok`) so static path/secret literals never trip the repository leak sanitizer.
- Sibling plan `gjtlc8` (reviewed `go-pending-approval`) owns `BUG-17` (multi-line PEM block redaction and `END`/PGP detection); `lmu6rh` (reviewed `go-pending-approval`) owns `invocation.executable` and `directory_fingerprint` schema keys; `d30p1u` optimizes `_scrub_string` and `IdentityContext` matchers; `15v5mh` bounds `events.jsonl` and cumulative export bytes in `export.py`; `8h0pq4` adds `.tar.gz` and RO-Crate tests pinning exact `_inspect_gzip_header` error substrings.
- Tests exercise real redaction/export/verification APIs without code-pinning.

## Findings

| ID | Severity | Remediation Risk | Persona | Finding |
|---|---|---|---|---|
| EC-43 | High | Medium (security) | Security / QA Engineer | `src/pubrun/bundle/share_safety.py` (`_PEM_PRIVATE_KEY_RE`, `check_text_share_safe`) and `src/pubrun/bundle/redact.py` (`_scrub_string`, `_redact_multiline_diagnostic`): redacts only the `BEGIN` header of multi-line PEM private keys. Deferred to sibling plan `gjtlc8` (`BUG-17`). |
| EC-44 | High | Low (security) | Security / QA Engineer | `src/pubrun/bundle/share_safety.py::_is_safe_redacted_value`: checks only `value`/`hash`/`hash_value`, accepting dicts with extra keys like `{"representation": "redacted", "raw": "secret"}` or non-null `hash_algorithm` that bypass both redaction and share-safety validation. |
| EC-45 | High | Low (security) | Security / QA Engineer | `src/pubrun/bundle/share_safety.py` (`IdentityContext.from_manifest_and_runtime`, `_check_manifest_structural`) and `src/pubrun/bundle/redact.py::redact_manifest_for_bundle`: legacy dict-shaped `environment.variables` bypasses identity extraction, `_IDENTIFYING_ENV_VARS`/secret redaction, and share-safety validation completely. |
| EC-46 | High | Low (functionality) | QA Engineer | `src/pubrun/bundle/export.py` (`_read_zip_in_memory`, `_read_targz_in_memory`, `verify_bundle`): corrupt DEFLATE streams raise uncaught `zlib.error`, and NUL-byte paths raise uncaught `ValueError` in `os.stat`, violating `verify_bundle`'s never-raise fail-closed contract. |
| EC-47 | Medium | Low (security) | Security / QA Engineer | `src/pubrun/bundle/redact.py::_scrub_json_tree` and `src/pubrun/bundle/share_safety.py::_walk_json_value`: in-memory `tuple` containers are skipped by both redaction and share-safety validation despite serializing as JSON arrays. |
| EC-48 | Medium | Low (functionality) | QA Engineer | `src/pubrun/bundle/redact.py::redact_events_jsonl_for_bundle` and `src/pubrun/bundle/share_safety.py::check_bundle_members_share_safe`: `str.splitlines()` splits valid RFC 8259 JSONL strings containing U+2028/U+2029/U+0085, causing false `JSONDecodeError`/`invalid_jsonl`. |
| EC-50b | Medium | Low (functionality) | QA Engineer | `src/pubrun/bundle/export.py` (`_resolve_created_timestamp`, `_write_archive_atomically`): `created_at_utc >= 2**32` crashes `gzip.GzipFile` with `struct.error`, and extreme finite floats (`1e15`) crash `datetime.fromtimestamp` with `ValueError`/`OverflowError`/`OSError`. |
| EC-51b | Medium | Medium (security) | Security Engineer | `src/pubrun/bundle/export.py::_inspect_gzip_header`: inspects only the first 10 bytes of `.tar.gz`, allowing a concatenated second gzip member with `FLG & 0x08` (`FNAME`) to bypass filename-metadata checks. |
| EC-54 | Low | Low (functionality) | QA Engineer | `src/pubrun/bundle/export.py::export_bundle`: `output_path.exists()` is `False` for a dangling symlink at both explicit and auto-derived output paths, silently overwriting it even when `force=False`. |
| EC-55 | Low | Low (security) | Security / QA Engineer | `src/pubrun/bundle/rocrate.py::_safe_contextual_file_name`: slash-containing `label` ending in `/..` falls through and returns the raw path, and raw `path` or `label` ending in `/.` or `/./` resolves via `PurePosixPath` to the parent directory/username segment. |

## Proposed changes (ordered, validatable)

1. **`src/pubrun/bundle/share_safety.py` & `src/pubrun/bundle/redact.py` (E-01):** Restrict `_is_safe_redacted_value` to `set(obj.keys()) <= {"representation", "value", "hash", "hash_algorithm", "hash_value"}` with all non-`representation` fields `None`. Handle legacy dict-shaped `environment.variables` in `IdentityContext.from_manifest_and_runtime`, `redact_manifest_for_bundle`, and `_check_manifest_structural` (with non-echoing finding locations).
2. **`src/pubrun/bundle/share_safety.py` & `src/pubrun/bundle/redact.py` (E-02):** Traverse `(list, tuple)` in `_scrub_json_tree` and `_walk_json_value` (including the secret-key container check). Split JSONL records on `"\n"` (stripping a single trailing `"\r"`) rather than `str.splitlines()` in `redact_events_jsonl_for_bundle` and `check_bundle_members_share_safe`.
3. **`src/pubrun/bundle/export.py` (E-03):** Add `import zlib`; catch `zlib.error` in `_read_zip_in_memory` and `_read_targz_in_memory`; catch `(OSError, ValueError)` around `os.stat` in `verify_bundle`. Validate `created_at_utc` via UTC `datetime.fromtimestamp` (catching `(ValueError, OverflowError, OSError)` -> `ValueError`) in `_resolve_created_timestamp`, and clamp gzip/tar `mtime` to `0..0xFFFFFFFF` in `_write_archive_atomically`. Walk concatenated gzip members in `_inspect_gzip_header` (optional `stream_cap`, `_MAX_GZIP_MEMBERS = 1000`, `unconsumed_tail`, trailing NUL handling, preserved error substrings, `zlib.error` catch, short-circuiting tar read on cap breach). Check `exists() or is_symlink()` at both overwrite checks in `export_bundle`.
4. **`src/pubrun/bundle/rocrate.py` (E-04):** In `_safe_contextual_file_name`, validate the final non-empty raw slash-separated segment before `PurePosixPath` for both `path` and slash-containing `label`, strip Windows drive prefixes, reject `("", ".", "..", "<redacted>", "[REDACTED]")`, and return `fallback` whenever a slash-containing `label` has an invalid basename.
5. **Combined validation (E-05):** Run all 5 bundle test suites and all 3 CI `mypy` platform checks.

## Deferred / out of scope (with reason)

- **Multi-line PEM private-key redaction and `END`/PGP detection (`EC-43`):** Duplicates `BUG-17` in already-reviewed sibling plan `gjtlc8` (E-04, E-05, E-06).
  - Carrier: gjtlc8
  - Carrier-Evidence: .aw/records/plans/executed/20261128-a1128-bugs-03-gjtlc8-fix-redaction-subprocess-bytes-and-bundle-share-safety-bugs.ipd.md
- **Unbounded in-memory reads of `events.jsonl` and multi-run archives in `export_bundle` (`EC-51`):** Deferred (`Medium-High` Remediation Risk on `complexity` and `functionality`; tracked in orchestrator `q0ncqb` and bounded caps addressed in sibling plan `15v5mh`).
  - Carrier: q0ncqb
- **`CHANGELOG.md`:** Not edited in this child plan.
  - Carrier-Declined: release notes and changelog entries are drafted from executed plans at release time by `/release-notes`.

## Scope check

- Over-scope: none (`EC-43` removed to avoid duplicating reviewed sibling plan `gjtlc8`).
- Under-scope: none within Remediation Risk threshold.

## Required tests / validation

1. Targeted bundle `pytest` suites:
   `python -m pytest tests/test_bundle_share_safety.py tests/test_bundle_redact.py tests/test_bundle_export.py tests/test_bundle_rocrate.py tests/test_bundle_cli.py -v -p randomly`
2. Cross-platform `mypy` checks (matching `.github/workflows/ci.yml`):
   - `mypy`
   - `mypy --platform win32`
   - `mypy --platform darwin`
3. Skip reporting and CI matrix note: if `os.symlink` raises `(OSError, NotImplementedError)` on an unprivileged Windows runner, report the dangling-symlink test as skipped. Full 3-OS x Python 3.8-3.14 confirmation comes from the CI `test` matrix (per `AGENTS.md` Matrix-validation discipline) and whole-Set verification in sibling plan `386ej4`.

## Spec / documentation sync

N/A: changes reinforce existing fail-closed share-safety, schema-preserving redaction, and scrubbed-header archive verification guarantees already documented in `docs/architecture.md#19. Redaction Model` and `docs/functional_spec.md`.

## Open questions

None.

## Validation and cross-check (verify before reporting done)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands `pass`.

- [x] V-01 validates E-01
  - Required evidence: Pasted `git diff src/pubrun/bundle/share_safety.py src/pubrun/bundle/redact.py` and pasted `python -m pytest tests/test_bundle_share_safety.py tests/test_bundle_redact.py -v -p randomly` output listing passing tests for (1) `{"representation": "redacted", "raw": "secret"}` and non-null `hash_algorithm` rejected by `_is_safe_redacted_value` and redacted by `redact_manifest_for_bundle`, (2) `{"representation": "unavailable", "value": None}` accepted, and (3) legacy dict-shaped `environment.variables` extracted by `IdentityContext.from_manifest_and_runtime`, redacted by `redact_manifest_for_bundle`, and rejected when unredacted/hashed by `_check_manifest_structural` without echoing raw values or unsafe keys.
  - Observed evidence:
    `git diff src/pubrun/bundle/share_safety.py src/pubrun/bundle/redact.py`:
    ```diff
    diff --git a/src/pubrun/bundle/redact.py b/src/pubrun/bundle/redact.py
    index deb737d..88952c5 100644
    --- a/src/pubrun/bundle/redact.py
    +++ b/src/pubrun/bundle/redact.py
    @@ -23,6 +23,7 @@ from pubrun.bundle.share_safety import (
         _REDACTION_MARKERS,
         _SAFE_CONFIG_FILENAMES,
         _SAFE_CONSOLE_FILENAMES,
    +    _SAFE_REDACTED_VALUE_KEYS,
         _SCHEMA_STRUCTURAL_KEYS,
         _WINDOWS_DRIVE_RE,
         _is_bundle_secret_key,
    @@ -302,7 +303,7 @@ def _scrub_json_tree(
                 skip_bare_identity=skip_bare,
             )

    -    if isinstance(obj, list):
    +    if isinstance(obj, (list, tuple)):
             return [
                 _scrub_json_tree(
                     item,
    @@ -391,6 +392,26 @@ def _scrub_json_tree(
         return obj


    +def _tuples_to_lists(obj: Any, _seen: Optional[Dict[int, Any]] = None) -> Any:
    +    """Convert tuple containers to lists so `_redact_any` traverses them like JSON arrays."""
    +    if not isinstance(obj, (dict, list, tuple)):
    +        return obj
    +    seen = {} if _seen is None else _seen
    +    oid = id(obj)
    +    if oid in seen:
    +        return seen[oid]
    +    if isinstance(obj, (list, tuple)):
    +        out_list: List[Any] = []
    +        seen[oid] = out_list
    +        out_list.extend(_tuples_to_lists(item, seen) for item in obj)
    +        return out_list
    +    out_dict: Dict[Any, Any] = {}
    +    seen[oid] = out_dict
    +    for k, v in obj.items():
    +        out_dict[k] = _tuples_to_lists(v, seen)
    +    return out_dict
    +
    +
     def _redact_freeform_object(
         obj: Any,
         *,
    @@ -402,7 +423,7 @@ def _redact_freeform_object(
         schema_extensions_top_level: bool = False,
     ) -> Any:
         """Apply bundle-normalized `_redact_any` plus key and string scrubbing."""
    -    redacted = _redact_any(obj, norm_cfg)
    +    redacted = _redact_any(_tuples_to_lists(obj), norm_cfg)
         return _scrub_json_tree(
             redacted,
             identity=identity,
    @@ -686,37 +707,85 @@ def redact_manifest_for_bundle(

         # 14. Environment variables
         env_sec = out.get("environment")
    -    if isinstance(env_sec, dict) and isinstance(env_sec.get("variables"), list):
    -        for entry in env_sec["variables"]:
    -            if not isinstance(entry, dict):
    -                continue
    -            env_name = entry.get("name")
    -            val_obj = entry.get("value")
    -            if isinstance(env_name, str) and (
    -                _is_bundle_secret_key(env_name, config)
    -                or env_name.upper() in _IDENTIFYING_ENV_VARS
    -            ):
    -                if not _is_safe_redacted_value(val_obj):
    -                    entry["value"] = {"representation": "redacted"}
    -                    _bump(counts, "environment")
    -            else:
    -                if isinstance(val_obj, dict):
    -                    rep = val_obj.get("representation")
    -                    if rep == "plain":
    -                        raw_val = val_obj.get("value")
    -                        if isinstance(raw_val, str):
    +    if isinstance(env_sec, dict):
    +        env_vars = env_sec.get("variables")
    +        if isinstance(env_vars, list):
    +            for entry in env_vars:
    +                if not isinstance(entry, dict):
    +                    continue
    +                env_name = entry.get("name")
    +                val_obj = entry.get("value")
    +                if isinstance(env_name, str) and (
    +                    _is_bundle_secret_key(env_name, config)
    +                    or env_name.upper() in _IDENTIFYING_ENV_VARS
    +                ):
    +                    if not _is_safe_redacted_value(val_obj):
    +                        entry["value"] = {"representation": "redacted"}
    +                        _bump(counts, "environment")
    +                else:
    +                    if isinstance(val_obj, dict):
    +                        rep = val_obj.get("representation")
    +                        if (
    +                            rep == "plain"
    +                            and set(val_obj.keys()) <= _SAFE_REDACTED_VALUE_KEYS
    +                            and val_obj.get("hash") is None
    +                            and val_obj.get("hash_value") is None
    +                            and val_obj.get("hash_algorithm") is None
    +                        ):
    +                            raw_val = val_obj.get("value")
    +                            if isinstance(raw_val, str):
    +                                heur = _redact_value_string_heuristics(raw_val, norm_cfg)
    +                                if heur != raw_val:
    +                                    _bump(counts, "environment")
    +                                val_obj["value"] = _scrub_string(
    +                                    heur, identity=identity, counts=counts
    +                                )
    +                        elif rep == "hashed" or not _is_safe_redacted_value(val_obj):
    +                            entry["value"] = {"representation": "redacted"}
    +                            _bump(counts, "environment")
    +                    elif val_obj is not None:
    +                        entry["value"] = {"representation": "redacted"}
    +                        _bump(counts, "environment")
    +        elif isinstance(env_vars, dict):
    +            for env_name, val_obj in list(env_vars.items()):
    +                if isinstance(env_name, str) and (
    +                    _is_bundle_secret_key(env_name, config)
    +                    or env_name.upper() in _IDENTIFYING_ENV_VARS
    +                ):
    +                    if not _is_safe_redacted_value(val_obj):
    +                        env_vars[env_name] = {"representation": "redacted"}
    +                        _bump(counts, "environment")
    +                else:
    +                    if isinstance(val_obj, str):
    +                        heur = _redact_value_string_heuristics(val_obj, norm_cfg)
    +                        if heur != val_obj:
    +                            _bump(counts, "environment")
    +                        env_vars[env_name] = _scrub_string(
    +                            heur, identity=identity, counts=counts
    +                        )
    +                    elif isinstance(val_obj, dict):
    +                        rep = val_obj.get("representation")
    +                        if (
    +                            rep == "plain"
    +                            and isinstance(val_obj.get("value"), str)
    +                            and set(val_obj.keys()) <= _SAFE_REDACTED_VALUE_KEYS
    +                            and val_obj.get("hash") is None
    +                            and val_obj.get("hash_value") is None
    +                            and val_obj.get("hash_algorithm") is None
    +                        ):
    +                            raw_val = val_obj["value"]
                                 heur = _redact_value_string_heuristics(raw_val, norm_cfg)
                                 if heur != raw_val:
                                     _bump(counts, "environment")
                                 val_obj["value"] = _scrub_string(
                                     heur, identity=identity, counts=counts
                                 )
    -                    elif rep == "hashed" or not _is_safe_redacted_value(val_obj):
    -                        entry["value"] = {"representation": "redacted"}
    +                        elif rep == "hashed" or not _is_safe_redacted_value(val_obj):
    +                            env_vars[env_name] = {"representation": "redacted"}
    +                            _bump(counts, "environment")
    +                    elif val_obj is not None:
    +                        env_vars[env_name] = {"representation": "redacted"}
                             _bump(counts, "environment")
    -                elif val_obj is not None:
    -                    entry["value"] = {"representation": "redacted"}
    -                    _bump(counts, "environment")

         # 15. Data files provenance (note `realpath` has no underscore in schema)
         data_files = out.get("data_files")
    @@ -922,7 +991,9 @@ def redact_events_jsonl_for_bundle(
         from pubrun.writer import _sanitize_json_value

         out_lines: List[str] = []
    -    for raw_line in raw_jsonl.splitlines():
    +    for raw_line in raw_jsonl.split("\n"):
    +        if raw_line.endswith("\r"):
    +            raw_line = raw_line[:-1]
             if not raw_line.strip():
                 continue
             parsed = json.loads(raw_line)
    diff --git a/src/pubrun/bundle/share_safety.py b/src/pubrun/bundle/share_safety.py
    index 5d3427f..2aeb04b 100644
    --- a/src/pubrun/bundle/share_safety.py
    +++ b/src/pubrun/bundle/share_safety.py
    @@ -734,9 +734,16 @@ def _is_bundle_secret_key(key: str, config: Optional[Dict[str, Any]] = None) ->
         return False


    +_SAFE_REDACTED_VALUE_KEYS: FrozenSet[str] = frozenset(
    +    {"representation", "value", "hash", "hash_algorithm", "hash_value"}
    +)
    +
    +
     def _is_safe_redacted_value(obj: Any) -> bool:
         """Return True only for schema-valid non-plain, non-hashed redacted_value objects."""
    -    if not isinstance(obj, dict):
    +    if not isinstance(obj, Mapping):
    +        return False
    +    if not (set(obj.keys()) <= _SAFE_REDACTED_VALUE_KEYS):
             return False
         if obj.get("representation") not in ("redacted", "suppressed", "unavailable"):
             return False
    @@ -744,6 +751,8 @@ def _is_safe_redacted_value(obj: Any) -> bool:
             return False
         if obj.get("hash") is not None:
             return False
    +    if obj.get("hash_algorithm") is not None:
    +        return False
         if obj.get("hash_value") is not None:
             return False
         return True
    @@ -942,32 +951,52 @@ class IdentityContext:

                 env_info = manifest.get("environment")
                 if isinstance(env_info, Mapping):
    +                def _collect_env_identity(
    +                    env_name: Any,
    +                    env_val_obj: Any,
    +                    *,
    +                    allow_plain_str: bool,
    +                ) -> None:
    +                    if not isinstance(env_name, str):
    +                        return
    +                    raw_val: Any = None
    +                    if allow_plain_str and isinstance(env_val_obj, str):
    +                        raw_val = env_val_obj
    +                    elif (
    +                        isinstance(env_val_obj, Mapping)
    +                        and env_val_obj.get("representation") == "plain"
    +                    ):
    +                        raw_val = env_val_obj.get("value")
    +                    if not isinstance(raw_val, str) or not raw_val:
    +                        return
    +                    upper = env_name.upper()
    +                    if upper in _HOME_ENV_KEYS_UPPER:
    +                        for cand in _clean_home_dir_candidates(raw_val):
    +                            home_dirs.add(cand)
    +                        _collect_paths(raw_val)
    +                    elif upper in _USER_ENV_KEYS_UPPER:
    +                        if _is_valid_identity_token(raw_val):
    +                            usernames.add(raw_val)
    +                    elif upper in _HOST_ENV_KEYS_UPPER:
    +                        _add_hostname_needles(raw_val, hostnames)
    +
                     variables = env_info.get("variables")
                     if isinstance(variables, list):
                         for entry in variables:
                             if not isinstance(entry, Mapping):
                                 continue
    -                        env_name = entry.get("name")
    -                        env_val_obj = entry.get("value")
    -                        if (
    -                            not isinstance(env_name, str)
    -                            or not isinstance(env_val_obj, Mapping)
    -                            or env_val_obj.get("representation") != "plain"
    -                        ):
    -                            continue
    -                        raw_val = env_val_obj.get("value")
    -                        if not isinstance(raw_val, str) or not raw_val:
    -                            continue
    -                        upper = env_name.upper()
    -                        if upper in _HOME_ENV_KEYS_UPPER:
    -                            for cand in _clean_home_dir_candidates(raw_val):
    -                                home_dirs.add(cand)
    -                            _collect_paths(raw_val)
    -                        elif upper in _USER_ENV_KEYS_UPPER:
    -                            if _is_valid_identity_token(raw_val):
    -                                usernames.add(raw_val)
    -                        elif upper in _HOST_ENV_KEYS_UPPER:
    -                            _add_hostname_needles(raw_val, hostnames)
    +                        _collect_env_identity(
    +                            entry.get("name"),
    +                            entry.get("value"),
    +                            allow_plain_str=False,
    +                        )
    +                elif isinstance(variables, Mapping):
    +                    for env_name, env_val_obj in variables.items():
    +                        _collect_env_identity(
    +                            env_name,
    +                            env_val_obj,
    +                            allow_plain_str=True,
    +                        )

             if include_runtime:
                 try:
    @@ -1269,7 +1298,7 @@ def _walk_json_value(
                 )
             return

    -    if isinstance(obj, list):
    +    if isinstance(obj, (list, tuple)):
             for idx, item in enumerate(obj):
                 _walk_json_value(
                     item,
    @@ -1334,7 +1363,7 @@ def _walk_json_value(
                         )
                         # Do not recurse into unredacted secret dict to avoid echoing or duplicate noise,
                         # unless it is a container whose keys might themselves be unsafe.
    -                    if not isinstance(v, (dict, list)):
    +                    if not isinstance(v, (dict, list, tuple)):
                             continue

                 child_in_schema = in_schema_object and (k not in _FREEFORM_DICT_KEYS)
    @@ -1598,10 +1627,11 @@ def _check_manifest_structural(
                                 message="sensitive or identifying environment variable is not safely redacted",
                             )
                         )
    -            elif isinstance(env_val, dict) and (
    +            elif isinstance(env_val, Mapping) and (
                     env_val.get("representation") == "hashed"
                     or env_val.get("hash") is not None
                     or env_val.get("hash_value") is not None
    +                or env_val.get("hash_algorithm") is not None
                 ):
                     findings.append(
                         ShareSafetyFinding(
    @@ -1611,6 +1641,68 @@ def _check_manifest_structural(
                             message="environment variable must not carry a hashed representation or hash digest in a shareable bundle",
                         )
                     )
    +            elif (
    +                isinstance(env_val, Mapping)
    +                and env_val.get("representation") in ("redacted", "suppressed", "unavailable")
    +                and not _is_safe_redacted_value(env_val)
    +            ):
    +                findings.append(
    +                    ShareSafetyFinding(
    +                        member=member,
    +                        location=f"environment.variables[{idx}]",
    +                        rule_id="unredacted_env_var",
    +                        message="environment variable redacted_value contains disallowed fields",
    +                    )
    +                )
    +    elif isinstance(env_vars, Mapping):
    +        for env_name, env_val in env_vars.items():
    +            if not isinstance(env_name, str):
    +                continue
    +            loc = (
    +                "environment.variables.<redacted-key>"
    +                if _scan_string_rules(env_name, identity=identity)
    +                else f"environment.variables.{env_name}"
    +            )
    +            if (
    +                _is_bundle_secret_key(env_name, config)
    +                or env_name.upper() in _IDENTIFYING_ENV_VARS
    +            ):
    +                if not _is_safe_redacted_value(env_val):
    +                    findings.append(
    +                        ShareSafetyFinding(
    +                            member=member,
    +                            location=loc,
    +                            rule_id="unredacted_env_var",
    +                            message="sensitive or identifying environment variable is not safely redacted",
    +                        )
    +                    )
    +            elif isinstance(env_val, Mapping) and (
    +                env_val.get("representation") == "hashed"
    +                or env_val.get("hash") is not None
    +                or env_val.get("hash_value") is not None
    +                or env_val.get("hash_algorithm") is not None
    +            ):
    +                findings.append(
    +                    ShareSafetyFinding(
    +                        member=member,
    +                        location=loc,
    +                        rule_id="unredacted_env_var",
    +                        message="environment variable must not carry a hashed representation or hash digest in a shareable bundle",
    +                    )
    +                )
    +            elif (
    +                isinstance(env_val, Mapping)
    +                and env_val.get("representation") in ("redacted", "suppressed", "unavailable")
    +                and not _is_safe_redacted_value(env_val)
    +            ):
    +                findings.append(
    +                    ShareSafetyFinding(
    +                        member=member,
    +                        location=loc,
    +                        rule_id="unredacted_env_var",
    +                        message="environment variable redacted_value contains disallowed fields",
    +                    )
    +                )

         # Rule group 3: Git remote URI safety.
         git_remote = _get_dotted(manifest, "git.remote_url")
    @@ -1991,7 +2083,8 @@ def check_bundle_members_share_safe(
                     )
                     all_findings.extend(rep.findings)
                 elif suffix == ".jsonl":
    -                for line_no, line in enumerate(text.splitlines(), start=1):
    +                for line_no, raw_line in enumerate(text.split("\n"), start=1):
    +                    line = raw_line[:-1] if raw_line.endswith("\r") else raw_line
                         if not line.strip():
                             continue
                         try:
    ```
    `python -m pytest tests/test_bundle_share_safety.py tests/test_bundle_redact.py -v -p randomly` (exit 0):
    ```text
    Using --randomly-seed=2607533842
    collected 169 items
    tests/test_bundle_redact.py::TestRedactedValueAllowlistAndLegacyEnvDictRedaction::test_redact_manifest_handles_legacy_dict_environment_variables PASSED [ 20%]
    tests/test_bundle_redact.py::TestRedactedValueAllowlistAndLegacyEnvDictRedaction::test_redact_manifest_replaces_extra_key_and_hash_algorithm_redacted_values PASSED [ 20%]
    tests/test_bundle_share_safety.py::TestRedactedValueAllowlistAndLegacyEnvDict::test_is_safe_redacted_value_strict_allowlist_and_null_fields PASSED [ 71%]
    tests/test_bundle_share_safety.py::TestRedactedValueAllowlistAndLegacyEnvDict::test_manifest_rejects_extra_key_and_hash_algorithm_and_accepts_unavailable PASSED [ 72%]
    tests/test_bundle_share_safety.py::TestRedactedValueAllowlistAndLegacyEnvDict::test_identity_context_extracts_from_legacy_dict_environment_variables PASSED [ 72%]
    tests/test_bundle_share_safety.py::TestRedactedValueAllowlistAndLegacyEnvDict::test_legacy_dict_environment_variables_structural_validation_no_echo PASSED [ 73%]
    ============================= 169 passed in 15.08s =============================
    ```
  - Result: pass

- [x] V-02 validates E-02
  - Required evidence: Pasted `git diff src/pubrun/bundle/share_safety.py src/pubrun/bundle/redact.py` and pasted `python -m pytest tests/test_bundle_share_safety.py tests/test_bundle_redact.py -v -p randomly` output listing passing tests for (1) in-memory `tuple` redaction and leak detection (including nested tuples under secret keys) and (2) `redact_events_jsonl_for_bundle` and `check_bundle_members_share_safe` preserving valid RFC 8259 JSONL lines containing literal `U+2028`, `U+2029`, and `U+0085` (both clean and with leaks).
  - Observed evidence:
    `git diff src/pubrun/bundle/share_safety.py src/pubrun/bundle/redact.py` (see full diff pasted in V-01 covering `(list, tuple)` in `_scrub_json_tree` and `_walk_json_value`, `_tuples_to_lists` in `_redact_freeform_object`, and strict `split("\n")` with trailing `"\r"` strip in `redact_events_jsonl_for_bundle` and `check_bundle_members_share_safe`).
    `python -m pytest tests/test_bundle_share_safety.py tests/test_bundle_redact.py -v -p randomly` (exit 0):
    ```text
    Using --randomly-seed=2607533842
    collected 169 items
    tests/test_bundle_redact.py::TestTupleRedactionAndStrictJsonlSplitting::test_redact_events_jsonl_preserves_unicode_line_separators PASSED [ 21%]
    tests/test_bundle_redact.py::TestTupleRedactionAndStrictJsonlSplitting::test_redact_in_memory_tuples_and_nested_secret_keys PASSED [ 21%]
    tests/test_bundle_share_safety.py::TestTupleTraversalAndStrictJsonlSplitting::test_in_memory_tuple_and_nested_secret_key_tuple_detected_without_echo PASSED [ 99%]
    tests/test_bundle_share_safety.py::TestTupleTraversalAndStrictJsonlSplitting::test_jsonl_strict_newline_splitting_preserves_unicode_line_separators PASSED [100%]
    ============================= 169 passed in 15.08s =============================
    ```
  - Result: pass

- [x] V-03 validates E-03
  - Required evidence: Pasted `git diff src/pubrun/bundle/export.py` and pasted `python -m pytest tests/test_bundle_export.py -v -p randomly` output listing passing tests for (1) corrupt DEFLATE zip (`zlib.error`) returning `valid=False`, (2) NUL-byte path in `verify_bundle` returning `valid=False`, (3) `created_at_utc=4300000000` exporting `.tar.gz` cleanly while `1e15` raises `ValueError`, (4) concatenated 2-member gzip with `FNAME` in member 2 rejected with `FNAME` error, (5) oversized gzip bomb bounded by `stream_cap` without raising, and (6) dangling symlink at explicit and default output paths raising `FileExistsError` when `force=False` (reported as skipped if `os.symlink` is unavailable on Windows).
  - Observed evidence:
    `git diff src/pubrun/bundle/export.py`:
    ```diff
    diff --git a/src/pubrun/bundle/export.py b/src/pubrun/bundle/export.py
    index d33deb5..8c7d941 100644
    --- a/src/pubrun/bundle/export.py
    +++ b/src/pubrun/bundle/export.py
    @@ -25,6 +25,7 @@ import time
     from typing import Any, Dict, IO, List, Mapping, Optional, Sequence, Set, Tuple
     import uuid
     import zipfile
    +import zlib

     from pubrun.bundle.redact import (
         redact_config_for_bundle,
    @@ -48,6 +49,7 @@ _BUNDLE_TYPE = "pubrun-bundle"
     _DEFAULT_MAX_LOG_BYTES = 50 * 1024 * 1024
     _DEFAULT_MAX_UNCOMPRESSED_BYTES = 256 * 1024 * 1024
     _DEFAULT_MAX_MEMBERS = 10_000
    +_MAX_GZIP_MEMBERS = 1000
     _READ_CHUNK_BYTES = 64 * 1024

     _HYDRABLE_SECTIONS: Tuple[str, ...] = (
    @@ -242,7 +244,14 @@ def _resolve_created_timestamp(created_at_utc: Optional[float]) -> float:
             or not math.isfinite(created_at_utc)
         ):
             raise ValueError("created_at_utc must be a finite numeric epoch timestamp")
    -    return float(created_at_utc)
    +    val = float(created_at_utc)
    +    try:
    +        datetime.fromtimestamp(val, tz=timezone.utc)
    +    except (ValueError, OverflowError, OSError) as exc:
    +        raise ValueError(
    +            f"created_at_utc is outside the supported UTC timestamp range: {exc}"
    +        ) from exc
    +    return val


     def _media_type_for_path(posix_path: str) -> str:
    @@ -402,12 +411,13 @@ def _write_archive_atomically(
                             zi.external_attr = (0o100644 & 0xFFFF) << 16
                             zf.writestr(zi, members[name], compress_type=zipfile.ZIP_DEFLATED)
                 elif fmt == "tar.gz":
    -                tar_mtime = max(0, int(created_at_ts))
    +                gz_mtime = min(0xFFFFFFFF, max(0, int(created_at_ts)))
    +                tar_mtime = gz_mtime
                     with gzip.GzipFile(
                         filename="",
                         mode="wb",
                         fileobj=raw_f,
    -                    mtime=tar_mtime,
    +                    mtime=gz_mtime,
                     ) as gz_f:
                         with tarfile.open(
                             fileobj=gz_f,
    @@ -487,7 +497,11 @@ def export_bundle(
         explicit_output = Path(options.output_path) if options.output_path is not None else None
         fmt = infer_bundle_format(explicit_output, options.format)

    -    if explicit_output is not None and explicit_output.exists() and not options.force:
    +    if (
    +        explicit_output is not None
    +        and (explicit_output.exists() or explicit_output.is_symlink())
    +        and not options.force
    +    ):
             raise FileExistsError(
                 f"Destination archive already exists: {explicit_output} (use force=True to overwrite)"
             )
    @@ -786,7 +800,7 @@ def export_bundle(
             if explicit_output is not None
             else Path(default_bundle_filename(run_ids_out, fmt, created_at_utc=created_at_ts))
         )
    -    if output_path.exists() and not options.force:
    +    if (output_path.exists() or output_path.is_symlink()) and not options.force:
             raise FileExistsError(
                 f"Destination archive already exists: {output_path} (use force=True to overwrite)"
             )
    @@ -1042,28 +1056,138 @@ def _read_zip_in_memory(
                         break
                     total_uncompressed += read_len
                     members[name] = payload
    -    except (zipfile.BadZipFile, zipfile.LargeZipFile, RuntimeError, EOFError, OSError, ValueError) as exc:
    +    except (
    +        zipfile.BadZipFile,
    +        zipfile.LargeZipFile,
    +        zlib.error,
    +        RuntimeError,
    +        EOFError,
    +        OSError,
    +        ValueError,
    +    ) as exc:
             errors.append(f"Corrupt or unreadable zip archive: {exc}")
             aborted = True

         return members, errors, aborted


    -def _inspect_gzip_header(archive_path: Path) -> List[str]:
    -    """Inspect the raw gzip header for embedded FNAME metadata."""
    +def _inspect_gzip_header(
    +    archive_path: Path,
    +    *,
    +    stream_cap: int = _DEFAULT_MAX_UNCOMPRESSED_BYTES,
    +) -> List[str]:
    +    """Inspect every concatenated gzip member header for FNAME metadata within bounds."""
    +    effective_cap = max(0, stream_cap)
         errors: List[str] = []
         try:
             with open(archive_path, "rb") as fh:
    -            hdr = fh.read(10)
    +            pending = b""
    +            eof = False
    +            total_decompressed = 0
    +            member_idx = 0
    +
    +            def _fill(needed: int) -> None:
    +                nonlocal pending, eof
    +                while not eof and len(pending) < needed:
    +                    chunk = fh.read(_READ_CHUNK_BYTES)
    +                    if not chunk:
    +                        eof = True
    +                        break
    +                    pending += chunk
    +
    +            while True:
    +                _fill(10)
    +                if member_idx == 0:
    +                    if len(pending) < 10 or pending[:2] != b"\x1f\x8b":
    +                        return ["Invalid gzip header in .tar.gz archive"]
    +                else:
    +                    if not pending:
    +                        break
    +                    if len(pending) < 10 or pending[:2] != b"\x1f\x8b":
    +                        all_nul = not pending.strip(b"\x00")
    +                        while all_nul and not eof:
    +                            chunk = fh.read(_READ_CHUNK_BYTES)
    +                            if not chunk:
    +                                eof = True
    +                                break
    +                            if chunk.strip(b"\x00"):
    +                                all_nul = False
    +                                break
    +                        if all_nul:
    +                            break
    +                        errors.append("Invalid gzip header in trailing .tar.gz member")
    +                        break
    +
    +                if member_idx >= _MAX_GZIP_MEMBERS:
    +                    errors.append(
    +                        f"Gzip archive member count exceeds limit ({_MAX_GZIP_MEMBERS})"
    +                    )
    +                    break
    +
    +                hdr = pending[:10]
    +                if hdr[2] != 8:
    +                    errors.append(f"Unsupported gzip compression method: {hdr[2]}")
    +                    break
    +
    +                flg = hdr[3]
    +                if flg & 0x08:
    +                    fname_err = (
    +                        "Gzip header embeds FNAME filename metadata (flags & 0x08 is set)"
    +                    )
    +                    if fname_err not in errors:
    +                        errors.append(fname_err)
    +
    +                decomp = zlib.decompressobj(16 + zlib.MAX_WBITS)
    +                buf = pending
    +                pending = b""
    +                try:
    +                    while not decomp.eof:
    +                        if not buf:
    +                            if eof:
    +                                break
    +                            buf = fh.read(_READ_CHUNK_BYTES)
    +                            if not buf:
    +                                eof = True
    +                                break
    +                        remaining = effective_cap - total_decompressed
    +                        max_out = min(_READ_CHUNK_BYTES, remaining + 1)
    +                        out = decomp.decompress(buf, max_out)
    +                        total_decompressed += len(out)
    +                        if total_decompressed > effective_cap:
    +                            errors.append(
    +                                f"Archive uncompressed stream exceeds max_uncompressed_bytes "
    +                                f"limit ({effective_cap} bytes)"
    +                            )
    +                            return errors
    +                        while decomp.unconsumed_tail and not decomp.eof:
    +                            prev_tail = decomp.unconsumed_tail
    +                            remaining = effective_cap - total_decompressed
    +                            max_out = min(_READ_CHUNK_BYTES, remaining + 1)
    +                            out = decomp.decompress(prev_tail, max_out)
    +                            total_decompressed += len(out)
    +                            if total_decompressed > effective_cap:
    +                                errors.append(
    +                                    f"Archive uncompressed stream exceeds max_uncompressed_bytes "
    +                                    f"limit ({effective_cap} bytes)"
    +                                )
    +                                return errors
    +                            if not out and decomp.unconsumed_tail == prev_tail:
    +                                errors.append(
    +                                    "Corrupt gzip stream in .tar.gz archive: decompressor stalled"
    +                                )
    +                                return errors
    +                        buf = b""
    +                    if not decomp.eof:
    +                        errors.append("Truncated or corrupt gzip member in .tar.gz archive")
    +                        break
    +                except zlib.error as exc:
    +                    errors.append(f"Corrupt gzip stream in .tar.gz archive: {exc}")
    +                    break
    +
    +                pending = decomp.unused_data
    +                member_idx += 1
         except OSError as exc:
             return [f"Unable to read gzip header: {exc}"]
    -    if len(hdr) < 10 or hdr[:2] != b"\x1f\x8b":
    -        return ["Invalid gzip header in .tar.gz archive"]
    -    if hdr[2] != 8:
    -        errors.append(f"Unsupported gzip compression method: {hdr[2]}")
    -    flg = hdr[3]
    -    if flg & 0x08:
    -        errors.append("Gzip header embeds FNAME filename metadata (flags & 0x08 is set)")
         return errors


    @@ -1074,14 +1198,20 @@ def _read_targz_in_memory(
         max_members: int,
     ) -> Tuple[Dict[str, bytes], List[str], bool]:
         """Safely inspect and load tar.gz archive members into memory without disk extraction."""
    +    # Cap total decompressed tar stream (payload + headers/padding) to block raw gzip bombs.
    +    stream_cap = max_uncompressed_bytes + max(1024 * 1024, min(max_members, 100_000) * 4096)
    +
         members: Dict[str, bytes] = {}
    -    errors: List[str] = _inspect_gzip_header(archive_path)
    +    errors: List[str] = _inspect_gzip_header(archive_path, stream_cap=stream_cap)
         aborted = False
         total_uncompressed = 0
         member_count = 0

    -    # Cap total decompressed tar stream (payload + headers/padding) to block raw gzip bombs.
    -    stream_cap = max_uncompressed_bytes + max(1024 * 1024, min(max_members, 100_000) * 4096)
    +    if any(
    +        "exceeds max_uncompressed_bytes" in err or "member count exceeds limit" in err
    +        for err in errors
    +    ):
    +        return members, errors, True

         try:
             with open(archive_path, "rb") as raw_f:
    @@ -1169,7 +1299,14 @@ def _read_targz_in_memory(
                 f"({max_uncompressed_bytes} bytes)"
             )
             aborted = True
    -    except (tarfile.TarError, gzip.BadGzipFile, EOFError, OSError, ValueError) as exc:
    +    except (
    +        tarfile.TarError,
    +        gzip.BadGzipFile,
    +        zlib.error,
    +        EOFError,
    +        OSError,
    +        ValueError,
    +    ) as exc:
             errors.append(f"Corrupt or unreadable tar.gz archive: {exc}")
             aborted = True

    @@ -1216,7 +1353,7 @@ def verify_bundle(
             st = os.stat(path)
         except FileNotFoundError:
             return _fail_early(None, f"Archive file does not exist: {path}")
    -    except OSError as exc:
    +    except (OSError, ValueError) as exc:
             return _fail_early(None, f"Unable to stat archive file: {exc}")

         if not stat.S_ISREG(st.st_mode):
    ```
    `python -m pytest tests/test_bundle_export.py -v -p randomly` (exit 0, zero skips on Linux):
    ```text
    Using --randomly-seed=2775439174
    collected 26 items
    tests/test_bundle_export.py::test_verify_bundle_handles_nul_byte_path_without_raising PASSED [ 26%]
    tests/test_bundle_export.py::test_verify_bundle_rejects_concatenated_gzip_fname_in_member_two_and_bounds_bomb PASSED [ 38%]
    tests/test_bundle_export.py::test_export_refuses_dangling_symlink_at_explicit_and_default_output_paths PASSED [ 46%]
    tests/test_bundle_export.py::test_export_targz_clamps_mtime_above_uint32_and_rejects_extreme_timestamp PASSED [ 61%]
    tests/test_bundle_export.py::test_verify_bundle_catches_corrupt_deflate_zlib_error PASSED [ 96%]
    ============================== 26 passed in 2.01s ==============================
    ```
  - Result: pass

- [x] V-04 validates E-04
  - Required evidence: Pasted `git diff src/pubrun/bundle/rocrate.py` and pasted `python -m pytest tests/test_bundle_rocrate.py -v -p randomly` output listing passing tests confirming `path` ending in `/.`, `/./`, `/..`, or `C:\Users\alice\.` and `label` values `"/var/secret/.."`, `"/home/alice/."`, `".."`, and `"<redacted>"` return safe `fallback` names with zero leaked path or username segments.
  - Observed evidence:
    `git diff src/pubrun/bundle/rocrate.py`:
    ```diff
    diff --git a/src/pubrun/bundle/rocrate.py b/src/pubrun/bundle/rocrate.py
    index bb74ffa..7e71705 100644
    --- a/src/pubrun/bundle/rocrate.py
    +++ b/src/pubrun/bundle/rocrate.py
    @@ -91,24 +91,55 @@ def _extract_sha256(record: Mapping[str, Any]) -> Optional[str]:
         return None


    +_UNSAFE_CONTEXTUAL_NAMES: Tuple[str, ...] = (
    +    "",
    +    ".",
    +    "..",
    +    "<redacted>",
    +    "[REDACTED]",
    +)
    +
    +
    +def _safe_basename_from_normalized_path(norm: str) -> Optional[str]:
    +    """Extract a safe basename from a slash-normalized path, or return None."""
    +    stripped = norm.rstrip("/")
    +    if not stripped:
    +        return None
    +    raw_last = stripped.rsplit("/", 1)[-1]
    +    if _WINDOWS_DRIVE_PREFIX_RE.match(raw_last):
    +        raw_last = _WINDOWS_DRIVE_PREFIX_RE.sub("", raw_last).lstrip("/\\")
    +    if raw_last in _UNSAFE_CONTEXTUAL_NAMES:
    +        return None
    +    basename = PurePosixPath(norm).name
    +    if _WINDOWS_DRIVE_PREFIX_RE.match(basename):
    +        basename = _WINDOWS_DRIVE_PREFIX_RE.sub("", basename).lstrip("/\\")
    +    if basename in _UNSAFE_CONTEXTUAL_NAMES:
    +        return None
    +    return basename
    +
    +
     def _safe_contextual_file_name(record: Mapping[str, Any], fallback: str) -> str:
         """Derive a cross-platform safe basename or sanitized label without host paths."""
         raw_path = record.get("path")
         if isinstance(raw_path, str) and raw_path.strip():
             normalized = raw_path.strip().replace("\\", "/")
    -        basename = PurePosixPath(normalized).name
    -        if _WINDOWS_DRIVE_PREFIX_RE.match(basename):
    -            basename = _WINDOWS_DRIVE_PREFIX_RE.sub("", basename).lstrip("/\\")
    -        if basename and basename not in (".", "..", "<redacted>", "[REDACTED]"):
    +        basename = _safe_basename_from_normalized_path(normalized)
    +        if basename is not None:
                 return basename
         raw_label = record.get("label")
         if isinstance(raw_label, str) and raw_label.strip():
             label_norm = raw_label.strip().replace("\\", "/")
             if "/" in label_norm:
    -            label_base = PurePosixPath(label_norm).name
    -            if label_base and label_base not in (".", ".."):
    +            label_base = _safe_basename_from_normalized_path(label_norm)
    +            if label_base is not None:
                     return label_base
    -        return raw_label.strip()
    +            return fallback
    +        cleaned_label = label_norm
    +        if _WINDOWS_DRIVE_PREFIX_RE.match(cleaned_label):
    +            cleaned_label = _WINDOWS_DRIVE_PREFIX_RE.sub("", cleaned_label).lstrip("/\\")
    +        if cleaned_label in _UNSAFE_CONTEXTUAL_NAMES:
    +            return fallback
    +        return cleaned_label
         return fallback


    ```
    `python -m pytest tests/test_bundle_rocrate.py -v -p randomly` (exit 0):
    ```text
    Using --randomly-seed=1688970490
    collected 36 items
    tests/test_bundle_rocrate.py::test_contextual_file_name_rejects_dot_segments_and_unsafe_labels[label_home_dot_slash] PASSED [ 11%]
    tests/test_bundle_rocrate.py::test_contextual_file_name_rejects_dot_segments_and_unsafe_labels[label_redacted_angle] PASSED [ 13%]
    tests/test_bundle_rocrate.py::test_contextual_file_name_rejects_dot_segments_and_unsafe_labels[label_dotdot] PASSED [ 16%]
    tests/test_bundle_rocrate.py::test_contextual_file_name_rejects_dot_segments_and_unsafe_labels[label_var_secret_dotdot] PASSED [ 19%]
    tests/test_bundle_rocrate.py::test_contextual_file_name_rejects_dot_segments_and_unsafe_labels[label_win_dotdot] PASSED [ 22%]
    tests/test_bundle_rocrate.py::test_contextual_file_name_rejects_dot_segments_and_unsafe_labels[path_dotdot_slash] PASSED [ 41%]
    tests/test_bundle_rocrate.py::test_contextual_file_name_rejects_dot_segments_and_unsafe_labels[path_win_dot] PASSED [ 50%]
    tests/test_bundle_rocrate.py::test_contextual_file_name_rejects_dot_segments_and_unsafe_labels[label_dot] PASSED [ 63%]
    tests/test_bundle_rocrate.py::test_contextual_file_name_rejects_dot_segments_and_unsafe_labels[path_dotdot] PASSED [ 66%]
    tests/test_bundle_rocrate.py::test_contextual_file_name_rejects_dot_segments_and_unsafe_labels[label_redacted_bracket] PASSED [ 69%]
    tests/test_bundle_rocrate.py::test_contextual_file_name_rejects_dot_segments_and_unsafe_labels[path_dot] PASSED [ 77%]
    tests/test_bundle_rocrate.py::test_contextual_file_name_rejects_dot_segments_and_unsafe_labels[label_win_drive_dot] PASSED [ 80%]
    tests/test_bundle_rocrate.py::test_contextual_file_name_rejects_dot_segments_and_unsafe_labels[label_home_dot] PASSED [ 86%]
    tests/test_bundle_rocrate.py::test_contextual_file_name_strips_drive_prefix_on_valid_label PASSED [ 91%]
    tests/test_bundle_rocrate.py::test_contextual_file_name_rejects_dot_segments_and_unsafe_labels[path_dot_slash] PASSED [ 94%]
    ============================== 36 passed in 0.24s ==============================
    ```
  - Result: pass

- [x] V-05 validates E-05
  - Required evidence: Pasted runner output of `python -m pytest tests/test_bundle_share_safety.py tests/test_bundle_redact.py tests/test_bundle_export.py tests/test_bundle_rocrate.py tests/test_bundle_cli.py -v -p randomly` and all three CI `mypy` commands (`mypy`, `mypy --platform win32`, `mypy --platform darwin`) showing exit code `0` (with any Windows symlink skips explicitly noted).
  - Observed evidence:
    `python -m pytest tests/test_bundle_share_safety.py tests/test_bundle_redact.py tests/test_bundle_export.py tests/test_bundle_rocrate.py tests/test_bundle_cli.py -v -p randomly` (exit 0; zero skipped tests on Linux):
    ```text
    Using --randomly-seed=974069220
    collected 258 items
    ============================= 258 passed in 27.11s =============================
    ```
    Three-platform `mypy` checks (`mypy && mypy --platform win32 && mypy --platform darwin`, exit 0):
    ```text
    Success: no issues found in 92 source files
    Success: no issues found in 92 source files
    Success: no issues found in 92 source files
    ```
  - Result: pass

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

Execution contract (applies once a human sets `- Status: approved`):
1. **Open questions gate:** All open questions are resolved (zero open questions). Human approval (`- Status: approved`) is required before executing this plan.
2. **Scope fence:** Declared scope is the eight paths in `- Scope-Paths:`. If another path must be edited to complete the task correctly, make the edit and justify it with `--scope-reason` at finalization, and acknowledge any declared but unmodified path with `--scope-ack`. Stop only for a genuinely unsafe condition, such as an unresolvable concurrent-edit conflict.
3. **Honesty rule:** You MUST paste the actual runner output in every `V-*` `Observed evidence:` field. Never claim tests or type checks passed without running them, and explicitly report any skipped tests.
4. **Path-scoped commits:** Commit only changed paths through `aw commit wr3nlm -- <paths>`. Never use `git add -A`, never commit unrelated files, and never push without an explicit human directive.
5. **Lifecycle transition:** After every `E-*` item is `performed`, every `V-*` item is `pass`, and `aw ipd lint --phase pre-transition` reports `conforming`: in a managed lane, report the completed work and evidence so the runner finalizes the transition; in direct execution outside a managed lane, run `aw ipd finalize wr3nlm`.
