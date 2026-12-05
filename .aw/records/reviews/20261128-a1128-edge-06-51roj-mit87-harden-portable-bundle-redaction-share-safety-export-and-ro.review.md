---
subject: 51roj-mit87
subject_type: ipd
---
<!-- aw-managed: review metadata lives in .aw/records/meta/51roj-mit87.jsonl; use aw show 51roj-mit87; agents read .aw/AGENT_QUICKSTART.md -->
# Review findings: ipd 51roj-mit87

## Round 1

### Proofreading

### Changes
| Location | Old text summary | New text summary | Reason |
|---|---|---|---|
| `## Approval and execution gate` | Brief hand-rolled move instruction without full execution contract | Added resolved-questions gate, scope fence, honesty rule, path-scoped commit/never-push, and conditional runner/executor `aw ipd finalize` obligation | PR-001: conform to plan-review execution-contract requirements |
| `E-03`, `## Proposed changes` item 2, `V-03` | Multi-member gzip header walk via `zlib.decompressobj` without decompression cap | Added `max_length` cap bounded by `stream_cap` and `zlib.error` catch in `_inspect_gzip_header` | PR-002: prevent unbounded decompression bomb in `_inspect_gzip_header` |
| `## Deferred / out of scope (with reason)` | Deferred EC-51 prose mentioned `16mer-gug58` without typed carrier field | Added `- Carrier: 16mer-gug58` | PR-003: satisfy `check.ipd-uncarried-obligation` |

### Issues
| ID | Location | Ambiguity | Information needed | Recommended answer | Recommendation strength |
|---|---|---|---|---|---|

### Step T

1. Yes: hardens public bundle redaction, fail-closed share-safety, archive export/verify, and RO-Crate contracts in `src/pubrun/bundle/`.
2. Yes: touches `src/pubrun/bundle/share_safety.py`, `src/pubrun/bundle/redact.py`, and `src/pubrun/bundle/rocrate.py`, which guard private data, secrets, and identifying paths in portable bundles.
3. No: 5 execution items across 3 task groups in 4 cohesive modules under `src/pubrun/bundle/`.
4. Yes: `- Scope-Paths:` lists `src/pubrun/bundle/share_safety.py`, `src/pubrun/bundle/redact.py`, `src/pubrun/bundle/export.py`, `src/pubrun/bundle/rocrate.py`, `tests/test_bundle_share_safety.py`, and `tests/test_bundle_export.py`.
5. Yes: a mistake in redaction or share-safety validation could leak private keys or secrets, or break bundle export/verification.

### Step R1

- Checked: `src/pubrun/bundle/share_safety.py` (`_PEM_PRIVATE_KEY_RE`, `_is_safe_redacted_value`, `_scan_string_rules`, `_walk_json_value`, `_check_manifest_structural`, `check_text_share_safe`, `check_bundle_members_share_safe`), `src/pubrun/bundle/redact.py` (`_scrub_string`, `_redact_multiline_diagnostic`, `_scrub_json_tree`, `redact_manifest_for_bundle`, `redact_events_jsonl_for_bundle`), `src/pubrun/bundle/export.py` (`_resolve_created_timestamp`, `_write_archive_atomically`, `export_bundle`, `_read_zip_in_memory`, `_inspect_gzip_header`, `_read_targz_in_memory`, `verify_bundle`), `src/pubrun/bundle/rocrate.py` (`_safe_contextual_file_name`), and `docs/architecture.md` (lines 310-366). All cited symbols and defects resolve and match repository code.

### Step R2

- Checked: E/V 1:1 bijection (`E-01`..`E-05` to `V-01`..`V-05`), `- Scope-Paths:`, `- Item-Dependencies:`, concrete pasted evidence demands, execution contract in `## Approval and execution gate`, and `aw ipd lint --phase review-finalize --agent`. Fixed missing execution-contract clauses (PR-001) and uncarried deferred obligation `check.ipd-uncarried-obligation` (PR-003).

### Step R3

- Checked: fail-closed share-safety gate, PEM private key redaction, `_is_safe_redacted_value` key allowlist, legacy dict-shaped `environment.variables`, `tuple` traversal, gzip `FNAME` multi-member header inspection, and RO-Crate `/..` / `/.` path stripping. Caught unbounded decompression risk in proposed `_inspect_gzip_header` multi-member walk (PR-002) and fixed it in place.

### Step R4

- Checked: correctness/data integrity, architecture/operability, anti-regression invariants, testing/verification commands, KISS, right-sizing/conceptual density, and `## Spec / documentation sync` against `docs/architecture.md`.

### Step S5

- Checked: open questions (`None`), findings escalation (all findings `FIXED` in place; zero `OPEN` or `DEFERRED` findings), and deferred obligation carrier (`- Carrier: 16mer-gug58` added).

### Findings

| ID | Severity | Scope | Area | Evidence | Finding | Remediation Risk | Decision | Resolution |
|---|---|---|---|---|---|---|---|---|
| PR-001 | MEDIUM | IN-SCOPE | Plan Executability (Rubric G / S7 gate) | `.aw/records/plans/pending/20261128-a1128-edge-06-51roj-mit87-harden-portable-bundle-redaction-share-safety-export-and-ro.ipd.md:156` (`## Approval and execution gate`) | Gate omitted the resolved-questions prerequisite, scope-fence justification rule, hard-MUST honesty rule, never-push rule, and instructed a hand-rolled move to `executed/` instead of the conditional runner/executor `aw ipd finalize` obligation. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Replaced the gate paragraph with the full execution contract including conditional runner/executor `aw ipd finalize` ownership (recommendation strength: `very strong`). |
| PR-002 | HIGH | UNDER-SCOPE | Security / DoS (Rubric B / R3) | `src/pubrun/bundle/export.py:1052-1085` (`_inspect_gzip_header`, `_read_targz_in_memory`), `.aw/records/plans/pending/20261128-a1128-edge-06-51roj-mit87-harden-portable-bundle-redaction-share-safety-export-and-ro.ipd.md:58,97,137` (`E-03`, `Proposed changes`, `V-03`) | Proposed multi-member gzip header walk via `zlib.decompressobj(16 + zlib.MAX_WBITS)` in `_inspect_gzip_header` did not bound decompressed bytes or catch `zlib.error`, allowing a gzip bomb to exhaust memory before `_read_targz_in_memory` applies `stream_cap`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Updated `E-03`, `## Proposed changes` item 2, and `V-03` to cap decompression with `max_length` bounded by `stream_cap` and catch `zlib.error` in `_inspect_gzip_header` (recommendation strength: `very strong`). |
| PR-003 | MEDIUM | IN-SCOPE | Structural Lint (`check.ipd-uncarried-obligation`) | `.aw/records/plans/pending/20261128-a1128-edge-06-51roj-mit87-harden-portable-bundle-redaction-share-safety-export-and-ro.ipd.md:103` (`## Deferred / out of scope (with reason)`) | Deferred EC-51 item referenced `16mer-gug58` only in prose without a typed `- Carrier: 16mer-gug58` line, causing `aw ipd lint --phase review-finalize` to fail with `check.ipd-uncarried-obligation`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Added `- Carrier: 16mer-gug58` under the deferred EC-51 bullet; `aw ipd lint --phase review-finalize --agent` now exits `0` (`clean`, 0 findings) (recommendation strength: `very strong`). |


## Round 2

### Step P

- Checked: the complete text of `.aw/records/plans/pending/20261128-a1128-edge-06-51roj-mit87-harden-portable-bundle-redaction-share-safety-export-and-ro.ipd.md` against `.aw/system/workflows/technical-writing/technical-writing.md` requirements 1 through 12 and `.aw/system/workflows/plan-review/steps/p-proofread.md` Section 11.1 citation rules. Working tree was clean (`git status --short` empty), so pre-review snapshot commit was skipped. `aw ipd lint --phase author --agent` exited `0` (`outcome: clean`, `findings: 0`). Found a dense 42-word single-sentence `## Goal`, unexpanded acronyms (`PEM`, `JSONL`, `RO-Crate`, `DEFLATE`, `FNAME`, `UTC`, `RFC`), a `## Goal` Mermaid diagram depicting duplicated `76joj-xun68` PEM work (`EC-43`), bare symbol references lacking `path::Symbol` format, ambiguous alternative wording (`(or reject any unexpected extra key)`, `(or rejects multi-member streams)`), non-template right-sizing preamble, and test-authoring inversion between `E-01`..`E-04` and `E-05`.

### Proofreading

#### Changes
| Location | Old text summary | New text summary | Reason |
|---|---|---|---|
| `## Goal` | Single 42-word sentence with unexpanded acronyms and PEM diagram for duplicated `EC-43` | Four numbered outcomes with expanded acronyms, sibling ownership paragraph naming `76joj-xun68`, and bounded `_inspect_gzip_header` Mermaid diagram matching `E-03` | Requirements 1, 2, 5, 12(d), 12(e) (`PR-001`, `PR-007`) |
| Checklist preamble | Non-template right-sizing sentence | Template right-sizing sentence (`IPD-Z603` guidance wording) | Template parity (`PR-007`) |
| `E-01`..`E-05` & `V-01`..`V-05` | Duplicated `EC-43`, vague alternatives, bundled tests in `E-05`, bare symbols | Definite numbered outcomes with `path::Symbol` citations, co-located module tests across all four bundle test files in `E-01`..`E-04`, combined validation in `E-05`, enumerated behavioral checks in `V-01`..`V-05` | Requirements 2, 5, 6; R2/R4 right-sizing (`PR-001`..`PR-007`) |
| `## Deferred / out of scope (with reason)` | Only `EC-51` (`16mer-gug58`) | Added `EC-43` (`- Carrier: 76joj-xun68`) and `CHANGELOG.md` (`- Carrier-Declined:`) | Cross-plan deduplication and `check.ipd-uncarried-obligation` (`PR-001`, `PR-007`) |
| `## Approval and execution gate` | Bulleted summary | Numbered 5-clause execution contract | `s7-finalize.md` execution-contract clarity (`PR-007`) |

#### Issues
| ID | Location | Ambiguity | Information needed | Recommended answer | Recommendation strength |
|---|---|---|---|---|---|
| (none) | - | No unresolved ambiguities remain after in-place revisions. | None | None | very strong |

### Step T

- Checked: front matter (`- Kind: child`, `- Set: a1128-edge`, `- Order: 6`, `- Item-Dependencies: none`), `- Scope-Paths:` (6 files before revision; 8 files after adding `tests/test_bundle_redact.py` and `tests/test_bundle_rocrate.py`), 5 E-items in 3 task groups, orchestrator `16mer-gug58`, and overlapping sibling plans (`76joj-xun68`, `23pez-nug19`, `10gah-mar92`, `94wej-gim89`, `75coc-tow30`).

1. Yes: hardens public bundle redaction, fail-closed share-safety, archive export/verify, and RO-Crate naming contracts in `src/pubrun/bundle/`.
2. Yes: touches `src/pubrun/bundle/share_safety.py`, `src/pubrun/bundle/redact.py`, and `src/pubrun/bundle/rocrate.py`, which guard private data, secrets, and identifying paths in portable bundles.
3. No: 5 focused E-items across 3 task groups in 4 cohesive modules under `src/pubrun/bundle/` and their 4 matching test files.
4. Yes: `- Scope-Paths:` lists all 8 files explicitly after revision.
5. Yes: a mistake in `_is_safe_redacted_value` could reject schema-valid manifests or accept leaked secrets; a mistake in `_inspect_gzip_header` could permit a gzip bomb or break valid `.tar.gz` verification; and duplicating `EC-43` (`BUG-17`) collides with already-reviewed `76joj-xun68`.

AW-TIER: complex

### Step R1

- Checked: every cited module, symbol, schema definition, test, and doc directly against the workspace:
  - `schemas/manifest.schema.json:366-396` (`$defs.redacted_value`): confirmed exact legal properties are `{"representation", "value", "hash", "hash_algorithm", "hash_value"}` with `additionalProperties: false`.
  - `src/pubrun/bundle/share_safety.py`: `_is_safe_redacted_value:698-710` (missing key allowlist and `hash_algorithm is None` check), `IdentityContext.from_manifest_and_runtime:896-924` (checks `isinstance(variables, list)` only, missing legacy dict-shaped `environment.variables`), `_walk_json_value:1225,1290` (both `isinstance(..., list)` and `isinstance(v, (dict, list))` omit `tuple`), `_check_manifest_structural:1530-1550` (checks `isinstance(env_vars, list)` only), `check_bundle_members_share_safe:1931` (`text.splitlines()` splits on U+2028/U+2029/U+0085).
  - `src/pubrun/bundle/redact.py`: `_scrub_json_tree:286` (omits `tuple`), `redact_manifest_for_bundle:618-650` (checks `isinstance(env_sec.get("variables"), list)` only), `redact_events_jsonl_for_bundle:855` (`raw_jsonl.splitlines()`).
  - `src/pubrun/bundle/export.py`: lines `1-28` (missing `import zlib`), `_resolve_created_timestamp:236-245` (does not check `datetime.fromtimestamp` bounds), `_write_archive_atomically:405` (no `0xFFFFFFFF` clamp for `gzip.GzipFile` `mtime`), `export_bundle:490,789` (BOTH explicit and auto-derived output paths check `.exists()` without `.is_symlink()`), `_read_zip_in_memory:1045` and `_read_targz_in_memory:1172` (missing `zlib.error`), `_inspect_gzip_header:1052-1068` (reads only 10 bytes; called at line `1078` before `stream_cap` is computed at line `1084`), `verify_bundle:1215-1220` (`os.stat` omits `ValueError`).
  - `src/pubrun/bundle/rocrate.py:94-113` (`_safe_contextual_file_name`): `PurePosixPath("/home/alice/.").name` and `PurePosixPath("/home/alice/./").name` return `"alice"` for both `raw_path` and `raw_label`; slash-containing `raw_label` ending in `/..` falls through to `return raw_label.strip()`; `raw_label` omits Windows drive stripping and `"<redacted>"`/`"[REDACTED]"` rejection.
  - `docs/architecture.md:310-315` and `tests/test_bundle_export.py:880-955`. Ran `python -m pytest --collect-only -q` across all 5 bundle suites (160 tests collected, exit 0).

### Step R2

- Checked: E/V bijection (`E-01`..`E-05` <-> `V-01`..`V-05`, `Highest E allocated: 05`), 8-file `- Scope-Paths:` completeness, `- Item-Dependencies: none`, concrete non-tautological behavioral evidence in every `V-*`, runtime-demonstration reachability (all reachable by construction via local `git diff`, `pytest`, and `mypy`), carrier obligations on all three deferred items (`EC-43` -> `76joj-xun68`, `EC-51` -> `16mer-gug58`, `CHANGELOG.md` -> `Carrier-Declined`), and the 5-clause execution contract.

### Step R3

- Checked: security and privacy effects across `_is_safe_redacted_value` strict schema-key allowlist + `hash_algorithm` check, legacy dict-shaped `environment.variables` identity extraction/redaction/non-echoing gate enforcement, `tuple` container traversal, bounded multi-member `_inspect_gzip_header` walk (`stream_cap`, `_MAX_GZIP_MEMBERS = 1000`, `unconsumed_tail`, `zlib.error`), dangling-symlink refusal at both output gates, and `_safe_contextual_file_name` raw segment checks preventing username/path leakage. No secrets or new egress paths introduced.

### Step R4

- Checked: correctness and data integrity (schema conformance of `{"representation": "unavailable", "value": None}`, RFC 1952 trailing NUL padding in gzip, Windows `OSError` in `datetime.fromtimestamp`, RFC 8259 U+2028/U+2029 JSONL handling), architecture (preserving `_inspect_gzip_header` 1-arg default compatibility and exact error substrings pinned by `test_bundle_export.py` and `75coc-tow30`), anti-regression, testing/validation (all 5 bundle test suites + 3 CI `mypy` platforms + Windows symlink skip note + CI matrix note), KISS, right-sizing (5 E-items, 8 Scope-Paths, co-located tests), and truthful `N/A` `## Spec / documentation sync` verified against `docs/architecture.md:310-315`.

### Step R5

- Checked: all eight reviewer personas per `.aw/system/workflows/release-review/00-run-protocol.md#Review mindset: the eight reviewer personas`:
  1. **QA / QC engineer:** Caught `IdentityContext` missing legacy dict env vars, `hash_algorithm` missing in `_is_safe_redacted_value`, `export_bundle:789` second dangling-symlink check, `rocrate.py` `label="/home/alice/."` leak, and `export.py` missing `import zlib`.
  2. **Testing and regression expert:** Preserved `{"representation": "unavailable", "value": None}` and exact `_inspect_gzip_header` error substrings, co-located tests in all four matching test modules, added 3-platform `mypy`, and verified 160 existing tests collect cleanly.
  3. **UI / UX expert:** Confirmed clear `FileExistsError`, `ValueError`, and non-echoing `BundleVerifyResult` / `ShareSafetyFinding` error messages with zero raw secret echo.
  4. **Architect:** Eliminated duplicate `EC-43` (`BUG-17`) cleanly via `Carrier: 76joj-xun68`, kept `_inspect_gzip_header`'s `stream_cap` optional, and aligned `_is_safe_redacted_value` strictly with `schemas/manifest.schema.json`.
  5. **Software engineer:** Replaced open alternatives (`(or reject any unexpected extra key)`, `(or rejects multi-member streams)`) with definite, bounded algorithms (`_MAX_GZIP_MEMBERS = 1000`, `unconsumed_tail`, short-circuiting tar read on cap breach) and noted sibling edits to preserve.
  6. **Power user:** Verified valid `U+2028`/`U+2029` JSONL strings and timestamps `>= 2**32` no longer break bundle export, while tampered multi-member `.tar.gz` archives and dangling symlinks fail closed.
  7. **Novice:** Expanded acronyms on first use, replaced the stale PEM diagram with the actual `_inspect_gzip_header` flow, and structured `## Goal` into numbered outcomes.
  8. **Stakeholder:** Confirmed all 9 retained security and boundary defects in `src/pubrun/bundle/` are closed fail-closed while `EC-43` and `EC-51` are explicitly carried by `76joj-xun68` and `16mer-gug58`.

### Step R6

- Checked: decomposition and conceptual density. `51roj-mit87` is child 06 of 9 in Set `a1128-edge` with 5 E-items and 8 Scope-Paths (4 source + 4 test files), strictly inside `IPD-Z603` guidance. No split needed.

### Step R7

- Checked: alignment with orchestrator `16mer-gug58` (Order 0), whole-Set verifier `56yej-vod44` (Order 9, depends on `executed:51roj-mit87`), and every overlapping pending plan touching `src/pubrun/bundle/`:
  - `76joj-xun68` (Set `a1128-bugs`, Order 3, reviewed `go-pending-approval`): directly owns `BUG-17` (multi-line PEM redaction and `END`/PGP detection in `redact.py`, `share_safety.py`, `test_bundle_export.py`), duplicating `51roj-mit87` `EC-43`. Removed `EC-43` from `51roj-mit87` and added `- Carrier: 76joj-xun68`. Also aligns `51roj-mit87` E-01 dict-shaped hashed-env rejection with `76joj-xun68` E-05 (`BUG-22`).
  - `23pez-nug19` (Set `a1128-compat`, Order 1, reviewed `go-pending-approval`): adds `invocation.executable` and `directory_fingerprint` keys/paths in `share_safety.py` and `redact.py`; disjoint code regions, sibling preservation noted.
  - `10gah-mar92` (Set `a1128-perf`, Order 2): optimizes `IdentityContext` matchers and `_scrub_string`; disjoint from `51roj-mit87`, sibling preservation noted.
  - `94wej-gim89` (Set `a1128-memres`, Order 3): adds `max_events_bytes` and `max_uncompressed_bytes` caps in `export.py`; disjoint from `51roj-mit87`, sibling preservation noted.
  - `75coc-tow30` (Set `a1128-test`, Order 2): adds `.tar.gz` and RO-Crate tests pinning exact `_inspect_gzip_header` error substrings (`"Invalid gzip header in .tar.gz archive"`, `"Unsupported gzip compression method: ..."`); preserved verbatim in `51roj-mit87` E-03.

### Step S5

- Checked: `## Open questions` is `None.`. All 7 findings (`PR-001`..`PR-007`) had Low Remediation Risk and were fixed in place. Recorded reversible evidence-based decisions `D-1` through `D-6` below. Zero unresolved or blocking human questions remain; lane outcome JSON carries `"questions": []`.

### Findings

| ID | Severity | Scope | Area | Evidence | Finding | Remediation Risk | Decision | Resolution |
|---|---|---|---|---|---|---|---|---|
| PR-001 | HIGH | IN-SCOPE | R7 / Cross-plan | `.aw/records/plans/pending/20261128-a1128-bugs-03-76joj-xun68-fix-redaction-subprocess-bytes-and-bundle-share-safety-bugs.ipd.md` E-04, E-05, E-06 (`BUG-17`); `51roj-mit87` `## Goal` diagram, `E-01`, `EC-43` | `EC-43` (multi-line PEM private-key block redaction and `END` detection) duplicates already-reviewed sibling plan `76joj-xun68` (`BUG-17`), and the `## Goal` Mermaid diagram illustrated only that duplicated workflow. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Removed `EC-43` from E-01/Proposed changes/V-01, deferred with `- Carrier: 76joj-xun68`, and replaced the `## Goal` diagram with `_inspect_gzip_header` (`D-1`, recommendation strength: very strong). |
| PR-002 | HIGH | IN-SCOPE | R1 / R4.D | `schemas/manifest.schema.json:366-396` (`$defs.redacted_value`); `src/pubrun/bundle/share_safety.py:698-710` (`_is_safe_redacted_value`) | Proposed `set(obj.keys()) <= {"representation"}` would false-reject schema-valid `{"representation": "unavailable", "value": None}`, while `_is_safe_redacted_value` also failed to check `hash_algorithm is None`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Specified exact schema-aligned allowlist `{"representation", "value", "hash", "hash_algorithm", "hash_value"}` with all four non-`representation` fields `None` in E-01/V-01 (`D-2`, recommendation strength: very strong). |
| PR-003 | HIGH | UNDER-SCOPE | R1 / R3 / R4.A | `src/pubrun/bundle/share_safety.py:896-924,1225,1290,1530-1550` (`IdentityContext.from_manifest_and_runtime`, `_walk_json_value`, `_check_manifest_structural`); `src/pubrun/bundle/redact.py:286,618-650` | `IdentityContext.from_manifest_and_runtime` omitted legacy dict-shaped `environment.variables`; dict-shaped plain/hashed env rules and non-echoing finding locations were unspecified; `_walk_json_value:1290` secret-key container check also omitted `tuple`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Extended E-01/E-02 and V-01/V-02 to cover `IdentityContext` dict extraction, full dict env redaction/validation with non-echoing locations, and `(dict, list, tuple)` at `share_safety.py:1290` (`D-3`, recommendation strength: very strong). |
| PR-004 | HIGH | UNDER-SCOPE | R1 / R3 / R4.A | `src/pubrun/bundle/export.py:1-28,236-245,405,490,789,1052-1085` (`_resolve_created_timestamp`, `_write_archive_atomically`, `export_bundle`, `_inspect_gzip_header`, `_read_targz_in_memory`) | Missed `import zlib`, missed the second `export_bundle:789` default-path dangling-symlink check, left multi-member gzip handling open as an alternative, called `_inspect_gzip_header` before `stream_cap` without `unconsumed_tail`/member-count cap/trailing-NUL handling/preserved error substrings, and omitted `OSError` in `_resolve_created_timestamp`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Specified `import zlib`, both `export_bundle` symlink checks, exact bounded `_inspect_gzip_header` walk (`stream_cap`, `_MAX_GZIP_MEMBERS = 1000`, `unconsumed_tail`, trailing NUL, preserved substrings, tar short-circuit), and `(ValueError, OverflowError, OSError)` in `_resolve_created_timestamp` (`D-4`, recommendation strength: very strong). |
| PR-005 | MEDIUM | UNDER-SCOPE | R1 / R3 | `src/pubrun/bundle/rocrate.py:94-113` (`_safe_contextual_file_name`) | `PurePosixPath` strips trailing `/.` and `/./` to leak the parent directory/username segment in BOTH `raw_path` and `raw_label`, and `raw_label` lacked Windows drive stripping and `"<redacted>"`/`"[REDACTED]"` rejection. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Required final raw slash-segment validation before `PurePosixPath` on both `raw_path` and `raw_label`, Windows drive stripping, and direct `fallback` return in E-04/V-04 (`D-5`, recommendation strength: very strong). |
| PR-006 | MEDIUM | UNDER-SCOPE | R4.E / R2 | `.github/workflows/ci.yml:257-262`; `AGENTS.md#Matrix-validation discipline`; plan `- Scope-Paths:`, `E-01`..`E-05`, `V-01`..`V-05` | Omitted `tests/test_bundle_redact.py` and `tests/test_bundle_rocrate.py` from `- Scope-Paths:`, deferred all tests to `E-05` while `V-01`..`V-04` demanded pytest output, ran single-platform `mypy` only, and omitted Windows symlink skip and CI matrix notes. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Added both test files (8 Scope-Paths total), co-located tests into `E-01`..`E-04`, expanded `E-05`/`V-05` to all 5 bundle suites and 3 CI `mypy` platforms, and added skip/matrix notes (`D-6`, recommendation strength: strong). |
| PR-007 | LOW | IN-SCOPE | Step P / Review record | `51roj-mit87` `## Goal`, preamble, citations, `## Deferred`; Round 1 review record header (`- Subject-Type: plan`) | Dense single-sentence Goal, unexpanded acronyms, bare symbol citations, non-template preamble, missing `CHANGELOG.md` `Carrier-Declined`, and `Subject-Type: plan` in Round 1 review header. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Rewrote Goal/preamble/citations/gate to technical-writing standard, added `CHANGELOG.md` `Carrier-Declined`, and corrected review header to `- Subject-Type: ipd` (recommendation strength: strong). |

### Decisions

| ID | Question | Chosen | Alternatives considered | Basis | Reversible |
|---|---|---|---|---|---|
| D-1 | Should `51roj-mit87` keep `EC-43` (PEM block redaction and `END` detection) or defer it to `76joj-xun68`? | Defer `EC-43` with `- Carrier: 76joj-xun68` and replace `## Goal` diagram with `_inspect_gzip_header`. | Implement in both plans (duplicates reviewed `76joj-xun68` E-04/E-05/E-06 and creates merge conflicts). | `.aw/records/plans/pending/20261128-a1128-bugs-03-76joj-xun68-fix-redaction-subprocess-bytes-and-bundle-share-safety-bugs.ipd.md` E-04..E-06 (`BUG-17`) | yes |
| D-2 | Which keys should `_is_safe_redacted_value` permit? | `set(obj.keys()) <= {"representation", "value", "hash", "hash_algorithm", "hash_value"}` with all four non-`representation` fields `None`. | `set(obj.keys()) <= {"representation"}` (rejects schema-valid `{"representation": "unavailable", "value": None}`). | `schemas/manifest.schema.json:366-396`; `tests/test_status_bugs.py:274` | yes |
| D-3 | Should legacy dict-shaped `environment.variables` also be handled in `IdentityContext.from_manifest_and_runtime`? | Yes, extract home dirs, usernames, and hostnames from dict-shaped plain strings and plain dicts, and redact/validate dict-shaped env vars with non-echoing locations. | Handle only `redact_manifest_for_bundle` and `_check_manifest_structural` (leaves home/username needles from legacy manifests unextracted). | `src/pubrun/bundle/share_safety.py:896-924,1530-1550`; `src/pubrun/bundle/redact.py:618-650` | yes |
| D-4 | Should `_inspect_gzip_header` walk multi-member gzip streams or reject all multi-member streams? | Walk concatenated members with bounded `zlib.decompressobj` (`stream_cap`, `_MAX_GZIP_MEMBERS = 1000`, `unconsumed_tail`, trailing NUL handling) checking `FNAME` and method `8` on every member while preserving exact error substrings. | Reject all multi-member gzip streams unconditionally (could reject legitimate concatenated streams with clean headers); unbounded walk (DoS vector). | `src/pubrun/bundle/export.py:1052-1085`; `tests/test_bundle_export.py:915-932`; `75coc-tow30` E-01 | yes |
| D-5 | How should `_safe_contextual_file_name` handle trailing `/.` and `/..` on `path` and `label`? | Strip trailing slashes and inspect the final raw segment before `PurePosixPath` for both `raw_path` and `raw_label`, returning `fallback` directly when a slash-containing `label` has an invalid basename. | Check `PurePosixPath.name` only (already normalizes away trailing `/.`, leaking parent username segments). | `src/pubrun/bundle/rocrate.py:94-113` | yes |
| D-6 | Should bundle regression tests be co-located across all four test files (`E-01`..`E-04`)? | Yes: add `tests/test_bundle_redact.py` and `tests/test_bundle_rocrate.py` to `- Scope-Paths:` (8 files total) and place each module's tests in its owning E-item. | Keep all tests in `E-05` across 2 files (inverts `V-01`..`V-04` pytest evidence and omits dedicated redact/rocrate test modules). | Plan `V-01`..`V-04`; `.aw/system/workflows/plan-review/steps/r4-engineering.md:45-53` | yes |

### Step S6

- Checked: `steps/s6-rereview.md` trigger rules against Round 2 edits. Round 2 expanded `- Scope-Paths:` (from 6 to 8 paths) and materially revised `E-01`..`E-05` and `V-01`..`V-05`, so a Round 3 verification sweep is required before finalization.

AW-REVIEW: AGAIN

## Round 3

### Step R1

- Checked: re-read the entire revised `.aw/records/plans/pending/20261128-a1128-edge-06-51roj-mit87-harden-portable-bundle-redaction-share-safety-export-and-ro.ipd.md` after Round 2 edits. Verified every `path::Symbol` and `path#Heading` citation, swept for superseded tokens (`BEGIN PRIVATE KEY`, `END PRIVATE KEY`, `or rejects multi-member`, `or reject any unexpected`, `6` paths), and confirmed zero stale or contradictory occurrences remain (`EC-43` appears only in the explicit sibling-ownership note and `Deferred / out of scope` entry carrying `- Carrier: 76joj-xun68`).

### Step R2

- Checked: re-verified 1:1 `E-01`..`E-05` <-> `V-01`..`V-05` bijection, `- Highest E allocated: 05`, 8-path `- Scope-Paths:` parity with gate clause 2, `- Item-Dependencies: none`, valid carriers on all three deferred items, 5-clause execution contract, `- Status: reviewed`, `- Readiness: go-pending-approval`, `- Review-Depth: complex`, newest-first `## Workflow history`, and `aw ipd lint --phase review-finalize --agent` clean disposition.

### Step R7

- Checked: re-verified alignment with orchestrator `16mer-gug58`, whole-Set verifier `56yej-vod44`, and overlapping sibling plans `76joj-xun68`, `23pez-nug19`, `10gah-mar92`, `94wej-gim89`, and `75coc-tow30` (zero remaining duplicate fixes; all `_inspect_gzip_header` error substrings preserved for `75coc-tow30`).

### Findings

| ID | Severity | Scope | Area | Evidence | Finding | Remediation Risk | Decision | Resolution |
|---|---|---|---|---|---|---|---|---|

### Step S6

- Checked: Round 3 sweep confirmed zero new findings, zero changes to `E-*`/`V-*`, `- Scope-Paths:`, or `- Item-Dependencies:` in Round 3, and full cross-section consistency.

AW-REVIEW: DONE
