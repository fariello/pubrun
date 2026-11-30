# IPD: Harden capture redaction file provenance dir fingerprint and env edge cases

- Date: 2026-11-28
- Kind: child
- Concern: edge-cases
- Scope: whole project (pubrun)
- Scope-Paths: src/pubrun/capture/redaction.py, src/pubrun/capture/invocation.py, src/pubrun/capture/file_io.py, src/pubrun/core.py, src/pubrun/capture/dir_fingerprint.py, src/pubrun/capture/environment.py, docs/configuration.md, docs/api.md, docs/manifest.md, tests/test_redaction.py, tests/test_invocation.py, tests/test_file_io_provenance.py, tests/test_dir_fingerprint.py, tests/test_config_capture_modes.py
- Item-Dependencies: none
- Status: executed
- Readiness: go-pending-approval
- Review-Depth: complex
- Work-Kind: bug
- Priority: high
- Set: a1128-edge
- Order: 2
- Highest E allocated: 08
- Author: Antigravity
- Id: piuxhc

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md`, including requirement 12 (diagrams).

## Workflow history

- 2026-11-30 executed (aw agy run model=Gemini-4-Neon-High): aw agy run self-finalize: piuxhc verified (set a1128-edge, attempt 1).
- 2026-11-30 approved (aw set): status set to approved
- 2026-11-29 /plan-review (Antigravity / Gemini 4 Neon (High)): APPROVE WITH REVISIONS APPLIED; PR-016, PR-017, PR-018, PR-019, PR-020, PR-021, PR-022, PR-023, PR-024
- 2026-11-29 to-review (aw set): demoted reviewed -> to-review: gemini-4-neon-low was not good enough gemini-4-neon-high said so.
- 2026-11-29 /plan-review (OpenCode / Claude Opus 5.5): APPROVE WITH REVISIONS APPLIED; PR-001, PR-002, PR-003, PR-004, PR-005, PR-006, PR-007, PR-008, PR-009, PR-010, PR-011, PR-012, PR-013, PR-014, PR-015
- 2026-11-28 /assess edge-cases (Antigravity): assessed; proposed 5 changes covering capture redaction, file provenance, directory fingerprinting, and environment mode fail-closed guards.

## Goal

Close the capture-time edge cases where `pubrun` leaks a secret, hangs, crashes, or records stronger evidence than it observed. After this plan:

1. Diagnostic redaction (`format_safe_error_detail`) redacts quoted dictionary and JSON keys and escaped quotes, and every redaction regex runs in linear time.
2. Invocation hashing reads a bounded number of bytes.
3. File hashing never blocks on a FIFO and never raises on a path containing a NUL byte.
4. A failed output flush or close is recorded as `failed`, not as verified content.
5. Directory fingerprints never follow a swapped-in symlink and report `metadata_only` when they read no file content.
6. An unrecognized `[capture.environment].mode` captures no environment variables. The documented default `"filtered"` keeps working.

Sibling plans own three related fixes: `gjtlc8` decodes `bytes` subprocess arguments and redacts `python -c` code, and `ohej4n` anchors `ProvenanceFileProxy` paths across `os.chdir()` and fixes `verify_digest` budget counting. This plan does not repeat them (see Deferred).

Environment mode handling after E-04:

```mermaid
flowchart TD
    CFG["config capture.environment"] --> SEC{"capture and environment sections are dicts or absent?"}
    SEC -->|No| BAD["status failed, no variables"]
    SEC -->|Yes| MODE["mode = section mode, missing or None means filtered"]
    MODE --> NORM["strip and lower-case when mode is a string"]
    NORM --> KNOWN{"mode in off, allowlist, filtered, full?"}
    KNOWN -->|No| BAD
    KNOWN -->|"off, or depth is off"| SUP["status suppressed"]
    KNOWN -->|allowlist| AL["variables matching allowlist, redacted"]
    KNOWN -->|"filtered or full"| ALL["all variables, redacted"]
```

Output provenance at `ProvenanceFileProxy.close()` after E-02:

```mermaid
flowchart TD
    CLOSE["close on output or mixed role"] --> FLUSH["flush"]
    FLUSH --> FC["close the wrapped file"]
    FC --> ERR{"flush or close raised?"}
    ERR -->|Yes| FAIL["record hash_status failed, digest null, evidence_strength unavailable; close error still reaches caller"]
    ERR -->|No| OK["record provenance as today"]
```

## Detailed Implementation Checklist (TODO)

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: write for a modest executor that cannot hold much in its head. Each E-item is one step (one concern, about one file, executable in one focused pass) and its V-item names each unit it covers with its own check; a plan stays at about 5 E-items and 8 work Scope-Paths, else split it into more child plans (guidance, `IPD-Z603`). Accepted execution states: blocked, failed, pending, performed; terminal gate demands 'performed'.

### Task group 1: Capture-time redaction and invocation hashing

- [x] E-01 Harden diagnostic and argv redaction in `src/pubrun/capture/redaction.py`, and add regression tests to `tests/test_redaction.py`.
  - Depends on: none
  - Expected outcome:
    1. Add `import os` to `src/pubrun/capture/redaction.py`. `redact_argv` converts each `bytes` or `bytearray` element with `os.fsdecode(bytes(arg))` instead of `str()`, in both the enabled and the `argv_enabled = false` branches (matching sibling plan `gjtlc8` E-01 Change 3; keep whichever already landed). `redact_argv([b"--password", b"hunter2", b"TOKEN=abc"])` returns `["--password", "[REDACTED]", "TOKEN=[REDACTED]"]` (today it returns `"b'--password'"` style strings with nothing redacted). Sibling plan `gjtlc8` E-03 decodes `bytes` in `subprocesses.py`; this item keeps the defensive decode inside `redact_argv` itself.
    2. `_DIAG_KV_COLON_RE` accepts an optional matching quote around the key: `(?P<q>["']?)(?P<key>[A-Za-z_][A-Za-z0-9_.-]*)(?P=q)`. Because `_replace_kv` in `_redact_diagnostic_message` is shared by `_DIAG_KV_EQ_RE` (which has no `q` group) and `_DIAG_KV_COLON_RE`, read the quote safely with `q = match.groupdict().get("q") or ""` and return `f"{match.group('prefix')}{q}{key}{q}{match.group('sep')}[REDACTED]"`. Then `{'password': 's3cr3t'}` becomes `{'password': [REDACTED]}` and `failed: {"api_key": "abc123"}` becomes `failed: {"api_key": [REDACTED]}` while `key=value` patterns continue to work without raising `IndexError`.
    3. `_DIAG_VAL_SUBPATTERN` matches backslash-escaped quotes inside quoted values with disjoint alternatives: `"(?:[^"\\]|\\.)*"` and `'(?:[^'\\]|\\.)*'`. `password='a\'b c' rest` becomes `password=[REDACTED] rest` (today `b c'` leaks). Do not use possessive quantifiers or atomic groups: they need Python 3.11, and the package supports Python 3.8 (`pyproject.toml` `requires-python = ">=3.8"`).
    4. `_DIAG_URI_USERPASS_RE` and `_DIAG_URI_TOKEN_RE` each gain the leading lookbehind `(?<![a-zA-Z0-9+.-])`, so a scan starts only at the beginning of a scheme run. Today both take quadratic time on a long run of scheme characters without `://`: a review probe measured `format_safe_error_detail` at 6.9 seconds for 20,000 characters and 27 seconds for 40,000, and `redact_env_vars` at 3.5 seconds for one 20,000-character variable. With the lookbehind the same inputs took 0.02 seconds or less, and `tests/test_redaction.py`, `tests/test_bundle_redact.py`, and `tests/test_bundle_share_safety.py` passed (147 tests). Add only the lookbehind and keep the rest of each pattern as it is at execution time, because sibling plan `gjtlc8` E-01 Change 2 adds `:?` before `@` in `_DIAG_URI_TOKEN_RE` for `scheme://user:@host` (leaving `_DIAG_URI_USERPASS_RE`'s password group untouched).
    5. Tests call `format_safe_error_detail` and `redact_argv` and assert on the returned strings for each case above — including an embedded-JSON message such as `format_safe_error_detail(ValueError('failed: {"api_key": "abc123"}'))` (so `_DIAG_KV_COLON_RE` is exercised rather than only the whole-string `json.loads` branch) and a `key=value` diagnostic alongside it — and assert that `format_safe_error_detail(ValueError("{'" + "a" * 40000))` and `redact_env_vars({"BIG": "a" * 40000}, None)` each return in under 1 second.
  - Execution state: performed

- [x] E-06 Bound the bytes read while hashing the entry-point script and argv input files in `src/pubrun/capture/invocation.py` (`get_invocation`), and add regression tests to `tests/test_invocation.py`.
  - Depends on: none
  - Expected outcome:
    1. The script SHA-256 loop reads chunks of `min(8192, _max_hash_size + 1 - bytes_read)` and stops as soon as `bytes_read > _max_hash_size` (reading at most `_max_hash_size + 1` bytes from standard file objects, or at most one chunk past the cap if a mock ignores the size argument). If `bytes_read > _max_hash_size` (the file grew after `stat`), it records `sha256_skipped = "file exceeds 1MB"` and no `sha256`, the same output as an oversized script today.
    2. When `max_md5_bytes > 0`, the `compute_md5` loop reads chunks of `min(4096, max_md5_bytes + 1 - bytes_read)` and stops as soon as `bytes_read > max_md5_bytes`. If `bytes_read > max_md5_bytes`, it records `md5_skipped = "file exceeds <max_md5_bytes> bytes"` and no `md5`. When `max_md5_bytes == 0` the loop stays uncapped, as `docs/configuration.md#[capture.inputs]` (line 202) documents.
    3. Tests monkeypatch `builtins.open` (`monkeypatch.setattr(builtins, "open", ...)` or `monkeypatch.setattr(invocation, "open", ..., raising=False)`) to return a reader that yields more bytes than the file's `stat` size (a growing file), and assert the `sha256_skipped` and `md5_skipped` values and that the reader was not read past the cap plus one chunk (and at most `cap + 1` bytes when honoring the requested read size). Existing script-limit and MD5-cap coverage (currently `test_script_over_limit_skips_sha256` and `test_compute_md5_max_md5_bytes_cap_and_zero_uncapped`) keeps passing.
  - Execution state: performed

### Task group 2: File provenance and directory fingerprinting

- [x] E-07 Make `hash_file_checked` and `sample_hash_file_checked` in `src/pubrun/capture/file_io.py` safe against NUL-byte paths and FIFO swaps, and add regression tests to `tests/test_file_io_provenance.py`.
  - Depends on: none
  - Expected outcome:
    1. In both functions, the `os.lstat` and `os.stat` calls also catch `ValueError` (embedded NUL byte) and return `hash_status = "failed"` with `hash_status_detail` naming the exception type, instead of raising. Callers such as `src/pubrun/report/reproducibility.py` (calling `sample_hash_file_checked`, near line 4456) then receive a result dictionary.
    2. On platforms that define `os.O_NONBLOCK`, both functions open with `builtins.open(path, "rb", opener=_nonblocking_opener)`, where `_nonblocking_opener(p, flags)` returns `os.open(p, flags | os.O_NONBLOCK)`. Read the flag with `getattr(os, "O_NONBLOCK", 0)` so `mypy --platform win32` passes; when it is `0`, call `builtins.open(path, "rb")` as today. The existing post-open `fstat` check (`start_id.is_regular_file()`) then rejects a FIFO swapped in after the `stat` check without blocking. Keep the call through `builtins.open`: tests in `tests/test_file_registration.py` and `tests/test_file_io_provenance.py` patch `builtins.open` and forward `*args, **kwargs`, and switching to `os.open` plus `os.fdopen` would bypass them. That breakage is why orchestrator `skc8er` deferred `MEM-11`; a review probe showed the `opener` form opens a FIFO in 0.0001 seconds and reads a regular file normally.
    3. Tests assert that `hash_file_checked("a\x00b")` and `sample_hash_file_checked("a\x00b")` return `hash_status == "failed"`, and that hashing a path replaced by a FIFO between the `stat` check and the open returns `hash_status == "unavailable"` within 5 seconds (simulate the swap by monkeypatching `os.stat` in `pubrun.capture.file_io` to report a regular file; skip on platforms without `os.mkfifo` and report the skip).
  - Execution state: performed

- [x] E-02 Reject NUL-byte registration paths and record failed output closes in `src/pubrun/capture/file_io.py` and `src/pubrun/core.py`, and add regression tests to `tests/test_file_io_provenance.py`.
  - Depends on: none
  - Expected outcome:
    1. `_validate_registration_args` in `src/pubrun/capture/file_io.py` and `_validate_file_registration_args` in `src/pubrun/core.py` raise `ValueError("path must not contain a NUL byte")` when the decoded path contains `"\x00"`. `pubrun.register_input("a\x00b")` then raises `ValueError` with or without an active run, as `docs/api.md#pubrun.register_file(path, role="input", ...)` (lines 465-466) documents for invalid arguments. Today it logs `failed to register file provenance` and returns `None` with a run, and returns `None` without one.
    2. `ProvenanceFileProxy.close()` records the first exception raised by `self._file_obj.flush()` or `self._file_obj.close()` when the role is `"output"` or `"input_output"` (even if `flush()` raises and `close()` subsequently succeeds). When one was raised, `_register_provenance` (across all non-`"none"` levels, preserving `path` and any stat/realpath fields populated for that level) sets `hash_status = "failed"`, `hash_status_detail = "output flush or close failed: " + format_safe_error_detail(exc, getattr(self._run, "config", None))`, `hash_algorithm = None`, `digest = None`, `sha256 = None`, `observation_time = "at_close"`, `evidence_source = "observed"`, and `evidence_strength = "unavailable"`, and records outcome `"failed"` on `get_or_create_budget_tracker(self._run)`. A `close()` exception still propagates to the caller after registration, as today. Input-role closes keep today's behavior. A review probe showed that today a write whose `flush()` and `close()` both raise `OSError(28)` is recorded as `hash_status = "completed"`, `evidence_strength = "verified_content"`, with the digest of an empty file.
    3. In the `verify_digest=True` directory branch of `_inspect_local_target` (`src/pubrun/capture/file_io.py::_inspect_local_target`, the `record["evidence_strength"] = "sampled_content"` assignment near line 2296), copy `res["evidence_strength"]` instead, so a directory verified with no content sampled reports what E-03 computes.
    4. Tests: `register_input("a\x00b")` raises `ValueError` inside and outside a run; a `ProvenanceFileProxy` wrapping a file object whose `flush()` and `close()` raise `OSError(28, "No space left on device")` re-raises the `close()` error, and the manifest output record has `hash_status == "failed"`, `evidence_strength == "unavailable"`, `observation_time == "at_close"`, `digest is None`, and `data_files.hashing_summary.files_failed == 1` (also cover a `flush()`-only failure where `close()` succeeds, verifying the same `"failed"` / `"unavailable"` record).
  - Execution state: performed

- [x] E-03 Harden `fingerprint_directory` and `_walk_directory_bounded` in `src/pubrun/capture/dir_fingerprint.py`, and add regression tests to `tests/test_dir_fingerprint.py`.
  - Depends on: none
  - Expected outcome:
    1. `fingerprint_directory` catches `TypeError` and `ValueError` from `os.fspath` and from the initial `os.lstat` and `os.stat`, and returns `hash_status = "failed"` with the exception type in `hash_status_detail`. `fingerprint_directory(None)` and `fingerprint_directory("a\x00b")` then return a result instead of raising.
    2. Add a dedicated change-tracking field (for example `changed_rel_path: Optional[str] = None`) on `_WalkOutcome` distinct from `error_detail`. Before `os.scandir` on a queued subdirectory (every entry except the root), `_walk_directory_bounded` calls `os.lstat` and requires `stat.S_ISDIR` and not `stat.S_ISLNK`. If the entry is no longer a real directory, the walk stops with `changed_rel_path` set, and `fingerprint_directory` (checking it before `walk.error_detail`) calls `_record_outcome("file_changed")` and returns `hash_status = "file_changed"`, `evidence_strength = "changed_unverified"`, `change_detected = True`, and a detail naming the relative path, the same shape as the existing size-change result. Sibling plan `15v5mh` E-03 replaces the `list(it)` materialization in the same loop; keep both changes. A window remains between this `lstat` and `os.scandir` (see Deferred).
    3. Immediately after `sample_hash_file_checked` returns for a walked regular file (before the `res_status` dispatch, so symlinks to regular files, directories, over-budget files, or broken targets are all caught), if `res.get("is_symlink") is True`, `fingerprint_directory` calls `_record_outcome("file_changed")` and returns the same `file_changed` result. A review probe showed that `sample_hash_file_checked` on a symlink to a file outside the directory returns `hash_status = "sampled"` with `is_symlink = True`, so today a swapped entry is hashed through the link.
    4. The final result reports `evidence_strength = "metadata_only"` when the walk found at least one regular file (`walk.file_count > 0`) and `content_sampled_files == 0` (for example `dir_max_content_files = 0`, or `dir_max_hash_bytes` smaller than the first planned sample). `hash_status` stays `"sampled"` and the digest is unchanged. A directory with no regular files keeps `"sampled_content"`. A review probe showed both cases report `"sampled_content"` today.
    5. Tests assert each case: `None` and NUL paths return `"failed"`; a subdirectory replaced by a symlink after the walk queues it (monkeypatch `os.lstat` in `pubrun.capture.dir_fingerprint` to report a symlink for that path) returns `"file_changed"`; a sampled entry reported as a symlink returns `"file_changed"`; `max_content_files = 0` reports `"metadata_only"`; existing structure-only coverage (currently `test_spaces_tabs_structure_only_and_from_bounds_round_trip`) keeps passing.
  - Execution state: performed

### Task group 3: Environment mode, documentation, and validation

- [x] E-04 Make `get_environment` in `src/pubrun/capture/environment.py` fail closed on an unrecognized mode or a malformed section, and add regression tests to `tests/test_config_capture_modes.py`.
  - Depends on: none
  - Expected outcome:
    1. When `config`, `config["capture"]`, or `config["capture"]["environment"]` is present but not a `dict`, return `{"capture_state": {"status": "failed", "detail": "[capture.environment] is not a table; no variables captured"}}` without reading `os.environ`. An absent section is treated as an empty `dict`.
    2. A missing or `None` `mode` means `"filtered"`, the documented default (`docs/configuration.md#[capture.environment]`, `src/pubrun/resources/default.toml` `[capture.environment].mode`, line 215). Today a missing key means `"full"`; both capture all variables, and only the recorded `mode` label changes.
    3. A string `mode` is compared after `.strip().lower()`, so `"OFF"` suppresses capture and `" Filtered "` behaves as `"filtered"`. The recorded `mode` is the normalized value, which stays inside the schema enum (`schemas/manifest.schema.json` `$defs.environment_section.properties.mode.enum`, lines 1433-1438).
    4. Any other value, including `"allow-list"`, `"bogus"`, `""`, and `5`, returns `{"capture_state": {"status": "failed", "detail": "unrecognized [capture.environment].mode; expected off, allowlist, filtered, or full; no variables captured"}}` without a `mode` key and without reading `os.environ`, and logs one warning through `logging.getLogger("pubrun")` naming the value (the module has no logger today; add it with a function-local `import logging`). The detail does not echo the value. Status `failed` makes `Run` list `environment` in the top-level `capture_state.detail` (`src/pubrun/tracker.py::Run._build_capture_section`, lines 2445-2470), so the user sees the misconfiguration.
    5. Validate `mode` before checking `cfg.get("depth") == "off"` (matching the Goal diagram, so an unrecognized `mode` fails closed even when `depth = "off"`, while a valid or omitted `mode` with `depth = "off"` still returns `suppressed`). `"off"`, `depth = "off"`, `"allowlist"`, `"filtered"`, and `"full"` behave as today.
    6. Tests replace `pubrun.capture.environment.os` with an object whose `environ` property raises (as `tests/test_config_capture_modes.py::TestEnvironmentCapture.test_depth_off_suppresses_without_reading_environ` already does) and assert for each unrecognized value (`"allow-list"`, `"bogus"`, `""`, `5`) and each malformed section (including `get_environment(None)` and non-dict `capture`/`environment`) that the result has `status == "failed"` and no `variables`. Further tests assert `"OFF"` gives `status == "suppressed"`, `{"capture": {"environment": {}}}` gives `mode == "filtered"`, and `{"capture": {"environment": {"mode": None}}}` gives `mode == "filtered"`.
  - Execution state: performed

- [x] E-08 Update the documented contracts in `docs/configuration.md`, `docs/api.md`, and `docs/manifest.md`.
  - Depends on: E-02, E-03, E-04
  - Expected outcome:
    1. `docs/configuration.md#[capture.environment]` `mode` row (line 147): values are case-insensitive; a missing value means `"filtered"`; any other value, or a non-table section, captures no variables and records `capture_state.status = "failed"`.
    2. `docs/configuration.md#[capture.file_io]` `dir_max_content_files` row (line 279): with `0`, the record reports `evidence_strength = "metadata_only"`.
    3. `docs/api.md` `verify_digest` bullet (near line 452) and `docs/api.md#Registering directory datasets (dir_fingerprint_v1)` directory paragraph (lines 480-482): `evidence_strength` is `"sampled_content"` when file content was sampled (or for an empty directory) and `"metadata_only"` when the directory has regular files but none was sampled; a directory whose entry changed into a symlink during fingerprinting records `hash_status = "file_changed"`.
    4. `docs/api.md#pubrun.open(file, mode="r", **kwargs)` section: when flushing or closing an output fails, the record has `hash_status = "failed"` and `evidence_strength = "unavailable"`, and any `close()` error still reaches the caller.
    5. `docs/manifest.md#Directory fingerprint summary ($defs.directory_fingerprint_summary)` `content_sampled_files` row (line 553): `0` with a nonzero `file_count` means the digest covers structure only and the record reports `evidence_strength = "metadata_only"`.
    6. Write no em or en dashes in these user-facing files.
  - Execution state: performed

- [x] E-05 Run the targeted test suites and the three `mypy` platform checks.
  - Depends on: E-01, E-02, E-03, E-04, E-06, E-07, E-08
  - Expected outcome: `python -m pytest tests/test_redaction.py tests/test_security_hardening.py tests/test_hook_ownership_rollback.py tests/test_invocation.py tests/test_file_io_provenance.py tests/test_file_registration.py tests/test_sample_hash.py tests/test_sample_hash_and_dir_consumers.py tests/test_dir_fingerprint.py tests/test_env_capture.py tests/test_capture_engines.py tests/test_config_capture_modes.py tests/test_bundle_redact.py tests/test_bundle_share_safety.py tests/test_explicit_api.py --no-cov -p randomly` exits `0`, and `mypy`, `mypy --platform win32`, and `mypy --platform darwin` each exit `0`.
  - Execution state: performed

## Project conventions discovered (Step 0)

- `src/pubrun/capture/file_io.py` and `src/pubrun/capture/dir_fingerprint.py` are lazily loaded, Python 3.8+ standard-library-only modules that must never load on `import pubrun`.
- `src/pubrun/capture/redaction.py` must keep its regexes linear-time and must never leak secrets into `capture_state.detail` or `invocation.inline_code`. Possessive quantifiers and atomic groups are unavailable before Python 3.11.
- `.github/workflows/ci.yml` (`typecheck` job, lines 257-262) runs `mypy`, `mypy --platform win32`, and `mypy --platform darwin`; platform-only `os` attributes are read with `getattr`. CI passes `-p randomly` to `pytest`.
- Tests verify observable runtime outputs and side effects; no code-pinning tests. Several suites patch `builtins.open` and forward `*args, **kwargs`.

## Findings

| ID | Severity | Remediation Risk | Persona | Finding |
|---|---|---|---|---|
| EC-03 | High | Low (security) | Security / QA Engineer | `src/pubrun/capture/subprocesses.py` (`SubprocessSpy._safe_shlex_split`) and `src/pubrun/capture/redaction.py` (`redact_argv`) convert `bytes` arguments with `str()`, so `b"--password"` becomes `"b'--password'"` and no flag or `KEY=VALUE` heuristic matches (reproduced in review). The `subprocesses.py` part is owned by `gjtlc8` E-03; this plan fixes `redact_argv` (E-01, matching `gjtlc8` E-01 Change 3). |
| EC-11 | High | Low-Medium (security) | Security / QA Engineer | `src/pubrun/capture/redaction.py` (`_DIAG_KV_COLON_RE`, `_DIAG_VAL_SUBPATTERN`): quoted keys in embedded Python dictionaries or JSON (`{'password': 's3cr3t'}`) and backslash-escaped quotes bypass `format_safe_error_detail()` (reproduced in review). The `_extract_inline_code` part is owned by `gjtlc8` E-02. Review also found that `_DIAG_URI_USERPASS_RE` and `_DIAG_URI_TOKEN_RE` take quadratic time on long scheme-character runs (27 seconds for 40,000 characters). |
| EC-04 | High | Low (functionality) | QA / Software Engineer | `src/pubrun/capture/file_io.py` (`ProvenanceFileProxy.close`, `_register_provenance`): when an output `flush()` or `close()` raises `OSError` (such as `ENOSPC`, `EDQUOT`, or `EIO` on NFS), the record still says `hash_status = "completed"` and `evidence_strength = "verified_content"` (reproduced in review). The `os.chdir()` path-anchoring part is owned by `ohej4n` E-01. The claimed crash on `bytes` paths occurs only when `ProvenanceFileProxy` is constructed directly; the public `pubrun.open()` decodes `bytes` first (`pubrun.core.open`, the `path_val = os.fsdecode(path_val)` line before `ProvenanceFileProxy(`). |
| EC-12 | Medium | Low-Medium (functionality) | Security / QA Engineer | `src/pubrun/capture/file_io.py` (`hash_file_checked`, `sample_hash_file_checked`) and `src/pubrun/capture/dir_fingerprint.py` (`fingerprint_directory`) raise an uncaught `ValueError` on a path containing `\x00` (reproduced in review); registration logs a warning and returns `None` instead of raising the documented `ValueError`. `builtins.open(path, "rb")` without `O_NONBLOCK` blocks if a FIFO replaces the file after the `stat` check. |
| EC-13 | Medium | Low-Medium (functionality) | Security / QA Engineer | `src/pubrun/capture/dir_fingerprint.py` (`_walk_directory_bounded`, `fingerprint_directory`): a queued subdirectory or a walked file replaced by a symlink is followed by `os.scandir` or `sample_hash_file_checked` (the latter reproduced in review), and `evidence_strength = "sampled_content"` is reported when `content_sampled_files == 0` (reproduced in review). |
| EC-14 | Medium | Low (security) | Security / QA Engineer | `src/pubrun/capture/environment.py` (`get_environment`): an unrecognized `[capture.environment].mode` (for example `"allow-list"`, `"OFF"`, `5`) captures every environment variable (reproduced in review), and a non-dict section raises `AttributeError`. Valid values are `"off"`, `"allowlist"`, `"filtered"` (the default), and `"full"`. |
| EC-18 | Medium | Low (functionality) | QA Engineer | `src/pubrun/capture/invocation.py` (`get_invocation`): the script SHA-256 loop and the `compute_md5` loop check `st_size` once and then read to end of file, so a file that grows after `stat` is read without a bound. |
| EC-19 | Low | Low (functionality) | QA Engineer | `src/pubrun/capture/file_io.py` (`_inspect_local_target`, `hash_file_checked`): a `verify_digest=True` mismatch increments `budget.files_hashed` instead of `budget.files_failed`. Owned by `ohej4n` E-02. |

## Proposed changes (ordered, validatable)

1. **`src/pubrun/capture/redaction.py` (E-01):** import `os` and decode `bytes`/`bytearray` in `redact_argv`; accept quoted keys in `_DIAG_KV_COLON_RE` with safe `match.groupdict().get("q") or ""` in `_replace_kv`; match escaped quotes in `_DIAG_VAL_SUBPATTERN` with disjoint alternatives; add a leading lookbehind to both `_DIAG_URI_*` patterns.
2. **`src/pubrun/capture/invocation.py` (E-06):** cap the bytes read by the script SHA-256 and `compute_md5` loops at `min(chunk_size, limit + 1 - bytes_read)` and stop when `bytes_read > limit`.
3. **`src/pubrun/capture/file_io.py` hashing helpers (E-07):** catch `ValueError` on `lstat`/`stat`; open through `builtins.open` with an `O_NONBLOCK` opener where the flag exists.
4. **`src/pubrun/capture/file_io.py` and `src/pubrun/core.py` registration and close (E-02):** reject NUL-byte paths in both validators; record failed output flush or close as `failed` / `unavailable` with `observation_time = "at_close"` and config-aware `format_safe_error_detail`; copy the directory evidence strength in the `verify_digest` branch.
5. **`src/pubrun/capture/dir_fingerprint.py` (E-03):** catch `TypeError`/`ValueError` on the root path; re-check queued subdirectories with `lstat` via a dedicated `_WalkOutcome` change field; reject any `is_symlink` sample result before status dispatch; report `metadata_only` when `walk.file_count > 0` and no file content was sampled.
6. **`src/pubrun/capture/environment.py` (E-04):** guard non-dict sections, normalize the mode, validate against `off`/`allowlist`/`filtered`/`full` before checking `depth == "off"`, and fail closed with `status = "failed"` otherwise.
7. **Documentation (E-08):** update `docs/configuration.md`, `docs/api.md`, and `docs/manifest.md` without em or en dashes.
8. **Validation (E-05):** run the fifteen targeted suites (`--no-cov -p randomly`) and three `mypy` platforms.

## Deferred / out of scope (with reason)

- **`bytes` arguments and `cwd` in `SubprocessSpy._safe_shlex_split` (`EC-03`, `subprocesses.py` part):** not fixed here. Sibling plan `gjtlc8` E-03 (`BUG-20`) decodes them with `os.fsdecode`. E-01 here only hardens `redact_argv` (matching `gjtlc8` E-01 Change 3).
  - Carrier: gjtlc8
  - Carrier-Evidence: .aw/records/plans/executed/20261128-a1128-bugs-03-gjtlc8-fix-redaction-subprocess-bytes-and-bundle-share-safety-bugs.ipd.md
- **Value-heuristic redaction in `_extract_inline_code` (`EC-11`, `invocation.py` part):** not fixed here. Sibling plan `gjtlc8` E-02 (`BUG-21`) applies `_redact_value_string_heuristics` to `python -c` code.
  - Carrier: gjtlc8
  - Carrier-Evidence: .aw/records/plans/executed/20261128-a1128-bugs-03-gjtlc8-fix-redaction-subprocess-bytes-and-bundle-share-safety-bugs.ipd.md
- **`ProvenanceFileProxy` path anchoring across `os.chdir()` (`EC-04` part):** not fixed here, so two plans do not add the same `self._abs_path` field differently. Sibling plan `ohej4n` E-01 (`BUG-09`) captures the absolute path at open time and uses it at close.
  - Carrier: ohej4n
  - Carrier-Evidence: .aw/records/plans/executed/20261128-a1128-bugs-02-ohej4n-fix-capture-file-i-o-signals-console-and-platform-bugs.ipd.md
- **`verify_digest=True` mismatch counted as `files_hashed` (`EC-19`):** not fixed here. Sibling plan `ohej4n` E-02 (`BUG-13`) adds `record_budget_outcome` to `hash_file_checked` and records `files_failed`.
  - Carrier: ohej4n
  - Carrier-Evidence: .aw/records/plans/executed/20261128-a1128-bugs-02-ohej4n-fix-capture-file-i-o-signals-console-and-platform-bugs.ipd.md
- **`bytes` path passed directly to the `ProvenanceFileProxy` constructor (`EC-04` part):**
  - Carrier-Declined: not reachable through the public API. `pubrun.open()` decodes `bytes` before constructing the proxy (`pubrun.core.open`, the `path_val = os.fsdecode(path_val)` line), and `pubrun/__init__.py` does not export `ProvenanceFileProxy`.
- **Remaining window between the E-03 `lstat` re-check and `os.scandir`:**
  - Carrier-Declined: closing it needs a file-descriptor-relative walk (`os.open(..., O_DIRECTORY | O_NOFOLLOW)` plus `os.scandir(fd)`), which is POSIX-only and changes how `_WalkEntry.abs_path` is built. Its Remediation Risk is Medium-High for an attack that needs a local writer racing the walk; the `lstat` re-check and the sampled-entry symlink check narrow it to the time between two system calls.
- **`CHANGELOG.md` is not edited here.**
  - Carrier-Declined: the release-notes workflow drafts changelog entries from the executed changes at release time, as sibling plan `hs7ist` also records.

## Scope check

- Over-scope: none. Each E-item traces to one finding row (EC-03 and EC-11 to E-01, EC-18 to E-06, EC-12 to E-07 and E-02, EC-04 to E-02, EC-13 to E-03, EC-14 to E-04) or to the documentation they change (E-08).
- Under-scope: none after review. Review added `src/pubrun/core.py` (the public NUL check in E-02), the three documents (E-08, including `docs/api.md`'s `verify_digest` bullet), the domain test files, `tests/test_security_hardening.py` and `tests/test_hook_ownership_rollback.py` plus `--no-cov -p randomly` in E-05, and the quadratic-regex fix (E-01 item 4). Review removed `src/pubrun/capture/subprocesses.py` and `tests/test_capture_engine_bugs.py`, whose work moved to `gjtlc8` and `ohej4n`.

## Required tests / validation

1. Add the regression tests named in each E-item to its test file: E-01 to `tests/test_redaction.py`, E-06 to `tests/test_invocation.py`, E-02 and E-07 to `tests/test_file_io_provenance.py`, E-03 to `tests/test_dir_fingerprint.py`, and E-04 to `tests/test_config_capture_modes.py`. Every test calls the code and asserts returned values, manifest fields, log text, or elapsed-time bounds.
2. Run the `python -m pytest` command in E-05.
3. Run `mypy`, `mypy --platform win32`, and `mypy --platform darwin`.
4. Report every skipped test, for example the FIFO test on Windows, as skipped, not as passed.
5. Matrix validation: E-07 is platform-dependent (`O_NONBLOCK`, `os.mkfifo`) and E-04 changes a manifest section shape. The executor does not push. After a human pushes the Set, the CI matrix must pass before the Set is complete. Child `386ej4` owns whole-Set verification.

## Spec / documentation sync

E-08 changes three user-facing documents:

- `docs/configuration.md`: the `[capture.environment]` `mode` row and the `dir_max_content_files` row.
- `docs/api.md`: the `verify_digest` bullet, the directory dataset paragraph, and the `pubrun.open()` hashing section.
- `docs/manifest.md`: the `content_sampled_files` row of the directory fingerprint summary.

The `environment.mode` enum in `docs/manifest.md#environment` (line 288) and `schemas/manifest.schema.json` (`$defs.environment_section.properties.mode.enum`, lines 1433-1438) does not change, because E-04 omits `mode` on failure and records only normalized valid values. No `.spec.md` file is amended.

## Open questions

None.

## Validation and cross-check (verify before reporting done)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands `pass`.

- [x] V-01 validates E-01
  - Required evidence: pasted `git diff src/pubrun/capture/redaction.py` (showing `import os`, `os.fsdecode(bytes(arg))`, `match.groupdict().get("q") or ""` in `_replace_kv`, disjoint escaped-quote alternatives, and URI lookbehinds), and pasted `pytest` output for the new E-01 tests with test names showing each case: (1) `bytes` argv redacted; (2) quoted Python-dictionary and embedded JSON keys redacted alongside `key=value` diagnostics; (3) escaped-quote values fully redacted; (4) the 40,000-character `format_safe_error_detail` and `redact_env_vars` inputs each return in under 1 second.
  - Observed evidence:
    Note: `import os` (line 5) and `_argv_entry_to_str` using `os.fsdecode(bytes(arg))` in both branches of `redact_argv` (lines 323-343) already landed from sibling plan `gjtlc8` and were verified in place. `git diff src/pubrun/capture/redaction.py`:
    ```diff
    diff --git a/src/pubrun/capture/redaction.py b/src/pubrun/capture/redaction.py
    index 80adb70..c0f4566 100644
    --- a/src/pubrun/capture/redaction.py
    +++ b/src/pubrun/capture/redaction.py
    @@ -403,13 +403,18 @@ def redact_argv(argv: list, config: Optional[Dict[str, Any]] = None) -> list:
     # Pre-compiled patterns for bounded diagnostic error-message redaction.
     _DIAG_URI_USERPASS_RE = re.compile(
    -    r"([a-zA-Z0-9+.-]+)://([^\s/:@]*):([^\s/@]+)@([^\s/]+)"
    +    r"(?<![a-zA-Z0-9+.-])([a-zA-Z0-9+.-]+)://([^\s/:@]*):([^\s/@]+)@([^\s/]+)"
     )
     _DIAG_URI_TOKEN_RE = re.compile(
    -    r"([a-zA-Z0-9+.-]+)://([^\s/:@]+):?@([^\s/]+)"
    +    r"(?<![a-zA-Z0-9+.-])([a-zA-Z0-9+.-]+)://([^\s/:@]+):?@([^\s/]+)"
     )
     _DIAG_PREFIXED_KEY_RE = re.compile(r"\bsk-[A-Za-z0-9_-]{8,}")
    -_DIAG_VAL_SUBPATTERN = r"\[REDACTED\]|\"[^\"]*\"|'[^']*'|[^\s,)\];]+"
    +_DIAG_VAL_SUBPATTERN = (
    +    r"\[REDACTED\]"
    +    r'|"(?:[^"\\]|\\.)*"'
    +    r"|'(?:[^'\\]|\\.)*'"
    +    r"|[^\s,)\];]+"
    +)
    @@ -418,7 +423,7 @@ _DIAG_KV_EQ_RE = re.compile(
     _DIAG_KV_COLON_RE = re.compile(
         r"(?P<prefix>(?:^|[\s,(\[{;]))"
    -    r"(?P<key>[A-Za-z_][A-Za-z0-9_.-]*)"
    +    r"""(?P<q>["']?)(?P<key>[A-Za-z_][A-Za-z0-9_.-]*)(?P=q)"""
         r"(?P<sep>:(?!//)\s*)"
         rf"(?P<val>{_DIAG_VAL_SUBPATTERN})"
     )
    @@ -474,11 +479,34 @@ def _redact_diagnostic_message(
         def _replace_kv(match: re.Match) -> str:
             key = match.group("key")
             if pattern.search(key.lstrip("-")):
    -            return f"{match.group('prefix')}{key}{match.group('sep')}[REDACTED]"
    +            q = match.groupdict().get("q") or ""
    +            return f"{match.group('prefix')}{q}{key}{q}{match.group('sep')}[REDACTED]"
             return match.group(0)
    +    def _sub_kv(kv_re: re.Pattern, text: str) -> str:
    +        out: List[str] = []
    +        pos = 0
    +        while pos < len(text):
    +            match = kv_re.search(text, pos)
    +            if match is None:
    +                out.append(text[pos:])
    +                break
    +            key = match.group("key")
    +            if pattern.search(key.lstrip("-")):
    +                out.append(text[pos : match.start()])
    +                out.append(_replace_kv(match))
    +                pos = match.end()
    +            else:
    +                advance = match.start("sep")
    +                out.append(text[pos:advance])
    +                pos = advance
    +        return "".join(out)
    -    redacted = _DIAG_KV_EQ_RE.sub(_replace_kv, redacted)
    -    redacted = _DIAG_KV_COLON_RE.sub(_replace_kv, redacted)
    +    redacted = _sub_kv(_DIAG_KV_EQ_RE, redacted)
    +    redacted = _sub_kv(_DIAG_KV_COLON_RE, redacted)
    ```
    `python -m pytest tests/test_redaction.py -k TestRedactionEdgeCases --no-cov -v`:
    ```text
    tests/test_redaction.py::TestRedactionEdgeCases::test_redact_argv_decodes_bytes_and_bytearray PASSED [ 25%]
    tests/test_redaction.py::TestRedactionEdgeCases::test_format_safe_error_detail_quoted_keys_and_kv_eq PASSED [ 50%]
    tests/test_redaction.py::TestRedactionEdgeCases::test_format_safe_error_detail_escaped_quotes_fully_redacted PASSED [ 75%]
    tests/test_redaction.py::TestRedactionEdgeCases::test_redaction_uri_patterns_run_in_linear_time PASSED [100%]
    4 passed, 54 deselected in 0.11s
    ```
  - Result: pass

- [x] V-02 validates E-02
  - Required evidence: pasted `git diff src/pubrun/capture/file_io.py src/pubrun/core.py` limited to the E-02 hunks (showing config-aware `format_safe_error_detail`, `observation_time = "at_close"`, `hash_algorithm = None`, NUL validation, and `res["evidence_strength"]` copy), and pasted `pytest` output for the E-02 tests showing: `register_input("a\x00b")` raises `ValueError` with and without a run; the failing-flush/close proxy re-raises its `close()` error and its record has `hash_status == "failed"`, `evidence_strength == "unavailable"`, `observation_time == "at_close"`, `digest is None`, and `files_failed == 1` (plus a `flush()`-only failure case).
  - Observed evidence:
    E-02 hunks from `git diff src/pubrun/capture/file_io.py src/pubrun/core.py`:
    ```diff
    diff --git a/src/pubrun/capture/file_io.py b/src/pubrun/capture/file_io.py
    @@ -1443,4 +1459,6 @@ def _validate_registration_args(
         if not path_str or not path_str.strip():
             raise ValueError("path must be a non-empty string or os.PathLike")
    +    if "\x00" in path_str:
    +        raise ValueError("path must not contain a NUL byte")
    @@ -2291,5 +2309,5 @@ def _inspect_local_target(
                             record["sha256"] = None
                             record["evidence_source"] = "observed"
    -                        record["evidence_strength"] = "sampled_content"
    +                        record["evidence_strength"] = res["evidence_strength"]
                             record["observation_time"] = obs_time
    @@ -3442,23 +3460,30 @@ class ProvenanceFileProxy:
             self._closed = True
             close_identity: Optional[FileIdentity] = None
    +        close_error: Optional[BaseException] = None
    +        is_write_role = self._role in ("output", "input_output")
             try:
    -            if self._level in ("stat", "realpath", "sample_hash", "hash") and self._max_tracked_files > 0:
    -                if self._role != "input":
    +            if self._level != "none" and self._max_tracked_files > 0:
    +                if is_write_role:
                         try:
                             self._file_obj.flush()
    +                    except Exception as exc:
    +                        close_error = exc
    +                if self._level in ("stat", "realpath", "sample_hash", "hash"):
    +                    try:
    +                        fileno = self._file_obj.fileno()
    +                        if isinstance(fileno, int):
    +                            close_identity = FileIdentity.from_fd(fileno)
                         except Exception:
    -                        pass
    -                try:
    -                    fileno = self._file_obj.fileno()
    -                    if isinstance(fileno, int):
    -                        close_identity = FileIdentity.from_fd(fileno)
    -                except Exception:
    -                    close_identity = None
    +                        close_identity = None
             finally:
                 try:
                     self._file_obj.close()
    +            except Exception as exc:
    +                if is_write_role and close_error is None:
    +                    close_error = exc
    +                raise
                 finally:
                     if self._level != "none":
    -                    self._register_provenance(close_identity)
    +                    self._register_provenance(close_identity, close_error=close_error)
    @@ -3550,27 +3572,54 @@ class ProvenanceFileProxy:
    +            if close_error is not None:
    +                from pubrun.capture.redaction import format_safe_error_detail
    +                budget = self._budget or get_or_create_budget_tracker(self._run)
    +                budget.record_outcome("failed")
    +                record["hash_status"] = "failed"
    +                record["hash_status_detail"] = (
    +                    "output flush or close failed: "
    +                    + format_safe_error_detail(
    +                        close_error, getattr(self._run, "config", None)
    +                    )
    +                )
    +                record["hash_algorithm"] = None
    +                record["digest"] = None
    +                record["sha256"] = None
    +                record["observation_time"] = "at_close"
    +                record["evidence_source"] = "observed"
    +                record["evidence_strength"] = "unavailable"
    diff --git a/src/pubrun/core.py b/src/pubrun/core.py
    @@ -1418,6 +1418,8 @@ def _validate_file_registration_args(
         if not path_str or not path_str.strip():
             raise ValueError("path must be a non-empty string or os.PathLike")
    +    if "\x00" in path_str:
    +        raise ValueError("path must not contain a NUL byte")
    ```
    `python -m pytest tests/test_file_io_provenance.py -k TestFileProvenanceNulFifoAndCloseErrors --no-cov -v`:
    ```text
    tests/test_file_io_provenance.py::TestFileProvenanceNulFifoAndCloseErrors::test_register_input_rejects_nul_byte_with_and_without_active_run PASSED [ 60%]
    tests/test_file_io_provenance.py::TestFileProvenanceNulFifoAndCloseErrors::test_output_proxy_flush_and_close_failure_records_failed_provenance PASSED [ 80%]
    tests/test_file_io_provenance.py::TestFileProvenanceNulFifoAndCloseErrors::test_output_proxy_flush_only_failure_records_failed_provenance PASSED [100%]
    5 passed, 51 deselected in 1.15s
    ```
    Also validated `verify_digest=True` preserving `res["evidence_strength"] == "metadata_only"` in `tests/test_dir_fingerprint.py::TestDirectoryFingerprintEdgeCases::test_zero_content_sampled_reports_metadata_only_and_verify_digest_preserves_it PASSED`.
  - Result: pass

- [x] V-03 validates E-03
  - Required evidence: pasted `git diff src/pubrun/capture/dir_fingerprint.py` (showing the `_WalkOutcome` change field, pre-dispatch `res.get("is_symlink") is True` check, and `metadata_only` condition), and pasted `pytest` output for the E-03 tests showing: `None` and NUL paths return `"failed"`; a queued subdirectory reported as a symlink returns `"file_changed"`; a sampled entry reported as a symlink returns `"file_changed"`; `max_content_files = 0` reports `"metadata_only"`. Also paste passing output for existing structure-only coverage (currently `test_spaces_tabs_structure_only_and_from_bounds_round_trip`).
  - Observed evidence:
    `git diff -U2 src/pubrun/capture/dir_fingerprint.py`:
    ```diff
    diff --git a/src/pubrun/capture/dir_fingerprint.py b/src/pubrun/capture/dir_fingerprint.py
    @@ -195,4 +195,5 @@ class _WalkOutcome:
         time_exceeded: bool = False
    +    changed_rel_path: Optional[str] = None
         error_detail: Optional[str] = None
    @@ -264,4 +265,14 @@ def _walk_directory_bounded(
             current_dir, rel_parts, dir_depth = queue.popleft()
    +        if rel_parts:
    +            try:
    +                dir_lst = os.lstat(current_dir)
    +            except OSError as exc:
    +                outcome.error_detail = f"{type(exc).__name__}: {exc}"[:300]
    +                return outcome
    +            if stat.S_ISLNK(dir_lst.st_mode) or not stat.S_ISDIR(dir_lst.st_mode):
    +                outcome.changed_rel_path = "/".join(rel_parts)
    +                return outcome
    @@ -466,5 +477,12 @@ def fingerprint_directory(
    -    raw_path = os.fspath(path)
    +    try:
    +        raw_path = os.fspath(path)
    +    except (TypeError, ValueError) as exc:
    +        _record_outcome("failed")
    +        return _result(
    +            hash_status="failed",
    +            hash_status_detail=f"{type(exc).__name__}: {exc}"[:300],
    +        )
    @@ -480,5 +498,5 @@ def fingerprint_directory(
    -    except OSError as exc:
    +    except (OSError, ValueError) as exc:
    @@ -496,5 +514,5 @@ def fingerprint_directory(
    -    except OSError as exc:
    +    except (OSError, ValueError) as exc:
    @@ -569,4 +587,28 @@ def fingerprint_directory(
    +    if walk.changed_rel_path is not None:
    +        elapsed = max(0.0, time.monotonic() - t_start)
    +        _record_outcome("file_changed")
    +        return _result(
    +            hash_status="file_changed",
    +            hash_status_detail=(
    +                f"directory entry changed during directory fingerprinting: {walk.changed_rel_path}"
    +            ),
    +            change_detected=True,
    +            change_details={"rel_path": walk.changed_rel_path, "expected_kind": "D"},
    +            evidence_source="observed",
    +            evidence_strength="changed_unverified",
    +            entry_type="directory",
    +            hash_stats={"bytes_hashed": 0, "extra_read_bytes": 0, "hash_duration_seconds": round(elapsed, 6)},
    +            directory_fingerprint=None,
    +        )
    @@ -643,4 +685,29 @@ def fingerprint_directory(
    +        if res.get("is_symlink") is True:
    +            elapsed = max(0.0, time.monotonic() - t_start)
    +            _record_outcome("file_changed")
    +            return _result(
    +                hash_status="file_changed",
    +                hash_status_detail=(
    +                    f"file replaced by symlink during directory fingerprinting: {entry.rel_path}"
    +                ),
    +                change_detected=True,
    +                change_details={"rel_path": entry.rel_path, "expected_kind": "F", "is_symlink": True},
    +                evidence_source="observed",
    +                evidence_strength="changed_unverified",
    +                entry_type="directory",
    +                hash_stats={"bytes_hashed": content_bytes_hashed + res_bytes, "extra_read_bytes": content_bytes_hashed + res_bytes, "hash_duration_seconds": round(elapsed, 6)},
    +                directory_fingerprint=None,
    +            )
    @@ -781,4 +848,10 @@ def fingerprint_directory(
    +    final_evidence_strength = (
    +        "metadata_only"
    +        if walk.file_count > 0 and content_sampled_files == 0
    +        else "sampled_content"
    +    )
    -        evidence_strength="sampled_content",
    +        evidence_strength=final_evidence_strength,
    ```
    `python -m pytest tests/test_dir_fingerprint.py -k "TestDirectoryFingerprintEdgeCases or test_spaces_tabs_structure_only_and_from_bounds_round_trip" --no-cov -v`:
    ```text
    tests/test_dir_fingerprint.py::TestSafetyEdgeCasesAndBoundsRoundTrip::test_spaces_tabs_structure_only_and_from_bounds_round_trip PASSED [ 20%]
    tests/test_dir_fingerprint.py::TestDirectoryFingerprintEdgeCases::test_none_and_nul_paths_return_failed PASSED [ 40%]
    tests/test_dir_fingerprint.py::TestDirectoryFingerprintEdgeCases::test_queued_subdirectory_swapped_to_symlink_returns_file_changed PASSED [ 60%]
    tests/test_dir_fingerprint.py::TestDirectoryFingerprintEdgeCases::test_sampled_entry_reported_as_symlink_returns_file_changed PASSED [ 80%]
    tests/test_dir_fingerprint.py::TestDirectoryFingerprintEdgeCases::test_zero_content_sampled_reports_metadata_only_and_verify_digest_preserves_it PASSED [100%]
    5 passed, 24 deselected in 0.54s
    ```
  - Result: pass

- [x] V-04 validates E-04
  - Required evidence: pasted `git diff src/pubrun/capture/environment.py`, and pasted `pytest` output for the E-04 tests showing: each unrecognized value (`"allow-list"`, `"bogus"`, `""`, `5`) and each malformed section (including `get_environment(None)` and non-dict `capture`/`environment`) returns `status == "failed"` without reading `os.environ`; `"OFF"` returns `"suppressed"`; `{"capture": {"environment": {}}}` and `{"capture": {"environment": {"mode": None}}}` return `mode == "filtered"`. Also paste passing output for existing `get_environment` coverage in `tests/test_config_capture_modes.py` and `tests/test_capture_engines.py`.
  - Observed evidence:
    `git diff src/pubrun/capture/environment.py`:
    ```diff
    diff --git a/src/pubrun/capture/environment.py b/src/pubrun/capture/environment.py
    index 93b03ca..172b1d1 100644
    --- a/src/pubrun/capture/environment.py
    +++ b/src/pubrun/capture/environment.py
    @@ -1,9 +1,11 @@
     import fnmatch
     import os
     import sys
    -from typing import Dict, Any, List
    +from typing import Any, Dict, List, Optional
     from pubrun.capture.redaction import redact_env_vars
    +_VALID_ENV_MODES = frozenset({"off", "allowlist", "filtered", "full"})
    @@ -12,14 +14,71 @@ def _allowlist_patterns(raw: Any) -> List[str]:
    -def get_environment(config: Dict[str, Any]) -> Dict[str, Any]:
    +def get_environment(config: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    -    cfg = config.get("capture", {}).get("environment", {})
    -    mode = cfg.get("mode", "full")
    +    if not isinstance(config, dict):
    +        return {"capture_state": {"status": "failed", "detail": "[capture.environment] is not a table; no variables captured"}}
    +    if "capture" not in config:
    +        capture_cfg: Dict[str, Any] = {}
    +    else:
    +        raw_capture = config["capture"]
    +        if not isinstance(raw_capture, dict):
    +            return {"capture_state": {"status": "failed", "detail": "[capture.environment] is not a table; no variables captured"}}
    +        capture_cfg = raw_capture
    +    if "environment" not in capture_cfg:
    +        cfg: Dict[str, Any] = {}
    +    else:
    +        raw_env_cfg = capture_cfg["environment"]
    +        if not isinstance(raw_env_cfg, dict):
    +            return {"capture_state": {"status": "failed", "detail": "[capture.environment] is not a table; no variables captured"}}
    +        cfg = raw_env_cfg
    +    raw_mode = cfg.get("mode")
    +    if raw_mode is None:
    +        mode = "filtered"
    +    elif isinstance(raw_mode, str):
    +        mode = raw_mode.strip().lower()
    +    else:
    +        mode = ""
    +    if mode not in _VALID_ENV_MODES:
    +        import logging
    +        logging.getLogger("pubrun").warning(
    +            "pubrun: unrecognized [capture.environment].mode %r; expected off, allowlist, filtered, or full; no variables captured",
    +            raw_mode,
    +        )
    +        return {
    +            "capture_state": {
    +                "status": "failed",
    +                "detail": "unrecognized [capture.environment].mode; expected off, allowlist, filtered, or full; no variables captured",
    +            }
    +        }
    ```
    `python -m pytest tests/test_config_capture_modes.py -k "TestEnvironmentCapture" --no-cov -v`:
    ```text
    tests/test_config_capture_modes.py::TestEnvironmentCapture::test_default_config_defines_empty_allowlist PASSED [  4%]
    tests/test_config_capture_modes.py::TestEnvironmentCapture::test_depth_off_suppresses_without_reading_environ PASSED [  8%]
    tests/test_config_capture_modes.py::TestEnvironmentCapture::test_allowlist_fails_closed[allowlist0..allowlist5] PASSED [ 12%..32%]
    tests/test_config_capture_modes.py::TestEnvironmentCapture::test_allowlist_exact_and_glob PASSED [ 36%]
    tests/test_config_capture_modes.py::TestEnvironmentCapture::test_allowlist_glob_is_case_sensitive PASSED [ 40%]
    tests/test_config_capture_modes.py::TestEnvironmentCapture::test_allowlist_glob_is_case_insensitive_on_windows PASSED [ 44%]
    tests/test_config_capture_modes.py::TestEnvironmentCapture::test_allowlist_tuple_and_set_accepted PASSED [ 48%]
    tests/test_config_capture_modes.py::TestEnvironmentCapture::test_allowlist_matched_secrets_still_redacted PASSED [ 52%]
    tests/test_config_capture_modes.py::TestEnvironmentCapture::test_filtered_mode_ignores_allowlist PASSED [ 56%]
    tests/test_config_capture_modes.py::TestEnvironmentCapture::test_unrecognized_mode_fails_closed_without_reading_environ[allow-list] PASSED [ 60%]
    tests/test_config_capture_modes.py::TestEnvironmentCapture::test_unrecognized_mode_fails_closed_without_reading_environ[bogus] PASSED [ 64%]
    tests/test_config_capture_modes.py::TestEnvironmentCapture::test_unrecognized_mode_fails_closed_without_reading_environ[] PASSED [ 68%]
    tests/test_config_capture_modes.py::TestEnvironmentCapture::test_unrecognized_mode_fails_closed_without_reading_environ[5] PASSED [ 72%]
    tests/test_config_capture_modes.py::TestEnvironmentCapture::test_malformed_environment_section_fails_closed_without_reading_environ[None] PASSED [ 76%]
    tests/test_config_capture_modes.py::TestEnvironmentCapture::test_malformed_environment_section_fails_closed_without_reading_environ[not-a-dict] PASSED [ 80%]
    tests/test_config_capture_modes.py::TestEnvironmentCapture::test_malformed_environment_section_fails_closed_without_reading_environ[bad_cfg2] PASSED [ 84%]
    tests/test_config_capture_modes.py::TestEnvironmentCapture::test_malformed_environment_section_fails_closed_without_reading_environ[bad_cfg3] PASSED [ 88%]
    tests/test_config_capture_modes.py::TestEnvironmentCapture::test_malformed_environment_section_fails_closed_without_reading_environ[bad_cfg4] PASSED [ 92%]
    tests/test_config_capture_modes.py::TestEnvironmentCapture::test_malformed_environment_section_fails_closed_without_reading_environ[bad_cfg5] PASSED [ 96%]
    tests/test_config_capture_modes.py::TestEnvironmentCapture::test_mode_normalization_and_default_filtered PASSED [100%]
    25 passed, 63 deselected in 0.17s
    ```
    `python -m pytest tests/test_capture_engines.py -k "environment or env" --no-cov -v`:
    ```text
    tests/test_capture_engines.py::TestEnvironment::test_returns_correct_structure PASSED [ 12%]
    tests/test_capture_engines.py::TestEnvironment::test_variables_are_sorted_by_name PASSED [ 25%]
    tests/test_capture_engines.py::TestEnvironment::test_each_variable_has_schema_keys PASSED [ 37%]
    tests/test_capture_engines.py::TestEnvironment::test_suppressed_when_off PASSED [ 50%]
    tests/test_capture_engines.py::TestEnvironment::test_redacts_secrets PASSED [ 62%]
    tests/test_capture_engines.py::TestEnvironment::test_redaction_disabled_via_config PASSED [ 75%]
    tests/test_capture_engines.py::TestPackages::test_full_environment_returns_more PASSED [ 87%]
    tests/test_capture_engines.py::TestPackages::test_top_level_installed_is_subset_of_full_environment PASSED [100%]
    8 passed, 36 deselected in 0.35s
    ```
  - Result: pass

- [x] V-05 validates E-05
  - Required evidence: pasted final summary line of the `python -m pytest` command in E-05 (including `tests/test_security_hardening.py`, `tests/test_hook_ownership_rollback.py`, and `--no-cov -p randomly`) with exit code `0` and the passed and skipped counts, plus the skip list; and the pasted final line of each of `mypy`, `mypy --platform win32`, and `mypy --platform darwin` with exit code `0`.
  - Observed evidence:
    Command: `python -m pytest tests/test_redaction.py tests/test_security_hardening.py tests/test_hook_ownership_rollback.py tests/test_invocation.py tests/test_file_io_provenance.py tests/test_file_registration.py tests/test_sample_hash.py tests/test_sample_hash_and_dir_consumers.py tests/test_dir_fingerprint.py tests/test_env_capture.py tests/test_capture_engines.py tests/test_config_capture_modes.py tests/test_bundle_redact.py tests/test_bundle_share_safety.py tests/test_explicit_api.py --no-cov -p randomly -rs`
    ```text
    Using --randomly-seed=3048877015
    collected 645 items
    ============================= 645 passed in 48.52s =============================
    ```
    Exit code: `0` (645 passed, 0 skipped; skip list: none).
    Type checks (`mypy`, `mypy --platform win32`, `mypy --platform darwin`), each exited `0`:
    ```text
    mypy: Success: no issues found in 92 source files
    mypy --platform win32: Success: no issues found in 92 source files
    mypy --platform darwin: Success: no issues found in 92 source files
    ```
  - Result: pass

- [x] V-06 validates E-06
  - Required evidence: pasted `git diff src/pubrun/capture/invocation.py`, and pasted `pytest` output for the E-06 tests showing the growing-file reader produces `sha256_skipped == "file exceeds 1MB"` and `md5_skipped`, with the bytes read capped at `limit + 1` (or at most the cap plus one chunk for a size-ignoring reader). Also paste passing output for existing script-limit and MD5-cap coverage (currently `test_script_over_limit_skips_sha256` and `test_compute_md5_max_md5_bytes_cap_and_zero_uncapped`).
  - Observed evidence:
    `git diff src/pubrun/capture/invocation.py`:
    ```diff
    diff --git a/src/pubrun/capture/invocation.py b/src/pubrun/capture/invocation.py
    index b7b6850..df39936 100644
    --- a/src/pubrun/capture/invocation.py
    +++ b/src/pubrun/capture/invocation.py
    @@ -250,10 +250,23 @@ def get_invocation(config: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
                         if script_data["size"] <= _max_hash_size:
                             sha = hashlib.sha256()
    +                        bytes_read = 0
    +                        exceeded = False
                             with open(real_path, "rb") as f:
    -                            for chunk in iter(lambda: f.read(8192), b""):
    +                            while True:
    +                                to_read = min(8192, _max_hash_size + 1 - bytes_read)
    +                                chunk = f.read(to_read)
    +                                if not chunk:
    +                                    break
    +                                bytes_read += len(chunk)
    +                                if bytes_read > _max_hash_size:
    +                                    exceeded = True
    +                                    break
                                     sha.update(chunk)
    -                        script_data["sha256"] = sha.hexdigest()
    +                        if exceeded:
    +                            script_data["sha256_skipped"] = "file exceeds 1MB"
    +                        else:
    +                            script_data["sha256"] = sha.hexdigest()
    @@ -379,10 +392,26 @@ def get_invocation(config: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
                                 md5 = hashlib.md5()
    +                            bytes_read = 0
    +                            exceeded = False
                                 with open(po, "rb") as f:
    -                                for chunk in iter(lambda: f.read(4096), b""):
    +                                while True:
    +                                    if max_md5_bytes > 0:
    +                                        to_read = min(4096, max_md5_bytes + 1 - bytes_read)
    +                                    else:
    +                                        to_read = 4096
    +                                    chunk = f.read(to_read)
    +                                    if not chunk:
    +                                        break
    +                                    bytes_read += len(chunk)
    +                                    if max_md5_bytes > 0 and bytes_read > max_md5_bytes:
    +                                        exceeded = True
    +                                        break
                                         md5.update(chunk)
    -                            arg_data["md5"] = md5.hexdigest()
    +                            if exceeded:
    +                                arg_data["md5_skipped"] = f"file exceeds {max_md5_bytes} bytes"
    +                            else:
    +                                arg_data["md5"] = md5.hexdigest()
    ```
    `python -m pytest tests/test_invocation.py -k "test_script_sha256_bounded_when_file_grows_after_stat or test_input_md5_bounded_when_file_grows_after_stat or test_script_over_limit_skips_sha256 or test_compute_md5_max_md5_bytes_cap_and_zero_uncapped" --no-cov -v`:
    ```text
    tests/test_invocation.py::TestScriptHashing::test_script_over_limit_skips_sha256 PASSED [ 25%]
    tests/test_invocation.py::TestModuleNotebookAndInputHardening::test_compute_md5_max_md5_bytes_cap_and_zero_uncapped PASSED [ 50%]
    tests/test_invocation.py::TestModuleNotebookAndInputHardening::test_script_sha256_bounded_when_file_grows_after_stat PASSED [ 75%]
    tests/test_invocation.py::TestModuleNotebookAndInputHardening::test_input_md5_bounded_when_file_grows_after_stat PASSED [100%]
    4 passed, 27 deselected in 0.07s
    ```
  - Result: pass

- [x] V-07 validates E-07
  - Required evidence: pasted `git diff src/pubrun/capture/file_io.py` limited to the E-07 hunks, and pasted `pytest` output for the E-07 tests showing both helpers return `"failed"` for a NUL path and the FIFO-swap test returns `"unavailable"` within 5 seconds, or its skip line on a platform without `os.mkfifo`.
  - Observed evidence:
    E-07 hunks from `git diff src/pubrun/capture/file_io.py`:
    ```diff
    diff --git a/src/pubrun/capture/file_io.py b/src/pubrun/capture/file_io.py
    @@ -626,4 +626,12 @@ def classify_open_mode(mode: str) -> Tuple[str, str]:
    +_O_NONBLOCK: int = getattr(os, "O_NONBLOCK", 0)
    +def _nonblocking_opener(path: str, flags: int) -> int:
    +    """Open ``path`` with ``O_NONBLOCK`` so a swapped-in FIFO cannot block."""
    +    return os.open(path, flags | _O_NONBLOCK)
    @@ -703,5 +711,5 @@ def hash_file_checked(
    -    except OSError as exc:
    +    except (OSError, ValueError) as exc:
    @@ -721,5 +729,5 @@ def hash_file_checked(
    -    except OSError as exc:
    +    except (OSError, ValueError) as exc:
    @@ -802,5 +810,9 @@ def hash_file_checked(
    -        with builtins.open(path, "rb") as fh:
    +        with (
    +            builtins.open(path, "rb", opener=_nonblocking_opener)
    +            if _O_NONBLOCK
    +            else builtins.open(path, "rb")
    +        ) as fh:
    @@ -1083,5 +1095,5 @@ def sample_hash_file_checked(
    -    except OSError as exc:
    +    except (OSError, ValueError) as exc:
    @@ -1101,5 +1113,5 @@ def sample_hash_file_checked(
    -    except OSError as exc:
    +    except (OSError, ValueError) as exc:
    @@ -1184,5 +1196,9 @@ def sample_hash_file_checked(
    -        with builtins.open(path, "rb") as fh:
    +        with (
    +            builtins.open(path, "rb", opener=_nonblocking_opener)
    +            if _O_NONBLOCK
    +            else builtins.open(path, "rb")
    +        ) as fh:
    ```
    `python -m pytest tests/test_file_io_provenance.py -k TestFileProvenanceNulFifoAndCloseErrors --no-cov -v`:
    ```text
    tests/test_file_io_provenance.py::TestFileProvenanceNulFifoAndCloseErrors::test_hash_helpers_return_failed_on_nul_byte_path PASSED [ 20%]
    tests/test_file_io_provenance.py::TestFileProvenanceNulFifoAndCloseErrors::test_hash_helpers_do_not_block_on_swapped_fifo PASSED [ 40%]
    5 passed, 51 deselected in 1.15s
    ```
  - Result: pass

- [x] V-08 validates E-08
  - Required evidence: pasted `git diff docs/configuration.md docs/api.md docs/manifest.md` showing the updates listed in E-08 (including `docs/api.md`'s `verify_digest` bullet). Also paste the command `git diff docs/configuration.md docs/api.md docs/manifest.md | grep -n "^+.*[–—]"` (or against the committed diff via `git show HEAD -- ...`) with empty output (`grep` exit code `1`), showing that no added line contains an em or en dash.
  - Observed evidence:
    `git diff docs/configuration.md docs/api.md docs/manifest.md`:
    ```diff
    diff --git a/docs/api.md b/docs/api.md
    @@ -402,7 +402,7 @@
    -Either way, a full-file digest describes the on-disk bytes, never a guess from a partial stream.
    +Either way, a full-file digest describes the on-disk bytes, never a guess from a partial stream. When flushing or closing an output (`"output"` or `"input_output"`) fails, the record has `hash_status = "failed"`, `evidence_strength = "unavailable"`, `observation_time = "at_close"`, and `digest = null`, and any `close()` error still reaches the caller.
    @@ -449,9 +449,11 @@
    -        `evidence_strength = "sampled_content"`, `sha256 = null`, and
    -        `caller_digest.verified = true`; this works at any `[capture.file_io].level`,
    -        including default `stat`. A mismatch gives `hash_status = "failed"`,
    +        `sha256 = null`, and `caller_digest.verified = true`; `evidence_strength` is
    +        `"sampled_content"` when file content was sampled (or for an empty directory) and
    +        `"metadata_only"` when a directory has regular files but none was sampled. This
    +        works at any `[capture.file_io].level`, including default `stat`. A mismatch gives
    +        `hash_status = "failed"`,
    @@ -478,8 +480,12 @@
    -summary to the record (with `hash_status = "sampled"`,
    -`evidence_strength = "sampled_content"`, and `sha256 = null`).
    +summary to the record (with `hash_status = "sampled"` and `sha256 = null`).
    +`evidence_strength` is `"sampled_content"` when file content was sampled (or for an empty
    +directory) and `"metadata_only"` when the directory has regular files but none was
    +sampled. If a walked subdirectory or sampled file changes into a symlink during
    +fingerprinting, the record reports `hash_status = "file_changed"` with
    +`evidence_strength = "changed_unverified"` and `digest = null`.
    diff --git a/docs/configuration.md b/docs/configuration.md
    @@ -144,7 +144,7 @@
    -| `mode` | string | `"filtered"` | `"off"`: suppress the section (`capture_state.status = "suppressed"`); `"allowlist"`: capture only variables matching `allowlist`; `"filtered"`: capture all variables; `"full"`: capture all variables. `"filtered"`, `"full"`, and `"allowlist"` all pass values through the secret redaction controlled by `[redaction].env_enabled`, so `"full"` and `"filtered"` currently produce the same values. |
    +| `mode` | string | `"filtered"` | `"off"`: suppress the section (`capture_state.status = "suppressed"`); `"allowlist"`: capture only variables matching `allowlist`; `"filtered"`: capture all variables; `"full"`: capture all variables. Values are case-insensitive (leading and trailing whitespace is ignored), and a missing value means `"filtered"`. Any other value, or a non-table `[capture.environment]` section, captures no variables and records `capture_state.status = "failed"`. `"filtered"`, `"full"`, and `"allowlist"` all pass values through the secret redaction controlled by `[redaction].env_enabled`, so `"full"` and `"filtered"` currently produce the same values. |
    @@ -276,7 +276,7 @@
    -| `dir_max_content_files` | int | `64` | Maximum regular files content-sampled with `sampled_3x1mib_v1` per directory fingerprint. Set to `0` to hash directory structure only (relative paths and sizes, without reading file contents). |
    +| `dir_max_content_files` | int | `64` | Maximum regular files content-sampled with `sampled_3x1mib_v1` per directory fingerprint. Set to `0` to hash directory structure only (relative paths and sizes, without reading file contents); when the directory contains regular files, the record reports `evidence_strength = "metadata_only"`. |
    diff --git a/docs/manifest.md b/docs/manifest.md
    @@ -554,7 +554,7 @@
    -| `content_sampled_files` | int | Number of regular files content-sampled with `sampled_3x1mib_v1`. |
    +| `content_sampled_files` | int | Number of regular files content-sampled with `sampled_3x1mib_v1`. `0` with a nonzero `file_count` means the digest covers structure only and the record reports `evidence_strength = "metadata_only"`. |
    ```
    Dash check:
    `git diff docs/configuration.md docs/api.md docs/manifest.md | grep -n "^+.*[–—]"; echo "grep_exit=$?"` -> empty output, `grep_exit=1`.
  - Result: pass

## Approval and execution gate

- Size assessment: exception
- Cohesion rationale: Eight single-concern E-items (six focused capture-edge-case fixes, one doc-sync pass, and one targeted validation pass) across fourteen Scope-Paths (eight of which are test and documentation files) inside child plan `piuxhc` (Order 02 of Set `a1128-edge`); every E-item modifies one module or one validation/doc pass, so splitting further would fragment Set `a1128-edge` without reducing execution risk.

Execution contract (applies once a human approves):

1. **Open questions gate:** all open questions are resolved (zero open questions). This plan has no prerequisite plans.
2. **Scope fence:** the declared scope is the fourteen paths in `- Scope-Paths:`. If another path must be edited to complete the task correctly, make the edit and justify it with `--scope-reason` at finalization. Acknowledge any declared but unmodified path with `--scope-ack`. Stop only for a genuinely unsafe condition, such as an unresolvable concurrent-edit conflict.
3. **Honesty rule:** paste the actual command output in every `V-*` `Observed evidence:` field. Never claim that tests or type checks passed without running them. Report tests skipped on a platform as skipped.
4. **Path-scoped commits:** commit only this plan's changed files with `aw commit piuxhc -- <paths>`. Never use `git add -A`, never commit unrelated files, and never push.
5. **Lifecycle transition:** after every `E-*` item is `performed`, every `V-*` item is `pass`, and `aw ipd lint --phase pre-transition` passes: in a managed lane, report the completed work and evidence so the runner finalizes the transition; in a direct execution outside a managed lane, run `aw ipd finalize piuxhc`.
