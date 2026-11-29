# IPD: Harden capture redaction file provenance dir fingerprint and env edge cases

- Date: 2026-11-28
- Kind: child
- Concern: edge-cases
- Scope: whole project (pubrun)
- Scope-Paths: src/pubrun/capture/redaction.py, src/pubrun/capture/invocation.py, src/pubrun/capture/file_io.py, src/pubrun/core.py, src/pubrun/capture/dir_fingerprint.py, src/pubrun/capture/environment.py, docs/configuration.md, docs/api.md, docs/manifest.md, tests/test_redaction.py, tests/test_invocation.py, tests/test_file_io_provenance.py, tests/test_dir_fingerprint.py, tests/test_config_capture_modes.py
- Item-Dependencies: none
- Status: to-review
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
    CFG[config capture.environment] --> SEC{capture and environment sections are dicts or absent?}
    SEC -->|No| BAD[status failed, no variables]
    SEC -->|Yes| MODE[mode = section mode, missing or None means filtered]
    MODE --> NORM[strip and lower-case when mode is a string]
    NORM --> KNOWN{mode in off, allowlist, filtered, full?}
    KNOWN -->|No| BAD
    KNOWN -->|off, or depth is off| SUP[status suppressed]
    KNOWN -->|allowlist| AL[variables matching allowlist, redacted]
    KNOWN -->|filtered or full| ALL[all variables, redacted]
```

Output provenance at `ProvenanceFileProxy.close()` after E-02:

```mermaid
flowchart TD
    CLOSE[close on output or mixed role] --> FLUSH[flush]
    FLUSH --> FC[close the wrapped file]
    FC --> ERR{flush or close raised?}
    ERR -->|Yes| FAIL[record hash_status failed, digest null, evidence_strength unavailable; close error still reaches caller]
    ERR -->|No| OK[record provenance as today]
```

## Detailed Implementation Checklist (TODO)

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: write for a modest executor that cannot hold much in its head. Each E-item is one step (one concern, about one file, executable in one focused pass) and its V-item names each unit it covers with its own check; a plan stays at about 5 E-items and 8 work Scope-Paths, else split it into more child plans (guidance, `IPD-Z603`). Accepted execution states: blocked, failed, pending, performed; terminal gate demands 'performed'.

### Task group 1: Capture-time redaction and invocation hashing

- [ ] E-01 Harden diagnostic and argv redaction in `src/pubrun/capture/redaction.py`, and add regression tests to `tests/test_redaction.py`.
  - Depends on: none
  - Expected outcome:
    1. `redact_argv` converts each `bytes` element with `os.fsdecode` instead of `str()`, in both the enabled and the `argv_enabled = false` branches. `redact_argv([b"--password", b"hunter2", b"TOKEN=abc"])` returns `["--password", "[REDACTED]", "TOKEN=[REDACTED]"]` (today it returns `"b'--password'"` style strings with nothing redacted). Sibling plan `gjtlc8` E-01 decodes `bytes` in `subprocesses.py`; this item is the defensive decode inside the redactor itself.
    2. `_DIAG_KV_COLON_RE` accepts an optional matching quote around the key: `(?P<q>["']?)(?P<key>[A-Za-z_][A-Za-z0-9_.-]*)(?P=q)`. `_replace_kv` re-emits the quote, so `{'password': 's3cr3t'}` becomes `{'password': [REDACTED]}` and `{"api_key": "abc123"}` becomes `{"api_key": [REDACTED]}`.
    3. `_DIAG_VAL_SUBPATTERN` matches backslash-escaped quotes inside quoted values with disjoint alternatives: `"(?:[^"\\]|\\.)*"` and `'(?:[^'\\]|\\.)*'`. `password='a\'b c' rest` becomes `password=[REDACTED] rest` (today `b c'` leaks). Do not use possessive quantifiers or atomic groups: they need Python 3.11, and the package supports Python 3.8 (`pyproject.toml` `requires-python = ">=3.8"`).
    4. `_DIAG_URI_USERPASS_RE` and `_DIAG_URI_TOKEN_RE` each gain the leading lookbehind `(?<![a-zA-Z0-9+.-])`, so a scan starts only at the beginning of a scheme run. Today both take quadratic time on a long run of scheme characters without `://`: a review probe measured `format_safe_error_detail` at 6.9 seconds for 20,000 characters and 27 seconds for 40,000, and `redact_env_vars` at 3.5 seconds for one 20,000-character variable. With the lookbehind the same inputs took 0.02 seconds or less, and `tests/test_redaction.py`, `tests/test_bundle_redact.py`, and `tests/test_bundle_share_safety.py` passed (147 tests). Add only the lookbehind and keep the rest of each pattern as it is at execution time, because sibling plan `gjtlc8` E-01 changes the password part of the same patterns for `scheme://user:@host`.
    5. Tests call `format_safe_error_detail` and `redact_argv` and assert on the returned strings for each case above, and assert that `format_safe_error_detail(ValueError("{'" + "a" * 40000))` and `redact_env_vars({"BIG": "a" * 40000}, None)` each return in under 1 second.
  - Execution state: pending

- [ ] E-06 Bound the bytes read while hashing the entry-point script and argv input files in `src/pubrun/capture/invocation.py` (`get_invocation`), and add regression tests to `tests/test_invocation.py`.
  - Depends on: none
  - Expected outcome:
    1. The script SHA-256 loop reads at most `_max_hash_size + 1` bytes. If it reads more than `_max_hash_size` bytes (the file grew after `stat`), it records `sha256_skipped = "file exceeds 1MB"` and no `sha256`, the same output as an oversized script today.
    2. When `max_md5_bytes > 0`, the `compute_md5` loop reads at most `max_md5_bytes + 1` bytes. If it reads more than `max_md5_bytes`, it records `md5_skipped = "file exceeds <max_md5_bytes> bytes"` and no `md5`. When `max_md5_bytes == 0` the loop stays uncapped, as `docs/configuration.md:202` documents.
    3. Tests monkeypatch `builtins.open` inside `pubrun.capture.invocation` to return a reader that yields more bytes than the file's `stat` size (a growing file), and assert the `sha256_skipped` and `md5_skipped` values and that the reader was not read past the cap plus one chunk. The existing tests `test_script_over_limit_skips_sha256` and `test_compute_md5_max_md5_bytes_cap_and_zero_uncapped` keep passing.
  - Execution state: pending

### Task group 2: File provenance and directory fingerprinting

- [ ] E-07 Make `hash_file_checked` and `sample_hash_file_checked` in `src/pubrun/capture/file_io.py` safe against NUL-byte paths and FIFO swaps, and add regression tests to `tests/test_file_io_provenance.py`.
  - Depends on: none
  - Expected outcome:
    1. In both functions, the `os.lstat` and `os.stat` calls also catch `ValueError` (embedded NUL byte) and return `hash_status = "failed"` with `hash_status_detail` naming the exception type, instead of raising. Callers such as `src/pubrun/report/reproducibility.py:4456` then receive a result dictionary.
    2. On platforms that define `os.O_NONBLOCK`, both functions open with `builtins.open(path, "rb", opener=_nonblocking_opener)`, where `_nonblocking_opener(p, flags)` returns `os.open(p, flags | os.O_NONBLOCK)`. Read the flag with `getattr(os, "O_NONBLOCK", 0)` so `mypy --platform win32` passes; when it is `0`, call `builtins.open(path, "rb")` as today. The existing post-open `fstat` check (`start_id.is_regular_file()`) then rejects a FIFO swapped in after the `stat` check without blocking. Keep the call through `builtins.open`: tests in `tests/test_file_registration.py` and `tests/test_file_io_provenance.py` patch `builtins.open` and forward `*args, **kwargs`, and switching to `os.open` plus `os.fdopen` would bypass them. That breakage is why orchestrator `skc8er` deferred `MEM-11`; a review probe showed the `opener` form opens a FIFO in 0.0001 seconds and reads a regular file normally.
    3. Tests assert that `hash_file_checked("a\x00b")` and `sample_hash_file_checked("a\x00b")` return `hash_status == "failed"`, and that hashing a path replaced by a FIFO between the `stat` check and the open returns `hash_status == "unavailable"` within 5 seconds (simulate the swap by monkeypatching `os.stat` in `pubrun.capture.file_io` to report a regular file; skip on platforms without `os.mkfifo` and report the skip).
  - Execution state: pending

- [ ] E-02 Reject NUL-byte registration paths and record failed output closes in `src/pubrun/capture/file_io.py` and `src/pubrun/core.py`, and add regression tests to `tests/test_file_io_provenance.py`.
  - Depends on: none
  - Expected outcome:
    1. `_validate_registration_args` in `file_io.py` and `_validate_file_registration_args` in `core.py` raise `ValueError("path must not contain a NUL byte")` when the decoded path contains `"\x00"`. `pubrun.register_input("a\x00b")` then raises `ValueError` with or without an active run, as `docs/api.md:465-466` documents for invalid arguments. Today it logs `failed to register file provenance` and returns `None` with a run, and returns `None` without one.
    2. `ProvenanceFileProxy.close()` records the first exception raised by `self._file_obj.flush()` or `self._file_obj.close()` when the role is `"output"` or `"input_output"`. When one was raised, `_register_provenance` sets `hash_status = "failed"`, `hash_status_detail = "output flush or close failed: " + format_safe_error_detail(exc)`, `digest = None`, `sha256 = None`, `evidence_source = "observed"`, and `evidence_strength = "unavailable"`, and the budget tracker records outcome `"failed"`. A `close()` exception still propagates to the caller after registration, as today. Input-role closes keep today's behavior. A review probe showed that today a write whose `flush()` and `close()` both raise `OSError(28)` is recorded as `hash_status = "completed"`, `evidence_strength = "verified_content"`, with the digest of an empty file.
    3. In the `verify_digest=True` directory branch of `_inspect_local_target` (the `record["evidence_strength"] = "sampled_content"` assignment near line 2296), copy `res["evidence_strength"]` instead, so a directory verified with no content sampled reports what E-03 computes.
    4. Tests: `register_input("a\x00b")` raises `ValueError` inside and outside a run; a `ProvenanceFileProxy` wrapping a file object whose `flush()` and `close()` raise `OSError(28, "No space left on device")` re-raises the `close()` error, and the manifest output record has `hash_status == "failed"`, `evidence_strength == "unavailable"`, `digest is None`, and `data_files.hashing_summary.files_failed == 1`.
  - Execution state: pending

- [ ] E-03 Harden `fingerprint_directory` and `_walk_directory_bounded` in `src/pubrun/capture/dir_fingerprint.py`, and add regression tests to `tests/test_dir_fingerprint.py`.
  - Depends on: none
  - Expected outcome:
    1. `fingerprint_directory` catches `TypeError` and `ValueError` from `os.fspath` and from the initial `os.lstat` and `os.stat`, and returns `hash_status = "failed"` with the exception type in `hash_status_detail`. `fingerprint_directory(None)` and `fingerprint_directory("a\x00b")` then return a result instead of raising.
    2. Before `os.scandir` on a queued subdirectory (every entry except the root), `_walk_directory_bounded` calls `os.lstat` and requires `stat.S_ISDIR` and not `stat.S_ISLNK`. If the entry is no longer a real directory, the walk stops and `fingerprint_directory` returns `hash_status = "file_changed"`, `evidence_strength = "changed_unverified"`, `change_detected = True`, and a detail naming the relative path, the same shape as the existing size-change result. Sibling plan `15v5mh` E-03 replaces the `list(it)` materialization in the same loop; keep both changes. A window remains between this `lstat` and `os.scandir` (see Deferred).
    3. When `sample_hash_file_checked` returns `is_symlink is True` for a walked regular file, `fingerprint_directory` returns the same `file_changed` result. A review probe showed that `sample_hash_file_checked` on a symlink to a file outside the directory returns `hash_status = "sampled"` with `is_symlink = True`, so today a swapped entry is hashed through the link.
    4. The final result reports `evidence_strength = "metadata_only"` when the walk found at least one regular file and `content_sampled_files == 0` (for example `dir_max_content_files = 0`, or `dir_max_hash_bytes` smaller than the first planned sample). `hash_status` stays `"sampled"` and the digest is unchanged. A directory with no regular files keeps `"sampled_content"`. A review probe showed both cases report `"sampled_content"` today.
    5. Tests assert each case: `None` and NUL paths return `"failed"`; a subdirectory replaced by a symlink after the walk queues it (monkeypatch `os.lstat` in `pubrun.capture.dir_fingerprint` to report a symlink for that path) returns `"file_changed"`; a sampled entry reported as a symlink returns `"file_changed"`; `max_content_files = 0` reports `"metadata_only"`; the existing structure-only assertions in `test_spaces_tabs_structure_only_and_from_bounds_round_trip` keep passing.
  - Execution state: pending

### Task group 3: Environment mode, documentation, and validation

- [ ] E-04 Make `get_environment` in `src/pubrun/capture/environment.py` fail closed on an unrecognized mode or a malformed section, and add regression tests to `tests/test_config_capture_modes.py`.
  - Depends on: none
  - Expected outcome:
    1. When `config`, `config["capture"]`, or `config["capture"]["environment"]` is present but not a `dict`, return `{"capture_state": {"status": "failed", "detail": "[capture.environment] is not a table; no variables captured"}}` without reading `os.environ`. An absent section is treated as an empty `dict`.
    2. A missing or `None` `mode` means `"filtered"`, the documented default (`docs/configuration.md` `[capture.environment]` table, `src/pubrun/resources/default.toml:215`). Today a missing key means `"full"`; both capture all variables, and only the recorded `mode` label changes.
    3. A string `mode` is compared after `.strip().lower()`, so `"OFF"` suppresses capture and `" Filtered "` behaves as `"filtered"`. The recorded `mode` is the normalized value, which stays inside the schema enum (`schemas/manifest.schema.json:1433-1438`).
    4. Any other value, including `"allow-list"`, `"bogus"`, and `5`, returns `{"capture_state": {"status": "failed", "detail": "unrecognized [capture.environment].mode; expected off, allowlist, filtered, or full; no variables captured"}}` without a `mode` key and without reading `os.environ`, and logs one warning through `logging.getLogger("pubrun")` naming the value (the module has no logger today; add it with a function-local `import logging`). The detail does not echo the value. Status `failed` makes `Run` list `environment` in the top-level `capture_state.detail` (`src/pubrun/tracker.py:2445-2470`), so the user sees the misconfiguration.
    5. `"off"`, `depth = "off"`, `"allowlist"`, `"filtered"`, and `"full"` behave as today.
    6. Tests replace `pubrun.capture.environment.os` with an object whose `environ` property raises, as `tests/test_config_capture_modes.py:370-376` already does, and assert for each unrecognized value and each malformed section that the result has `status == "failed"` and no `variables`. Further tests assert `"OFF"` gives `status == "suppressed"`, `{"capture": {"environment": {}}}` gives `mode == "filtered"`, and `None` gives `mode == "filtered"`.
  - Execution state: pending

- [ ] E-08 Update the documented contracts in `docs/configuration.md`, `docs/api.md`, and `docs/manifest.md`.
  - Depends on: E-02, E-03, E-04
  - Expected outcome:
    1. `docs/configuration.md` `[capture.environment]` `mode` row: values are case-insensitive; a missing value means `"filtered"`; any other value, or a non-table section, captures no variables and records `capture_state.status = "failed"`.
    2. `docs/configuration.md` `dir_max_content_files` row (line 279): with `0`, the record reports `evidence_strength = "metadata_only"`.
    3. `docs/api.md` directory paragraph (lines 480-482): `evidence_strength` is `"sampled_content"` when file content was sampled and `"metadata_only"` when the directory has regular files but none was sampled; a directory whose entry changed into a symlink during fingerprinting records `hash_status = "file_changed"`.
    4. `docs/api.md` `pubrun.open()` section: when flushing or closing an output fails, the record has `hash_status = "failed"` and `evidence_strength = "unavailable"`, and the error still reaches the caller.
    5. `docs/manifest.md` directory fingerprint summary, `content_sampled_files` row (line 553): `0` with a nonzero `file_count` means the digest covers structure only and the record reports `evidence_strength = "metadata_only"`.
  - Execution state: pending

- [ ] E-05 Run the targeted test suites and the three `mypy` platform checks.
  - Depends on: E-01, E-02, E-03, E-04, E-06, E-07, E-08
  - Expected outcome: `python -m pytest tests/test_redaction.py tests/test_invocation.py tests/test_file_io_provenance.py tests/test_file_registration.py tests/test_sample_hash.py tests/test_sample_hash_and_dir_consumers.py tests/test_dir_fingerprint.py tests/test_env_capture.py tests/test_capture_engines.py tests/test_config_capture_modes.py tests/test_bundle_redact.py tests/test_bundle_share_safety.py tests/test_explicit_api.py` exits `0` (505 tests were collected before this plan), and `mypy`, `mypy --platform win32`, and `mypy --platform darwin` each exit `0`.
  - Execution state: pending

## Project conventions discovered (Step 0)

- `src/pubrun/capture/file_io.py` and `src/pubrun/capture/dir_fingerprint.py` are lazily loaded, Python 3.8+ standard-library-only modules that must never load on `import pubrun`.
- `src/pubrun/capture/redaction.py` must keep its regexes linear-time and must never leak secrets into `capture_state.detail` or `invocation.inline_code`. Possessive quantifiers and atomic groups are unavailable before Python 3.11.
- `.github/workflows/ci.yml:257-262` runs `mypy`, `mypy --platform win32`, and `mypy --platform darwin`; platform-only `os` attributes are read with `getattr`.
- Tests verify observable runtime outputs and side effects; no code-pinning tests. Several suites patch `builtins.open` and forward `*args, **kwargs`.

## Findings

| ID | Severity | Remediation Risk | Persona | Finding |
|---|---|---|---|---|
| EC-03 | High | Low (security) | Security / QA Engineer | `src/pubrun/capture/subprocesses.py` (`SubprocessSpy._safe_shlex_split`) and `src/pubrun/capture/redaction.py` (`redact_argv`) convert `bytes` arguments with `str()`, so `b"--password"` becomes `"b'--password'"` and no flag or `KEY=VALUE` heuristic matches (reproduced in review). The `subprocesses.py` part is owned by `gjtlc8` E-01; this plan fixes `redact_argv` (E-01). |
| EC-11 | High | Low-Medium (security) | Security / QA Engineer | `src/pubrun/capture/redaction.py` (`_DIAG_KV_COLON_RE`, `_DIAG_VAL_SUBPATTERN`): quoted keys in embedded Python dictionaries or JSON (`{'password': 's3cr3t'}`) and backslash-escaped quotes bypass `format_safe_error_detail()` (reproduced in review). The `_extract_inline_code` part is owned by `gjtlc8` E-01. Review also found that `_DIAG_URI_USERPASS_RE` and `_DIAG_URI_TOKEN_RE` take quadratic time on long scheme-character runs (27 seconds for 40,000 characters). |
| EC-04 | High | Low (functionality) | QA / Software Engineer | `src/pubrun/capture/file_io.py` (`ProvenanceFileProxy.close`, `_register_provenance`): when an output `flush()` or `close()` raises `OSError` (such as `ENOSPC`, `EDQUOT`, or `EIO` on NFS), the record still says `hash_status = "completed"` and `evidence_strength = "verified_content"` (reproduced in review). The `os.chdir()` path-anchoring part is owned by `ohej4n` E-01. The claimed crash on `bytes` paths occurs only when `ProvenanceFileProxy` is constructed directly; the public `pubrun.open()` decodes `bytes` first (`pubrun.core.open`, the `path_val = os.fsdecode(path_val)` line before `ProvenanceFileProxy(`). |
| EC-12 | Medium | Low-Medium (functionality) | Security / QA Engineer | `src/pubrun/capture/file_io.py` (`hash_file_checked`, `sample_hash_file_checked`) and `src/pubrun/capture/dir_fingerprint.py` (`fingerprint_directory`) raise an uncaught `ValueError` on a path containing `\x00` (reproduced in review); registration logs a warning and returns `None` instead of raising the documented `ValueError`. `builtins.open(path, "rb")` without `O_NONBLOCK` blocks if a FIFO replaces the file after the `stat` check. |
| EC-13 | Medium | Low-Medium (functionality) | Security / QA Engineer | `src/pubrun/capture/dir_fingerprint.py` (`_walk_directory_bounded`, `fingerprint_directory`): a queued subdirectory or a walked file replaced by a symlink is followed by `os.scandir` or `sample_hash_file_checked` (the latter reproduced in review), and `evidence_strength = "sampled_content"` is reported when `content_sampled_files == 0` (reproduced in review). |
| EC-14 | Medium | Low (security) | Security / QA Engineer | `src/pubrun/capture/environment.py` (`get_environment`): an unrecognized `[capture.environment].mode` (for example `"allow-list"`, `"OFF"`, `5`) captures every environment variable (reproduced in review), and a non-dict section raises `AttributeError`. Valid values are `"off"`, `"allowlist"`, `"filtered"` (the default), and `"full"`. |
| EC-18 | Medium | Low (functionality) | QA Engineer | `src/pubrun/capture/invocation.py` (`get_invocation`): the script SHA-256 loop and the `compute_md5` loop check `st_size` once and then read to end of file, so a file that grows after `stat` is read without a bound. |
| EC-19 | Low | Low (functionality) | QA Engineer | `src/pubrun/capture/file_io.py` (`_inspect_local_target`, `hash_file_checked`): a `verify_digest=True` mismatch increments `budget.files_hashed` instead of `budget.files_failed`. Owned by `ohej4n` E-01. |

## Proposed changes (ordered, validatable)

1. **`src/pubrun/capture/redaction.py` (E-01):** decode `bytes` in `redact_argv`; accept quoted keys in `_DIAG_KV_COLON_RE`; match escaped quotes in `_DIAG_VAL_SUBPATTERN` with disjoint alternatives; add a leading lookbehind to both `_DIAG_URI_*` patterns.
2. **`src/pubrun/capture/invocation.py` (E-06):** cap the bytes read by the script SHA-256 and `compute_md5` loops at the documented limits plus one byte.
3. **`src/pubrun/capture/file_io.py` hashing helpers (E-07):** catch `ValueError` on `lstat`/`stat`; open through `builtins.open` with an `O_NONBLOCK` opener where the flag exists.
4. **`src/pubrun/capture/file_io.py` and `src/pubrun/core.py` registration and close (E-02):** reject NUL-byte paths in both validators; record failed output flush or close as `failed`; copy the directory evidence strength in the `verify_digest` branch.
5. **`src/pubrun/capture/dir_fingerprint.py` (E-03):** catch `TypeError`/`ValueError` on the root path; re-check queued subdirectories with `lstat`; reject sampled entries reported as symlinks; report `metadata_only` when no file content was sampled.
6. **`src/pubrun/capture/environment.py` (E-04):** guard non-dict sections, normalize the mode, accept `off`/`allowlist`/`filtered`/`full`, and fail closed with `status = "failed"` otherwise.
7. **Documentation (E-08):** update `docs/configuration.md`, `docs/api.md`, and `docs/manifest.md`.
8. **Validation (E-05):** run the thirteen suites and three `mypy` platforms.

## Deferred / out of scope (with reason)

- **`bytes` arguments and `cwd` in `SubprocessSpy._safe_shlex_split` (`EC-03`, `subprocesses.py` part):** not fixed here. Sibling plan `gjtlc8` E-01 (`BUG-20`) decodes them with `os.fsdecode`. E-01 here only hardens `redact_argv`.
  - Carrier: gjtlc8
- **Value-heuristic redaction in `_extract_inline_code` (`EC-11`, `invocation.py` part):** not fixed here. Sibling plan `gjtlc8` E-01 (`BUG-21`) applies `_redact_value_string_heuristics` to `python -c` code.
  - Carrier: gjtlc8
- **`ProvenanceFileProxy` path anchoring across `os.chdir()` (`EC-04` part):** not fixed here, so two plans do not add the same `self._abs_path` field differently. Sibling plan `ohej4n` E-01 (`BUG-09`) captures the absolute path at open time and uses it at close.
  - Carrier: ohej4n
- **`verify_digest=True` mismatch counted as `files_hashed` (`EC-19`):** not fixed here. Sibling plan `ohej4n` E-01 (`BUG-13`) adds `record_budget_outcome` to `hash_file_checked` and records `files_failed`.
  - Carrier: ohej4n
- **`bytes` path passed directly to the `ProvenanceFileProxy` constructor (`EC-04` part):**
  - Carrier-Declined: not reachable through the public API. `pubrun.open()` decodes `bytes` before constructing the proxy (`pubrun.core.open`, the `path_val = os.fsdecode(path_val)` line), and `pubrun/__init__.py` does not export `ProvenanceFileProxy`.
- **Remaining window between the E-03 `lstat` re-check and `os.scandir`:**
  - Carrier-Declined: closing it needs a file-descriptor-relative walk (`os.open(..., O_DIRECTORY | O_NOFOLLOW)` plus `os.scandir(fd)`), which is POSIX-only and changes how `_WalkEntry.abs_path` is built. Its Remediation Risk is Medium-High for an attack that needs a local writer racing the walk; the `lstat` re-check and the sampled-entry symlink check narrow it to the time between two system calls.
- **`CHANGELOG.md` is not edited here.**
  - Carrier-Declined: the release-notes workflow drafts changelog entries from the executed changes at release time, as sibling plan `hs7ist` also records.

## Scope check

- Over-scope: none. Each E-item traces to one finding row (EC-03 and EC-11 to E-01, EC-18 to E-06, EC-12 to E-07 and E-02, EC-04 to E-02, EC-13 to E-03, EC-14 to E-04) or to the documentation they change (E-08).
- Under-scope: none after review. Review added `src/pubrun/core.py` (the public NUL check in E-02), the three documents (E-08), the domain test files, and the quadratic-regex fix (E-01 item 4). Review removed `src/pubrun/capture/subprocesses.py` and `tests/test_capture_engine_bugs.py`, whose work moved to `gjtlc8` and `ohej4n`.

## Required tests / validation

1. Add the regression tests named in each E-item to its test file: E-01 to `tests/test_redaction.py`, E-06 to `tests/test_invocation.py`, E-02 and E-07 to `tests/test_file_io_provenance.py`, E-03 to `tests/test_dir_fingerprint.py`, and E-04 to `tests/test_config_capture_modes.py`. Every test calls the code and asserts returned values, manifest fields, log text, or elapsed-time bounds.
2. Run the `python -m pytest` command in E-05.
3. Run `mypy`, `mypy --platform win32`, and `mypy --platform darwin`.
4. Report every skipped test, for example the FIFO test on Windows, as skipped, not as passed.
5. Matrix validation: E-07 is platform-dependent (`O_NONBLOCK`, `os.mkfifo`) and E-04 changes a manifest section shape. The executor does not push. After a human pushes the Set, the CI matrix must pass before the Set is complete. Child `386ej4` owns whole-Set verification.

## Spec / documentation sync

E-08 changes three user-facing documents:

- `docs/configuration.md`: the `[capture.environment]` `mode` row and the `dir_max_content_files` row.
- `docs/api.md`: the directory dataset paragraph and the `pubrun.open()` hashing section.
- `docs/manifest.md`: the `content_sampled_files` row of the directory fingerprint summary.

The `environment.mode` enum in `docs/manifest.md:288` and `schemas/manifest.schema.json:1433-1438` does not change, because E-04 omits `mode` on failure and records only normalized valid values. No `.spec.md` file is amended.

## Open questions

None.

## Validation and cross-check (verify before reporting done)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands `pass`.

- [ ] V-01 validates E-01
  - Required evidence: pasted `git diff src/pubrun/capture/redaction.py`, and pasted `pytest` output for the new E-01 tests with test names showing each case: (1) `bytes` argv redacted; (2) quoted Python-dictionary and JSON keys redacted; (3) escaped-quote values fully redacted; (4) the 40,000-character `format_safe_error_detail` and `redact_env_vars` inputs each return in under 1 second.
  - Observed evidence:
  - Result: pending

- [ ] V-02 validates E-02
  - Required evidence: pasted `git diff src/pubrun/capture/file_io.py src/pubrun/core.py` limited to the E-02 hunks, and pasted `pytest` output for the E-02 tests showing: `register_input("a\x00b")` raises `ValueError` with and without a run; the failing-flush proxy re-raises its `close()` error and its record has `hash_status == "failed"`, `evidence_strength == "unavailable"`, `digest is None`, and `files_failed == 1`.
  - Observed evidence:
  - Result: pending

- [ ] V-03 validates E-03
  - Required evidence: pasted `git diff src/pubrun/capture/dir_fingerprint.py`, and pasted `pytest` output for the E-03 tests showing: `None` and NUL paths return `"failed"`; a queued subdirectory reported as a symlink returns `"file_changed"`; a sampled entry reported as a symlink returns `"file_changed"`; `max_content_files = 0` reports `"metadata_only"`. Also paste the passing result line for `test_spaces_tabs_structure_only_and_from_bounds_round_trip`.
  - Observed evidence:
  - Result: pending

- [ ] V-04 validates E-04
  - Required evidence: pasted `git diff src/pubrun/capture/environment.py`, and pasted `pytest` output for the E-04 tests showing: each unrecognized value and each malformed section returns `status == "failed"` without reading `os.environ`; `"OFF"` returns `"suppressed"`; a missing or `None` mode returns `mode == "filtered"`. Also paste the passing result lines for the existing `get_environment` tests in `tests/test_config_capture_modes.py` and `tests/test_capture_engines.py`.
  - Observed evidence:
  - Result: pending

- [ ] V-05 validates E-05
  - Required evidence: pasted final summary line of the `python -m pytest` command in E-05 with exit code `0` and the passed and skipped counts, plus the skip list; and the pasted final line of each of `mypy`, `mypy --platform win32`, and `mypy --platform darwin` with exit code `0`.
  - Observed evidence:
  - Result: pending

- [ ] V-06 validates E-06
  - Required evidence: pasted `git diff src/pubrun/capture/invocation.py`, and pasted `pytest` output for the E-06 tests showing the growing-file reader produces `sha256_skipped == "file exceeds 1MB"` and `md5_skipped`, with the bytes read at most the cap plus one chunk. Also paste the passing result lines for `test_script_over_limit_skips_sha256` and `test_compute_md5_max_md5_bytes_cap_and_zero_uncapped`.
  - Observed evidence:
  - Result: pending

- [ ] V-07 validates E-07
  - Required evidence: pasted `git diff src/pubrun/capture/file_io.py` limited to the E-07 hunks, and pasted `pytest` output for the E-07 tests showing both helpers return `"failed"` for a NUL path and the FIFO-swap test returns `"unavailable"` within 5 seconds, or its skip line on a platform without `os.mkfifo`.
  - Observed evidence:
  - Result: pending

- [ ] V-08 validates E-08
  - Required evidence: pasted `git diff docs/configuration.md docs/api.md docs/manifest.md` showing the five changes listed in E-08. Also paste the command `git diff docs/configuration.md docs/api.md docs/manifest.md | grep -n "^+.*[–—]"` with its empty output, showing that no added line contains an em or en dash.
  - Observed evidence:
  - Result: pending

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

Execution contract (applies once a human approves):

1. **Open questions gate:** all open questions are resolved (zero open questions). This plan has no prerequisite plans.
2. **Scope fence:** the declared scope is the fourteen paths in `- Scope-Paths:`. If another path must be edited to complete the task correctly, make the edit and justify it with `--scope-reason` at finalization. Acknowledge any declared but unmodified path with `--scope-ack`. Stop only for a genuinely unsafe condition, such as an unresolvable concurrent-edit conflict.
3. **Honesty rule:** paste the actual command output in every `V-*` `Observed evidence:` field. Never claim that tests or type checks passed without running them. Report tests skipped on a platform as skipped.
4. **Path-scoped commits:** commit only this plan's changed files with `aw commit piuxhc -- <paths>`. Never use `git add -A`, never commit unrelated files, and never push.
5. **Lifecycle transition:** after every `E-*` item is `performed`, every `V-*` item is `pass`, and `aw ipd lint --phase pre-transition` passes: in a managed lane, report the completed work and evidence so the runner finalizes the transition; in a direct execution outside a managed lane, run `aw ipd finalize piuxhc`.
