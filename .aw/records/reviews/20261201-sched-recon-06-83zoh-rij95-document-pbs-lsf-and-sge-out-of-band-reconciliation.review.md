---
subject: 83zoh-rij95
subject_type: ipd
---
<!-- aw-managed: review metadata lives in .aw/records/meta/83zoh-rij95.jsonl; use aw show 83zoh-rij95; agents read .aw/AGENT_QUICKSTART.md -->
# Review findings: ipd 83zoh-rij95

## Round 1

### Step P

- Checked: `.aw/records/plans/pending/20261130-sched-recon-06-83zoh-rij95-document-pbs-lsf-and-sge-out-of-band-reconciliation.ipd.md` against `.aw/system/workflows/technical-writing/technical-writing.md` requirements 1 through 12 and `.aw/system/workflows/plan-review/steps/p-proofread.md`.
- Found: line 19 carried legacy `.agents/workflows/` fallback boilerplate; `CLI`, `UTC`, and `PID` were unexpanded on first prose use; line 47 used shorthand filenames (`lsf.py`, `sge.py`, `base.py::_ensure_builtin_adapters_registered`) and omitted `src/pubrun/reconcile/_scheduler_cli.py`; `## Project conventions` used bare line numbers (`docs/hpc.md line 224`, `README.md line 388`) instead of `path#Heading text` anchors; `## Deferred` omitted backlog `42pap-mup40`'s path and did not mention `docs/api.md`'s reserved-filename reference to `reconciliation.json`; and gate clause 5 did not explicitly forbid hand-rolled `git mv` to `executed/` (`PR-004`). The Mermaid fan-out diagram accurately reflects the seven target files.

### Proofreading

#### Changes
| Location | Old text summary | New text summary | Reason |
|---|---|---|---|
| Line 19 (now line 21) | Included legacy `.agents/workflows/` fallback parenthetical | Clean technical-writing standard pointer | Remove unnecessary boilerplate (`PR-004`) |
| `## Goal`, `E-01`, `E-02`, `## Project conventions`, `## Deferred`, `## Scope check` | Unexpanded `CLI`, `UTC`, `PID`; shorthand file paths and bare line numbers (`docs/hpc.md line 224`, `README.md line 388`); omitted `_scheduler_cli.py`, `42pap-mup40` path, and `docs/api.md`'s reserved-filename mention | Expanded acronyms on first prose use; standardized `path#Heading text` and full `src/pubrun/reconcile/...` paths; added `42pap-mup40` path and `docs/api.md` clarification | `p-proofread.md` Section 11.1 and technical writing Reqs 1 and 11 (`PR-004`) |
| `E-02` (`docs/functional_spec.md`) | Stated that `"estimated LSF times"` leave a run unresolved | Corrected to state that not-found IDs, unknown states, rescheduled SGE tasks, ambiguous/duplicate records, and unparseable output leave a run unresolved, while estimated LSF timestamps (` L`, ` E`, ` X`) are discarded rather than treated as recorded end times | Aligns with hardened `11daj-ruv23` E-02 step 6 and `50raf-gim29` E-02 (`parse_scheduler_timestamp_utc` returns `None` for estimated times) (`PR-003`) |
| `E-03` (`README.md`), `## Project conventions`, `## Proposed changes`, `V-03` | Updated `README.md:388` and `README.md:435` but missed `README.md:378` (`"for unfinalized local or Slurm runs"`) | Added updating `README.md:378` to `"for unfinalized local, Slurm, PBS, LSF, or SGE runs"` across `E-03`, `## Project conventions`, `## Proposed changes`, and `V-03` | Prevents `README.md` from contradicting itself ten lines above the updated example (`PR-001`) |
| `## Required tests / validation`, `V-01`, `V-02`, `V-03` | Test 3 (`grep -n` for lowercase `"pbs"`, `pbs.*11`, or `qstat`) failed case-sensitively on `README.md` (which has uppercase `PBS` only); Test 2 checked only `docs/hpc.md`; Test 4 used GNU-only `grep -P` manually compared with `git diff -U0`; `V-01` omitted `_scheduler_cli.py`; `V-02` omitted `PYTHONPATH=src`, `import pubrun.noauto`, and `--help` parity check | Made Test 3 case-insensitive (`grep -n -i -E` matching `\bpbs\b` or `qstat`); widened Test 2 to all stale Slurm-only reconciliation phrases across `docs/hpc.md`, `docs/cli.md`, and `README.md`; replaced Test 4 with cross-platform `python3 -c` changed-lines dash check; added `_scheduler_cli.py` to `V-01`; added `PYTHONPATH=src`, `import pubrun.noauto`, and `pubrun status --help` parity to `V-02` | Fixes broken Test 3 on `README.md`, eliminates worktree import drift and stray `runs/` dirs, and makes all checks portable and complete (`PR-002`) |
| `## Approval and execution gate` (clause 5) | Did not explicitly forbid hand-rolled `git mv` | Added explicit `Never hand-roll git mv to executed/.` | Plan Review S7 execution contract (`PR-004`) |

#### Issues
| ID | Location | Ambiguity | Information needed | Recommended answer | Recommendation strength |
|---|---|---|---|---|---|

### Step T

- Checked: `.aw/records/plans/pending/20261130-sched-recon-06-83zoh-rij95-document-pbs-lsf-and-sge-out-of-band-reconciliation.ipd.md` front matter, `E-01`..`E-03`, `- Scope-Paths:` (7 paths), Set `sched-recon` orchestrator `44zaz-qah31`, dependency `21kat-goj83`, and upstream siblings `50raf-gim29`, `80jiv-nit88`, `11daj-ruv23`, and `91foh-kuc83`.
1. No. Updates user documentation and `CHANGELOG.md` only; changes no code, test, schema, API, or CLI behavior.
2. No. Touches no code guarding private data, commits, worktree isolation, merges to main, or the sandbox.
3. No. Contains 3 E-items across 3 task groups and 7 `- Scope-Paths:` (`Size assessment: standard`).
4. Yes. `- Scope-Paths:` lists all seven modified files (`docs/hpc.md`, `docs/cli.md`, `docs/functional_spec.md`, `docs/architecture.md`, `docs/manifest.md`, `README.md`, `CHANGELOG.md`).
5. Yes (bounded). Inaccurate documentation of cluster prerequisites, fail-safe behavior, or the `medium` confidence cap could mislead HPC users into expecting `pubrun clean` to bypass remote locks; all edits are local and reversible.

AW-TIER: standard

### Step R1

- Checked: `docs/hpc.md` (`Out-of-band reconciliation`, lines 222-240), `docs/cli.md` (`status: Run Monitoring`, lines 1065-1102), `docs/functional_spec.md` (`Out-of-Band Reconciliation (--reconcile)`, lines 588-596), `docs/architecture.md` (`21. System Components`, line 344), `docs/manifest.md` (`Reconciliation Sidecar (reconciliation.json)`, lines 763-785), `README.md` (`pubrun status` and monitoring sections, lines 377-436, 551), `docs/api.md` (lines 325-342), `CHANGELOG.md` (`## [Unreleased]` / `### Added`, lines 9-18), Set `sched-recon` orchestrator `44zaz-qah31`, hardened upstream plans `50raf-gim29`, `80jiv-nit88`, `11daj-ruv23`, `91foh-kuc83`, `21kat-goj83`, research `42xuh-buf98`, and backlog items `98sih-jub70` and `42pap-mup40`. Also ran `grep -rln -i "reconcil" docs README.md`.
- Found: `README.md:378` says `"for unfinalized local or Slurm runs"` and was missed by `E-03` (`PR-001`); `E-02` (`docs/functional_spec.md`) inaccurately stated that `"estimated LSF times"` leave a run unresolved, contradicting `11daj-ruv23` E-02 step 6 and `50raf-gim29` E-02 (`PR-003`); Required test 3's case-sensitive grep failed to match `README.md`'s uppercase `PBS`, and `V-01`/`V-02` omitted `_scheduler_cli.py`, `PYTHONPATH=src`, and `import pubrun.noauto` (`PR-002`); `docs/api.md` mentions `reconciliation.json` only as a reserved filename for `pubrun.report()` and `pubrun.artifact()` (`PR-004`).

### Step R2

- Checked: `aw ipd lint --phase author --agent` (clean, exit 0, 0 findings), 1:1 E/V bijection (`E-01`..`E-03` <-> `V-01`..`V-03`, `Highest E allocated: 03`), `- Scope-Paths:` (7 paths), `- Item-Dependencies: executed:21kat-goj83`, evidence feasibility (Test 3 regex against `README.md`, Test 4 portability, `V-02` worktree/auto-start isolation), runtime-demonstration reachability (all V-items verify diffs, greps, registry output, `--help`, and pytest output, reachable by construction), and S7 execution contract.
- Found: Test 3 regex would fail on `README.md`, Test 2 checked only `docs/hpc.md`, Test 4 used non-portable GNU `grep -P`, `V-01` omitted `_scheduler_cli.py`, `V-02` lacked `PYTHONPATH=src` / `import pubrun.noauto` / `--help` parity (`PR-002`), and gate clause 5 omitted `Never hand-roll git mv to executed/.` (`PR-004`). All fixed in place.

### Step R3

- Checked: security, privacy, and documentation safety across `E-01`..`E-03` (full form): edits only documentation and `CHANGELOG.md`, accurately documents the privacy evidence allowlist (no user, host, job name, or environment fields), the 300-second job-ID reuse guard, and the `medium` confidence cap preventing remote-lock deletion bypass in `pubrun clean` and the TUI.
- Verified: no secrets, unsafe commands, or misleading safety guarantees.

### Step R4

- Checked: Engineering Rubric (A correctness/data integrity, C architecture/operability, D anti-regression/domain invariants, E testing/verification, F KISS/UX, right-sizing/conceptual density, and spec/documentation sync) plus cross-plan consistency across the entire Set `sched-recon` (`44zaz-qah31`, `50raf-gim29`, `80jiv-nit88`, `11daj-ruv23`, `91foh-kuc83`, `21kat-goj83`).
- Verified: all 3 E-items across 7 files are cohesive and right-sized (`IPD-Z603`); every documented adapter name, priority (`slurm` 10, `pbs` 11, `lsf` 12, `sge` 13, `local` 20), command, 200 limit, environment variable, reason mapping, unresolved condition, and `medium` confidence rule matches the hardened upstream code plans; `## Spec / documentation sync` is accurate.

### Step S5

- Checked: `## Open questions` (`None.`), `## Deferred / out of scope (with reason)` (carries valid `- Carrier: 42pap-mup40` and `- Carrier-Declined:`), and findings `PR-001`..`PR-004` (all Low Remediation Risk and fixed in place). Zero blocking open questions or human decisions remain.

### Findings

| ID | Severity | Scope | Area | Evidence | Finding | Remediation Risk | Decision | Resolution |
|---|---|---|---|---|---|---|---|---|
| PR-001 | MEDIUM | UNDER-SCOPE | `r1-references.md` / `r4-engineering.md` Spec/Doc Sync | `.aw/records/plans/pending/20261130-sched-recon-06-83zoh-rij95-document-pbs-lsf-and-sge-out-of-band-reconciliation.ipd.md:81-86` (`E-03`) vs `README.md:378` | `E-03` updated `README.md:388` (example comment) and `README.md:435` (summary paragraph) but missed `README.md:378` (`"for unfinalized local or Slurm runs"`), which would leave `README.md` contradicting itself ten lines above the updated example. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Added updating `README.md:378` to `"for unfinalized local, Slurm, PBS, LSF, or SGE runs"` in `E-03`, `## Project conventions`, `## Proposed changes`, and `V-03`, and added `"unfinalized local or slurm"` to Required test 2 (recommendation strength: `very strong`). |
| PR-002 | MEDIUM | IN-SCOPE | `r2-executability.md` evidence feasibility / `r4-engineering.md` E Testing | `.aw/records/plans/pending/20261130-sched-recon-06-83zoh-rij95-document-pbs-lsf-and-sge-out-of-band-reconciliation.ipd.md:126-129,144,149,154` vs `src/pubrun/__init__.py:537-562`, `50raf-gim29` (`_scheduler_cli.py`) | Five validation defects: (1) Test 3 (`grep -n` matching lowercase `"pbs"`, `pbs.*11`, or `qstat`) is case-sensitive and would fail on `README.md`, which only contains uppercase `PBS`; (2) Test 2 checked only `docs/hpc.md` instead of all stale Slurm-only phrases across `docs/hpc.md`, `docs/cli.md`, and `README.md`; (3) Test 4 used GNU-only `grep -P` requiring manual diff comparison; (4) `V-01` omitted `src/pubrun/reconcile/_scheduler_cli.py`, where `SCHED_MAX_BATCH_SIZE` and `START_SKEW_SECONDS` live; (5) `V-02` omitted `PYTHONPATH=src` and `import pubrun.noauto` (risking main-checkout import and stray `runs/` auto-start) and did not check `pubrun status --help` parity with `docs/cli.md`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Made Test 3 case-insensitive (`grep -n -i -E` matching `\bpbs\b` or `qstat`); widened Test 2 across `docs/hpc.md`, `docs/cli.md`, and `README.md`; replaced Test 4 with a cross-platform `python3 -c` changed-lines em/en-dash check (`NO_EM_EN_DASHES`); added `src/pubrun/reconcile/_scheduler_cli.py` to `V-01`; and updated `V-02` to use `PYTHONPATH=src` + `import pubrun.noauto` plus `PYTHONPATH=src python3 -m pubrun status --help` parity (recommendation strength: `very strong`). |
| PR-003 | MEDIUM | IN-SCOPE | `r1-references.md` / Cross-Plan Consistency | `.aw/records/plans/pending/20261130-sched-recon-06-83zoh-rij95-document-pbs-lsf-and-sge-out-of-band-reconciliation.ipd.md:72` (`E-02`) vs `11daj-ruv23` E-02 step 6 (`105`), `11daj-ruv23` E-03 (`126`), `50raf-gim29` E-02 (`94,103`) | `E-02` (`docs/functional_spec.md`) stated that `"estimated LSF times"` leave a run unresolved. In `50raf-gim29` and `11daj-ruv23`, estimated LSF timestamps ending in ` L`, ` E`, or ` X` return `None` from `parse_scheduler_timestamp_utc` (discarded as `ended_at_utc=None`, treated as unknown by `start_time_matches`) rather than forcing the run to stay unresolved. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Updated `E-02` (`docs/functional_spec.md`) to state that not-found IDs, unknown states, rescheduled SGE tasks, ambiguous or duplicate records, and unparseable output leave a run unresolved, while estimated LSF timestamps ending in ` L`, ` E`, or ` X` are discarded rather than treated as recorded end times (recommendation strength: `very strong`). |
| PR-004 | LOW | IN-SCOPE | `p-proofread.md` / `technical-writing.md` Reqs 1, 11 / `s7-finalize.md` | `.aw/records/plans/pending/20261130-sched-recon-06-83zoh-rij95-document-pbs-lsf-and-sge-out-of-band-reconciliation.ipd.md:19,28,47,53,68,90-96,114-122,168` vs `docs/api.md:327,340` | Line 19 carried legacy `.agents/workflows/` fallback boilerplate; `CLI`, `UTC`, and `PID` were unexpanded on first prose use; line 47 used shorthand filenames and omitted `_scheduler_cli.py`; `## Project conventions` used bare line numbers instead of `path#Heading text`; `## Deferred` omitted `42pap-mup40`'s path and did not note `docs/api.md`'s reserved-filename mention of `reconciliation.json`; gate clause 5 omitted `Never hand-roll git mv to executed/.`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Cleaned line 19, expanded acronyms on first prose use, standardized full paths and `path#Heading text` anchors, added `42pap-mup40`'s path and `docs/api.md` clarification, and added `Never hand-roll git mv to executed/.` to gate clause 5 (recommendation strength: `strong`). |

### Step S6

- Checked: Round 1 made no additions or removals of `E-*`/`V-*` items and no changes to `- Scope-Paths:` or `- Item-Dependencies:`. Re-read the complete revised plan (lines 1-174) and reconciled `## Proposed changes` item 3 with `E-03`'s `README.md:378` edit; confirmed zero stale wording (no `"estimated LSF times ... leave a run unresolved"`, no broken case-sensitive Test 3, no legacy `.agents/workflows/` parenthetical) and zero new open questions or ambiguities. Ready to finalize (`Step S7`).

AW-REVIEW: DONE
