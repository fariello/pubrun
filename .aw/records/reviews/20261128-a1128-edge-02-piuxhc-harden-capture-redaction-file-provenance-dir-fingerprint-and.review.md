# Review findings: ipd piuxhc

- Subject-Id: piuxhc
- Subject-Type: ipd
- Reviewed-At: 2026-11-29
- Reviewer: OpenCode (Claude Opus 5.5)
- Verdict: APPROVE WITH REVISIONS APPLIED

## Round 1

### Step P

- Checked: the complete text of `.aw/records/plans/pending/20261128-a1128-edge-02-piuxhc-harden-capture-redaction-file-provenance-dir-fingerprint-and.ipd.md` against `.aw/system/workflows/technical-writing/technical-writing.md` requirements 1 through 12. The plan had no diagram, bundled two to four concerns per E-item, carried three mechanism claims the code does not support, and said "N/A" for documentation sync.

### Proofreading

#### Changes
| Location | Old text summary | New text summary | Reason |
|---|---|---|---|
| `## Goal` | One paragraph listing fixes | Six numbered outcomes, a sibling-ownership paragraph, and two diagrams (environment mode handling, output close) whose labels match E-04 and E-02 | Requirements 2, 5, 12 (`PR-015`) |
| Checklist preamble | Non-template right-sizing sentence | Template right-sizing sentence (`IPD-Z603` guidance wording) | `PR-015` |
| `E-01`..`E-08` | Five E-items, each spanning two to four files | Eight E-items, each one module or one document set, with numbered expected outcomes | Requirements 2, 6; R6 followability (`PR-011`) |
| `## Findings` EC-04, EC-11, EC-12, EC-19 | "Crashes on bytes paths", "possessive quantifier", "uncaught `ValueError`" at registration, EC-19 owned here | Corrected claims, each marked "reproduced in review" where a probe confirmed it; sibling ownership named | Requirement 11 (`PR-004`, `PR-005`, `PR-006`) |
| `## Approval and execution gate` | One paragraph | Five-clause execution contract | `s7-finalize.md` gate rule (`PR-014`) |

#### Issues
| ID | Location | Ambiguity | Information needed | Recommended answer | Recommendation strength |
|---|---|---|---|---|---|

### Step T

- Checked: front matter (`- Kind: child`, `- Set: a1128-edge`, `- Order: 2`, `- Item-Dependencies: none`), 8 `- Scope-Paths:` and 5 E-items in 3 task groups before review, orchestrator `q0ncqb`.

1. Yes: it changes the recorded `environment` section on a bad mode, the `evidence_strength` of directory records, the failure record of `pubrun.open()` outputs, and `pubrun.register_*` argument validation.
2. No: it touches no commit, merge, worktree, or sandbox code.
3. Yes: three task groups across six modules (`redaction.py`, `invocation.py`, `file_io.py`, `core.py`, `dir_fingerprint.py`, `environment.py`).
4. Yes: the original `- Scope-Paths:` omitted `core.py`, the documentation, and the domain test files the change needs.
5. Yes: a redaction mistake leaks a secret into a shareable manifest, and an environment-mode mistake captures every environment variable.

AW-TIER: complex

### Step R1

- Checked: every symbol, path, and behavior the plan cites, by reading the code and by probe scripts in the gitignored `.aw/state/probe-piuxhc/` directory (removed afterwards; no tracked file changed).
  - `EC-03`: `redact_argv([b"--password", b"hunter2"])` returned `"b'--password'"`-style strings with nothing redacted. `redact_argv` has callers outside `subprocesses.py` (`tracker.py`, `invocation.py`, `core.py`, `bundle/redact.py`, `exec_wrapper/identity.py`), so a decode in the redactor is not a duplicate of `gjtlc8`.
  - `EC-11`: `{'password': 's3cr3t'}`, `{"api_key": "abc"}`, and `password='a\'b c'` leaked through `format_safe_error_detail`. The proposed "possessive quantifier" fix needs Python 3.11; `pyproject.toml` declares `requires-python = ">=3.8"`. A disjoint-alternative pattern ran in 0.0016 seconds on 40,000 characters and redacted every case.
  - New: `_DIAG_URI_USERPASS_RE` and `_DIAG_URI_TOKEN_RE` are quadratic on long scheme-character runs. `format_safe_error_detail(ValueError("a" * 20000))` took 6.9 seconds and 40,000 characters took 27.5 seconds; `redact_env_vars` and `redact_argv` took about 3.4 seconds on one 20,000-character value. The lookbehind `(?<![a-zA-Z0-9+.-])` brought all three to 0.03 seconds or less with identical output on sample URIs, and `tests/test_redaction.py`, `tests/test_bundle_redact.py`, `tests/test_bundle_share_safety.py` passed (147 tests) with the patched patterns.
  - `EC-04`: a proxy whose `flush()` and `close()` raise `OSError(28)` was recorded `hash_status = "completed"`, `evidence_strength = "verified_content"`, with the empty-file SHA-256, while 11 bytes were written; `ProvenanceFileProxy.close` swallows `flush()` errors. The `bytes` path crash needs a direct `ProvenanceFileProxy` construction: `pubrun.core.open` decodes first and `pubrun/__init__.py` does not export the class.
  - `EC-12`: `pubrun.register_input("a\x00b")` logged `failed to register file provenance ... embedded null character` and returned `None`; `docs/api.md:465-466` says invalid arguments raise. Direct calls to `hash_file_checked`, `sample_hash_file_checked`, and `fingerprint_directory` raise `ValueError`. `src/pubrun/report/reproducibility.py:4456` calls `sample_hash_file_checked` directly.
  - `EC-13`: `fingerprint_directory` with `max_content_files = 0`, with `max_hash_bytes = 1`, and on an empty directory all reported `evidence_strength = "sampled_content"` with `content_sampled_files == 0`. `sample_hash_file_checked` on a symlink to a file outside the directory returned `hash_status = "sampled"` with `is_symlink = True`. The `_inspect_local_target` `verify_digest` branch hard-codes `"sampled_content"` (`file_io.py` near line 2296).
  - `EC-14`: `mode = "allow-list"`, `"OFF"`, and `5` each captured every variable; a non-dict section raised `AttributeError`. The plan's allowlist `{"off", "allowlist", "full"}` omitted `"filtered"`, the documented default (`docs/configuration.md:147`, `default.toml:215`, schema enum at `schemas/manifest.schema.json:1433-1438`), so the original fix would have disabled environment capture for every default user.
  - `EC-18`: confirmed by reading `get_invocation`; both loops read to end of file after a single `st_size` check.
  - `EC-19`, `EC-04` chdir part: reproduced (a mismatch gave `files_hashed 2, files_failed 0`; a `chdir` recorded the wrong file), and both are owned by `ohej4n` E-01 (see R7).

### Step R2

- Checked: E/V bijection after revision (`E-01`..`E-08` with `V-01`..`V-08`, `Highest E allocated: 08`); every E-item has `Depends on` and `Execution state`; every V-item names each unit and demands pasted diffs and test output with test names. `pytest --collect-only` on the thirteen E-05 suites collected 505 tests.

### Step R3

- Checked: security and privacy effects. E-01 closes three redaction bypasses and a denial-of-service path reachable from any long exception message (35 `format_safe_error_detail` call sites; truncation happens after redaction). E-04 fails closed on a misconfigured mode without echoing the value into the manifest. E-07 removes a blocking open on an attacker-swappable path. No change adds egress or reads new data.

### Step R4

- Checked: Python 3.8 compatibility (no possessive quantifiers or atomic groups; `getattr(os, "O_NONBLOCK", 0)` for `mypy --platform win32`); standard-library-only lazy modules; tests that patch `builtins.open` and forward `*args, **kwargs` (`tests/test_file_registration.py`, `tests/test_file_io_provenance.py`) keep working because E-07 keeps `builtins.open` with an `opener`; behavior-based tests only; the CI `mypy` forms in `.github/workflows/ci.yml:257-262`.

### Step R5

- Checked: the eight personas against the revised plan.
  - QA: each case has a named assertion on returned values, manifest fields, or elapsed time.
  - Software engineer: E-02 item 3 removes the hard-coded `"sampled_content"` so the directory evidence rule lives in one function.
  - Maintainer: E-01 item 4 adds only the lookbehind, so `gjtlc8`'s empty-password change to the same patterns survives.
  - User and documentation reader: three documents change with the behavior (`PR-010`); the default `"filtered"` keeps working (`PR-001`).
  - Security: covered in R3.
  - Operations and HPC user: a full disk or quota failure on an output is no longer recorded as verified content.
  - Release manager: `CHANGELOG.md` has a declined carrier; whole-Set verification stays with `386ej4`.
  - Accessibility: not applicable (no output formatting change).

### Step R6

- Checked: whether to split the plan into a Set. Revision raised the plan to 8 E-items and 14 Scope-Paths, and `IPD-Z603` advises splitting (advisory only). Not recommended: the plan is already one child of the `a1128-edge` Set, every item is one module, and the items share one theme (capture-time evidence truthfulness).

### Step R7

- Checked: every pending `a1128` plan whose `- Scope-Paths:` overlaps this plan, for duplicate or conflicting fixes (file overlap alone is handled by the runner and is not a finding).
  - `gjtlc8` E-01 already decodes `bytes` in `SubprocessSpy._safe_shlex_split` (`BUG-20`) and applies value heuristics to `_extract_inline_code` (`BUG-21`). Removed from this plan and carried.
  - `ohej4n` E-01 already anchors `ProvenanceFileProxy` paths across `os.chdir()` (`BUG-09`) and records `files_failed` on a `verify_digest` mismatch (`BUG-13`). Removed from this plan and carried.
  - `gjtlc8` E-01 also edits `_DIAG_URI_USERPASS_RE`; E-01 item 4 states both changes must survive.
  - `skc8er` deferred `MEM-11` (FIFO open) as Medium-High risk because `os.open` plus `os.fdopen` bypasses tests that patch `builtins.open`. E-07 uses `builtins.open(..., opener=...)`, which avoids that breakage; a probe opened a FIFO in 0.0001 seconds and read a regular file normally.
  - `15v5mh` E-03 edits the same `_walk_directory_bounded` loop; E-03 item 2 states both changes must survive.

### Step S5

- Checked: `## Open questions` is `None.`. Every finding had overall Remediation Risk below Medium-High and was fixed in place from repository evidence and probes. The two design choices (the unknown-mode outcome and mode normalization) follow documented contracts and existing precedent, recorded as D-5 and D-6.

### Findings

| ID | Severity | Scope | Area | Evidence | Finding | Remediation Risk | Decision | Resolution |
|---|---|---|---|---|---|---|---|---|
| PR-001 | HIGH | IN-SCOPE | R1 / EC-14 | `docs/configuration.md:147`; `src/pubrun/resources/default.toml:215`; `schemas/manifest.schema.json:1433-1438` | The proposed mode allowlist omitted `"filtered"`, the documented default, so the fix would have stopped environment capture for every default configuration. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | E-04 accepts `off`, `allowlist`, `filtered`, `full`; a missing or `None` mode means `"filtered"`. |
| PR-002 | HIGH | UNDER-SCOPE | R1 / new | `src/pubrun/capture/redaction.py` `_DIAG_URI_USERPASS_RE`, `_DIAG_URI_TOKEN_RE`; review probe | Both URI patterns are quadratic on long scheme-character runs (27.5 seconds for a 40,000-character exception message), reachable from every `format_safe_error_detail` and `redact_env_vars` call. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | E-01 item 4 adds a leading lookbehind; probe showed 0.03 seconds or less and 147 redaction and bundle tests passing. |
| PR-003 | HIGH | IN-SCOPE | R7 | `gjtlc8` E-01 (`BUG-20`, `BUG-21`); `ohej4n` E-01 (`BUG-09`, `BUG-13`) | Four fixes (`_safe_shlex_split` bytes, inline-code heuristics, proxy `chdir` anchoring, `verify_digest` accounting) duplicated sibling plans. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Removed; each deferral carries `Carrier: gjtlc8` or `Carrier: ohej4n`. `redact_argv` decode kept because it has callers `gjtlc8` does not cover. |
| PR-004 | MEDIUM | IN-SCOPE | R1 / EC-11 | `pyproject.toml` `requires-python`; review probe | The proposed possessive-quantifier fix does not compile before Python 3.11. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | E-01 item 3 specifies disjoint alternatives and forbids possessive and atomic forms. |
| PR-005 | MEDIUM | IN-SCOPE | R1 / EC-04 | `pubrun.core.open`; `src/pubrun/__init__.py` | The "crashes on bytes paths" claim is unreachable through the public API; the real defect is a failed flush or close recorded as verified content. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Finding row corrected; E-02 item 2 records `failed`/`unavailable`; the direct-constructor case carries `Carrier-Declined`. |
| PR-006 | MEDIUM | IN-SCOPE | R1 / EC-12 | `docs/api.md:465-466`; `src/pubrun/core.py` `_validate_file_registration_args`; review probe | Registration does not raise on a NUL path (it logs and returns `None`), contradicting the documented contract; the plan called it an uncaught crash. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | E-02 item 1 adds the NUL check to both validators; `src/pubrun/core.py` added to Scope-Paths. |
| PR-007 | MEDIUM | IN-SCOPE | R4 / R7 | `skc8er` `MEM-11` deferral; `tests/test_file_registration.py`, `tests/test_file_io_provenance.py` `builtins.open` patches | A plain `os.open` FIFO fix would break tests that patch `builtins.open`, the reason `skc8er` deferred it. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | E-07 item 2 uses `builtins.open(..., opener=...)` with `getattr(os, "O_NONBLOCK", 0)`. |
| PR-008 | MEDIUM | UNDER-SCOPE | R1 / EC-13 | `src/pubrun/capture/file_io.py` `_inspect_local_target` (`record["evidence_strength"] = "sampled_content"`); review probe | Fixing `evidence_strength` in `fingerprint_directory` alone leaves the `verify_digest` path hard-coding `"sampled_content"`; sampled symlink results were not rejected. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | E-02 item 3 copies the computed value; E-03 item 3 rejects `is_symlink` sample results. |
| PR-009 | MEDIUM | IN-SCOPE | R1 / EC-14 | `src/pubrun/tracker.py:2445-2470`; schema enum | The plan did not say what an unknown mode records; echoing the raw mode breaks the schema enum, and the case of `"OFF"` was unspecified. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | E-04 items 3-4: normalize case; unknown values record `status = "failed"` with no `mode` and no echoed value. |
| PR-010 | MEDIUM | UNDER-SCOPE | Doc sync | `docs/configuration.md:147`, `:279`; `docs/api.md:480-482`; `docs/manifest.md:553` | Doc sync said "N/A", but E-02, E-03, and E-04 change documented contracts. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Added E-08 and V-08 and the three documents to Scope-Paths. |
| PR-011 | MEDIUM | IN-SCOPE | R6 / R2 | plan E-01..E-05 (before revision) | E-items bundled two to four unrelated concerns, and their V-items checked them in one pass. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Restructured into eight items, one module or document set each, with per-case V evidence. |
| PR-012 | MEDIUM | UNDER-SCOPE | R4 | plan validation (before revision); `.github/workflows/ci.yml:257-262`; `AGENTS.md` Matrix-validation discipline | Validation ran plain `mypy` only, omitted suites guarding the changed contracts, and had no skip-reporting or CI-matrix note. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | E-05 runs thirteen suites and three `mypy` platforms; Required tests items 4-5 add skip reporting and the matrix note. |
| PR-013 | MEDIUM | IN-SCOPE | R1 / EC-18 | `src/pubrun/capture/invocation.py` `get_invocation`; `docs/configuration.md:202` | The bound for the MD5 loop did not preserve `max_md5_bytes = 0` meaning uncapped. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | E-06 item 2 keeps `0` uncapped and caps reads at the limit plus one byte. |
| PR-014 | MEDIUM | UNDER-SCOPE | S7 gate | plan gate (before revision); `s7-finalize.md` | The gate lacked the open-questions gate, scope fence, paste-actual-output rule, never-push, and conditional finalize ownership. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Five-clause execution contract. |
| PR-015 | LOW | IN-SCOPE | Step P | plan Goal and preamble (before revision) | No diagram, non-template right-sizing sentence, long Goal paragraph. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Rewrote the Goal with numbered outcomes and two diagrams; used the template sentence. |

### Decisions

| ID | Question | Chosen | Alternatives considered | Basis | Reversible |
|---|---|---|---|---|---|
| D-1 | Review depth | `complex` | `standard` | Step T answers 1, 3, 4, and 5 are yes; redaction is security-critical. | yes |
| D-2 | What to do with the four sibling duplicates (`PR-003`) | Remove and carry to `gjtlc8` and `ohej4n` | Keep both fixes here | Two plans editing the same functions differently is a merge conflict; the siblings already specify the fixes. | yes |
| D-3 | Keep a `bytes` decode in `redact_argv` | Keep | Drop as a `gjtlc8` duplicate | `redact_argv` has callers in `tracker.py`, `invocation.py`, `core.py`, `bundle/redact.py`, and `exec_wrapper/identity.py` that `gjtlc8` does not touch. | yes |
| D-4 | Split the plan (R6) | No split | Split into redaction and file-provenance child plans | Already one child of a Set; each item is one module; `IPD-Z603` is advisory. | yes |
| D-5 | Outcome of an unrecognized environment mode (`PR-009`) | `status = "failed"`, no `mode`, no variables, one warning | `status = "suppressed"` with a detail | `failed` surfaces in the top-level `capture_state.detail` (`tracker.py:2445-2470`), so a misconfiguration is visible; `suppressed` reads as an intended opt-out. Both capture nothing. | yes |
| D-6 | Case-normalize the mode (`PR-009`) | `.strip().lower()` | Exact match only | `"OFF"` is an obvious intent to suppress; normalization keeps recorded values inside the schema enum. | yes |
| D-7 | FIFO-safe open mechanism (`PR-007`) | `builtins.open(..., opener=...)` with `O_NONBLOCK` | `os.open` plus `os.fdopen`; defer as `skc8er` did | Keeps `builtins.open` patches working; probe confirmed FIFO and regular-file behavior. | yes |

### Step S6

- Checked: E-06 through E-08 and V-06 through V-08 were added, and `- Scope-Paths:` changed. Per `steps/s6-rereview.md` rule 1, a second pass is required.

AW-REVIEW: AGAIN

## Round 2

### Step P

- Checked: re-read the full revised plan against requirements 1 through 12. Swept for stale wording (`possessive`, `N/A`, `test_capture_engine_bugs`, `subprocesses.py` in Scope-Paths): none remain in normative text. Added the logger detail to E-04 item 4 because `environment.py` has no logger today.

### Step R1

- Checked: re-verified every line reference added in Round 1 (`docs/api.md:465-466`, `:480-482`; `docs/configuration.md:147`, `:202`, `:279`; `docs/manifest.md:288`, `:553`; `default.toml:215`; `schemas/manifest.schema.json:1433-1438`; `tracker.py:2445-2470`; `tests/test_config_capture_modes.py:370-376`; `reproducibility.py:4456`; `.github/workflows/ci.yml:257-262`; the test names cited by V-03 and V-06, which resolve). Replaced two bare `core.py` line citations with the `pubrun.core.open` symbol and a quoted line (`IPD-C801`).

### Step R2

- Checked: `aw ipd lint --phase review-finalize --agent` exits `0` (`outcome: clean`, errors `0`, warnings `0`, two `IPD-Z603` advisories). Bijection `E-01`..`E-08` with `V-01`..`V-08` holds; `Highest E allocated: 08`.

### Step R7

- Checked: carriers `gjtlc8` and `ohej4n` exist in `.aw/records/plans/pending/`; E-01 notes the shared URI-pattern edit with `gjtlc8`, and E-03 notes the shared walk loop with `15v5mh`; no new duplicate fix introduced.

### Step S5

- Checked: `## Open questions` remains `None.`; no new finding and no human decision.

### Findings

| ID | Severity | Scope | Area | Evidence | Finding | Remediation Risk | Decision | Resolution |
|---|---|---|---|---|---|---|---|---|

### Step S6

- Checked: Round 2 changed wording and citations only. No E-item, V-item, Scope-Path, or dependency changed. Ready to finalize.

AW-REVIEW: DONE
