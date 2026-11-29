# Review findings: ipd gjtlc8

- Subject-Id: gjtlc8
- Subject-Type: ipd
- Reviewed-At: 2026-11-29
- Reviewer: Claude Opus 5.5
- Verdict: APPROVE WITH REVISIONS APPLIED

## Round 1

### Step P

- Checked: the complete text of `.aw/records/plans/pending/20261128-a1128-bugs-03-gjtlc8-fix-redaction-subprocess-bytes-and-bundle-share-safety-bugs.ipd.md` against `.aw/system/workflows/technical-writing/technical-writing.md` requirements 1 through 12. The plan was tracked and unchanged (`git status --short` empty at HEAD `dfeff68`), so no pre-review snapshot commit was needed. `aw ipd lint --phase author --agent` exited `0` (`outcome: clean`, six `IPD-C802` dash advisories) before revision. Writing defects: the Goal was one sentence naming four of eight defects (PR-001); E-01 joined three modules and three bugs in one sentence (PR-002); each E-item stated an outcome with no test inputs or expected values (PR-009, PR-010); the gate was one sentence (PR-013). Requirement 12: the diagram showed a generic pipeline that did not map to the E-items; it is replaced by a flowchart from each E-item to its module, including the shared-regex edges from E-01 to E-04 and E-05.

### Proofreading

#### Changes
| Location | Old text summary | New text summary | Reason |
|---|---|---|---|
| Goal | One sentence naming four defects | Numbered list of eight defects, each with its ID and the symptom measured at HEAD | PR-001, requirement 2 |
| Goal diagram | Generic redact-then-gate pipeline | Flowchart of E-01 to E-07 by subsystem, with shared-regex edges | Requirement 12 |
| Checklist | Five E-items, E-01 over three modules, E-02 and E-03 over three bugs each | Seven E-items, one source file each, each with line-referenced changes and one bullet per test with input and expected value | PR-002, PR-009 |
| E-04 | `git.remote_url` fix only | Two-part `BUG-24` fix (step 6 and the `_scrub_json_tree` secret-key branch) | PR-003 |
| E-01 | "Reorder or unify" `sk-` regex; widen `_DIAG_URI_USERPASS_RE` | One bounded `_OPENAI_KEY_RE`; optional colon in `_DIAG_URI_TOKEN_RE`; `bytes` decode in `redact_argv` | PR-004, PR-006, PR-007 |
| E-05 | Flag `Proc-Type: 4,ENCRYPTED` | Flag END and PGP BEGIN lines; explicitly do not flag `Proc-Type`, public keys, or certificates | PR-005 |
| Scope-Paths | Five source files, two test files | Adds `tests/test_invocation.py`, `tests/test_capture.py`, `tests/test_bundle_redact.py`, `tests/test_bundle_export.py`, `docs/manifest.md` | PR-009, PR-011 |
| Project conventions | Two bullets | Shared regex imports, `core.py` cap rule, `-p randomly`, no source-reading tests, CI platforms, fake-secret helpers, overlap rule for `piuxhc`, `wr3nlm`, `lmu6rh` | PR-012 |
| Findings, Proposed changes | Code details with em dashes | Measured symptoms; one line per module pointing at its E-item | PR-013 |
| Deferred | "None" | `CHANGELOG.md` with `Carrier-Declined`; edge cases with `Carrier: piuxhc` and `Carrier: wr3nlm` | PR-012 |
| Spec / documentation sync | "N/A" | `docs/manifest.md` `inline_code` row updated in E-07 | PR-011 |
| V-01 to V-07 | "Paste pytest output showing tests passing" | Named diff hunks, named test cases, `-p randomly`, CI matrix status | PR-010, PR-014 |
| Approval and execution gate | `standard`, one sentence | `exception` with cohesion rationale; five-point execution contract | PR-002, PR-013 |

#### Issues
| ID | Location | Ambiguity | Information needed | Recommended answer | Recommendation strength |
|---|---|---|---|---|---|

### Step T

- Checked: front matter (`- Kind: child`, `- Set: a1128-bugs`, `- Order: 3`, `- Item-Dependencies: none`), `- Scope-Paths:`, five E-items in five task groups, and the row for `gjtlc8` in orchestrator `u658v4` (line 92; its E-03 confirms `gjtlc8` executed). `yr2aww` depends on `executed:gjtlc8`.

1. No: no spec, CLI flag, configuration key, or manifest schema change.
2. Yes: every change is in secret-guarding code (capture redaction and the fail-closed share-safety gate). A wrong regex leaks credentials into a shared bundle.
3. Broad: five modules in two subsystems (run capture and bundle export).
4. Partly: the original Scope-Paths omitted four test files the work needs.
5. Medium: changes are local and reversible, but a missed case is a silent leak rather than a crash.

AW-TIER: complex

### Step R1

- Checked: `src/pubrun/capture/redaction.py` (`_OPENAI_KEY_RE`:187, `_PREFIXED_KEY_VALUE_RE`:188, heuristics :261-288, `redact_argv`:322 with `str(arg)` at :328 and :335, `_DIAG_URI_TOKEN_RE`:397-402, `format_safe_error_detail`:478); `src/pubrun/capture/invocation.py` `_extract_inline_code`:81-136; `src/pubrun/capture/subprocesses.py` (`install`:176, `_max_records` :525, cap compares :326 and :447, `cwd` :352, `_safe_shlex_split`:833); `src/pubrun/core.py` `_append_manual_subprocess_record`:55-72; `src/pubrun/bundle/redact.py` (`_scrub_string`:68, token loop :109, `_redact_multiline_diagnostic`:179, `_scrub_dict_key`:229, `_scrub_json_tree`:264 with the secret branch :325-337, step 6 :505-524); `src/pubrun/bundle/share_safety.py` (`_PEM_PRIVATE_KEY_RE`:573, `_check_manifest_structural` env loop :1530, member routing :1842-1921).
- Verified by probe (`BUG-17`): `redact_text_for_bundle` and an exported `stdout.log` keep the key body and END line; export reports `share_safe=True`; `check_text_share_safe("-----END PRIVATE KEY-----").safe` is `True`; a PGP `PRIVATE KEY BLOCK` BEGIN line is not flagged. The proposed block regex redacts PKCS8, truncated encrypted RSA, CRLF, PGP, and JSON-string blocks, in 0.013 s on 20,000 BEGIN lines and 0.039 s on a 2 MB body.
- Verified by probe (`BUG-18`): `MANIFEST.JSON` and `Config.Resolved.JSON` members produce no findings. A tampered zip adding a declared `runs/<rid>/MANIFEST.JSON` with correct size and sha256 verifies `valid=True`, `share_safe=True`; an undeclared member instead fails with `Undeclared extra archive member`, so the E-06 test must declare it.
- Verified by probe (`BUG-19`): `https://token:@github.com/x`, `postgres://u:@db:5432/x`, and `see https://plainsecret99:@git.example.com/x` pass redaction unchanged and the gate reports safe; `format_safe_error_detail` keeps `postgres://u:@db/x`. With the optional colon in `_DIAG_URI_TOKEN_RE`, each becomes `[REDACTED]@` and the gate reports `uri_credentials`; `http://example.com:8080/a@b` and `user:pw` handling are unchanged.
- Verified by probe (`BUG-20`): bytes argv is recorded as `"b'...'"`; `cwd` as `b'/...'`; `_safe_shlex_split(b"echo --password=hunter2")` returns `["b'echo --password=hunter2'"]`; `install("100")` and `install(None)` make each later `subprocess.run` raise `TypeError`; `install(True)` caps at 1. `redact_argv` on `os.fsdecode`d tokens redacts `--token` followed by a surrogate-escaped value.
- Verified by probe (`BUG-21`): `--note=sk-<24a>_tail-more` becomes `--note=[REDACTED]_tail-more` and passes the gate; `disk-<24a>` becomes `di[REDACTED]`; `_extract_inline_code` stores URI credentials and `sk-` keys. With the bounded regex and the heuristics call, the expected values in E-01 and E-02 were produced, the 200-character bound holds, and `argv_enabled=False` keeps the snippet unchanged.
- Verified by probe (`BUG-22`): a `MY_CUSTOM` variable with `representation: "hashed"` passes `check_manifest_share_safe`, and a tampered `manifest.json` carrying it verifies valid and share-safe.
- Verified by probe (`BUG-23`): `{home + "/data": 1, "<redacted>/data": 2}` gives `{"<redacted>/data": 2}`. With reserved original keys, both orders and a nested dict keep both values with a `_2` suffix, and a pre-existing `_2` key yields `_3`.
- Verified by probe (`BUG-24`): `sensitive_keys_regex: "remote_url"` gives `git.remote_url == "[REDACTED]"`, a schema error, and `BundleShareSafetyError ... [unsafe_git_remote_url]`; `(?i)^value$` gives `git.remote_url.value unredacted_secret_key` and schema errors on `environment.variables[*].value`.

### Step R2

- Checked: E/V bijection (E-01 to E-07, V-01 to V-07), dependencies (E-02 to E-05 on E-01, E-06 on E-04 and E-05, E-07 on all), `- Scope-Paths:` against every file to change, and whether each V-item can be checked from pasted output.
- Found: the original tests for invocation and subprocess capture were placed in `tests/test_redaction.py`, and bundle redaction tests in `tests/test_bundle_share_safety.py`, while the modules have their own test files with the needed helpers (PR-009). The original V-items accepted "tests passing" with no named case or diff hunk (PR-010). E-05 omitted `tests/test_capture.py` and `-p randomly` (PR-014).
- Reachability: every V-item demands a diff or test output, so all are reachable by construction.

### Step R3

- Checked: whether any new test can touch state outside `tmp_path`, depend on the host, or leak a literal secret.
- `SubprocessSpy` is class-level; E-03 tests reuse the `TestSubprocessSpyOverflow` cleanup (`uninstall`, reset `_records` and `_truncated`) so `-p randomly` ordering cannot leak a patched `Popen`.
- E-03 children use `sys.executable` and `os.fsencode`, which run on Windows and macOS CI.
- All fake secrets are built by concatenation or `_fake_tok`, and home paths by `_linux_home`, so the secret scanner and leak sanitizer stay clean.

### Step R4

- Checked: A, C, D, E, F, right-sizing, and spec/documentation sync.
- A: no data or migration.
- C: E-03's cap coercion copies the `core.py` rule so both caps agree; E-01 keeps rule ids `openai_key` and `prefixed_key`, which `tests/test_bundle_share_safety.py`:424-425 assert.
- D: `piuxhc`, `wr3nlm`, and `lmu6rh` overlap (see R7).
- E: the original `BUG-24` fix (step 6 only) leaves `(?i)^value$` producing string values in `environment.variables[*].value`, which still breaks the schema (PR-003). The original `BUG-21` choice "reorder or unify" did not fix the missing left boundary (PR-004). The original `BUG-17` `Proc-Type` check would flag a harmless header and miss a leaked body (PR-005). The original `BUG-19` target `_DIAG_URI_USERPASS_RE` is the wrong regex: the empty-password form is a token followed by a colon (PR-006). The original `BUG-20` fix missed `redact_argv`'s `str(arg)` and left the cap rule unstated (PR-007). The original `BUG-23` "pre-collect unmodified clean keys" did not say which set is passed (PR-008).
- F: other edge cases stay with `piuxhc` and `wr3nlm`, with carriers.
- Right-sizing: seven E-items and twelve Scope-Paths trip `IPD-Z603`; see R6.
- Spec/doc sync: `docs/manifest.md`:107 describes `inline_code` redaction as key-name only, which E-02 changes (PR-011). `docs/configuration.md`:166 already documents an integer `max_tracked_commands`.

### Step R5

- Checked: the plan through the eight viewpoints in `.aw/system/workflows/release-review/00-run-protocol.md` (Review mindset: the eight reviewer personas).
- QA / QC: each fix now has a test that fails at HEAD, with the HEAD value stated (PR-009).
- Testing and regression: existing tests that pin the old behavior's safe edges (`test_short_sk_text_is_kept`, `test_hyphenated_prefixed_key_in_values`, `test_non_string_argv_entries_are_stringified`, `test_fully_redacted_uri_credentials_allowed_in_non_git_strings`) are named as must-still-pass.
- UI / UX: no CLI output change other than fewer false `di[REDACTED]` fragments.
- Architect: shared regexes stay in `capture/redaction.py`; the plan forbids copies (PR-006).
- Software engineer: the `BUG-24` two-part fix and the `existing` key set are specified exactly (PR-003, PR-008).
- Power user: a custom `sensitive_keys_regex` no longer breaks export (PR-003); `max_tracked_commands = "100"` no longer breaks the host program (PR-007).
- Novice: the Goal explains run capture, bundle export, and the gate before naming them (PR-001).
- Stakeholder: `BUG-17` is a Blocker leak of private keys; the plan keeps it in one reviewable change with its detection side (PR-005).

### Step R6

- Checked: whether the plan should become its own Set. Seven E-items over five modules in two subsystems exceed the guidance. Decision: no split. E-01's regexes are imported by E-04 and E-05, so a capture/bundle split would make one plan's fix land in the other's modules; and orchestrator `u658v4` assigns these eight bugs to this one row, which this plan cannot change. Instead each E-item now edits one source file and its test file, and the gate records `Size assessment: exception` with a cohesion rationale naming the `IPD-Z603` excess (PR-002). A capture-side (E-01 to E-03) and bundle-side (E-04 to E-06) split is recorded as a non-blocking alternative.

### Step R7

- Checked: pending plans naming these files or functions. `piuxhc` (Set `a1128-edge`, Order 2, `to-review`) proposes `os.fsdecode` for subprocess `bytes` and value heuristics on inline code. `wr3nlm` (Set `a1128-edge`, Order 6, `to-review`, its E-01) proposes PEM block redaction and END detection. `lmu6rh` (Set `a1128-compat`, `reviewed`) adds key-collision tests. Lesser overlap: `nnx2ae` (inline-code tests), `7et7z8` (`SubprocessSpy` races), `d30p1u` (`_scrub_string` performance). None has a dependency edge on `gjtlc8`.
- Duplicate work, not file overlap, is the concern: Project conventions now tell the executor to confirm an already-applied fix with this plan's tests and add only missing tests (PR-012). File overlap is handled by the runner's isolated worktrees and merge gate.

### Step S5

- Checked: whether any finding needs the human's decision. None does. Every fix restores the documented fail-closed contract; the one user-visible doc change (`inline_code`) describes stronger redaction. The size exception is a reversible structural choice with the split recorded as an alternative.

### Findings

| ID | Severity | Scope | Area | Evidence | Finding | Remediation Risk | Decision | Resolution |
|---|---|---|---|---|---|---|---|---|
| PR-001 | LOW | IN-SCOPE | Writing | Original Goal: one sentence naming four of eight defects; diagram not mapped to E-items | The Goal did not list the defects or explain run capture and bundle export. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Numbered list of eight defects with measured symptoms; flowchart by E-item. |
| PR-002 | HIGH | IN-SCOPE | R6 right-sizing | Original E-01: three modules, three bugs; E-02 and E-03 three bugs each | E-items were too broad for one focused pass. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Seven one-file E-items; `Size assessment: exception` with cohesion rationale; split recorded as alternative. |
| PR-003 | HIGH | IN-SCOPE | R4 E completeness | Probe: step-6 fix alone with `(?i)^value$` leaves `environment.variables[*].value` as `"[REDACTED]"`, a schema error | The `BUG-24` fix covered only `git.remote_url`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | E-04 Change 3 adds the `_scrub_json_tree` schema-object branch; four regexes tested for schema validity and gate pass. |
| PR-004 | MEDIUM | IN-SCOPE | R4 E correctness | Probe: `disk-<24a>` gives `di[REDACTED]`; reorder leaves it | "Reorder or unify" left the choice open and neither fixed the left boundary. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | One bounded `_OPENAI_KEY_RE`; rule ids kept; short-text tests kept. |
| PR-005 | MEDIUM | IN-SCOPE | R4 E detection | Probe: END line alone reports safe; PGP BEGIN not flagged | Flagging `Proc-Type: 4,ENCRYPTED` misses a leaked body and flags a harmless header. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | E-05 flags END and PGP BEGIN; negative tests for public key, certificate, `Proc-Type`. |
| PR-006 | MEDIUM | IN-SCOPE | R4 E correctness | `redaction.py`:397-402; probe with optional colon | The empty-password form is a token plus colon, matched by `_DIAG_URI_TOKEN_RE`, not `_DIAG_URI_USERPASS_RE`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | E-01 Change 2; bundle modules get it by import. |
| PR-007 | MEDIUM | UNDER-SCOPE | R4 E completeness | `redaction.py`:328, :335 `str(arg)`; `core.py`:55-72 | `redact_argv` still reprs `bytes`; the cap rule was unstated and could diverge from `core.py`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | E-01 Change 3; E-03 Change 3 copies the `core.py` rule. |
| PR-008 | MEDIUM | IN-SCOPE | R4 E precision | `redact.py`:317; probe of reserved-key set | "Pre-collect clean keys" did not say which set `_scrub_dict_key` receives. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | E-04 Change 2 gives the exact `existing` expression. |
| PR-009 | MEDIUM | UNDER-SCOPE | R2 test placement | Test helpers in `tests/test_invocation.py`:304, `tests/test_capture.py`:258, `tests/test_bundle_redact.py`:44, `tests/test_bundle_export.py`:212 | Tests were assigned to files without the needed helpers, and four test files were missing from Scope-Paths. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | One test file per E-item; Scope-Paths extended. |
| PR-010 | MEDIUM | IN-SCOPE | R2 evidence | Original V-01 to V-05 | V-items accepted "tests passing" without naming tests, cases, or diff hunks. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Each V-item names its diff hunks and test cases; V-07 records CI matrix status. |
| PR-011 | LOW | UNDER-SCOPE | R4 doc sync | `docs/manifest.md`:107 | The `inline_code` row describes key-name redaction only, which E-02 changes. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | E-07 updates the row; path added to Scope-Paths. |
| PR-012 | MEDIUM | IN-SCOPE | R7 duplicate work | `piuxhc`, `wr3nlm` E-01, `lmu6rh` | Three pending plans propose overlapping fixes; Deferred had no carriers. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Already-applied rule in Project conventions; Deferred bullets carry `piuxhc` and `wr3nlm`. |
| PR-013 | MEDIUM | UNDER-SCOPE | S7 execution contract | Original gate; six `IPD-C802` advisories | The gate lacked the scope fence, never-push, the rule against weakening a failing test, and lifecycle ownership. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Five-point execution contract; dashes removed. |
| PR-014 | LOW | IN-SCOPE | R2 validation set | Original E-05 command; `pyproject.toml` `addopts = "-p no:randomly"` | The closing command omitted `tests/test_capture.py` and the CI ordering mode. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | E-07 runs seven test files with `-p randomly` and bare `mypy`. |

### Decisions

| ID | Question | Chosen | Alternatives considered | Basis | Reversible |
|---|---|---|---|---|---|
| D-1 | Review tier for `gjtlc8` | `complex` | `standard` | Tier Q2 yes (secret-guarding code), Q3 broad (five modules, two subsystems) | yes |
| D-2 | Split into a new Set? | No; seven one-file E-items with a size exception | Capture-side and bundle-side child plans | Shared regexes cross the split; `u658v4` child table cannot change from here | yes |
| D-3 | `sk-` regex form | `(?<![A-Za-z0-9])sk-[A-Za-z0-9]{20,}[A-Za-z0-9_-]*` | Reorder regexes; `[A-Za-z0-9_-]{20,}` body | Fixes both tail and left-boundary defects; keeps `sk-short` and rule ids | yes |
| D-4 | Empty-password URI fix location | Optional colon in `_DIAG_URI_TOKEN_RE` | Widen `_DIAG_URI_USERPASS_RE` password group | Yields `[REDACTED]@` with no `:` residue; already-redacted forms unaffected | yes |
| D-5 | Detect encrypted keys by `Proc-Type`? | No; detect END and PGP BEGIN lines | Flag `Proc-Type: 4,ENCRYPTED` | `Proc-Type` alone is not secret; END catches a leaked body | yes |
| D-6 | Cap coercion rule | Copy `core.py` `_append_manual_subprocess_record` | Reject non-int; clamp | One rule for both caps; never crashes the host program | yes |

### Step S6

- Checked: whether the review's edits need another pass. Every E-item and V-item was rewritten, so rule 1 required one. I re-read the revised plan and swept for stale wording: "Proc-Type" as a detection target (now only a negative test), `_DIAG_URI_USERPASS_RE` as the fix target, tests in `tests/test_redaction.py` for subprocess or invocation code, "Highest E allocated: 05", and em dashes. None remain. `aw ipd sync --apply` reported nothing to sync, `aw ipd lint --phase review-finalize` reported only the two expected `IPD-Z603` advisories, and `aw check plans` printed nothing for `gjtlc8`.

AW-REVIEW: DONE
