# Review findings: ipd lmu6rh

- Subject-Id: lmu6rh
- Subject-Type: ipd
- Reviewed-At: 2026-11-28
- Reviewer: Antigravity (Claude Opus 5.5)
- Verdict: APPROVE WITH REVISIONS APPLIED

## Round 1

### Step P

- Checked: the complete text of `.aw/records/plans/pending/20261128-a1128-compat-01-lmu6rh-align-bundle-redaction-and-share-safety-with-manifest-schema.ipd.md` against `.aw/system/workflows/technical-writing/technical-writing.md` requirements 1 through 12 and the Section 11.1 citation forms. The plan was untracked in the lane (the driver supplied it only as the sealed input copy `.aw/state/lane-inputs/rev-2/plan-...ipd.md`, sha256 `1a4aee09...4aba40`). It was copied byte-identical to its records path and committed as the pre-review snapshot `d6ea230`. `aw ipd lint --phase author --agent` exited `0` (`outcome: clean`) before revision. Writing defects found: an incorrect constant value in the conventions list (PR-001), a nonexistent schema definition name (PR-002), a Goal that claimed more than the plan delivers (PR-009), and a mechanism description that contradicted its own expected outcome (PR-004). Requirement 12: the original linear flowchart was kept, labelled with owning E-items, and a second flowchart was added for the branch in E-02 (requirement 12(b)). Both use the same terms as the text.

### Proofreading

#### Changes
| Location | Old text summary | New text summary | Reason |
|---|---|---|---|
| Goal | One sentence claiming bundles "never leak host paths recorded under `invocation.executable`" | Four numbered outcomes: key/enum preservation, structural redaction of resolved paths, absolute-path rule for `invoked`/`container.image`, scrub-only `shebang` | Overclaim; shebang is scrub-only by design and argv keeps the same tokens (PR-009) |
| Goal | One linear flowchart | Same flowchart labelled with E-items, plus a decision flowchart for the E-02 absolute-path rule | Requirement 12(b), 12(e) |
| Project conventions | `REDACTED` (`"[REDACTED]"`) | `REDACTED` is the string `"<redacted>"` | Factual error (PR-001) |
| Project conventions | `additionalProperties: false` on `executable_identity`, `container_image_identity`, `directory_fingerprint` | Names the real definitions: `$defs.executable_identity` and its `container` object, `$defs.directory_fingerprint_summary`, `$defs.file_provenance_record`, `data_files.hashing_summary` | Nonexistent definition name (PR-002) |
| Project conventions | (absent) | Added `_SCRUB_SKIP_KEYS` mechanism, scrub-only policy for user-typed values, and unreleased status of both features | Context the executor needs for E-01, E-02, and doc sync |
| Spec / documentation sync | Cited only `docs/architecture.md` | Cites `docs/architecture.md#19. Redaction Model`, `docs/cli.md`, and the unreleased status that makes a CHANGELOG line unnecessary | Substantiate the N/A claim (PR-010) |
| Approval and execution gate | One sentence | Five-point execution contract | PR-008 |

#### Issues
| ID | Location | Ambiguity | Information needed | Recommended answer | Recommendation strength |
|---|---|---|---|---|---|

### Step T

- Checked: front matter (`- Kind: child`, `- Set: a1128-compat`, `- Order: 1`, `- Item-Dependencies: none`), `- Scope-Paths:` (4 files), 4 E-items in 3 task groups before review.

1. Yes: changes the content of bundled `manifest.json` files (a file format other tools consume) and the share-safety gate's verdicts.
2. Yes: `src/pubrun/bundle/share_safety.py` and `src/pubrun/bundle/redact.py` are the code that keeps private data (host paths, usernames, hostnames) out of shared bundles.
3. No: two source modules in one package plus their two test modules.
4. Yes: `- Scope-Paths:` lists all four files.
5. Yes: a mistake can leak host paths into a published bundle or produce schema-invalid bundles.

AW-TIER: standard

### Step R1

- Checked: `src/pubrun/bundle/share_safety.py` (`REDACTED`:45, `_SCRUB_SKIP_KEYS`:109, `_SCHEMA_STRUCTURAL_KEYS`:160, `_WINDOWS_DRIVE_RE`:591, `_is_scrub_skip_key`:617, `_extract_home_prefixes_from_string`:738, `IdentityContext.from_manifest_and_runtime`:820, `_get_dotted`:1023, `_scan_string_rules`:1079, `_walk_json_value`:1183, `_REQUIRED_REDACTED_MANIFEST_FIELDS`:1324, `_check_manifest_structural`:1342); `src/pubrun/bundle/redact.py` (`_scrub_string`:68, `_scrub_dict_key`:229, `_scrub_json_tree`:264, `redact_manifest_for_bundle`:395 including `# 5. Invocation`:462 and `# 19.`:748); `src/pubrun/bundle/export.py` (identity merge:641-659, redaction call:670); `src/pubrun/exec_wrapper/identity.py` (`_parse_container_invocation`:380-465, `inspect_executable`:506-640); `src/pubrun/report/methods.py::_extract_exec_summary_parts`:253; `schemas/manifest.schema.json` (`$defs.executable_identity`, `$defs.directory_fingerprint_summary`, `$defs.file_provenance_record`, `data_files.hashing_summary`); `docs/architecture.md#19. Redaction Model`; `docs/cli.md`; `docs/manifest.md#invocation.executable`; `CHANGELOG.md`; `tests/test_bundle_share_safety.py`; `tests/test_bundle_redact.py`; `pyproject.toml`.
- Verified: the "33 missing keys" claim. A script walking every `properties` map in the schema and diffing against `_SCHEMA_STRUCTURAL_KEYS` printed exactly the 33 keys the plan lists. This is a stable schema fact, so the count is an acceptable bar.
- Verified by probe (scratch script, not committed): with the test fixture `tests/test_bundle_redact.py::_rich_unredacted_manifest` plus an `invocation.executable` block, username `container` makes `redact_manifest_for_bundle` emit a `"<redacted>"` key and `jsonschema` fails with `Additional properties are not allowed ('<redacted>' was unexpected)`, while `check_manifest_share_safe` reports `safe: True`. Username `bounds` fails the same way inside `directory_fingerprint`. Username `parquet` fails with `'<redacted>' is not one of ['hive_parquet', 'parquet', 'zarr', 'arrow', 'directory']` (PR-003). With username `alice`, `path`, `real_path`, `image_path`, and `image` set to `/opt/...` and `/scratch/...` paths survive redaction and the gate reports `safe: True`, confirming the host-path half of `COMPAT-01`.
- Not-found citations: `REDACTED` value (PR-001); `container_image_identity` (PR-002).
- Missing input: the Set orchestrator `d6gyw9`, cited for `COMPAT-10`, is not present in this lane (no `.aw/records` file names it; `aw ipd lint` reports `carrier d6gyw9 resolves to no backlog item or plan`). Reported as `AW_MISSING_INPUT`. It does not block this child: the plan only states that `COMPAT-10` is not its work.

### Step R2

- Checked: E/V bijection (now E-01..E-05 to V-01..V-05), `- Scope-Paths:` against every file the E-items touch (all four declared; `export.py` is exercised by tests only and not modified), `- Item-Dependencies: none` (no prerequisite plan; the plan touches only existing symbols), V-item evidence demands, and runtime-demonstration reachability. No V-item demands an observed runtime behavior beyond test output and diffs, so reachability holds by construction.
- Found: E-02 and Proposed change 2 contradicted each other (PR-004). V-items used "newly added tests passing" as the bar and V-01 had no re-derivation of key coverage (PR-007).

### Step R3

- Checked: B. Security and privacy, full form.
- The change strengthens privacy: three resolved host paths become structurally redacted and enforced by the gate, and `IdentityContext` learns home prefixes from six more values.
- Accepted trade-off, reviewed: adding generic words (`container`, `image`, `runtime`, `bounds`, `truncated`) to `_SCHEMA_STRUCTURAL_KEYS` stops bare username and hostname matching on those exact keys inside schema objects. Home paths, tokens, and literal needles are still detected there, free-form objects (`_FREEFORM_DICT_KEYS`) are unaffected, and every schema object involved has `additionalProperties: false`, so such a key cannot carry identity. The same precedent already covers `name`, `path`, `run`, and `script`.
- Accepted trade-off, reviewed: adding `dataset_format` and `on_over_budget` to `_SCRUB_SKIP_KEYS` stops bare username and hostname matching on those values everywhere. Their schema values are closed enums, and the set already holds broader keys (`format`, `mode`, `kind`, `source`).
- Residual, recorded in the plan's Scope check: `invocation.argv`, `command_line`, `rerun_command`, and bundled `methods.md` keep non-home absolute paths under the existing documented policy. Not a regression from this plan.

### Step R4

- Checked: A, C, D, E, F, right-sizing, and spec/documentation sync.
- A: no persistent data or migration. Both features are unreleased (commits `18b0b5b` and `81fc492` are not ancestors of `v1.4.0`), so no published bundle can start failing `pubrun bundle --verify` because of the new required fields.
- C: reuses the existing `_SCHEMA_STRUCTURAL_KEYS`, `_SCRUB_SKIP_KEYS`, `_REQUIRED_REDACTED_MANIFEST_FIELDS`, `_scrub_string`, and `_WINDOWS_DRIVE_RE` mechanisms. No new dependency.
- D: invariants and their tests: schema validity of redacted bundles (E-04), gate rejection of unredacted resolved paths (E-03 (2)), no false findings for Python runs without `invocation.executable` or with `container: null` (E-03 (3), added by PR-006), and provenance preservation for `basename`, `sha256`, bare names, and registry references (E-04).
- Right-sizing: E-01 bundled two concerns with separate test surfaces (PR-005); split into E-01 and E-05.
- Spec/doc sync: N/A claim now substantiated (PR-010).

### Step S5

- Checked: the plan's open questions (none), questions created by findings, and instruction conflicts. Every question was answerable from repository evidence and is recorded as a decision below. No decision is irreversible. No finding is left `OPEN` or `DEFERRED`, so nothing needs escalation as a blocking question. No human question was raised.

### Findings

| ID | Severity | Scope | Area | Evidence | Finding | Remediation Risk | Decision | Resolution |
|---|---|---|---|---|---|---|---|---|
| PR-001 | MEDIUM | IN-SCOPE | R1 references | `src/pubrun/bundle/share_safety.py::REDACTED`:45 `REDACTED = "<redacted>"` | Project conventions stated `REDACTED` is `"[REDACTED]"`; an executor writing tests from that would assert the wrong marker. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Corrected to `"<redacted>"` in conventions and Goal. Recommendation strength: very strong. |
| PR-002 | LOW | IN-SCOPE | R1 references | `schemas/manifest.schema.json` `$defs` list has no `container_image_identity`; fingerprint keys live in `$defs.directory_fingerprint_summary`, `$defs.file_provenance_record`, `data_files.hashing_summary` | Plan named a nonexistent schema definition and a top-level `directory_fingerprint` section. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Named the real definitions in Goal, E-01, and conventions. Recommendation strength: very strong. |
| PR-003 | HIGH | UNDER-SCOPE | R4 D domain invariant | `src/pubrun/bundle/share_safety.py::_SCRUB_SKIP_KEYS`:109 lacks `dataset_format`, `on_over_budget`; probe: username `parquet` gives `'<redacted>' is not one of [...]` | Schema-enum values in the same new areas are rewritten when a username or hostname equals them, so the plan's stated goal (schema-valid bundles) would still fail after execution. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | E-01 adds both keys to `_SCRUB_SKIP_KEYS`; E-03 (5) and E-04 (`parquet`) test it. Recommendation strength: strong. |
| PR-004 | MEDIUM | IN-SCOPE | R2 executability | Plan Proposed change 2 "detecting POSIX/Windows path separators" vs E-02 "preserving ... registry references" | A separator rule redacts `library/alpine:3.20`, `ghcr.io/org/img:1.0`, and `docker://alpine:3.20`, contradicting the preservation requirement. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Replaced with an absolute-local-path rule (leading `/`, `\`, `~`, `file:`, or `_WINDOWS_DRIVE_RE`), demonstrated on 17 sample values (registry refs, bare names, and relative paths kept; absolute POSIX, home, Windows, UNC, and `file:` values replaced). Recommendation strength: strong. |
| PR-005 | MEDIUM | IN-SCOPE | R4 right-sizing | Original E-01 changed `_SCHEMA_STRUCTURAL_KEYS`, `IdentityContext.from_manifest_and_runtime`, and `_REQUIRED_REDACTED_MANIFEST_FIELDS` | One E-item carried two concerns (schema preservation; host-path identity and enforcement) with separate test surfaces. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Split into E-01 and new E-05 with V-05; `Highest E allocated` set to 05; dependencies updated. Recommendation strength: medium. |
| PR-006 | MEDIUM | UNDER-SCOPE | R4 E testing | `src/pubrun/bundle/share_safety.py::_check_manifest_structural`:1352 runs for every manifest | No test required that Python-run manifests (no `invocation.executable`) or `container: null` produce no `unredacted_manifest_field` finding after the new required fields are added. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Added E-03 behavior (3) and V-05 evidence. Recommendation strength: strong. |
| PR-007 | MEDIUM | IN-SCOPE | R2 evidence | Original V-01, V-03, V-04 | V-items used "newly added tests passing" and diffs as the bar; V-01 had no execution-time re-derivation that every schema key is covered. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | V-01 demands an uncommitted re-derivation script output (expected empty); V-03 and V-04 require naming the test that pins each listed behavior, with names as pointers only. Recommendation strength: medium. |
| PR-008 | MEDIUM | UNDER-SCOPE | S7 execution contract | Original gate: "transition this IPD to `.aw/records/plans/executed/`" | Gate lacked never-push, the `--scope-reason`/`--scope-ack` fence wording, and runner-versus-executor lifecycle ownership, and read as a hand move. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Replaced with the five-point house execution contract. Recommendation strength: strong. |
| PR-009 | LOW | IN-SCOPE | Honest documentation | Original Goal "never leak host paths recorded under `invocation.executable`"; `src/pubrun/bundle/redact.py::redact_manifest_for_bundle`:471-503 keeps argv and script values scrub-only | Goal overclaimed: `shebang` is scrub-only and `invocation.argv`, `command_line`, `rerun_command`, and `methods.md` carry the same tokens. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Goal restated as four precise outcomes; boundary recorded in Scope check. Recommendation strength: strong. |
| PR-010 | LOW | IN-SCOPE | R4 spec/doc sync | Original sync section cited only `docs/architecture.md` | N/A claim lacked evidence for `docs/cli.md` and `CHANGELOG.md`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Cited `docs/cli.md` text and the unreleased status (`git merge-base --is-ancestor` negative for `18b0b5b` and `81fc492` against `v1.4.0`; no `pubrun exec` entry in `CHANGELOG.md`). Recommendation strength: medium. |

### Decisions

| ID | Question | Chosen | Alternatives considered | Basis | Reversible |
|---|---|---|---|---|---|
| D-1 | Review tier for `lmu6rh` | `standard` | `simple`, `complex` | Tier Q1, Q2, Q5 yes; Q3 no (one package, two source files) | yes |
| D-2 | Should `invocation.executable.shebang` be replaced wholesale or scrubbed? | Scrub only | Full replacement; absolute-path rule (would replace almost every shebang) | Interpreter directives are provenance; matches scrub-only treatment of `invocation.script` fields at `src/pubrun/bundle/redact.py::redact_manifest_for_bundle`:485-493 | yes |
| D-3 | How should E-02 decide when `invoked` or `container.image` is a path? | Absolute-local-path rule (leading `/`, `\`, `~`, `file:`, or `share_safety._WINDOWS_DRIVE_RE`) | Separator rule (breaks registry refs, PR-004); scrub only like `invocation.argv` (simpler, but drops the author's stated redaction intent) | Demonstration over 17 values in the review session; Docker and Apptainer references never start with these prefixes | yes |
| D-4 | Does the fix need a `CHANGELOG.md` entry? | No | Add a `### Fixed` line | Both features are unreleased and have no CHANGELOG entry yet (`git merge-base --is-ancestor 18b0b5b v1.4.0` false; same for `81fc492`) | yes |
| D-5 | How to stop enum values from being rewritten? | Add `dataset_format` and `on_over_budget` to `_SCRUB_SKIP_KEYS` | A new enum-membership check; leave unfixed | Existing documented mechanism `src/pubrun/bundle/share_safety.py::_SCRUB_SKIP_KEYS`:106-108 comment "schema-enum keys" | yes |
| D-6 | How to phrase the Deferred section when the orchestrator is not in the lane? | Keep the author's "None in this child plan" wording | Add `- Carrier: d6gyw9` (lint: `carrier d6gyw9 resolves to no backlog item or plan`) | `aw ipd lint --phase review-finalize` output; the child plan defers nothing of its own | yes |

### Step S6

- Checked: whether the review's edits need another pass. E-05 and V-05 were added, so rule 1 required one. I re-read the full revised plan against R1 through R4 and swept for stale wording (`[REDACTED]`, `container_image_identity`, `separator`, every `E-0n` reference in dependencies, Proposed changes, and V-items). The sweep found one more wording gap: Goal point 2 said the gate rejects the fields "when they are not" redacted, without the non-null condition. I fixed it in the same pass. No further findings. `aw ipd lint --phase review-finalize --agent` and `--phase author --agent` both exit `0` (`outcome: clean`).

AW-REVIEW: DONE
