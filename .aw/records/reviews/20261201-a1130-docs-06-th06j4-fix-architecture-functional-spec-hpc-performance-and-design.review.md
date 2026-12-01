# Review findings: ipd th06j4

- Subject-Id: th06j4
- Subject-Type: ipd
- Reviewed-At: 2026-12-01
- Reviewer: Antigravity / Gemini 4 Neon (High)
- Verdict: APPROVE WITH REVISIONS APPLIED

## Round 1

### Step P

- Checked: `.aw/records/plans/pending/20261130-a1130-docs-06-th06j4-fix-architecture-functional-spec-hpc-performance-and-design.ipd.md` against `.aw/system/workflows/technical-writing/technical-writing.md` requirements 1 through 12 and `.aw/system/workflows/plan-review/steps/p-proofread.md`.
- Found: line 18 carried legacy `.agents/workflows/` fallback parenthetical boilerplate; line 158 contained two em dashes triggering `IPD-C802` advisories; line 84 recommended dotted `module.function` instead of `path::Symbol`; citations across `E-01`, `E-03`, `E-04`, `E-05`, and `## Findings` used bare symbols or missing `src/pubrun/` prefixes; and acronyms (`HPC`, `PBS`, `LSF`, `SGE`, `CWD`, `PID`, `API`, `IPD`, `TOML`, `TUI`) were unexpanded at first prose use (`PR-003`).

### Proofreading

#### Changes
| Location | Old text summary | New text summary | Reason |
|---|---|---|---|
| Line 18 (now line 20) and Validation boilerplate (now line 200) | Legacy `.agents/workflows/` parenthetical and two em dashes (`IPD-C802`) | Clean technical-writing standard pointer and commas matching `pqcx6o` | Remove legacy boilerplate and clear `IPD-C802` advisories (`PR-003`) |
| `## Goal`, `E-01`..`E-05`, `## Project conventions discovered`, `## Findings` | Dotted `module.function` guidance; bare/incomplete citations; unexpanded acronyms (`HPC`, `PBS`, `LSF`, `SGE`, `CWD`, `PID`, `API`, `IPD`, `TOML`, `TUI`) | Canonical `path::Symbol`, `path#Heading text`, and `` `path` "text" `` citations; expanded acronyms on first prose use | `p-proofread.md` Section 11.1 and technical writing Reqs 1, 7, 11 (`PR-003`) |
| `E-01`, `E-04`, `E-05`, `## Findings`, `## Proposed changes`, `V-01`, `V-04`, `V-05` | `E-04` named non-existent `pubrun export`; `E-05` left stale `_pyproject_declares_pubrun` in `tomli-dependency-decision.md` and omitted `tomllib.loads` in `ConfigPanel.save_settings`; `E-01` omitted `Run.to_manifest_dict`, `run_exec`, and target anchor `configuration.md#configuration-discovery` | Replaced `pubrun export` with real hydrating callers (`show`/`report`, `inspect`, `methods`, `diff`, `res`, `rerun --preflight`, `bundle`, `ui`, `pubrun.diff()`); updated `E-05` to fix `_pyproject_declares_pubrun` -> `_read_pyproject_project_meta` and note both `tomllib.load` and `tomllib.loads`; added missing citations and explicit anchor in `E-01` | Prevent introducing a broken CLI command and align every planned edit with verified code (`PR-001`) |
| `## Required tests / validation`, `## Open questions`, `V-02`, `## Approval and execution gate` | `Q1` was an unstructured bullet with no carrier; link check pointed to `pqcx6o`; dash check used `<f>` placeholder; `V-02` did not state pinned pytest behaviors | Structured `### OQ-01:` with `- Blocking: no`, `- Status: open`, `- Owner: maintainer`, and `- Carrier-Declined:`; inlined verified link script (`broken=0`) and concrete 7-file dash check; stated pinned boot-config pytest behaviors with execution-time re-derivation in `V-02` | Satisfy `s5-questions.md` carrier rules and `r2-executability.md` self-contained validation (`PR-002`) |

#### Issues
| ID | Location | Ambiguity | Information needed | Recommended answer | Recommendation strength |
|---|---|---|---|---|---|
| OQ-01 | `## Open questions` (`docs/design/file-io-provenance-evaluation.md:18`, `docs/design/tomli-dependency-decision.md:5`) | Whether to keep the original internal model-gateway identifier (`its_direct/pt3-claude-opus-4.8-1m-us`) on the `- Author:` lines of two dated design records or generalize them | Maintainer preference on public-facing historical attribution (non-blocking; default keeps both lines unchanged) | Keep unchanged as historical record, or generalize to `OpenCode` if internal gateway prefixes should not appear in public docs | weak |

### Step T

- Checked: `.aw/records/plans/pending/20261130-a1130-docs-06-th06j4-fix-architecture-functional-spec-hpc-performance-and-design.ipd.md` front matter, `E-01`..`E-05`, `- Scope-Paths:` (7 paths: 6 docs plus `src/pubrun/_config_boot.py`), and Set `a1130-docs` orchestrator `236ru9`.
1. No. Updates 6 documentation files and the module docstring of `src/pubrun/_config_boot.py` only; `docs/functional_spec.md` is a user-facing description document (not a `.spec.md` contract under `.aw/records/specs/`), no runtime behavior or schema changes, and all Markdown heading anchors are preserved.
2. No. Touches no runtime code guarding private data, commits, worktree isolation, merges to main, or the sandbox (`src/pubrun/_config_boot.py` edits are strictly inside the module docstring, verified by docstring-only diff check and `pytest tests/test_config_boot.py`).
3. No. Contains 5 E-items across 3 task groups touching 7 `Scope-Paths` (`Size assessment: standard`).
4. Yes. `- Scope-Paths:` lists all 7 modified files.
5. Yes (bounded). An accidental non-docstring edit in `src/pubrun/_config_boot.py` could break boot-time import-mode discovery for every `import pubrun`, and broken CLI examples or altered headings in `docs/` break operator guidance and cross-file links.

AW-TIER: standard

### Step R1

- Checked: `docs/architecture.md` (lines 1-373: `### Initialization` line 32, `## 5. Manifest Design` lines 66-99, `## 13. Run Directory Model` lines 197-224, `## 14. Race Safety and Durability` lines 225-238, `## 21. System Components` lines 325-355), `src/pubrun/_config_boot.py` (lines 1-301: module docstring lines 1-21, `_find_local_config_dir` lines 93-151, `_boot_config_paths` lines 154-179, `_load_toml_file` lines 182-205), `src/pubrun/capture/scheduler.py` (`get_scheduler_info` lines 46-60), `src/pubrun/tracker.py` (`Run.__init__` line 864, `Run.to_manifest_dict` lines 2933-2935), `src/pubrun/exec_wrapper/runner.py` (`_ExecRunRecord.to_manifest_dict` lines 538-539, `run_exec` line 851), `docs/functional_spec.md` (`### 4.2 Optional Artifacts` lines 188-196), `docs/hpc.md` (`### Parent snapshots` lines 94-132), `src/pubrun/report/utils.py` (`_is_meta_ref_allowed` lines 169-211), `src/pubrun/bundle/export.py` (line 601), `src/pubrun/__main__.py` (`grep "pubrun export"` exit 1), `docs/performance.md` (`## Representative results` lines 78-87, `#### Durability policy comparison` lines 144-165), `benchmarks/data/summary.md` (lines 1-25), `docs/design/file-io-provenance-evaluation.md` (lines 1-120), `src/pubrun/capture/file_io.py` (`FILE_IO_LEVELS` lines 25-32), `src/pubrun/resources/default.toml` (`[capture.file_io]` lines 375-462), `.aw/records/plans/executed/20260706-2135-04-open-interception-evaluation.md`, `docs/design/tomli-dependency-decision.md` (lines 1-109), `src/pubrun/__init__.py` (`_read_pyproject_project_meta` lines 92-159, `_pyproject_declares_pubrun` line 162), `src/pubrun/tui/widgets/config.py` (`ConfigPanel.save_settings` lines 498-571), `docs/configuration.md` (`## Configuration Discovery` line 9), and `.aw/config/local-leaks-allowlist.toml`.
- Found: `E-04` named a non-existent `pubrun export` CLI command; `E-05` omitted updating the stale `_pyproject_declares_pubrun` bullet to `_read_pyproject_project_meta` and omitted `tomllib.loads` in `ConfigPanel.save_settings`; and `E-01` omitted `Run.to_manifest_dict`, `run_exec`, and the exact `configuration.md#configuration-discovery` anchor (`PR-001`).

### Step R2

- Checked: `aw ipd lint --phase author --agent` (clean, exit 0, 2 info-only `IPD-C802` advisories on boilerplate line 158), 1:1 E/V bijection (`E-01`..`E-05` <-> `V-01`..`V-05`, `Highest E allocated: 05`), `- Scope-Paths:` (7 paths), `- Item-Dependencies: none`, stale-string grep (verified matching all pre-edit strings, exit 0), baseline link check on `README.md docs/*.md docs/design/*.md` (`broken=0`), `pytest tests/test_config_boot.py --collect-only -q` (3 tests collected), and S7 execution contract (all 5 clauses present and compliant).
- Found: `Q1` was an unstructured bullet missing `- Blocking:`, `- Status:`, `- Owner:`, and carrier fields; link check pointed to `pqcx6o` instead of being inlined; dash check used a `<f>` placeholder; and `V-02` did not name the pinned `tests/test_config_boot.py` behaviors (`PR-002`).

### Step R3

- Checked: security and privacy across `E-01`..`E-05` (full form).
- Verified: edits touch only docs and one module docstring (`src/pubrun/_config_boot.py`, guarded by docstring-only diff check and pytest); `E-04` strengthens HPC operator accuracy around the `[report].meta_ref_allowed_dirs` security policy; `V-05` runs `python3 scripts/sanitize_paths.py --check --all`; and `OQ-01` surfaces the non-blocking preference question about `- Author:` model-endpoint strings in `docs/design/` without silently altering historical records.

### Step R4

- Checked: Engineering Rubric (A correctness/data integrity, C architecture/operability, D anti-regression/domain invariants, E testing/verification, F KISS/UX, right-sizing/conceptual density, and spec/documentation sync) plus Set `a1130-docs` orchestrator `236ru9` (zero file overlap across all eight children).
- Verified: all 5 E-items are right-sized and executable in focused passes without splitting; heading-preservation invariant protects cross-document anchors; `## Spec / documentation sync` accurately distinguishes user-facing `docs/functional_spec.md` from `.aw/records/specs/*.spec.md`.

### Step S5

- Checked: `## Open questions` (`OQ-01`, structured as `- Blocking: no`, `- Status: open`, `- Owner: maintainer`, with `- Carrier-Declined:` and explicit recommendation strength `weak`), `## Deferred / out of scope (with reason)` (carries valid `- Carrier-Declined:` matching orchestrator `236ru9`), and findings `PR-001`..`PR-003` (all Low Remediation Risk and fixed in place). Recorded `OQ-01` as a non-blocking question (`gates_verdict: false`) in the lane JSON outcome so the maintainer can optionally override the default without blocking readiness (`qhy3i3` OQ-01 ruling). Zero blocking open questions remain.

### Findings

| ID | Severity | Scope | Area | Evidence | Finding | Remediation Risk | Decision | Resolution |
|---|---|---|---|---|---|---|---|---|
| PR-001 | MEDIUM | IN-SCOPE | `r1-references.md` / `r4-engineering.md` A Correctness | `.aw/records/plans/pending/20261130-a1130-docs-06-th06j4-fix-architecture-functional-spec-hpc-performance-and-design.ipd.md:40-42,62,74` (`E-01`, `E-04`, `E-05`) vs `src/pubrun/__main__.py`, `docs/hpc.md:116`, `src/pubrun/bundle/export.py:601`, `src/pubrun/__init__.py:92-164`, `src/pubrun/tui/widgets/config.py:499-564`, `src/pubrun/tracker.py:864,2933-2935`, `src/pubrun/exec_wrapper/runner.py:851` | Four factual inaccuracies in planned edits: (1) `E-04` named a non-existent `pubrun export` CLI command instead of real hydrating callers; (2) `E-05` left stale `_pyproject_declares_pubrun` in `tomli-dependency-decision.md` (actual TOML parser is `_read_pyproject_project_meta`) and omitted `tomllib.loads` in `ConfigPanel.save_settings`; (3) `E-01` omitted `Run.to_manifest_dict` (for optional `scheduler`) and `run_exec` (for `mkdir(mode=0o700, exist_ok=True)`); (4) `E-01` omitted the exact target anchor `configuration.md#configuration-discovery`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Replaced `pubrun export` with real hydrating callers in `E-04`; updated `E-05` to fix `_pyproject_declares_pubrun` -> `_read_pyproject_project_meta` and note both `tomllib.load` and `tomllib.loads`; added missing citations and explicit `configuration.md#configuration-discovery` anchor in `E-01`; and synced `## Findings` and `V-01`/`V-04`/`V-05` (recommendation strength: `very strong`). |
| PR-002 | MEDIUM | UNDER-SCOPE | `r2-executability.md` / `s5-questions.md` / `r4-engineering.md` E Testing | `.aw/records/plans/pending/20261130-a1130-docs-06-th06j4-fix-architecture-functional-spec-hpc-performance-and-design.ipd.md:125-129,138,152-154,166` (`## Required tests / validation`, `## Open questions`, `V-02`) vs `pqcx6o:208-230` | Three executability and lifecycle-contract gaps: (1) `Q1` was an unstructured bullet missing structured `OQ-01` fields and a carrier; (2) link check pointed to `pqcx6o` instead of inlining a runnable command, and dash check used a `<f>` placeholder; (3) `V-02` did not state the pinned `tests/test_config_boot.py` behaviors with execution-time re-derivation. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Converted `Q1` into structured `### OQ-01:` with `- Blocking: no`, `- Status: open`, `- Owner: maintainer`, `- Carrier-Declined:`, and recommendation strength `weak` (and recorded it in lane JSON `questions[]` with `gates_verdict: false`); inlined the verified link script (`broken=0`) and concrete 7-file dash check; and stated pinned boot-config pytest behaviors with execution-time re-derivation in `V-02` (recommendation strength: `very strong`). |
| PR-003 | LOW | IN-SCOPE | `p-proofread.md` / `technical-writing.md` Reqs 1, 7, 11 | `.aw/records/plans/pending/20261130-a1130-docs-06-th06j4-fix-architecture-functional-spec-hpc-performance-and-design.ipd.md:18,39-44,62-64,72-76,84,90-100,158` | Line 18 carried legacy `.agents/workflows/` parenthetical boilerplate; line 158 had two em dashes (`IPD-C802`); line 84 recommended dotted `module.function` instead of `path::Symbol`; citations used bare symbols or missing `src/pubrun/` prefixes; and acronyms (`HPC`, `PBS`, `LSF`, `SGE`, `CWD`, `PID`, `API`, `IPD`, `TOML`, `TUI`) were unexpanded at first prose use. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Removed legacy line 18 boilerplate, replaced line 158 em dashes with commas, standardized all citations to `path::Symbol` / `path#Heading text` / `` `path` "text" ``, and expanded acronyms on first prose use (recommendation strength: `strong`). |

### Step S6

- Checked: Round 1 made no additions or removals of `E-*`/`V-*` items and no changes to `- Scope-Paths:` or `- Item-Dependencies:`. Re-read the complete revised plan and confirmed zero stale wording (no `pubrun export`, no unfixed `_pyproject_declares_pubrun` reference, no unstructured `Q1`, no `pqcx6o` indirection, no legacy `.agents/workflows/` boilerplate) and zero blocking open questions. Ready to finalize (`Step S7`).

AW-REVIEW: DONE
