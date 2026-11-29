# IPD: Fix redaction, subprocess bytes, and bundle share-safety bugs

- Date: 2026-11-28
- Kind: child
- Concern: bugs
- Scope: whole project (pubrun)
- Scope-Paths: src/pubrun/capture/redaction.py, src/pubrun/capture/invocation.py, src/pubrun/capture/subprocesses.py, src/pubrun/bundle/redact.py, src/pubrun/bundle/share_safety.py, tests/test_redaction.py, tests/test_bundle_share_safety.py
- Item-Dependencies: none
- Status: to-review
- Work-Kind: bug
- Priority: high
- Set: a1128-bugs
- Order: 3
- Highest E allocated: 05
- Author: Antigravity
- Id: gjtlc8

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md`, including requirement 12 (diagrams).

## Workflow history

- 2026-11-28 /assess bugs (Antigravity): assessed; proposed 8 changes.

## Goal

Close eight verified redaction, subprocess-capture, and fail-closed bundle share-safety defects (`BUG-17` through `BUG-24`), including full PEM private key body leakage, case-sensitive bundle member bypasses, empty-password URI credential bypasses, and `bytes` subprocess argument leaks.

```mermaid
flowchart TD
    IN["Raw text, manifest, or archive member"] --> R1["Redact full PEM blocks before line split"]
    R1 --> R2["Scrub URI creds (incl. user:@host) and sk- keys"]
    R2 --> R3["Preserve clean dict keys and git.remote_url schema"]
    R3 --> G1["Share-safety gate (case-insensitive basename routing)"]
    G1 --> G2["Reject PEM BEGIN/END, URI creds, hashed env vars"]
    G2 -->|Clean| OK["share_safe = True"]
    G2 -->|Finding| FAIL["Fail closed (share_safe = False)"]
```

## Detailed Implementation Checklist (TODO)

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: write for a modest executor that cannot hold much in its head. Each E-item is one step (one concern, about one file, executable in one focused pass) and its V-item names each unit it covers with its own check; a plan stays at about 5 E-items and 8 work Scope-Paths, else split it into more child plans (guidance, `IPD-Z603`). Accepted execution states: blocked, failed, pending, performed; terminal gate demands 'performed'.

### Task group 1: Capture redaction, inline code, and subprocess `bytes` / config validation

- [ ] E-01 Fix `_OPENAI_KEY_RE` vs `_PREFIXED_KEY_VALUE_RE` ordering and empty-password URI credential regexes (`scheme://user:@host`) in `src/pubrun/capture/redaction.py`, apply value-heuristic redaction in `_extract_inline_code` (`src/pubrun/capture/invocation.py`), and decode `bytes` args/cwd plus validate `max_tracked_commands` in `src/pubrun/capture/subprocesses.py` (`BUG-19`, `BUG-20`, `BUG-21`), with regression tests in `tests/test_redaction.py`.
  - Depends on: none
  - Expected outcome: Hyphenated/underscored `sk-` keys redact completely; `https://token:@host` redacts cleanly; `python -c` inline snippets redact URI credentials and `sk-` keys; `bytes` subprocess `args`/`cwd` decode via `os.fsdecode` so `redact_argv` redacts secrets; and non-int or bool `max_tracked_commands` falls back safely without crashing host `Popen`/`os.system`.
  - Execution state: pending

### Task group 2: Multiline PEM private key redaction and key/schema preservation in `bundle/redact.py`

- [ ] E-02 Redact entire PEM private key blocks (header, Base64 body, and footer, plus truncated blocks) before line-splitting in `src/pubrun/bundle/redact.py` (`_scrub_string`, `_redact_multiline_diagnostic`), reserve clean keys in `_scrub_dict_key` / `_scrub_json_tree` to prevent overwrite on collision, and preserve schema-valid `{"representation": "redacted"}` for `git.remote_url` when custom `sensitive_keys_regex` matches `"remote_url"` (`BUG-17`, `BUG-23`, `BUG-24`), with regression tests in `tests/test_bundle_share_safety.py`.
  - Depends on: E-01
  - Expected outcome: Multiline RSA/EC/PKCS8/OpenSSH private keys lose their entire Base64 body and footer during bundle redaction; colliding scrubbed dict keys never overwrite existing clean keys; and `redact_manifest_for_bundle` + `check_manifest_share_safe` succeed cleanly when `sensitive_keys_regex` matches `"remote_url"`.
  - Execution state: pending

### Task group 3: Fail-closed share-safety gate fixes in `bundle/share_safety.py`

- [ ] E-03 Update `src/pubrun/bundle/share_safety.py` to detect orphaned PEM private key `END` markers / encrypted headers, compare archive member basenames case-insensitively in `check_bundle_members_share_safe`, catch empty-password URI credentials in `_has_unsafe_uri_credentials`, and reject `representation == "hashed"` on any environment variable in `_check_manifest_structural` (`BUG-17`, `BUG-18`, `BUG-19`, `BUG-22`), with regression tests in `tests/test_bundle_share_safety.py`.
  - Depends on: E-01
  - Expected outcome: `check_text_share_safe` rejects partial PEM footers and `https://token:@host`; `check_bundle_members_share_safe` routes `MANIFEST.JSON` and `CONFIG.RESOLVED.JSON` through `check_manifest_share_safe` and `check_config_share_safe`; and `check_manifest_share_safe` fails closed on `representation: "hashed"` for non-default env var names.
  - Execution state: pending

### Task group 4: End-to-end bundle export and verification regression tests

- [ ] E-04 Add end-to-end `export_bundle` / `verify_bundle` regression tests in `tests/test_bundle_share_safety.py` covering PEM keys in `stdout.log`, uppercase `MANIFEST.JSON` / `CONFIG.RESOLVED.JSON` in archives, empty-password URIs, hashed custom env vars, and custom `sensitive_keys_regex` matching `remote_url`.
  - Depends on: E-02, E-03
  - Expected outcome: End-to-end bundle export and verify tests prove that leaked PEM bodies cannot be exported and tampered uppercase/hashed archives fail closed on `verify_bundle`.
  - Execution state: pending

### Task group 5: Subsystem validation

- [ ] E-05 Run targeted `pytest` and `mypy` validation on all modified redaction, subprocess, invocation, and bundle files.
  - Depends on: E-01, E-02, E-03, E-04
  - Expected outcome: `python -m pytest tests/test_redaction.py tests/test_bundle_share_safety.py tests/test_bundle_redact.py tests/test_bundle_export.py tests/test_invocation.py tests/test_security_hardening.py` and `mypy` pass with zero errors.
  - Execution state: pending

## Project conventions discovered (Step 0)

- Bundle export follows a fail-closed share-safety invariant (`share_safety.py` must reject any unsafe content independently of `redact.py`).
- `bundle/redact.py` and `bundle/share_safety.py` reuse shared URI/redaction helpers from `pubrun.capture.redaction`.

## Findings

| ID | Severity | Remediation Risk (Axis) | Persona | Symbol & Summary |
|---|---|---|---|---|
| BUG-17 | Blocker | Low (Security) | Security / QA | `src/pubrun/bundle/redact.py` (`_scrub_string`, `_redact_multiline_diagnostic`) & `src/pubrun/bundle/share_safety.py` (`_PEM_PRIVATE_KEY_RE`): matches only the `-----BEGIN ... PRIVATE KEY-----` header line, leaking the entire Base64 key body and `END` footer unredacted while `check_text_share_safe` reports `safe=True`. |
| BUG-18 | High | Low (Security) | Security / QA | `src/pubrun/bundle/share_safety.py` (`check_bundle_members_share_safe`): lowercases `suffix` but compares `basename` case-sensitively, so `MANIFEST.JSON` and `CONFIG.RESOLVED.JSON` fall through to generic JSON scanning and bypass all structural manifest/config checks. |
| BUG-19 | High | Low (Security) | Security / QA | `src/pubrun/capture/redaction.py` (`_DIAG_URI_USERPASS_RE`, `_DIAG_URI_TOKEN_RE`), `bundle/redact.py`, `bundle/share_safety.py`: neither regex matches RFC 3986 empty-password Basic Auth URIs (`https://token:@host`), letting credentials pass both redaction and share-safety undetected. |
| BUG-20 | High | Low (Security) | Software Engineer | `src/pubrun/capture/subprocesses.py` (`_safe_shlex_split`, `_patched_popen_init`, `SubprocessSpy.install`): converts `bytes` args/cwd with `str()` into `"b'...'"` reprs that bypass `redact_argv` completely; and `SubprocessSpy.install` leaves `max_tracked_commands` unvalidated so non-int config values crash every host `subprocess.Popen` / `os.system` with `TypeError`. |
| BUG-21 | High | Low (Security) | Security / QA | `src/pubrun/capture/redaction.py` (`_redact_value_string_heuristics`) & `src/pubrun/capture/invocation.py` (`_extract_inline_code`): `_OPENAI_KEY_RE` runs before `_PREFIXED_KEY_VALUE_RE` leaking hyphenated/underscored `sk-` key suffixes; and `_extract_inline_code` checks only `is_secret_key`, leaking URI credentials and `sk-` keys from `python -c`. |
| BUG-22 | High | Low (Security) | Security / QA | `src/pubrun/bundle/share_safety.py` (`_check_manifest_structural`): fails to reject `representation: "hashed"` on environment variables outside default secret/identifying names, accepting crackable hashes that `bundle.redact` explicitly strips. |
| BUG-23 | High | Low (Functionality) | Data Integrity | `src/pubrun/bundle/redact.py` (`_scrub_dict_key`, `_scrub_json_tree`): when an unsafe key scrubs to a name matching a subsequent clean key (e.g. an absolute user-home path key followed by `"<redacted>"`), the clean key silently overwrites the scrubbed entry. |
| BUG-24 | Medium | Low (Functionality) | QA Engineer | `src/pubrun/bundle/redact.py` (`_scrub_json_tree`, `redact_manifest_for_bundle`): when custom `sensitive_keys_regex` matches `"remote_url"`, `_scrub_json_tree` replaces `git.remote_url` with `"[REDACTED]"` (a string) instead of `{"representation": "redacted"}`, failing `check_manifest_share_safe` (`unsafe_git_remote_url`). |

## Proposed changes (ordered, validatable)

1. **`src/pubrun/capture/redaction.py`, `src/pubrun/capture/invocation.py`, `src/pubrun/capture/subprocesses.py` (Remediation Risk: Low — Security/Functionality):** Run `_PREFIXED_KEY_VALUE_RE` before `_OPENAI_KEY_RE` (or unify with `(?<![A-Za-z0-9-])sk-[A-Za-z0-9_-]{20,}`). Update `_DIAG_URI_USERPASS_RE` / `_has_unsafe_uri_credentials` to match `scheme://user:@host` empty-password credentials while still exempting `<redacted>` / `[REDACTED]`. In `_extract_inline_code`, also run `_redact_value_string_heuristics(snippet, config)`. In `subprocesses.py`, decode `bytes`/`bytearray`/`os.PathLike` via `os.fsdecode` (splitting top-level `bytes` command strings the same as `str`) and validate `max_tracked_commands` as non-bool `int >= 0` (fallback `5000` with warning).
2. **`src/pubrun/bundle/redact.py` (Remediation Risk: Low — Security/Functionality):** Add full PEM private key block redaction (`-----BEGIN [A-Z0-9 ]*PRIVATE KEY-----[\s\S]*?-----END [A-Z0-9 ]*PRIVATE KEY-----` plus truncated trailing blocks) before line splitting in `_redact_multiline_diagnostic` and in `_scrub_string`. In `_scrub_json_tree`, pre-collect unmodified clean keys in `obj` as reserved so `_scrub_dict_key` disambiguates scrubbed keys without colliding with later clean keys. In `redact_manifest_for_bundle` step 6, if `_is_bundle_secret_key("remote_url", config)` is `True`, emit schema-valid `{"representation": "redacted"}`.
3. **`src/pubrun/bundle/share_safety.py` (Remediation Risk: Low — Security):** Flag `-----END [A-Z0-9 ]*PRIVATE KEY-----` and `Proc-Type: 4,ENCRYPTED` alongside `BEGIN` headers. Lowercase `basename` (`basename_lower = basename.lower()`) across all routing branches in `check_bundle_members_share_safe`. Match empty-password URI credentials in `_has_unsafe_uri_credentials`. In `_check_manifest_structural`, add an `else` branch rejecting any environment variable value with `representation == "hashed"` or non-None `hash`/`hash_value`.

## Deferred / out of scope (with reason)

None in this child IPD.

## Scope check

- Over-scope: none.
- Under-scope: none.

## Required tests / validation

- Regression tests in `tests/test_redaction.py` for hyphenated/underscored `sk-` keys, empty-password URIs, `python -c` inline credentials, `bytes` subprocess `args`/`cwd`, and invalid `max_tracked_commands`.
- Regression tests in `tests/test_bundle_share_safety.py` for multiline PEM private keys through `redact_text_for_bundle` and `export_bundle`, orphaned PEM `END` detection, uppercase `MANIFEST.JSON`/`CONFIG.RESOLVED.JSON`, empty-password URIs, non-default `representation: "hashed"` env vars, `_scrub_dict_key` collision preservation, and `git.remote_url` with custom `sensitive_keys_regex`.
- Run `python -m pytest tests/test_redaction.py tests/test_bundle_share_safety.py tests/test_bundle_redact.py tests/test_bundle_export.py tests/test_invocation.py tests/test_security_hardening.py` and `mypy`.

## Spec / documentation sync

N/A — enforces existing documented fail-closed share-safety and redaction invariants.

## Open questions

None.

## Validation and cross-check (verify before reporting done)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'. Runtime-demonstration reachability rule: for each `V-*` item demanding the software be observed acting (such as a run, a dispatch, or a transition)—as distinct from items demanding a diff, a file's content, or a test result, which are reachable by construction—name the code path that produces the observation or the sibling `E-*` that creates it, else the demand is UNDER-SCOPE.

- [ ] V-01 validates E-01
  - Required evidence: Paste `python -m pytest tests/test_redaction.py tests/test_invocation.py -v` output showing passing tests for `sk-` key suffixes, empty-password URIs, `python -c` inline credentials, `bytes` subprocess args/cwd, and invalid `max_tracked_commands`.
  - Observed evidence:
  - Result: pending

- [ ] V-02 validates E-02
  - Required evidence: Paste `python -m pytest tests/test_bundle_share_safety.py tests/test_bundle_redact.py -v` output showing passing tests for full PEM block redaction, dict key collision preservation, and `git.remote_url` under custom `sensitive_keys_regex`.
  - Observed evidence:
  - Result: pending

- [ ] V-03 validates E-03
  - Required evidence: Paste `python -m pytest tests/test_bundle_share_safety.py -v` output showing passing tests for PEM `END` rejection, uppercase `MANIFEST.JSON`/`CONFIG.RESOLVED.JSON` routing, empty-password URI rejection, and non-default `representation: "hashed"` rejection.
  - Observed evidence:
  - Result: pending

- [ ] V-04 validates E-04
  - Required evidence: Paste `python -m pytest tests/test_bundle_share_safety.py tests/test_bundle_export.py -v` output showing end-to-end `export_bundle`/`verify_bundle` tests passing.
  - Observed evidence:
  - Result: pending

- [ ] V-05 validates E-05
  - Required evidence: Paste full output of `python -m pytest tests/test_redaction.py tests/test_bundle_share_safety.py tests/test_bundle_redact.py tests/test_bundle_export.py tests/test_invocation.py tests/test_security_hardening.py` and `mypy` showing exit code 0.
  - Observed evidence:
  - Result: pending

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

Human approval (`- Status: approved`) is required before executing this plan. Commit only changed paths through `aw commit <plan> -- <paths>`, paste real runner output for every `V-*` item, and transition the plan to `.aw/records/plans/executed/` only after every `E-*` is `performed` and every `V-*` is `pass`.
