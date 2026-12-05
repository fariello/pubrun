---
subject: 85kem-dut16
subject_type: ipd
---
<!-- aw-managed: review metadata lives in .aw/records/meta/85kem-dut16.jsonl; use aw show 85kem-dut16; agents read .aw/AGENT_QUICKSTART.md -->
# Review findings: ipd 85kem-dut16

## Round 1

### Proofreading

#### Changes
| Location | Old text summary | New text summary | Reason |
|---|---|---|---|
| `## Approval and execution gate` | Brief gate without scope-fence justification, never-push, resolved-OQ prerequisite, or conditional runner/executor ownership | Full execution contract with resolved-OQ prerequisite, scope-fence justification (`--scope-reason`/`--scope-ack`), hard-MUST paste actual runner outputs, path-scoped `aw commit`, never-push, and conditional `aw ipd finalize` ownership | Satisfies plan-review S7 execution contract and technical writing standard reqs 5 and 7 |

#### Issues
| ID | Location | Ambiguity | Information needed | Recommended answer | Recommendation strength |
|---|---|---|---|---|---|

### Step T

- Checked: `.aw/records/plans/pending/20261128-a1128-test-03-85kem-dut16-guard-optional-jsonschema-imports-with-pytest-importorskip.ipd.md` front matter, E-01..E-02, and `- Scope-Paths:`.
1. No — test-only import guard changes (`pytest.importorskip("jsonschema")`); no production code, spec, CLI option, output format, or public contract changes.
2. No — does not touch code guarding private data, commits, worktree isolation, merges to main, or the sandbox.
3. No — two cohesive execution items in one task group applying one mechanical pattern across eight test files.
4. Yes — `- Scope-Paths:` lists all eight test files (`tests/test_bundle_export.py`, `tests/test_bundle_redact.py`, `tests/test_dir_fingerprint.py`, `tests/test_exec_cli.py`, `tests/test_reconcile_cli.py`, `tests/test_reconcile_core.py`, `tests/test_reconcile_local.py`, `tests/test_reconcile_slurm.py`).
5. No — test-only import guards cannot lose data or break dependent behavior and are trivially reversible.

Tier: `simple`

### Step Q

- Checked: `grep -rn "import jsonschema\|from jsonschema" tests/`.
- Verified: exactly the eight files listed in `- Scope-Paths:` have bare top-level `import jsonschema`; the remaining three test files (`tests/test_capture_isolation.py`, `tests/test_exec_consumers.py`, `tests/test_package_resolution.py`) already import `jsonschema` inside functions. V-01 and V-02 verify both zero skips when `jsonschema` is installed and zero collection errors when `jsonschema` is blocked.

### Step S5

- Checked: `## Open questions` (none), `## Deferred / out of scope (with reason)` (none), and finding `PR-001` (fixed in place, Low Remediation Risk). Zero blocking open questions remain.

### Findings

| ID | Severity | Scope | Area | Evidence | Finding | Remediation Risk | Decision | Resolution |
|---|---|---|---|---|---|---|---|---|
| PR-001 | LOW | UNDER-SCOPE | Plan Review S7 execution contract | `.aw/records/plans/pending/20261128-a1128-test-03-85kem-dut16-guard-optional-jsonschema-imports-with-pytest-importorskip.ipd.md:101` (`## Approval and execution gate`) | Execution gate omitted scope-fence justification (`--scope-reason`/`--scope-ack`), explicit never-push rule, resolved-open-questions prerequisite, hard-MUST wording for pasting actual runner outputs, and conditional runner/executor ownership of `aw ipd finalize`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Expanded `## Approval and execution gate` with the full execution contract (recommendation strength: `very strong`). |


## Round 2

### Step P

- Checked: the complete text of `.aw/records/plans/pending/20261128-a1128-test-03-85kem-dut16-guard-optional-jsonschema-imports-with-pytest-importorskip.ipd.md` against `.aw/system/workflows/technical-writing/technical-writing.md` requirements 1 through 12 and `.aw/system/workflows/plan-review/steps/p-proofread.md`. The plan was tracked and unchanged (`git status --short` empty), so no pre-review snapshot commit was needed. `aw ipd lint --phase author --agent` exited `0` with 2 `IPD-C802` advisories (em dashes on line 87). Fixed the em dashes, expanded `Continuous Integration (CI)` and `Abstract Syntax Tree (AST)` on first use, added the requirement 12(c) diagram rationale to `Goal`, tightened the execution gate into a 5-point execution contract, and repaired the review record's `- Subject-Type: ipd` header.

### Proofreading

#### Changes
| Location | Old text summary | New text summary | Reason |
|---|---|---|---|
| Goal | No diagram rationale; did not state non-schema tests keep running | States non-schema tests continue to run, only schema tests skip when `jsonschema` is absent, and notes no diagram is needed per requirement 12(c) | PR-002, PR-005; Requirements 5 and 12(c) |
| E-01, E-02, Proposed changes | Allowed module-level `pytest.importorskip("jsonschema")` despite all 8 files being mixed modules; did not require re-deriving call sites | Requires removing top-level `import jsonschema` and guarding every call site locally inside schema-validating tests (or `_validate_manifest` in `tests/test_dir_fingerprint.py`), forbidding module-level `importorskip` and requiring call-site re-derivation at execution time | PR-002; Requirements 5 and 6 |
| Project conventions (Step 0) | Cited `tests/test_exec_consumers.py` as using `pytest.importorskip`; unexpanded `CI` | Replaced with `tests/test_exec_runner.py` (verified `pytest.importorskip`), noted all 8 files already import `pytest`, and expanded `Continuous Integration (CI)` | PR-004, PR-005; Requirement 1 |
| Scope check | Unexpanded `AST` | Expanded `Abstract Syntax Tree (AST)` and noted remaining `jsonschema` test files are already guarded | PR-005; Requirement 1 |
| Required tests / validation, V-01, V-02 | Ran only `pytest --collect-only` under blocker; demanded unconditional zero skips; two em dashes on line 87 | Runs full `pytest` execution under `sys.meta_path` + `sys.modules` blocker asserting `passed > 0`, `skipped > 0`, `0` failures/errors; requires zero `jsonschema`-related skips (reporting platform/symlink skips) when installed; removed em dashes (`IPD-C802`) | PR-003, PR-004, PR-005; Requirements 5 and 6 |
| Approval and execution gate | Single dense paragraph omitting plan ID in `aw commit` / `aw ipd finalize` | Structured 5-point execution contract naming `aw commit 85kem-dut16 -- <paths>` and `aw ipd finalize 85kem-dut16` | PR-005; Requirements 2 and 9 |

#### Issues
| ID | Location | Ambiguity | Information needed | Recommended answer | Recommendation strength |
|---|---|---|---|---|---|
| (none) | - | No unresolved ambiguities remain after in-place revisions. | None | None | very strong |

### Step T

- Checked: front matter (`- Kind: child`, `- Set: a1128-test`, `- Order: 3`, `- Item-Dependencies: executed:75coc-tow30`), eight test-only Scope-Paths, two E-items in one task group, and the `85kem-dut16` row in orchestrator `54dob-fan30`.

1. No: test-only import guard changes (`pytest.importorskip("jsonschema")`); no production code, spec, CLI option, output format, or public contract changes.
2. No: does not touch code guarding private data, commits, worktree isolation, merges to main, or the sandbox.
3. No: two focused execution items in one task group applying one uniform pattern across eight test files.
4. Yes: `- Scope-Paths:` lists all eight modified test files explicitly.
5. No: test-only import guards cannot lose data or break production behavior and are trivially reversible.

AW-TIER: simple

### Step Q

- Checked: AST scan and line-by-line inspection of every `jsonschema` import/usage and `skip`/`skipif` marker across `tests/**/*.py`, plus Set `a1128-test` siblings (`54dob-fan30`, `75coc-tow30`) and other pending plans touching the eight test files.
- Verified:
  - Exactly the eight files in `- Scope-Paths:` have bare top-level `import jsonschema`, and every single one of them is a mixed module where most tests do not use `jsonschema`: `tests/test_bundle_export.py` (11 tests, 2 calls at L391, L496), `tests/test_bundle_redact.py` (5 test functions, 3 calls at L420, L474, L483), `tests/test_dir_fingerprint.py` (21 tests, `_validate_manifest` at L43-44 called by 7 tests), `tests/test_exec_cli.py` (20 tests, 1 call at L193), `tests/test_reconcile_cli.py` (17 tests, 2 calls at L707, L889), `tests/test_reconcile_core.py` (27 tests, 3 test functions at L102-103, L190/203, L312), `tests/test_reconcile_local.py` (25 tests, 1 test at L913-914), and `tests/test_reconcile_slurm.py` (26 tests, 1 test at L1049). All eight already import `pytest` at module top level.
  - All other test files mentioning `jsonschema` already guard their imports (`pytest.importorskip` in `test_manifest_schema.py`, `test_exec_foundation.py`, `test_exec_runner.py`, `test_exec_identity.py`, `test_signals.py`, `test_file_registration.py`, `test_capture.py`, `test_hardware.py`, `test_explicit_api.py`, `test_file_io_provenance.py`, `test_benchmark_intake_bugs.py`, `test_config_capture_modes.py`, `test_package_lifecycle.py`; `try`/`except ImportError` in `test_exec_consumers.py:48-61`, `test_capture_isolation.py:46-52`, `test_package_resolution.py:788-811`).
  - Existing platform/symlink skips exist in `tests/test_exec_cli.py:432,484` (`win32`), `tests/test_reconcile_core.py:368,671` (`win32`), `tests/test_bundle_export.py:585`, and `tests/test_reconcile_cli.py:374`.
  - Multiple pending plans (`75coc-tow30`, `76joj-xun68`, `38poh-hub60`, `51roj-mit87`, `23pez-nug19`, etc.) add tests to these eight files, so re-deriving all `jsonschema` call sites at execution time prevents `NameError`.
- Found: PR-002, PR-003, PR-004, PR-005.

### Step S5

- Checked: `## Open questions` (none), `## Deferred / out of scope (with reason)` (none), and Round 2 findings `PR-002`..`PR-005`. All four findings had Low remediation risk and were fixed in place; all decisions are reversible (`Reversible: yes`). Zero open or blocking questions remain for the human.

### Step S6

- Checked: whether Round 2 edits require another pass. No `E-*` or `V-*` items were added or removed, `- Scope-Paths:` and `- Item-Dependencies:` did not change, every Round 2 fix was swept across `Goal`, `E-01`, `E-02`, `Project conventions`, `Proposed changes`, `Required tests / validation`, `V-01`, `V-02`, and `Approval and execution gate`, and no new ambiguities were introduced. `aw ipd lint --phase review-finalize --agent` and `aw check plans` will be verified before committing.

AW-REVIEW: DONE

### Findings

| ID | Severity | Scope | Area | Evidence | Finding | Remediation Risk | Decision | Resolution |
|---|---|---|---|---|---|---|---|---|
| PR-002 | MEDIUM | IN-SCOPE | Check Q / Executability | `85kem-dut16:37-45`; `tests/test_bundle_export.py:391,496`; `tests/test_bundle_redact.py:420,474,483`; `tests/test_dir_fingerprint.py:43-44`; `tests/test_exec_cli.py:193`; `tests/test_reconcile_cli.py:707,889`; `tests/test_reconcile_core.py:102,190,312`; `tests/test_reconcile_local.py:913`; `tests/test_reconcile_slurm.py:1049` | All eight files are mixed modules where most tests (130+ tests) do not use `jsonschema`. Allowing module-level `pytest.importorskip("jsonschema")` contradicts E-01's own Expected outcome ("skips only `jsonschema`-dependent tests cleanly") and would skip all non-schema unit tests when `jsonschema` is absent. Sibling plans also add tests to these files, so omitting execution-time call-site re-derivation risks `NameError`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Updated Goal, E-01, E-02, and Proposed changes to require per-test (or shared helper `_validate_manifest`) `jsonschema = pytest.importorskip("jsonschema")` in all eight files, explicitly forbid module-level `importorskip`, and require re-deriving all `jsonschema` call sites at execution time. Recommendation strength: strong. |
| PR-003 | MEDIUM | IN-SCOPE | Check Q / Validation | `85kem-dut16:75,90,95`; `tests/test_exec_cli.py:432,484`; `tests/test_reconcile_core.py:368,671`; `tests/test_bundle_export.py:585`; `tests/test_reconcile_cli.py:374` | `V-01` and `V-02` only ran `pytest --collect-only` under the `jsonschema` blocker, which never executes test bodies and cannot catch either an unguarded local `import jsonschema` or an accidental module-level `importorskip`; additionally, demanding unconditional "zero skipped tests" with `jsonschema` installed fails on Windows or non-symlink environments. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Updated `Required tests / validation`, `V-01`, and `V-02` to execute full `pytest` runs under the `sys.meta_path` + `sys.modules` blocker (asserting exit `0`, `0` failures/errors, `passed > 0`, and `skipped > 0`) and to require zero `jsonschema`-related skips (reporting platform/symlink skips) when installed. Recommendation strength: strong. |
| PR-004 | LOW | IN-SCOPE | Check Q / Factual accuracy | `85kem-dut16:49,75,90`; `tests/test_exec_consumers.py:48-61`; `tests/test_exec_runner.py:65` | Step 0 cited `tests/test_exec_consumers.py` as using `pytest.importorskip("jsonschema")`, when it actually uses `try`/`except ImportError` + `pytest.skip`; `Required tests` also mismatched `V-01` on the blocker mechanism (`sys.modules` vs `sys.meta_path`). | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Replaced `tests/test_exec_consumers.py` with `tests/test_exec_runner.py` in Step 0 and aligned `Required tests / validation` with `V-01`/`V-02` on the subprocess `sys.meta_path` + `sys.modules` blocker. Recommendation strength: strong. |
| PR-005 | LOW | IN-SCOPE | Check P / Technical writing and review-record conformance | `85kem-dut16:50,71,87,104`; `aw ipd lint --phase author` (`IPD-C802` at line 87); `20261129-a1128-test-03-85kem-dut16-...review.md:4,31` (`Subject-Type: plan`) | Line 87 had two em dashes (`IPD-C802`), `CI` and `AST` were unexpanded on first use, `Goal` lacked the requirement 12(c) diagram rationale, the gate was a single dense paragraph omitting `85kem-dut16` in `aw commit` / `aw ipd finalize`, and the Round 1 review record used invalid `- Subject-Type: plan` causing `aw check plans` to flag it as malformed. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Removed em dashes on line 87, expanded `Continuous Integration (CI)` and `Abstract Syntax Tree (AST)`, added the requirement 12(c) note to `Goal`, formatted the 5-point execution contract naming `85kem-dut16`, fixed `- Subject-Type: ipd` in the review record header, and appended a conformant Round 2. Recommendation strength: strong. |

### Decisions

| ID | Question | Chosen | Alternatives considered | Basis | Reversible |
|---|---|---|---|---|---|
| D-1 | Review tier for `85kem-dut16` | `simple` | `standard` | All five tier questions are No (Q4 Yes); test-only import guard changes with no production or security surface | yes |
| D-2 | Module-level vs per-test `pytest.importorskip("jsonschema")` in the eight files | Per-test (or inside `_validate_manifest` helper in `tests/test_dir_fingerprint.py`), never module-level | Module-level `importorskip` | All eight files are mixed modules with 130+ non-schema unit tests; per-test preserves those tests when `jsonschema` is absent | yes |
| D-3 | Should `V-01`/`V-02` run full `pytest` or only `--collect-only` under the `jsonschema` blocker? | Full `pytest` execution under `sys.meta_path` + `sys.modules` blocker | `--collect-only` only | Only full execution verifies `passed > 0` (non-schema tests ran) and `skipped > 0` (schema tests skipped cleanly via `importorskip`) | yes |
