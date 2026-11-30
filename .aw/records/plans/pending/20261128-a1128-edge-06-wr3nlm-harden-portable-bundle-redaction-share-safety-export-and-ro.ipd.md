# IPD: Harden portable bundle redaction share-safety export and RO-Crate edge cases

- Date: 2026-11-28
- Kind: child
- Concern: edge-cases
- Scope: whole project (pubrun)
- Scope-Paths: src/pubrun/bundle/share_safety.py, src/pubrun/bundle/redact.py, src/pubrun/bundle/export.py, src/pubrun/bundle/rocrate.py, tests/test_bundle_share_safety.py, tests/test_bundle_redact.py, tests/test_bundle_export.py, tests/test_bundle_rocrate.py
- Item-Dependencies: none
- Status: approved
- Readiness: go-pending-approval
- Review-Depth: complex
- Work-Kind: bug
- Priority: high
- Set: a1128-edge
- Order: 6
- Highest E allocated: 05
- Author: Antigravity
- Id: wr3nlm
- Approval: 2026-11-30, recorded via aw ipd set: status set to approved

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md`, including requirement 12 (diagrams).

## Workflow history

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

- [ ] E-01 Tighten `_is_safe_redacted_value` to a schema-aligned key allowlist and handle legacy dict-shaped `environment.variables` in `src/pubrun/bundle/share_safety.py` and `src/pubrun/bundle/redact.py`, with behavior tests in `tests/test_bundle_share_safety.py` and `tests/test_bundle_redact.py`.
  - Depends on: none
  - Expected outcome:
    1. In `src/pubrun/bundle/share_safety.py::_is_safe_redacted_value`, enforce `set(obj.keys()) <= {"representation", "value", "hash", "hash_algorithm", "hash_value"}`, `obj.get("representation") in ("redacted", "suppressed", "unavailable")`, and `value`, `hash`, `hash_algorithm`, and `hash_value` all `None` (matching `schemas/manifest.schema.json` `$defs.redacted_value`). Extra keys such as `{"representation": "redacted", "raw": "secret"}` or non-null `hash_algorithm` return `False`, while `{"representation": "redacted"}` and `{"representation": "unavailable", "value": None}` remain `True`.
    2. In `src/pubrun/bundle/share_safety.py::IdentityContext.from_manifest_and_runtime`, handle `isinstance(variables, Mapping)` in addition to `list` for `environment.variables`, extracting `home_dirs`, `usernames`, and `hostnames` from both plain `str` values and `Mapping` values with `representation == "plain"` and string `value`.
    3. In `src/pubrun/bundle/redact.py::redact_manifest_for_bundle` (step `# 14. Environment variables`), handle `isinstance(env_sec.get("variables"), dict)` in addition to `list`: for secret (`_is_bundle_secret_key`) or identifying (`env_name.upper() in _IDENTIFYING_ENV_VARS`) keys, replace any value failing `_is_safe_redacted_value` with `{"representation": "redacted"}` (bumping `"environment"`); for other keys, scrub plain string values or `{"representation": "plain", "value": str}` via `_redact_value_string_heuristics` + `_scrub_string`, and replace hashed or non-safe dicts and non-null non-strings with `{"representation": "redacted"}`.
    4. In `src/pubrun/bundle/share_safety.py::_check_manifest_structural` (Rule group 2), handle `isinstance(env_vars, Mapping)` in addition to `list`: emit `unredacted_env_var` for any secret or identifying key whose value fails `_is_safe_redacted_value`, and for any other key whose mapping value has `representation == "hashed"` or non-null `hash`/`hash_value`/`hash_algorithm`. Never echo sensitive keys in `location` (use `environment.variables.<redacted-key>` if `_scan_string_rules(env_name, identity=identity)` reports any issue, else `environment.variables.{env_name}`).
    5. Preserve any sibling edits from `gjtlc8`, `lmu6rh`, or `d30p1u` in `share_safety.py` and `redact.py`. Add behavior tests in `tests/test_bundle_share_safety.py` and `tests/test_bundle_redact.py` (building synthetic home paths and tokens dynamically without static literals) verifying extra-key rejection, `{"representation": "unavailable", "value": None}` acceptance, non-null `hash_algorithm` rejection, and legacy dict-shaped `environment.variables` identity extraction, redaction, and fail-closed rejection (with `_assert_no_raw_echo`).
  - Execution state: pending

- [ ] E-02 Traverse `tuple` containers and split JSONL strictly on `\n` in `src/pubrun/bundle/share_safety.py` and `src/pubrun/bundle/redact.py`, with behavior tests in `tests/test_bundle_share_safety.py` and `tests/test_bundle_redact.py`.
  - Depends on: E-01
  - Expected outcome:
    1. In `src/pubrun/bundle/redact.py::_scrub_json_tree`, match `isinstance(obj, (list, tuple))` (returning a scrubbed `list` matching JSON array serialization).
    2. In `src/pubrun/bundle/share_safety.py::_walk_json_value`, match `isinstance(obj, (list, tuple))` on sequence recursion and `if not isinstance(v, (dict, list, tuple)):` in the secret-key container recursion guard so in-memory tuples are scanned identically to lists.
    3. In `src/pubrun/bundle/redact.py::redact_events_jsonl_for_bundle` and `src/pubrun/bundle/share_safety.py::check_bundle_members_share_safe` (`suffix == ".jsonl"`), split on `"\n"` and strip a single trailing `"\r"` (`raw_line[:-1] if raw_line.endswith("\r") else raw_line`) instead of calling `str.splitlines()`, so valid RFC 8259 JSON strings containing literal `U+2028`, `U+2029`, or `U+0085` are not split mid-record.
    4. Preserve sibling edits in `share_safety.py` and `redact.py`. Add behavior tests in `tests/test_bundle_share_safety.py` and `tests/test_bundle_redact.py` verifying in-memory `tuple` redaction and leak detection (including nested tuples under secret keys) and JSONL round-tripping + share-safety validation of records containing literal `U+2028`, `U+2029`, and `U+0085` (both clean and containing a leak).
  - Execution state: pending

### Task group 2: Archive export, verification, and RO-Crate boundaries

- [ ] E-03 Harden `src/pubrun/bundle/export.py` against `zlib.error`, NUL-byte paths, out-of-range timestamps, concatenated multi-member gzip `FNAME` headers, and dangling symlinks, with behavior tests in `tests/test_bundle_export.py`.
  - Depends on: none
  - Expected outcome:
    1. Add `import zlib` to `src/pubrun/bundle/export.py`. Expand exception handlers in `_read_zip_in_memory` and `_read_targz_in_memory` to catch `zlib.error` so corrupt DEFLATE streams return `BundleVerifyResult(valid=False, ...)` instead of raising.
    2. In `src/pubrun/bundle/export.py::verify_bundle`, catch `(OSError, ValueError)` around `os.stat(path)` so NUL-containing paths return `BundleVerifyResult(valid=False, ...)` without raising.
    3. In `src/pubrun/bundle/export.py::_resolve_created_timestamp`, validate that `datetime.fromtimestamp(val, tz=timezone.utc)` succeeds, catching `(ValueError, OverflowError, OSError)` and raising `ValueError`. In `src/pubrun/bundle/export.py::_write_archive_atomically`, clamp `gz_mtime = min(0xFFFFFFFF, max(0, int(created_at_ts)))` for `gzip.GzipFile(mtime=gz_mtime)` (and `tar_mtime = gz_mtime`) so timestamps `>= 2**32` (such as `4300000000`) export `.tar.gz` cleanly without `struct.error`.
    4. In `src/pubrun/bundle/export.py::_inspect_gzip_header(archive_path: Path, *, stream_cap: int = _DEFAULT_MAX_UNCOMPRESSED_BYTES) -> List[str]`, walk concatenated gzip members in bounded chunks using `zlib.decompressobj(16 + zlib.MAX_WBITS)`: check every member's 10-byte header (`\x1f\x8b`, compression method `8`, and `FLG & 0x08` `FNAME`), preserve the exact existing error substrings (`"Invalid gzip header in .tar.gz archive"`, `"Unsupported gzip compression method: ..."`, `"Gzip header embeds FNAME filename metadata (flags & 0x08 is set)"`), drain `decomp.unconsumed_tail` while tracking cumulative decompressed bytes against `stream_cap`, cap member count at `_MAX_GZIP_MEMBERS = 1000`, ignore RFC 1952 trailing NUL padding after a valid member, catch `zlib.error` cleanly, and pass `stream_cap=stream_cap` from `_read_targz_in_memory` (computing `stream_cap` before calling `_inspect_gzip_header` and avoiding a second bomb decompression when `_inspect_gzip_header` already exceeded `stream_cap`).
    5. In `src/pubrun/bundle/export.py::export_bundle`, check `exists() or is_symlink()` at BOTH overwrite-protection gates (explicit `output_path` and auto-derived default `output_path`) when `not options.force` so dangling symlinks raise `FileExistsError`.
    6. Preserve any sibling edits from `15v5mh` or `8h0pq4` in `export.py` and `tests/test_bundle_export.py`. Add behavior tests in `tests/test_bundle_export.py` covering corrupt DEFLATE zip (`zlib.error`), NUL-byte path in `verify_bundle`, `created_at_utc=4300000000` `.tar.gz` export and `created_at_utc=1e15` `ValueError`, concatenated 2-member gzip with `FNAME` in member 2 rejected, oversized gzip bomb bounded by `stream_cap`, and dangling symlink raising `FileExistsError` when `force=False` (skipping cleanly if `os.symlink` raises `(OSError, NotImplementedError)` on unprivileged Windows).
  - Execution state: pending

- [ ] E-04 Harden `src/pubrun/bundle/rocrate.py::_safe_contextual_file_name` against `/.` and `/..` segments, trailing slashes, and unsafe `label` fallthrough, with behavior tests in `tests/test_bundle_rocrate.py`.
  - Depends on: none
  - Expected outcome:
    1. In `src/pubrun/bundle/rocrate.py::_safe_contextual_file_name`, for both `raw_path` and slash-containing `raw_label`, inspect the final non-empty raw segment (`stripped = norm.rstrip("/"); raw_last = stripped.rsplit("/", 1)[-1]`) BEFORE calling `PurePosixPath(norm).name`, rejecting `""`, `"."`, `".."`, `"<redacted>"`, and `"[REDACTED]"` (and stripping `_WINDOWS_DRIVE_PREFIX_RE`).
    2. When `raw_label` contains `"/"` (or `"\\"` normalized to `"/"`) and does not yield a valid safe basename, return `fallback` directly instead of falling through to `raw_label.strip()`. For non-slash `raw_label`, also strip `_WINDOWS_DRIVE_PREFIX_RE` and reject `""`, `"."`, `".."`, `"<redacted>"`, and `"[REDACTED]"`, returning `fallback`.
    3. Preserve any sibling edits from `8h0pq4` in `tests/test_bundle_rocrate.py`. Add behavior tests in `tests/test_bundle_rocrate.py` (using dynamic home paths) covering `path` ending in `/.`, `/./`, `/..`, and `C:\Users\alice\.`, `label="/var/secret/.."`, `label="/home/alice/."`, `label=".."`, and `label="<redacted>"`, confirming safe `fallback` return with zero leaked path or username segments.
  - Execution state: pending

### Task group 3: Combined regression and cross-platform type validation

- [ ] E-05 Run all targeted bundle `pytest` suites and all three CI `mypy` platform checks.
  - Depends on: E-01, E-02, E-03, E-04
  - Expected outcome: `python -m pytest tests/test_bundle_share_safety.py tests/test_bundle_redact.py tests/test_bundle_export.py tests/test_bundle_rocrate.py tests/test_bundle_cli.py -v -p randomly` and all three CI `mypy` platform forms (`mypy`, `mypy --platform win32`, `mypy --platform darwin`) pass with exit code `0`.
  - Execution state: pending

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

- [ ] V-01 validates E-01
  - Required evidence: Pasted `git diff src/pubrun/bundle/share_safety.py src/pubrun/bundle/redact.py` and pasted `python -m pytest tests/test_bundle_share_safety.py tests/test_bundle_redact.py -v -p randomly` output listing passing tests for (1) `{"representation": "redacted", "raw": "secret"}` and non-null `hash_algorithm` rejected by `_is_safe_redacted_value` and redacted by `redact_manifest_for_bundle`, (2) `{"representation": "unavailable", "value": None}` accepted, and (3) legacy dict-shaped `environment.variables` extracted by `IdentityContext.from_manifest_and_runtime`, redacted by `redact_manifest_for_bundle`, and rejected when unredacted/hashed by `_check_manifest_structural` without echoing raw values or unsafe keys.
  - Observed evidence:
  - Result: pending

- [ ] V-02 validates E-02
  - Required evidence: Pasted `git diff src/pubrun/bundle/share_safety.py src/pubrun/bundle/redact.py` and pasted `python -m pytest tests/test_bundle_share_safety.py tests/test_bundle_redact.py -v -p randomly` output listing passing tests for (1) in-memory `tuple` redaction and leak detection (including nested tuples under secret keys) and (2) `redact_events_jsonl_for_bundle` and `check_bundle_members_share_safe` preserving valid RFC 8259 JSONL lines containing literal `U+2028`, `U+2029`, and `U+0085` (both clean and with leaks).
  - Observed evidence:
  - Result: pending

- [ ] V-03 validates E-03
  - Required evidence: Pasted `git diff src/pubrun/bundle/export.py` and pasted `python -m pytest tests/test_bundle_export.py -v -p randomly` output listing passing tests for (1) corrupt DEFLATE zip (`zlib.error`) returning `valid=False`, (2) NUL-byte path in `verify_bundle` returning `valid=False`, (3) `created_at_utc=4300000000` exporting `.tar.gz` cleanly while `1e15` raises `ValueError`, (4) concatenated 2-member gzip with `FNAME` in member 2 rejected with `FNAME` error, (5) oversized gzip bomb bounded by `stream_cap` without raising, and (6) dangling symlink at explicit and default output paths raising `FileExistsError` when `force=False` (reported as skipped if `os.symlink` is unavailable on Windows).
  - Observed evidence:
  - Result: pending

- [ ] V-04 validates E-04
  - Required evidence: Pasted `git diff src/pubrun/bundle/rocrate.py` and pasted `python -m pytest tests/test_bundle_rocrate.py -v -p randomly` output listing passing tests confirming `path` ending in `/.`, `/./`, `/..`, or `C:\Users\alice\.` and `label` values `"/var/secret/.."`, `"/home/alice/."`, `".."`, and `"<redacted>"` return safe `fallback` names with zero leaked path or username segments.
  - Observed evidence:
  - Result: pending

- [ ] V-05 validates E-05
  - Required evidence: Pasted runner output of `python -m pytest tests/test_bundle_share_safety.py tests/test_bundle_redact.py tests/test_bundle_export.py tests/test_bundle_rocrate.py tests/test_bundle_cli.py -v -p randomly` and all three CI `mypy` commands (`mypy`, `mypy --platform win32`, `mypy --platform darwin`) showing exit code `0` (with any Windows symlink skips explicitly noted).
  - Observed evidence:
  - Result: pending

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

Execution contract (applies once a human sets `- Status: approved`):
1. **Open questions gate:** All open questions are resolved (zero open questions). Human approval (`- Status: approved`) is required before executing this plan.
2. **Scope fence:** Declared scope is the eight paths in `- Scope-Paths:`. If another path must be edited to complete the task correctly, make the edit and justify it with `--scope-reason` at finalization, and acknowledge any declared but unmodified path with `--scope-ack`. Stop only for a genuinely unsafe condition, such as an unresolvable concurrent-edit conflict.
3. **Honesty rule:** You MUST paste the actual runner output in every `V-*` `Observed evidence:` field. Never claim tests or type checks passed without running them, and explicitly report any skipped tests.
4. **Path-scoped commits:** Commit only changed paths through `aw commit wr3nlm -- <paths>`. Never use `git add -A`, never commit unrelated files, and never push without an explicit human directive.
5. **Lifecycle transition:** After every `E-*` item is `performed`, every `V-*` item is `pass`, and `aw ipd lint --phase pre-transition` reports `conforming`: in a managed lane, report the completed work and evidence so the runner finalizes the transition; in direct execution outside a managed lane, run `aw ipd finalize wr3nlm`.
