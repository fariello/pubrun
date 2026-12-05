---
subject: 21kaq-bum88
subject_type: ipd
---
<!-- aw-managed: review metadata lives in .aw/records/meta/21kaq-bum88.jsonl; use aw show 21kaq-bum88; agents read .aw/AGENT_QUICKSTART.md -->
# Review findings: ipd 21kaq-bum88

## Round 1

### Step P

- Checked: the complete text of `.aw/records/plans/pending/20261128-a1128-compat-00-21kaq-bum88-compatibility-assessment-remediation-set.ipd.md` against `.aw/system/workflows/technical-writing/technical-writing.md` requirements 1 through 12 and the Section 11.1 citation forms. The plan was tracked and unchanged (`git status --short` empty at HEAD `a008569`), so no pre-review snapshot commit was needed. Preflight `aw ipd lint --phase author --agent` exited `0` (`outcome: clean`, `error: 0`, `warning: 0`, `info: 1` for `IPD-S408` before coverage was recorded); `aw ipd coverage --no-commit --host agy 21kaq-bum88` succeeded (`Orchestrator 21kaq-bum88 is ready for review.`, fingerprint `2d9bdda9f24d`). Writing defects found: Goal was a single 47-word sentence; acronyms `IPD`, `CLI`, `CI`, `PID`, `URI`, `PBS`, and `I/O` were unexpanded on first use; `wmic` was inaccurately called "removed"; the Mermaid diagram lacked an introductory caption, used `py310` shorthand, and omitted direct edges from `C1` and `C2` to `ORCH` (`PR-002`, `PR-005`).

### Proofreading

#### Changes
| Location | Old text summary | New text summary | Reason |
|---|---|---|---|
| `- Scope:`, `- Scope-Paths:` | `- Scope: whole project (pubrun)`; `- Scope-Paths:` listed 11 product/CI files, omitting 7 test files and 2 docs | `- Scope:` summarizes the three reviewed children and zero-edit role; `- Scope-Paths:` lists only this orchestrator file | Align with orchestrator zero-edit contract and avoid false `--scope-ack` noise (`PR-001`) |
| `## Goal` | One 47-word sentence; bare Mermaid `flowchart LR` with `py310` shorthand | Four direct sentences expanding `IPD`, `CLI`, `CI`; caption above diagram; expanded label and direct edges `C1 --> ORCH` and `C2 --> ORCH` | Technical Writing Standard Requirements 1, 2, 12 (`PR-005`) |
| `E-01..E-03`, `## Child IPDs`, `## Completion criteria`, `## Cross-IPD validation`, `## Scope check`, `## Required tests / validation`, `## Open questions` | Omitted reviewed child revisions (`_SCRUB_SKIP_KEYS`, `jsonschema`, confirm-only `QueryFullProcessImageNameW`, explicit `PATHEXT`, fake-honoring `WinDLL`, remote-URI exclusion, `docs/cli.md` and `docs/functional_spec.md` sync, default `mypy` in Cross-IPD validation, skip-honesty rule) and called `wmic` "removed" | Synchronized all orchestrator summaries with reviewed children `23pez-nug19`, `20sik-maj10`, and `69puy-fex94`; corrected `wmic` wording; expanded `PID`, `URI`, `I/O` | Reconcile Set roll-up with all three reviewed child plans (`PR-002`, `PR-005`) |
| `## Deferred / out of scope` | `COMPAT-10` deferred row had no carrier and left `PBS` unexpanded | Expanded `Portable Batch System (PBS)` and added `- Carrier-Declined:` sub-bullet | Satisfy `check.ipd-uncarried-obligation` and Requirement 1 (`PR-003`, `PR-005`) |
| `V-01..V-03`, `## Approval and execution gate` | `V-01..V-03` lacked `aw ipd lint --phase post-transition` and child E/V confirmation; gate had one paragraph without scope fence, honesty rule, or conditional manual `aw ipd finalize 21kaq-bum88` ownership | Strengthened `V-01..V-03` and replaced gate with the five-clause orchestrator execution contract | Satisfy `r2-executability.md` and `s7-finalize.md:31-46` (`PR-004`) |

#### Issues
| ID | Location | Ambiguity | Information needed | Recommended answer | Recommendation strength |
|---|---|---|---|---|---|

### Step R1

- Checked: every child plan, cited file, and claim referenced by `21kaq-bum88` against the repository:
  - Verified all three child IPD filenames in `## Child IPDs, sequence, and dependencies` match exact files in `.aw/records/plans/pending/`:
    - `20261128-a1128-compat-01-23pez-nug19-align-bundle-redaction-and-share-safety-with-manifest-schema.ipd.md` (`Status: reviewed`, `Readiness: go-pending-approval`, `Item-Dependencies: none`)
    - `20261128-a1128-compat-02-20sik-maj10-fix-windows-and-macos-capture-liveness-and-exec-resolution.ipd.md` (`Status: reviewed`, `Readiness: go-pending-approval`, `Item-Dependencies: none`)
    - `20261128-a1128-compat-03-69puy-fex94-fix-windows-path-key-casing-report-alias-parity-and-py310-my.ipd.md` (`Status: reviewed`, `Readiness: go-pending-approval`, `Item-Dependencies: executed:23pez-nug19, executed:20sik-maj10`)
  - Verified `src/pubrun/_bench/scripts/submit_bench_pbs.sh`: lines 4-7 confirm it is a site-adaptable starting point not validated against a live PBS cluster in CI, and line 46 confirms `-l "select=1:ncpus=4:mem=4gb"`. Confirmed no backlog item exists for `COMPAT-10`.
  - Contradicted / stale: `## Completion criteria` bullet 2 called `wmic` "removed", contradicting `20sik-maj10` review `PR-009` (`wmic` is disabled by default or absent on current Windows releases); orchestrator summaries omitted reviewed additions in `23pez-nug19`, `20sik-maj10`, and `69puy-fex94` (`PR-002`).

### Step R2

- Checked: E/V 1:1 bijection (`E-01..E-03` <-> `V-01..V-03`, `Highest E allocated: 03`); orchestrator row check (`IPD-S407`: all 3 rows follow `CONFIRM <id6> REACHED executed` with zero unowned work); orchestrator coverage (`IPD-S408`: preflight `aw ipd coverage --no-commit --host agy 21kaq-bum88` passed); `- Item-Dependencies: executed:23pez-nug19, executed:20sik-maj10, executed:69puy-fex94` accurately names all three children; fixed `- Scope-Paths:` (`PR-001`), added `- Carrier-Declined:` on `COMPAT-10` (`PR-003`), strengthened `V-01..V-03`, and added the five-clause orchestrator execution contract (`PR-004`).
- Reachability: every `V-*` demands file listings, status lines, `aw ipd lint --phase post-transition`, and recorded summary outputs, all reachable by construction.

### Step R7

- Checked: all three reviewed child plans in Set `a1128-compat` (`23pez-nug19`, `20sik-maj10`, `69puy-fex94`) side-by-side:
  - **Scope-Paths partition:** Computed the union of child `- Scope-Paths:` programmatically: 20 distinct files (`23pez-nug19`: 4, `20sik-maj10`: 6, `69puy-fex94`: 10) with `Overlaps: {}` (100% file-disjoint).
  - **Dependency graph:** `23pez-nug19` (`none`) and `20sik-maj10` (`none`) run in parallel; `69puy-fex94` depends on `executed:23pez-nug19, executed:20sik-maj10` and owns whole-Set validation; orchestrator `21kaq-bum88` depends on `executed:23pez-nug19, executed:20sik-maj10, executed:69puy-fex94`.
  - **Deliverable roll-up:** All nine findings (`COMPAT-01` through `COMPAT-09`), the `docs/cli.md` and `docs/functional_spec.md` synchronization in `69puy-fex94`, and the whole-Set `pytest` and four-way `mypy` validation roll up accurately into `21kaq-bum88` (`PR-002`).

### Step S5

- Checked: `## Open questions` contains `None.`. All five findings (`PR-001` through `PR-005`) had `Low` overall Remediation Risk and were fixed cleanly in place from repository evidence, leaving zero open or deferred findings and zero unresolved human decisions. The lane outcome JSON carries `"questions": []`.

### Findings

| ID | Severity | Scope | Area | Evidence | Finding | Remediation Risk | Decision | Resolution |
|---|---|---|---|---|---|---|---|---|
| PR-001 | MEDIUM | IN-SCOPE | `r2-executability.md` / `r7-cross-plan.md` | `.aw/records/plans/pending/20261128-a1128-compat-00-21kaq-bum88-compatibility-assessment-remediation-set.ipd.md:7,113` vs executed orchestrator `28joh-zor24:7` and child `- Scope-Paths:` | Orchestrator `- Scope-Paths:` listed 11 product/CI files, contradicting its zero-code-edit contract and omitting 7 child test files and 2 documentation files added during child reviews. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Set `- Scope-Paths:` to the orchestrator plan file itself and updated `- Scope:` to summarize the three children (recommendation strength: `very strong`). |
| PR-002 | MEDIUM | IN-SCOPE | `r7-cross-plan.md` / `r1-references.md` | `.aw/records/plans/pending/20261128-a1128-compat-00-21kaq-bum88-compatibility-assessment-remediation-set.ipd.md:59-72` vs reviewed children `23pez-nug19`, `20sik-maj10`, `69puy-fex94` | Orchestrator summaries lagged behind all three reviewed children (omitting `_SCRUB_SKIP_KEYS`, `jsonschema` checks, confirm-only `QueryFullProcessImageNameW`, explicit `PATHEXT` loop, fake-honoring `WinDLL`, remote-URI exclusion, `docs/cli.md`/`docs/functional_spec.md` sync, default `mypy` in Cross-IPD validation, and the Windows-only skip-honesty rule) and inaccurately called `wmic` "removed". | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Synchronized `E-01..E-03`, `## Child IPDs`, `## Completion criteria`, `## Cross-IPD validation`, `## Scope check`, and `## Required tests / validation` with all three reviewed children and corrected `wmic` wording (recommendation strength: `very strong`). |
| PR-003 | HIGH | UNDER-SCOPE | `s5-questions.md` / `check.ipd-uncarried-obligation` | `.aw/records/plans/pending/20261128-a1128-compat-00-21kaq-bum88-compatibility-assessment-remediation-set.ipd.md:76`; `src/pubrun/_bench/scripts/submit_bench_pbs.sh:4-7,46` | Deferred item `COMPAT-10` lacked a durable carrier (`- Carrier:` or `- Carrier-Declined:`), which fails `check.ipd-uncarried-obligation` at `review-finalize`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Added `- Carrier-Declined:` citing the script's site-adaptable starting-point header and absence of a live PBS/Torque cluster in CI (recommendation strength: `very strong`). |
| PR-004 | MEDIUM | UNDER-SCOPE | `r2-executability.md` / `s7-finalize.md` | `.aw/records/plans/pending/20261128-a1128-compat-00-21kaq-bum88-compatibility-assessment-remediation-set.ipd.md:95-113` vs `s7-finalize.md:31-46` | `V-01..V-03` lacked `aw ipd lint --phase post-transition` and child E/V confirmation, and `## Approval and execution gate` omitted open-questions clearance, `--scope-reason`/`--scope-ack` fence wording, manual validation honesty, path-scoped `aw commit` / never-push details, and conditional manual `aw ipd finalize 21kaq-bum88` ownership. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Strengthened `V-01..V-03` and replaced the gate with the five-clause orchestrator execution contract (recommendation strength: `strong`). |
| PR-005 | LOW | IN-SCOPE | `p-proofread.md` / `technical-writing.md` Reqs 1, 2, 12 | `.aw/records/plans/pending/20261128-a1128-compat-00-21kaq-bum88-compatibility-assessment-remediation-set.ipd.md:27-34,48,52,76` | Goal was one 47-word sentence; `IPD`, `CLI`, `CI`, `PID`, `URI`, `PBS`, and `I/O` were unexpanded on first use; the Mermaid diagram lacked a caption, used `py310` shorthand, and omitted direct edges from `C1` and `C2` to `ORCH`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Split Goal into concise sentences, expanded first-use acronyms, added a diagram caption, replaced shorthand, and added direct edges to `ORCH` (recommendation strength: `medium`). |

### Decisions

| ID | Question | Chosen | Alternatives considered | Basis | Reversible |
|---|---|---|---|---|---|
| D-1 | Review depth for `21kaq-bum88` | `orchestrator` (skip Step T) | Rate with Step T | `plan-review.md` step 3 and spec `k3yx72` Section 5.1 specify skipping check T for Order-00 orchestrators (`- Kind: orchestrator`). | yes |
| D-2 | Orchestrator `- Scope-Paths:` shape (`PR-001`) | Declare only the orchestrator plan file itself | List all 20 child files | Matches executed orchestrators `28joh-zor24` and `46zan-woh28`, aligns with the orchestrator's zero-code-edit contract, and avoids false `--scope-ack` noise on manual finalization. | yes |
| D-3 | Carrier for deferred `COMPAT-10` (`PR-003`) | `- Carrier-Declined:` | Create a new backlog item with `aw backlog new` | `src/pubrun/_bench/scripts/submit_bench_pbs.sh:4-7` explicitly documents itself as a site-adaptable starting point not validated against a live PBS/Torque cluster in CI, and no cluster exists in CI to verify Torque dialect changes safely. | yes |

### Step S6

- Checked: `- Scope-Paths:` changed during Round 1 (`PR-001`). Per `steps/s6-rereview.md` Rule 1, a second re-review pass (Round 2) is required to verify the revised orchestrator and re-verify `aw ipd coverage --no-commit --host agy 21kaq-bum88`.

AW-REVIEW: AGAIN

## Round 2

### Step P

- Checked: re-read the complete revised orchestrator `.aw/records/plans/pending/20261128-a1128-compat-00-21kaq-bum88-compatibility-assessment-remediation-set.ipd.md` against `.aw/system/workflows/technical-writing/technical-writing.md` requirements 1 through 12. Swept for stale wording (`removed`, `py310`, old 11-file list); expanded `file input/output (I/O)` in `## Required tests / validation`. Confirmed diagram labels, edges, and caption agree with the text.

### Step R1

- Checked: re-verified all three child plan filenames, statuses (`reviewed`), readiness (`go-pending-approval`), and `src/pubrun/_bench/scripts/submit_bench_pbs.sh`.

### Step R2

- Checked: verified E/V 1:1 bijection (`E-01..E-03` <-> `V-01..V-03`), `IPD-S407` row conformance, and `IPD-S408` coverage: re-ran `aw ipd coverage --no-commit --host agy 21kaq-bum88` on the revised plan, which exited `0` (`Orchestrator 21kaq-bum88 is ready for review.`, updated `- Coverage-Fingerprint:` to `ceb952e66246fa6f6cff2458b9609202e47f406e0d97e7d309bc976cfab0cd93`). Verified `aw ipd lint --phase review-finalize --agent` passes with `outcome: clean`.

### Step R7

- Checked: re-verified all 20 child files remain 100% file-disjoint (`Overlaps: {}`), dependency edges match across front matter, `E-01..E-03`, `## Child IPDs`, and the Mermaid diagram, and all deliverables and test commands match the reviewed children `23pez-nug19`, `20sik-maj10`, and `69puy-fex94`.

### Step S5

- Checked: `## Open questions` remains `None.`; zero new findings, zero unfixed or deferred findings, and zero human-decision questions exist after Round 1 revisions.

### Findings

| ID | Severity | Scope | Area | Evidence | Finding | Remediation Risk | Decision | Resolution |
|---|---|---|---|---|---|---|---|---|

### Step S6

- Checked: Round 2 made no edits to `E-*`/`V-*`, `- Scope-Paths:`, or `- Item-Dependencies:`, re-verified `aw ipd coverage` cleanly, and found zero new issues. Ready to finalize (`Step S7`).

AW-REVIEW: DONE


## Round 3

### Step P

- Checked: the complete text of `.aw/records/plans/pending/20261128-a1128-compat-00-21kaq-bum88-compatibility-assessment-remediation-set.ipd.md` against `.aw/system/workflows/technical-writing/technical-writing.md` requirements 1 through 12 and `steps/p-proofread.md`. Confirmed clear, concise sentences, first-use acronym expansions (`IPD`, `CLI`, `CI`, `PID`, `URI`, `PBS`, `I/O`), consistent terminology, and Mermaid `flowchart LR` agreement with the dependency prose. Zero wording or structural defects found.

### Proofreading

#### Changes
| Location | Old text summary | New text summary | Reason |
|---|---|---|---|

#### Issues
| ID | Location | Ambiguity | Information needed | Recommended answer | Recommendation strength |
|---|---|---|---|---|---|

### Step R1

- Checked: all three child plans in Set `a1128-compat` after their own Round 2 reviews (`23pez-nug19`, `20sik-maj10`, `69puy-fex94`), `src/pubrun/_bench/scripts/submit_bench_pbs.sh:1-60`, and `aw ipd set --help` (`aw ipd set approved a1128-compat --by-human`).
- Verified: every child filename, status (`reviewed`), readiness (`go-pending-approval`), dependency edge, deferred `COMPAT-10` claim (`submit_bench_pbs.sh:4-7,46`), and CLI approval command resolves accurately against the workspace.

### Step R2

- Checked: E/V 1:1 bijection (`E-01..E-03` <-> `V-01..V-03`, `Highest E allocated: 03`), `IPD-S407` orchestrator row conformance (`CONFIRM <id6> REACHED executed`), `IPD-S408` coverage (`aw ipd coverage 21kaq-bum88` exited `0`: `Orchestrator 21kaq-bum88 is ready for review.`), preflight `aw ipd lint --phase author --agent` (`outcome: clean`, `findings: 0`), `- Scope-Paths:` (orchestrator file only), `- Item-Dependencies: executed:23pez-nug19, executed:20sik-maj10, executed:69puy-fex94`, concrete reachable evidence in `V-01..V-03`, and the complete five-clause orchestrator execution contract in `## Approval and execution gate`.

### Step R7

- Checked: full Set `a1128-compat` consistency against the post-Round-2 reviewed children `23pez-nug19` (4 files, `none`), `20sik-maj10` (6 files, `none`), and `69puy-fex94` (10 files, `executed:23pez-nug19, executed:20sik-maj10`):
  - **Scope partition:** 20 files total across the three children, 100% file-disjoint.
  - **Deliverable roll-up:** All nine findings (`COMPAT-01` through `COMPAT-09`), `23pez-nug19` schema/redaction/share-safety/`jsonschema` checks, `20sik-maj10` Windows/macOS capture/liveness/`WinDLL`/`exec` seams, `69puy-fex94` Windows `normcase` path keys (including `file_io.py` swap-pop and completed-hash lookup), `pubrun report` alias parity plus `docs/cli.md` and `docs/functional_spec.md` sync, Python 3.10 `mypy` + CI step, and whole-Set `pytest tests/ -v -p randomly` plus four-way `mypy` validation roll up accurately with zero drift.
  - **Deferred carrier alignment:** `69puy-fex94` points `COMPAT-10` to `- Carrier: 21kaq-bum88`, and `21kaq-bum88` carries `- Carrier-Declined:` backed by `src/pubrun/_bench/scripts/submit_bench_pbs.sh:4-7,46`.

### Step S5

- Checked: `## Open questions` (`None.`), `## Deferred / out of scope (with reason)` (`COMPAT-10` with valid `- Carrier-Declined:`), and zero Round 3 findings. Zero open questions or human decisions remain.

### Decisions

| ID | Question | Chosen | Alternatives considered | Basis | Reversible |
|---|---|---|---|---|---|
| D-1 | Review tier for `21kaq-bum88` in Round 3 | `orchestrator` (skip Step T) | Rate with Step T | `plan-review.md` step 3 and spec `k3yx72` Section 5.1 skip Check T for Order-00 orchestrators (`- Kind: orchestrator`). | yes |

### Findings

| ID | Severity | Scope | Area | Evidence | Finding | Remediation Risk | Decision | Resolution |
|---|---|---|---|---|---|---|---|---|

### Step S6

- Checked: Round 3 required zero plan edits beyond S7 status, readiness, and history finalization; `E-*`/`V-*`, `- Scope-Paths:`, and `- Item-Dependencies:` are unchanged. Ready to finalize (`Step S7`).

AW-REVIEW: DONE
