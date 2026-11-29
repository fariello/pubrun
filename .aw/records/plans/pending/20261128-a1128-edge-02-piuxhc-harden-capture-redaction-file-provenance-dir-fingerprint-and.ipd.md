# IPD: Harden capture redaction file provenance dir fingerprint and env edge cases

- Date: 2026-11-28
- Kind: child
- Concern: edge-cases
- Scope: whole project (pubrun)
- Scope-Paths: src/pubrun/capture/redaction.py, src/pubrun/capture/subprocesses.py, src/pubrun/capture/invocation.py, src/pubrun/capture/file_io.py, src/pubrun/capture/dir_fingerprint.py, src/pubrun/capture/environment.py, tests/test_capture_engine_bugs.py, tests/test_dir_fingerprint.py
- Item-Dependencies: none
- Status: to-review
- Work-Kind: bug
- Priority: high
- Set: a1128-edge
- Order: 2
- Highest E allocated: 05
- Author: Antigravity
- Id: piuxhc

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md`, including requirement 12 (diagrams).

## Workflow history

- 2026-11-28 /assess edge-cases (Antigravity): assessed; proposed 5 changes covering capture redaction, file provenance, directory fingerprinting, and environment mode fail-closed guards.

## Goal

Close secret-redaction bypasses on `bytes` argv, embedded diagnostic dicts/JSON, and inline `-c` snippets; fix `ProvenanceFileProxy` path resolution across `os.chdir()`, `bytes` paths, and failed output closes; eliminate NUL-byte crashes and symlink/FIFO TOCTOU holes in file and directory provenance; and make unknown `[capture.environment].mode` fail closed.

```mermaid
flowchart TD
    OPEN[ProvenanceFileProxy.__init__] --> NORM[Decode bytes and capture open-time abspath]
    NORM --> WRITE[Read or write stream]
    WRITE --> CLOSE[close: flush and file_obj.close]
    CLOSE --> ERR{flush or close raised OSError?}
    ERR -->|Yes| FAIL[Record hash_status=failed, evidence_strength=unavailable]
    ERR -->|No| OK[Record verified or sampled provenance]
```

## Detailed Implementation Checklist (TODO)

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: each `E-*` item covers one focused change and its matching `V-*` item verifies concrete pasted evidence. Accepted execution states: blocked, failed, pending, performed; terminal gate demands `performed`.

### Task group 1: Capture-time secret redaction and bounded invocation hashing

- [ ] E-01 Harden `bytes` argv decoding, quoted-key diagnostic redaction, inline `-c` heuristic redaction, and bounded invocation reads in `src/pubrun/capture/redaction.py`, `src/pubrun/capture/subprocesses.py`, and `src/pubrun/capture/invocation.py`.
  - Depends on: none
  - Expected outcome: `SubprocessSpy._safe_shlex_split` and `redact_argv` decode `bytes` tokens via `os.fsdecode` before matching flags/`KEY=VALUE`; `_DIAG_KV_COLON_RE` and `_DIAG_VAL_SUBPATTERN` redact optionally quoted keys (`'password'`, `"password"`) and backslash-escaped quotes in linear time; `_extract_inline_code` applies `_redact_value_string_heuristics`; and `get_invocation` bounds cumulative bytes read for both script SHA-256 and `compute_md5` loops so `/proc` or growing files cannot bypass caps.
  - Execution state: pending

### Task group 2: File provenance and directory fingerprinting boundaries

- [ ] E-02 Harden `ProvenanceFileProxy`, NUL/FIFO handling, and `verify_digest` budget accounting in `src/pubrun/capture/file_io.py`.
  - Depends on: none
  - Expected outcome: `ProvenanceFileProxy.__init__` decodes `bytes` paths via `os.fsdecode(os.fspath(path))` and snapshots the normalized open-time absolute path so `os.chdir()` before `close()` cannot corrupt provenance; `ProvenanceFileProxy.close()` records `hash_status="failed"` and `evidence_strength="unavailable"` (`digest=None`) when output `flush()` or `close()` raises `OSError`; `_validate_registration_args` rejects embedded `\x00`; stat helpers catch `(OSError, ValueError, TypeError)`; POSIX file opens in `hash_file_checked`/`sample_hash_file_checked` use `O_RDONLY | O_NONBLOCK` plus `fstat` regular-file checks to prevent FIFO TOCTOU hangs; and `hash_file_checked` supports `record_budget_outcome` so `verify_digest=True` mismatches record a failed outcome rather than `files_hashed`.
  - Execution state: pending

- [ ] E-03 Harden `fingerprint_directory` and `_walk_directory_bounded` in `src/pubrun/capture/dir_fingerprint.py`.
  - Depends on: none
  - Expected outcome: `fingerprint_directory` rejects `\x00`/`None` paths cleanly as `"failed"`/`"unavailable"` without uncaught `ValueError`/`TypeError`; rejects entries where `sample_hash_file_checked` reports `is_symlink=True` as `file_changed` and verifies enqueued subdirectories are non-symlink directories before `os.scandir`; and reports `evidence_strength="metadata_only"` when regular files exist and `content_sampled_files == 0` (`max_content_files == 0` or `max_hash_bytes` smaller than the first sampled file).
  - Execution state: pending

### Task group 3: Fail-closed environment mode and regression tests

- [ ] E-04 Make `get_environment` fail closed on unrecognized `[capture.environment].mode` and non-dict config sections in `src/pubrun/capture/environment.py`.
  - Depends on: none
  - Expected outcome: Unknown or mistyped `mode` values (anything outside `{"off", "allowlist", "full"}`) do not fall through to full `os.environ` capture; non-dict `config.get("capture")` or `environment` sections degrade safely without `AttributeError`.
  - Execution state: pending

- [ ] E-05 Add behavior-based regression tests in `tests/test_capture_engine_bugs.py` and `tests/test_dir_fingerprint.py` and run targeted `pytest` and `mypy`.
  - Depends on: E-01, E-02, E-03, E-04
  - Expected outcome: Regression tests verify every redaction, file provenance, directory fingerprinting, and environment-mode fix, and pass alongside existing suites and `mypy`.
  - Execution state: pending

## Project conventions discovered (Step 0)

- `src/pubrun/capture/file_io.py` and `src/pubrun/capture/dir_fingerprint.py` are lazily loaded, Python 3.8+ standard-library-only modules that must never load on `import pubrun`.
- `src/pubrun/capture/redaction.py` enforces linear-time regexes and never leaks secrets into `capture_state.detail` or `invocation.inline_code`.
- Tests verify observable runtime outputs and side effects; no code-pinning tests.

## Findings

| ID | Severity | Remediation Risk | Persona | Finding |
|---|---|---|---|---|
| EC-03 | High | Low (security) | Security / QA Engineer | `src/pubrun/capture/subprocesses.py` (`SubprocessSpy._safe_shlex_split`) and `src/pubrun/capture/redaction.py` (`redact_argv`): `bytes` arguments become `"b'--password'"`, bypassing all flag and `KEY=VALUE` redaction heuristics and leaking plaintext secrets. |
| EC-11 | High | Low-Medium (security) | Security / QA Engineer | `src/pubrun/capture/redaction.py` (`_DIAG_KV_COLON_RE`, `_DIAG_VAL_SUBPATTERN`): quoted keys in embedded Python dicts/JSON (`{'password': 's3cr3t'}`) and backslash-escaped quotes bypass `format_safe_error_detail()`. `src/pubrun/capture/invocation.py` (`_extract_inline_code`): skips `_redact_value_string_heuristics()`, leaking URI credentials and API keys in `python -c` snippets. |
| EC-04 | High | Low (functionality) | QA / Software Engineer | `src/pubrun/capture/file_io.py` (`ProvenanceFileProxy.__init__`, `close`, `_register_provenance`): defers path resolution until `close()` (corrupted by `os.chdir()`), crashes on `bytes` paths (`Path(b"...")`), and records `hash_status="completed"` / `evidence_strength="verified_content"` when output `flush()` or `close()` raises `OSError` (such as NFS `ENOSPC`/`EDQUOT`/`EIO`). |
| EC-12 | Medium | Low-Medium (functionality) | Security / QA Engineer | `src/pubrun/capture/file_io.py` (`hash_file_checked`, `sample_hash_file_checked`, `_validate_registration_args`) and `src/pubrun/capture/dir_fingerprint.py` (`fingerprint_directory`): embedded `\x00` raises uncaught `ValueError`, and `builtins.open(path, "rb")` without `O_NONBLOCK` hangs on a TOCTOU FIFO swap. |
| EC-13 | Medium | Low-Medium (functionality) | Security / QA Engineer | `src/pubrun/capture/dir_fingerprint.py` (`_walk_directory_bounded`, `fingerprint_directory`): symlink-swap TOCTOU allows `sample_hash_file_checked` or `os.scandir` to follow symlinks outside the directory, and `evidence_strength="sampled_content"` is reported even when `content_sampled_files == 0`. |
| EC-14 | Medium | Low (security) | Security / QA Engineer | `src/pubrun/capture/environment.py` (`get_environment`): unrecognized `[capture.environment].mode` (e.g., `"allow-list"`, `"OFF"`, `None`) skips `"off"` and `"allowlist"` and fails wide open to full `os.environ` capture; non-dict nested config raises `AttributeError`. |
| EC-18 | Medium | Low (functionality) | QA Engineer | `src/pubrun/capture/invocation.py` (`get_invocation`): script SHA-256 and `compute_md5` read loops check `st_size` once before reading but do not bound cumulative bytes read, stalling on growing files or `/proc` pseudo-files reporting `st_size == 0`. |
| EC-19 | Low | Low (functionality) | QA Engineer | `src/pubrun/capture/file_io.py` (`_inspect_local_target`, `hash_file_checked`): `verify_digest=True` mismatch increments `budget.files_hashed` instead of `budget.files_failed`. |

## Proposed changes (ordered, validatable)

1. **`src/pubrun/capture/subprocesses.py`, `src/pubrun/capture/redaction.py`, `src/pubrun/capture/invocation.py`:** Decode `bytes` elements with `os.fsdecode` in `_safe_shlex_split` and `redact_argv`. Update `_DIAG_KV_COLON_RE` and `_DIAG_VAL_SUBPATTERN` to match optionally quoted keys and backslash-escaped quotes using possessive/non-backtracking linear patterns. Apply `_redact_value_string_heuristics` in `_extract_inline_code`. Track cumulative bytes read in `get_invocation` SHA-256 and `compute_md5` loops and abort when the cap is exceeded.
2. **`src/pubrun/capture/file_io.py`:** Decode `bytes` paths and store open-time normalized absolute path in `ProvenanceFileProxy.__init__`. Track `flush_error`/`close_error` in `ProvenanceFileProxy.close()` and force `hash_status="failed"`, `evidence_strength="unavailable"`, `digest=None` on output close/flush failure. Reject `\x00` in `_validate_registration_args`, catch `(OSError, ValueError, TypeError)` on stat calls, open regular files with POSIX `O_RDONLY | O_NONBLOCK` + `fstat` (with Windows fallback) in `hash_file_checked` and `sample_hash_file_checked`, and pass `record_budget_outcome=False` during `verify_digest=True` full-hash verification before recording the final outcome.
3. **`src/pubrun/capture/dir_fingerprint.py`:** Catch `(OSError, ValueError, TypeError)` on path decoding and `lstat`/`stat`. Before `os.scandir` on subdirectories, reject symlinks; during content sampling, reject `res.get("is_symlink") is True` as `file_changed`. Set `evidence_strength="metadata_only"` when regular files exist and `content_sampled_files == 0`.
4. **`src/pubrun/capture/environment.py`:** Guard `config.get("capture")` and `environment` with `isinstance(..., dict)` and validate `mode` against `{"off", "allowlist", "full"}`, failing closed to suppressed/empty on unrecognized values.
5. **`tests/test_capture_engine_bugs.py`, `tests/test_dir_fingerprint.py`:** Add regression tests covering every change above.

## Deferred / out of scope (with reason)

None.

## Scope check

- Over-scope: none.
- Under-scope: none for this subsystem.

## Required tests / validation

Run `python -m pytest tests/test_capture_engine_bugs.py tests/test_redaction.py tests/test_file_io_provenance.py tests/test_file_registration.py tests/test_sample_hash.py tests/test_dir_fingerprint.py tests/test_env_capture.py tests/test_invocation.py` and `mypy src/pubrun/capture/redaction.py src/pubrun/capture/subprocesses.py src/pubrun/capture/invocation.py src/pubrun/capture/file_io.py src/pubrun/capture/dir_fingerprint.py src/pubrun/capture/environment.py`.

## Spec / documentation sync

N/A: changes align implementation with existing redaction, file provenance, directory fingerprinting, and environment capture guarantees in `docs/architecture.md` and `docs/manifest.md`.

## Open questions

None.

## Validation and cross-check (verify before reporting done)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands `pass`.

- [ ] V-01 validates E-01
  - Required evidence: Pasted `git diff` for `redaction.py`, `subprocesses.py`, and `invocation.py`, plus pasted `pytest` output confirming `bytes` argv, quoted dict/JSON exception values, escaped quotes, `-c` URI/API-key snippets, and growing/pseudo-file read caps behave as specified.
  - Observed evidence:
  - Result: pending

- [ ] V-02 validates E-02
  - Required evidence: Pasted `git diff src/pubrun/capture/file_io.py` and pasted `pytest` output confirming `ProvenanceFileProxy` survives `os.chdir()` and `bytes` paths, marks output `flush()`/`close()` `OSError` as `failed`/`unavailable`, rejects `\x00`, avoids FIFO hangs, and records `files_failed` on `verify_digest` mismatch.
  - Observed evidence:
  - Result: pending

- [ ] V-03 validates E-03
  - Required evidence: Pasted `git diff src/pubrun/capture/dir_fingerprint.py` and pasted `pytest` output confirming `\x00`/`None` handling, symlink-swap rejection as `file_changed`, and `evidence_strength="metadata_only"` when regular files exist with `content_sampled_files == 0`.
  - Observed evidence:
  - Result: pending

- [ ] V-04 validates E-04
  - Required evidence: Pasted `git diff src/pubrun/capture/environment.py` and pasted `pytest` output confirming unrecognized `mode` values fail closed without capturing `os.environ`.
  - Observed evidence:
  - Result: pending

- [ ] V-05 validates E-05
  - Required evidence: Pasted `pytest` and `mypy` runner output across all targeted test suites and modules showing exit code 0.
  - Observed evidence:
  - Result: pending

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

Human approval is required before executing this plan. Do not execute until `Status: approved` is set by a human reviewer. Upon execution, commit only scoped paths via `aw commit`, run all validations, and move this plan to `.aw/records/plans/executed/` as the post-gate lifecycle transition.
