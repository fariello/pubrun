---
subject: 67pun-mut28
subject_type: ipd
---
<!-- aw-managed: review metadata lives in .aw/records/meta/67pun-mut28.jsonl; use aw show 67pun-mut28; agents read .aw/AGENT_QUICKSTART.md -->
# Review findings: ipd 67pun-mut28

## Round 1

### Step P

- Checked: `.aw/records/plans/pending/20261128-a1128-perf-00-67pun-mut28-performance-optimization-set-startup-hot-paths-bundle-redact.ipd.md` against `.aw/system/workflows/technical-writing/technical-writing.md` (including requirement 12 diagrams) and Check P structural preservation constraints.
- Verified: active voice, consistent terminology, valid Mermaid `flowchart LR` matching the Set execution order, and no unresolved ambiguities.

### Proofreading

#### Changes
| Location | Old text summary | New text summary | Reason |
|---|---|---|---|
| (none) | — | — | No proofreading-only prose rewrites required; substantive fixes recorded in Findings. |

#### Issues
| ID | Location | Ambiguity | Information needed | Recommended answer | Recommendation strength |
|---|---|---|---|---|---|

### Step R1

- Checked: orchestrator `67pun-mut28` references to child IPDs `23gew-hof80`, `10gah-mar92`, and `56pum-ciw49` in `.aw/records/plans/pending/`.
- Verified: all three child IPDs exist with matching filenames, IDs, Set (`a1128-perf`), Orders (`1`, `2`, `3`), and `reviewed` (`go-pending-approval`) status.

### Step R2

- Checked: structural preflight (`aw ipd lint --phase author --agent` exited 0), orchestrator coverage (`aw ipd coverage 67pun-mut28` passed and recorded `- Coverage: pass`), `IPD-S407` typed child-tracking rows (`E-01`..`E-03` map 1:1 to `V-01`..`V-03`), `## Deferred / out of scope (with reason)` carriers, `## Approval and execution gate` execution contract, and post-revision `aw ipd lint --phase review-finalize --agent`.

### Step R7

- Checked: cross-plan consistency across the entire `a1128-perf` Set (`67pun-mut28`, `23gew-hof80`, `10gah-mar92`, `56pum-ciw49`).
- Verified: `23gew-hof80` and `10gah-mar92` have `- Item-Dependencies: none` and disjoint production `Scope-Paths`; `56pum-ciw49` declares `- Item-Dependencies: executed:23gew-hof80, executed:10gah-mar92` and owns whole-Set validation; `67pun-mut28` declares `- Item-Dependencies: executed:23gew-hof80, executed:10gah-mar92, executed:56pum-ciw49`.

### Step S5

- Checked: open questions (`None.`), escalation rules, and carrier rules. Both findings were Low-risk and fixed in place; zero open questions remain.

### Findings

| ID | Severity | Scope | Area | Evidence | Finding | Remediation Risk | Decision | Resolution |
|---|---|---|---|---|---|---|---|---|
| PR-001 | MEDIUM | UNDER-SCOPE | R2 / Plan Executability (G) | `.aw/records/plans/pending/20261128-a1128-perf-00-67pun-mut28-performance-optimization-set-startup-hot-paths-bundle-redact.ipd.md:123` (`## Approval and execution gate`) | Execution gate instructed retiring the orchestrator to `.aw/records/plans/executed/` without stating conditional runner/executor `aw ipd finalize` ownership, and omitted the hard-MUST honesty rule, never-push rule, resolved blocking open questions precondition, and `--scope-reason`/`--scope-ack` fence wording. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Replaced the gate paragraph with the full conforming execution contract (recommendation strength: `very strong`). |
| PR-002 | HIGH | IN-SCOPE | R2 / Structural Lint (`check.ipd-uncarried-obligation`) | `.aw/records/plans/pending/20261128-a1128-perf-00-67pun-mut28-performance-optimization-set-startup-hot-paths-bundle-redact.ipd.md:83-84` (`## Deferred / out of scope (with reason)`) | The two deferred rows (`PERF-10`, `PERF-11`) lacked structured `- Carrier-Declined: <reason>` sub-bullets, failing `check.ipd-uncarried-obligation` at `review-finalize`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Added `- Carrier-Declined:` sub-bullets to `PERF-10` and `PERF-11`; `aw ipd lint --phase review-finalize --agent` exits 0 (`clean`) (recommendation strength: `very strong`). |


## Round 2

### Step P

- Checked: `.aw/records/plans/pending/20261128-a1128-perf-00-67pun-mut28-performance-optimization-set-startup-hot-paths-bundle-redact.ipd.md` against `.aw/system/workflows/technical-writing/technical-writing.md` requirements 1 through 12 and `steps/p-proofread.md` (including structural preservation constraints and Section 11.1 code citations).
- Found: first-use acronyms (`IPD`, `CLI`, `TUI`, `HPC`, `NFS`) were unexpanded; the Mermaid diagram used programmer shorthand (`scaling bench`) and inconsistent casing (`whole-set` vs `whole-Set`); code citations mixed inconsistent forms (`packages._build_distribution_index`, `bundle.redact._scrub_string`, `bundle/redact.py`, `status.py::scan_runs`) instead of repo-relative `path::Symbol`; and `## Approval and execution gate` combined six obligations into one dense paragraph (`PR-007`).

### Proofreading

#### Changes
| Location | Old text summary | New text summary | Reason |
|---|---|---|---|
| `## Goal` (line 32) | One 41-word sentence with unexpanded `CLI` and `TUI` | Two concise sentences expanding `Implementation Plan Documents (IPDs)`, `command-line interface (CLI)`, and `terminal user interface (TUI)` | Technical writing Reqs 1 and 2 (`PR-007`) |
| Mermaid `flowchart LR` (lines 37-38) | `scaling bench` and `whole-set check` | `scaling benchmark` and `whole-Set check` | Remove programmer shorthand and match text casing per Reqs 1, 4, and 12 (`PR-007`) |
| `## Child IPDs`, `## Completion criteria`, `## Deferred` (lines 73-91) | Mixed module/path citation styles; unexpanded `HPC` and `NFS` | Normalized repo-relative `path::Symbol` citations; expanded `high-performance computing (HPC)` and `Network File System (NFS)` | Spec Section 11.1 and Reqs 1 and 4 (`PR-007`) |
| `## Approval and execution gate` (line 131) | Single 6-sentence unnumbered paragraph | Numbered five-clause orchestrator execution contract matching sibling plans | Technical writing Reqs 2 and 9 (`PR-006`, `PR-007`) |

#### Issues
| ID | Location | Ambiguity | Information needed | Recommended answer | Recommendation strength |
|---|---|---|---|---|---|

### Step R1

- Checked: every file, symbol, and artifact reference in `67pun-mut28` against the workspace (`src/pubrun/capture/packages.py::_build_distribution_index`, `src/pubrun/core.py::_inactive_policy`, `annotate`, `phase`, `src/pubrun/events.py::EventStream.emit`, `src/pubrun/capture/file_io.py::resolve_file_io_config`, `src/pubrun/capture/resources.py::ResourceWatcher`, `src/pubrun/bundle/share_safety.py::IdentityContext`, `_matches_identity_needles`, `_scan_string_rules`, `src/pubrun/bundle/redact.py::_scrub_string`, `src/pubrun/_bench/harness.py::_scrub_pii_substrings`, `src/pubrun/bundle/export.py::export_bundle`, `_DEFAULT_MAX_LOG_BYTES`, `_DEFAULT_MAX_UNCOMPRESSED_BYTES`, `check_bundle_members_share_safe`, `verify_bundle`, `src/pubrun/status.py::RunInfo`, `scan_runs`, `src/pubrun/reconcile/engine.py::reconcile_runs`, `.aw/.gitignore:78`, all 30 child `- Scope-Paths:` files, and all three child IPDs `23gew-hof80`, `10gah-mar92`, `56pum-ciw49`).
- Found: `.aw/workflow-artifacts/assess-performance/20261128-230700/findings.csv` does not exist because `.aw/.gitignore:78` ignores `/workflow-artifacts/`, and `src/pubrun/bundle/export.py::_DEFAULT_MAX_UNCOMPRESSED_BYTES` (256 MiB, line 49) bounds `verify_bundle` (line 1182) rather than `export_bundle` (`PR-005`). All 29 existing child `- Scope-Paths:` exist on disk; `src/pubrun/_status_labels.py` is the proposed new file created by `56pum-ciw49` E-03.

### Step R2

- Checked: preflight `aw ipd lint --phase author --agent` (exited `0`, `outcome: clean`, `findings: 0`), `aw ipd coverage 67pun-mut28` (exited `0`: `Orchestrator 67pun-mut28 is ready for review.`), `IPD-S407` typed child-tracking rows (`E-01..E-03` <-> `V-01..V-03`, `Highest E allocated: 03`), `- Item-Dependencies: executed:23gew-hof80, executed:10gah-mar92, executed:56pum-ciw49`, `- Scope-Paths:` vs orchestrator zero-code-edit contract and `aw ipd finalize`, `## Cross-IPD validation`, `## Required tests / validation`, `V-01..V-03`, and `## Approval and execution gate`.
- Found: `- Scope-Paths:` listed 22 child files while omitting 8 files added by child reviews and contradicting the orchestrator zero-code-edit contract (`PR-004`); `## Cross-IPD validation`, `## Required tests / validation`, and `V-01..V-03` lagged behind `56pum-ciw49` V-05 and omitted post-transition lint / pasted verification output, randomized `-p randomly`, benchmark/compatibility suites, three-platform `mypy`, and the outstanding post-push 3-OS by Python 3.8 to 3.14 CI matrix note (`PR-006`).

### Step R7

- Checked: full Set `a1128-perf` consistency across `67pun-mut28` and its three reviewed children (`23gew-hof80`: 11 files, `none`; `10gah-mar92`: 9 files, `none`; `56pum-ciw49`: 10 files, `executed:23gew-hof80, executed:10gah-mar92`).
- Verified: all 30 child `- Scope-Paths:` are 100% file-disjoint (`Overlaps: {}`); all three children have `- Status: reviewed`, `- Readiness: go-pending-approval`, and zero open questions; deferred items `PERF-10` and `PERF-11` align between `67pun-mut28`, `10gah-mar92`, and `56pum-ciw49`.
- Found: `67pun-mut28` directly contradicted `10gah-mar92` (claiming single-split per string in `_scrub_string`, which `10gah-mar92` E-02 explicitly forbids, and claiming token-regex acceleration in `_scan_string_rules`, which `10gah-mar92` E-01 explicitly rejected after measurement), directly contradicted `56pum-ciw49` (claiming legacy Slurm environment scanning optimization in `status.py`, which `56pum-ciw49` E-01 explicitly forbids and defers as `Carrier-Declined`), and overstated `23gew-hof80` E-05 as a timed speedup target (`PR-003`).

### Step S5

- Checked: `## Open questions` (`None.`), `## Deferred / out of scope (with reason)` (`PERF-10` and `PERF-11` both carry valid `- Carrier-Declined:` rationales), and all Round 2 findings (`PR-003..PR-007`, all Low Remediation Risk and fixed in place). Zero open questions or human decisions remain.

### Decisions

| ID | Question | Chosen | Alternatives considered | Basis | Reversible |
|---|---|---|---|---|---|
| D-1 | Review tier for `67pun-mut28` | `orchestrator` (skip Step T) | Rate with Step T | `plan-review.md` step 3 and spec `k3yx72` Section 5.1 specify skipping Check T for Order-00 orchestrators (`- Kind: orchestrator`). | yes |
| D-2 | Orchestrator `- Scope-Paths:` shape (`PR-004`) | Declare only the orchestrator plan file itself | List all 30 child files | Matches executed orchestrators (`65bah-sit50`, `28joh-zor24`) and reviewed orchestrators (`21kaq-bum88`, `16mer-gug58`), aligns with the zero-code-edit contract, and avoids false `--scope-ack` noise on manual `aw ipd finalize`. | yes |

### Findings

| ID | Severity | Scope | Area | Evidence | Finding | Remediation Risk | Decision | Resolution |
|---|---|---|---|---|---|---|---|---|
| PR-003 | HIGH | IN-SCOPE | `r7-cross-plan.md` / `r1-references.md` | `.aw/records/plans/pending/20261128-a1128-perf-00-67pun-mut28-performance-optimization-set-startup-hot-paths-bundle-redact.ipd.md:74-75,79-81` vs `10gah-mar92` (`E-01:84`, `E-02:106`, `E-04`, `E-05`), `56pum-ciw49` (`E-01:64`, `E-03..E-06`, `Deferred:145-148`), `23gew-hof80` (`E-04`, `E-05`) | Orchestrator summaries directly contradicted reviewed children: claimed `10gah-mar92` does single-split per string in `_scrub_string` (explicitly forbidden by `10gah-mar92` E-02) and accelerates `_scan_string_rules` token regexes (explicitly rejected by `10gah-mar92` E-01), claimed `56pum-ciw49` optimizes legacy Slurm env scanning (explicitly deferred by `56pum-ciw49` E-01/Deferred), omitted `--only`, `benchmarks/README.md`, `_status_labels.py`, `RunInfo.has_manifest`, and thread-worker E-06, and overstated `23gew-hof80` E-05 as a timed speedup target. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Synchronized `E-01..E-03`, `## Child IPDs`, `## Completion criteria`, `## Cross-IPD validation`, `## Required tests / validation`, and `V-03` with reviewed children `23gew-hof80`, `10gah-mar92`, and `56pum-ciw49` (recommendation strength: `very strong`). |
| PR-004 | MEDIUM | IN-SCOPE | `r2-executability.md` / `r7-cross-plan.md` | `.aw/records/plans/pending/20261128-a1128-perf-00-67pun-mut28-performance-optimization-set-startup-hot-paths-bundle-redact.ipd.md:7,96,131` vs `23gew-hof80:7`, `10gah-mar92:7`, `56pum-ciw49:7`, `65bah-sit50:7`, `21kaq-bum88:7` | Orchestrator `- Scope-Paths:` listed 22 child code/test files while omitting 8 files added during child reviews (`src/pubrun/_status_labels.py`, `benchmarks/README.md`, `tests/test_events.py`, `tests/test_resources.py`, `tests/conftest.py`, `tests/test_benchmark_intake_bugs.py`, `tests/test_compatibility.py`, `tests/test_reconcile_core.py`), contradicting its zero-code-edit contract and creating `--scope-ack` noise on manual `aw ipd finalize`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Set `- Scope-Paths:` to the orchestrator plan file itself, clarified `- Scope:`, and documented the exact 30-file disjoint child partition (`11 + 9 + 10`) in `## Scope check` (recommendation strength: `very strong`). |
| PR-005 | MEDIUM | IN-SCOPE | `r1-references.md` | `.aw/records/plans/pending/20261128-a1128-perf-00-67pun-mut28-performance-optimization-set-startup-hot-paths-bundle-redact.ipd.md:89,97` vs `.aw/.gitignore:78` and `src/pubrun/bundle/export.py:48-49,118,474,845,1182` | `## Scope check` cited untracked gitignored `.aw/workflow-artifacts/assess-performance/20261128-230700/findings.csv` (absent from the repository), and `PERF-10` inaccurately stated `_DEFAULT_MAX_UNCOMPRESSED_BYTES` (256 MiB) bounds `export_bundle` buffering when it is enforced only in `verify_bundle` (line 1182). | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Replaced the gitignored `findings.csv` reference with tracked child `## Findings` tables and deferred notes; corrected `PERF-10` to distinguish `_DEFAULT_MAX_LOG_BYTES` (`export_bundle`) from `_DEFAULT_MAX_UNCOMPRESSED_BYTES` (`verify_bundle`) (recommendation strength: `very strong`). |
| PR-006 | MEDIUM | UNDER-SCOPE | `r2-executability.md` / `r7-cross-plan.md` / `AGENTS.md` | `.aw/records/plans/pending/20261128-a1128-perf-00-67pun-mut28-performance-optimization-set-startup-hot-paths-bundle-redact.ipd.md:85,101,111-124,131` vs `56pum-ciw49:106,161-162,202` and `AGENTS.md` (`Matrix-validation discipline`) | Whole-Set validation summaries and `V-03` omitted `-p randomly`, `benchmarks/test_*.py` + `tests/test_compatibility.py`, three-platform `mypy`, and the outstanding post-push 3-OS by Python 3.8 to 3.14 CI matrix note; `V-01..V-03` omitted pasted child verification and `aw ipd lint --phase post-transition`; `- Review-Depth: orchestrator` was absent and the execution gate was one unnumbered paragraph. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Aligned `## Cross-IPD validation`, `## Required tests / validation`, and `V-01..V-03` with `56pum-ciw49` V-05 and `AGENTS.md`, formatted the gate as a five-clause numbered contract, and wrote `- Review-Depth: orchestrator` in Step S7 (recommendation strength: `very strong`). |
| PR-007 | LOW | IN-SCOPE | `p-proofread.md` / `technical-writing.md` Reqs 1, 2, 4, 12 | `.aw/records/plans/pending/20261128-a1128-perf-00-67pun-mut28-performance-optimization-set-startup-hot-paths-bundle-redact.ipd.md:32,37-38,73-81,91,131` | Unexpanded first-use acronyms (`IPD`, `CLI`, `TUI`, `HPC`, `NFS`), diagram shorthand (`scaling bench`) and casing mismatch (`whole-set`), inconsistent code citation forms, and a dense unnumbered gate paragraph. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Expanded acronyms, aligned Mermaid labels with text, normalized code citations to repo-relative `path::Symbol`, and structured the gate into numbered clauses (recommendation strength: `strong`). |

### Step S6

- Checked: `- Scope-Paths:` changed during Round 2 (`PR-004`). Per `steps/s6-rereview.md` Rule 1, a re-review pass (Round 3) is required to verify the revised orchestrator and re-verify `aw ipd coverage --no-commit 67pun-mut28`.

AW-REVIEW: AGAIN

## Round 3

### Step P

- Checked: re-read the complete revised orchestrator `.aw/records/plans/pending/20261128-a1128-perf-00-67pun-mut28-performance-optimization-set-startup-hot-paths-bundle-redact.ipd.md` against `.aw/system/workflows/technical-writing/technical-writing.md` requirements 1 through 12 and `steps/p-proofread.md`. Swept for superseded tokens (`single-split`, `legacy Slurm`, `findings.csv`, `scaling bench`, `whole-set`): zero stale occurrences remain. Confirmed Mermaid diagram labels and edges agree with the dependency text.

### Proofreading

#### Changes
| Location | Old text summary | New text summary | Reason |
|---|---|---|---|
| `## Cross-IPD validation` (lines 86-87) | Two separate bullets; second bullet stated the post-push CI matrix note without assigning it inside the `56pum-ciw49` bullet | Single bullet explicitly owned and performed by `56pum-ciw49` (Order 03, E-05 and V-05) | Resolve `IPD-S408` coverage finding from `aw ipd coverage --no-commit 67pun-mut28` (Attempt 1) |

#### Issues
| ID | Location | Ambiguity | Information needed | Recommended answer | Recommendation strength |
|---|---|---|---|---|---|

### Step R1

- Checked: re-verified all three child plan filenames, IDs, Orders, statuses (`reviewed`), readiness (`go-pending-approval`), and `src/pubrun/bundle/export.py` constants (`_DEFAULT_MAX_LOG_BYTES`, `_DEFAULT_MAX_UNCOMPRESSED_BYTES`, `export_bundle`, `verify_bundle`). All references resolve cleanly.

### Step R2

- Checked: E/V 1:1 bijection (`E-01..E-03` <-> `V-01..V-03`, `Highest E allocated: 03`), `IPD-S407` row conformance (`CONFIRM <id6> REACHED executed`), `- Scope-Paths:` (orchestrator file only), `- Item-Dependencies: executed:23gew-hof80, executed:10gah-mar92, executed:56pum-ciw49`, and `IPD-S408` coverage repair loop:
  - `IPD-S408` Attempt 1: `aw ipd coverage --no-commit 67pun-mut28` exited `1` reporting `[coverage-fail] 67pun-mut28: uncovered obligation: - The 3-OS by Python 3.8 to 3.14 continuous integration (CI) matrix check (...)`. Merged the CI matrix note into the single `56pum-ciw49`-owned bullet in `## Cross-IPD validation` (`Owned and performed by 56pum-ciw49 (Order 03, E-05 and V-05)`), without deleting any checklist row (`E-*` rows: `3 -> 3`). Re-ran `aw ipd coverage --no-commit 67pun-mut28`, which exited `0` (`Orchestrator 67pun-mut28 is ready for review.`, fingerprint `0407c9cdf30910ec9fb80ca9230233fbb3c9696cb8ea32e9d25904640ab36dc3`).
  - Re-ran `aw ipd lint --phase author --agent` (exited `0`, `outcome: clean`, `findings: 0`) and post-S7 `aw ipd lint --phase review-finalize --agent`.

### Step R7

- Checked: re-verified full Set `a1128-perf` consistency across `67pun-mut28`, `23gew-hof80`, `10gah-mar92`, and `56pum-ciw49`: 30 strictly disjoint child `- Scope-Paths:` (`11 + 9 + 10`, zero overlaps), matching dependency edges across front matter, `E-01..E-03`, `## Child IPDs`, and the Mermaid diagram, accurate deliverable roll-up, and aligned deferred carriers (`PERF-10`, `PERF-11`).

### Step S5

- Checked: `## Open questions` remains `None.`; zero new findings, zero unfixed or deferred findings, and zero human-decision questions remain after Round 2 revisions and Round 3 `IPD-S408` repair.

### Decisions

| ID | Question | Chosen | Alternatives considered | Basis | Reversible |
|---|---|---|---|---|---|

### Findings

| ID | Severity | Scope | Area | Evidence | Finding | Remediation Risk | Decision | Resolution |
|---|---|---|---|---|---|---|---|---|

### Step S6

- Checked: Round 3 made no edits to `E-*`/`V-*`, `- Scope-Paths:`, or `- Item-Dependencies:`, resolved the `IPD-S408` coverage finding in Attempt 1 (`aw ipd coverage --no-commit 67pun-mut28` passed cleanly), and found zero new issues. Ready to finalize (`Step S7`).

AW-REVIEW: DONE
