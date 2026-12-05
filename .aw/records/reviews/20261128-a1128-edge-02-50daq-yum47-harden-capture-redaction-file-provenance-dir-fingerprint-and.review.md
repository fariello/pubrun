---
subject: 50daq-yum47
subject_type: ipd
---
<!-- aw-managed: review metadata lives in .aw/records/meta/50daq-yum47.jsonl; use aw show 50daq-yum47; agents read .aw/AGENT_QUICKSTART.md -->
# Review findings: ipd 50daq-yum47

## Round 1

### Step P

- Checked: the complete text of `.aw/records/plans/pending/20261128-a1128-edge-02-50daq-yum47-harden-capture-redaction-file-provenance-dir-fingerprint-and.ipd.md` against `.aw/system/workflows/technical-writing/technical-writing.md` requirements 1 through 12. The plan had no diagram, bundled two to four concerns per E-item, carried three mechanism claims the code does not support, and said "N/A" for documentation sync.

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

- Checked: front matter (`- Kind: child`, `- Set: a1128-edge`, `- Order: 2`, `- Item-Dependencies: none`), 8 `- Scope-Paths:` and 5 E-items in 3 task groups before review, orchestrator `16mer-gug58`.

1. Yes: it changes the recorded `environment` section on a bad mode, the `evidence_strength` of directory records, the failure record of `pubrun.open()` outputs, and `pubrun.register_*` argument validation.
2. No: it touches no commit, merge, worktree, or sandbox code.
3. Yes: three task groups across six modules (`redaction.py`, `invocation.py`, `file_io.py`, `core.py`, `dir_fingerprint.py`, `environment.py`).
4. Yes: the original `- Scope-Paths:` omitted `core.py`, the documentation, and the domain test files the change needs.
5. Yes: a redaction mistake leaks a secret into a shareable manifest, and an environment-mode mistake captures every environment variable.

AW-TIER: complex

### Step R1

- Checked: every symbol, path, and behavior the plan cites, by reading the code and by probe scripts in the gitignored `.aw/state/probe-50daq-yum47/` directory (removed afterwards; no tracked file changed).
  - `EC-03`: `redact_argv([b"--password", b"hunter2"])` returned `"b'--password'"`-style strings with nothing redacted. `redact_argv` has callers outside `subprocesses.py` (`tracker.py`, `invocation.py`, `core.py`, `bundle/redact.py`, `exec_wrapper/identity.py`), so a decode in the redactor is not a duplicate of `76joj-xun68`.
  - `EC-11`: `{'password': 's3cr3t'}`, `{"api_key": "abc"}`, and `password='a\'b c'` leaked through `format_safe_error_detail`. The proposed "possessive quantifier" fix needs Python 3.11; `pyproject.toml` declares `requires-python = ">=3.8"`. A disjoint-alternative pattern ran in 0.0016 seconds on 40,000 characters and redacted every case.
  - New: `_DIAG_URI_USERPASS_RE` and `_DIAG_URI_TOKEN_RE` are quadratic on long scheme-character runs. `format_safe_error_detail(ValueError("a" * 20000))` took 6.9 seconds and 40,000 characters took 27.5 seconds; `redact_env_vars` and `redact_argv` took about 3.4 seconds on one 20,000-character value. The lookbehind `(?<![a-zA-Z0-9+.-])` brought all three to 0.03 seconds or less with identical output on sample URIs, and `tests/test_redaction.py`, `tests/test_bundle_redact.py`, `tests/test_bundle_share_safety.py` passed (147 tests) with the patched patterns.
  - `EC-04`: a proxy whose `flush()` and `close()` raise `OSError(28)` was recorded `hash_status = "completed"`, `evidence_strength = "verified_content"`, with the empty-file SHA-256, while 11 bytes were written; `ProvenanceFileProxy.close` swallows `flush()` errors. The `bytes` path crash needs a direct `ProvenanceFileProxy` construction: `pubrun.core.open` decodes first and `pubrun/__init__.py` does not export the class.
  - `EC-12`: `pubrun.register_input("a\x00b")` logged `failed to register file provenance ... embedded null character` and returned `None`; `docs/api.md:465-466` says invalid arguments raise. Direct calls to `hash_file_checked`, `sample_hash_file_checked`, and `fingerprint_directory` raise `ValueError`. `src/pubrun/report/reproducibility.py:4456` calls `sample_hash_file_checked` directly.
  - `EC-13`: `fingerprint_directory` with `max_content_files = 0`, with `max_hash_bytes = 1`, and on an empty directory all reported `evidence_strength = "sampled_content"` with `content_sampled_files == 0`. `sample_hash_file_checked` on a symlink to a file outside the directory returned `hash_status = "sampled"` with `is_symlink = True`. The `_inspect_local_target` `verify_digest` branch hard-codes `"sampled_content"` (`file_io.py` near line 2296).
  - `EC-14`: `mode = "allow-list"`, `"OFF"`, and `5` each captured every variable; a non-dict section raised `AttributeError`. The plan's allowlist `{"off", "allowlist", "full"}` omitted `"filtered"`, the documented default (`docs/configuration.md:147`, `default.toml:215`, schema enum at `schemas/manifest.schema.json:1433-1438`), so the original fix would have disabled environment capture for every default user.
  - `EC-18`: confirmed by reading `get_invocation`; both loops read to end of file after a single `st_size` check.
  - `EC-19`, `EC-04` chdir part: reproduced (a mismatch gave `files_hashed 2, files_failed 0`; a `chdir` recorded the wrong file), and both are owned by `67bev-pux26` E-01 (see R7).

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
  - Maintainer: E-01 item 4 adds only the lookbehind, so `76joj-xun68`'s empty-password change to the same patterns survives.
  - User and documentation reader: three documents change with the behavior (`PR-010`); the default `"filtered"` keeps working (`PR-001`).
  - Security: covered in R3.
  - Operations and HPC user: a full disk or quota failure on an output is no longer recorded as verified content.
  - Release manager: `CHANGELOG.md` has a declined carrier; whole-Set verification stays with `56yej-vod44`.
  - Accessibility: not applicable (no output formatting change).

### Step R6

- Checked: whether to split the plan into a Set. Revision raised the plan to 8 E-items and 14 Scope-Paths, and `IPD-Z603` advises splitting (advisory only). Not recommended: the plan is already one child of the `a1128-edge` Set, every item is one module, and the items share one theme (capture-time evidence truthfulness).

### Step R7

- Checked: every pending `a1128` plan whose `- Scope-Paths:` overlaps this plan, for duplicate or conflicting fixes (file overlap alone is handled by the runner and is not a finding).
  - `76joj-xun68` E-01 already decodes `bytes` in `SubprocessSpy._safe_shlex_split` (`BUG-20`) and applies value heuristics to `_extract_inline_code` (`BUG-21`). Removed from this plan and carried.
  - `67bev-pux26` E-01 already anchors `ProvenanceFileProxy` paths across `os.chdir()` (`BUG-09`) and records `files_failed` on a `verify_digest` mismatch (`BUG-13`). Removed from this plan and carried.
  - `76joj-xun68` E-01 also edits `_DIAG_URI_USERPASS_RE`; E-01 item 4 states both changes must survive.
  - `72miz-xif46` deferred `MEM-11` (FIFO open) as Medium-High risk because `os.open` plus `os.fdopen` bypasses tests that patch `builtins.open`. E-07 uses `builtins.open(..., opener=...)`, which avoids that breakage; a probe opened a FIFO in 0.0001 seconds and read a regular file normally.
  - `94wej-gim89` E-03 edits the same `_walk_directory_bounded` loop; E-03 item 2 states both changes must survive.

### Step S5

- Checked: `## Open questions` is `None.`. Every finding had overall Remediation Risk below Medium-High and was fixed in place from repository evidence and probes. The two design choices (the unknown-mode outcome and mode normalization) follow documented contracts and existing precedent, recorded as D-5 and D-6.

### Findings

| ID | Severity | Scope | Area | Evidence | Finding | Remediation Risk | Decision | Resolution |
|---|---|---|---|---|---|---|---|---|
| PR-001 | HIGH | IN-SCOPE | R1 / EC-14 | `docs/configuration.md:147`; `src/pubrun/resources/default.toml:215`; `schemas/manifest.schema.json:1433-1438` | The proposed mode allowlist omitted `"filtered"`, the documented default, so the fix would have stopped environment capture for every default configuration. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | E-04 accepts `off`, `allowlist`, `filtered`, `full`; a missing or `None` mode means `"filtered"`. |
| PR-002 | HIGH | UNDER-SCOPE | R1 / new | `src/pubrun/capture/redaction.py` `_DIAG_URI_USERPASS_RE`, `_DIAG_URI_TOKEN_RE`; review probe | Both URI patterns are quadratic on long scheme-character runs (27.5 seconds for a 40,000-character exception message), reachable from every `format_safe_error_detail` and `redact_env_vars` call. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | E-01 item 4 adds a leading lookbehind; probe showed 0.03 seconds or less and 147 redaction and bundle tests passing. |
| PR-003 | HIGH | IN-SCOPE | R7 | `76joj-xun68` E-01 (`BUG-20`, `BUG-21`); `67bev-pux26` E-01 (`BUG-09`, `BUG-13`) | Four fixes (`_safe_shlex_split` bytes, inline-code heuristics, proxy `chdir` anchoring, `verify_digest` accounting) duplicated sibling plans. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Removed; each deferral carries `Carrier: 76joj-xun68` or `Carrier: 67bev-pux26`. `redact_argv` decode kept because it has callers `76joj-xun68` does not cover. |
| PR-004 | MEDIUM | IN-SCOPE | R1 / EC-11 | `pyproject.toml` `requires-python`; review probe | The proposed possessive-quantifier fix does not compile before Python 3.11. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | E-01 item 3 specifies disjoint alternatives and forbids possessive and atomic forms. |
| PR-005 | MEDIUM | IN-SCOPE | R1 / EC-04 | `pubrun.core.open`; `src/pubrun/__init__.py` | The "crashes on bytes paths" claim is unreachable through the public API; the real defect is a failed flush or close recorded as verified content. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Finding row corrected; E-02 item 2 records `failed`/`unavailable`; the direct-constructor case carries `Carrier-Declined`. |
| PR-006 | MEDIUM | IN-SCOPE | R1 / EC-12 | `docs/api.md:465-466`; `src/pubrun/core.py` `_validate_file_registration_args`; review probe | Registration does not raise on a NUL path (it logs and returns `None`), contradicting the documented contract; the plan called it an uncaught crash. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | E-02 item 1 adds the NUL check to both validators; `src/pubrun/core.py` added to Scope-Paths. |
| PR-007 | MEDIUM | IN-SCOPE | R4 / R7 | `72miz-xif46` `MEM-11` deferral; `tests/test_file_registration.py`, `tests/test_file_io_provenance.py` `builtins.open` patches | A plain `os.open` FIFO fix would break tests that patch `builtins.open`, the reason `72miz-xif46` deferred it. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | E-07 item 2 uses `builtins.open(..., opener=...)` with `getattr(os, "O_NONBLOCK", 0)`. |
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
| D-2 | What to do with the four sibling duplicates (`PR-003`) | Remove and carry to `76joj-xun68` and `67bev-pux26` | Keep both fixes here | Two plans editing the same functions differently is a merge conflict; the siblings already specify the fixes. | yes |
| D-3 | Keep a `bytes` decode in `redact_argv` | Keep | Drop as a `76joj-xun68` duplicate | `redact_argv` has callers in `tracker.py`, `invocation.py`, `core.py`, `bundle/redact.py`, and `exec_wrapper/identity.py` that `76joj-xun68` does not touch. | yes |
| D-4 | Split the plan (R6) | No split | Split into redaction and file-provenance child plans | Already one child of a Set; each item is one module; `IPD-Z603` is advisory. | yes |
| D-5 | Outcome of an unrecognized environment mode (`PR-009`) | `status = "failed"`, no `mode`, no variables, one warning | `status = "suppressed"` with a detail | `failed` surfaces in the top-level `capture_state.detail` (`tracker.py:2445-2470`), so a misconfiguration is visible; `suppressed` reads as an intended opt-out. Both capture nothing. | yes |
| D-6 | Case-normalize the mode (`PR-009`) | `.strip().lower()` | Exact match only | `"OFF"` is an obvious intent to suppress; normalization keeps recorded values inside the schema enum. | yes |
| D-7 | FIFO-safe open mechanism (`PR-007`) | `builtins.open(..., opener=...)` with `O_NONBLOCK` | `os.open` plus `os.fdopen`; defer as `72miz-xif46` did | Keeps `builtins.open` patches working; probe confirmed FIFO and regular-file behavior. | yes |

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

- Checked: carriers `76joj-xun68` and `67bev-pux26` exist in `.aw/records/plans/pending/`; E-01 notes the shared URI-pattern edit with `76joj-xun68`, and E-03 notes the shared walk loop with `94wej-gim89`; no new duplicate fix introduced.

### Step S5

- Checked: `## Open questions` remains `None.`; no new finding and no human decision.

### Findings

| ID | Severity | Scope | Area | Evidence | Finding | Remediation Risk | Decision | Resolution |
|---|---|---|---|---|---|---|---|---|

### Step S6

- Checked: Round 2 changed wording and citations only. No E-item, V-item, Scope-Path, or dependency changed. Ready to finalize.

AW-REVIEW: DONE

## Round 3

### Step P

- Checked: the complete text of `.aw/records/plans/pending/20261128-a1128-edge-02-50daq-yum47-harden-capture-redaction-file-provenance-dir-fingerprint-and.ipd.md` against `.aw/system/workflows/technical-writing/technical-writing.md` requirements 1 through 12, spec Section 11.1 citation conventions, and structural preservation constraints. Working tree was clean at start (`git status --short` empty), so pre-review snapshot commit was skipped unchanged. Preflight `aw ipd lint --phase author --agent` exited `0` (`outcome: clean`, 2 `IPD-Z603` info advisories). Found bare line-number citations (`docs/configuration.md:202`, `docs/api.md:465-466`, `reproducibility.py:4456`, `default.toml:215`, `schemas/manifest.schema.json:1433-1438`, `tracker.py:2445-2470`, `docs/manifest.md:288`, `.github/workflows/ci.yml:257-262`), unquoted Mermaid labels containing semicolons/commas, ambiguous `"and None gives mode == 'filtered'"` phrasing in E-04 item 6 (`PR-018`), non-pointer test-function-name phrasing in V-03 and V-06, missing no-dash rule in E-08 and missing `grep` exit-1 note in V-08 (`PR-023`), and `- Size assessment: standard` despite two `IPD-Z603` advisories (`PR-024`).

### Proofreading

#### Changes
| Location | Old text summary | New text summary | Reason |
|---|---|---|---|
| `## Goal` diagrams | Unquoted Mermaid node labels with commas and semicolons | Quoted Mermaid node labels preserving exact wording | Technical writing req 12; Mermaid syntax safety (`PR-024`) |
| `E-01`, `V-01`, `## Findings` (`EC-03`, `EC-11`), `## Deferred` | Omitted `import os`, `bytearray` support, safe `match.groupdict().get("q") or ""` in `_replace_kv`, embedded-JSON test; stale `76joj-xun68` E-01 refs | Specified `import os`, `os.fsdecode(bytes(arg))`, `match.groupdict().get("q") or ""`, embedded-JSON diagnostic test; updated `76joj-xun68` refs to E-01/E-02/E-03 | R1/R4 correctness & R7 cross-plan consistency (`PR-016`, `PR-021`) |
| `E-02`, `V-02` | `format_safe_error_detail(exc)` without config; omitted `observation_time = "at_close"`, `hash_algorithm = None`, and flush-only error case | Passed `getattr(self._run, "config", None)`, specified schema fields across all levels, added flush-only test case | R1/R4 schema & redaction completeness (`PR-017`) |
| `E-03`, `V-03` | No `_WalkOutcome` change field distinct from `error_detail`; symlink check only inside `res_status == "sampled"` | Added `_WalkOutcome` change field handled before `error_detail` and pre-dispatch `res.get("is_symlink") is True` check; pointer phrasing in V-03 | R1/R4 completeness & R2 (`PR-019`, `PR-024`) |
| `E-04`, `V-04` | Ambiguous `"and None gives mode == 'filtered'"`; unstated precedence between invalid `mode` and `depth = "off"` | Explicit `{"capture": {"environment": {"mode": None}}}` vs `get_environment(None)` (`failed`); explicit `mode`-before-`depth` precedence matching Diagram 1 | Technical writing req 5 & R1 (`PR-018`) |
| `E-06`, `V-06` | `limit + 1` in items 1-2 vs `cap + 1 chunk` in item 3; bare `builtins.open` patch phrasing | Explicit `min(chunk_size, limit + 1 - bytes_read)` and `monkeypatch.setattr(builtins, "open", ...)` (or `raising=False`); pointer phrasing in V-06 | R1/R2 executability (`PR-020`, `PR-024`) |
| `E-05`, `E-08`, `V-05`, `V-08`, `## Findings` (`EC-19`), `## Deferred`, `## Approval and execution gate` | Omitted `test_security_hardening.py`, `test_hook_ownership_rollback.py`, `--no-cov -p randomly`; omitted `docs/api.md` `verify_digest` bullet and E-08 no-dash rule; stale `67bev-pux26` E-01 ref; `- Size assessment: standard` | Added missing test suites and `--no-cov -p randomly`, added `verify_digest` bullet and no-dash rule, fixed `67bev-pux26` E-02 ref, anchored citations, set `- Size assessment: exception` with rationale | R4 CI/doc parity, R7, Section 11.1, R6 (`PR-021`, `PR-022`, `PR-023`, `PR-024`) |

#### Issues
| ID | Location | Ambiguity | Information needed | Recommended answer | Recommendation strength |
|---|---|---|---|---|---|

### Step T

- Checked: front matter (`- Kind: child`, `- Set: a1128-edge`, `- Order: 2`, `- Item-Dependencies: none`), 14 `- Scope-Paths:`, 8 E-items in 3 task groups, orchestrator `16mer-gug58`.

1. Yes: changes `environment` section behavior on unrecognized mode, directory `evidence_strength` when no content is sampled, `pubrun.open()` failed-output records, and `pubrun.register_*` NUL-path validation.
2. No: touches no commit, merge, worktree, leak-sanitizer, or sandbox code (does harden security-critical capture redaction).
3. Yes: 8 E-items across 3 task groups spanning 6 production modules (`redaction.py`, `invocation.py`, `file_io.py`, `core.py`, `dir_fingerprint.py`, `environment.py`), 3 doc files, and 5 test files.
4. Yes: `- Scope-Paths:` lists all 14 modified files accurately.
5. Yes: redaction or environment-mode regressions can leak secrets into shareable manifests or fail silently on corrupted outputs.

AW-TIER: complex

### Step R1

- Checked: every cited file, symbol, schema, doc, and sibling plan directly in the workspace:
  - `src/pubrun/capture/redaction.py`: imports (`1-6`, no `import os`), `redact_argv:322-393`, `_DIAG_URI_USERPASS_RE:397-399`, `_DIAG_URI_TOKEN_RE:400-402`, `_DIAG_VAL_SUBPATTERN:404`, `_DIAG_KV_EQ_RE:405-410`, `_DIAG_KV_COLON_RE:411-416`, `_redact_diagnostic_message:456-475` (confirms `_replace_kv` at lines 466-473 is shared by `_DIAG_KV_EQ_RE` and `_DIAG_KV_COLON_RE`, and `_redact_value_string_heuristics` runs at line 463 before `_DIAG_KV_COLON_RE`).
  - `src/pubrun/capture/invocation.py`: `get_invocation:178-456` (script SHA-256 loop `247-255`, MD5 loop `364-384`, bare `open()` calls).
  - `src/pubrun/capture/file_io.py`: `hash_file_checked:628-993`, `sample_hash_file_checked:1014-1400`, `_validate_registration_args:1422-1490`, `_inspect_local_target:2083-2450` (hard-coded `"sampled_content"` at line 2296), `ProvenanceFileProxy.close:3433-3458`, `_register_provenance:3472-3602`.
  - `src/pubrun/core.py`: `_validate_file_registration_args:1400-1436`, `register_file`/`register_input`/`register_output:1438-1640`, `open:1643-1690` (decodes `bytes` at lines 1681-1682).
  - `src/pubrun/capture/dir_fingerprint.py`: `_WalkOutcome:183-198`, `_walk_directory_bounded:243-350`, `fingerprint_directory:419-800` (lines 571-586, 637-744, 783-791).
  - `src/pubrun/capture/environment.py`: `_allowlist_patterns:8-12`, `get_environment:15-54` (confirms no `logging` import today, defaults to `"full"`, checks `mode == "off" or cfg.get("depth") == "off"`).
  - Docs & schema: `docs/configuration.md:143-150,195-203,259-282`, `docs/api.md:445-505` (confirms `verify_digest` bullet at line 452 also hard-codes `"sampled_content"` for `dir_fingerprint_v1`), `docs/manifest.md:282-300,539-560`, `schemas/manifest.schema.json:1421-1451,2858-2905`.
  - Tests: `tests/test_file_io_provenance.py:225-288` (`_spy_open(*args, **kwargs)`), `tests/test_file_registration.py:605-650` (`_counting_open(file, *args, **kwargs)`), `tests/test_dir_fingerprint.py:150-185,605-650` (`empty_dir` asserts `"sampled_content"`; `max_content_files=0` does not), `tests/test_config_capture_modes.py:347-420`, `tests/test_capture_engines.py:18-71`, `tests/test_security_hardening.py:14,185-230`, `tests/test_hook_ownership_rollback.py:18,29-105`.
- Found: `PR-016`, `PR-017`, `PR-018`, `PR-019`, `PR-020`, `PR-021`, `PR-023`, `PR-024`.

### Step R2

- Checked: E/V bijection (`E-01`..`E-08` mapped 1:1 to `V-01`..`V-08`, `Highest E allocated: 08`), `- Scope-Paths:` completeness (all 14 paths match), `- Item-Dependencies: none`, five-clause execution contract in `## Approval and execution gate`, runtime-demonstration reachability (all V-items demand diffs, pytest outputs, mypy outputs, or grep checks reachable through E-01..E-08), and non-binding test-name pointer convention.
- Found: `PR-020` (read-cap wording and `builtins.open` patch phrasing), `PR-022` (missing `test_security_hardening.py`, `test_hook_ownership_rollback.py`, `--no-cov -p randomly`), `PR-024` (pointer phrasing in V-03/V-06).
- Verified finalize lint after revisions: `aw ipd lint --phase review-finalize --agent` exits `0` (`outcome: clean`, 0 errors, 0 warnings, 2 `IPD-Z603` info advisories).

### Step R3

- Checked: security and privacy across all six code changes. E-01 closes quoted-key, escaped-quote, and `bytes` argv redaction bypasses plus quadratic regex DoS in `_DIAG_URI_*` while preserving `_replace_kv` safety on `key=val` diagnostics (`PR-016`). E-02 passes `self._run.config` into `format_safe_error_detail` so custom secret patterns apply on failed output close (`PR-017`). E-04 fails closed on unrecognized environment modes without reading `os.environ` or echoing raw values into the manifest. E-03 narrows symlink TOCTOU across both `scandir` and all `sample_hash_file_checked` statuses (`PR-019`). E-07 prevents FIFO blocking via `O_NONBLOCK` without breaking `builtins.open` tests. No unaddressed security issues remain.

### Step R4

- Checked: A (correctness/data integrity: `_replace_kv` `IndexError` prevented in `PR-016`, schema fields on failed close in `PR-017`, `_WalkOutcome` change field and pre-dispatch symlink check in `PR-019`, `mode`-before-`depth` in `PR-018`, bounded `min(...)` reads in `PR-020`), C (reuses `os.fsdecode`, `format_safe_error_detail`, `builtins.open` opener, `FileIoBudgetTracker`), D (anti-regression: confirmed `empty_dir` stays `"sampled_content"`, `builtins.open` patches forward `**kwargs`, `test_security_hardening.py` and `test_hook_ownership_rollback.py` added in `PR-022`), E (CI parity with `--no-cov -p randomly`, 3-platform `mypy`, skip reporting, matrix note), F (KISS, Python 3.8 stdlib-only lazy modules), right-sizing (8 focused E-items; `- Size assessment: exception` documented in `PR-024`), and spec/doc sync (`docs/api.md` `verify_digest` bullet and E-08 no-dash rule added in `PR-023`).

### Step R5

- Checked: all eight reviewer personas against the revised plan:
  - QA / QC: caught `_replace_kv` `IndexError` on `_DIAG_KV_EQ_RE` (`PR-016`), missing schema fields on failed output close (`PR-017`), ambiguous `None` test in E-04 (`PR-018`), and missed symlink outcomes in E-03 (`PR-019`).
  - Testing & regression: added `test_security_hardening.py`, `test_hook_ownership_rollback.py`, `--no-cov -p randomly` (`PR-022`), embedded-JSON diagnostic test (`PR-016`), and flush-only failure test (`PR-017`).
  - UI / UX: aligned `docs/api.md` `verify_digest` bullet alongside directory paragraph and added E-08 no-dash rule (`PR-023`).
  - Architect: clean `_WalkOutcome` change field vs `error_detail`, consistent `bytes`/`bytearray` decoding with `76joj-xun68`, and clean `mode`-before-`depth` validation.
  - Software engineer: explicit `import os` in `redaction.py`, `min(chunk_size, limit + 1 - bytes_read)` bound, and `builtins.open` monkeypatch accuracy (`PR-016`, `PR-020`).
  - Power user / HPC operator: failed NFS/quota flush or close is reliably recorded as `failed`/`unavailable`, and FIFO swaps cannot hang hashing.
  - Novice: clear diagrams and plain-language docs; misconfigured `[capture.environment].mode` surfaces cleanly in top-level `capture_state.detail`.
  - Stakeholder: `CHANGELOG.md` declined per release-notes policy; whole-Set verification stays with `56yej-vod44`.

### Step R6

- Checked: decomposition and splitting (`IPD-Z603` info advisories: 8 E-items vs guidance 5; 14 work Scope-Paths vs guidance 8). Splitting is NOT recommended: `50daq-yum47` is already Order 02 of Set `a1128-edge` (referenced by orchestrator `16mer-gug58` and `56yej-vod44`), 8 of 14 Scope-Paths are test and doc files, and each E-item maps cleanly to one module or one doc/validation pass. Updated `- Size assessment: exception` with `- Cohesion rationale:` (`PR-024`, Decision `D-5`).

### Step R7

- Checked: Set `a1128-edge` orchestrator `16mer-gug58` and child `56yej-vod44` (`- Item-Dependencies: ..., executed:50daq-yum47, ...`), plus cross-Set overlapping plans `76joj-xun68` (`a1128-bugs` Order 03), `67bev-pux26` (`a1128-bugs` Order 02), `94wej-gim89` (`a1128-memres` Order 03), `72miz-xif46` (`a1128-memres` Order 00), and `69puy-fex94` (`a1128-compat` Order 03).
- Found and fixed: updated stale `76joj-xun68` references (`E-01` Change 3 for `redact_argv` `bytes`/`bytearray`, `E-01` Change 2 for `_DIAG_URI_TOKEN_RE` `:?` without widening `_DIAG_URI_USERPASS_RE`, `E-02` for `_extract_inline_code`, `E-03` for `subprocesses.py`) and updated stale `67bev-pux26` `BUG-13` reference from E-01 to E-02 (`PR-021`). Verified `94wej-gim89` E-03 (`_walk_directory_bounded` bounded top-k) composes cleanly with `50daq-yum47` E-03's pre-`scandir` `lstat` re-check.

### Step S5

- Checked: `## Open questions` is `None.`. Every Round 3 finding (`PR-016`..`PR-024`) had Low overall Remediation Risk and was fixed in place from repository evidence. All 5 Round 3 decisions are reversible (`Reversible: yes`). Zero blocking or human-only questions remain; required lane outcome JSON carries `"questions": []`.

### Findings

| ID | Severity | Scope | Area | Evidence | Finding | Remediation Risk | Decision | Resolution |
|---|---|---|---|---|---|---|---|---|
| PR-016 | HIGH | IN-SCOPE | R1 / R4 / EC-11 | `src/pubrun/capture/redaction.py:1-6`, `:405-416`, `:463`, `:466-473` (`_replace_kv`, `_DIAG_KV_EQ_RE`, `_DIAG_KV_COLON_RE`) | `_replace_kv` is shared by `_DIAG_KV_EQ_RE` (no `q` group) and `_DIAG_KV_COLON_RE` (adds `(?P<q>["']?)`), so `match.group("q")` would raise `IndexError` on every `key=val` diagnostic; `redaction.py` lacks `import os` and `76joj-xun68` E-01 also decodes `bytearray`; bare `'{"api_key": "abc123"}'` hits `_redact_value_string_heuristics` instead of `_DIAG_KV_COLON_RE`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Updated E-01 and V-01 to specify `import os`, `os.fsdecode(bytes(arg))`, `q = match.groupdict().get("q") or ""` in `_replace_kv`, and an embedded-JSON test (`'failed: {"api_key": "abc123"}'`) alongside `key=value` (recommendation strength: `very strong`). |
| PR-017 | HIGH | IN-SCOPE | R1 / R4 / EC-04 | `src/pubrun/capture/file_io.py:3433-3458` (`ProvenanceFileProxy.close`), `:3514-3570` (`_register_provenance`); `schemas/manifest.schema.json:2858-2905` | E-02 item 2 omitted passing `getattr(self._run, "config", None)` to `format_safe_error_detail`, omitted schema fields `observation_time = "at_close"` and `hash_algorithm = None` across all non-`"none"` levels, and did not cover a `flush()`-only failure when `close()` succeeds. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Updated E-02 item 2 and V-02 with config-aware `format_safe_error_detail`, `observation_time = "at_close"`, `hash_algorithm = None` across all levels, and a flush-only failure test case (recommendation strength: `very strong`). |
| PR-018 | HIGH | IN-SCOPE | R1 / R4 / EC-14 | `src/pubrun/capture/environment.py:15-54` (`get_environment`); plan E-04 items 1, 2, 6 | E-04 item 6 said `"and None gives mode == 'filtered'"`, ambiguous with item 1 (`get_environment(None)` returns `status == "failed"`); E-04 also omitted stating that `mode` validation precedes `depth == "off"` (as shown in Goal Diagram 1). | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Clarified E-04 items 5-6 and V-04: `{"capture": {"environment": {"mode": None}}}` gives `mode == "filtered"`, `get_environment(None)` gives `status == "failed"`, and `mode` is validated before `depth == "off"` (recommendation strength: `very strong`). |
| PR-019 | MEDIUM | IN-SCOPE | R1 / R4 / EC-13 | `src/pubrun/capture/dir_fingerprint.py:183-198` (`_WalkOutcome`), `:571-586`, `:637-744` (`fingerprint_directory`) | `_WalkOutcome` only has `error_detail` (mapped to `"failed"`), lacking a dedicated change field for symlink-swapped subdirectories; checking `is_symlink` only inside `res_status == "sampled"` misses broken, directory, and over-budget symlink swaps. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Updated E-03 items 2-3 and V-03 to add a `_WalkOutcome` change field checked before `error_detail` (with `_record_outcome("file_changed")`) and check `res.get("is_symlink") is True` immediately after `sample_hash_file_checked` before status dispatch (recommendation strength: `strong`). |
| PR-020 | MEDIUM | IN-SCOPE | R1 / R2 / EC-18 | `src/pubrun/capture/invocation.py:249-252`, `:378-381` (`get_invocation`); plan E-06 items 1-3 | E-06 items 1-2 required reading at most `limit + 1` bytes while item 3 asserted `cap + 1 chunk`, and item 3's phrasing could tempt `monkeypatch.setattr(invocation, "open", ...)` without `raising=False` (raises `AttributeError` because `invocation.py` calls bare `open`). | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Updated E-06 items 1-3 and V-06 to read `min(chunk_size, limit + 1 - bytes_read)` and patch via `monkeypatch.setattr(builtins, "open", ...)` or `raising=False` (recommendation strength: `strong`). |
| PR-021 | MEDIUM | IN-SCOPE | R1 / R7 | `76joj-xun68` E-01, E-02, E-03; `67bev-pux26` E-02; plan E-01, `EC-03`, `EC-11`, `EC-19`, Deferred | Four sibling references drifted after `76joj-xun68` and `67bev-pux26` were revised (`76joj-xun68` E-03 for `subprocesses.py`, E-02 for `_extract_inline_code`, E-01 Change 2 for `_DIAG_URI_TOKEN_RE` `:?` only, E-01 Change 3 for `redact_argv`; `67bev-pux26` E-02 for `BUG-13`). | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Corrected all four cross-plan references in E-01, `## Findings`, and `## Deferred / out of scope` (recommendation strength: `very strong`). |
| PR-022 | MEDIUM | UNDER-SCOPE | R4 / R2 | `tests/test_security_hardening.py:14,198-218`; `tests/test_hook_ownership_rollback.py:18,29-93`; `pyproject.toml:106` | E-05 omitted `tests/test_security_hardening.py` and `tests/test_hook_ownership_rollback.py` (which directly test `format_safe_error_detail`), and omitted CI's `--no-cov -p randomly` flags. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Added both test files and `--no-cov -p randomly` to E-05 and V-05 (recommendation strength: `strong`). |
| PR-023 | MEDIUM | UNDER-SCOPE | R4 / Doc sync | `docs/api.md:449-456` (`verify_digest` bullet); plan E-08, V-08 | `docs/api.md:452` also unconditionally states `evidence_strength = "sampled_content"` for `dir_fingerprint_v1`, contradicting E-02 item 3; E-08 omitted the no-em/en-dash requirement checked by V-08, and V-08 did not note `grep` exit code `1`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Added `docs/api.md`'s `verify_digest` bullet and the no-dash requirement to E-08, and noted `grep` exit code `1` (unstaged or committed diff) in V-08 (recommendation strength: `strong`). |
| PR-024 | LOW | IN-SCOPE | Step P / R1 / R2 / R6 | `steps/p-proofread.md:19-28`; `steps/r2-executability.md:65`; `aw ipd lint --phase review-finalize` (`IPD-Z603`) | Bare line-number citations across docs/code/CI, unquoted Mermaid semicolon/comma labels, test names in V-03/V-06 not framed as non-binding pointers, and `- Size assessment: standard` despite two `IPD-Z603` advisories. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Anchored citations to headings/symbols, quoted Mermaid labels, framed existing test names as non-binding pointers, and set `- Size assessment: exception` with `- Cohesion rationale:` (recommendation strength: `strong`). |

### Decisions

| ID | Question | Chosen | Alternatives considered | Basis | Reversible |
|---|---|---|---|---|---|
| D-1 | How `_replace_kv` in `redaction.py` should handle optional `q` group across `_DIAG_KV_EQ_RE` and `_DIAG_KV_COLON_RE` (`PR-016`) | Use `q = match.groupdict().get("q") or ""` in shared `_replace_kv` | Split into two separate callback functions | One safe lookup preserves shared `_replace_kv` without duplicating logic (`redaction.py:466-473`). | yes |
| D-2 | Whether failed output flush/close should record `hash_status = "failed"` across all non-`"none"` levels (`PR-017`) | Record `failed`/`unavailable` with `observation_time = "at_close"` and `hash_algorithm = None` across all non-`"none"` levels | Only apply at `sample_hash`/`hash` levels | Default `level` is `"stat"`; recording `disabled`/`metadata_only` on a failed disk flush hides real write failures (`file_io.py:3514-3570`, `schemas/manifest.schema.json:2858-2905`). | yes |
| D-3 | Precedence when `[capture.environment]` has both `depth = "off"` and an invalid `mode` (`PR-018`) | Validate `mode` before checking `depth == "off"` | Let `depth = "off"` short-circuit before `mode` validation | Matches Goal Diagram 1 and fails closed on misconfiguration while keeping `depth = "off"` with default/valid `mode` suppressed (`environment.py:21-26`). | yes |
| D-4 | Where to check `res.get("is_symlink") is True` in `fingerprint_directory` (`PR-019`) | Immediately after `sample_hash_file_checked` before `res_status` dispatch | Only inside `if res_status == "sampled":` | Catches symlink swaps to broken targets, directories, and over-budget files as `file_changed` rather than `failed`/`over_budget` (`dir_fingerprint.py:637-744`). | yes |
| D-5 | Keep `50daq-yum47` as one child plan in Set `a1128-edge` vs split (`PR-024` / R6) | No split; record `- Size assessment: exception` with cohesion rationale | Split into redaction and file-provenance child plans | Already Order 02 of Set `a1128-edge`; 8 of 14 paths are tests/docs; every E-item targets one module; splitting requires editing `16mer-gug58` and `56yej-vod44`. | yes |

### Step S6

- Checked: whether Round 3 edits require another full pass. No `E-*` or `V-*` items were added or removed, and neither `- Scope-Paths:` nor `- Item-Dependencies:` changed. Re-read the complete revised plan (front matter, Workflow history, Goal and both Mermaid diagrams, E-01..E-08, Findings, Proposed changes, Deferred, Scope check, Required tests, Spec / documentation sync, V-01..V-08, and Approval and execution gate) and ran `aw ipd lint --phase review-finalize --agent` (`outcome: clean`, exit `0`). No stale tokens or contradictions remain.

AW-REVIEW: DONE
