# IPD: Fix URI, home-path, header, and skip-key redaction and share-safety bypasses

- Date: 2026-11-30
- Kind: child
- Concern: bugs
- Scope: whole project (pubrun)
- Scope-Paths: src/pubrun/capture/redaction.py, src/pubrun/bundle/share_safety.py, src/pubrun/bundle/redact.py, src/pubrun/bundle/export.py, tests/test_redaction.py, tests/test_bundle_share_safety.py, tests/test_bundle_redact.py, tests/test_bundle_export.py
- Item-Dependencies: none
- Status: executed
- Readiness: go-pending-approval
- Review-Depth: complex
- Work-Kind: bug
- Priority: high
- Set: a1130-bugs
- Order: 4
- Highest E allocated: 05
- Author: OpenCode Claude Opus 5.5
- Id: xksu8b

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md`, including requirement 12 (diagrams).

## Workflow history

- 2026-12-01 executed (aw agy run model=Gemini-4-Neon-High): aw agy run self-finalize: xksu8b verified (set a1130-bugs, attempt 1).
- 2026-12-01 approved (aw set): status set to approved
- 2026-12-01 /plan-review (Antigravity / Gemini 4 Neon (High)): APPROVE WITH REVISIONS APPLIED; PR-001..PR-006
- 2026-12-01 to-review (aw set): status set to to-review
- 2026-11-30 /assess bugs (OpenCode Claude Opus 5.5): assessed; proposed 4 changes

## Goal

pubrun redacts secrets twice. At capture time, `src/pubrun/capture/redaction.py` rewrites argv, environment values, and error messages before they reach `manifest.json` (JavaScript Object Notation (JSON)). At export time, `pubrun bundle` (`src/pubrun/bundle/redact.py`) scrubs every member again, and a fail-closed share-safety gate (`src/pubrun/bundle/share_safety.py`) refuses to write the archive if any leak remains. The redactor and the gate share the same regular expressions, so a regex hole lets a leak through both and the bundle is still reported as share-safe. This plan fixes four such holes, each reproduced at HEAD `2d7c8c3`:

1. `BUG-14` (High): a Uniform Resource Identifier (URI) password containing an unencoded `@` is only partly redacted, and the gate accepts the remainder. Measured: capture-time argv `postgres://admin:s3cr@tP4ss@db.example.com:5432/prod` becomes `postgres://admin:[REDACTED]@tP4ss@db.example.com:5432/prod`; the bundle scrub then writes `postgres://<redacted>@tP4ss@...` and `pubrun bundle` reports `[ OK ] Exported share-safe bundle`. `src/pubrun/capture/redaction.py::_DIAG_URI_USERPASS_RE` ends the password at the first `@`; `urllib.parse.urlsplit` splits userinfo at the last `@` and reads the password as `s3cr@tP4ss`. Email-as-username URIs (`postgres://alice@corp.com:s3cr@tP4ss@db.example.com:5432/prod`) and leftovers containing `:` (`postgres://<redacted>@foo:bar@db/x`) trigger the same authority-splitting gap unless both patterns match through the final `@` in the authority.
2. `BUG-15` (High): a home directory whose name contains a space, a non-American Standard Code for Information Interchange (ASCII) letter, `@`, or `+` is redacted only up to that character. Measured through `src/pubrun/bundle/export.py::export_bundle`: `_win_home("John Smith") + "\\Documents\\thesis"` became `<redacted> Smith\Documents\thesis`; `_linux_home("josé") + "/proj/x.csv"` became `<redacted>é/proj/x.csv`, and the identity needle derived from it was the truncated `_linux_home("jos")`. (Home paths in this plan are written with the `_linux_home(user)` and `_win_home(user)` helpers that `tests/test_bundle_redact.py` and `tests/test_bundle_share_safety.py` already define, so no literal home path appears in the plan or the new tests; `_fake_tok` in bundle tests and string concatenation play the same role for credentials.) `src/pubrun/bundle/share_safety.py::_HOME_PATH_RE` matches the Portable Operating System Interface (POSIX) user segment with `[A-Za-z0-9._-]+` and the Windows segment with `[^/\\\"\s]+`.
3. `BUG-16` (Medium): `Authorization: Basic <credential>` and other `Header: value` secrets are never redacted from argv or bundles. Measured: `src/pubrun/capture/redaction.py::redact_argv(["curl", "-H", "X-Api-Key: SECRET123abc"])` returns the argument unchanged, and `src/pubrun/capture/redaction.py::format_safe_error_detail(RuntimeError("Authorization: Basic dXNlcjpwYXNzd29yZA=="))` returns `Authorization: [REDACTED] dXNlcjpwYXNzd29yZA==`, masking the scheme word and keeping the credential. `src/pubrun/capture/redaction.py::_BEARER_TOKEN_RE` needs whitespace right after `auth`, and `redact_argv` has no `key: value` rule.
4. `BUG-17` (Medium): the bundle redactor and gate skip the bare username and hostname scan for any string under a key named `source`, `reason`, `kind`, `mode`, `role`, and about 40 other names, in every document. Measured through `export_bundle`: `extensions.mylab.source = "alice@compute-07"` and an annotation payload `{"source": "alice on compute-07"}` were exported unchanged, with `alice` and `compute-07` as known identity needles. `src/pubrun/bundle/share_safety.py::_is_scrub_skip_key` ignores `in_schema_object`, although the skip list is documented as schema-enum keys.

```mermaid
flowchart LR
    C["capture: redact_argv, redact_env_vars, format_safe_error_detail (E-01 URI, E-03 header)"] --> M["manifest.json, events.jsonl, logs"]
    M --> S["bundle scrub: _scrub_string, _scrub_json_tree (E-01, E-02 home path, E-03, E-04 skip keys)"]
    S --> G{"share-safety gate: _scan_string_rules, _walk_json_value, _is_scrub_skip_key (E-01..E-04)"}
    G -->|"no finding"| Z["archive written"]
    G -->|"finding"| X["BundleShareSafetyError, zero bytes written"]
```

## Detailed Implementation Checklist (TODO)

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: write for a modest executor that cannot hold much in its head. Each E-item is one step (one concern, about one file, executable in one focused pass) and its V-item names each unit it covers with its own check; a plan stays at about 5 E-items and 8 work Scope-Paths, else split it into more child plans (guidance, `IPD-Z603`). Accepted execution states: blocked, failed, pending, performed; terminal gate demands 'performed'.

Test rule for every E-item: tests call the public redaction and share-safety functions (`redact_argv`, `redact_env_vars`, `format_safe_error_detail`, `redact_text_for_bundle`, `redact_manifest_for_bundle`, `redact_events_jsonl_for_bundle`, `redact_json_document_for_bundle`, `check_text_share_safe`, `check_json_document_share_safe`) or run `export_bundle`, and assert on the returned text, report, or archive members. No test may read production source. Each test below states the value HEAD produces, so it must fail before the fix. Test secrets are fake literals.

### Task group 1: URI userinfo and home paths (`BUG-14`, `BUG-15`)

- [x] E-01 Split URI userinfo at the last `@` in `src/pubrun/capture/redaction.py::_DIAG_URI_USERPASS_RE` and `src/pubrun/capture/redaction.py::_DIAG_URI_TOKEN_RE` (`BUG-14`), with tests in `tests/test_redaction.py`, `tests/test_bundle_share_safety.py`, and `tests/test_bundle_export.py`.
  - Depends on: none
  - Change 1: replace the two patterns with forms whose userinfo runs greedily to the last `@` inside the authority, whose host excludes `@`, `?`, and `#`, and whose trailing negative lookahead `(?![^\s/?#]*@)` forbids stopping before a later `@` in the same authority. Allow `@` in the user group (`[^\s/:?#]*`) of `_DIAG_URI_USERPASS_RE` so email-as-username URIs and leftovers containing `:` match `_DIAG_URI_USERPASS_RE` instead of letting `_DIAG_URI_TOKEN_RE` backtrack to an earlier `@`:
    - `_DIAG_URI_USERPASS_RE = re.compile(r"(?<![a-zA-Z0-9+.-])([a-zA-Z0-9+.-]+)://([^\s/:?#]*):([^\s/?#]+)@([^\s/?#@]+)(?![^\s/?#]*@)")`
    - `_DIAG_URI_TOKEN_RE = re.compile(r"(?<![a-zA-Z0-9+.-])([a-zA-Z0-9+.-]+)://([^\s/:?#]+):?@([^\s/?#@]+)(?![^\s/?#]*@)")`
    - Group numbers stay the same, so every caller (`src/pubrun/capture/redaction.py::_redact_value_string_heuristics`, `src/pubrun/capture/redaction.py::_redact_diagnostic_message`, `src/pubrun/bundle/redact.py::_scrub_string`, `src/pubrun/bundle/share_safety.py::_has_unsafe_uri_credentials`, and `src/pubrun/bundle/share_safety.py::_is_safe_git_remote_url_value`) keeps working without edits.
  - Change 2: the gate now fails closed on half-redacted leftovers with no extra code. In `postgres://<redacted>@tP4ss@db/x`, `_DIAG_URI_TOKEN_RE` reads the userinfo as `<redacted>@tP4ss`; in `postgres://<redacted>@foo:bar@db/x`, `_DIAG_URI_USERPASS_RE` reads `user="<redacted>@foo"` and `password="bar"`, while `(?![^\s/?#]*@)` prevents `_DIAG_URI_TOKEN_RE` from backtracking to `<redacted>`. Keep `_has_unsafe_uri_credentials`'s logic and add a comment stating it relies on this.
  - Tests to add:
    - `tests/test_redaction.py`: `redact_argv(["tool", "--url", "postgres://admin:s3cr@tP4ss@db.example.com:5432/prod"])[2] == "postgres://admin:[REDACTED]@db.example.com:5432/prod"` (HEAD: `...:[REDACTED]@tP4ss@db.example.com:5432/prod`); `redact_argv(["tool", "--url", "postgres://alice@corp.com:s3cr@tP4ss@db.example.com:5432/prod"])[2] == "postgres://alice@corp.com:[REDACTED]@db.example.com:5432/prod"` (HEAD: `postgres://[REDACTED]@corp.com:s3cr@tP4ss@...`); `redis://:pa@ss@cache:6379/0` gives `redis://:[REDACTED]@cache:6379/0`; `https://tok@en@host/x` gives `https://[REDACTED]@host/x` (HEAD: `https://[REDACTED]@en@host/x`); and `format_safe_error_detail(RuntimeError("connect failed for postgres://u:s3cr@tP4ss@h/db"))` contains no `tP4ss`.
    - `tests/test_bundle_share_safety.py`: `check_text_share_safe` returns `safe is False` with a `uri_credentials` finding for `"postgres://<redacted>@tP4ss@db/x"`, `"postgres://admin:[REDACTED]@tP4ss@db/x"`, `"postgres://<redacted>@foo:bar@db/x"`, and `"postgres://[REDACTED]@foo:bar@db/x"` (HEAD: `True` for all four).
    - `tests/test_bundle_export.py`: a run whose `run.run_label` is `"etl from postgresql://etl_user:Spr1ng@2026!x@db.example.org/warehouse"` exports with `share_safe is True`, and the archived `manifest.json` contains neither `2026!x` nor `Spr1ng`. HEAD: the archive contains `<redacted>@2026!x@db.example.org`.
  - Expected outcome: the new tests pass, and existing regression behaviors for positional URI tokens, token and URI credential detection, allowed fully-redacted non-git URIs, empty-password URI detection and marker allowance, and empty-password URI redaction in exported stdout logs (currently covered by tests such as `test_uri_token_in_argv_positional`, `test_tokens_and_uri_credentials_detected`, `test_fully_redacted_uri_credentials_allowed_in_non_git_strings`, `test_empty_password_uri_credentials_detected_and_redacted_marker_allowed`, and `test_export_redacts_empty_password_uri_in_stdout_log`) continue to pass.
  - Execution state: performed

- [x] E-02 Match the whole user-directory segment in `src/pubrun/bundle/share_safety.py::_HOME_PATH_RE` (`BUG-15`), with tests in `tests/test_bundle_redact.py`, `tests/test_bundle_share_safety.py`, and `tests/test_bundle_export.py`.
  - Depends on: E-01
  - Change 1: build the segment from a word class that excludes whitespace, path separators, quotes, and shell or JSON punctuation, and allow single spaces inside the segment only when the spaced name runs to the matching path separator (`/` for slash paths, `\` for Windows backslash paths). Do not include quotes or end-of-string `$` in the spaced-segment lookahead, because that swallows trailing prose after bare home paths (for example `"loaded from /home/alice and ran on gpu"` or `"/home/alice failed with exit code 1"`). The form below was checked against every assessment case, prose-preservation cases, and existing `TestHomePathsTokensAndKeys` payloads, and runs in under 20 ms on two 40,000-character adversarial strings:
    - `_HOME_SEG_WORD = r"(?:[^\s/\\\"'`:;,|<>=()\[\]{}\x00-\x1f]|'(?=[^\W_]))+"` (an apostrophe counts only when a letter or digit follows, so `o'brien` matches and a closing `'` does not)
    - `_HOME_SEG_SLASH = rf"(?:{_HOME_SEG_WORD}(?: {_HOME_SEG_WORD})*(?=/)|{_HOME_SEG_WORD})"`
    - `_HOME_SEG_BSLASH = rf"(?:{_HOME_SEG_WORD}(?: {_HOME_SEG_WORD})*(?=\\)|{_HOME_SEG_WORD})"`
    - `_HOME_PATH_RE = re.compile(rf"(?:/home|/Users)/{_HOME_SEG_SLASH}|[A-Za-z]:\\+[Uu]sers\\+{_HOME_SEG_BSLASH}|[A-Za-z]:/[Uu]sers/{_HOME_SEG_SLASH}")`
    - Measured results: `_win_home("John Smith") + "\\Documents\\thesis"` gives `<redacted>\Documents\thesis`; `"/" + "Users/Jane Doe/Documents/a.txt"` gives `<redacted>/Documents/a.txt`; `_linux_home("josé") + "/proj/x.csv"`, `/home/alice@corp.example.com/x.csv`, and `/home/alice+lab/x` give `<redacted>/...`; `cp /home/alice /tmp/x` gives `cp <redacted> /tmp/x`; `--db '/home/alice' --x` keeps both quotes; `"loaded from /home/alice and ran on gpu"` gives `"loaded from <redacted> and ran on gpu"`; `"/home/alice failed with exit code 1"` gives `"<redacted> failed with exit code 1"`; and `"cp C:\\Users\\alice data/x.csv"` gives `"cp <redacted> data/x.csv"`.
  - Change 2: `src/pubrun/bundle/share_safety.py::_extract_home_prefixes_from_string` already uses `_HOME_PATH_RE`, so the identity needles become the full home (`_linux_home("josé")`, `_win_home("John Smith")`) with no further edit.
  - Tests to add:
    - `tests/test_bundle_redact.py`: `redact_text_for_bundle("results in " + _win_home("John Smith") + "\\Documents\\thesis\n")` contains no `Smith`; parametrized over `_linux_home("josé") + "/proj/x.csv"`, `/home/alice@corp.example.com/x.csv`, and `/home/alice+lab/x`, `redact_json_document_for_bundle({"note": p})["note"]` starts with `<redacted>/` and contains none of `é`, `corp.example.com`, `+lab` (HEAD: `<redacted> Smith\...`, `<redacted>é/...`, `<redacted>@corp...`, `<redacted>+lab/x`). Also assert prose preservation: `redact_text_for_bundle("loaded from " + _linux_home("alice") + " and ran on gpu\n") == "loaded from <redacted> and ran on gpu\n"`, `redact_text_for_bundle(_linux_home("alice") + " failed with exit code 1\n") == "<redacted> failed with exit code 1\n"`, and `redact_text_for_bundle("cp " + _win_home("alice") + " data/x.csv\n") == "cp <redacted> data/x.csv\n"`.
    - `tests/test_bundle_share_safety.py`: `IdentityContext.from_manifest_and_runtime(m, include_runtime=False).home_dirs` contains `_linux_home("josé")` when `m` is `_safe_manifest()` with `invocation.working_directory.path` set to `_linux_home("josé") + "/proj"` (HEAD: only the truncated `_linux_home("jos")`).
    - `tests/test_bundle_export.py`: a run whose `run.run_label` is `"results in " + _win_home("John Smith") + "\\Documents\\thesis"` exports with `share_safe is True`, and no archive member contains `Smith`. HEAD: the archived `run_label` is `results in <redacted> Smith\\Documents\\thesis`.
  - Expected outcome: the new tests pass, and existing home-path detection, identity extraction and degenerate-value filtering, and `_scrub_string` home-path plus extra-literal characterization behaviors (currently covered by tests such as `test_home_paths_detected_in_json_and_text`, `test_identity_extraction_merge_and_degenerate_filtering`, and the `home_path_then_extra_literal` case of `TestScrubStringCharacterization`) continue to pass.
  - Execution state: performed

### Task group 2: Header secrets and identity skip keys (`BUG-16`, `BUG-17`)

- [x] E-03 Redact `Authorization:` header credentials and secret `key: value` argv entries in `src/pubrun/capture/redaction.py`, and detect them in the bundle scrub and gate (`BUG-16`), with tests in `tests/test_redaction.py`, `tests/test_bundle_redact.py`, and `tests/test_bundle_share_safety.py`.
  - Depends on: E-01
  - Change 1 (`src/pubrun/capture/redaction.py`): add `_AUTH_HEADER_RE = re.compile(r"(?i)(?<![A-Za-z0-9_-])((?:proxy-)?authorization\s*:\s*)(?:((?:basic|bearer|digest|token|negotiate|ntlm)\s+))?(?!(?:basic|bearer|digest|token|negotiate|ntlm)(?:\s|$))([^\s\"',;\[<][^\s\"',;\])}>]*)")`. Apply it in `src/pubrun/capture/redaction.py::_redact_value_string_heuristics` before `_BEARER_TOKEN_RE` using a replacement callback `lambda m: f"{m.group(1)}{m.group(2) or ''}[REDACTED]"`, so `Authorization: Basic X` becomes `Authorization: Basic [REDACTED]`, `authorization:rawtoken123` becomes `authorization:[REDACTED]`, and enclosing quotes or delimiters are preserved (`curl -H 'Authorization: Basic X'` becomes `curl -H 'Authorization: Basic [REDACTED]'`). A credential that already starts with a marker (`[REDACTED]`, `<redacted>`) does not match.
  - Change 2 (`src/pubrun/capture/redaction.py`): extract the non-consuming `_sub_kv` loop from `_redact_diagnostic_message` into a shared module-level helper `_sub_kv(kv_re, text, pattern, *, skip_auth_scheme=False)` that preserves optional `{q}` quotes on quoted keys and advances only to `match.start("sep")` on non-secret keys (so a secret pair after a non-secret `key:` pair such as `"msg: password: hunter2"` or `'err: "api_key": "secret123"'` is still redacted). Use `_sub_kv` for both `_DIAG_KV_EQ_RE` and `_DIAG_KV_COLON_RE` in `redact_argv`'s whitespace-bearing branch and in `_redact_diagnostic_message`.
  - Change 3 (`src/pubrun/capture/redaction.py`): in `_sub_kv` when `skip_auth_scheme=True` (used for `_DIAG_KV_COLON_RE` in both `redact_argv` and `_redact_diagnostic_message`), return the match unchanged ONLY when `key` matches `(?i)^(?:proxy-)?authorization$` AND `match.group("val")` matches `(?i)^(?:basic|bearer|digest|token|negotiate|ntlm|\[REDACTED\]|<redacted>)$`. This keeps `_AUTH_HEADER_RE` in charge of scheme-bearing and already-redacted `Authorization:` headers while still redacting quoted values such as `Authorization: "secret123"` (which `_AUTH_HEADER_RE` excludes by its leading-quote rule).
  - Change 4 (`src/pubrun/bundle/redact.py::_scrub_string` step 2 and `src/pubrun/bundle/share_safety.py::_scan_string_rules`): import `_AUTH_HEADER_RE` beside `_BEARER_TOKEN_RE`. In `_scrub_string`, redact group 3 marker-safely with `lambda m: f"{m.group(1)}{m.group(2) or ''}{REDACTED}"`, counted under `tokens`; in `_scan_string_rules`, report a match with the existing `bearer_token` rule id and message, so no new rule id is introduced.
  - Tests to add:
    - In these tests build the synthetic credential at runtime, `cred = "Zm9v" + "OmJhcg=="` (base64 of `foo:bar`), and build the synthetic GitLab token inline in `tests/test_redaction.py` as `glpat_tok = "glpat-" + "a" * 24` (`tests/test_redaction.py` does not define `_fake_tok`), so no test file holds a literal secret.
    - `tests/test_redaction.py`: `redact_argv(["curl", "-H", "Authorization: Basic " + cred, "https://x"])[2] == "Authorization: Basic [REDACTED]"`; `redact_argv(["curl", "-H", "X-Api-Key: SECRET123abc"])[2] == "X-Api-Key: [REDACTED]"`; `redact_argv(["curl", "-H", "PRIVATE-TOKEN: " + glpat_tok])[2] == "PRIVATE-TOKEN: [REDACTED]"`; `redact_argv(["tool", "a b password: hunter2"])[1] == "a b password: [REDACTED]"`; `redact_argv(["tool", "msg: password: hunter2"])[1] == "msg: password: [REDACTED]"`; `redact_argv(["tool", 'err: "api_key": "secret123"'])[1] == 'err: "api_key": [REDACTED]'` (HEAD: each is unchanged). `format_safe_error_detail(RuntimeError("Authorization: Basic " + cred)) == "RuntimeError: Authorization: Basic [REDACTED]"` (HEAD: `"RuntimeError: Authorization: [REDACTED] " + cred`); `format_safe_error_detail(RuntimeError('Authorization: "secret123"')) == "RuntimeError: Authorization: [REDACTED]"`; and `redact_env_vars({"HDR": "Proxy-Authorization: Basic " + cred})` stores `"Proxy-Authorization: Basic [REDACTED]"`.
    - `tests/test_bundle_redact.py`: `redact_text_for_bundle("curl -H 'Authorization: Basic " + cred + "'\n")` equals `"curl -H 'Authorization: Basic [REDACTED]'\n"` (contains no `cred` and preserves the closing single quote; HEAD: contains `cred`).
    - `tests/test_bundle_share_safety.py`: `check_text_share_safe("curl -H 'Authorization: Basic " + cred + "'").safe is False` with a `bearer_token` finding (HEAD: `True`), and `check_text_share_safe("Authorization: Basic [REDACTED]").safe is True`.
  - Expected outcome: the new tests pass, and existing `Bearer` and `sk-` redaction in env values, diagnostic error redaction, and `bearer_token` share-safety detection behaviors (currently covered by tests such as `test_classic_sk_and_bearer_in_env_values`, `tests/test_hook_ownership_rollback.py::TestFormatSafeErrorDetail.test_redacts_secrets`, and the `bearer_token` case of `test_tokens_and_uri_credentials_detected`) continue to pass.
  - Execution state: performed

- [x] E-04 Honor `in_schema_object` in `src/pubrun/bundle/share_safety.py::_is_scrub_skip_key`, thread it through both walkers, and treat `reconciliation.json` as a schema document (`BUG-17`), with tests in `tests/test_bundle_redact.py`, `tests/test_bundle_share_safety.py`, and `tests/test_bundle_export.py`.
  - Depends on: E-03
  - Change 1 (`src/pubrun/bundle/share_safety.py::_is_scrub_skip_key`): change the signature to `_is_scrub_skip_key(key, parent_key=None, *, in_schema_object: bool)` and return `False` at once when `in_schema_object` is `False`. The contextual `status` under `capture_state` and `commit` under `git` rules stay inside the schema case.
  - Change 2: pass the flag at all four call sites. In the dict loops (`src/pubrun/bundle/redact.py::_scrub_json_tree` and `src/pubrun/bundle/share_safety.py::_walk_json_value`), pass the containing dict's `in_schema_object` for a direct string value; in the string branch at the top of each walker, pass the `in_schema_object` the walker received. A string anywhere under `extensions`, `metadata`, `change_details`, `access_observations`, or `hash_stats` (`_FREEFORM_DICT_KEYS`), and every string in `events.jsonl`, is therefore scanned for bare usernames and hostnames.
  - Change 3: `reconciliation.json` has a fixed schema (`schemas/reconciliation.schema.json`) whose root `reason` is a validated token and whose `evidence` field is an adapter-specific free object. Add `"evidence"` to `src/pubrun/bundle/share_safety.py::_FREEFORM_DICT_KEYS`; add the six fixed top-level keys of `schemas/reconciliation.schema.json` not yet listed (`"record_type"`, `"reconciled_at_utc"`, `"adapter"`, `"confidence"`, `"final"`, `"evidence"`) to `src/pubrun/bundle/share_safety.py::_SCHEMA_STRUCTURAL_KEYS` so colliding usernames or hostnames never rewrite required reconciliation keys; add a keyword `schema_document: bool = False` to `src/pubrun/bundle/redact.py::redact_json_document_for_bundle` that passes `in_schema_object=schema_document`; pass `schema_document=True` from `src/pubrun/bundle/export.py::export_bundle` where it redacts `reconciliation.json`; and add `"reconciliation.json"` to the `is_schema_doc` basenames in `src/pubrun/bundle/share_safety.py::check_bundle_members_share_safe`. `"evidence"` is not a key in `schemas/manifest.schema.json`, so manifest handling is unchanged.
  - Tests to add (with `ctx = IdentityContext(usernames=("alice",), hostnames=("compute-07",))`):
    - `tests/test_bundle_redact.py`: `redact_events_jsonl_for_bundle('{"type": "annotation", "name": "note", "payload": {"source": "alice on compute-07", "kind": "alice"}}\n', identity=ctx)` contains neither needle (HEAD: both). `redact_json_document_for_bundle({"schema_version": "1.0", "reason": "completed", "evidence": {"reason": "held by alice on compute-07"}}, identity=ctx, schema_document=True)` keeps the root `reason` and leaves neither needle in `evidence.reason`. Redacting a manifest from `_rich_unredacted_manifest()` with `extensions = {"mylab": {"source": "alice@compute-07", "mode": "compute-07.hpc.example.edu"}}` leaves neither needle in `extensions` (HEAD: both kept).
    - `tests/test_bundle_redact.py` (guards): (1) with `IdentityContext(usernames=("imported",))`, a manifest whose `packages.mode` is `"imported-only"` is exported with `packages.mode == "imported-only"` and still validates against `schemas/manifest.schema.json` (passes at HEAD and must keep passing); (2) with `IdentityContext(usernames=("final", "adapter"))`, `redact_json_document_for_bundle({"schema_version": "1.0", "record_type": "pubrun-reconciliation", "adapter": "local", "confidence": "high", "final": True, "reconciled_at_utc": 1732800000.0, "reason": "completed", "evidence": {"note": "by final on adapter"}}, identity=..., schema_document=True)` preserves all six fixed reconciliation schema keys while redacting `"final"` and `"adapter"` inside `evidence.note`.
    - `tests/test_bundle_share_safety.py`: `check_json_document_share_safe({"payload": {"source": "alice on compute-07"}}, identity=ctx).safe is False` (HEAD: `True`), and `check_bundle_members_share_safe` accepts a `reconciliation.json` with `IdentityContext(usernames=("final", "adapter"))` when `evidence` is clean.
    - `tests/test_bundle_export.py`: a run whose manifest carries `extensions = {"mylab": {"source": "alice@compute-07.hpc.example.edu"}}` (the helper's default username and hostname) exports with `share_safe is True`, and the archived `manifest.json` `extensions` contains neither `alice` nor `compute-07`. HEAD: kept verbatim.
  - Expected outcome: the new tests pass, and existing enum-colliding username false-positive guards, cross-member identity detection, and single-run export/verify roundtrip including `reconciliation.json` (currently covered by tests such as `test_short_or_enum_colliding_usernames_do_not_false_positive`, `test_identity_detected_across_all_member_types`, and `test_single_run_export_and_verify_roundtrip`) continue to pass.
  - Execution state: performed

### Task group 3: Child validation

- [x] E-05 Run the affected test files and full `mypy` type-check commands (matching `.github/workflows/ci.yml` `typecheck`).
  - Depends on: E-01, E-02, E-03, E-04
  - Commands: `python -m pytest tests/test_redaction.py tests/test_bundle_share_safety.py tests/test_bundle_redact.py tests/test_bundle_export.py tests/test_bundle_cli.py tests/test_bundle_rocrate.py tests/test_hook_ownership_rollback.py -v --no-cov -p randomly`, then `mypy`, `mypy --python-version 3.10`, `mypy --platform win32`, and `mypy --platform darwin`.
  - Expected outcome: every command exits `0` with zero failures and `Success: no issues found in <N> source files` (re-derived at execution time). Post-push note (`AGENTS.md#Matrix-validation discipline`): cross-platform home-path and bundle redaction behavior must also be validated on the full 3-OS × Python 3.8 to 3.14 Continuous Integration (CI) matrix after push.
  - Execution state: performed

## Project conventions discovered (Step 0)

- `pyproject.toml` sets `addopts = "-p no:randomly"`; CI runs `pytest tests/ -v -p randomly --cov=src --cov-report=term-missing --cov-fail-under=82` on Python 3.8 to 3.14 and three operating systems, and `.github/workflows/ci.yml` (`typecheck`) runs `mypy`, `mypy --python-version 3.10`, `mypy --platform win32`, and `mypy --platform darwin`. Targeted commands here add `--no-cov -p randomly`.
- `src/pubrun/bundle/redact.py` and `src/pubrun/bundle/share_safety.py` import `_DIAG_URI_USERPASS_RE`, `_DIAG_URI_TOKEN_RE`, and `_BEARER_TOKEN_RE` from `src/pubrun/capture/redaction.py`, and `src/pubrun/bundle/redact.py` imports `_HOME_PATH_RE` and `_is_scrub_skip_key` from `src/pubrun/bundle/share_safety.py`, so the redactor and the gate change together.
- The gate splits strings on redaction markers (`src/pubrun/bundle/share_safety.py::_MARKER_SPLIT_RE`) before scanning, so a new pattern must never match a marker; E-03's credential class excludes `[` and `<` for that reason.
- `AGENTS.md` forbids tests that read production source; tests that hold secrets use fake literals, as `_fake_tok` in bundle tests and inline concatenation in `tests/test_redaction.py` do.
- Cite code by `path::Symbol` (or by a quoted content string), with a line number only appended to an anchor as a hint and never alone: an offset expires before this plan executes (advisory `IPD-C801`).

## Findings

| ID | Severity | Remediation Risk (Axis) | Persona | Symbol & Summary |
|---|---|---|---|---|
| BUG-14 | High | Medium (Functionality) | Data Integrity | `src/pubrun/capture/redaction.py::_DIAG_URI_USERPASS_RE`, `src/pubrun/capture/redaction.py::_DIAG_URI_TOKEN_RE` (shared by `src/pubrun/bundle/redact.py` and `src/pubrun/bundle/share_safety.py`): a password with `@` (or an email username with `@` and `:`) is partly redacted and the gate accepts leftovers. Reproduced at HEAD through `pubrun bundle`. |
| BUG-15 | High | Low (Functionality) | Data Integrity | `src/pubrun/bundle/share_safety.py::_HOME_PATH_RE`: home names with a space, non-ASCII letter, `@`, or `+` are cut short, leaving the rest in the bundle. Reproduced at HEAD through `export_bundle`. |
| BUG-16 | Medium | Low (Functionality) | Quality Assurance (QA) Engineer | `src/pubrun/capture/redaction.py::_BEARER_TOKEN_RE`, `redact_argv`, `_redact_diagnostic_message`: `Authorization:` header and `key: value` secrets are not redacted, and diagnostics mask the scheme word. Reproduced at HEAD. |
| BUG-17 | Medium | Low (Functionality) | Software Engineer | `src/pubrun/bundle/share_safety.py::_is_scrub_skip_key`: the schema-enum skip list applies in free-form objects and events, so bare usernames and hostnames ship. Reproduced at HEAD through `export_bundle`. |

## Proposed changes (ordered, validatable)

1. **`src/pubrun/capture/redaction.py` (E-01, Remediation Risk: Medium, Functionality):** split URI userinfo at the last `@` in both shared regexes (including `@` in usernames and `(?![^\s/?#]*@)` lookaheads), which also makes the gate fail closed on half-redacted leftovers.
2. **`src/pubrun/bundle/share_safety.py` (E-02, Remediation Risk: Low, Functionality):** match the whole user-directory segment, including spaced names terminated by their matching path separator without swallowing trailing prose.
3. **`src/pubrun/capture/redaction.py`, `src/pubrun/bundle/redact.py`, `src/pubrun/bundle/share_safety.py` (E-03, Remediation Risk: Low, Functionality):** add a delimiter-preserving `Authorization:` header rule, share `_sub_kv` with a scheme-and-marker-only guard for secret `key: value` argv and diagnostic entries, and detect header credentials in the gate.
4. **`src/pubrun/bundle/share_safety.py`, `src/pubrun/bundle/redact.py`, `src/pubrun/bundle/export.py` (E-04, Remediation Risk: Low, Functionality):** honor `in_schema_object` in the skip check, treat `reconciliation.json` as a schema document with a free `evidence` object, and register its six missing fixed schema keys in `_SCHEMA_STRUCTURAL_KEYS`.

## Deferred / out of scope (with reason)

- `CHANGELOG.md` is not edited here.
  - Carrier-Declined: the release-notes workflow drafts changelog entries from the executed changes at release time.
- A raw `/` inside a URI password (`postgres://admin:pa/ss@db/prod`) stays unredacted.
  - Carrier-Declined: Request for Comments (RFC) 3986 forbids it and `urllib.parse.urlsplit` does not parse it as a password either; a gate rule broad enough to catch it would also refuse ordinary URLs with a port and an `@` in the path, such as `https://host:443/@user`.
- A header written with no space after the colon in a single argv token without whitespace (`X-Api-Key:SECRET`) is not covered by the E-03 colon rule, which runs only on whitespace-bearing arguments.
  - Carrier-Declined: no reproduction was made, and extending the rule to every colon-bearing token would redact `host:port` and `module:function` arguments.

## Scope check

- Over-scope: none. `src/pubrun/bundle/export.py` changes one call to pass `schema_document=True`.
- Under-scope: none. `tests/test_bundle_cli.py`, `tests/test_bundle_rocrate.py`, and `tests/test_hook_ownership_rollback.py` are run by E-05 but not edited.

## Required tests / validation

- `tests/test_redaction.py`: the E-01 and E-03 tests.
- `tests/test_bundle_share_safety.py`: the E-01, E-02, E-03, and E-04 tests.
- `tests/test_bundle_redact.py`: the E-02, E-03, and E-04 tests.
- `tests/test_bundle_export.py`: the E-01, E-02, and E-04 export tests.
- E-05: the seven-file `pytest` run, `mypy`, `mypy --python-version 3.10`, `mypy --platform win32`, and `mypy --platform darwin` (plus post-push 3-OS × Python 3.8 to 3.14 CI matrix verification per `AGENTS.md#Matrix-validation discipline`).

## Spec / documentation sync

- No documentation edit is needed. `docs/architecture.md` (Section 19, Redaction Model) and `docs/manifest.md` (`message` row) already promise redaction of URI credentials, bearer and auth tokens, `key: value` secrets, and home paths; these fixes make the code meet that text.
- No `.spec.md`, schema, Command-Line Interface (CLI) option, or config key changes.

## Open questions

None.

## Validation and cross-check (verify before reporting done)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'. Runtime-demonstration reachability rule: for each `V-*` item demanding the software be observed acting (such as a run, a dispatch, or a transition), as distinct from items demanding a diff, a file's content, or a test result, which are reachable by construction, name the code path that produces the observation or the sibling `E-*` that creates it, else the demand is UNDER-SCOPE.

- [x] V-01 validates E-01
  - Required evidence: Paste the `git diff src/pubrun/capture/redaction.py` hunk for `_DIAG_URI_USERPASS_RE` and `_DIAG_URI_TOKEN_RE` (confirming `@` in userinfo and `(?![^\s/?#]*@)` lookaheads) and the comment in `src/pubrun/bundle/share_safety.py::_has_unsafe_uri_credentials`. Paste `python -m pytest tests/test_redaction.py tests/test_bundle_share_safety.py tests/test_bundle_export.py -v --no-cov -p randomly` output with exit code `0`, confirming at execution time that the new `@`-in-password, email-username, and `:`-in-leftover gate tests pass alongside existing positional URI-token, URI-credential detection, allowed redacted-marker, and empty-password URI regression behaviors (non-binding pointers in E-01).
  - Observed evidence:
    ```diff
    --- a/src/pubrun/capture/redaction.py
    +++ b/src/pubrun/capture/redaction.py
    @@ -403,10 +407,10 @@ def redact_argv(argv: list, config: Optional[Dict[str, Any]] = None) -> list:
     # Pre-compiled patterns for bounded diagnostic error-message redaction.
     _DIAG_URI_USERPASS_RE = re.compile(
    -    r"(?<![a-zA-Z0-9+.-])([a-zA-Z0-9+.-]+)://([^\s/:@]*):([^\s/@]+)@([^\s/]+)"
    +    r"(?<![a-zA-Z0-9+.-])([a-zA-Z0-9+.-]+)://([^\s/:?#]*):([^\s/?#]+)@([^\s/?#@]+)(?![^\s/?#]*@)"
     )
     _DIAG_URI_TOKEN_RE = re.compile(
    -    r"(?<![a-zA-Z0-9+.-])([a-zA-Z0-9+.-]+)://([^\s/:@]+):?@([^\s/]+)"
    +    r"(?<![a-zA-Z0-9+.-])([a-zA-Z0-9+.-]+)://([^\s/:?#]+):?@([^\s/?#@]+)(?![^\s/?#]*@)"
     )
    --- a/src/pubrun/bundle/share_safety.py
    +++ b/src/pubrun/bundle/share_safety.py
    @@ -1156,6 +1176,11 @@ def _get_dotted(mapping: Mapping[str, Any], dotted: str) -> Any:
     def _has_unsafe_uri_credentials(text: str) -> bool:
         """Return True if `text` contains unredacted or half-redacted URI userinfo."""
    +    # Relies on _DIAG_URI_USERPASS_RE and _DIAG_URI_TOKEN_RE matching through the
    +    # final `@` in the authority (including `@` in the username and the trailing
    +    # `(?![^\s/?#]*@)` lookahead), so half-redacted leftovers such as
    +    # `postgres://<redacted>@tP4ss@db/x` and `postgres://<redacted>@foo:bar@db/x`
    +    # fail closed instead of matching only the leading marker.
    ```
    Pytest run (`python -m pytest tests/test_redaction.py tests/test_bundle_share_safety.py tests/test_bundle_export.py -q --no-cov -p randomly`, exit 0: `253 passed in 2.55s`) and named `-v` verification (exit 0, `79 passed, 278 deselected in 1.60s`):
    ```text
    tests/test_redaction.py::TestRedactionEdgeCases::test_uri_userinfo_splits_at_last_at_sign PASSED
    tests/test_redaction.py::TestValueHeuristics::test_uri_token_in_argv_positional PASSED
    tests/test_bundle_share_safety.py::TestIdentityMatcherCharacterization::test_half_redacted_uri_leftovers_rejected_by_gate[postgres://<redacted>@tP4ss@db/x] PASSED
    tests/test_bundle_share_safety.py::TestIdentityMatcherCharacterization::test_half_redacted_uri_leftovers_rejected_by_gate[postgres://admin:[REDACTED]@tP4ss@db/x] PASSED
    tests/test_bundle_share_safety.py::TestIdentityMatcherCharacterization::test_half_redacted_uri_leftovers_rejected_by_gate[postgres://<redacted>@foo:bar@db/x] PASSED
    tests/test_bundle_share_safety.py::TestIdentityMatcherCharacterization::test_half_redacted_uri_leftovers_rejected_by_gate[postgres://[REDACTED]@foo:bar@db/x] PASSED
    tests/test_bundle_share_safety.py::TestHomePathsTokensAndKeys::test_tokens_and_uri_credentials_detected[postgres://alice:superpass@db.internal/app-uri_credentials] PASSED
    tests/test_bundle_share_safety.py::TestHomePathsTokensAndKeys::test_fully_redacted_uri_credentials_allowed_in_non_git_strings PASSED
    tests/test_bundle_share_safety.py::TestHomePathsTokensAndKeys::test_empty_password_uri_credentials_detected_and_redacted_marker_allowed PASSED
    tests/test_bundle_export.py::test_export_redacts_uri_password_containing_at_sign PASSED
    tests/test_bundle_export.py::test_export_redacts_empty_password_uri_in_stdout_log PASSED
    ```
  - Result: pass

- [x] V-02 validates E-02
  - Required evidence: Paste the `git diff` hunk for `_HOME_PATH_RE` (and `_HOME_SEG_WORD`, `_HOME_SEG_SLASH`, `_HOME_SEG_BSLASH`) in `src/pubrun/bundle/share_safety.py`. Paste `pytest` output with exit code `0`, confirming at execution time that the spaced, non-ASCII, `@`, `+`, prose-preservation, identity-needle, and export tests pass alongside existing home-path detection, identity extraction, and `_scrub_string` characterization behaviors (non-binding pointers in E-02).
  - Observed evidence:
    ```diff
    --- a/src/pubrun/bundle/share_safety.py
    +++ b/src/pubrun/bundle/share_safety.py
    @@ -596,9 +605,15 @@ _MARKER_SPLIT_RE: Pattern[str] = re.compile(r"(<redacted>|\[REDACTED\])")
     # Home and user-profile path detector (POSIX and Windows, tolerating JSON-escaped backslashes).
    +# Allow single spaces inside the user segment only when the spaced name runs to the matching
    +# path separator, so trailing prose after a bare home path is not swallowed.
    +_HOME_SEG_WORD = r"(?:[^\s/\\\"'`:;,|<>=()\[\]{}\x00-\x1f]|'(?=[^\W_]))+"
    +_HOME_SEG_SLASH = rf"(?:{_HOME_SEG_WORD}(?: {_HOME_SEG_WORD})*(?=/)|{_HOME_SEG_WORD})"
    +_HOME_SEG_BSLASH = rf"(?:{_HOME_SEG_WORD}(?: {_HOME_SEG_WORD})*(?=\\)|{_HOME_SEG_WORD})"
     _HOME_PATH_RE: Pattern[str] = re.compile(
    -    r"(?:/home|/Users)/[A-Za-z0-9._-]+"
    -    r"|[A-Za-z]:(?:\\+|/)[Uu]sers(?:\\+|/)[^/\\\"\s]+"
    +    rf"(?:/home|/Users)/{_HOME_SEG_SLASH}"
    +    rf"|[A-Za-z]:\\+[Uu]sers\\+{_HOME_SEG_BSLASH}"
    +    rf"|[A-Za-z]:/[Uu]sers/{_HOME_SEG_SLASH}"
     )
    ```
    Pytest runs (`tests/test_bundle_redact.py tests/test_bundle_share_safety.py tests/test_bundle_export.py`, exit 0: `251 passed in 17.66s`, and 7-file E-05 run exit 0: `434 passed in 25.77s`), including:
    ```text
    tests/test_bundle_redact.py::TestHomePathExtendedSegments::test_spaced_windows_home_directory_redacted PASSED
    tests/test_bundle_redact.py::TestHomePathExtendedSegments::test_non_ascii_at_and_plus_home_segments_redacted (3 cases: non-ASCII, @, +) PASSED
    tests/test_bundle_redact.py::TestHomePathExtendedSegments::test_bare_home_paths_preserve_trailing_prose PASSED
    tests/test_bundle_redact.py::TestScrubStringCharacterization::test_scrub_string_and_redact_text_characterization[home_path_then_extra_literal] PASSED
    tests/test_bundle_share_safety.py::TestIdentityMatcherCharacterization::test_identity_extraction_preserves_non_ascii_home_dir PASSED
    tests/test_bundle_share_safety.py::TestHomePathsTokensAndKeys::test_home_paths_detected_in_json_and_text (POSIX/macOS/Windows cases) PASSED
    tests/test_bundle_share_safety.py::TestIdentityContextAndFalsePositiveGuards::test_identity_extraction_merge_and_degenerate_filtering PASSED
    tests/test_bundle_export.py::test_export_redacts_spaced_windows_home_directory PASSED
    ```
  - Result: pass

- [x] V-03 validates E-03
  - Required evidence: Paste the `git diff` hunks adding `_AUTH_HEADER_RE`, extracting shared `_sub_kv` with the scheme-and-marker-only `authorization` guard, wiring it into `redact_argv` and `_redact_diagnostic_message`, and using `_AUTH_HEADER_RE` in `src/pubrun/bundle/redact.py::_scrub_string` and `src/pubrun/bundle/share_safety.py::_scan_string_rules`. Paste `pytest` output with exit code `0`, confirming at execution time that the header, preserved closing quote, quoted `Authorization: "secret123"`, non-secret-preceding `key: value`, and gate tests pass alongside existing `Bearer`/`sk-` env, diagnostic error, and `bearer_token` detection behaviors (non-binding pointers in E-03).
  - Observed evidence:
    ```diff
    --- a/src/pubrun/capture/redaction.py
    +++ b/src/pubrun/capture/redaction.py
    @@ -187,6 +187,12 @@ def _redact_any(val: Any, config: Optional[Dict[str, Any]] = None) -> Any:
     _PREFIXED_KEY_VALUE_RE = re.compile(r"\bsk-[A-Za-z0-9_-]{20,}")
     _OPENAI_KEY_RE = re.compile(r"(?<![A-Za-z0-9])sk-[A-Za-z0-9]{20,}[A-Za-z0-9_-]*")
    +_AUTH_HEADER_RE = re.compile(
    +    r"(?i)(?<![A-Za-z0-9_-])((?:proxy-)?authorization\s*:\s*)"
    +    r"(?:((?:basic|bearer|digest|token|negotiate|ntlm)\s+))?"
    +    r"(?!(?:basic|bearer|digest|token|negotiate|ntlm)(?:\s|$))"
    +    r"([^\s\"',;\[<][^\s\"',;\])}>]*)"
    +)
     @@ -285,6 +291,9 @@ def _redact_value_string_heuristics(val: str, config: Optional[Dict[str, Any]] =
     val = _OPENAI_KEY_RE.sub("[REDACTED]", val)
     val = _PREFIXED_KEY_VALUE_RE.sub("[REDACTED]", val)
    +val = _AUTH_HEADER_RE.sub(
    +    lambda m: f"{m.group(1)}{m.group(2) or ''}[REDACTED]", val
    +)
     val = _BEARER_TOKEN_RE.sub(r"\1 [REDACTED]", val)
     @@ -385,14 +394,9 @@ def redact_argv(argv: list, config: Optional[Dict[str, Any]] = None) -> list:
         if any(ch.isspace() for ch in arg_str):
             arg_str = _redact_value_string_heuristics(arg_str, config)
    -        arg_str = _DIAG_KV_EQ_RE.sub(_replace_kv, arg_str)
    +        arg_str = _sub_kv(_DIAG_KV_EQ_RE, arg_str, pattern)
    +        arg_str = _sub_kv(_DIAG_KV_COLON_RE, arg_str, pattern, skip_auth_scheme=True)
             arg_str = _redact_flag_space_values(arg_str, pattern)
     @@ -466,6 +470,55 @@ def _redact_flag_space_values(text: str, pattern: re.Pattern) -> str:
    +_AUTH_HEADER_KEY_RE = re.compile(r"(?i)^(?:proxy-)?authorization$")
    +_AUTH_SCHEME_OR_MARKER_RE = re.compile(
    +    r"(?i)^(?:basic|bearer|digest|token|negotiate|ntlm|\[REDACTED\]|<redacted>)$"
    +)
    +_ALREADY_REDACTED_VAL_RE = re.compile(
    +    r"""^(?:\[REDACTED\]|<redacted>|"\[REDACTED\]"|'\[REDACTED\]'|"<redacted>"|'<redacted>')$"""
    +)
    +def _sub_kv(kv_re: re.Pattern, text: str, pattern: re.Pattern, *, skip_auth_scheme: bool = False) -> str: ...
    +    redacted = _sub_kv(_DIAG_KV_EQ_RE, redacted, pattern)
    +    redacted = _sub_kv(_DIAG_KV_COLON_RE, redacted, pattern, skip_auth_scheme=True)
    --- a/src/pubrun/bundle/redact.py
    +++ b/src/pubrun/bundle/redact.py
    @@ -124,6 +125,17 @@ def _scrub_string(
    +    if _AUTH_HEADER_RE.search(result) is not None:
    +        def _sub_auth_header(seg: str) -> str:
    +            updated, n = _AUTH_HEADER_RE.subn(
    +                lambda m: f"{m.group(1)}{m.group(2) or ''}{REDACTED}",
    +                seg,
    +            )
    +            _bump(counts, "tokens", n)
    +            return updated
    +
    +        result = _apply_marker_safe_fast(result, _sub_auth_header)
    --- a/src/pubrun/bundle/share_safety.py
    +++ b/src/pubrun/bundle/share_safety.py
    @@ -1226,7 +1251,10 @@ def _scan_string_rules(
    -        if not bearer_found and _BEARER_TOKEN_RE.search(seg) is not None:
    +        if not bearer_found and (
    +            _AUTH_HEADER_RE.search(seg) is not None
    +            or _BEARER_TOKEN_RE.search(seg) is not None
    +        ):
    ```
    Note: `_sub_kv` also preserves already-redacted marker values (`_ALREADY_REDACTED_VAL_RE`) so valid JSON argv values already redacted by `_redact_value_string_heuristics` (such as `test_json_array_in_argv_value`) keep their JSON quotes intact.
    Pytest runs (`242 passed in 1.46s` and 7-file E-05 run exit 0: `434 passed in 25.77s`), including:
    ```text
    tests/test_redaction.py::TestRedactionEdgeCases::test_authorization_header_and_colon_kv_secrets_redacted PASSED
    tests/test_redaction.py::TestValueHeuristics::test_classic_sk_and_bearer_in_env_values PASSED
    tests/test_redaction.py::TestValueHeuristics::test_json_array_in_argv_value PASSED
    tests/test_bundle_redact.py::TestAuthorizationHeaderBundleRedaction::test_redact_text_for_bundle_redacts_basic_auth_and_keeps_closing_quote PASSED
    tests/test_bundle_redact.py::TestAuthorizationHeaderBundleRedaction::test_scrub_string_redacts_authorization_header_marker_safely PASSED
    tests/test_bundle_share_safety.py::TestIdentityMatcherCharacterization::test_authorization_basic_header_detected_and_redacted_marker_allowed PASSED
    tests/test_bundle_share_safety.py::TestHomePathsTokensAndKeys::test_tokens_and_uri_credentials_detected[Authorization: Bearer xxxxxxxxxxxxxxxxxxxx-bearer_token] PASSED
    tests/test_hook_ownership_rollback.py::TestFormatSafeErrorDetail::test_redacts_secrets (all cases) PASSED
    ```
  - Result: pass

- [x] V-04 validates E-04
  - Required evidence: Paste the `git diff` hunks for `_is_scrub_skip_key`, its four call sites, `_FREEFORM_DICT_KEYS`, `_SCHEMA_STRUCTURAL_KEYS`, the `schema_document` keyword in `redact_json_document_for_bundle`, the `src/pubrun/bundle/export.py` call, and `is_schema_doc`. Paste `pytest` output with exit code `0`, confirming at execution time that the events, extensions, reconciliation, `packages.mode`, and colliding reconciliation-key guard tests pass alongside existing enum-colliding username, cross-member identity, and single-run export/verify roundtrip behaviors (non-binding pointers in E-04).
  - Observed evidence:
    ```diff
    --- a/src/pubrun/bundle/share_safety.py
    +++ b/src/pubrun/bundle/share_safety.py
    @@ -578,17 +579,25 @@ _SCHEMA_STRUCTURAL_KEYS: FrozenSet[str] = frozenset(
    +        # reconciliation.json fixed schema keys
    +        "record_type",
    +        "reconciled_at_utc",
    +        "adapter",
    +        "confidence",
    +        "final",
    +        "evidence",
     ...
     _FREEFORM_DICT_KEYS: FrozenSet[str] = frozenset(
         {
             "extensions", "metadata", "change_details", "access_observations", "hash_stats",
    +        "evidence",
         }
     )
    @@ -654,9 +669,14 @@ def _is_scrub_skip_key(
    -def _is_scrub_skip_key(key: Optional[str], parent_key: Optional[str] = None) -> bool:
    +def _is_scrub_skip_key(
    +    key: Optional[str],
    +    parent_key: Optional[str] = None,
    +    *,
    +    in_schema_object: bool,
    +) -> bool:
         """Return True when bare username/hostname boundary scans should skip `key`."""
    -    if not isinstance(key, str):
    +    if not in_schema_object or not isinstance(key, str):
             return False
    @@ -1327,7 +1355,9 @@ def _walk_json_value(
    -        skip_bare = _is_scrub_skip_key(parent_key, None)
    +        skip_bare = _is_scrub_skip_key(parent_key, None, in_schema_object=in_schema_object)
    @@ -1414,7 +1444,9 @@ def _walk_json_value(
    -                skip_bare = _is_scrub_skip_key(k, parent_key)
    +                skip_bare = _is_scrub_skip_key(k, parent_key, in_schema_object=in_schema_object)
    @@ -2116,7 +2148,11 @@ def check_bundle_members_share_safe(
    -                is_schema_doc = basename in ("bundle_manifest.json", "ro-crate-metadata.json")
    +                is_schema_doc = basename in ("bundle_manifest.json", "ro-crate-metadata.json", "reconciliation.json")
    --- a/src/pubrun/bundle/redact.py
    +++ b/src/pubrun/bundle/redact.py
    @@ -300,7 +312,9 @@ def _scrub_json_tree(
    -        skip_bare = _is_scrub_skip_key(parent_key, None)
    +        skip_bare = _is_scrub_skip_key(parent_key, None, in_schema_object=in_schema_object)
    @@ -373,7 +387,9 @@ def _scrub_json_tree(
    -                skip_bare = _is_scrub_skip_key(k, parent_key)
    +                skip_bare = _is_scrub_skip_key(k, parent_key, in_schema_object=in_schema_object)
    @@ -968,6 +984,7 @@ def redact_json_document_for_bundle(
    +    schema_document: bool = False,
    -        in_schema_object=False,
    +        in_schema_object=schema_document,
    --- a/src/pubrun/bundle/export.py
    +++ b/src/pubrun/bundle/export.py
    @@ -818,6 +818,7 @@ def export_bundle(
                     identity=combined_identity,
                     config=resolved_config,
    +                schema_document=True,
                 )
    ```
    Pytest runs (7-file E-05 run exit 0: `434 passed in 25.77s`, and named `-v` run exit 0: `79 passed, 278 deselected in 1.60s`), including:
    ```text
    tests/test_bundle_redact.py::TestSchemaScopedSkipKeysAndReconciliation::test_freeform_events_reconciliation_evidence_and_extensions_scrub_identity_under_skip_keys PASSED
    tests/test_bundle_redact.py::TestSchemaScopedSkipKeysAndReconciliation::test_schema_enum_and_reconciliation_structural_key_collision_guards PASSED
    tests/test_bundle_share_safety.py::TestIdentityMatcherCharacterization::test_freeform_skip_key_rejected_and_reconciliation_schema_keys_allowed PASSED
    tests/test_bundle_share_safety.py::TestIdentityContextAndFalsePositiveGuards::test_short_or_enum_colliding_usernames_do_not_false_positive (ed/slurm/run/pub/script) PASSED
    tests/test_bundle_share_safety.py::TestIdentityContextAndFalsePositiveGuards::test_identity_detected_across_all_member_types PASSED
    tests/test_bundle_export.py::test_export_redacts_bare_identity_under_skip_key_in_extensions PASSED
    tests/test_bundle_export.py::test_single_run_export_and_verify_roundtrip (zip/tar.gz x ro_crate True/False) PASSED
    ```
  - Result: pass

- [x] V-05 validates E-05
  - Required evidence: Paste the output and exit code of every E-05 command: the seven-file `pytest` run (exit `0`, zero failures) and all four `mypy` runs (`mypy`, `mypy --python-version 3.10`, `mypy --platform win32`, `mypy --platform darwin`, each exiting `0` with `Success: no issues found in <N> source files`, re-derived at execution time).
  - Observed evidence:
    ```text
    $ python -m pytest tests/test_redaction.py tests/test_bundle_share_safety.py tests/test_bundle_redact.py tests/test_bundle_export.py tests/test_bundle_cli.py tests/test_bundle_rocrate.py tests/test_hook_ownership_rollback.py -v --no-cov -p randomly
    Using --randomly-seed=1427798385
    collected 434 items
    434 passed in 25.77s
    (exit code: 0)

    $ mypy
    Success: no issues found in 94 source files
    (exit code: 0)

    $ mypy --python-version 3.10
    Success: no issues found in 94 source files
    (exit code: 0)

    $ mypy --platform win32
    Success: no issues found in 94 source files
    (exit code: 0)

    $ mypy --platform darwin
    Success: no issues found in 94 source files
    (exit code: 0)
    ```
    Additional consumer check (`tests/test_manifest_schema.py tests/test_security_hardening.py tests/test_label_and_tui_parity.py tests/test_runtime_safety.py -q --no-cov -p randomly`): `131 passed in 32.84s` (exit 0). Leak scan (`aw sanitize --agent`): `outcome=clean, checked=1409, findings=0` (exit 0).
  - Result: pass

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

Execution contract (applies once a human approves):
1. **Open questions gate:** All open questions are resolved (zero open questions). This plan has no prerequisite plans.
2. **Scope fence:** Declared scope is the eight paths in `- Scope-Paths:`. If another path must be edited to complete the task correctly, make the edit and justify it with `--scope-reason` at finalization, and acknowledge any declared but unmodified path with `--scope-ack`. If a planned assertion fails because the code behaves differently than this plan states, record the observed behavior in the V-item and report it rather than weakening the test.
3. **Honesty rule:** Paste the actual command output in every `V-*` `Observed evidence:` field. Never claim that tests passed without running them, and report skipped tests as skipped.
4. **Path-scoped commits:** Commit only this plan's changed files with `aw commit xksu8b -- <paths>`. Never use `git add -A`, never commit unrelated files, and never push without an explicit human request.
5. **Lifecycle transition:** After every `E-*` item is `performed`, every `V-*` item is `pass`, and `aw ipd lint --phase pre-transition` passes: in a managed lane, report the completed work and evidence so the runner finalizes the transition; in a direct execution outside a managed lane, run `aw ipd finalize xksu8b`. Never hand-roll `git mv` to `executed/`.
