---
subject: 85bad-mux86
subject_type: ipd
---
<!-- aw-managed: review metadata lives in .aw/records/meta/85bad-mux86.jsonl; use aw show 85bad-mux86; agents read .aw/AGENT_QUICKSTART.md -->
# Review findings: ipd 85bad-mux86

## Round 1

### Proofreading

#### Changes
| Location | Old text summary | New text summary | Reason |
|---|---|---|---|
| `E-03` Expected outcome | Claimed `_build_rerun_command` returns a `List[str]` (`["./target/release/solver", "--iters", "100"]`) | Corrected to preserve `str` return type (`"./target/release/solver --iters 100"`, with `cd <cwd>` prefix when `cwd` is set) | Matches `src/pubrun/tui/widgets/actions.py::_build_rerun_command` (`-> str`) |
| `## Deferred / out of scope (with reason)` | Deferred `UC-10` and `UC-09` rows lacked durable carrier declarations | Added `Carrier-Declined:` for both rows | Satisfies `check.ipd-uncarried-obligation` |
| `## Approval and execution gate` | Brief gate without scope-fence justification, never-push, resolved-OQ prerequisite, or conditional runner/executor ownership | Full execution contract with resolved-OQ prerequisite, scope-fence justification (`--scope-reason`/`--scope-ack`), hard-MUST paste actual runner outputs, path-scoped `aw commit`, never-push, and conditional `aw ipd finalize` ownership | Satisfies plan-review S7 execution contract and technical writing standard reqs 5 and 7 |

#### Issues
| ID | Location | Ambiguity | Information needed | Recommended answer | Recommendation strength |
|---|---|---|---|---|---|

### Step T

- Checked: `.aw/records/plans/pending/20261128-a1128-usecase-03-85bad-mux86-complete-run-label-parity-and-tui-exec-rerun-and-bundle-acti.ipd.md` front matter, E-01..E-05, and `- Scope-Paths:`.
1. Yes — adds `label` shortcut to `pubrun.start()`/`pubrun.tracked_run()`, adds `PUBRUN_LABEL` env var, adds `run_label` to `pubrun status --json` and `status -i`/`-v`, and adds an `Export Share-Safe Bundle` action to TUI `ActionsPanel`.
2. Yes — touches share-safe bundle export (`pubrun.bundle.export.export_bundle`) vs unredacted raw archive warning in `ActionsPanel`.
3. No — five cohesive execution items in three task groups across seven Scope-Paths.
4. Yes — `- Scope-Paths:` lists `src/pubrun/config.py, src/pubrun/tracker.py, src/pubrun/status.py, src/pubrun/tui/widgets/actions.py, src/pubrun/tui/widgets/details.py, docs/api.md, tests/test_label_and_tui_parity.py`.
5. Yes — adds public config/env/JSON fields and touches share-safe bundle redaction UX.

Tier: `standard`

### Step R1

- Checked: `src/pubrun/config.py` (`_CORE_SHORTCUTS`, `_resolve_layers_with_anchor`), `src/pubrun/status.py` (`RunInfo`, `filter_runs`, `render_inspect`, `render_verbose_list`), `src/pubrun/tui/widgets/actions.py` (`_build_rerun_command`, `archive_selected_run`), `src/pubrun/tui/widgets/details.py` (`update_general_pane`), and `src/pubrun/bundle/export.py` (`export_bundle`).
- Verified: every cited symbol exists; caught and fixed `E-03`'s incorrect `List[str]` return-type description for `_build_rerun_command` (`PR-003`).

### Step R2

- Checked: `E-01`..`E-05` and `V-01`..`V-05` 1:1 mapping, dependency chain (`executed:58pox-xop41`, `E-02` depends on `E-01`, `E-04` depends on `E-01..E-02`, `E-05` depends on `E-01..E-04`), and concrete pasted evidence requirements. Fixed missing carrier declarations on deferred `UC-10`/`UC-09` (`PR-002`) and incomplete execution gate (`PR-001`).

### Step R3

- Checked: share-safe bundle export delegates to `pubrun.bundle.export.export_bundle` (which strips sensitive env vars), while raw local archive is explicitly labeled unredacted/not share-safe. `V-04` verifies secret stripping in the exported bundle.

### Step R4

- Checked: `label` / `PUBRUN_LABEL` follows the exact layer precedence of `group` / `PUBRUN_GROUP`, `docs/api.md` sync is included in `E-05`, and full `pytest` plus `tests/test_reconciliation_downstream_use_cases.py` is required in `V-05`.

### Step S5

- Checked: `## Open questions` (none), `## Deferred / out of scope (with reason)` (`UC-10` and `UC-09` now carry `Carrier-Declined:`), and findings `PR-001`..`PR-003` (all fixed in place, Low Remediation Risk). Zero blocking open questions remain.

### Findings

| ID | Severity | Scope | Area | Evidence | Finding | Remediation Risk | Decision | Resolution |
|---|---|---|---|---|---|---|---|---|
| PR-001 | LOW | UNDER-SCOPE | Plan Review S7 execution contract | `.aw/records/plans/pending/20261128-a1128-usecase-03-85bad-mux86-complete-run-label-parity-and-tui-exec-rerun-and-bundle-acti.ipd.md:143` (`## Approval and execution gate`) | Execution gate omitted scope-fence justification (`--scope-reason`/`--scope-ack`), explicit never-push rule, resolved-open-questions prerequisite, hard-MUST wording for pasting actual runner outputs, and conditional runner/executor ownership of `aw ipd finalize`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Expanded `## Approval and execution gate` with the full execution contract (recommendation strength: `very strong`). |
| PR-002 | MEDIUM | UNDER-SCOPE | `check.ipd-uncarried-obligation` | `.aw/records/plans/pending/20261128-a1128-usecase-03-85bad-mux86-complete-run-label-parity-and-tui-exec-rerun-and-bundle-acti.ipd.md:88-89` (`## Deferred / out of scope (with reason)`) | Deferred rows for `UC-10` and `UC-09` had no durable carrier declarations (`Carrier:`, `Carrier-Evidence:`, or `Carrier-Declined:`), which fails `aw ipd lint --phase review-finalize` with `check.ipd-uncarried-obligation`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Added `Carrier-Declined:` to both deferred rows; `aw ipd lint --phase review-finalize` exits `0` (recommendation strength: `very strong`). |
| PR-003 | MEDIUM | IN-SCOPE | Plan Review R1 / R2 | `.aw/records/plans/pending/20261128-a1128-usecase-03-85bad-mux86-complete-run-label-parity-and-tui-exec-rerun-and-bundle-acti.ipd.md:49` (`E-03`), `src/pubrun/tui/widgets/actions.py:63` (`_build_rerun_command`) | `E-03` stated `_build_rerun_command` returns `["./target/release/solver", "--iters", "100"]` (`List[str]`), whereas `src/pubrun/tui/widgets/actions.py::_build_rerun_command` returns a shell-quoted `str`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Updated `E-03` Expected outcome to preserve the `str` return type and specify the emitted shell command string (recommendation strength: `very strong`). |


## Round 2

### Step P

- Checked: the complete text of `.aw/records/plans/pending/20261128-a1128-usecase-03-85bad-mux86-complete-run-label-parity-and-tui-exec-rerun-and-bundle-acti.ipd.md` against `.aw/system/workflows/technical-writing/technical-writing.md` requirements 1 through 12 and `.aw/system/workflows/plan-review/steps/p-proofread.md`. The plan was tracked and unchanged (`git status --short` empty), so no pre-review snapshot commit was needed. `aw ipd lint --phase author --agent` exited `0` (`outcome: clean`, `findings: 0`) before edits. Added a Mermaid flowchart covering the six interacting modules (requirement 12(a)), expanded `Command-Line Interface (CLI)`, `Terminal User Interface (TUI)`, `Continuous Integration (CI)`, `Application Programming Interface (API)`, and `JavaScript Object Notation (JSON)` on first use, added a sibling overlap rule, structured the 5-point execution contract, and repaired `- Subject-Type: ipd` in the review record header.

### Proofreading

#### Changes
| Location | Old text summary | New text summary | Reason |
|---|---|---|---|
| Front matter (`- Scope-Paths:`) | Omitted `src/pubrun/__main__.py` and `tests/test_tui_widgets.py` | Added both files (`9` Scope-Paths, with `Size assessment: exception` and cohesion rationale) | PR-004, PR-005 |
| Goal | Unexpanded `TUI`, no Mermaid diagram | Expanded `CLI` and `TUI`, added Mermaid flowchart showing the six interacting modules | PR-008; Requirements 1 and 12(a) |
| Checklist header & E-01..E-05 | Omitted `Run.update_config`, `-F`/`--not-filter`, `__main__.py::_serialize_run_info`, terminal/markup sanitization, `BundleShareSafetyError` fail-closed/non-echo contract, `<output_dir>/bundles/` confinement, `tests/test_tui_widgets.py` toast updates, and `no-tui` import guard | Added sibling overlap rule and specified every missing contract detail across E-01..E-05 and Proposed changes | PR-004, PR-005, PR-006, PR-007; Requirements 5 and 6 |
| Required tests / validation & V-01..V-05 | Cited nonexistent `tests/test_tui_logic.py` and `tests/test_status_cli.py`; omitted `-p randomly` and three-platform `mypy` | Replaced with real test files, `-p randomly`, three-platform `mypy`, and concrete assertions matching E-01..E-05 | PR-007; Requirement 6 |
| Approval and execution gate | Single paragraph omitting `85bad-mux86` in `aw ipd finalize` | Structured 5-point execution contract with `Size assessment: exception` rationale | PR-008; Requirements 2 and 9 |

#### Issues
| ID | Location | Ambiguity | Information needed | Recommended answer | Recommendation strength |
|---|---|---|---|---|---|
| (none) | - | No unresolved ambiguities remain after in-place revisions. | None | None | very strong |

### Step T

- Checked: front matter (`- Kind: child`, `- Set: a1128-usecase`, `- Order: 3`, `- Item-Dependencies: executed:58pox-xop41`), nine Scope-Paths, five E-items across three task groups, and prerequisite `58pox-xop41`.

1. Yes: adds `label` shortcut to `pubrun.start()`/`pubrun.tracked_run()`, adds `PUBRUN_LABEL`, adds `"run_label"` to `pubrun status --json` (`_serialize_run_info`), and adds `#btn-export-bundle` to TUI `ActionsPanel`.
2. Yes: adds a share-safe bundle export action calling `pubrun.bundle.export.export_bundle` with fail-closed non-echoing `BundleShareSafetyError` handling and path confinement under `<output_dir>/bundles/`.
3. Yes, moderately: five E-items across nine files spanning config, tracker, status, CLI serialization, TUI actions/details, docs, and tests.
4. Yes: `- Scope-Paths:` lists all nine modified files explicitly.
5. Yes: touches public config/JSON contracts, `ActionsPanel` security-boundary notifications, and `details.py` `no-tui` import compatibility.

AW-TIER: standard

### Step R1

- Checked: independently verified every cited file, symbol, and existing test against the repository tree: `src/pubrun/config.py` (`_CORE_SHORTCUTS:87`, `PUBRUN_GROUP:354-356`, `_resolve_layers_with_anchor:323-416`); `src/pubrun/core.py` (`_valid_start_keys:240-249`, `start:281-315`); `src/pubrun/tracker.py` (`Run.__init__:706-716`, `.pubrun.lock` writer:1068-1079, `Run.update_config:1720-1725`, manifest builder:2482-2504); `src/pubrun/status.py` (`RunInfo:483,587,748,916,1315`, `filter_runs:1038-1150` including `not_filter_str:1111-1126`, `render_verbose_list:2726-2803`, `render_inspect:2806-2875`, `_sanitize_terminal_text:2768,2826`); `src/pubrun/__main__.py` (`_serialize_run_info:73-117`, `_run_rerun:737-773`); `src/pubrun/exec_wrapper/runner.py` (`run_label:219,245,470-471,780`, lock writer:585-620); `src/pubrun/tui/widgets/actions.py` (`_build_rerun_command:63-99`, `ActionsPanel.compose:254-311`, `on_button_pressed:381-440`, `archive_selected_run:482-530`); `src/pubrun/tui/widgets/details.py:10-27,309-470`; `src/pubrun/bundle/export.py` (`BundleShareSafetyError:81`, `BundleExportOptions:108`); `schemas/manifest.schema.json:421-426` (`run_label`); `src/pubrun/bundle/share_safety.py:204` (`"run_label"`); `docs/api.md:68-105,242-280`; `tests/test_tui_widgets.py:389-393,509,600,1794`; `tests/test_json_cli_output.py:226-285`; `ls tests/test_*.py` (confirming `tests/test_tui_logic.py` and `tests/test_status_cli.py` do not exist).
- Found: `PR-004`, `PR-005`, `PR-006`, `PR-007`, `PR-008`.

### Step R2

- Checked: `E-01`..`E-05` <-> `V-01`..`V-05` 1:1 bijection, updated `- Scope-Paths:` (9 files with `Size assessment: exception` and cohesion rationale), `- Item-Dependencies: executed:58pox-xop41`, deferred carriers (`Carrier-Declined` on both rows), runtime-demonstration reachability, and 5-point execution contract.

### Step R3

- Checked: full security and privacy rubric, focusing on E-04's `#btn-export-bundle` (`Export Share-Safe Bundle`) and user-supplied `run_label` display. Added explicit requirements for `<output_dir>/bundles/` path confinement with sanitized `safe_stem`, fail-closed non-echoing `BundleShareSafetyError` notification (finding count and rule IDs only, zero archive bytes written), lock-only run rejection, `_sanitize_terminal_text` in `status.py`, and `_sanitize_terminal_text` + `_escape_markup` in `details.py`.

### Step R4

- Checked: engineering rubric A (`Run.update_config` for `auto` mode `pubrun.start(label=...)`, `-f`/`-F` filter symmetry), C (reuse of `_CORE_SHORTCUTS`, `_serialize_run_info`, `export_bundle`), D (preserving `tests/test_tui_widgets.py` `#btn-archive-run` / `<output_dir>/archive/<run_id>.zip` and updating the two exact toast assertions; preserving `details.py` `no-tui` import guard; omitting `"run_label"` from `status --json` when unset), E (replaced nonexistent test paths with real test suites, `-p randomly`, and three-platform `mypy`), F (KISS, clear unredacted vs share-safe UX), right-sizing (5 focused items), and `Spec / documentation sync` (`docs/api.md`).

### Step R7

- Checked: Set `a1128-usecase` (`58pox-xop41` prerequisite `reviewed`) and overlapping TUI plans (`70vug-war37` E-02 and `82vut-gez48` E-03 edit `#lbl-archive-dest` in `actions.py`; `48cuf-zix64` and `72bop-ruw96` edit `details.py`). Added explicit sibling overlap rule in the checklist.

### Step S5

- Checked: `## Open questions` (none), `## Deferred / out of scope (with reason)` (both rows carry `Carrier-Declined:`), and Round 2 findings `PR-004`..`PR-008`. All five findings had Low remediation risk and were fixed in place; all decisions are reversible (`Reversible: yes`). Zero open or blocking questions remain for the human.

### Step S6

- Checked: Round 2 modified `- Scope-Paths:` (adding `src/pubrun/__main__.py` and `tests/test_tui_widgets.py`), which triggers a second pass per S6 rule 1. Second pass re-read the entire revised plan from top to bottom, swept for stale references (`tests/test_tui_logic.py`, `tests/test_status_cli.py`, "JSON serialization helpers" in `status.py`, unguarded `BundleShareSafetyError`, missing `update_config`), confirmed every `E-*` item aligns 1:1 with `Proposed changes`, `- Scope-Paths:`, and `V-*`, and confirmed no new findings or ambiguities remain. `aw ipd lint --phase review-finalize --agent` and `aw check plans` will be verified before committing.

AW-REVIEW: DONE

### Findings

| ID | Severity | Scope | Area | Evidence | Finding | Remediation Risk | Decision | Resolution |
|---|---|---|---|---|---|---|---|---|
| PR-004 | HIGH | UNDER-SCOPE | R1 / R2 Scope-Paths | `85bad-mux86:7,43`; `src/pubrun/__main__.py:73-117` (`_serialize_run_info`) | `pubrun status --json` serializes `RunInfo` in `src/pubrun/__main__.py::_serialize_run_info`, not in `src/pubrun/status.py`, and `src/pubrun/__main__.py` was missing from `- Scope-Paths:`, making E-02/V-02 unsatisfiable in scope. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Added `src/pubrun/__main__.py` to `- Scope-Paths:` and updated E-02, Proposed changes #2, Project conventions, and V-02 to name `src/pubrun/__main__.py::_serialize_run_info` emitting `"run_label"` conditionally when set. Recommendation strength: very strong. |
| PR-005 | HIGH | IN-SCOPE | R4 D Anti-regression & Scope-Paths | `85bad-mux86:7,55,85`; `tests/test_tui_widgets.py:389-393,509,600,1794` (`notes == [("Created archive: arch0001.zip", "information")]`) | Changing `ActionsPanel.archive_selected_run`'s toast message breaks two exact-equality assertions in `tests/test_tui_widgets.py` (lines 393 and 509), which was neither named nor included in `- Scope-Paths:`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Added `tests/test_tui_widgets.py` to `- Scope-Paths:`, updated E-04/E-05/V-04 to update those two assertions while preserving `#btn-archive-run` and `<output_dir>/archive/<run_id>.zip`, and added a sibling overlap rule for `70vug-war37`, `82vut-gez48`, `48cuf-zix64`, and `72bop-ruw96`. Recommendation strength: very strong. |
| PR-006 | HIGH | IN-SCOPE | R4 A/D Correctness & Sanitization | `src/pubrun/tracker.py:706-713,1720-1722` (`Run.update_config`); `src/pubrun/status.py:1111-1126` (`not_filter_str`), `2768,2826` (`_sanitize_terminal_text`); `src/pubrun/tui/widgets/details.py:10-27` | Omitting `Run.update_config` in `tracker.py` silently drops `pubrun.start(label=...)` on already-auto-started `auto`-mode runs; `filter_runs` also needs `-F`/`--not-filter` symmetry; user-controlled `run_label` needs `_sanitize_terminal_text` / `_escape_markup` sanitization and `details.py` must preserve its `no-tui` import guard. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Updated E-01 (`Run.update_config` + `auto`/`noauto` tests in V-01), E-02 (`-F`/`--not-filter` + `_sanitize_terminal_text`), and E-04 (sanitization + `no-tui` guard in `details.py`). Recommendation strength: very strong. |
| PR-007 | MEDIUM | IN-SCOPE | R1 / R3 / R2 Test paths & bundle security contract | `85bad-mux86:55,85,103`; `src/pubrun/tui/widgets/actions.py:381-391`; `src/pubrun/bundle/export.py:81-125`; `ls tests/test_*.py` | `Required tests / validation` cited nonexistent `tests/test_tui_logic.py` and `tests/test_status_cli.py` and omitted `-p randomly` and three-platform `mypy`; E-04's `#btn-export-bundle` omitted the no-run guard, lock-only rejection, `<output_dir>/bundles/` path confinement, and fail-closed non-echoing `BundleShareSafetyError` handling. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Replaced nonexistent test paths with the real suites plus `-p randomly` and three-platform `mypy`, and specified `#btn-export-bundle` guards, path confinement, and fail-closed non-echoing `BundleShareSafetyError` handling in E-04/V-04. Recommendation strength: strong. |
| PR-008 | MEDIUM | IN-SCOPE | Check P / Technical writing & review-record conformance | `85bad-mux86:30,38,43,55,148`; `20261129-a1128-usecase-03-85bad-mux86-...review.md:4,33` (`- Subject-Type: plan`); `technical-writing.md` reqs 1 and 12(a) | Round 1 review record used invalid `- Subject-Type: plan` (triggering `aw check plans` ERROR/WARNING) and omitted `AW-TIER:`/`### Decisions`/`### Step S6`; plan left acronyms unexpanded, lacked a Mermaid diagram for 6+ interacting components, and needed a structured gate with `Size assessment: exception` for 9 Scope-Paths. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Added Mermaid diagram, expanded acronyms on first use, structured the 5-point gate with `Size assessment: exception` rationale, repaired `- Subject-Type: ipd`, and appended conformant Round 2. Recommendation strength: strong. |

### Decisions

| ID | Question | Chosen | Alternatives considered | Basis | Reversible |
|---|---|---|---|---|---|
| D-1 | How should `pubrun status --json` serialize `"run_label"`? | Emit `"run_label"` conditionally in `src/pubrun/__main__.py::_serialize_run_info` only when set (matching `"group_id"` at lines 103-105) | Always emit `"run_label": null` | Preserves backward compatibility for unlabeled runs and matches `_serialize_run_info`'s convention for optional metadata (`group_id`, `scheduler`, `reconciliation`) | yes |
| D-2 | Should `85bad-mux86` stay a single child plan at 9 Scope-Paths (`Size assessment: exception`) or split? | Keep as one child plan with `Size assessment: exception` and cohesion rationale | Split `__main__.py` and `test_tui_widgets.py` ripple edits into a separate child | Those two paths are 1-line/2-line ripples required for E-02 and E-04 to validate atomically; splitting would break testability | yes |
| D-3 | Where should `#btn-export-bundle` write and how must it handle `BundleShareSafetyError`? | Write to `<output_dir>/bundles/<safe_stem>.pubrun-bundle.zip` with parent-dir confinement; catch `BundleShareSafetyError` fail-closed and notify finding count + rule IDs only (never raw values/paths) | Unconfined path or printing `str(exc)`/raw findings | Matches `archive_selected_run` confinement (`actions.py:494-502`) and bundle non-echo security contract (`docs/cli.md`) | yes |
