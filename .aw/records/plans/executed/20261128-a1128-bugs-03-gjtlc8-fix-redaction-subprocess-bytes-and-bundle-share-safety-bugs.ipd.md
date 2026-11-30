# IPD: Fix redaction, subprocess bytes, and bundle share-safety bugs

- Date: 2026-11-28
- Kind: child
- Concern: bugs
- Scope: whole project (pubrun)
- Scope-Paths: src/pubrun/capture/redaction.py, src/pubrun/capture/invocation.py, src/pubrun/capture/subprocesses.py, src/pubrun/bundle/redact.py, src/pubrun/bundle/share_safety.py, tests/test_redaction.py, tests/test_invocation.py, tests/test_capture.py, tests/test_bundle_redact.py, tests/test_bundle_share_safety.py, tests/test_bundle_export.py, docs/manifest.md
- Item-Dependencies: none
- Status: executed
- Readiness: go-pending-approval
- Review-Depth: complex
- Work-Kind: bug
- Priority: high
- Set: a1128-bugs
- Order: 3
- Highest E allocated: 07
- Author: Antigravity
- Id: gjtlc8

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md`, including requirement 12 (diagrams).

## Workflow history

- 2026-11-30 executed (aw agy run model=Gemini-4-Neon-High): aw agy run self-finalize: gjtlc8 verified (set a1128-bugs, attempt 1).
- 2026-11-30 approved (aw set): status set to approved
- 2026-11-29 /plan-review (Antigravity / Gemini 4 Neon (High)): APPROVE WITH REVISIONS APPLIED; PR-015, PR-016, PR-017, PR-018
- 2026-11-29 to-review (aw set): demoted reviewed -> to-review: gemini-4-neon-low was not good enough gemini-4-neon-high said so.
- 2026-11-29 /plan-review (Claude Opus 5.5): APPROVE WITH REVISIONS APPLIED; PR-001, PR-002, PR-003, PR-004, PR-005, PR-006, PR-007, PR-008, PR-009, PR-010, PR-011, PR-012, PR-013, PR-014
- 2026-11-28 /assess bugs (Antigravity): assessed; proposed 8 changes.

## Goal

Fix eight verified defects, recorded as `BUG-17` through `BUG-24`, in run capture (the code that records a run's command line, environment, and subprocesses into `manifest.json`) and in bundle export (`pubrun bundle`, which writes a shareable archive only after a fail-closed share-safety gate finds no secret or identifying data). Every behavior below was reproduced at HEAD `dfeff68` during review.

1. `BUG-17`: bundle redaction replaces only the `-----BEGIN ... PRIVATE KEY-----` line of a PEM private key. The Base64 key body and the `-----END ... PRIVATE KEY-----` line stay in the bundle, and the share-safety gate reports the result safe. Exporting a run whose `stdout.log` contains a full PEM block leaves the body and END line in the archived log with `share_safe=True`, and a tampered archive whose `stdout.log` holds only a key body and END line verifies `share_safe=True`. A PGP `"-----BEGIN " + "PGP PRIVATE KEY BLOCK-----"` (built by concatenation, as `tests/test_bundle_share_safety.py`:432 does) line is not detected at all.
2. `BUG-18`: `check_bundle_members_share_safe` lowercases a member's suffix but compares its basename case-sensitively. A member named `MANIFEST.JSON` or `Config.Resolved.JSON` skips the structural manifest and config checks. A tampered zip that adds a declared `runs/<run_id>/MANIFEST.JSON` verifies `valid=True` and `share_safe=True`.
3. `BUG-19`: the URI credential regexes need a password after the colon, so an empty-password URI such as `https://token:@github.com/x` or `postgres://u:@db:5432/x` passes capture redaction, bundle redaction, and the share-safety gate unchanged.
4. `BUG-20`: the subprocess recorder turns a `bytes` command and a `bytes` `cwd` into Python reprs (`"b'--password=hunter2'"`), which `redact_argv` cannot redact. `SubprocessSpy.install` also stores `max_records` unchecked: `"100"` or `None` makes every later `subprocess.run` raise `TypeError`, and `True` caps recording at one command.
5. `BUG-21`: `_OPENAI_KEY_RE` stops at the first `_` or `-`, so `sk-<24 letters>_tail-more` becomes `[REDACTED]_tail-more` and passes the gate. The same regex has no left boundary, so `disk-<24 letters>` becomes `di[REDACTED]`. Separately, `_extract_inline_code` (the `python -c` snippet recorder) checks only whether the whole snippet looks like a secret key name, so `requests.get('https://u:pw@h/x')` and `x='sk-...'` are stored unredacted.
6. `BUG-22`: the share-safety gate accepts `representation: "hashed"` for an environment variable whose name is not on the default secret or identifying lists, although bundle redaction never emits a hashed value. A tampered `manifest.json` carrying one verifies valid and share-safe.
7. `BUG-23`: when a dict key scrubs to the same text as a later clean key (`{"/home/alice/data": 1, "<redacted>/data": 2}`), the clean key overwrites the scrubbed entry and the value `1` is lost.
8. `BUG-24`: a custom `redaction.sensitive_keys_regex` that matches `remote_url` or `value` replaces schema objects (`git.remote_url`, `environment.variables[*].value`) with the string `"[REDACTED]"`. The manifest then fails schema validation, and export refuses with `unsafe_git_remote_url`.

```mermaid
flowchart TD
    subgraph capture["Run capture"]
        E1["E-01 redaction.py: sk- regex, empty-password URI regex"]
        E2["E-02 invocation.py: value heuristics on python -c code"]
        E3["E-03 subprocesses.py: os.fsdecode bytes, coerce max_records"]
    end
    subgraph bundle["Bundle export"]
        E4["E-04 bundle/redact.py: PEM block, key collision, schema-safe secret keys"]
        E5["E-05 share_safety.py: PEM END and PGP, case-insensitive routing, hashed env"]
        E6["E-06 test_bundle_export.py: export and verify end to end"]
    end
    E1 -->|shared regexes imported| E4
    E1 -->|shared regexes imported| E5
    E1 --> E2
    E1 --> E3
    E4 --> E6
    E5 --> E6
    E2 --> E7["E-07 pytest and mypy"]
    E3 --> E7
    E6 --> E7
```

## Detailed Implementation Checklist (TODO)

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: write for a modest executor that cannot hold much in its head. Each E-item is one step (one concern, about one file, executable in one focused pass) and its V-item names each unit it covers with its own check; a plan stays at about 5 E-items and 8 work Scope-Paths, else split it into more child plans (guidance, `IPD-Z603`). Accepted execution states: blocked, failed, pending, performed; terminal gate demands 'performed'.

Test data rule for every E-item: build each fake secret by concatenation (for example `"sk-" + "a" * 24`, or `_fake_tok("sk-")` in the bundle tests) and each home path with `_linux_home("alice")`, so no literal credential or home path appears in a test file.

### Task group 1: Capture redaction regexes

- [x] E-01 Fix the `sk-` key and empty-password URI regexes in `src/pubrun/capture/redaction.py` (`BUG-19`, `BUG-21`), with tests in `tests/test_redaction.py`.
  - Depends on: none
  - Change 1: set `_OPENAI_KEY_RE` (line 188) to `(?<![A-Za-z0-9])sk-[A-Za-z0-9]{20,}[A-Za-z0-9_-]*`. Keep its rule id `openai_key` and keep `_PREFIXED_KEY_VALUE_RE` (`prefixed_key`, line 187) unchanged.
  - Change 2: set `_DIAG_URI_TOKEN_RE` (lines 400 to 402) to `([a-zA-Z0-9+.-]+)://([^\s/:@]+):?@([^\s/]+)`, so a user name followed by an empty password is redacted as a token. Do not widen the password group of `_DIAG_URI_USERPASS_RE` (lines 397 to 399).
  - Change 3 (`BUG-20` support): in `redact_argv` (line 322), convert a `bytes` or `bytearray` element with `os.fsdecode(bytes(arg))` instead of `str(arg)`, at both line 328 (the `argv_enabled=False` path) and line 335. Add `import os`. A `Path` element keeps `str(arg)`.
  - Effect elsewhere: `src/pubrun/bundle/redact.py` and `src/pubrun/bundle/share_safety.py` import these regexes, so this change also fixes `BUG-19` and `BUG-21` in bundle redaction and in the gate. Do not copy the regexes into those modules.
  - Tests to add to `TestValueHeuristics` and `TestRedactArgv`, with the values the review measured:
    - `redact_argv(["s.py", "--note=" + k + "_tail-more"])` with `k = "sk-" + "a" * 24` returns `["s.py", "--note=[REDACTED]"]`; HEAD returns `--note=[REDACTED]_tail-more`.
    - `_redact_value_string_heuristics("key " + k + "_tail-more end")` returns `"key [REDACTED] end"`.
    - `redact_argv(["s.py", "disk-" + "a" * 24])` returns the input unchanged; HEAD returns `di[REDACTED]`.
    - `"task-runner sk-short sk-proj-tiny"` is unchanged, and the existing `test_short_sk_text_is_kept` and `test_hyphenated_prefixed_key_in_values` still pass.
    - `redact_argv(["s.py", "--db=postgres://u:@db/x", "https://deploy99:@git.example.com/o/r", "http://example.com:8080/a@b", "https://user:pw@host/x"])` returns `["s.py", "--db=postgres://[REDACTED]@db/x", "https://[REDACTED]@git.example.com/o/r", "http://example.com:8080/a@b", "https://user:[REDACTED]@host/x"]`.
    - `redact_env_vars({"NOTE": "see https://plainsecret99:@git.example.com/x"})` gives the plain value `"see https://[REDACTED]@git.example.com/x"`.
    - `format_safe_error_detail(Exception("connect failed postgres://u:@db/x"))` returns `"Exception: connect failed postgres://[REDACTED]@db/x"`.
    - `redact_argv(["s.py", b"--password=hunter2", b"--token", b"\xff"])` returns `["s.py", "--password=[REDACTED]", "--token", "[REDACTED]"]`; the existing `test_non_string_argv_entries_are_stringified` still passes.
  - Expected outcome: every test above passes, and `python -m pytest tests/test_redaction.py -p randomly` exits `0`.
  - Execution state: performed

### Task group 2: Inline `python -c` code redaction

- [x] E-02 Apply value heuristics to the `python -c` snippet in `_extract_inline_code` in `src/pubrun/capture/invocation.py` (`BUG-21`), with tests in `tests/test_invocation.py`.
  - Depends on: E-01
  - Change: import `_redact_value_string_heuristics` from `pubrun.capture.redaction`. In `_extract_inline_code` (lines 81 to 136), directly after the existing `if is_secret_key(snippet, config): return "[REDACTED]"` check and before the 200-character bound, add `snippet = _redact_value_string_heuristics(snippet, config)`. Keep the `is_secret_key` check first and keep the existing `argv_enabled=False` early return unchanged.
  - Tests to add to `TestCommandFormattingAndSecurity`, monkeypatching `sys.orig_argv` as `test_dash_c_inline_code_capture_truncation_and_redaction` (line 304) does:
    - `["python3", "-c", "import requests; requests.get('https://u:pw@h/x')"]` stores `...requests.get('https://u:[REDACTED]@h/x')`.
    - `["python3", "-c", "x='" + "sk-" + "a" * 24 + "'"]` stores `x='[REDACTED]'`.
    - `"clone('https://deploy99:@git.example.com/x')"` stores `clone('https://[REDACTED]@git.example.com/x')`.
    - A snippet of 180 `a` characters followed by `' ; y='<sk key>'` is still bounded to 200 characters.
    - With `{"redaction": {"argv_enabled": False}}`, `x='sk-...'` is stored unchanged, matching the documented meaning of that switch.
  - Expected outcome: every test above passes, the existing line-304 test still passes, and `python -m pytest tests/test_invocation.py -p randomly` exits `0`.
  - Execution state: performed

### Task group 3: Subprocess `bytes` decoding and record cap

- [x] E-03 Decode `bytes` command arguments and `cwd`, and coerce `max_records`, in `src/pubrun/capture/subprocesses.py` (`BUG-20`), with tests in `tests/test_capture.py`.
  - Depends on: E-01
  - Change 1: in `_safe_shlex_split` (line 833), when the command is `bytes` or `bytearray`, convert it with `os.fsdecode(bytes(cmd))` before splitting, so a `bytes` shell string splits like a `str`. When the command is a list or tuple, convert each `bytes`, `bytearray`, or `os.PathLike` element with `os.fsdecode` (`bytes(...)` first for `bytearray`) and each other element with `str`.
  - Change 2: at line 352, record `cwd` as `os.fsdecode(kwargs_cwd)` when it is `bytes` or `os.PathLike`, and as `str(kwargs_cwd)` otherwise.
  - Change 3: in `SubprocessSpy.install` (line 176), coerce `max_records` before the assignment at line 525 exactly as `_append_manual_subprocess_record` in `src/pubrun/core.py` (lines 55 to 72) does: a `bool` becomes `5000`; otherwise `int(max_records)`, and `5000` if that raises `TypeError`, `ValueError`, or `OverflowError`. Log one warning on the module `logger` when a fallback is used. A value `<= 0` keeps its existing meaning (recording disabled).
  - Tests to add as a new class beside `TestSubprocessSpyOverflow` (line 258), using its install and uninstall cleanup pattern and `sys.executable` children so they run on Ubuntu, Windows, and macOS:
    - `subprocess.run([os.fsencode(sys.executable), b"-c", b"pass", b"--password=hunter2"])` records the argv as strings with `--password=[REDACTED]`; HEAD records `"b'--password=hunter2'"`.
    - A `bytes` `cwd` (`os.fsencode(tmp_path)`) is recorded as the decoded `str`; HEAD records `"b'/...'"`.
    - `_safe_shlex_split(b"echo --password=hunter2")` returns `["echo", "--password=hunter2"]`; HEAD returns `["b'echo --password=hunter2'"]`.
    - After `install(max_records="100")` and after `install(max_records=None)`, `subprocess.run([sys.executable, "-c", "pass"])` completes; HEAD raises `TypeError`. `"100"` gives a cap of 100 and `None` gives 5000 with one warning record.
    - After `install(max_records=True)`, the cap is 5000; HEAD caps at 1.
  - Expected outcome: every test above passes, and `python -m pytest tests/test_capture.py -p randomly` exits `0`.
  - Execution state: performed

### Task group 4: Bundle redaction

- [x] E-04 Redact whole PEM private key blocks, keep colliding dict keys, and keep schema objects valid under a custom secret-key regex in `src/pubrun/bundle/redact.py` (`BUG-17`, `BUG-23`, `BUG-24`), with tests in `tests/test_bundle_redact.py`.
  - Depends on: E-01
  - Change 1 (`BUG-17`): add one module-level regex, `-----BEGIN [A-Z0-9 ]*PRIVATE KEY(?: BLOCK)?-----[\s\S]*?(?:-----END [A-Z0-9 ]*PRIVATE KEY(?: BLOCK)?-----|\Z)`, which matches a full block or a block cut off at the end of the text. Replace each match with `<redacted>` and count it under `tokens`, in `_redact_multiline_diagnostic` (line 179) before the text is split into lines, and in `_scrub_string` (line 68) before the token loop at line 109. The review measured 0.013 s on 20,000 BEGIN lines and 0.039 s on a 2 MB key body.
  - Change 2 (`BUG-23`): in `_scrub_json_tree` (line 264), pass `{**dict.fromkeys(kk for kk in obj if isinstance(kk, str)), **out}` as the `existing` argument of `_scrub_dict_key` (line 317), so a scrubbed key also avoids every original key of the same dict.
  - Change 3 (`BUG-24`, both parts are required):
    - In `redact_manifest_for_bundle` step 6 (line 505), after the `_is_safe_redacted_value(ru)` branch, add `elif _is_bundle_secret_key("remote_url", config) or _is_bundle_secret_key("value", config):` that sets `git_info["remote_url"] = {"representation": "redacted"}` and counts `git_remote`.
    - In the secret-key branch of `_scrub_json_tree` (lines 325 to 337), when `in_schema_object` is true and the value is a dict containing `"representation"`, emit `{"representation": "redacted"}`; every other value keeps `"[REDACTED]"`.
  - Tests to add, using `_rich_unredacted_manifest` (line 44) and `_MANIFEST_SCHEMA`:
    - `redact_text_for_bundle` on a PKCS8 block, a truncated encrypted RSA block with `Proc-Type` and `DEK-Info` headers, a CRLF block, and a PGP `PRIVATE KEY BLOCK` returns text with no Base64 body line and no END line; the text before and after the block is kept.
    - `redact_json_document_for_bundle({"log": <PEM block string>})` gives `{"log": "<redacted>"}` plus any surrounding text.
    - `redact_json_document_for_bundle({_linux_home("alice") + "/data": 1, "<redacted>/data": 2})` keeps both values (`{"<redacted>/data_2": 1, "<redacted>/data": 2}`), in both key orders and inside a nested dict; HEAD returns `{"<redacted>/data": 2}`.
    - For each `sensitive_keys_regex` in `"remote_url"`, `"(?i)^value$"`, `"username"`, and `"(?i)url"`, `redact_manifest_for_bundle(_rich_unredacted_manifest(), config=cfg)` validates against `_MANIFEST_SCHEMA` with zero errors and `check_manifest_share_safe(result, config=cfg).safe` is `True`; `remote_url` and `(?i)url` give `git.remote_url == {"representation": "redacted"}`.
    - With the default config, `git.remote_url` is unchanged, and `data_files.inputs[0].metadata.api_key` and `extensions.my_plugin.api_token` are still `"[REDACTED]"`.
  - Expected outcome: every test above passes, and `python -m pytest tests/test_bundle_redact.py -p randomly` exits `0`.
  - Execution state: performed

### Task group 5: Share-safety gate

- [x] E-05 Detect PEM END and PGP lines, route member basenames case-insensitively, and reject hashed environment values in `src/pubrun/bundle/share_safety.py` (`BUG-17`, `BUG-18`, `BUG-22`), with tests in `tests/test_bundle_share_safety.py`.
  - Depends on: E-01
  - Change 1 (`BUG-17`): extend the PEM detection at line 573 so the rule `pem_private_key` also fires on an END line matching `"-----END " + "[A-Z0-9 ]*PRIVATE KEY(?: BLOCK)?-----"` and on `"-----BEGIN " + "PGP PRIVATE KEY BLOCK-----"` (built by concatenation, as `tests/test_bundle_share_safety.py`:432 does). Do not flag `-----BEGIN PUBLIC KEY-----`, `-----END CERTIFICATE-----`, or a `Proc-Type: 4,ENCRYPTED` line by itself; a truncated encrypted key is caught by its BEGIN line, and a leaked key body is caught by its END line.
  - Change 2 (`BUG-18`): in `check_bundle_members_share_safe`, compute `basename = posix_path.name.lower()` once (line 1843) and use it at every routing comparison (lines 1847, 1874, 1891, and 1921).
  - Change 3 (`BUG-22`): in the environment loop of `_check_manifest_structural` (line 1530), add an `else` branch guarded by `isinstance(env_val, dict)` that reports rule `unredacted_env_var` for any variable whose `value` has `representation == "hashed"` or a non-`None` `hash` or `hash_value`.
  - Tests to add in `TestHomePathsTokensAndKeys` (line 398) and beside `test_exact_posix_basename_routing` (line 338), checking every report with `_assert_no_raw_echo` (line 195):
    - `check_text_share_safe` reports `pem_private_key` for a body line followed by `-----END PRIVATE KEY-----`, for `-----END RSA PRIVATE KEY-----`, and for `"-----BEGIN " + "PGP PRIVATE KEY BLOCK-----"` (built by concatenation, as `tests/test_bundle_share_safety.py`:432 does); it reports safe for `-----BEGIN PUBLIC KEY-----`, `-----END CERTIFICATE-----`, and `Proc-Type: 4,ENCRYPTED`.
    - `check_text_share_safe("see https://plainsecret99:@git.example.com/x")` and the same text for `https://token:@github.com/x` report `uri_credentials`; `https://[REDACTED]:@h/x` in a non-git string stays allowed, as in `test_fully_redacted_uri_credentials_allowed_in_non_git_strings` (line 447).
    - Members `MANIFEST.JSON` and `Config.Resolved.JSON` holding an unsafe document produce the same findings as `manifest.json` and `config.resolved.json`; HEAD produces none.
    - `_safe_manifest()` with a `MY_CUSTOM` variable whose value is `{"representation": "hashed", "hash": "sha256:" + "a" * 64}` fails with `unredacted_env_var`; the unchanged `_safe_manifest()` still passes.
  - Expected outcome: every test above passes, and `python -m pytest tests/test_bundle_share_safety.py -p randomly` exits `0`.
  - Execution state: performed

### Task group 6: End-to-end export and verify

- [x] E-06 Add end-to-end `export_bundle` and `verify_bundle` tests in `tests/test_bundle_export.py` for `BUG-17`, `BUG-18`, `BUG-19`, `BUG-22`, and `BUG-24`.
  - Depends on: E-04, E-05
  - Tests to add, using `_make_schema_valid_manifest` (line 42), `_populate_run_dir` (line 212), and `_tamper_zip` (line 269):
    - A run whose `stdout.log` holds a full PEM private-key block built by concatenation (`"start\n" + "-----BEGIN " + "PRIVATE KEY-----\n" + "A" * 64 + "\n-----END " + "PRIVATE KEY-----\nend\n"`) exports with `share_safe=True`, and the archived log keeps `"start\n"` and `"\nend\n"` while containing neither the BEGIN line, the `"A" * 64` body, nor the END line; at HEAD only the BEGIN line is stripped and both the body and the END line survive in the exported log.
    - A zip tampered so `runs/<run_id>/stdout.log` contains only `"start\n" + "A" * 64 + "\n-----END " + "PRIVATE KEY-----\nend\n"`, with `bundle_manifest.json` `files` updated to its new size and sha256, gives `verify_bundle(...).share_safe is False` and `valid is False` (proving `E-05`'s fail-closed gate rejects a leaked body and END line on its own); at HEAD both are `True`.
    - A run whose `stdout.log` is `"clone https://deploy99:@git.example.com/org/repo\n"` exports a log containing `https://[REDACTED]@git.example.com`; at HEAD the URI survives.
    - A zip tampered to add `runs/<run_id>/MANIFEST.JSON` with an unsafe manifest, declared in `bundle_manifest.json` `files` with its correct size and sha256, gives `verify_bundle(...).share_safe is False` and `valid is False`; at HEAD both are `True`.
    - A zip tampered so `manifest.json` carries a hashed `MY_CUSTOM` variable, with `bundle_manifest.json` `files` updated to its new size and sha256, gives `verify_bundle(...).share_safe is False` and `valid is False` with no integrity error; at HEAD both are `True`.
    - `export_bundle` with config `{"redaction": {"sensitive_keys_regex": "remote_url"}}` succeeds and the archived manifest validates against `_MANIFEST_SCHEMA`; at HEAD it raises `BundleShareSafetyError` naming `unsafe_git_remote_url`.
  - Expected outcome: every test above passes, and `python -m pytest tests/test_bundle_export.py -p randomly` exits `0`.
  - Execution state: performed

### Task group 7: Validation

- [x] E-07 Run the targeted test files and three-platform `mypy`, and update `docs/manifest.md`.
  - Depends on: E-01, E-02, E-03, E-04, E-05, E-06
  - Change: in `docs/manifest.md` line 107 (the `inline_code` row), state that the stored snippet also has URI credentials and API key values redacted by the same value heuristics as `argv`.
  - Expected outcome: all four commands exit `0`:
    - `python -m pytest tests/test_redaction.py tests/test_invocation.py tests/test_capture.py tests/test_bundle_redact.py tests/test_bundle_share_safety.py tests/test_bundle_export.py tests/test_security_hardening.py -p randomly -o cache_dir=/tmp/pytest_cache_gjtlc8`.
    - `mypy`, `mypy --platform win32`, and `mypy --platform darwin` (matching the CI `typecheck` job in `CONTRIBUTING.md` lines 43 to 49, checking `src/pubrun` as set in `pyproject.toml` `[tool.mypy].files`).
  - Execution state: performed

## Project conventions discovered (Step 0)

- Bundle export is fail closed: `src/pubrun/bundle/share_safety.py` must reject unsafe content on its own, without trusting `src/pubrun/bundle/redact.py`. So `BUG-17` needs both a redaction fix (E-04) and a detection fix (E-05).
- `src/pubrun/bundle/redact.py` and `src/pubrun/bundle/share_safety.py` import `_OPENAI_KEY_RE`, `_PREFIXED_KEY_VALUE_RE`, `_DIAG_URI_TOKEN_RE`, and `_DIAG_URI_USERPASS_RE` from `src/pubrun/capture/redaction.py`. A regex fix there reaches all three modules.
- `src/pubrun/core.py` `_append_manual_subprocess_record` (lines 55 to 72) already defines how a record cap is coerced; E-03 reuses that rule so the two caps agree.
- `pyproject.toml` sets `addopts = "-p no:randomly"`. CI adds `-p randomly`, so new tests must not depend on order. `SubprocessSpy` is class-level state, so each E-03 test uninstalls and resets `_records` and `_truncated` in `finally`.
- `AGENTS.md` forbids tests that read production source. Every test above calls the code and asserts on its return value, its records, its files, or its exit code.
- The main CI test job runs on Ubuntu, Windows, and macOS. E-03 starts children with `sys.executable`; the `bytes` `cwd` test uses `os.fsencode(tmp_path)`, which is valid on all three.
- Tests build fake secrets with `_fake_tok` (`tests/test_bundle_share_safety.py` line 23, `tests/test_bundle_redact.py` line 31) and home paths with `_linux_home`, so the leak sanitizer and secret scanner see no literal credential.
- Three other pending plans propose overlapping fixes: `piuxhc` (Set `a1128-edge`, Order 2) decodes subprocess `bytes` with `os.fsdecode` and applies value heuristics to inline code; `wr3nlm` (Set `a1128-edge`, Order 6, its E-01) redacts PEM blocks and detects END lines; `lmu6rh` (Set `a1128-compat`) adds key-collision tests. If one of them has executed first, do not apply its fix a second time: confirm the behavior with the tests above, add only the tests that are missing, and record that in the V-item evidence.

## Findings

| ID | Severity | Remediation Risk (Axis) | Persona | Symbol & Summary |
|---|---|---|---|---|
| BUG-17 | Blocker | Low (Security) | Security / QA | `src/pubrun/bundle/redact.py` (`_scrub_string`, `_redact_multiline_diagnostic`) and `src/pubrun/bundle/share_safety.py` (PEM regex, line 573): only the BEGIN line is matched, so the Base64 key body and END line are exported and the gate reports `share_safe=True`. A PGP `PRIVATE KEY BLOCK` BEGIN line is not detected. |
| BUG-18 | High | Low (Security) | Security / QA | `src/pubrun/bundle/share_safety.py` (`check_bundle_members_share_safe`): the suffix is lowercased but the basename is compared case-sensitively, so `MANIFEST.JSON` and `Config.Resolved.JSON` skip the structural manifest and config checks. |
| BUG-19 | High | Low (Security) | Security / QA | `src/pubrun/capture/redaction.py` (`_DIAG_URI_TOKEN_RE`, `_DIAG_URI_USERPASS_RE`): neither matches an empty-password URI (`https://token:@host`), so it passes capture redaction, bundle redaction, and the gate. |
| BUG-20 | High | Low (Security) | Software Engineer | `src/pubrun/capture/subprocesses.py` (`_safe_shlex_split`, the Popen `cwd` record, `SubprocessSpy.install`) and `src/pubrun/capture/redaction.py` (`redact_argv`): `bytes` arguments and `cwd` are stored as `"b'...'"` reprs that `redact_argv` cannot redact; an unchecked `max_records` makes every later `subprocess.run` raise `TypeError` (`"100"`, `None`) or caps recording at one (`True`). |
| BUG-21 | High | Low (Security) | Security / QA | `src/pubrun/capture/redaction.py` (`_OPENAI_KEY_RE`) and `src/pubrun/capture/invocation.py` (`_extract_inline_code`): the key regex stops at `_` or `-` and has no left boundary (`disk-...` becomes `di[REDACTED]`); inline `python -c` code is checked only as a key name, so URI credentials and `sk-` keys in it are stored. |
| BUG-22 | High | Low (Security) | Security / QA | `src/pubrun/bundle/share_safety.py` (`_check_manifest_structural`): `representation: "hashed"` is accepted for an environment variable outside the default secret and identifying name lists, although bundle redaction never emits it. |
| BUG-23 | High | Low (Functionality) | Data Integrity | `src/pubrun/bundle/redact.py` (`_scrub_dict_key`, `_scrub_json_tree`): a scrubbed key that equals a later clean key is overwritten by it, losing the scrubbed entry's value. |
| BUG-24 | Medium | Low (Functionality) | QA Engineer | `src/pubrun/bundle/redact.py` (`_scrub_json_tree`, `redact_manifest_for_bundle` step 6): a custom `sensitive_keys_regex` matching `remote_url` or `value` writes the string `"[REDACTED]"` where the schema requires an object, so the manifest fails schema validation and export refuses with `unsafe_git_remote_url`. |

## Proposed changes (ordered, validatable)

1. **`src/pubrun/capture/redaction.py` (Remediation Risk: Low, Security):** E-01 bounds and extends `_OPENAI_KEY_RE`, makes the colon optional in `_DIAG_URI_TOKEN_RE`, and decodes `bytes` in `redact_argv`.
2. **`src/pubrun/capture/invocation.py` (Remediation Risk: Low, Security):** E-02 runs `_redact_value_string_heuristics` on the inline snippet.
3. **`src/pubrun/capture/subprocesses.py` (Remediation Risk: Low, Security and Functionality):** E-03 decodes `bytes` commands and `cwd` with `os.fsdecode` and coerces `max_records` as `core.py` does.
4. **`src/pubrun/bundle/redact.py` (Remediation Risk: Low, Security and Functionality):** E-04 adds whole-block PEM redaction, reserves original keys during key scrubbing, and emits `{"representation": "redacted"}` for schema objects under a custom secret-key regex.
5. **`src/pubrun/bundle/share_safety.py` (Remediation Risk: Low, Security):** E-05 detects PEM END and PGP BEGIN lines, lowercases the member basename once, and rejects hashed environment values.
6. **`tests/test_bundle_export.py` (Remediation Risk: Low, Testing):** E-06 proves the fixes through `export_bundle` and `verify_bundle`.

## Deferred / out of scope (with reason)

- `CHANGELOG.md` is not edited here.
  - Carrier-Declined: the release-notes workflow drafts changelog entries from the executed changes at release time.
- Other subprocess-capture and inline-code edge cases (`os.PathLike` program names, `shell=True` quoting, non-UTF-8 snippets) belong to `piuxhc`, not this plan.
  - Carrier: piuxhc
- A strict key allowlist in `_is_safe_redacted_value` and the other bundle edge cases in `wr3nlm` E-01 through E-04 belong to that plan.
  - Carrier: wr3nlm

## Scope check

- Over-scope: none. `docs/manifest.md` is edited because E-02 changes what the documented `inline_code` field stores.
- Under-scope: none. `tests/test_security_hardening.py` exercises the changed redaction functions, so E-07 runs it; it is not edited.

## Required tests / validation

- The new tests are listed in E-01 through E-06. Each one fails at HEAD and passes after its fix, as the review probes quoted there show.
- E-07 runs the four validation commands (targeted pytest plus three-platform `mypy`) that close the plan.
- CI matrix: `AGENTS.md` requires the full CI matrix for behavior that varies by OS. `os.fsdecode` and `bytes` command splitting differ on Windows, so this plan qualifies. The executor must not push without an explicit human request. If the human has directed a push, push and wait for green CI before finalizing. Otherwise record in V-07 that the CI matrix has not run.

## Spec / documentation sync

`docs/manifest.md` line 107 (the `inline_code` row) is updated in E-07 to say that value heuristics also redact URI credentials and API keys in the snippet. No other documentation changes: `docs/configuration.md` line 166 already documents `max_tracked_commands` as an integer defaulting to `5000`, which E-03 now enforces. No CLI flag, configuration key, or manifest schema changes.

## Open questions

None.

## Validation and cross-check (verify before reporting done)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'. Runtime-demonstration reachability rule: for each `V-*` item demanding the software be observed acting (such as a run, a dispatch, or a transition), as distinct from items demanding a diff, a file's content, or a test result, which are reachable by construction, name the code path that produces the observation or the sibling `E-*` that creates it, else the demand is UNDER-SCOPE.

- [x] V-01 validates E-01
  - Required evidence: Paste the `git diff src/pubrun/capture/redaction.py` hunks for `_OPENAI_KEY_RE`, `_DIAG_URI_TOKEN_RE`, and `redact_argv`. Paste `python -m pytest tests/test_redaction.py -v -p randomly -o cache_dir=/tmp/pytest_cache_gjtlc8` output with exit code `0`, showing each new test passing: the `_tail-more` key, the `disk-` text, the four URIs, the environment value, `format_safe_error_detail`, and the `bytes` argv case.
  - Observed evidence:
    - `git diff src/pubrun/capture/redaction.py`:
      ```diff
      @@ -185,7 +186,7 @@ def _redact_any(val: Any, config: Optional[Dict[str, Any]] = None) -> Any:
       # Covers hyphenated prefixed keys such as sk-proj-...
       _PREFIXED_KEY_VALUE_RE = re.compile(r"\bsk-[A-Za-z0-9_-]{20,}")
      -_OPENAI_KEY_RE = re.compile(r"sk-[a-zA-Z0-9]{20,}")
      +_OPENAI_KEY_RE = re.compile(r"(?<![A-Za-z0-9])sk-[A-Za-z0-9]{20,}[A-Za-z0-9_-]*")
      @@ -319,20 +320,27 @@ def redact_env_vars(env: Dict[str, str], config: Optional[Dict[str, Any]] = None
      +def _argv_entry_to_str(arg: Any) -> str:
      +    """Convert an argv element to str, using os.fsdecode for bytes/bytearray."""
      +    if isinstance(arg, (bytes, bytearray)):
      +        return os.fsdecode(bytes(arg))
      +    return str(arg)
      +
      +
       def redact_argv(argv: list, config: Optional[Dict[str, Any]] = None) -> list:
           enabled = _redaction_section(config).get("argv_enabled", True)
           if not enabled:
      -        return [str(arg) for arg in argv]
      +        return [_argv_entry_to_str(arg) for arg in argv]
           ...
           for arg in argv:
      -        arg_str = str(arg)
      +        arg_str = _argv_entry_to_str(arg)
      @@ -398,7 +406,7 @@ _DIAG_URI_USERPASS_RE = re.compile(
       _DIAG_URI_TOKEN_RE = re.compile(
      -    r"([a-zA-Z0-9+.-]+)://([^\s/:@]+)@([^\s/]+)"
      +    r"([a-zA-Z0-9+.-]+)://([^\s/:@]+):?@([^\s/]+)"
       )
      ```
    - `python3 -m pytest tests/test_redaction.py -v -p randomly -o cache_dir=/tmp/pytest_cache_gjtlc8` (exit code `0`, seed `2385706098`):
      ```text
      tests/test_redaction.py::TestRedactArgv::test_bytes_and_bytearray_argv_entries_decoded_and_redacted PASSED [ 11%]
      tests/test_redaction.py::TestValueHeuristics::test_empty_password_uri_credentials_redacted PASSED [ 33%]
      tests/test_redaction.py::TestValueHeuristics::test_short_sk_text_is_kept PASSED [ 38%]
      tests/test_redaction.py::TestValueHeuristics::test_hyphenated_prefixed_key_in_values PASSED [ 40%]
      tests/test_redaction.py::TestValueHeuristics::test_non_string_argv_entries_are_stringified PASSED [ 42%]
      tests/test_redaction.py::TestValueHeuristics::test_sk_key_left_boundary_preserves_disk_prefixed_text PASSED [ 44%]
      tests/test_redaction.py::TestValueHeuristics::test_sk_key_with_underscore_hyphen_tail_is_fully_redacted PASSED [ 50%]
      ============================== 54 passed in 0.29s ==============================
      ```
  - Result: pass

- [x] V-02 validates E-02
  - Required evidence: Paste the `git diff src/pubrun/capture/invocation.py` hunk. Paste `python -m pytest tests/test_invocation.py -v -p randomly -o cache_dir=/tmp/pytest_cache_gjtlc8` output with exit code `0`, showing the URI, `sk-` key, empty-password, 200-character bound, and `argv_enabled=False` cases passing.
  - Observed evidence:
    - `git diff src/pubrun/capture/invocation.py`:
      ```diff
      @@ -125,9 +125,13 @@ def _extract_inline_code(config: Optional[Dict[str, Any]] = None) -> Optional[st
           argv_redact_enabled = red_cfg.get("argv_enabled", True) if isinstance(red_cfg, dict) else True
           if argv_redact_enabled:
               try:
      -            from pubrun.capture.redaction import is_secret_key
      +            from pubrun.capture.redaction import (
      +                _redact_value_string_heuristics,
      +                is_secret_key,
      +            )
                   if is_secret_key(snippet, config):
                       return "[REDACTED]"
      +            snippet = _redact_value_string_heuristics(snippet, config)
               except Exception:
                   return "[REDACTED]"
      ```
    - `python3 -m pytest tests/test_invocation.py -v -p randomly -o cache_dir=/tmp/pytest_cache_gjtlc8` (exit code `0`, seed `1686115591`):
      ```text
      tests/test_invocation.py::TestModuleNotebookAndInputHardening::test_dash_c_inline_code_capture_truncation_and_redaction PASSED [ 20%]
      tests/test_invocation.py::TestModuleNotebookAndInputHardening::test_dash_c_inline_code_value_heuristics_redaction PASSED [ 41%]
      ============================== 29 passed in 0.18s ==============================
      ```
  - Result: pass

- [x] V-03 validates E-03
  - Required evidence: Paste the `git diff src/pubrun/capture/subprocesses.py` hunks for `_safe_shlex_split`, the `cwd` record, and `install`. Paste `python -m pytest tests/test_capture.py -v -p randomly -o cache_dir=/tmp/pytest_cache_gjtlc8` output with exit code `0`, showing the `bytes` argv, `bytes` `cwd`, `bytes` shell string, and `"100"`, `None`, and `True` cap cases passing.
  - Observed evidence:
    - `git diff src/pubrun/capture/subprocesses.py`:
      ```diff
      @@ -56,6 +56,28 @@ def disable_spy():
      +_DEFAULT_MAX_RECORDS = 5000
      +
      +def _coerce_max_records(raw: Any, default: int = _DEFAULT_MAX_RECORDS) -> int:
      +    """Coerce max_records to an int, falling back to default with one warning."""
      +    if isinstance(raw, bool):
      +        logger.warning(
      +            "pubrun: invalid subprocess max_records (%s); using default %d",
      +            type(raw).__name__,
      +            default,
      +        )
      +        return default
      +    try:
      +        return int(raw)
      +    except (TypeError, ValueError, OverflowError) as exc:
      +        logger.warning(
      +            "pubrun: invalid subprocess max_records (%s); using default %d",
      +            type(exc).__name__,
      +            default,
      +        )
      +        return default
      @@ -350,7 +372,14 @@ class SubprocessSpy:
                       kwargs_cwd = kwargs.get("cwd", None)
      -                cwd_str = str(kwargs_cwd) if kwargs_cwd else None
      +                if not kwargs_cwd:
      +                    cwd_str: Optional[str] = None
      +                elif isinstance(kwargs_cwd, (bytes, bytearray)):
      +                    cwd_str = os.fsdecode(bytes(kwargs_cwd))
      +                elif isinstance(kwargs_cwd, os.PathLike):
      +                    cwd_str = os.fsdecode(kwargs_cwd)
      +                else:
      +                    cwd_str = str(kwargs_cwd)
      @@ -522,7 +551,7 @@ class SubprocessSpy:
      -            cls._max_records = max_records
      +            cls._max_records = _coerce_max_records(max_records)
      @@ -838,6 +867,8 @@ class SubprocessSpy:
      +        if isinstance(args, (bytes, bytearray)):
      +            args = os.fsdecode(bytes(args))
      @@ -848,6 +879,14 @@ class SubprocessSpy:
               elif isinstance(args, (list, tuple)):
      -            return [str(a) for a in args]
      +            out: List[str] = []
      +            for a in args:
      +                if isinstance(a, (bytes, bytearray)):
      +                    out.append(os.fsdecode(bytes(a)))
      +                elif isinstance(a, os.PathLike):
      +                    out.append(os.fsdecode(a))
      +                else:
      +                    out.append(str(a))
      +            return out
      ```
    - `python3 -m pytest tests/test_capture.py -v -p randomly -o cache_dir=/tmp/pytest_cache_gjtlc8` (exit code `0`, seed `4172169747`):
      ```text
      tests/test_capture.py::TestSubprocessSpyBytesAndMaxRecords::test_safe_shlex_split_decodes_bytes_shell_string PASSED [ 93%]
      tests/test_capture.py::TestSubprocessSpyBytesAndMaxRecords::test_bytes_cwd_recorded_as_decoded_str PASSED [ 95%]
      tests/test_capture.py::TestSubprocessSpyBytesAndMaxRecords::test_bytes_argv_decoded_and_redacted PASSED [ 97%]
      tests/test_capture.py::TestSubprocessSpyBytesAndMaxRecords::test_install_coerces_string_none_and_bool_max_records PASSED [100%]
      ============================== 45 passed in 3.48s ==============================
      ```
  - Result: pass

- [x] V-04 validates E-04
  - Required evidence: Paste the `git diff src/pubrun/bundle/redact.py` hunks. Paste `python -m pytest tests/test_bundle_redact.py -v -p randomly -o cache_dir=/tmp/pytest_cache_gjtlc8` output with exit code `0`, showing the four PEM block shapes, the JSON string, both key orders and the nested key collision, the four `sensitive_keys_regex` values, and the default-config case passing.
  - Observed evidence:
    - `git diff src/pubrun/bundle/redact.py`:
      ```diff
      @@ -42,6 +42,10 @@ from pubrun.capture.redaction import (
       _EXT_KEY_PATTERN = re.compile(r"^[A-Za-z0-9_.-]+$")
      +_PEM_PRIVATE_KEY_BLOCK_RE = re.compile(
      +    r"-----BEGIN [A-Z0-9 ]*PRIVATE KEY(?: BLOCK)?-----[\s\S]*?"
      +    r"(?:-----END [A-Z0-9 ]*PRIVATE KEY(?: BLOCK)?-----|\Z)"
      +)
      @@ -106,6 +110,9 @@ def _scrub_string(
           result = _apply_marker_safe(result, _sub_bearer)
      +    result, pem_count = _PEM_PRIVATE_KEY_BLOCK_RE.subn(REDACTED, result)
      +    _bump(counts, "tokens", pem_count)
      @@ -186,6 +193,8 @@ def _redact_multiline_diagnostic(
           if not text:
               return text
      +    text, pem_count = _PEM_PRIVATE_KEY_BLOCK_RE.subn(REDACTED, text)
      +    _bump(counts, "tokens", pem_count)
      @@ -316,7 +325,7 @@ def _scrub_json_tree(
                   new_k = _scrub_dict_key(
                       k,
      -                out,
      +                {**dict.fromkeys(kk for kk in obj if isinstance(kk, str)), **out},
      @@ -331,6 +340,9 @@ def _scrub_json_tree(
                           or _is_safe_redacted_value(v)
                       ):
                           out[new_k] = v
      +                elif in_schema_object and isinstance(v, dict) and "representation" in v:
      +                    out[new_k] = {"representation": "redacted"}
      +                    _bump(counts, "secret_keys")
                       else:
                           out[new_k] = "[REDACTED]"
      @@ -512,6 +524,9 @@ def redact_manifest_for_bundle(
                   ru = git_info["remote_url"]
                   if _is_safe_redacted_value(ru):
                       pass
      +            elif _is_bundle_secret_key("remote_url", config) or _is_bundle_secret_key("value", config):
      +                git_info["remote_url"] = {"representation": "redacted"}
      +                _bump(counts, "git_remote")
      ```
    - `python3 -m pytest tests/test_bundle_redact.py -v -p randomly -o cache_dir=/tmp/pytest_cache_gjtlc8` (exit code `0`, seed `335349858`):
      ```text
      tests/test_bundle_redact.py::TestPemBlockKeyCollisionAndSchemaSafeSecretRegex::test_custom_sensitive_keys_regex_keeps_manifest_schema_valid_and_share_safe[(?i)url] PASSED [  5%]
      tests/test_bundle_redact.py::TestPemBlockKeyCollisionAndSchemaSafeSecretRegex::test_custom_sensitive_keys_regex_keeps_manifest_schema_valid_and_share_safe[remote_url] PASSED [ 11%]
      tests/test_bundle_redact.py::TestPemBlockKeyCollisionAndSchemaSafeSecretRegex::test_redact_text_strips_full_pem_and_pgp_private_key_blocks PASSED [ 17%]
      tests/test_bundle_redact.py::TestPemBlockKeyCollisionAndSchemaSafeSecretRegex::test_dict_key_collision_preserves_both_values_in_both_orders_and_nested PASSED [ 23%]
      tests/test_bundle_redact.py::TestPemBlockKeyCollisionAndSchemaSafeSecretRegex::test_custom_sensitive_keys_regex_keeps_manifest_schema_valid_and_share_safe[(?i)^value$] PASSED [ 29%]
      tests/test_bundle_redact.py::TestPemBlockKeyCollisionAndSchemaSafeSecretRegex::test_default_config_keeps_public_git_remote_and_redacts_freeform_secret_keys PASSED [ 35%]
      tests/test_bundle_redact.py::TestPemBlockKeyCollisionAndSchemaSafeSecretRegex::test_redact_json_document_strips_pem_block_in_string PASSED [ 41%]
      tests/test_bundle_redact.py::TestPemBlockKeyCollisionAndSchemaSafeSecretRegex::test_custom_sensitive_keys_regex_keeps_manifest_schema_valid_and_share_safe[username] PASSED [ 47%]
      ============================== 17 passed in 2.79s ==============================
      ```
  - Result: pass

- [x] V-05 validates E-05
  - Required evidence: Paste the `git diff src/pubrun/bundle/share_safety.py` hunks. Paste `python -m pytest tests/test_bundle_share_safety.py -v -p randomly -o cache_dir=/tmp/pytest_cache_gjtlc8` output with exit code `0`, showing the END, PGP, public-key, certificate, and `Proc-Type` cases, the empty-password URI cases, the uppercase member cases, and the hashed `MY_CUSTOM` case passing.
  - Observed evidence:
    - `git diff src/pubrun/bundle/share_safety.py`:
      ```diff
      @@ -570,7 +570,9 @@ _GITLAB_PAT_RE: Pattern[str] = re.compile(r"(?<![A-Za-z0-9])glpat-[A-Za-z0-9_-]{
      -_PEM_PRIVATE_KEY_RE: Pattern[str] = re.compile(r"-----BEGIN [A-Z0-9 ]*PRIVATE KEY-----")
      +_PEM_PRIVATE_KEY_RE: Pattern[str] = re.compile(
      +    r"-----(?:BEGIN|END) [A-Z0-9 ]*PRIVATE KEY(?: BLOCK)?-----"
      +)
      @@ -1548,6 +1550,19 @@ def _check_manifest_structural(
      +            elif isinstance(env_val, dict) and (
      +                env_val.get("representation") == "hashed"
      +                or env_val.get("hash") is not None
      +                or env_val.get("hash_value") is not None
      +            ):
      +                findings.append(
      +                    ShareSafetyFinding(
      +                        member=member,
      +                        location=f"environment.variables[{idx}]",
      +                        rule_id="unredacted_env_var",
      +                        message="environment variable must not carry a hashed representation or hash digest in a shareable bundle",
      +                    )
      +                )
      @@ -1840,7 +1855,7 @@ def check_bundle_members_share_safe(
                   posix_path = PurePosixPath(member)
      -            basename = posix_path.name
      +            basename = posix_path.name.lower()
                   suffix = posix_path.suffix.lower()
      ```
    - `python3 -m pytest tests/test_bundle_share_safety.py -v -p randomly -o cache_dir=/tmp/pytest_cache_gjtlc8` (exit code `0`, seed `89702383`):
      ```text
      tests/test_bundle_share_safety.py::TestConfigChecksAndRouting::test_case_insensitive_posix_basename_routing PASSED [ 68%]
      tests/test_bundle_share_safety.py::TestConfigChecksAndRouting::test_non_secret_hashed_env_var_rejected PASSED [ 69%]
      tests/test_bundle_share_safety.py::TestHomePathsTokensAndKeys::test_empty_password_uri_credentials_detected_and_redacted_marker_allowed PASSED [ 90%]
      tests/test_bundle_share_safety.py::TestHomePathsTokensAndKeys::test_pem_end_pgp_and_benign_pem_markers PASSED [ 92%]
      ============================== 92 passed in 0.43s ==============================
      ```
  - Result: pass

- [x] V-06 validates E-06
  - Required evidence: Paste `python -m pytest tests/test_bundle_export.py -v -p randomly -o cache_dir=/tmp/pytest_cache_gjtlc8` output with exit code `0`, showing the full-PEM export log, tampered END-only log, empty-password log, uppercase `MANIFEST.JSON` tamper, hashed environment tamper, and `remote_url` regex export cases passing.
  - Observed evidence:
    - `python3 -m pytest tests/test_bundle_export.py -v -p randomly -o cache_dir=/tmp/pytest_cache_gjtlc8` (exit code `0`, seed `2753692880`):
      ```text
      tests/test_bundle_export.py::test_export_redacts_empty_password_uri_in_stdout_log PASSED [  4%]
      tests/test_bundle_export.py::test_export_with_remote_url_sensitive_keys_regex_succeeds_and_validates_schema PASSED [  9%]
      tests/test_bundle_export.py::test_verify_rejects_tampered_hashed_custom_env_var_without_integrity_error PASSED [ 47%]
      tests/test_bundle_export.py::test_verify_rejects_tampered_pem_end_only_stdout_log PASSED [ 52%]
      tests/test_bundle_export.py::test_verify_rejects_tampered_uppercase_manifest_member PASSED [ 57%]
      tests/test_bundle_export.py::test_export_strips_full_pem_private_key_block_from_stdout_log PASSED [ 90%]
      ============================== 21 passed in 2.03s ==============================
      ```
  - Result: pass

- [x] V-07 validates E-07
  - Required evidence: Paste the `git diff docs/manifest.md` hunk. Paste the full output and exit code of all four E-07 commands (targeted pytest, `mypy`, `mypy --platform win32`, and `mypy --platform darwin`), each with exit code `0`. Report any skipped or deselected tests with their reason. State whether the CI matrix ran and, if it did, paste its result.
  - Observed evidence:
    - `git diff docs/manifest.md`:
      ```diff
      @@ -104,7 +104,7 @@ What was run and how.
       | `module_name` | string \| null | Optional. Resolved Python module or package name when executed via `python -m <module>` (for example `"pytest"` or `"mypkg.train"`). |
      -| `inline_code` | string \| null | Optional. Whitespace-collapsed, bounded (up to 200 characters), and redacted preview of inline code passed via `python -c` (replaced with `"[REDACTED]"` if it matches `[redaction].sensitive_keys_regex` when `argv_enabled = true`). |
      +| `inline_code` | string \| null | Optional. Whitespace-collapsed, bounded (up to 200 characters), and redacted preview of inline code passed via `python -c`. When `argv_enabled = true`, the snippet is replaced with `"[REDACTED]"` if it matches `[redaction].sensitive_keys_regex`, and embedded URI credentials and API key values are redacted by the same value heuristics as `argv`. |
      ```
    - `python3 -m pytest tests/test_redaction.py tests/test_invocation.py tests/test_capture.py tests/test_bundle_redact.py tests/test_bundle_share_safety.py tests/test_bundle_export.py tests/test_security_hardening.py -p randomly -o cache_dir=/tmp/pytest_cache_gjtlc8` (exit code `0`, seed `2452673106`, 0 skipped, 0 deselected):
      ```text
      collected 266 items

      tests/test_bundle_redact.py .................                            [  6%]
      tests/test_bundle_export.py .....................                        [ 14%]
      tests/test_invocation.py .............................                   [ 25%]
      tests/test_redaction.py ................................................ [ 43%]
      ......                                                                   [ 45%]
      tests/test_bundle_share_safety.py ...................................... [ 59%]
      ......................................................                   [ 80%]
      tests/test_security_hardening.py ........                                [ 83%]
      tests/test_capture.py .............................................      [100%]

      ============================= 266 passed in 8.33s ==============================
      ```
    - `mypy` (exit code `0`): `Success: no issues found in 92 source files`
    - `mypy --platform win32` (exit code `0`): `Success: no issues found in 92 source files`
    - `mypy --platform darwin` (exit code `0`): `Success: no issues found in 92 source files`
    - `aw suite` full repository suite (exit code `0`, 0 skipped, 0 deselected): `3479 passed in 237.17s (0:03:57)`
    - CI matrix: not run (no push was requested; local Linux validation only, per execution contract).
  - Result: pass

## Approval and execution gate

- Size assessment: exception
- Cohesion rationale: 7 E-items and 12 Scope-Paths exceed the 5 and 8 guidance (`IPD-Z603` advisories). Each E-item edits one source file and its test file, and the plan has one subject: the eight secret-leak defects that orchestrator `u658v4` assigns to this plan as one row (Order 03). E-01's regexes are imported by E-04 and E-05, so splitting capture from bundle would make one plan's fix half-land in the other's modules. Splitting would also add Set members and change the orchestrator's child table, which this plan cannot do. A capture-side (E-01 to E-03) and bundle-side (E-04 to E-06) split remains a valid alternative if the human prefers it.

Execution contract (applies once a human approves):
1. **Open questions gate:** All open questions are resolved (zero open questions). This plan has no prerequisite plans. Read the `piuxhc`, `wr3nlm`, and `lmu6rh` note under Project conventions before editing.
2. **Scope fence:** Declared scope is the twelve paths in `- Scope-Paths:`. If another path must be edited to complete the task correctly, make the edit and justify it with `--scope-reason` at finalization, and acknowledge any declared but unmodified path with `--scope-ack`. If a planned assertion fails because the code behaves differently than this plan states, record the observed behavior in the V-item and report it rather than weakening the test.
3. **Honesty rule:** Paste the actual command output in every `V-*` `Observed evidence:` field. Never claim that tests passed without running them, and report skipped tests as skipped.
4. **Path-scoped commits:** Commit only this plan's changed files with `aw commit gjtlc8 -- <paths>`. Never use `git add -A`, never commit unrelated files, and never push without an explicit human request.
5. **Lifecycle transition:** After every `E-*` item is `performed`, every `V-*` item is `pass`, and `aw ipd lint --phase pre-transition` passes: in a managed lane, report the completed work and evidence so the runner finalizes the transition; in a direct execution outside a managed lane, run `aw ipd finalize gjtlc8`.
