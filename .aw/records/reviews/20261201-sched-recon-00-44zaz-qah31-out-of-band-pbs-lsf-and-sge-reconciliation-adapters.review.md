---
subject: 44zaz-qah31
subject_type: ipd
---
<!-- aw-managed: review metadata lives in .aw/records/meta/44zaz-qah31.jsonl; use aw show 44zaz-qah31; agents read .aw/AGENT_QUICKSTART.md -->
# Review findings: ipd 44zaz-qah31

## Round 1

### Step P

- Checked: `.aw/records/plans/pending/20261130-sched-recon-00-44zaz-qah31-out-of-band-pbs-lsf-and-sge-reconciliation-adapters.ipd.md` against `.aw/system/workflows/technical-writing/technical-writing.md` requirements 1 through 12 and `.aw/system/workflows/plan-review/steps/p-proofread.md`.
- Found: line 22 carried legacy `.agents/workflows/` fallback boilerplate; Mermaid node `C5` used unexpanded `CLI` where the prose uses `command-line` (Reqs 1 and 12(e)); `## Cross-IPD validation` cited `AGENTS.md` without its heading anchor (`AGENTS.md#Matrix-validation discipline`); `## Deferred / out of scope (with reason)` omitted file paths for backlog items `98sih-jub70` and `42pap-mup40` and cited bare `(68wih-fot15)` without a descriptive name or path; and gate clause 5 gave bare `aw ipd finalize 44zaz-qah31` (preview only) without `--actor`, `--message`, `--apply`, or an explicit prohibition on hand-rolled `git mv` to `executed/` (`PR-002`). The Mermaid dependency flowchart accurately matches the six-child DAG and orchestrator retirement flow.

### Proofreading

#### Changes
| Location | Old text summary | New text summary | Reason |
|---|---|---|---|
| Line 22, Mermaid node `C5`, `## Cross-IPD validation`, `## Deferred / out of scope`, gate clause 5 | Legacy `.agents/workflows/` parenthetical; unexpanded `CLI` in Mermaid node `C5`; `AGENTS.md` without heading anchor; unlinked `98sih-jub70`/`42pap-mup40` paths and bare `(68wih-fot15)`; gate clause 5 gave bare `aw ipd finalize 44zaz-qah31` without `--actor`/`--message`/`--apply` or hand-rolled `git mv` ban | Clean technical-writing standard pointer; `command-line tests` in Mermaid node `C5`; `AGENTS.md#Matrix-validation discipline`; explicit paths for `98sih-jub70`, `42pap-mup40`, and `executed plan 68wih-fot15`; full `aw ipd finalize 44zaz-qah31 --actor '<actor>' --message '<summary>' --apply` plus `Never hand-roll git mv to executed/.` | `p-proofread.md` Section 11.1, technical writing Reqs 1, 11, 12(e), `aw ipd finalize --help`, and S7 execution contract (`PR-002`) |
| `## Child IPDs` (Order 05), `## Cross-IPD validation`, `## Required tests / validation`, `OQ-01` | Described child type checks as `"three-platform mypy"` only (omitting `mypy --python-version 3.10`), omitted `50raf-gim29`'s `tests/test_report_subpackage_integrity.py` check and `83zoh-rij95`'s `--help` parity / `NO_EM_EN_DASHES` checks, and summarized `11daj-ruv23` `OQ-01` without `EXIT_CODE` `128 + signal` | Updated to `"Python 3.10 plus three-platform mypy"`, added `50raf-gim29`'s `tests/test_report_subpackage_integrity.py` check and `83zoh-rij95`'s registry-order, `--help` parity, and `NO_EM_EN_DASHES` checks, and added `and EXIT_CODE 128 + signal` to `OQ-01` | Aligns orchestrator summaries, cross-IPD checks, and deferred-question rollup with all six hardened children (`PR-001`) |

#### Issues
| ID | Location | Ambiguity | Information needed | Recommended answer | Recommendation strength |
|---|---|---|---|---|---|

### Step R1

- Checked: `.aw/records/plans/pending/20261130-sched-recon-00-44zaz-qah31-out-of-band-pbs-lsf-and-sge-reconciliation-adapters.ipd.md`, all six hardened child plans in Set `sched-recon` (`50raf-gim29`, `80jiv-nit88`, `11daj-ruv23`, `91foh-kuc83`, `21kat-goj83`, `83zoh-rij95`), child review records (`21kat-goj83`, `83zoh-rij95`), backlog items `98sih-jub70` (`.aw/records/backlog/graduated/20261129-a1128-usecase-01-98sih-jub70-pbs-lsf-sge-reconcile-adapters.backlog.md`) and `42pap-mup40` (`.aw/records/backlog/blocked/20261130-sched-recon-01-42pap-mup40-validate-pbs-lsf-and-sge-reconciliation-adapters-o.backlog.md`), research `42xuh-buf98` (`.aw/records/research/20261130-sched-recon-01-42xuh-buf98-pbs-lsf-sge-accounting-cli-formats.claude-opus.findings.md`), executed plan `68wih-fot15` (`.aw/records/plans/executed/20261128-a1128-usecase-02-68wih-fot15-add-exec-preflight-sample-hash-and-pbs-lsf-sge-scheduler-cap.ipd.md`), `src/pubrun/reconcile/slurm.py`, `src/pubrun/status.py::_remote_lock_reconciled` (line 3129), `schemas/reconciliation.schema.json`, `src/pubrun/report/crash_diag.py::_eval_reconciliation_candidate` (line 1660), `src/pubrun/reconcile/engine.py::_extract_legacy_slurm_env` (line 184), `src/pubrun/reconcile/base.py::_ensure_builtin_adapters_registered` (line 201), `src/pubrun/reconcile/__init__.py`, `src/pubrun/__main__.py`, `tests/test_reconcile_cli.py`, `tests/test_reconciliation_downstream_use_cases.py`, `tests/test_report_subpackage_integrity.py`, all seven target documentation files (`docs/hpc.md`, `docs/cli.md`, `docs/functional_spec.md`, `docs/architecture.md`, `docs/manifest.md`, `README.md`, `CHANGELOG.md`), and `AGENTS.md#Matrix-validation discipline`.
- Verified: every cited existing file path, symbol, schema rule, child filename, backlog carrier, and research reference resolves accurately. Found validation-summary and `OQ-01` drift against the six hardened child plans (`PR-001`) and minor proofreading, citation, and gate-command polish (`PR-002`).

### Step R2

- Checked: `aw ipd lint --phase author --agent` (clean, exit 0, 0 findings), `E-01`..`E-06` <-> `V-01`..`V-06` bijection (`Highest E allocated: 06`), typed child-tracking row conformance (`IPD-S407`: all six `CONFIRM <id6> REACHED executed` rows intact, rows 6 -> 6), exact child filenames in `## Child IPDs` and `V-01`..`V-06`, exact 19-path `- Scope-Paths:` union across all six children (zero missing, zero extra, zero overlap between children), five-point orchestrator execution contract, and orchestrator coverage (`IPD-S408`). Check T skipped per spec `k3yx72` Section 5.1 (Order-00 orchestrator).
- Coverage check (`IPD-S408`):
  - Pre-pass: `aw ipd coverage 44zaz-qah31` exited `0` (`Orchestrator 44zaz-qah31 is ready for review.`, fingerprint `59cef1c02100`).
  - Attempt 1 (after Round 1 edits): `aw ipd coverage --no-commit 44zaz-qah31` exited `0` (`Orchestrator 44zaz-qah31 is ready for review.`, fingerprint `33a72c91a928`, `- Coverage: pass`). Rows: 6 -> 6.

### Step R7

- Checked: Set-wide consistency across `44zaz-qah31` and all six children (`50raf-gim29` Order 1, `80jiv-nit88` Order 2, `11daj-ruv23` Order 3, `91foh-kuc83` Order 4, `21kat-goj83` Order 5, `83zoh-rij95` Order 6; all `- Status: reviewed`, `- Readiness: go-pending-approval`, `- From-Backlog: 98sih-jub70`, `- Priority: low`, `- Work-Kind: feature`). Verified exact 19-path `- Scope-Paths:` union with zero overlap among the six children, acyclic dependency DAG (`50raf-gim29` -> `{80jiv-nit88, 11daj-ruv23, 91foh-kuc83}` -> `21kat-goj83` -> `83zoh-rij95`) matching `## Child IPDs`, `E-01`..`E-06`, and the Mermaid flowchart, consistent adapter names/priorities (`slurm` 10, `pbs` 11, `lsf` 12, `sge` 13, `local` 20), consistent shared helper contract (`src/pubrun/reconcile/_scheduler_cli.py`), consistent `medium` confidence cap across adapters, CLI tests, and docs, consistent `42pap-mup40` carrier for live-cluster validation and `bhist`/`bacct`, and complete ownership of every completion criterion and cross-IPD check. Fixed `PR-001` and `PR-002` in place.

### Step S5

- Checked: `## Open questions` (`OQ-01`: `- Blocking: no`, `- Status: deferred`, `- Owner: maintainer`, `- Carrier: 42pap-mup40`, matching the deferred non-blocking open questions in `80jiv-nit88`, `11daj-ruv23`, and `91foh-kuc83`; `50raf-gim29`, `21kat-goj83`, and `83zoh-rij95` have none), `## Deferred / out of scope (with reason)` (all five entries carry valid `- Carrier: 42pap-mup40` or `- Carrier-Declined:` declarations), and findings `PR-001`..`PR-002` (both Low Remediation Risk and fixed in place). Zero blocking open questions or human decisions remain.

### Findings

| ID | Severity | Scope | Area | Evidence | Finding | Remediation Risk | Decision | Resolution |
|---|---|---|---|---|---|---|---|---|
| PR-001 | MEDIUM | IN-SCOPE | `r7-cross-plan.md` / `r1-references.md` Child alignment | `.aw/records/plans/pending/20261130-sched-recon-00-44zaz-qah31-out-of-band-pbs-lsf-and-sge-reconciliation-adapters.ipd.md:112,127-129,152,161` vs hardened `50raf-gim29:167-169`, `80jiv-nit88:174-175`, `11daj-ruv23:176-177,185`, `91foh-kuc83:183-184`, `21kat-goj83:124-126`, `83zoh-rij95:132-135,155-160` | Four orchestrator summaries drifted from the six hardened children: (1) `## Child IPDs` (Order 05), `## Cross-IPD validation`, and `## Required tests / validation` described child type checks as `"three-platform mypy"` only, omitting `mypy --python-version 3.10` (required by all five code children and CI `typecheck`); (2) `## Required tests / validation` omitted `50raf-gim29`'s `tests/test_report_subpackage_integrity.py` check and `83zoh-rij95`'s registry-order, `--help` parity, and em/en-dash (`NO_EM_EN_DASHES`) checks; (3) `## Cross-IPD validation` omitted `83zoh-rij95`'s `--help` parity (`V-02`) and em/en-dash check (`V-03`); and (4) `OQ-01` summarized `11daj-ruv23`'s deferred open question as `"the LSF array record shape"` only, omitting its second half (`EXIT_CODE` `128 + signal`). | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Updated `## Child IPDs`, `## Cross-IPD validation`, `## Required tests / validation`, and `OQ-01` to match all six hardened children (`Python 3.10 plus three-platform mypy`, `50raf-gim29` subpackage-integrity check, `83zoh-rij95` `--help` parity and `NO_EM_EN_DASHES` checks, and `EXIT_CODE` `128 + signal`) (recommendation strength: `very strong`). |
| PR-002 | LOW | IN-SCOPE | `p-proofread.md` / `technical-writing.md` Reqs 1, 11, 12(e) / `s7-finalize.md` | `.aw/records/plans/pending/20261130-sched-recon-00-44zaz-qah31-out-of-band-pbs-lsf-and-sge-reconciliation-adapters.ipd.md:22,55,130,134-140,208` vs `aw ipd finalize --help` | Line 22 carried legacy `.agents/workflows/` fallback boilerplate; Mermaid node `C5` used unexpanded `CLI` instead of prose term `command-line`; line 130 cited `AGENTS.md` without its heading anchor (`AGENTS.md#Matrix-validation discipline`); `## Deferred` omitted paths for backlog items `98sih-jub70` and `42pap-mup40` and cited bare `(68wih-fot15)` without a descriptive name or path; and gate clause 5 gave bare `aw ipd finalize 44zaz-qah31` (preview only, missing `--actor`, `--message`, `--apply`) and omitted an explicit prohibition on hand-rolled `git mv` to `executed/`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Cleaned line 22, aligned Mermaid node `C5` to `command-line tests`, added `AGENTS.md#Matrix-validation discipline`, added paths and descriptive names for `98sih-jub70`, `42pap-mup40`, and `executed plan 68wih-fot15`, and updated gate clause 5 with `--actor`/`--message`/`--apply` and `Never hand-roll git mv to executed/.` (recommendation strength: `strong`). |

### Step S6

- Checked: Round 1 made no additions or removals of `E-*`/`V-*` items (rows 6 -> 6) and no changes to `- Scope-Paths:` or `- Item-Dependencies:`. Re-ran `aw ipd coverage --no-commit 44zaz-qah31` after edits (passed, fingerprint `33a72c91a928`), placed the `/plan-review` entry at the top of `## Workflow history`, and confirmed zero stale wording and zero new open questions or ambiguities. Ready to finalize (`Step S7`).

AW-REVIEW: DONE
