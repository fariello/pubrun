---
subject: 95yaf-vir94
subject_type: ipd
---
<!-- aw-managed: review metadata lives in .aw/records/meta/95yaf-vir94.jsonl; use aw show 95yaf-vir94; agents read .aw/AGENT_QUICKSTART.md -->
# Review findings: ipd 95yaf-vir94

## Round 1

### Step P

- Checked: `.aw/records/plans/pending/20261204-doc-audit-03-95yaf-vir94-improve-readme-onboarding-troubleshooting-and-key-examples.ipd.md` against `.aw/system/workflows/technical-writing/technical-writing.md` requirements 1 through 12 and `.aw/system/workflows/plan-review/steps/p-proofread.md`.
- Found: `## Concern` packed four multi-part defects into a single 210-word run-on sentence (Reqs 2, 9) and omitted acronym expansions (`HPC`, `NFS`, `PyPI`); the plan updates six related files (`README.md` and five example scripts) governed by `pyproject.toml`, runtime modules, and `tests/test_examples_smoke.py` without a Mermaid `erDiagram` (Req 12(a)); Markdown section references in `E-01` used bare heading text rather than `path#Heading text` (`p-proofread.md` Section 11.1); and `## Deferred / out of scope` did not note the `- Carrier-Evidence:` rule if `96jag-qus13` were ever already executed (`PR-002`, `PR-003`). All writing defects fixed in place while preserving front matter, H2 order, `E-*`/`V-*` IDs, checkboxes, states, and obligations.

### Proofreading

#### Changes
| Location | Old text summary | New text summary | Reason |
|---|---|---|---|
| `## Concern` | Single 210-word sentence | Numbered 4-item list with short sentences, expanded `HPC`, and exact `path::Symbol` / `path#Heading text` citations | Satisfy `technical-writing.md` Reqs 1, 2, 9 and `p-proofread.md` Section 11.1 (`PR-003`) |
| `## Scope` | Prose only, no diagram | Added Mermaid `erDiagram` mapping `pyproject.toml`, runtime modules, docs, and smoke tests to the six target files | Satisfy `technical-writing.md` Req 12(a), (d), (e) for a plan modifying six related files (`PR-003`) |
| `E-01`..`E-05`, `## Required tests / validation`, `V-01`..`V-05` | Did not name exact commands in `examples/minimal-research-workflow/README.md`, `_LazyVersionAction.__call__`, or `show_payload["manifest"]["packages"]` (`build_show_payload`); lacked concrete `README.md` link/dash and legacy-pattern check commands | Added verified commands (`pubrun status`, `methods`, `diff`, `rerun`), `_LazyVersionAction.__call__`, `show_payload["manifest"]["packages"]` (`is_hydrated`, non-suppressed status, non-empty `records`), and two dry-run-verified `python3 -c` validation commands | Make execution and validation concrete, accurate, and reproducible (`PR-002`) |
| `## Deferred / out of scope (with reason)` | Cited `- Carrier: 96jag-qus13` without discharged-carrier note | Added `plans-README.md` discharged-carrier note alongside `96jag-qus13`'s dependency on `executed:95yaf-vir94` | Keep carrier handling consistent with repository lifecycle rules (`PR-002`) |
| `## Approval and execution gate` | Unconditionally instructed executor to run `aw ipd begin` and `aw ipd finalize`; omitted scope fence, never-push, resolved-OQ confirmation, and hard-MUST honesty wording | Rewrote gate with all five required execution-contract clauses, conditional runner/executor ownership of `begin`/`finalize`, and 2026-09-01 scope-fence wording | Satisfy `r2-executability.md` Rubric G and `s7-finalize.md` execution-contract rules (`PR-001`) |

#### Issues
| ID | Location | Ambiguity | Information needed | Recommended answer | Recommendation strength |
|---|---|---|---|---|---|

### Step T

- Checked: `.aw/records/plans/pending/20261204-doc-audit-03-95yaf-vir94-improve-readme-onboarding-troubleshooting-and-key-examples.ipd.md` front matter, `aw show 95yaf-vir94 --history`, `E-01`..`E-05`, `scope_paths` (6 files, no `.spec.md`), `README.md`, five example scripts, `tests/test_examples_smoke.py`, and sibling `96jag-qus13`.
1. No. Updates user-facing `README.md` and five runnable example scripts under `examples/`; changes no spec, CLI option, output format, file format, configuration key, or public contract.
2. No. Touches zero Python library source files under `src/` and zero tooling, security, commit, worktree-isolation, or sandbox modules.
3. No. Contains 5 focused execution items in 1 task group across 6 declared `scope_paths` (`Size assessment: standard`).
4. Yes. `scope_paths` (via `aw show 95yaf-vir94`) lists all six target files: `README.md`, `examples/13_hpc_array_meta_ref.py`, `examples/10_hardware_probe.py`, `examples/06_subprocess_spy.py`, `examples/07_file_capture.py`, and `examples/12_external_file_provenance.py`.
5. Yes (bounded). Breaking any numbered example would fail `tests/test_examples_smoke.py` and CI, and broken `https://github.com/fariello/pubrun/blob/main/...` links in `README.md` would render as dead links on PyPI; all changes are tracked in git and guarded by `tests/test_examples_smoke.py` and the `README.md` link/anchor check.

AW-TIER: standard

### Step R1

- Checked: `README.md` (lines 1-645), `examples/13_hpc_array_meta_ref.py` (lines 1-252), `examples/10_hardware_probe.py` (lines 1-33), `examples/06_subprocess_spy.py` (lines 1-31), `examples/07_file_capture.py` (lines 1-45), `examples/12_external_file_provenance.py` (lines 1-144), `examples/minimal-research-workflow/README.md` (lines 1-50), `pyproject.toml` (`requires-python = ">=3.8"`, `[project.optional-dependencies]` `tui` and `bench`), `CONTRIBUTING.md` and `CODE_OF_CONDUCT.md` existence, `src/pubrun/__main__.py::_LazyVersionAction.__call__` (lines 22-58), `src/pubrun/report/diagnostics.py::build_show_payload` (lines 2432-2580), `src/pubrun/report/meta_snapshot.py::_DEPTH_CAPTURE_OVERRIDES` (lines 57-84), `src/pubrun/capture/hardware.py::get_hardware` (lines 863-895), `tests/test_examples_smoke.py` (lines 1-54), and sibling `96jag-qus13` (`aw show 96jag-qus13 --history`).
- Found: Every claimed defect in `95yaf-vir94` is verified against live files: `examples/13_hpc_array_meta_ref.py:111` calls `meta --basic`; `examples/10_hardware_probe.py:14` passes `capture={"hardware": {"depth": "deep"}}`; examples `06`, `07`, and `12` use `os.environ["PUBRUN_AUTO_START"] = "false"` and `run_tracker` lookups (8 total hits across `06`, `07`, `10`, `12`, `13`); `README.md:54` says "inspect" while `examples/minimal-research-workflow/README.md:14-17` exercises `status`, `methods`, `rerun`, and `diff`; `README.md:437` omits commit hash and Apache-2.0 attribution printed by `_LazyVersionAction.__call__`; and `build_show_payload` returns `payload["manifest"]` containing hydrated `packages`. Surfaced missing source citations and JSON path precision (`PR-002`); fixed in place.

### Step R2

- Checked: `aw ipd lint --phase author --agent` (clean, exit 0, 0 findings), 1:1 E/V bijection (`E-01`..`E-05` <-> `V-01`..`V-05`, `highest_e_allocated: 05`), `scope_paths` (6 files matching `E-01`..`E-05`), `item_dependencies: []` (disjoint from `93ton-fej55` and `67wop-pik16`; prerequisite to `96jag-qus13`), intra-plan dependency `E-02 -> E-01`, carrier validity (`96jag-qus13` pending), runtime-demonstration reachability (all V-items verify diffs, `pytest tests/test_examples_smoke.py` output, and deterministic check commands, reachable by construction), and S7 execution contract.
- Found: `## Approval and execution gate` unconditionally instructed the executor to run `aw ipd begin` and `aw ipd finalize` and omitted conditional runner/executor ownership, `scope_paths` fence with `--scope-reason`/`--scope-ack`, never-push, resolved-OQ confirmation, and hard-MUST pasted-output wording (`PR-001`); `## Required tests / validation` and `V-01`/`V-02`/`V-05` lacked concrete deterministic check commands for GitHub `blob/main` URL/anchor resolution, Unicode dashes, and zero remaining `PUBRUN_AUTO_START`/`run_tracker` hits (`PR-002`). Dry-ran both added `python3 -c` checks (`readme_broken: [] readme_dash_hits: []`, `legacy_hits_count: 8` pre-edit). Re-ran `aw ipd lint --phase review-finalize --agent`: `outcome: clean`, `exit: 0`, `error: 0`, `warning: 0`.

### Step R3

- Checked: Security and privacy (full form) across `E-01`..`E-05`: edits `README.md` and five offline synthetic example scripts only; `E-03` preserves the explicit `[report].meta_ref_allowed_dirs` allowlist in `examples/13_hpc_array_meta_ref.py` (never using `allow_external_meta_ref = true`) and `pubrun meta --standard` uses `environment.mode = "filtered"` (redacted); `E-02` documents `PUBRUN_META_REF` `blocked_by_policy` and `pubrun clean` remote-lock protections accurately.
- Verified: No security or privacy defects remain.

### Step R4

- Checked: Engineering Rubric (A correctness/data integrity, C architecture/operability, D anti-regression/domain invariants, E testing/verification, F KISS/principles/UX, right-sizing and conceptual density, and `## Spec / documentation sync`).
- Verified: All 5 E-items are cohesive, bounded, and right-sized (5 E-items, 6 `scope_paths`, within `IPD-Z603` guidance); `E-01`/`E-02` cleanly partition `README.md` updates, `E-03` and `E-04` each own one example script, and `E-05` applies one mechanical 2-line migration across `06`, `07`, and `12`; `tests/test_examples_smoke.py` validates every modified example end-to-end; `## Spec / documentation sync` truthfully reflects alignment with reference docs and `pyproject.toml`.

### Step S5

- Checked: `## Open questions` (none), `## Deferred / out of scope (with reason)` (valid live carrier `96jag-qus13`), and findings `PR-001`..`PR-003` (all Low Remediation Risk and fixed in place). No open questions or judgement-call decisions arose.

### Decisions

| ID | Question | Chosen | Alternatives considered | Basis | Reversible |
|---|---|---|---|---|---|

### Findings

| ID | Severity | Scope | Area | Evidence | Finding | Remediation Risk | Decision | Resolution |
|---|---|---|---|---|---|---|---|---|
| PR-001 | HIGH | UNDER-SCOPE | `r2-executability.md` Rubric G / `s7-finalize.md` Execution contract | `.aw/records/plans/pending/20261204-doc-audit-03-95yaf-vir94-improve-readme-onboarding-troubleshooting-and-key-examples.ipd.md:132` vs `.aw/system/workflows/plan-review/steps/s7-finalize.md:31-46` | `## Approval and execution gate` unconditionally instructed the executor to run `aw ipd begin` and `aw ipd finalize` (instead of conditional runner/executor ownership), and omitted the `scope_paths` fence declaration (`--scope-reason`/`--scope-ack` without stopping over scope), never-push rule, resolved-open-questions confirmation, and hard-MUST pasted-output honesty wording. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Rewrote `## Approval and execution gate` with all five required execution-contract clauses, conditional runner/executor ownership of `aw ipd begin`/`finalize`, and the 2026-09-01 scope-fence wording (recommendation strength: `very strong`). |
| PR-002 | MEDIUM | UNDER-SCOPE | `r1-references.md` / `r2-executability.md` / `r4-engineering.md` E Testing & verification | `.aw/records/plans/pending/20261204-doc-audit-03-95yaf-vir94-improve-readme-onboarding-troubleshooting-and-key-examples.ipd.md:28,38,77-78,87-88,102-125` vs `examples/minimal-research-workflow/README.md:14-17`, `src/pubrun/__main__.py::_LazyVersionAction.__call__:47-57`, `src/pubrun/report/diagnostics.py::build_show_payload:2564-2580` | Four executability and verification precision gaps: (1) `E-01` did not name the exact commands exercised in `examples/minimal-research-workflow/README.md` (`pubrun status`, `methods`, `diff`, `rerun`) or cite `pyproject.toml` and `_LazyVersionAction.__call__`; (2) `E-03` did not specify the verified JSON path `show_payload["manifest"]["packages"]` (`build_show_payload`) or `is_hydrated is True`, and mismatched `examples/verify_all.py` vs `V-03`'s `pytest tests/test_examples_smoke.py -k 13`; (3) `## Required tests / validation` lacked concrete deterministic commands for checking GitHub `blob/main` links/anchors, Unicode dashes, and zero remaining `PUBRUN_AUTO_START`/`run_tracker` hits; and (4) `## Deferred / out of scope` lacked the `plans-README.md` discharged-carrier note for `96jag-qus13`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Added verified command lists, source citations, `show_payload["manifest"]["packages"]` + `is_hydrated` assertions, two dry-run-verified `python3 -c` validation commands (`README.md` link/dash check and legacy-pattern check), and the discharged-carrier note across `E-01`..`E-05`, `## Required tests / validation`, and `V-01`..`V-05` (recommendation strength: `strong`). |
| PR-003 | LOW | IN-SCOPE | `p-proofread.md` / `technical-writing.md` Reqs 1, 2, 9, 11, 12 | `.aw/records/plans/pending/20261204-doc-audit-03-95yaf-vir94-improve-readme-onboarding-troubleshooting-and-key-examples.ipd.md:12,16,28,53-57` | Writing, diagram, and citation polish: (1) `## Concern` packed four multi-part findings into a single 210-word run-on sentence and omitted acronym expansions (`HPC`, `NFS`, `PyPI`); (2) the plan modifies six related files governed by `pyproject.toml`, runtime modules, and smoke tests without a Mermaid `erDiagram` (`technical-writing.md` Req 12(a)); and (3) Markdown section references in `E-01` omitted `path#Heading text` form (`p-proofread.md` Section 11.1). | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Restructured `## Concern` into a numbered 4-item list with expanded acronyms, added a Mermaid `erDiagram` in `## Scope`, standardized `path#Heading text` and `path::Symbol` citations, and noted sibling Set `doc-audit` plans in `## Project conventions discovered` (recommendation strength: `strong`). |

### Step S6

- Checked: Round 1 made zero additions or removals of `E-*`/`V-*` items and zero changes to `scope_paths` or `item_dependencies`. Re-read the complete revised plan (lines 1-159), swept every section for stale wording, dry-ran both validation commands, confirmed `aw ipd lint --phase review-finalize --agent` exits 0 (`outcome: clean`, `error: 0`, `warning: 0`), and confirmed zero open or blocking questions remain. Ready to finalize (`Step S7`).

AW-REVIEW: DONE
