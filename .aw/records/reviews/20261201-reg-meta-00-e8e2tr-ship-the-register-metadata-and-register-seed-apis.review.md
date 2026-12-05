---
subject: e8e2tr
subject_type: ipd
---
<!-- aw-managed: review metadata lives in .aw/records/meta/e8e2tr.jsonl; use aw show e8e2tr; agents read .aw/AGENT_QUICKSTART.md -->
# Review findings: ipd e8e2tr

## Round 1

### Step P

- Checked: `.aw/records/plans/pending/20261130-reg-meta-00-e8e2tr-ship-the-register-metadata-and-register-seed-apis.ipd.md` against `.aw/system/workflows/technical-writing/technical-writing.md` requirements 1 through 12 and `.aw/system/workflows/plan-review/steps/p-proofread.md`.
- Found: line 22 carried legacy `.agents/workflows/` fallback boilerplate; `API`, `JSON`, `PEP`, `RNG`, and `RO-Crate` were unexpanded on first prose use; `- Concern:`, `## Child IPDs`, `## Completion criteria`, and `## Cross-IPD validation` used bare symbol names and pytest `::Class::method` syntax instead of `path::Symbol` and `path::Class.method`; `- Concern:` omitted backlog `nwua8b`'s path; and gate clause 5 did not explicitly forbid hand-rolled `git mv` to `executed/` (`PR-003`). The Mermaid dependency flowchart accurately matches the five-child DAG and orchestrator retirement flow (Req 12).

### Proofreading

#### Changes
| Location | Old text summary | New text summary | Reason |
|---|---|---|---|
| Line 22 (now line 24), `- Concern:`, `## Child IPDs`, `## Completion criteria`, `## Cross-IPD validation`, `## Deferred / out of scope`, gate clause 5 | Legacy `.agents/workflows/` parenthetical; unexpanded `API`, `JSON`, `PEP`, `RNG`, `RO-Crate`; bare symbol names and `::Class::method` syntax; unlinked `nwua8b` path; gate clause 5 omitted hand-rolled `git mv` ban | Clean technical-writing standard pointer; expanded acronyms on first prose use; standardized `path::Symbol` and `path::Class.method` citations; cited `nwua8b` path; added `Never hand-roll git mv to executed/.` | `p-proofread.md` Section 11.1, technical writing Reqs 1 and 11, and S7 execution contract (`PR-003`) |
| `## Child IPDs`, `## Completion criteria`, `## Cross-IPD validation`, `## Required tests / validation` | Cited `-p no:randomly` and `"three-platform mypy"` only; inaccurately described `1t6oy6`'s scope fence as stopping on differences; omitted secret-key redaction in `## Completion criteria` and cross-Set overlap note | Aligned with all five hardened children (`--no-cov -p randomly`, Python 3.10 plus three-platform and PEP 561 `mypy`, accurate `1t6oy6` doc-sync fence wording, secret-key redaction, and cross-Set merge note for approved overlapping Sets) | Aligns orchestrator summary and cross-IPD validation with hardened `7322ph`, `uf51ef`, `jc08t4`, `1t6oy6`, and `yaubi3` (`PR-001`) |
| `OQ-01` | Recorded `- Owner: maintainer` on author-resolved question | Changed `- Owner:` to `plan author`, noted confirmation across reviewed children, and recorded reversible decision `D-1` in `### Decisions` | `s5-questions.md` item 5 owner attestation rule (`PR-002`) |

#### Issues
| ID | Location | Ambiguity | Information needed | Recommended answer | Recommendation strength |
|---|---|---|---|---|---|

### Step R1

- Checked: `.aw/records/plans/pending/20261130-reg-meta-00-e8e2tr-ship-the-register-metadata-and-register-seed-apis.ipd.md`, all five hardened child plans in Set `reg-meta` (`7322ph`, `uf51ef`, `jc08t4`, `1t6oy6`, `yaubi3`), all five child review records, backlog item `nwua8b` (`.aw/records/backlog/graduated/20261129-a1128-usecase-01-nwua8b-register-metadata-seed-apis.backlog.md`), `schemas/manifest.schema.json`, `docs/functional_spec.md` (`14.3`), `docs/architecture.md` (`20`, `22`), `README.md` (`Roadmap`), `TODO.md` (`Removed from Roadmap`), and `.github/workflows/ci.yml` (`test` and `typecheck` jobs).
- Verified: every cited file path (25/25 in `- Scope-Paths:`), child filename, dependency edge, and backlog reference resolves accurately. Found validation/cross-IPD drift against the five hardened children (`PR-001`), `OQ-01` misattributed to `- Owner: maintainer` (`PR-002`), and minor citation/boilerplate/gate polish (`PR-003`).

### Step R2

- Checked: `aw ipd lint --phase author --agent` (clean, exit 0, 0 findings), `E-01`..`E-05` <-> `V-01`..`V-05` bijection (`Highest E allocated: 05`), typed child-tracking row conformance (`IPD-S407`: all five `CONFIRM <id6> REACHED executed` rows intact, rows 5 -> 5), exact child filenames in `## Child IPDs` and `V-01`..`V-05`, exact 25-path pairwise-disjoint `- Scope-Paths:` union across all five children (zero missing, zero extra), five-point orchestrator execution contract, and orchestrator coverage (`IPD-S408`). Check T skipped per spec `k3yx72` Section 5.1 (Order-00 orchestrator).
- Coverage check (`IPD-S408`):
  - Pre-pass: `aw ipd coverage e8e2tr --agent` exited `0` (`ready: true`, `cached: true`, fingerprint `e69dfe22ecba`, `finding_codes: []`).
  - Attempt 1 (after Round 1 edits): `aw ipd coverage --no-commit e8e2tr --agent` exited `0` (`ready: true`, `calls: 1`, `written: true`, fingerprint `30b9e78e642b`, `- Coverage: pass`, `finding_codes: []`). Rows: 5 -> 5.

### Step R7

- Checked: Set-wide consistency across `e8e2tr` and all five children (`7322ph` Order 1, `uf51ef` Order 2, `jc08t4` Order 3, `1t6oy6` Order 4, `yaubi3` Order 5; all `- Status: reviewed`, `- Readiness: go-pending-approval`). Verified exact 25-path strictly pairwise-disjoint `- Scope-Paths:` union (`3 + 8 + 5 + 6 + 3 = 25`), exact DAG dependency edges (`7322ph` -> `uf51ef`, `7322ph` -> `jc08t4`, `{7322ph, uf51ef, jc08t4}` -> `1t6oy6`, `1t6oy6` -> `yaubi3`), consistent `--no-cov -p randomly` and CI-parity `mypy` (default + Python 3.10 + `win32` + `darwin`, plus PEP 561 mode submodules in `uf51ef`/`yaubi3`), consistent `OQ-01` owner (`plan author`) and `extensions.metadata` choice across `e8e2tr`, `7322ph`, `jc08t4`, `1t6oy6`, and `yaubi3`, consistent outstanding CI matrix confirmation across `7322ph`, `uf51ef`, and `yaubi3`, and complete ownership of every completion criterion and cross-IPD check. Documented cross-Set overlaps (`a1130-bugs`, `a1130-docs`, `sched-recon`, `win-tree`, `uu8jmp`). Fixed `PR-001`..`PR-003` in place.

### Step S5

- Checked: `## Open questions` (`OQ-01`) in `e8e2tr` and across all five children (`7322ph` OQ-01/OQ-02 resolved with `- Owner: plan author`; `uf51ef`, `jc08t4`, `1t6oy6`, `yaubi3` have `- none.`), `## Deferred / out of scope (with reason)` (all three entries carry `- Carrier-Declined:`), and findings `PR-001`..`PR-003` (all Low Remediation Risk and fixed in place). Changed `OQ-01` `- Owner: maintainer` to `- Owner: plan author` (`PR-002`) and recorded reversible decision `D-1` in `### Decisions` below. Zero blocking open questions remain.

### Decisions

| ID | Question | Chosen | Alternatives considered | Basis | Reversible |
|---|---|---|---|---|---|
| D-1 | Where in `manifest.json` should `register_metadata()` store user-registered metadata (`OQ-01`)? | Under `extensions.metadata`, reusing the schema's existing free-form `extensions` object with zero schema changes and existing bundle-redaction support | Add a new top-level manifest key (would require changing `schemas/manifest.schema.json`, which sets `additionalProperties: false` at the top level) | `schemas/manifest.schema.json` (`extensions`), `src/pubrun/bundle/redact.py::redact_manifest_for_bundle`, and hardened child `7322ph` `OQ-01` / `D-1` | yes |

### Findings

| ID | Severity | Scope | Area | Evidence | Finding | Remediation Risk | Decision | Resolution |
|---|---|---|---|---|---|---|---|---|
| PR-001 | MEDIUM | IN-SCOPE | `r7-cross-plan.md` / `r1-references.md` Child alignment & cross-Set overlap | `.aw/records/plans/pending/20261130-reg-meta-00-e8e2tr-ship-the-register-metadata-and-register-seed-apis.ipd.md:98,105,111,114,133` vs hardened `7322ph:161-164`, `uf51ef:103-107`, `jc08t4:110-113`, `1t6oy6:122-124,165`, `yaubi3:112-115` | `## Child IPDs`, `## Completion criteria`, `## Cross-IPD validation`, and `## Required tests / validation` drifted from the five hardened children: cited `-p no:randomly` and `"three-platform mypy"` only (omitting `--no-cov -p randomly`, `mypy --python-version 3.10`, and PEP 561 `--strict --no-implicit-reexport`), inaccurately described `1t6oy6`'s scope fence as stopping on differences, omitted secret-key values in bundle redaction, and omitted noting approved cross-Set overlaps (`a1130-bugs`, `a1130-docs`, `sched-recon`, `win-tree`, `uu8jmp`). | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Aligned `## Child IPDs`, `## Completion criteria`, `## Cross-IPD validation`, and `## Required tests / validation` with all five hardened children and added the cross-Set merge note (recommendation strength: `very strong`). |
| PR-002 | LOW | IN-SCOPE | `s5-questions.md` owner attestation rule | `.aw/records/plans/pending/20261130-reg-meta-00-e8e2tr-ship-the-register-metadata-and-register-seed-apis.ipd.md:137-142` (`OQ-01`) vs `.aw/system/workflows/plan-review/steps/s5-questions.md:21`, hardened `7322ph:173-178` | `OQ-01` recorded `- Owner: maintainer` even though it was resolved by the plan author during unattended graduation rather than answered by a human maintainer (matching child `7322ph` `OQ-01`, whose review corrected `- Owner:` to `plan author`). | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Changed `- Owner: maintainer` to `- Owner: plan author` on `OQ-01`, updated the rationale to note confirmation across the reviewed Set, and recorded reversible decision `D-1` in `### Decisions` above (recommendation strength: `strong`). |
| PR-003 | LOW | IN-SCOPE | `p-proofread.md` / `technical-writing.md` Reqs 1, 11 / `s7-finalize.md` | `.aw/records/plans/pending/20261130-reg-meta-00-e8e2tr-ship-the-register-metadata-and-register-seed-apis.ipd.md:5,22,32,94,112,119,123,183` | Line 22 carried legacy `.agents/workflows/` fallback boilerplate; `API`, `JSON`, `PEP`, `RNG`, and `RO-Crate` were unexpanded on first prose use; `- Concern:`, `## Child IPDs`, `## Completion criteria`, and `## Cross-IPD validation` used bare symbol names and pytest `::Class::method` syntax instead of `path::Symbol` and `path::Class.method`; `- Concern:` omitted `nwua8b`'s path; and gate clause 5 omitted `Never hand-roll git mv to executed/.`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Cleaned line 24, expanded acronyms on first prose use, standardized citations to `path::Symbol` and `path::Class.method`, cited `nwua8b`'s path, and added `Never hand-roll git mv to executed/.` to gate clause 5 (recommendation strength: `strong`). |

### Step S6

- Checked: Round 1 made no additions or removals of `E-*`/`V-*` items (rows 5 -> 5) and no changes to `- Scope-Paths:` or `- Item-Dependencies:`. Re-ran `aw ipd coverage --no-commit e8e2tr --agent` after edits (passed, fingerprint `30b9e78e642b`), placed the `/plan-review` entry at the top of `## Workflow history`, and confirmed zero stale wording and zero new open questions or ambiguities. Ready to finalize (`Step S7`).

AW-REVIEW: DONE
