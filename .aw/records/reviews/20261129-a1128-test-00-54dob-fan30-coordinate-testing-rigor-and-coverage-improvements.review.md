---
subject: 54dob-fan30
subject_type: ipd
---
<!-- aw-managed: review metadata lives in .aw/records/meta/54dob-fan30.jsonl; use aw show 54dob-fan30; agents read .aw/AGENT_QUICKSTART.md -->
# Review findings: ipd 54dob-fan30

## Round 1

### Proofreading

#### Changes
| Location | Old text summary | New text summary | Reason |
|---|---|---|---|
| `## Approval and execution gate` | Stated "the runner or maintainer retires this orchestrator to `.aw/records/plans/executed/` per `ipd-lifecycle`" without conditional managed-lane vs. manual `aw ipd finalize` ownership or never-push rule | Stated conditional managed-lane runner retirement vs. manual `aw ipd finalize` and added never-push rule | Satisfies plan-review R2 / S7 execution contract |

#### Issues
| ID | Location | Ambiguity | Information needed | Recommended answer | Recommendation strength |
|---|---|---|---|---|---|

### Step R1

- Checked: `.aw/records/plans/pending/20261128-a1128-test-00-54dob-fan30-coordinate-testing-rigor-and-coverage-improvements.ipd.md`, git commit `6da3dff`, and all 4 child IPDs (`31suh-car30`, `75coc-tow30`, `85kem-dut16`, `62xim-yax54`).
- Verified: `6da3dff` and all 4 child filenames, IDs, and dependencies resolve cleanly.

### Step R2

- Checked: `aw ipd lint --phase author --agent` (exit 0, clean), `aw ipd coverage 54dob-fan30` (`Orchestrator 54dob-fan30 is ready for review`), `E-01`..`E-04` and `V-01`..`V-04` bijection, `## Child IPDs, sequence, and dependencies` table, and `## Approval and execution gate`.
- Verified: All 4 child-tracking rows conform to `IPD-S407` and `IPD-S408`. Updated `## Approval and execution gate` (`PR-002`).

### Step R7

- Checked: All 4 child plans in Set `a1128-test` (`31suh-car30`, `75coc-tow30`, `85kem-dut16`, `62xim-yax54`) for `- Status:`, `- Readiness:`, and `- Item-Dependencies:`.
- Verified: All 4 children are `Status: reviewed` and `Readiness: go-pending-approval`. Dependency graph (`75coc-tow30` -> `85kem-dut16`, and all 3 -> `62xim-yax54`) matches `54dob-fan30`'s Mermaid diagram, `E-*` dependencies, and child table.

### Step S5

- Checked: `## Open questions` (`None.`) and `## Deferred / out of scope (with reason)` (`TEST-10`).
- Verified: Added `- Carrier-Declined:` to `TEST-10` (`PR-001`) so `check.ipd-uncarried-obligation` passes cleanly. No open questions remain.

### Findings

| ID | Severity | Scope | Area | Evidence | Finding | Remediation Risk | Decision | Resolution |
|----|----------|-------|------|----------|---------|------------------|----------|------------|
| PR-001 | MEDIUM | IN-SCOPE | S5 (`check.ipd-uncarried-obligation`) | `.aw/records/plans/pending/20261128-a1128-test-00-54dob-fan30-coordinate-testing-rigor-and-coverage-improvements.ipd.md:83` | Deferred item `TEST-10` lacked an explicit `- Carrier-Declined:` line required by `check.ipd-uncarried-obligation`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Added `- Carrier-Declined:` to `TEST-10` citing the Medium-High Complexity/Functionality Remediation Risk and `decisions.md`. Recommendation strength: very strong. |
| PR-002 | LOW | IN-SCOPE | R2 / S7 (Execution contract) | `.aw/records/plans/pending/20261128-a1128-test-00-54dob-fan30-coordinate-testing-rigor-and-coverage-improvements.ipd.md:127` | `## Approval and execution gate` did not explicitly separate managed-lane runner retirement from manual `aw ipd finalize`, and omitted the never-push rule. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Updated `## Approval and execution gate` with conditional managed-lane runner retirement vs. manual `aw ipd finalize` and the never-push rule. Recommendation strength: strong. |

### Decisions

| ID | Question | Chosen | Alternatives considered | Basis | Reversible |
|---|---|---|---|---|---|


## Round 2

### Step P

- Checked: `.aw/records/plans/pending/20261128-a1128-test-00-54dob-fan30-coordinate-testing-rigor-and-coverage-improvements.ipd.md` against `.aw/system/workflows/technical-writing/technical-writing.md` requirements 1 through 12 and `steps/p-proofread.md` (including Sections 6.1 and 11.1).
- Found: line 108 contained two em dashes (`IPD-C802`); line 22 carried legacy-layout boilerplate; first-use acronyms (`IPD`, `CI`, `RO-Crate`, `JSON`, `PEP`) were unexpanded; `## Goal` and `## Deferred / out of scope` packed multiple ideas into dense run-on sentences; `## Child IPDs` used bare symbol/module names instead of `path::Symbol` citations; the Mermaid diagram omitted the direct `O2 --> O4` edge; and the review record H1 read `# Review findings: plan 54dob-fan30` instead of `ipd 54dob-fan30` (`PR-004`, `PR-006`).

### Proofreading

#### Changes
| Location | Old text summary | New text summary | Reason |
|---|---|---|---|
| Line 22 | Included legacy-layout fallback path parenthetical | Clean technical-writing standard pointer | Remove unnecessary boilerplate (`PR-006`) |
| `## Goal` and Mermaid diagram (lines 31-40) | Single 50-word sentence with unexpanded `CI` and `JSON`; Mermaid omitted direct `O2 --> O4` edge | Three clear sentences expanding `IPD`, `RO-Crate`, `JSON`, and `CI`; Mermaid adds `O2 --> O4` and aligns node labels with Round 2 child deliverables | Technical writing Reqs 1, 2, 12 (`PR-004`, `PR-006`) |
| `## Child IPDs, sequence, and dependencies` (lines 70-75) | Bare symbol names (`_get_orig_argv`, `_extract_inline_code`, `exec_wrapper`, `file_read`) and pre-Round-2 summaries | Section 11.1 `path::Symbol` citations and Round 2 child summaries (`.pytest_cache` isolation, local `importorskip`, `sanitize_paths.py` and `CONTRIBUTING.md` mypy docs) | Check P Section 11.1 and R7 cross-plan sync (`PR-004`, `PR-006`) |
| `## Deferred / out of scope (with reason)` (lines 90-91) | Cited nonexistent gitignored `.aw/workflow-artifacts/assess-testing/20261128-230700/decisions.md` and unanchored `3,404 tests` in one 60-word sentence | Split into clear sentences with self-contained inline rationale referencing local-only run ID `20261128-230700` (noting `.aw/.gitignore`) and anchored `3,404` to baseline HEAD `6da3dff` | R1 broken-reference fix and Technical writing Req 2 (`PR-003`, `PR-006`) |
| `## Validation and cross-check` (line 108) | Two em dashes in reachability rule (`IPD-C802`) | Replaced with commas | Clears both `IPD-C802` diagnostics (`PR-006`) |
| `## Approval and execution gate` (lines 130-135) | Single paragraph with past-tense assessment wording and missing contract clauses | Five-clause orchestrator execution contract naming `54dob-fan30` and `aw ipd lint --phase pre-transition` | R2 / S7 execution contract and Technical writing Reqs 2, 9 (`PR-005`) |

#### Issues
| ID | Location | Ambiguity | Information needed | Recommended answer | Recommendation strength |
|---|---|---|---|---|---|

### Step R1

- Checked: `.aw/records/plans/pending/20261128-a1128-test-00-54dob-fan30-coordinate-testing-rigor-and-coverage-improvements.ipd.md`, git commit `6da3dff`, `.aw/.gitignore:78`, all four child plans in Set `a1128-test` (`31suh-car30`, `75coc-tow30`, `85kem-dut16`, `62xim-yax54`), `.github/workflows/ci.yml`, `pyproject.toml`, `CONTRIBUTING.md`, `hatch_build.py`, `examples/verify_all.py`, `scripts/sanitize_paths.py`, `benchmarks/plot.py`, `src/pubrun/capture/invocation.py` (`_get_orig_argv`, `_extract_inline_code`), `src/pubrun/exec_wrapper/runner.py` (`_passthrough_exec`, `run_exec`), `src/pubrun/exec_wrapper/signals.py` (`ExecSignalForwarder`), `src/pubrun/__main__.py` (`_slurm_job_state`, `_slurm_wait_and_contribute`, `_print_slurm_finish_later`), `src/pubrun/_bench/workloads/file_read.py`, `src/pubrun/bundle/export.py`, `src/pubrun/bundle/rocrate.py`, `src/pubrun/reconcile/engine.py`, `src/pubrun/report/json_output.py`, and cross-Set sibling plans `36gib-den99` and `69puy-fex94`.
- Verified: commit `6da3dff`, all four child filenames/IDs, and every cited repository path and symbol resolve cleanly.
- Found: `.aw/workflow-artifacts/assess-testing/20261128-230700/decisions.md` does not exist because `.aw/.gitignore:78` ignores `/workflow-artifacts/`, and `3,404 tests` was not anchored as a baseline count (`PR-003`).

### Step R2

- Checked: preflight `aw ipd lint --phase author --agent` (exit 0, 2 `IPD-C802` info advisories on line 108), `aw ipd coverage 54dob-fan30` (before and after revisions: `Orchestrator 54dob-fan30 is ready for review.`, updated fingerprint `a9370a8d5d30`), `IPD-S407` child-tracking rows (`E-01`..`E-04`), 1:1 `E-*`/`V-*` bijection (`Highest E allocated: 04`), `- Scope-Paths: none`, `- Item-Dependencies: none`, and `## Approval and execution gate`.
- Verified: all four child-tracking rows conform to `IPD-S407` and semantic coverage passes `IPD-S408` with zero repair-loop attempts needed. Post-revision `aw ipd lint --phase review-finalize --agent` exits `0` with `0` errors, `0` warnings, and `0` info diagnostics.
- Found: `## Approval and execution gate` omitted explicit open-questions, execution scope-fence (`none`), honesty-rule, and path-scoped commit clauses, used past-tense assessment wording, and omitted `54dob-fan30` and the `pre-transition` lint precondition (`PR-005`).

### Step R7

- Checked: all four child plans in Set `a1128-test` after their Round 2 reviews (`31suh-car30`, `75coc-tow30`, `85kem-dut16`, `62xim-yax54`), verifying `- Status:`, `- Readiness:`, `- Item-Dependencies:`, `## Findings` (`TEST-01`..`TEST-09`), `## Deferred / out of scope` carriers (`54dob-fan30`, `75coc-tow30`, `85kem-dut16`, `62xim-yax54`, `36gib-den99`), and whole-Set validation ownership (`62xim-yax54` E-04/V-04).
- Verified: all four children are `Status: reviewed` and `Readiness: go-pending-approval` with zero open questions; `TEST-01` through `TEST-09` partition cleanly with no overlap or gap; `TEST-10` is deferred at Set level (`54dob-fan30`) and carried from `31suh-car30` and `62xim-yax54`; `75coc-tow30` -> `85kem-dut16` and `(31suh-car30, 75coc-tow30, 85kem-dut16)` -> `62xim-yax54` match `E-01`..`E-04` and the child table.
- Found: `54dob-fan30` had not yet been updated for Round 2 child revisions (`31suh-car30` `.pytest_cache`/`COVERAGE_*` isolation, `85kem-dut16` local per-test/helper `importorskip` preserving non-schema tests when absent, `62xim-yax54` `scripts/sanitize_paths.py --check --all`, PEP 561 strict `mypy`, conditional `mypy --python-version 3.10`, `CONTRIBUTING.md` `hatch_build.py` docs, post-push CI matrix boundary, and Mermaid `O2 --> O4` edge) (`PR-004`).

### Step S5

- Checked: `## Open questions` (`None.`), `## Deferred / out of scope (with reason)` (`TEST-10` carries valid `- Carrier-Declined:` meeting the Medium-High Remediation Risk Fix Bar), and all Round 2 findings (`PR-003`..`PR-006`, all Low Remediation Risk and fixed in place). Zero open questions or human decisions remain.

### Decisions

| ID | Question | Chosen | Alternatives considered | Basis | Reversible |
|---|---|---|---|---|---|

### Findings

| ID | Severity | Scope | Area | Evidence | Finding | Remediation Risk | Decision | Resolution |
|----|----------|-------|------|----------|---------|------------------|----------|------------|
| PR-003 | MEDIUM | IN-SCOPE | `r1-references.md` | `.aw/records/plans/pending/20261128-a1128-test-00-54dob-fan30-coordinate-testing-rigor-and-coverage-improvements.ipd.md:90-91` vs `.aw/.gitignore:78` | `## Deferred / out of scope (with reason)` (`TEST-10` body and `- Carrier-Declined:`) cited `.aw/workflow-artifacts/assess-testing/20261128-230700/decisions.md` as holding the full rationale, but `.aw/.gitignore:78` ignores `/workflow-artifacts/`, so that file does not exist in git history or isolated worktrees (`not-found`); line 90 also cited `3,404 tests` without anchoring it to baseline HEAD `6da3dff`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Replaced the nonexistent `.aw/workflow-artifacts/.../decisions.md` reference in both `TEST-10` and `- Carrier-Declined:` with self-contained inline rationale naming local-only run ID `20261128-230700` (noting `.aw/.gitignore`), and anchored `3,404` as the baseline count at HEAD `6da3dff` (recommendation strength: `very strong`). |
| PR-004 | MEDIUM | IN-SCOPE | `r7-cross-plan.md` | `.aw/records/plans/pending/20261128-a1128-test-00-54dob-fan30-coordinate-testing-rigor-and-coverage-improvements.ipd.md:35-40,72-86,100,126` vs `31suh-car30:64-68`, `85kem-dut16:39-47`, `62xim-yax54:44,58-66,131-133` | After Round 2 child reviews, `54dob-fan30` drifted from Set `a1128-test`: it omitted `31suh-car30`'s `.pytest_cache` and `COVERAGE_*`/`COV_CORE_*` isolation, omitted `85kem-dut16`'s local per-test/helper `importorskip` rule preserving non-schema tests when `jsonschema` is absent, omitted `62xim-yax54`'s `scripts/sanitize_paths.py --check --all`, PEP 561 strict `mypy`, conditional `mypy --python-version 3.10`, `CONTRIBUTING.md` `hatch_build.py` docs, and post-push 3-OS by Python 3.8 to 3.14 CI matrix boundary, and omitted the direct `O2 --> O4` edge in the Mermaid diagram. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Synchronized the Mermaid diagram (`O2 --> O4`), `## Child IPDs`, `## Completion criteria`, `## Cross-IPD validation`, `## Required tests / validation`, and `V-04` with the Round 2 child plans (recommendation strength: `very strong`). |
| PR-005 | LOW | UNDER-SCOPE | `r2-executability.md` / `s7-finalize.md` | `.aw/records/plans/pending/20261128-a1128-test-00-54dob-fan30-coordinate-testing-rigor-and-coverage-improvements.ipd.md:130-135` (`## Approval and execution gate`) | `## Approval and execution gate` omitted explicit open-questions, execution scope-fence (`- Scope-Paths: none`), honesty-rule, and path-scoped commit clauses, used past-tense assessment wording ("during assessment"), and named `aw ipd finalize` without `54dob-fan30` or the `pre-transition` lint precondition. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Replaced the single paragraph with a five-clause orchestrator execution contract covering open questions, scope fence (`none`), honesty rule, path-scoped commits/never-push, and conditional managed-lane retirement vs. standalone `aw ipd finalize 54dob-fan30` after `aw ipd lint --phase pre-transition` (recommendation strength: `very strong`). |
| PR-006 | LOW | IN-SCOPE | `IPD-C802` / `p-proofread.md` / `technical-writing.md` Reqs 1, 2, 11.1 | `.aw/records/plans/pending/20261128-a1128-test-00-54dob-fan30-coordinate-testing-rigor-and-coverage-improvements.ipd.md:22,33,72-75,90,108`, `.aw/records/reviews/20261129-a1128-test-00-54dob-fan30-coordinate-testing-rigor-and-coverage-improvements.review.md:1` | Line 108 had two em dashes (`IPD-C802`), line 22 had legacy-layout boilerplate, first-use acronyms (`IPD`, `CI`, `RO-Crate`, `JSON`, `PEP`) were unexpanded, `## Goal` and `## Deferred / out of scope` had dense run-on sentences, `## Child IPDs` used bare symbol names instead of Section 11.1 `path::Symbol` citations, and the review H1 read `# Review findings: plan 54dob-fan30`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Replaced em dashes on line 108 with commas (clearing both `IPD-C802` diagnostics), cleaned line 22, expanded acronyms on first use, split dense sentences, upgraded `## Child IPDs` citations to `path::Symbol`, and updated the review H1 to `# Review findings: ipd 54dob-fan30` (recommendation strength: `strong`). |
