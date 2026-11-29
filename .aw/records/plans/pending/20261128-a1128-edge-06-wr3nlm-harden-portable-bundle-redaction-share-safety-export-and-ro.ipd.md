# IPD: Harden portable bundle redaction share-safety export and RO-Crate edge cases

- Date: 2026-11-28
- Kind: child
- Concern: edge-cases
- Scope: whole project (pubrun)
- Scope-Paths: src/pubrun/bundle/share_safety.py, src/pubrun/bundle/redact.py, src/pubrun/bundle/export.py, src/pubrun/bundle/rocrate.py, tests/test_bundle_share_safety.py, tests/test_bundle_export.py
- Item-Dependencies: none
- Status: to-review
- Review-Depth: standard
- Work-Kind: bug
- Priority: high
- Set: a1128-edge
- Order: 6
- Highest E allocated: 05
- Author: Antigravity
- Id: wr3nlm

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md`, including requirement 12 (diagrams).

## Workflow history

- 2026-11-29 to-review (aw set): demoted reviewed -> to-review: gemini-4-neon-low was not good enough gemini-4-neon-high said so.
- 2026-11-29 /plan-review (Antigravity): APPROVE WITH REVISIONS APPLIED; PR-001, PR-002, PR-003
- 2026-11-28 /assess edge-cases (Antigravity): assessed; proposed 5 changes covering portable bundle redaction, fail-closed share-safety validation, archive export/verification, and RO-Crate naming boundaries.

## Goal

Close high-severity redaction and fail-closed share-safety bypasses in `src/pubrun/bundle/` (multi-line PEM private key bodies, extra keys inside redacted value dicts, legacy dict-shaped `environment.variables`, `tuple` traversal, and Unicode JSONL line breaks), and eliminate archive verification crashes and header/symlink bypasses across `export.py` and `rocrate.py`.

```mermaid
flowchart TD
    IN[Multiline text or JSON string] --> PEM{Contains BEGIN PRIVATE KEY?}
    PEM -->|Yes| FULL[Redact full block from BEGIN through END or EOF]
    PEM -->|No| ENDCHK{Contains stray END PRIVATE KEY?}
    ENDCHK -->|Yes| GATE[Fail closed in share_safety]
    ENDCHK -->|No| RULES[Run remaining token, URI, and identity scrub rules]
    FULL --> RULES
```

## Detailed Implementation Checklist (TODO)

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: each `E-*` item covers one focused change and its matching `V-*` item verifies concrete pasted evidence. Accepted execution states: blocked, failed, pending, performed; terminal gate demands `performed`.

### Task group 1: Bundle redaction and fail-closed share-safety bypass fixes

- [ ] E-01 Redact complete multi-line PEM private key blocks and tighten `_is_safe_redacted_value` to a strict key allowlist in `src/pubrun/bundle/share_safety.py` and `src/pubrun/bundle/redact.py`.
  - Depends on: none
  - Expected outcome: Multi-line PEM private keys in logs, `methods.md`, tracebacks, inline code, or JSON strings have their entire header, Base64 body, and footer redacted (including unclosed blocks), and `check_text_share_safe` / `_scan_string_rules` fail closed on `-----END ... PRIVATE KEY-----` as well as `BEGIN`; `_is_safe_redacted_value` rejects any dict carrying unexpected extra keys (e.g., `{"representation": "redacted", "raw": "secret"}`).
  - Execution state: pending

- [ ] E-02 Handle legacy dict-shaped `environment.variables`, `tuple` containers, and strict `\n` JSONL splitting in `src/pubrun/bundle/share_safety.py` and `src/pubrun/bundle/redact.py`.
  - Depends on: none
  - Expected outcome: Legacy dict-shaped `environment.variables` has secret and `_IDENTIFYING_ENV_VARS` entries redacted in `redact_manifest_for_bundle` and validated/rejected if unredacted in `_check_manifest_structural`; `_scrub_json_tree` and `_walk_json_value` traverse `(list, tuple)` identically; and `redact_events_jsonl_for_bundle` / `check_bundle_members_share_safe` split JSONL strictly on `\n` (stripping trailing `\r`) so valid RFC 8259 U+2028/U+2029 strings are not split mid-record.
  - Execution state: pending

### Task group 2: Archive export, verification, and RO-Crate edge cases

- [ ] E-03 Harden `verify_bundle` and `export_bundle` against `zlib.error`, NUL paths, out-of-range timestamps, multi-member gzip FNAME headers, and dangling symlinks in `src/pubrun/bundle/export.py`.
  - Depends on: none
  - Expected outcome: `_read_zip_in_memory` and `_read_targz_in_memory` catch `zlib.error` and return `BundleVerifyResult(valid=False, ...)` instead of raising; `verify_bundle` catches `ValueError` on `os.stat` for NUL-containing paths; `_resolve_created_timestamp` validates UTC `datetime` bounds and `_write_archive_atomically` clamps gzip `mtime` to `0..0xFFFFFFFF`; `_inspect_gzip_header` inspects every member header in concatenated gzip streams (or rejects multi-member streams) using bounded decompression (`max_length` capped by `stream_cap`) and catches `zlib.error` so gzip bombs cannot exhaust memory; and `export_bundle` treats dangling symlinks at `output_path` as existing when `force=False`.
  - Execution state: pending

- [ ] E-04 Harden `_safe_contextual_file_name` against `/..` and `/.` path segments in `src/pubrun/bundle/rocrate.py`.
  - Depends on: none
  - Expected outcome: Slash-containing `label` values resolving to `""`, `"."`, or `".."` return `fallback` instead of leaking the raw unstripped path, and raw paths ending in `/.` or `/..` are rejected before `PurePosixPath` normalization so parent directory/user segments never leak.
  - Execution state: pending

### Task group 3: Behavior-based regression tests and validation

- [ ] E-05 Add behavior-based regression tests in `tests/test_bundle_share_safety.py` and `tests/test_bundle_export.py` and run targeted `pytest` and `mypy`.
  - Depends on: E-01, E-02, E-03, E-04
  - Expected outcome: Regression tests verify every bundle redaction, share-safety, export/verify, and RO-Crate fix and pass alongside existing suites and `mypy`.
  - Execution state: pending

## Project conventions discovered (Step 0)

- `src/pubrun/bundle/` is Python 3.8+ standard-library-only, CLI-only (never loaded on `import pubrun`), and enforces a fail-closed pre-write gate (`BundleShareSafetyError` with non-echoing findings and zero bytes written on failure).
- `verify_bundle()` must never raise on archive, format, integrity, RO-Crate, or share-safety failures; it always returns `BundleVerifyResult(valid=False, ...)`.
- Tests exercise real redaction/export/verification APIs without code-pinning.

## Findings

| ID | Severity | Remediation Risk | Persona | Finding |
|---|---|---|---|---|
| EC-43 | High | Medium (security) | Security / QA Engineer | `src/pubrun/bundle/share_safety.py` (`_PEM_PRIVATE_KEY_RE`, `check_text_share_safe`) and `src/pubrun/bundle/redact.py` (`_scrub_string`, `_redact_multiline_diagnostic`): redacts only the 31-char `BEGIN` header, leaving the full Base64 private key body and `END` footer intact and passing the fail-closed gate with `safe=True`. |
| EC-44 | High | Low (security) | Security / QA Engineer | `src/pubrun/bundle/share_safety.py` (`_is_safe_redacted_value`): checks only `value`/`hash`/`hash_value`, accepting dicts with extra keys like `{"representation": "redacted", "raw": "secret"}` that bypass both redaction and share-safety validation. |
| EC-45 | High | Low (security) | Security / QA Engineer | `src/pubrun/bundle/redact.py` (`redact_manifest_for_bundle`) and `src/pubrun/bundle/share_safety.py` (`_check_manifest_structural`): legacy dict-shaped `environment.variables` bypasses `_IDENTIFYING_ENV_VARS` redaction and share-safety validation completely. |
| EC-46 | High | Low (functionality) | QA Engineer | `src/pubrun/bundle/export.py` (`_read_zip_in_memory`, `verify_bundle`): corrupt DEFLATE streams raise uncaught `zlib.error`, and NUL-byte paths raise uncaught `ValueError` in `os.stat`, violating `verify_bundle`'s never-raise fail-closed contract. |
| EC-47 | Medium | Low (security) | Security / QA Engineer | `src/pubrun/bundle/redact.py` (`_scrub_json_tree`) and `src/pubrun/bundle/share_safety.py` (`_walk_json_value`): in-memory `tuple` containers are skipped by both redaction and share-safety validation despite serializing as JSON arrays. |
| EC-48 | Medium | Low (functionality) | QA Engineer | `src/pubrun/bundle/redact.py` (`redact_events_jsonl_for_bundle`) and `src/pubrun/bundle/share_safety.py` (`check_bundle_members_share_safe`): `str.splitlines()` splits valid RFC 8259 JSONL strings containing U+2028/U+2029/U+0085, causing false `JSONDecodeError`/`invalid_jsonl`. |
| EC-50b | Medium | Low (functionality) | QA Engineer | `src/pubrun/bundle/export.py` (`_resolve_created_timestamp`, `_write_archive_atomically`): `created_at_utc >= 2**32` crashes `gzip.GzipFile` with `struct.error`, and extreme finite floats (`1e15`) crash `datetime.fromtimestamp` with `ValueError`/`OverflowError`. |
| EC-51b | Medium | Medium (security) | Security Engineer | `src/pubrun/bundle/export.py` (`_inspect_gzip_header`): inspects only the first 10 bytes of `.tar.gz`, allowing a concatenated second gzip member with `FLG & 0x08` (`FNAME`) to bypass filename-metadata checks. |
| EC-54 | Low | Low (functionality) | QA Engineer | `src/pubrun/bundle/export.py` (`export_bundle`): `output_path.exists()` is `False` for a dangling symlink, silently overwriting it even when `force=False`. |
| EC-55 | Low | Low (security) | Security / QA Engineer | `src/pubrun/bundle/rocrate.py` (`_safe_contextual_file_name`): slash-containing `label` ending in `/..` falls through and returns the raw path, and raw paths ending in `/.` resolve to the parent directory/username segment. |

## Proposed changes (ordered, validatable)

1. **`src/pubrun/bundle/share_safety.py` & `src/pubrun/bundle/redact.py`:** Add a multi-line PEM block redactor (redacting from `-----BEGIN ... PRIVATE KEY-----` through `-----END ... PRIVATE KEY-----` or end-of-text/block) applied before line-by-line scrubbing in `_redact_multiline_diagnostic` and inside `_scrub_string`, and detect both `BEGIN` and `END ... PRIVATE KEY` markers in `share_safety.py`. Tighten `_is_safe_redacted_value` so `set(obj.keys()) <= {"representation"}` (or reject any unexpected extra key). Handle dict-shaped `environment.variables` in both redaction and structural share-safety validation. Traverse `(list, tuple)` in `_scrub_json_tree` and `_walk_json_value`. Split JSONL records on `"\n"` (stripping trailing `"\r"`) rather than `str.splitlines()`.
2. **`src/pubrun/bundle/export.py`:** Catch `zlib.error` in `_read_zip_in_memory` and `_read_targz_in_memory` and catch `(OSError, ValueError)` around `os.stat` in `verify_bundle`. Validate `created_at_utc` against UTC `datetime.fromtimestamp` in `_resolve_created_timestamp` and clamp `tar_mtime` for `gzip.GzipFile` to `min(0xFFFFFFFF, max(0, int(created_at_ts)))`. Walk gzip member boundaries (using `zlib.decompressobj(16 + zlib.MAX_WBITS)` with `max_length` bounded by `stream_cap` and `unused_data`, catching `zlib.error`) in `_inspect_gzip_header` so every concatenated member's flags are checked for `FNAME` (`0x08`) without permitting unbounded decompression. Check `explicit_output.exists() or explicit_output.is_symlink()` when `not options.force`.
3. **`src/pubrun/bundle/rocrate.py`:** In `_safe_contextual_file_name`, return `fallback` whenever a slash-containing `label` has an empty, `"."`, or `".."` basename, and reject raw paths whose final raw segment is `"."` or `".."` before `PurePosixPath` normalization.
4. **`tests/test_bundle_share_safety.py` & `tests/test_bundle_export.py`:** Add regression tests covering every defect above.

## Deferred / out of scope (with reason)

- **Unbounded in-memory reads of `events.jsonl` and multi-run archives in `export_bundle` (EC-51):** Deferred (`Medium-High` Remediation Risk on `complexity` and `functionality`; tracked in orchestrator `q0ncqb`).
  - Carrier: q0ncqb

## Scope check

- Over-scope: none.
- Under-scope: none within Remediation Risk threshold.

## Required tests / validation

Run `python -m pytest tests/test_bundle_share_safety.py tests/test_bundle_redact.py tests/test_bundle_export.py tests/test_bundle_rocrate.py tests/test_bundle_cli.py` and `mypy src/pubrun/bundle/share_safety.py src/pubrun/bundle/redact.py src/pubrun/bundle/export.py src/pubrun/bundle/rocrate.py`.

## Spec / documentation sync

N/A: changes reinforce existing fail-closed share-safety and archive verification guarantees documented in `docs/architecture.md`.

## Open questions

None.

## Validation and cross-check (verify before reporting done)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands `pass`.

- [ ] V-01 validates E-01
  - Required evidence: Pasted `git diff` for `share_safety.py` and `redact.py`, plus pasted `pytest` output confirming full multi-line PEM private key blocks are redacted with zero Base64 body surviving, `END ... PRIVATE KEY` fails closed, and `{"representation": "redacted", "raw": "secret"}` is rejected and redacted.
  - Observed evidence:
  - Result: pending

- [ ] V-02 validates E-02
  - Required evidence: Pasted `git diff` and pasted `pytest` output confirming dict-shaped `environment.variables` redaction/rejection, `tuple` traversal, and U+2028/U+2029 JSONL round-tripping.
  - Observed evidence:
  - Result: pending

- [ ] V-03 validates E-03
  - Required evidence: Pasted `git diff src/pubrun/bundle/export.py` and pasted `pytest` output confirming corrupt DEFLATE zip (`zlib.error`) and NUL path return `valid=False`, `created_at_utc=4300000000` exports `.tar.gz` cleanly while `1e15` raises `ValueError`, concatenated multi-member gzip with `FNAME` in member 2 fails verification while oversized gzip streams remain bounded by `stream_cap`, and dangling symlinks raise `FileExistsError` when `force=False`.
  - Observed evidence:
  - Result: pending

- [ ] V-04 validates E-04
  - Required evidence: Pasted `git diff src/pubrun/bundle/rocrate.py` and pasted `pytest` output confirming `label="/var/secret/.."` and `path="/home/alice/."` return safe fallback names without leaking path segments.
  - Observed evidence:
  - Result: pending

- [ ] V-05 validates E-05
  - Required evidence: Pasted `pytest` and `mypy` runner output across all targeted bundle suites and modules showing exit code 0.
  - Observed evidence:
  - Result: pending

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

Human approval is required before executing this plan. Do not execute until `Status: approved` is set by a human reviewer and all blocking open questions are resolved.

Execution contract:
- Scope fence: edits are declared under `- Scope-Paths:`; any out-of-scope file modified or declared file left unmodified must be justified at finalize with `--scope-reason` or `--scope-ack`.
- Honesty rule: you MUST run every required test and check and paste the actual runner output into `Observed evidence:`; never claim tests or checks passed without running them.
- Commits and push: commit only the paths you modified via `aw commit <plan> -- <paths>`; never push without an explicit human directive.
- Lifecycle transition: once all `E-*` items are `performed` and all `V-*` items are `pass`, the plan must be finalized to `.aw/records/plans/executed/` via `aw ipd finalize`. When executed by a runner, the runner owns `aw ipd finalize`; when executed manually, the executor runs `aw ipd finalize`.
