---
subject: 96dof-muv52
subject_type: ipd
---
<!-- aw-managed: review metadata lives in .aw/records/meta/96dof-muv52.jsonl; use aw show 96dof-muv52; agents read .aw/AGENT_QUICKSTART.md -->
# Review findings: plan 96dof-muv52

## Round 1

### Proofreading

#### Changes
| Location | Old text summary | New text summary | Reason |
|---|---|---|---|
| `## Approval and execution gate` | Unconditional instruction to complete post-gate lifecycle transition, omitting never-push and scope-fence justification | Added conditional managed-lane runner vs. manual `aw ipd finalize` ownership, scope-fence justification (`--scope-reason`/`--scope-ack`), and never-push rule | Satisfies plan-review R2 / S7 execution contract |

#### Issues
| ID | Location | Ambiguity | Information needed | Recommended answer | Recommendation strength |
|---|---|---|---|---|---|

### Step T

- Checked: `.aw/records/plans/pending/20261128-a1128-func-03-96dof-muv52-align-configuration-cli-api-hpc-and-readme-documentation-wit.ipd.md` front matter, `E-01`..`E-04`, and `- Scope-Paths:`.
1. No — updates six Markdown documentation files to match already-shipped features and sibling plans `53yep-dov19` and `72bop-ruw96`; changes no spec, CLI option, file format, or configuration key.
2. No — documentation-only (`Work-Kind: chore`); touches no security, commit, worktree, or sandbox code.
3. No — four cohesive execution items across six documentation files.
4. Yes — `- Scope-Paths:` lists `docs/configuration.md, docs/api.md, docs/cli.md, docs/functional_spec.md, docs/hpc.md, README.md`.
5. No — documentation-only edits are trivially reversible and cannot lose data or break code.

Tier: `simple`

### Step Q

- Checked: all six `- Scope-Paths:` on disk, `src/pubrun/resources/default.toml` (`[capture.exec]`, `max_executable_hash_bytes = 67108864`, `probe_version = true`), `src/pubrun/config.py::_CORE_SHORTCUTS` (`profile`, `output_dir`, `auto_start`, `meta_ref`, `group`), and sibling plans `53yep-dov19` and `72bop-ruw96` (`Status: reviewed`, `Readiness: go-pending-approval`, test paths matching `V-04`).
- Verified: Documentation-only edits cannot break runtime behavior; `E-04` / `V-04` verifies key parity, zero em/en dashes, and whole-Set `pytest` after `53yep-dov19` and `72bop-ruw96` execute.

### Step S5

- Checked: `## Open questions` (`None.`) and `## Deferred / out of scope (with reason)`.
- Verified: Added `- Carrier-Declined:` to the deferred Sphinx/MkDocs roadmap item (`PR-001`). No open questions remain.

### Findings

| ID | Severity | Scope | Area | Evidence | Finding | Remediation Risk | Decision | Resolution |
|----|----------|-------|------|----------|---------|------------------|----------|------------|
| PR-001 | MEDIUM | IN-SCOPE | S5 (`check.ipd-uncarried-obligation`) | `.aw/records/plans/pending/20261128-a1128-func-03-96dof-muv52-align-configuration-cli-api-hpc-and-readme-documentation-wit.ipd.md:94` | Deferred Sphinx/MkDocs roadmap item lacked an explicit `- Carrier-Declined:` line required by `check.ipd-uncarried-obligation`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Added `- Carrier-Declined:` citing `README.md` Roadmap #1. Recommendation strength: very strong. |
| PR-002 | LOW | IN-SCOPE | R2 / S7 (Execution contract) | `.aw/records/plans/pending/20261128-a1128-func-03-96dof-muv52-align-configuration-cli-api-hpc-and-readme-documentation-wit.ipd.md:139` | `## Approval and execution gate` stated the post-gate lifecycle transition unconditionally instead of separating managed-lane runner ownership from manual `aw ipd finalize`, and omitted scope-fence justification and the never-push rule. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Updated `## Approval and execution gate` with conditional runner/manual finalize ownership, scope-fence justification (`--scope-reason`/`--scope-ack`), and the never-push rule. Recommendation strength: strong. |

### Decisions

| ID | Question | Chosen | Alternatives considered | Basis | Reversible |
|---|---|---|---|---|---|

## Round 2

### Proofreading

#### Changes
| Location | Old text summary | New text summary | Reason |
|---|---|---|---|
| `- Review-Depth:` | `simple` | `standard` | Updates `docs/functional_spec.md` and public CLI/JSON/cleanup contract documentation across 6 user-facing docs (`Step T` Q1 = Yes) |
| `## Goal`, `## Project conventions` | Unexpanded `API` and `HPC` in body prose; `module.function` citation form | Expanded `Application Programming Interface (API)` and `High-Performance Computing (HPC)` in `## Goal`; normalized citation convention to `path::Symbol` | Technical Writing Standard Reqs 1, 4 and `steps/p-proofread.md` Section 11.1 (`PR-203`) |
| `E-02`, `## Proposed changes` #2, `V-02` | Vague "authoritative-reconciliation cleanup semantics"; omitted `pubrun show --json` additive fields and `72bop-ruw96` `--preflight` / `--info` doc sync | Stated `53yep-dov19` E-03's exact `high`-confidence + matching-`run_id` remote-lock cleanup rule (`58pox-xop41` OQ-01 Option 1), `53yep-dov19` E-04's `--json` `"effective_status"` and 7-key `"reconciliation"` fields, and `72bop-ruw96`'s `exec` `--preflight` (`entrypoint_executable`, `entrypoint_container_image`) and `pubrun --info` `force_console` updates | Align doc sync with post-review sibling plans `53yep-dov19` and `72bop-ruw96` (`PR-201`) |
| `E-04`, `## Proposed changes` #4, `V-01`, `V-04` | Unspecified `default.toml` key-audit method | Specified section-scoped Markdown table audit (parsing `### \`[<section>]\`` headings and ``| `<key>` |`` rows, not bare whole-file substring matching) | Prevent false passes where `[core].group` matches `PUBRUN_GROUP`/`group_arrays` (`PR-202`) |
| `## Approval and execution gate` | Omitted explicit open-questions clearance | Added `all blocking open questions are resolved (zero open questions)` | Satisfy Plan Review S7 execution contract (`PR-203`) |

#### Issues
| ID | Location | Ambiguity | Information needed | Recommended answer | Recommendation strength |
|---|---|---|---|---|---|

### Step T

- Checked: `.aw/records/plans/pending/20261128-a1128-func-03-96dof-muv52-align-configuration-cli-api-hpc-and-readme-documentation-wit.ipd.md` front matter, `E-01`..`E-04`, and `- Scope-Paths:`.
1. Yes — updates `docs/functional_spec.md` and public CLI, JSON, configuration, API, and cleanup contract documentation across six user-facing docs to synchronize with sibling plans `53yep-dov19` and `72bop-ruw96`.
2. No — documentation-only (`Work-Kind: chore`); touches no security, commit, worktree, or sandbox code.
3. No — four focused execution items across six documentation files.
4. Yes — `- Scope-Paths:` explicitly lists `docs/configuration.md, docs/api.md, docs/cli.md, docs/functional_spec.md, docs/hpc.md, README.md`.
5. No — documentation-only edits are trivially reversible and cannot lose data or break code.

Tier: `standard`

### Step R1

- Checked: `src/pubrun/resources/default.toml`, `src/pubrun/config.py::_CORE_SHORTCUTS`, `docs/configuration.md`, `docs/api.md`, `docs/cli.md`, `docs/functional_spec.md`, `docs/hpc.md`, `README.md`, Set orchestrator `48fup-sot58`, and sibling plans `53yep-dov19` and `72bop-ruw96` (post-Round-2).
- Verified:
  - Section-scoped audit of `src/pubrun/resources/default.toml` (91 leaf keys) against `docs/configuration.md` confirmed exactly two missing units: `core.group` (missing row in `### \`[core]\``, lines 48-58) and `capture.exec.{max_executable_hash_bytes, probe_version}` (missing section). Also confirmed bare whole-file substring search would falsely pass `core.group` because `group` appears in `PUBRUN_GROUP`/`group_arrays` (`PR-202`).
  - Verified `docs/configuration.md:254-255` and `docs/api.md:95` still state four flat shortcuts while `src/pubrun/config.py::_CORE_SHORTCUTS` has five (`profile`, `output_dir`, `auto_start`, `meta_ref`, `group`).
  - Verified `PUBRUN_ALLOW_NESTED` and `PUBRUN_PARENT_RUN_ID` appear in `src/pubrun/resources/default.toml:16-17` and are absent from `docs/configuration.md:395-418`.
  - Verified zero existing em/en dashes across all six target documentation files, and verified `README.md:532` (Roadmap #1 Sphinx/MkDocs) and `README.md:536` (`Recently shipped`).
  - Verified `53yep-dov19` (E-03 `high`-confidence + matching `run_id` remote-lock cleanup rule; E-04 `show --json` `"effective_status"` and 7-key `"reconciliation"`) and `72bop-ruw96` (E-01 `sample_hash` + `--info` `force_console`; E-02 `exec` `--preflight` `entrypoint_executable`/`entrypoint_container_image`) (`PR-201`).

### Step R2

- Checked: `E-01`..`E-04` <-> `V-01`..`V-04` 1:1 bijection, `- Scope-Paths:` (all 6 doc files), `- Item-Dependencies: executed:53yep-dov19, executed:72bop-ruw96` (matching `48fup-sot58` row 03 and `V-04`'s reference to `tests/test_reconcile_consumers.py` created by `53yep-dov19`), concrete non-tautological evidence in `V-01`..`V-04` (strengthened to section-scoped key audit in `PR-202`), and complete execution contract in `## Approval and execution gate` (`PR-203`).

### Step R3

- Checked: documentation accurately preserves `53yep-dov19` E-03's fail-closed security boundary for `pubrun clean` (only `high`-confidence + matching-`run_id` sidecars bypass `--force-remote-locks`; `"medium"`/`"low"`, mismatched/missing `run_id`, malformed/symlinked sidecars, active local PIDs, unreadable/symlinked locks, and symlink/confinement escapes remain strictly refused) (`PR-201`), and `72bop-ruw96` E-02's read-only offline `--preflight` boundary (never executing wrapped binaries).

### Step R4

- Checked: right-sizing (4 focused E-items, 6 Scope-Paths), cross-plan alignment with `53yep-dov19`, `72bop-ruw96`, and `48fup-sot58`, honest documentation per `docs/architecture.md` and `CONTRIBUTING.md`, zero em/en dashes enforcement in user-facing docs, and deferred Sphinx/MkDocs item with valid `- Carrier-Declined:`.

### Step S5

- Checked: `## Open questions` (`None.`), `## Deferred / out of scope (with reason)` (Sphinx/MkDocs with `- Carrier-Declined:`), and all Round 2 findings `PR-201`..`PR-203` (all FIXED in place at Low Remediation Risk). Zero open questions remain.

### Step S6

- Checked: No `E-*`/`V-*` items were added or removed and neither `- Scope-Paths:` nor `- Item-Dependencies:` changed; re-read the complete revised plan and confirmed consistency across all sections (`AW-REVIEW: DONE`).

### Decisions

| ID | Question | Chosen | Alternatives considered | Basis | Reversible |
|---|---|---|---|---|---|
| D-1 | Review tier for `96dof-muv52` | `standard` (Q1 = Yes) | Keep `simple` from Round 1 | `96dof-muv52` edits `docs/functional_spec.md` and public CLI/JSON/cleanup contract docs across 6 files; `standard` runs R1..R4 and surfaced `PR-201` and `PR-202`. | yes |
| D-2 | How should `E-04`/`V-01`/`V-04` check `default.toml` parity in `docs/configuration.md`? | Require a section-scoped parser checking every leaf key under `[<section>]` against ``\| `<key>` \|`` rows under `### \`[<section>]\`` | Allow bare whole-file substring matching | Verified on current repo that whole-file substring search misses missing `[core].group` row because `"group"` appears under `PUBRUN_GROUP`/`group_arrays` (`docs/configuration.md:48-58, 337, 416`). | yes |

### Findings

| ID | Severity | Scope | Area | Evidence | Finding | Remediation Risk | Decision | Resolution |
|---|---|---|---|---|---|---|---|---|
| PR-201 | HIGH | UNDER-SCOPE | Plan Review R1 / R4 / R7 (doc sync fidelity with `53yep-dov19` & `72bop-ruw96`) | `.aw/records/plans/pending/20261128-a1128-func-01-53yep-dov19-integrate-reconciliation-sidecars-into-inspect-show-and-clea.ipd.md:93-101`, `.aw/records/plans/pending/20261128-a1128-func-02-72bop-ruw96-close-exec-cli-preflight-info-and-tui-feature-parity-gaps.ipd.md:52-66`, `.aw/records/plans/pending/20261128-a1128-func-03-96dof-muv52-align-configuration-cli-api-hpc-and-readme-documentation-wit.ipd.md:56-59` | `E-02` and `V-02` used vague "authoritative-reconciliation cleanup semantics" instead of `53yep-dov19` E-03's maintainer-decided `high`-confidence + matching-`run_id` remote-lock rule (`58pox-xop41` OQ-01 Option 1), omitted `53yep-dov19` E-04's additive `pubrun show --json` fields (`"effective_status"`, 7-key `"reconciliation"`), and omitted `72bop-ruw96`'s user-facing `exec` `--preflight` checks (`entrypoint_executable`, `entrypoint_container_image`) and `pubrun --info` `force_console` output in `docs/cli.md` and `docs/functional_spec.md`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Updated `E-02`, `## Proposed changes` #2, and `V-02` with exact `53yep-dov19` E-03/E-04 and `72bop-ruw96` E-01/E-02 user-facing documentation contracts (recommendation strength: `very strong`). |
| PR-202 | MEDIUM | IN-SCOPE | Plan Review R2 / R4 (tautological `default.toml` key check) | `src/pubrun/resources/default.toml:45`, `docs/configuration.md:48-58,337,416`, `.aw/records/plans/pending/20261128-a1128-func-03-96dof-muv52-align-configuration-cli-api-hpc-and-readme-documentation-wit.ipd.md:70-73,122,134` | `E-04`, `V-01`, and `V-04` did not specify section-scoped key auditing; a bare whole-file substring check falsely passes `[core].group` because `"group"` appears in `PUBRUN_GROUP` and `group_arrays` even though `group` is absent from the `### \`[core]\`` table. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Required section-scoped `### \`[<section>]\`` and ``\| `<key>` \|`` row verification in `E-04`, `## Proposed changes` #4, `V-01`, and `V-04` (recommendation strength: `very strong`). |
| PR-203 | LOW | UNDER-SCOPE | Plan Review S7 & Technical Writing Standard Reqs 1, 4 | `.aw/records/plans/pending/20261128-a1128-func-03-96dof-muv52-align-configuration-cli-api-hpc-and-readme-documentation-wit.ipd.md:29,79,143` | `## Approval and execution gate` omitted explicit open-questions clearance; `API` and `HPC` were unexpanded on first use in body prose; and `Project conventions` line 79 used `module.function` instead of canonical `path::Symbol` (`steps/p-proofread.md` Section 11.1). | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Added open-questions clearance to the gate, expanded `API` and `HPC` in `## Goal`, and updated line 79 to `path::Symbol` (recommendation strength: `strong`). |
