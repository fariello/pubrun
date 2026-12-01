# IPD: Fix URI, home-path, header, and skip-key redaction and share-safety bypasses

- Date: 2026-11-30
- Kind: child
- Concern: bugs
- Scope: whole project (pubrun)
- Scope-Paths: src/pubrun/capture/redaction.py, src/pubrun/bundle/share_safety.py, src/pubrun/bundle/redact.py, src/pubrun/bundle/export.py, tests/test_redaction.py, tests/test_bundle_share_safety.py, tests/test_bundle_redact.py, tests/test_bundle_export.py
- Item-Dependencies: none
- Status: to-review
- Work-Kind: bug
- Priority: high
- Set: a1130-bugs
- Order: 4
- Highest E allocated: 05
- Author: OpenCode Claude Opus 5.5
- Id: xksu8b

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md` (`.agents/workflows/technical-writing/technical-writing.md` in a legacy-layout install), including requirement 12 (diagrams).

## Workflow history

- 2026-12-01 to-review (aw set): status set to to-review
- 2026-11-30 /assess bugs (OpenCode Claude Opus 5.5): assessed; proposed 4 changes

## Goal

pubrun redacts secrets twice. At capture time, `src/pubrun/capture/redaction.py` rewrites argv, environment values, and error messages before they reach `manifest.json`. At export time, `pubrun bundle` (`src/pubrun/bundle/redact.py`) scrubs every member again, and a fail-closed share-safety gate (`src/pubrun/bundle/share_safety.py`) refuses to write the archive if any leak remains. The redactor and the gate share the same regexes, so a regex hole lets a leak through both and the bundle is still reported as share-safe. This plan fixes four such holes, each reproduced at HEAD `2d7c8c3`:

1. `BUG-14` (High): a URI password containing an unencoded `@` is only partly redacted, and the gate accepts the remainder. Measured: capture-time argv `postgres://admin:s3cr@tP4ss@db.example.com:5432/prod` becomes `postgres://admin:[REDACTED]@tP4ss@db.example.com:5432/prod`; the bundle scrub then writes `postgres://<redacted>@tP4ss@...` and `pubrun bundle` reports `[ OK ] Exported share-safe bundle`. `_DIAG_URI_USERPASS_RE` ends the password at the first `@`; `urllib.parse.urlsplit` splits userinfo at the last `@` and reads the password as `s3cr@tP4ss`.
2. `BUG-15` (High): a home directory whose name contains a space, a non-ASCII letter, `@`, or `+` is redacted only up to that character. Measured through `export_bundle`: `_win_home("John Smith") + "\Documents\thesis"` became `<redacted> Smith\Documents\thesis`; `_linux_home("josé") + "/proj/x.csv"` became `<redacted>é/proj/x.csv`, and the identity needle derived from it was the truncated `_linux_home("jos")`. (Home paths in this plan are written with the `_linux_home(user)` and `_win_home(user)` helpers that `tests/test_bundle_redact.py` and `tests/test_bundle_share_safety.py` already define, so no literal home path appears in the plan or the new tests; `_fake_tok` and string concatenation play the same role for credentials.) `_HOME_PATH_RE` matches the POSIX user segment with `[A-Za-z0-9._-]+` and the Windows one with `[^/\\\"\s]+`.
3. `BUG-16` (Medium): `Authorization: Basic <credential>` and other `Header: value` secrets are never redacted from argv or bundles. Measured: `redact_argv(["curl", "-H", "X-Api-Key: SECRET123abc"])` returns the argument unchanged, and `format_safe_error_detail(RuntimeError("Authorization: Basic dXNlcjpwYXNzd29yZA=="))` returns `Authorization: [REDACTED] dXNlcjpwYXNzd29yZA==`, masking the scheme word and keeping the credential. `_BEARER_TOKEN_RE` needs whitespace right after `auth`, and `redact_argv` has no `key: value` rule.
4. `BUG-17` (Medium): the bundle redactor and gate skip the bare username/hostname scan for any string under a key named `source`, `reason`, `kind`, `mode`, `role`, and about 40 other names, in every document. Measured through `export_bundle`: `extensions.mylab.source = "alice@compute-07"` and an annotation payload `{"source": "alice on compute-07"}` were exported unchanged, with `alice` and `compute-07` as known identity needles. `_is_scrub_skip_key` ignores `in_schema_object`, although the skip list is documented as schema-enum keys.

```mermaid
flowchart LR
    C["capture: redact_argv, redact_env_vars, format_safe_error_detail (E-01 URI, E-03 header)"] --> M["manifest.json, events.jsonl, logs"]
    M --> S["bundle scrub: _scrub_string, _scrub_json_tree (E-01, E-02 home path, E-03, E-04 skip keys)"]
    S --> G{"share-safety gate: _scan_string_rules (same regexes)"}
    G -->|"no finding"| Z["archive written"]
    G -->|"finding"| X["BundleShareSafetyError, zero bytes written"]
```

## Detailed Implementation Checklist (TODO)

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: write for a modest executor that cannot hold much in its head. Each E-item is one step (one concern, about one file, executable in one focused pass) and its V-item names each unit it covers with its own check; a plan stays at about 5 E-items and 8 work Scope-Paths, else split it into more child plans (guidance, `IPD-Z603`). Accepted execution states: blocked, failed, pending, performed; terminal gate demands 'performed'.

Test rule for every E-item: tests call the public redaction and share-safety functions (`redact_argv`, `redact_env_vars`, `format_safe_error_detail`, `redact_text_for_bundle`, `redact_manifest_for_bundle`, `redact_events_jsonl_for_bundle`, `redact_json_document_for_bundle`, `check_text_share_safe`, `check_json_document_share_safe`) or run `export_bundle`, and assert on the returned text, report, or archive members. No test may read production source. Each test below states the value HEAD produces, so it must fail before the fix. Test secrets are fake literals.

### Task group 1: URI userinfo and home paths (`BUG-14`, `BUG-15`)

- [ ] E-01 Split URI userinfo at the last `@` in `_DIAG_URI_USERPASS_RE` and `_DIAG_URI_TOKEN_RE` in `src/pubrun/capture/redaction.py` (`BUG-14`), with tests in `tests/test_redaction.py`, `tests/test_bundle_share_safety.py`, and `tests/test_bundle_export.py`.
  - Depends on: none
  - Change 1: replace the two patterns with forms whose userinfo runs greedily to the last `@` inside the authority and whose host excludes `@`, `?`, and `#`. The forms below were checked against the assessment cases:
    - `_DIAG_URI_USERPASS_RE = re.compile(r"(?<![a-zA-Z0-9+.-])([a-zA-Z0-9+.-]+)://([^\s/:@]*):([^\s/?#]+)@([^\s/?#@]+)")`
    - `_DIAG_URI_TOKEN_RE = re.compile(r"(?<![a-zA-Z0-9+.-])([a-zA-Z0-9+.-]+)://([^\s/:?#]+):?@([^\s/?#@]+)")`
    - Group numbers stay the same, so every caller (`_redact_value_string_heuristics`, `_redact_diagnostic_message`, `bundle/redact.py` `_scrub_string`, and `bundle/share_safety.py` `_has_unsafe_uri_credentials` and `_is_safe_git_remote_url_value`) keeps working without edits.
  - Change 2: the gate now fails closed on a half-redacted leftover with no extra code. In `postgres://<redacted>@tP4ss@db/x`, the token pattern reads the userinfo as `<redacted>@tP4ss`, which is not a redaction marker, so `_has_unsafe_uri_credentials` returns True. Keep that function's logic and add a comment stating it relies on this.
  - Tests to add:
    - `tests/test_redaction.py`: `redact_argv(["tool", "--url", "postgres://admin:s3cr@tP4ss@db.example.com:5432/prod"])[2] == "postgres://admin:[REDACTED]@db.example.com:5432/prod"`. HEAD: `...:[REDACTED]@tP4ss@db.example.com:5432/prod`. Also `redis://:pa@ss@cache:6379/0` gives `redis://:[REDACTED]@cache:6379/0`, and `https://tok@en@host/x` gives `https://[REDACTED]@host/x` (HEAD: `https://[REDACTED]@en@host/x`). `format_safe_error_detail(RuntimeError("connect failed for postgres://u:s3cr@tP4ss@h/db"))` contains no `tP4ss`.
    - `tests/test_bundle_share_safety.py`: `check_text_share_safe("postgres://<redacted>@tP4ss@db/x").safe is False` with a `uri_credentials` finding, and `check_text_share_safe("postgres://admin:[REDACTED]@tP4ss@db/x").safe is False`. HEAD: `True` for both.
    - `tests/test_bundle_export.py`: a run whose `run.run_label` is `"etl from postgresql://etl_user:Spr1ng@2026!x@db.example.org/warehouse"` exports with `share_safe is True`, and the archived `manifest.json` contains neither `2026!x` nor `Spr1ng`. HEAD: the archive contains `<redacted>@2026!x@db.example.org`.
  - Expected outcome: the new tests pass, and `test_uri_token_in_argv_positional`, `test_tokens_and_uri_credentials_detected`, `test_fully_redacted_uri_credentials_allowed_in_non_git_strings`, `test_empty_password_uri_credentials_detected_and_redacted_marker_allowed`, and `test_export_redacts_empty_password_uri_in_stdout_log` still pass.
  - Execution state: pending

- [ ] E-02 Match the whole user-directory segment in `_HOME_PATH_RE` in `src/pubrun/bundle/share_safety.py` (`BUG-15`), with tests in `tests/test_bundle_redact.py`, `tests/test_bundle_share_safety.py`, and `tests/test_bundle_export.py`.
  - Depends on: E-01
  - Change 1: build the segment from a word class that excludes whitespace, path separators, quotes, and shell or JSON punctuation, and allow single spaces inside the segment only when the spaced name runs to a separator, a quote, or the end of the string. The form below was checked against every assessment case and against the existing `TestHomePathsTokensAndKeys` payloads, and runs in under 10 ms on a 40 000-character adversarial string:
    - `_HOME_SEG_WORD = r"(?:[^\s/\\\"'`:;,|<>=()\[\]{}\x00-\x1f]|'(?=[^\W_]))+"` (an apostrophe counts only when a letter or digit follows, so `o'brien` matches and a closing `'` does not)
    - `_HOME_SEG = rf"(?:{_HOME_SEG_WORD}(?: {_HOME_SEG_WORD})*(?=[/\\\"']|$)|{_HOME_SEG_WORD})"`
    - `_HOME_PATH_RE = re.compile(rf"(?:/home|/Users)/{_HOME_SEG}|[A-Za-z]:(?:\\+|/)[Uu]sers(?:\\+|/){_HOME_SEG}")`
    - Measured results: `_win_home("John Smith") + "\Documents\thesis"` gives `<redacted>\Documents\thesis`; `_linux_home("josé") + "/proj/x.csv"`, `/home/alice@corp.example.com/x.csv`, and `/home/alice+lab/x` give `<redacted>/...`; `cp /home/alice /tmp/x` gives `cp <redacted> /tmp/x`; `--db '/home/alice' --x` keeps both quotes.
  - Change 2: `_extract_home_prefixes_from_string` already uses `_HOME_PATH_RE`, so the identity needles become the full home (`_linux_home("josé")`, `_win_home("John Smith")`) with no further edit.
  - Tests to add:
    - `tests/test_bundle_redact.py`: `redact_text_for_bundle("results in " + _win_home("John Smith") + "\\Documents\\thesis\n")` contains no `Smith`; parametrized over `_linux_home("josé") + "/proj/x.csv"`, `/home/alice@corp.example.com/x.csv`, and `/home/alice+lab/x`, `redact_json_document_for_bundle({"note": p})["note"]` starts with `<redacted>/` and contains none of `é`, `corp.example.com`, `+lab`. HEAD: `<redacted> Smith\...`, `<redacted>é/...`, `<redacted>@corp...`, `<redacted>+lab/x`.
    - `tests/test_bundle_share_safety.py`: `IdentityContext.from_manifest_and_runtime(m, include_runtime=False).home_dirs` contains `_linux_home("josé")` when `m` is `_safe_manifest()` with `invocation.working_directory.path` set to `_linux_home("josé") + "/proj"`. HEAD: only the truncated `_linux_home("jos")`.
    - `tests/test_bundle_export.py`: a run whose `run.run_label` is `"results in " + _win_home("John Smith") + "\\Documents\\thesis"` exports with `share_safe is True`, and no archive member contains `Smith`. HEAD: the archived `run_label` is `results in <redacted> Smith\\Documents\\thesis`.
  - Expected outcome: the new tests pass, and `test_home_paths_detected_in_json_and_text`, `test_identity_extraction_merge_and_degenerate_filtering`, and the `home_path_then_extra_literal` case of `TestScrubStringCharacterization` still pass.
  - Execution state: pending

### Task group 2: Header secrets and identity skip keys (`BUG-16`, `BUG-17`)

- [ ] E-03 Redact `Authorization:` header credentials and secret `key: value` argv entries in `src/pubrun/capture/redaction.py`, and detect them in the bundle scrub and gate (`BUG-16`), with tests in `tests/test_redaction.py`, `tests/test_bundle_redact.py`, and `tests/test_bundle_share_safety.py`.
  - Depends on: E-01
  - Change 1 (`redaction.py`): add `_AUTH_HEADER_RE = re.compile(r"(?i)(?<![A-Za-z0-9_-])((?:proxy-)?authorization\s*:\s*)(?:(basic|bearer|digest|token|negotiate|ntlm)\s+)?(?!(?:basic|bearer|digest|token|negotiate|ntlm)(?:\s|$))([^\s\"',;\[<]\S*)")`. Apply it in `_redact_value_string_heuristics` before `_BEARER_TOKEN_RE`, replacing group 3 with `[REDACTED]` and keeping groups 1 and 2, so `Authorization: Basic X` becomes `Authorization: Basic [REDACTED]`. A credential that already starts with a marker (`[REDACTED]`, `<redacted>`) does not match. Measured: `authorization:rawtoken123` becomes `authorization:[REDACTED]`.
  - Change 2 (`redaction.py`, `redact_argv`): in the whitespace-bearing branch, after `_DIAG_KV_EQ_RE`, also substitute `_DIAG_KV_COLON_RE` with the same secret-key test, so `X-Api-Key: SECRET123abc` becomes `X-Api-Key: [REDACTED]` and `a b password: hunter2` becomes `a b password: [REDACTED]`.
  - Change 3 (`redaction.py`): in both `_replace_kv` callbacks used with `_DIAG_KV_COLON_RE` (in `redact_argv` and `_redact_diagnostic_message`), return the match unchanged when the key matches `(?i)^(?:proxy-)?authorization$`. `_AUTH_HEADER_RE` owns those keys, and without this guard the colon rule replaces the scheme word with `[REDACTED]`.
  - Change 4 (`bundle/redact.py` `_scrub_string` step 2 and `bundle/share_safety.py` `_scan_string_rules`): import `_AUTH_HEADER_RE` beside `_BEARER_TOKEN_RE`. The scrub redacts group 3 marker-safely, counted under `tokens`; the gate reports a match with the existing `bearer_token` rule id and message, so no new rule id is introduced.
  - Tests to add:
    - In these tests `<cred>` stands for a credential built at runtime, `cred = "Zm9v" + "OmJhcg=="` (base64 of `foo:bar`), so the test file holds no literal secret.
    - `tests/test_redaction.py`: `redact_argv(["curl", "-H", "Authorization: Basic " + cred, "https://x"])[2] == "Authorization: Basic [REDACTED]"`; `["curl", "-H", "X-Api-Key: SECRET123abc"]` gives `X-Api-Key: [REDACTED]`; `["curl", "-H", "PRIVATE-TOKEN: " + _fake_tok("glpat-")]` gives `PRIVATE-TOKEN: [REDACTED]`; `["tool", "a b password: hunter2"]` gives `a b password: [REDACTED]`. HEAD: each is unchanged. `format_safe_error_detail(RuntimeError("Authorization: Basic <cred>"))` equals `RuntimeError: Authorization: Basic [REDACTED]`. HEAD: `RuntimeError: Authorization: [REDACTED] <cred>`. `redact_env_vars({"HDR": "Proxy-Authorization: Basic <cred>"})` stores `Proxy-Authorization: Basic [REDACTED]`.
    - `tests/test_bundle_redact.py`: `redact_text_for_bundle("curl -H 'Authorization: Basic <cred>'\n")` contains no `<cred>`. HEAD: contains it.
    - `tests/test_bundle_share_safety.py`: `check_text_share_safe("curl -H 'Authorization: Basic <cred>'").safe is False` with a `bearer_token` finding, and `check_text_share_safe("Authorization: Basic [REDACTED]").safe is True`. HEAD: `True` for the first.
  - Expected outcome: the new tests pass, and `test_classic_sk_and_bearer_in_env_values` (expects `Bearer [REDACTED]`), `tests/test_hook_ownership_rollback.py` `test_redacts_secrets`, and the `bearer_token` case of `test_tokens_and_uri_credentials_detected` still pass.
  - Execution state: pending

- [ ] E-04 Honor `in_schema_object` in `_is_scrub_skip_key` in `src/pubrun/bundle/share_safety.py`, thread it through both walkers, and treat `reconciliation.json` as a schema document (`BUG-17`), with tests in `tests/test_bundle_redact.py`, `tests/test_bundle_share_safety.py`, and `tests/test_bundle_export.py`.
  - Depends on: E-03
  - Change 1 (`share_safety.py`): change the signature to `_is_scrub_skip_key(key, parent_key=None, *, in_schema_object: bool)` and return False at once when `in_schema_object` is False. The contextual `status` under `capture_state` and `commit` under `git` rules stay inside the schema case.
  - Change 2: pass the flag at all four call sites. In the dict loops (`bundle/redact.py` `_scrub_json_tree` and `share_safety.py` `_walk_json_value`), pass the containing dict's `in_schema_object` for a direct string value; in the string branch at the top of each walker, pass the `in_schema_object` the walker received. A string anywhere under `extensions`, `metadata`, `change_details`, `access_observations`, or `hash_stats` (the `_FREEFORM_DICT_KEYS`), and every string in `events.jsonl`, is therefore scanned for bare usernames and hostnames.
  - Change 3: `reconciliation.json` has a fixed schema (`schemas/reconciliation.schema.json`) whose root `reason` is a validated token. Add `"evidence"` (the adapter-specific free object) to `_FREEFORM_DICT_KEYS`; add a keyword `schema_document: bool = False` to `redact_json_document_for_bundle` that passes `in_schema_object=schema_document`; pass `schema_document=True` from `bundle/export.py` where it redacts the reconciliation document; and add `"reconciliation.json"` to the `is_schema_doc` basenames in `check_bundle_members_share_safe`. `"evidence"` is not a key in `schemas/manifest.schema.json`, so manifest handling is unchanged.
  - Tests to add (with `ctx = IdentityContext(usernames=("alice",), hostnames=("compute-07",))`):
    - `tests/test_bundle_redact.py`: `redact_events_jsonl_for_bundle('{"type": "annotation", "name": "note", "payload": {"source": "alice on compute-07", "kind": "alice"}}\n', identity=ctx)` contains neither needle. HEAD: both. `redact_json_document_for_bundle({"schema_version": "1.0", "reason": "completed", "evidence": {"reason": "held by alice on compute-07"}}, identity=ctx, schema_document=True)` keeps the root `reason` and leaves neither needle in `evidence.reason`. Redacting a manifest from the `_rich_unredacted_manifest()` helper with `extensions = {"mylab": {"source": "alice@compute-07", "mode": "compute-07.hpc.example.edu"}}` leaves neither needle in `extensions`. HEAD: both kept.
    - `tests/test_bundle_redact.py` (guard): with `IdentityContext(usernames=("imported",))`, a manifest whose `packages.mode` is `"imported-only"` is exported with `packages.mode == "imported-only"` and still validates against `schemas/manifest.schema.json`. This passes at HEAD and must keep passing.
    - `tests/test_bundle_share_safety.py`: `check_json_document_share_safe({"payload": {"source": "alice on compute-07"}}, identity=ctx).safe is False`. HEAD: `True`.
    - `tests/test_bundle_export.py`: a run whose manifest carries `extensions = {"mylab": {"source": "alice@compute-07.hpc.example.edu"}}` (the helper's default username and hostname) exports with `share_safe is True`, and the archived `manifest.json` `extensions` contains neither `alice` nor `compute-07`. HEAD: kept verbatim.
  - Expected outcome: the new tests pass, and `test_short_or_enum_colliding_usernames_do_not_false_positive`, `test_identity_detected_across_all_member_types`, and `test_single_run_export_and_verify_roundtrip` (which exports a reconciliation document) still pass.
  - Execution state: pending

### Task group 3: Child validation

- [ ] E-05 Run the affected test files and three-platform `mypy`.
  - Depends on: E-01, E-02, E-03, E-04
  - Commands: `python -m pytest tests/test_redaction.py tests/test_bundle_share_safety.py tests/test_bundle_redact.py tests/test_bundle_export.py tests/test_bundle_cli.py tests/test_bundle_rocrate.py tests/test_hook_ownership_rollback.py -v --no-cov -p randomly`, then `mypy`, `mypy --platform win32`, and `mypy --platform darwin`.
  - Expected outcome: every command exits `0`.
  - Execution state: pending

## Project conventions discovered (Step 0)

- `pyproject.toml` sets `addopts = "-p no:randomly"`; CI runs `pytest tests/ -v -p randomly --cov=src --cov-report=term-missing --cov-fail-under=82` on Python 3.8 to 3.14 and three operating systems. Targeted commands here add `--no-cov -p randomly`.
- `bundle/redact.py` and `bundle/share_safety.py` import `_DIAG_URI_USERPASS_RE`, `_DIAG_URI_TOKEN_RE`, and `_BEARER_TOKEN_RE` from `capture/redaction.py`, and `redact.py` imports `_HOME_PATH_RE` and `_is_scrub_skip_key` from `share_safety.py`, so the redactor and the gate change together.
- The gate splits strings on redaction markers (`_MARKER_SPLIT_RE`) before scanning, so a new pattern must never match a marker; E-03's credential class excludes `[` and `<` for that reason.
- `AGENTS.md` forbids tests that read production source; tests that hold secrets use fake literals, as `_fake_tok` does.
- Cite code by SYMBOL (`module.function`) or by a quoted content string, with a line number only appended to one of those and never alone: an offset expires before this plan executes (advisory `IPD-C801`).

## Findings

| ID | Severity | Remediation Risk (Axis) | Persona | Symbol & Summary |
|---|---|---|---|---|
| BUG-14 | High | Medium (Functionality) | Data Integrity | `src/pubrun/capture/redaction.py` (`_DIAG_URI_USERPASS_RE`, `_DIAG_URI_TOKEN_RE`), shared by `bundle/redact.py` and `bundle/share_safety.py`: a password with `@` is partly redacted and the gate accepts it. Reproduced at HEAD through `pubrun bundle`. |
| BUG-15 | High | Low (Functionality) | Data Integrity | `src/pubrun/bundle/share_safety.py` (`_HOME_PATH_RE`): home names with a space, non-ASCII letter, `@`, or `+` are cut short, leaving the rest in the bundle. Reproduced at HEAD through `export_bundle`. |
| BUG-16 | Medium | Low (Functionality) | QA Engineer | `src/pubrun/capture/redaction.py` (`_BEARER_TOKEN_RE`, `redact_argv`, `_redact_diagnostic_message`): `Authorization:` header and `key: value` secrets are not redacted, and diagnostics mask the scheme word. Reproduced at HEAD. |
| BUG-17 | Medium | Low (Functionality) | Software Engineer | `src/pubrun/bundle/share_safety.py` (`_is_scrub_skip_key`): the schema-enum skip list applies in free-form objects and events, so bare usernames and hostnames ship. Reproduced at HEAD through `export_bundle`. |

## Proposed changes (ordered, validatable)

1. **`src/pubrun/capture/redaction.py` (E-01, Remediation Risk: Medium, Functionality):** split URI userinfo at the last `@` in both shared regexes, which also makes the gate fail closed on half-redacted leftovers.
2. **`src/pubrun/bundle/share_safety.py` (E-02, Remediation Risk: Low, Functionality):** match the whole user-directory segment, including spaced names that run to a separator.
3. **`src/pubrun/capture/redaction.py`, `src/pubrun/bundle/redact.py`, `src/pubrun/bundle/share_safety.py` (E-03, Remediation Risk: Low, Functionality):** add an `Authorization:` header rule and a secret `key: value` argv rule, and detect header credentials in the gate.
4. **`src/pubrun/bundle/share_safety.py`, `src/pubrun/bundle/redact.py`, `src/pubrun/bundle/export.py` (E-04, Remediation Risk: Low, Functionality):** honor `in_schema_object` in the skip check and treat `reconciliation.json` as a schema document with a free `evidence` object.

## Deferred / out of scope (with reason)

- `CHANGELOG.md` is not edited here.
  - Carrier-Declined: the release-notes workflow drafts changelog entries from the executed changes at release time.
- A raw `/` inside a URI password (`postgres://admin:pa/ss@db/prod`) stays unredacted.
  - Carrier-Declined: RFC 3986 forbids it and `urllib.parse.urlsplit` does not parse it as a password either; a gate rule broad enough to catch it would also refuse ordinary URLs with a port and an `@` in the path, such as `https://host:443/@user`.
- A header written with no space after the colon in a single argv token without whitespace (`X-Api-Key:SECRET`) is not covered by the E-03 colon rule, which runs only on whitespace-bearing arguments.
  - Carrier-Declined: no reproduction was made, and extending the rule to every colon-bearing token would redact `host:port` and `module:function` arguments.

## Scope check

- Over-scope: none. `bundle/export.py` changes one call to pass `schema_document=True`.
- Under-scope: none. `tests/test_bundle_cli.py`, `tests/test_bundle_rocrate.py`, and `tests/test_hook_ownership_rollback.py` are run by E-05 but not edited.

## Required tests / validation

- `tests/test_redaction.py`: the E-01 and E-03 tests.
- `tests/test_bundle_share_safety.py`: the E-01, E-02, E-03, and E-04 tests.
- `tests/test_bundle_redact.py`: the E-02, E-03, and E-04 tests.
- `tests/test_bundle_export.py`: the E-01, E-02, and E-04 export tests.
- E-05: the seven-file `pytest` run, `mypy`, `mypy --platform win32`, and `mypy --platform darwin`.

## Spec / documentation sync

- No documentation edit is needed. `docs/architecture.md` (Section 19, Redaction Model) and `docs/manifest.md` (`message` row) already promise redaction of URI credentials, bearer and auth tokens, `key: value` secrets, and home paths; these fixes make the code meet that text.
- No `.spec.md`, schema, CLI option, or config key changes.

## Open questions

None.

## Validation and cross-check (verify before reporting done)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'. Runtime-demonstration reachability rule: for each `V-*` item demanding the software be observed acting (such as a run, a dispatch, or a transition), as distinct from items demanding a diff, a file's content, or a test result, which are reachable by construction, name the code path that produces the observation or the sibling `E-*` that creates it, else the demand is UNDER-SCOPE.

- [ ] V-01 validates E-01
  - Required evidence: Paste the `git diff src/pubrun/capture/redaction.py` hunk for the two URI regexes. Paste `python -m pytest tests/test_redaction.py tests/test_bundle_share_safety.py tests/test_bundle_export.py -v --no-cov -p randomly` output with exit code `0`, showing the new `@`-in-password tests and the five existing tests named in E-01 passing.
  - Observed evidence:
  - Result: pending

- [ ] V-02 validates E-02
  - Required evidence: Paste the `git diff` hunk for `_HOME_PATH_RE` in `src/pubrun/bundle/share_safety.py`. Paste `pytest` output with exit code `0`, showing the spaced, non-ASCII, `@`, and `+` home-path tests, the identity needle test, the export test, and the three existing tests named in E-02 passing.
  - Observed evidence:
  - Result: pending

- [ ] V-03 validates E-03
  - Required evidence: Paste the `git diff` hunks adding `_AUTH_HEADER_RE`, the colon rule in `redact_argv`, the `authorization` guard in both `_replace_kv` callbacks, and the scrub and gate uses in `bundle/redact.py` and `bundle/share_safety.py`. Paste `pytest` output with exit code `0`, showing the header and `key: value` tests and the three existing tests named in E-03 passing.
  - Observed evidence:
  - Result: pending

- [ ] V-04 validates E-04
  - Required evidence: Paste the `git diff` hunks for `_is_scrub_skip_key`, its four call sites, `_FREEFORM_DICT_KEYS`, the `schema_document` keyword, the `bundle/export.py` call, and `is_schema_doc`. Paste `pytest` output with exit code `0`, showing the events, extensions, reconciliation, and `packages.mode` guard tests and the three existing tests named in E-04 passing.
  - Observed evidence:
  - Result: pending

- [ ] V-05 validates E-05
  - Required evidence: Paste the output and exit code of every E-05 command: the seven-file `pytest` run (exit `0`) and each `mypy` run (`Success: no issues found`).
  - Observed evidence:
  - Result: pending

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

Execution contract (applies once a human approves):
1. **Open questions gate:** All open questions are resolved (zero open questions). This plan has no prerequisite plans.
2. **Scope fence:** Declared scope is the eight paths in `- Scope-Paths:`. If another path must be edited to complete the task correctly, make the edit and justify it with `--scope-reason` at finalization, and acknowledge any declared but unmodified path with `--scope-ack`. If a planned assertion fails because the code behaves differently than this plan states, record the observed behavior in the V-item and report it rather than weakening the test.
3. **Honesty rule:** Paste the actual command output in every `V-*` `Observed evidence:` field. Never claim that tests passed without running them, and report skipped tests as skipped.
4. **Path-scoped commits:** Commit only this plan's changed files with `aw commit xksu8b -- <paths>`. Never use `git add -A`, never commit unrelated files, and never push without an explicit human request.
5. **Lifecycle transition:** After every `E-*` item is `performed`, every `V-*` item is `pass`, and `aw ipd lint --phase pre-transition` passes: in a managed lane, report the completed work and evidence so the runner finalizes the transition; in a direct execution outside a managed lane, run `aw ipd finalize xksu8b`.
