---
subject: 67wop-pik16
subject_type: ipd
---
<!-- aw-managed: review metadata lives in .aw/records/meta/67wop-pik16.jsonl; use aw show 67wop-pik16; agents read .aw/AGENT_QUICKSTART.md -->
# Review findings: ipd 67wop-pik16

## Round 1

### Step P

- Checked: `.aw/records/plans/pending/20261204-doc-audit-02-67wop-pik16-document-reconcile-plugin-api-api-completeness-and-manifest.ipd.md` against `.aw/system/workflows/technical-writing/technical-writing.md` requirements 1 through 12 and `.aw/system/workflows/plan-review/steps/p-proofread.md`.
- Found: `## Concern` packed three multi-part findings into a single 195-word sentence (Req 2, Req 9) and omitted acronym expansions (`I/O`, `HPC`, `CLI`, `API`); the plan updates three related documentation files governed by four runtime/schema sources but lacked a Mermaid `erDiagram` (Req 12(a)); Markdown section citations omitted exact backticks or full heading titles (`docs/hpc.md` `### Out-of-band reconciliation (\`pubrun status --reconcile\`)`, `docs/hpc.md` `### Parent snapshots (\`meta_ref\`)`, `docs/manifest.md` `### Inheritance from a parent snapshot (\`meta_ref\`)`, `docs/manifest.md` `### File provenance record (\`$defs.file_provenance_record\`)`) rather than `p-proofread.md` Section 11.1 forms; and `## Deferred / out of scope` referenced `DOC-10`/`DOC-11` without naming their carriers (`51fef-vuv84`, `64gab-kis86`) or noting `OQ-01`'s 2026-12-06 resolution (`PR-004`). All writing defects fixed in place while preserving front matter, H2 order, `E-*`/`V-*` IDs, checkboxes, states, and obligations.

### Proofreading

#### Changes
| Location | Old text summary | New text summary | Reason |
|---|---|---|---|
| `## Concern` | Single 195-word sentence without acronym expansions | Numbered 3-item list with short sentences, expanded acronyms (`I/O`, `HPC`), and exact section/symbol citations | Satisfy `technical-writing.md` Reqs 1, 2, 9 and `p-proofread.md` Section 11.1 (`PR-004`) |
| `## Scope` | Prose only, no diagram | Added Mermaid `erDiagram` mapping runtime/schema sources to `docs/api.md`, `docs/manifest.md`, and `docs/hpc.md` | Satisfy `technical-writing.md` Req 12(a), (d), (e) for a plan modifying three related files (`PR-004`) |
| `E-01`..`E-04`, `## Findings`, `## Proposed changes`, `## Scope check`, `## Required tests / validation`, `V-01`..`V-04` | Omitted `sidecar.py` validation (`terminal=True`, `_REASON_TOKEN_RE`), `get_default_registry(*, include_entry_points=True)`, entry-point loading rules, exact H2 heading `## 10. Reconciliation Adapter Plugin API (\`pubrun.reconcile\`)` + `## API Summary` rows, exact locks in `core.py`/`file_io.py`, forked-process/timestamp behavior in `pubrun.print()`, `is_symlink` non-nullability, exact `docs/hpc.md` heading titles, and deterministic validation commands | Added every verified source/schema detail, exact headings and relative anchor `api.md#10-reconciliation-adapter-plugin-api-pubrunreconcile`, and dry-run-verified `python3 -c` commands for schema table column-1 coverage, relative link/anchor resolution, and Unicode dash scanning | Eliminate ambiguity and guarantee reproducible, non-tautological verification (`PR-002`, `PR-003`, `PR-004`) |
| `## Deferred / out of scope (with reason)` | Mentioned `DOC-10`/`DOC-11` on `59qut-giv82` without carriers | Cited backlog carriers `51fef-vuv84` and `64gab-kis86` and noted `OQ-01`'s 2026-12-06 resolution | Match current record state on disk (`PR-004`) |
| `## Approval and execution gate` | Unconditionally instructed executor to run `aw ipd begin` and `aw ipd finalize`; omitted scope fence, never-push, resolved-OQ confirmation, and hard-MUST honesty wording | Rewrote gate with all five required execution-contract clauses, conditional runner/executor ownership of `begin`/`finalize`, and 2026-09-01 scope-fence wording | Satisfy `r2-executability.md` Rubric G and `s7-finalize.md` execution-contract rules (`PR-001`) |

#### Issues
| ID | Location | Ambiguity | Information needed | Recommended answer | Recommendation strength |
|---|---|---|---|---|---|

### Step T

- Checked: `.aw/records/plans/pending/20261204-doc-audit-02-67wop-pik16-document-reconcile-plugin-api-api-completeness-and-manifest.ipd.md` front matter, `aw show 67wop-pik16 --history`, `E-01`..`E-04`, `scope_paths` (3 files, no `.aw/records/specs/*.spec.md`), orchestrator `59qut-giv82`, and sibling `93ton-fej55`.
1. Yes (bounded). Documents the public `pubrun.reconcile` adapter plugin contract (`docs/api.md`), completes public API threading/I/O semantics (`docs/api.md`), and completes manifest field documentation against `schemas/manifest.schema.json` (`docs/manifest.md`), while making zero runtime Python code or schema changes.
2. No. Modifies zero Python source files and zero tooling, security, commit, worktree-isolation, or sandbox modules.
3. No. Contains 4 cohesive execution items in 1 task group across 3 declared `scope_paths` (`Size assessment: standard`).
4. Yes. `scope_paths` (via `aw show 67wop-pik16`) lists all three modified files: `docs/api.md`, `docs/manifest.md`, and `docs/hpc.md`.
5. Yes (bounded). Inaccurate plugin validation rules, thread-safety claims, or schema field nullability in public reference documentation could mislead plugin authors or operators; all changes are documentation-only, tracked in git, and verifiable directly against live code and `schemas/manifest.schema.json`.

AW-TIER: standard

### Step R1

- Checked: `src/pubrun/reconcile/base.py` (lines 1-241), `src/pubrun/reconcile/__init__.py` (lines 1-69), `src/pubrun/reconcile/sidecar.py` (lines 20-360), `src/pubrun/reconcile/engine.py`, `src/pubrun/reconcile/slurm.py:678-679`, `pbs.py:222-223`, `lsf.py:311-312`, `sge.py:270-271`, `local.py:103-104`, `src/pubrun/core.py` (locks lines 57-93, `report` lines 1327-1398, `artifact` lines 1400-1438, `_get_print_log_lock` lines 1440-1449, `_should_log_pubrun_print` lines 1492-1511, `print` lines 1514-1585, `register_file` lines 1695-1726, `open` lines 2080-2108, `Popen` lines 2290-2350, `popen` lines 2390-2421), `src/pubrun/capture/file_io.py` (locking around `_data_files_lock` and `FileIoBudgetTracker._lock`), `src/pubrun/report/utils.py::hydrate_manifest_with_report` (lines 440-465), `schemas/manifest.schema.json` (`$defs.file_provenance_record`, all 37 properties), `docs/api.md` (lines 1-747), `docs/manifest.md` (lines 505-570, 873-898), and `docs/hpc.md` (lines 1-246).
- Found: Built-in adapter priorities (`slurm=10`, `pbs=11`, `lsf=12`, `sge=13`, `local=20`), the 10 omitted `file_provenance_record` table fields (`realpath`, `is_symlink`, `symlink_target`, `size_bytes`, `mtime`, `ctime`, `mtime_ns`, `inode`, `device`, `sha256`), the 7 omitted Threading Model functions, and `hydrate_manifest_with_report`'s `entrypoint_type == "exec"` exception all verify against live code and schema. Surfaced five source/heading precision omissions (`PR-002`): `sidecar.py` observation validation (`terminal=True`, `_REASON_TOKEN_RE`), `get_default_registry(*, include_entry_points=True)` and entry-point loading semantics, exact `docs/api.md` Section 10 heading + `API Summary` rows, exact locks and `pubrun.print()` fork/timestamp behavior, `is_symlink` non-nullability (`bool`), and exact `docs/hpc.md` heading titles (`### Out-of-band reconciliation (\`pubrun status --reconcile\`)` and `### Parent snapshots (\`meta_ref\`)`). All fixed in place.

### Step R2

- Checked: `aw ipd lint --phase author --agent` (clean, exit 0, 0 findings), 1:1 E/V bijection (`E-01`..`E-04` <-> `V-01`..`V-04`, `highest_e_allocated: 04`), `scope_paths` (3 files matching `E-01`..`E-04`), `item_dependencies: []` (disjoint from siblings `93ton-fej55` and `95yaf-vir94`; prerequisite to `96jag-qus13`), intra-plan dependency `E-04 -> E-01` (ensures target anchor in `docs/api.md` exists before `docs/hpc.md` links to it), runtime-demonstration reachability (all V-items verify diffs and deterministic read-only checks, reachable by construction), and S7 execution contract.
- Found: `## Approval and execution gate` unconditionally instructed the executor to run `aw ipd begin` and `aw ipd finalize` and omitted conditional runner/executor ownership, the `scope_paths` fence with `--scope-reason`/`--scope-ack`, never-push, resolved-OQ confirmation, and hard-MUST pasted-output wording (`PR-001`); `## Required tests / validation`, `V-03`, and `V-04` lacked concrete deterministic commands for `$defs.file_provenance_record` table-column coverage, relative markdown link/anchor validation, and Unicode dash checking (`PR-003`). Dry-ran the added validation scripts to confirm the column-1 schema check detects the 10 currently missing table rows (not fooled by prose or description mentions) and the GFM anchor slugger keeps underscores (`configuration.md#capturefile_io`) with zero false positives. Re-ran `aw ipd lint --phase review-finalize --agent`: `outcome: clean`, `exit: 0`, `findings: 0`.

### Step R3

- Checked: Security and privacy (full form) across `E-01`..`E-04`: the plan edits only `docs/api.md`, `docs/manifest.md`, and `docs/hpc.md`, introducing zero runtime code, secrets, credentials, or outbound calls. Verified that `E-01` documents strict allowlist regex validation (`_ADAPTER_NAME_RE`, `_REASON_TOKEN_RE`), non-raising entry-point isolation, and CLI-only import isolation (`pubrun.reconcile` never imports `pubrun.core`), and `E-03`/`E-04` leave `meta_ref` path-confinement policy intact.
- Verified: No security or privacy defects remain.

### Step R4

- Checked: Engineering Rubric (A correctness/data integrity, C architecture/operability, D anti-regression/domain invariants, E testing/verification, F KISS/principles/UX, right-sizing and conceptual density, and `## Spec / documentation sync`).
- Verified: All 4 E-items are single-concern, cohesive, and right-sized (4 E-items, 3 `scope_paths`, within `IPD-Z603` guidance); `E-01` and `E-02` cleanly separate the new `pubrun.reconcile` API reference from existing Threading Model / Section 7 / Section 8 updates in `docs/api.md`; `## Spec / documentation sync` truthfully covers `docs/api.md`, `docs/manifest.md`, and `docs/hpc.md` and notes sibling `93ton-fej55` covers `docs/functional_spec.md#18.3 Hydration Rules`.

### Step S5

- Checked: `## Open questions` (none), `## Deferred / out of scope (with reason)` (none within this child; Set-level items tracked on `59qut-giv82` with carriers `51fef-vuv84` and `64gab-kis86`), and findings `PR-001`..`PR-004` (all Low Remediation Risk and fixed in place). Recorded self-resolved decision `D-1` in `### Decisions` below (`Reversible: yes`). Zero open or blocking questions remain.

### Decisions

| ID | Question | Chosen | Alternatives considered | Basis | Reversible |
|---|---|---|---|---|---|
| D-1 | What heading title and placement should the new `pubrun.reconcile` section use in `docs/api.md` so `E-04` links to a stable anchor? | Place `## 10. Reconciliation Adapter Plugin API (\`pubrun.reconcile\`)` directly after `## 9. Post-hoc Reproducibility Diagnostics` (anchor `api.md#10-reconciliation-adapter-plugin-api-pubrunreconcile`) and add summary rows to `## API Summary`. | Use an unnumbered heading or omit `## API Summary` rows. | `docs/api.md:616,691,717-719` uses numbered H2 sections `## 1.`..`## 9.` and lists post-hoc subpackage functions (`pubrun.report`) in `## API Summary`. | yes |

### Findings

| ID | Severity | Scope | Area | Evidence | Finding | Remediation Risk | Decision | Resolution |
|---|---|---|---|---|---|---|---|---|
| PR-001 | HIGH | UNDER-SCOPE | `r2-executability.md` Rubric G / `s7-finalize.md` Execution contract | `.aw/records/plans/pending/20261204-doc-audit-02-67wop-pik16-document-reconcile-plugin-api-api-completeness-and-manifest.ipd.md:121` vs `.aw/system/workflows/plan-review/steps/s7-finalize.md:31-46` | `## Approval and execution gate` unconditionally instructed the executor to run `aw ipd begin` and `aw ipd finalize` (instead of conditional runner/executor ownership), and omitted the `scope_paths` fence declaration (`--scope-reason`/`--scope-ack` without stopping over scope), never-push rule, resolved-open-questions confirmation, and hard-MUST pasted-output honesty wording. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Rewrote `## Approval and execution gate` with all five required execution-contract clauses, conditional runner/executor ownership of `aw ipd begin`/`finalize`, and the 2026-09-01 scope-fence wording (recommendation strength: `very strong`). |
| PR-002 | MEDIUM | UNDER-SCOPE | `r1-references.md` / `r2-executability.md` / `r4-engineering.md` Spec & documentation sync | `.aw/records/plans/pending/20261204-doc-audit-02-67wop-pik16-document-reconcile-plugin-api-api-completeness-and-manifest.ipd.md:28-46` vs `src/pubrun/reconcile/sidecar.py:144-171`, `src/pubrun/reconcile/base.py:158-193,233`, `src/pubrun/core.py:73,1395,1435,1440,1558-1566,2297`, `src/pubrun/capture/file_io.py:413,606`, `schemas/manifest.schema.json`, `docs/hpc.md:95,223` | Five source/heading precision omissions: (1) `E-01` omitted `sidecar.py` validation (`terminal=True`, `_REASON_TOKEN_RE`), `get_default_registry(*, include_entry_points=True)`, entry-point loading semantics, exact H2 heading `## 10. Reconciliation Adapter Plugin API (\`pubrun.reconcile\`)`, and `## API Summary` rows; (2) `E-02` did not name the observed locks in `core.py`/`file_io.py` or `pubrun.print()`'s forked-process skip and timestamp behavior; (3) `E-03(b)` did not call out `is_symlink` as non-nullable `bool` vs the 9 nullable fields in `schemas/manifest.schema.json`; (4) `E-03(a)` omitted the `capture_state.status == "suppressed"` condition from `hydrate_manifest_with_report`; and (5) `E-04` truncated `docs/hpc.md`'s exact heading `### Out-of-band reconciliation (\`pubrun status --reconcile\`)` and omitted backticks on `### Parent snapshots (\`meta_ref\`)`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Added all verified source/schema details, exact headings, and deterministic relative anchor `api.md#10-reconciliation-adapter-plugin-api-pubrunreconcile` across `E-01`..`E-04`, `## Findings`, `## Proposed changes`, and `V-01`..`V-04` (recommendation strength: `very strong`). |
| PR-003 | MEDIUM | UNDER-SCOPE | `r2-executability.md` / `r4-engineering.md` E Testing & verification | `.aw/records/plans/pending/20261204-doc-audit-02-67wop-pik16-document-reconcile-plugin-api-api-completeness-and-manifest.ipd.md:78-82,106-114` | `## Required tests / validation`, `V-03`, and `V-04` demanded `$defs.file_provenance_record` table coverage, markdown link/anchor validation, and zero Unicode em/en dashes without concrete deterministic verification commands. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Added three dry-run-verified `python3 -c` commands in `## Required tests / validation` (column-1 table-row check against `schemas/manifest.schema.json`, GFM relative link/anchor check preserving underscores, and Unicode `U+2013`/`U+2014` scan) and required their pasted outputs in `V-03` and `V-04` (recommendation strength: `strong`). |
| PR-004 | LOW | IN-SCOPE | `p-proofread.md` / `technical-writing.md` Reqs 1, 2, 9, 11, 12 | `.aw/records/plans/pending/20261204-doc-audit-02-67wop-pik16-document-reconcile-plugin-api-api-completeness-and-manifest.ipd.md:12,16,52,71` | Writing, diagram, and citation polish: (1) `## Concern` packed three multi-part gaps into one 195-word sentence and omitted first-use acronym expansions (`I/O`, `HPC`, `CLI`, `API`); (2) the plan modifies three related files governed by four runtime/schema sources but lacked a Mermaid `erDiagram` (`technical-writing.md` Req 12(a)); (3) `## Project conventions discovered` cited `module.function` instead of `path::Symbol` / `path#Heading text`; and (4) `## Deferred / out of scope` did not cite `DOC-10`/`DOC-11` carriers (`51fef-vuv84`, `64gab-kis86`) or `OQ-01`'s 2026-12-06 resolution. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Restructured `## Concern` into a numbered list with expanded acronyms, added a Mermaid `erDiagram` in `## Scope`, standardized citations per `p-proofread.md` Section 11.1, and updated `## Deferred / out of scope` with carriers and resolution status (recommendation strength: `strong`). |

### Step S6

- Checked: Round 1 made zero additions or removals of `E-*`/`V-*` items and zero changes to `scope_paths` or `item_dependencies`. Re-read the complete revised plan (lines 1-145), swept every section for stale wording, dry-ran the validation commands, confirmed `aw ipd lint --phase review-finalize --agent` exits 0 (`outcome: clean`, `findings: 0`), and confirmed zero open or blocking questions remain. Ready to finalize (`Step S7`).

AW-REVIEW: DONE
