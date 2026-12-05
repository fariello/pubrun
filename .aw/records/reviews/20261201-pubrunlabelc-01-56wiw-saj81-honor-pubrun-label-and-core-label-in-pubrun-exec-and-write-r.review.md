---
subject: 56wiw-saj81
subject_type: ipd
---
<!-- aw-managed: review metadata lives in .aw/records/meta/56wiw-saj81.jsonl; use aw show 56wiw-saj81; agents read .aw/AGENT_QUICKSTART.md -->
# Review findings: ipd 56wiw-saj81

## Round 1

### Step P

- Checked: `.aw/records/plans/pending/20261130-pubrunlabelc-01-56wiw-saj81-honor-pubrun-label-and-core-label-in-pubrun-exec-and-write-r.ipd.md` against `.aw/system/workflows/technical-writing/technical-writing.md` requirements 1 through 12 and `.aw/system/workflows/plan-review/steps/p-proofread.md`.
- Found: line 20 carried legacy `.agents/workflows/` fallback boilerplate; line 78 retained leftover scaffold placeholder text (`Add further leaves as - [ ] E-NEW <action> and run aw ipd sync to assign ids.`); line 177 contained two em dashes flagged by `IPD-C802`; and seven code citations in `E-01`, `E-02`, `E-04`, `## Project conventions discovered (Step 0)`, `## Findings`, and `OQ-01` omitted full `path::Symbol` anchors (`PR-005`). The Mermaid `flowchart TD` accurately matches the normative resolution and write path.

### Proofreading

#### Changes
| Location | Old text summary | New text summary | Reason |
|---|---|---|---|
| Line 20, line 78, line 177 | Legacy `.agents/workflows/` parenthetical; leftover `E-NEW` scaffold line; two em dashes on line 177 (`IPD-C802`) | Clean technical-writing standard pointer; removed leftover scaffold line; replaced em dashes with parentheses | `p-proofread.md` and technical writing Req 11 (`PR-005`) |
| `E-01`, `E-02`, `E-04`, `## Project conventions`, `## Findings`, `OQ-01` | Dotted or pathless symbol citations (`TestStatusLabelParity...`, `_show_tab`, `Run.__init__`, `load_default_config()`, `ConfigPanel.load_settings`, `pubrun.tracker._sanitize_run_label`) | Standardized all code citations to `path::Symbol` | `p-proofread.md` Section 11.1 (`PR-005`) |
| `- Scope:`, `- Scope-Paths:`, `E-05`, `## Proposed changes`, `## Deferred / out of scope`, `## Scope check`, `## Required tests / validation`, `## Spec / documentation sync`, `V-05`, gate clause 2 | Deferred `docs/manifest.md` `.pubrun.lock["run_label"]` to `Carrier: 49qur-map17` even though `49qur-map17` E-04 documents `run_label` as "in-process Python runs only" | Added `docs/manifest.md` to `- Scope-Paths:` (8 paths), `E-05`, dash check, and `V-05` to add or update the `.pubrun.lock` `run_label` row for both in-process Python and `pubrun exec` runs, and removed the inaccurate `Carrier: 49qur-map17` deferral | Prevents stale `docs/manifest.md` documentation regardless of execution order relative to `49qur-map17` (`PR-001`) |
| `E-01`, `V-01`, `V-02` | `--label` test used plain `"cli-label"` without exercising ANSI/control-character sanitization; lock-capture script omitted non-zero exit on timeout; two-run `[core].label` test omitted subdirectory or `run_id` isolation | Updated `--label` test to pass `"\x1b[31m  cli-label\nline2  \x1b[0m"` asserting `"cli-label line2"`, added non-zero timeout exit to lock-capture helper, specified distinct output subdirectory or `run_id` lookup for the second `[core].label` run, and synced `E-01`/`V-01`/`V-02` | Verifies `_sanitize_run_label` in `run_exec` and prevents flaky test lookups (`PR-002`) |
| `## Required tests / validation` command 4, `V-05` | Listed `mypy`, `mypy --platform win32`, and `mypy --platform darwin` (3 checks) | Added `mypy --python-version 3.10` and updated `V-05` to require four `Success` lines | Matches `.github/workflows/ci.yml` `typecheck` job Python 3.10 floor (`PR-003`) |
| `OQ-01`, `OQ-02` | Recorded `- Owner: none`; `OQ-02` cited `test_pubrun_label_env_api_precedence_and_sanitization` case 3 as proving `PUBRUN_LABEL` override even though case 3 unsets `PUBRUN_LABEL` first | Changed `- Owner:` to `plan author` on both questions and corrected `OQ-02` to cite `src/pubrun/config.py::_resolve_layers_with_anchor` and `src/pubrun/exec_wrapper/runner.py::run_exec` | `s5-questions.md` owner rule and `r1-references.md` accurate citation (`PR-004`) |

#### Issues
| ID | Location | Ambiguity | Information needed | Recommended answer | Recommendation strength |
|---|---|---|---|---|---|

### Step T

- Checked: `.aw/records/plans/pending/20261130-pubrunlabelc-01-56wiw-saj81-honor-pubrun-label-and-core-label-in-pubrun-exec-and-write-r.ipd.md` front matter, `E-01`..`E-05`, `- Scope-Paths:` (7 originally, 8 after adding `docs/manifest.md`), and graduated backlog item `38haw-sed13`.
1. Yes. Changes `pubrun exec` runtime behavior (`--label` precedence over `PUBRUN_LABEL` and `[core].label`), adds `run_label` to `.pubrun.lock` written by `pubrun exec`, and adds `[core].label = ""` to `src/pubrun/resources/default.toml`.
2. No. Does not touch redaction, leak sanitization, commits, worktree isolation, merges, or sandbox guards.
3. No. Contains 5 E-items across 3 task groups and 8 `Scope-Paths` focused on one cohesive feature (`- Size assessment: standard`).
4. Yes. `- Scope-Paths:` lists all modified files explicitly.
5. No. Adds an optional lock-file field and default empty string key; existing unlabeled runs and downstream lock readers remain backward compatible and cleanly reversible.

AW-TIER: standard

### Step R1

- Checked: `src/pubrun/exec_wrapper/runner.py` (`run_exec`, `_write_exec_lock_file`, `_ExecRunRecord`, lock write vs child spawn/wait timing), `src/pubrun/config.py` (`_CORE_SHORTCUTS`, `_resolve_layers_with_anchor`, `load_default_config`, `resolve_config`, `resolve_config_with_provenance`), `src/pubrun/tracker.py` (`_sanitize_run_label`, `Run.__init__`, `Run._write_lock_file`, `Run._merge_and_migrate`), `src/pubrun/status.py` (`RunInfo._load_from_lock`), `src/pubrun/tui/widgets/config.py` (`_ENV_KEY_LABELS`, `ConfigPanel.load_settings`), `src/pubrun/tui/app.py` (`#workspace-tabs`, `tab-config`), `src/pubrun/resources/default.toml` (`[core]`), `src/pubrun/__main__.py` (`exec_parser` `--label`/`--group`), `tests/test_label_and_tui_parity.py`, `tests/test_tui_widgets.py` (`_show_tab`), `tests/test_config.py`, `tests/test_cli.py`, `docs/cli.md`, `docs/configuration.md`, `docs/manifest.md#Lock File (.pubrun.lock)`, `CHANGELOG.md`, `.github/workflows/ci.yml` (`typecheck` job), backlog `38haw-sed13`, the three approved specs (`86faj-yaw73`, `86duv-tig80`, `33zuk-qeb71`), and cross-referenced pending plans `47zej-cuk99` and `49qur-map17`.
- Verified: every code symbol, test file, and approved spec resolves accurately, EXCEPT: (1) `56wiw-saj81` deferred `docs/manifest.md` to `49qur-map17`, whereas `49qur-map17` E-04 explicitly writes `run_label` as `"in-process Python runs only"` (`PR-001`), and (2) `OQ-02` cited `test_pubrun_label_env_api_precedence_and_sanitization` case 3 as precedent for blank `--label ""` overriding `PUBRUN_LABEL`, whereas case 3 calls `monkeypatch.delenv("PUBRUN_LABEL", raising=False)` first (`PR-004`).

### Step R2

- Checked: `aw ipd lint --phase author --agent` (clean, exit 0, 0 errors, 0 warnings, 4 info diagnostics: `IPD-Z602` and `IPD-C802`), 1:1 E/V bijection (`E-01`..`E-05` <-> `V-01`..`V-05`, `Highest E allocated: 05`), `- Scope-Paths:`, `- Item-Dependencies: none`, lock-capture child helper reachability (verified `runner.py:1039-1126` spawns child, writes `.pubrun.lock` atomically via `_atomic_json_write`, waits for child, and deletes `.pubrun.lock` only after child exits), CI `typecheck` commands, and S7 execution contract.
- Found: `## Required tests / validation` command 4 and `V-05` omitted `mypy --python-version 3.10` (`PR-003`); `E-01` lacked ANSI/control-char sanitization coverage, timeout exit code, and two-run manifest isolation (`PR-002`); and `E-05`/`V-05` omitted `docs/manifest.md` (`PR-001`). All fixed in place.

### Step R3

- Checked: security and privacy across `E-01`..`E-05` (full form), including ANSI and control-character sanitization of untrusted label values (`src/pubrun/tracker.py::_sanitize_run_label`), lock-file atomic write (`_atomic_json_write`), absence of shell invocation in tests (`subprocess.run` argv list), and TUI `Text(...)` rendering without markup injection.
- Found: `E-01` did not test ANSI/control-character sanitization on `pubrun exec` despite `E-02` wiring `_sanitize_run_label` (`PR-002`). Fixed in place.

### Step R4

- Checked: Engineering Rubric (A correctness/data integrity, C architecture/operability, D anti-regression/domain invariants, E testing/verification, F KISS/UX, right-sizing/conceptual density, and spec/documentation sync).
- Verified: adding `label = ""` to `src/pubrun/resources/default.toml` `[core]` breaks no existing test in `tests/test_config.py` or `tests/test_cli.py`, leaves `Run._merge_and_migrate` and `ConfigPanel.load_settings` clean when `PUBRUN_LABEL` is unset, and eliminates unknown-key drift. Confirmed 5 E-items across 3 task groups and 8 `Scope-Paths` stay within `IPD-Z603` right-sizing guidance. Fixed `PR-001`..`PR-005` in place.

### Step S5

- Checked: `## Open questions` (`OQ-01`, `OQ-02`), `## Deferred / out of scope (with reason)` (`Carrier: 47zej-cuk99` and `Carrier-Declined` for `--group` blank handling; removed inaccurate `Carrier: 49qur-map17` by fixing `docs/manifest.md` in `E-05`), and findings `PR-001`..`PR-005` (all Low Remediation Risk and fixed in place). Fixed `- Owner: none` -> `- Owner: plan author` on `OQ-01` and `OQ-02` (`PR-004`). Zero blocking open questions or human decisions remain.

### Findings

| ID | Severity | Scope | Area | Evidence | Finding | Remediation Risk | Decision | Resolution |
|---|---|---|---|---|---|---|---|---|
| PR-001 | MEDIUM | UNDER-SCOPE | `r4-engineering.md` Spec & documentation sync / `r1-references.md` | `.aw/records/plans/pending/20261130-pubrunlabelc-01-56wiw-saj81-honor-pubrun-label-and-core-label-in-pubrun-exec-and-write-r.ipd.md:127-128,156` vs `.aw/records/plans/pending/20261130-a1130-docs-05-49qur-map17-fix-manifest-reference-exec-run-shapes-lock-fields-and-fallb.ipd.md:67` (`E-04`) and `docs/manifest.md:700-711` | `56wiw-saj81` deferred documenting `.pubrun.lock["run_label"]` in `docs/manifest.md` to `Carrier: 49qur-map17`, claiming `49qur-map17` already adds the row. However, `49qur-map17` E-04 explicitly writes `run_label` as `"in-process Python runs only"`, which contradicts `56wiw-saj81` E-03 (`_write_exec_lock_file` writing `run_label`) and guarantees stale documentation regardless of execution order. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Added `docs/manifest.md` to `- Scope-Paths:` (8 paths), `## Scope`, `E-05`, `## Proposed changes`, `## Spec / documentation sync`, Required-tests command 6, and `V-05` to add or update the `.pubrun.lock` `run_label` row for both in-process Python and `pubrun exec` runs, and removed the inaccurate `Carrier: 49qur-map17` deferral (recommendation strength: `very strong`). |
| PR-002 | MEDIUM | UNDER-SCOPE | `r4-engineering.md` E Testing / `r3-security.md` | `.aw/records/plans/pending/20261130-pubrunlabelc-01-56wiw-saj81-honor-pubrun-label-and-core-label-in-pubrun-exec-and-write-r.ipd.md:40-51,56,166,180` (`E-01`, `E-02`, `OQ-01`, `V-01`) vs `src/pubrun/tracker.py:595-602` (`_sanitize_run_label`) | `E-01` omitted an ANSI/control-character sanitization test case for `run_exec` even though `E-02` wires `_sanitize_run_label` (and `OQ-01` explicitly chose sanitization over `.strip()`); the lock-capture child helper did not specify exiting non-zero on 10-second timeout; and the two-run `[core].label` test did not specify separate output subdirectories or `run_id` lookup. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Updated `E-01` (and synced `V-01`/`V-02`) so the `--label` beats `PUBRUN_LABEL` test passes `label="\x1b[31m  cli-label\nline2  \x1b[0m"` asserting `"cli-label line2"`, added non-zero timeout exit to the lock-capture helper, and specified distinct subdirectories or `run_id` lookup for the two-run `[core].label` test (recommendation strength: `strong`). |
| PR-003 | MEDIUM | UNDER-SCOPE | `r2-executability.md` / `r4-engineering.md` E Testing | `.aw/records/plans/pending/20261130-pubrunlabelc-01-56wiw-saj81-honor-pubrun-label-and-core-label-in-pubrun-exec-and-write-r.ipd.md:146,200` (`## Required tests / validation`, `V-05`) vs `.github/workflows/ci.yml:257-264` | `## Required tests / validation` command 4 and `V-05` ran `mypy`, `mypy --platform win32`, and `mypy --platform darwin`, omitting `mypy --python-version 3.10` required by `.github/workflows/ci.yml` (`typecheck` job). | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Added `mypy --python-version 3.10` to `## Required tests / validation` command 4 and updated `V-05` to require all four `mypy` `Success` lines (recommendation strength: `very strong`). |
| PR-004 | LOW | IN-SCOPE | `r1-references.md` / `s5-questions.md` | `.aw/records/plans/pending/20261130-pubrunlabelc-01-56wiw-saj81-honor-pubrun-label-and-core-label-in-pubrun-exec-and-write-r.ipd.md:161-174` (`OQ-01`, `OQ-02`) vs `tests/test_label_and_tui_parity.py:242-251` and `.aw/system/workflows/plan-review/steps/s5-questions.md:21` | Resolved open questions `OQ-01` and `OQ-02` recorded `- Owner: none` instead of `plan author`, and `OQ-02` cited `test_pubrun_label_env_api_precedence_and_sanitization` case 3 as precedent for blank `--label ""` overriding `PUBRUN_LABEL` even though case 3 calls `monkeypatch.delenv("PUBRUN_LABEL", raising=False)` first. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Set `- Owner: plan author` on `OQ-01` and `OQ-02`, and corrected `OQ-02` to cite `src/pubrun/config.py::_resolve_layers_with_anchor` and `src/pubrun/exec_wrapper/runner.py::run_exec` (clarifying that case 3 verifies blank omission with `PUBRUN_LABEL` unset) (recommendation strength: `strong`). |
| PR-005 | LOW | IN-SCOPE | `p-proofread.md` / `technical-writing.md` Reqs 1, 11 / `IPD-C802` | `.aw/records/plans/pending/20261130-pubrunlabelc-01-56wiw-saj81-honor-pubrun-label-and-core-label-in-pubrun-exec-and-write-r.ipd.md:20,45,47,58,70,78,83,96,166,177` | Line 20 carried legacy `.agents/workflows/` fallback boilerplate; line 78 retained leftover `E-NEW` scaffold placeholder text; line 177 carried two em dashes (`IPD-C802`); and seven code citations lacked full `path::Symbol` anchors. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Cleaned line 20, removed the leftover scaffold hint on line 78, replaced the two em dashes on line 177 with parentheses, and standardized all code citations to `path::Symbol` (recommendation strength: `strong`). |

### Step S6

- Checked: Round 1 added `docs/manifest.md` to `- Scope-Paths:` (`PR-001`), which triggers a Round 2 re-review pass per `steps/s6-rereview.md` rule 1.

AW-REVIEW: AGAIN

## Round 2

### Step P

- Checked: complete revised `.aw/records/plans/pending/20261130-pubrunlabelc-01-56wiw-saj81-honor-pubrun-label-and-core-label-in-pubrun-exec-and-write-r.ipd.md` against `.aw/system/workflows/technical-writing/technical-writing.md` and `steps/p-proofread.md`. Confirmed zero leftover scaffold text, zero em/en dashes, clean `path::Symbol` citations, and consistent wording across all sections.

### Step R1

- Checked: new `docs/manifest.md#Lock File (.pubrun.lock)` citation against `docs/manifest.md:700-711` and `49qur-map17` E-04, plus all updated `path::Symbol` citations in `E-01`, `E-02`, `E-04`, `## Project conventions`, `## Findings`, `OQ-01`, and `OQ-02`. Every citation resolves accurately.

### Step R2

- Checked: `- Scope-Paths:` (8 paths, within `IPD-Z603` guidance, matching gate clause 2 `"eight paths"`), `E-05` / `V-05` / Required-tests command 6 (`docs/manifest.md` included in dash check and `git diff` evidence), `E-01` / `V-01` / `V-02` synchronization for the updated `--label` precedence and sanitization test, and `aw ipd lint --phase review-finalize --agent` (clean, exit 0, 0 errors, 0 warnings).

### Step R3

- Checked: no new security or privacy concerns introduced by Round 1 edits; `E-01` now verifies ANSI/control-character sanitization in `pubrun exec`.

### Step R4

- Checked: complete cross-section sweep (`- Scope:`, `- Scope-Paths:`, `E-01`..`E-05`, `## Proposed changes`, `## Deferred / out of scope`, `## Scope check`, `## Required tests / validation`, `## Spec / documentation sync`, `OQ-01`..`OQ-02`, `V-01`..`V-05`, `## Approval and execution gate`). Zero stale references to `seven paths`, `three documents`, `three mypy`, `Carrier: 49qur-map17`, `Owner: none`, or `fails only on its lock assertion` remain.

### Step S5

- Checked: all Round 1 findings (`PR-001`..`PR-005`) remain `FIXED`, zero new findings arose, and zero blocking open questions remain.

### Findings

| ID | Severity | Scope | Area | Evidence | Finding | Remediation Risk | Decision | Resolution |
|---|---|---|---|---|---|---|---|---|

### Step S6

- Checked: Round 2 required zero further edits to the plan. Ready to finalize (`Step S7`).

AW-REVIEW: DONE
