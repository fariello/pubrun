# Review findings: plan u658v4

- Subject-Id: u658v4
- Subject-Type: ipd
- Reviewed-At: 2026-11-29
- Reviewer: Antigravity
- Verdict: APPROVE WITH REVISIONS APPLIED

## Round 1

### Proofreading

#### Changes
| Location | Old text summary | New text summary | Reason |
|---|---|---|---|
| `## Cross-IPD validation` | Cited `reconcile.sidecar.load_reconciliation`, `report.crash_diag.diagnose_run`, `report.utils.hydrate_manifest_with_report`, and `bundle.export.export_bundle` without full repository paths | Cited `src/pubrun/reconcile/sidecar.py::load_reconciliation`, `src/pubrun/report/crash_diag.py::diagnose_run`, `src/pubrun/report/utils.py::hydrate_manifest_with_report`, and `src/pubrun/bundle/export.py::export_bundle` | Conforms to Section 11.1 code citation format (`path::Symbol`) |
| `## Goal`, `## Cross-IPD validation`, `## Scope check` | Described children as "disjoint" / "disjoint files" | Qualified as "disjoint source modules" (`src/`) and noted that `docs/manifest.md` is updated by both `gjtlc8` and `4bmoz0` in isolated worktrees | Accurate cross-plan scope description after child reviews added `docs/manifest.md` to both `gjtlc8` and `4bmoz0` |

#### Issues
| ID | Location | Ambiguity | Information needed | Recommended answer | Recommendation strength |
|---|---|---|---|---|---|

### Step R1

- Checked: `.aw/records/plans/pending/20261128-a1128-bugs-00-u658v4-fix-verified-correctness-bugs-across-pubrun-subsystems.ipd.md`, all 8 child IPDs (`t2hiym`, `ohej4n`, `gjtlc8`, `hm25wu`, `4bmoz0`, `jgjmr4`, `d4fpad`, `yr2aww`), all 39 declared `- Scope-Paths:` on disk, git commit `43ca5b7`, and the four cross-IPD symbols (`load_reconciliation`, `diagnose_run`, `hydrate_manifest_with_report`, `export_bundle`).
- Verified: git commit `43ca5b7` and all four cited symbols resolve in the repository. Found `src/pubrun/exec_wrapper/identity.py` in `u658v4`'s `- Scope-Paths:` with no child plan owning it after `4bmoz0` deferred `BUG-35b` to `mcm1er` (recorded as `PR-001` and fixed).

### Step R2

- Checked: `aw ipd lint --phase author --agent` (exit 0, clean), `aw ipd coverage u658v4` (`Orchestrator u658v4 is ready for review`), `E-01`..`E-08` and `V-01`..`V-08` bijection, `## Child IPDs, sequence, and dependencies` table, and `## Approval and execution gate`.
- Verified: All 8 child-tracking rows conform to `IPD-S407` and `IPD-S408`. Updated `## Approval and execution gate` to state conditional runner/executor finalize ownership and never-push rule explicitly (`PR-003`).

### Step R7

- Checked: All 8 child plans in Set `a1128-bugs` (`t2hiym`, `ohej4n`, `gjtlc8`, `hm25wu`, `4bmoz0`, `jgjmr4`, `d4fpad`, `yr2aww`) for `- Status:`, `- Readiness:`, `- Item-Dependencies:`, `- Scope-Paths:`, and `## Deferred / out of scope`.
- Verified: All 8 children are `Status: reviewed` and `Readiness: go-pending-approval`. Dependency graph (`hm25wu` -> `jgjmr4`, and all 7 -> `yr2aww`) matches `u658v4`'s Mermaid diagram, `E-*` dependencies, and child table. Reconciled `BUG-35b` deferral from `4bmoz0` to `mcm1er` (`PR-001`) and `docs/manifest.md` overlap between `gjtlc8` and `4bmoz0` (`PR-002`).

### Step S5

- Checked: `## Open questions` in `u658v4` (`None.`) and all findings (`PR-001`, `PR-002`, `PR-003`).
- Verified: All findings were fixed in place with Low Remediation Risk; no open questions remain.

### Findings

| ID | Severity | Scope | Area | Evidence | Finding | Remediation Risk | Decision | Resolution |
|----|----------|-------|------|----------|---------|------------------|----------|------------|
| PR-001 | MEDIUM | IN-SCOPE | R7 / R1 (Cross-plan consistency) | `.aw/records/plans/pending/20261128-a1128-bugs-00-u658v4-fix-verified-correctness-bugs-across-pubrun-subsystems.ipd.md:7`, `.aw/records/plans/pending/20261128-a1128-bugs-05-4bmoz0-fix-pubrun-exec-signal-forwarding-pipe-cleanup-and-spawn-bug.ipd.md:37` | Orchestrator still listed `src/pubrun/exec_wrapper/identity.py` in `- Scope-Paths:` and claimed `4bmoz0` fixes `BUG-35b` (Windows `PATHEXT` resolution), whereas `4bmoz0` removed `identity.py` and deferred `BUG-35b` to `mcm1er` (Set `a1128-compat`, E-02) during review. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Removed `src/pubrun/exec_wrapper/identity.py` from `- Scope-Paths:`, updated `Child IPDs` row 05 and `Completion criteria` bullet 5 to `BUG-31`..`BUG-35a`, and documented `BUG-35b` deferral to `mcm1er` in `## Deferred / out of scope (with reason)`. Recommendation strength: very strong. |
| PR-002 | LOW | IN-SCOPE | R7 / Check P (Cross-plan consistency) | `.aw/records/plans/pending/20261128-a1128-bugs-00-u658v4-fix-verified-correctness-bugs-across-pubrun-subsystems.ipd.md:26`, `.aw/records/plans/pending/20261128-a1128-bugs-03-gjtlc8-fix-redaction-subprocess-bytes-and-bundle-share-safety-bugs.ipd.md:7`, `.aw/records/plans/pending/20261128-a1128-bugs-05-4bmoz0-fix-pubrun-exec-signal-forwarding-pipe-cleanup-and-spawn-bug.ipd.md:7` | Orchestrator claimed "disjoint files" across all 8 children, but `docs/manifest.md` is in `- Scope-Paths:` of both `gjtlc8` and `4bmoz0`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Qualified `Goal`, `Cross-IPD validation`, and `Scope check` to "disjoint source modules" and noted that `docs/manifest.md` is updated by both `gjtlc8` and `4bmoz0` in isolated worktrees. Recommendation strength: strong. |
| PR-003 | LOW | IN-SCOPE | R2 / S7 (Execution contract) | `.aw/records/plans/pending/20261128-a1128-bugs-00-u658v4-fix-verified-correctness-bugs-across-pubrun-subsystems.ipd.md:182` | `## Approval and execution gate` instructed finalizing through `aw ipd finalize` as the primary clause without clearly separating managed-lane runner retirement from manual finalization, and omitted the never-push rule. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Updated `## Approval and execution gate` to state conditional runner/executor finalize ownership and the never-push rule explicitly. Recommendation strength: strong. |
| PR-004 | MEDIUM | IN-SCOPE | S5 (`check.ipd-uncarried-obligation`) | `.aw/records/plans/pending/20261128-a1128-bugs-00-u658v4-fix-verified-correctness-bugs-across-pubrun-subsystems.ipd.md:122` | Deferred items (`BUG-35b` and `BUG-53`) lacked explicit `- Carrier:` / `- Carrier-Declined:` lines required by `check.ipd-uncarried-obligation`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Added `- Carrier: mcm1er` to `BUG-35b` and `- Carrier-Declined:` to `BUG-53` (matching `yr2aww`). Recommendation strength: very strong. |

### Decisions

| ID | Question | Chosen | Alternatives considered | Basis | Reversible |
|---|---|---|---|---|---|
