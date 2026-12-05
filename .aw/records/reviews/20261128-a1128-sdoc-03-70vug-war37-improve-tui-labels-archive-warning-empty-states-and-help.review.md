---
subject: 70vug-war37
subject_type: ipd
---
<!-- aw-managed: review metadata lives in .aw/records/meta/70vug-war37.jsonl; use aw show 70vug-war37; agents read .aw/AGENT_QUICKSTART.md -->
# Review findings: ipd 70vug-war37

## Round 1

### Step P

- Checked: the complete text of `.aw/records/plans/pending/20261128-a1128-sdoc-03-70vug-war37-improve-tui-labels-archive-warning-empty-states-and-help.ipd.md` against `.aw/system/workflows/technical-writing/technical-writing.md` requirements 1 through 12. The plan was tracked and unchanged (`git status --short` empty at HEAD `0b4e912`; last plan commit `d290b7b`), so no pre-review snapshot commit was needed. `aw ipd lint --phase author --agent` exited `0` (`outcome: clean`) before revision. Writing defects: the Goal was one sentence holding four deliverables (requirement 2); E-items packed several obligations into one "Expected outcome" sentence and gave approximate text ("e.g.", "a short note") instead of the text to ship (requirement 3); "unfinalized citation error is vague" did not say which condition the message covers. Requirement 12: the packages empty state is a choice among four messages, so a flowchart was added (12(b)); the other changes are independent strings (12(c)).

### Proofreading

#### Changes
| Location | Old text summary | New text summary | Reason |
|---|---|---|---|
| Goal | One sentence, four deliverables | Numbered list per tab, plus a flowchart of the packages empty-state choice | Requirements 2 and 12(b) |
| E-01 to E-05 | One long expected-outcome sentence each, approximate strings | One obligation per sub-bullet; exact strings, ids, basis citations, and the existing tests each item changes | Requirements 2 and 3 |
| Checklist preamble | None | Sibling overlap rule, markup rule, ASCII text rule | PR-001, PR-002, PR-010 |
| Deferred list | "None" | Five items, each with a carrier | Lint `check.ipd-uncarried-obligation` (PR-011) |
| Gate | One-paragraph instruction | Five-point execution contract | S7 (PR-012) |

#### Issues
| Location | Issue | Disposition |
|---|---|---|
| E-01 labels | Bracketed keys in the proposed labels would vanish when rendered | Fixed (PR-001) |
| E-03 empty states | "Insert a single explanatory placeholder row" would break row-count tests | Fixed (PR-003) |
| E-02 citation text | "Unfinalized" did not name the actual condition | Fixed (PR-007) |

### Step T

1. No. No spec, CLI option, output format, file format, or configuration key changes; only TUI labels, hints, toasts, and help text.
2. No. No code that guards private data, commits, isolation, merges, or the sandbox. E-02 adds a warning about an existing unredacted archive but does not change what is archived.
3. No. Five execution items in one task group, all inside `src/pubrun/tui/` and its tests.
4. Yes. `- Scope-Paths:` lists five TUI modules and two test files.
5. Yes, narrowly. Existing tests assert exact TUI strings, table row counts, and log-pane lines that the plan changes; a careless change breaks them. Everything is reversible.

AW-TIER: standard

### Step R1

- Checked: every cited symbol against the tree at HEAD `0b4e912`: `src/pubrun/tui/widgets/config.py` (`_SELECT_OPTIONS["cfg-console-mode"]` labels `Off`, `Basic (Tee to log)`, `Standard`, `Deep`; `#cfg-auto-start` label `Enable Auto Start on Import ([core].auto_start)`; `#cfg-imports-mode-hint`; `#cfg-sensitive-regex` `Input` with no placeholder; `load_settings` fills it from `resolve_config()`; `save_settings` writes `[core].auto_start` always and `[imports].mode` when the select has a value), `src/pubrun/tui/widgets/actions.py` (`#lbl-archive-dest`; `on_button_pressed` has no `else` for an absent `rerun_command`; `Citations not available.`; `archive_selected_run` zips every regular file without redaction), `src/pubrun/tui/widgets/details.py` (`show_onboarding`, `update_packages_pane`, `update_subprocesses_pane`), `src/pubrun/tui/widgets/viewer.py` (`LogViewer.clear`, `display_run_logs`), `src/pubrun/tui/app.py` (`KeybindHelpModal.compose`, `on_mount` focuses `#runs-tree`, `action_refresh_all` calls `show_onboarding` and `LogViewer.clear`). Behavior sources: `pubrun._config_boot.resolve_import_mode` (`[imports].mode` wins within one file), `pubrun.capture.console` (`timestamped = self.mode in {"standard", "deep"}`), `src/pubrun/resources/default.toml` (`full` forces the tee; `deep` "currently same as standard"), `pubrun.exec_wrapper.runner` (`packages.capture_state = {"status": "suppressed", "detail": "non-Python exec wrapper"}`), `pubrun.capture.packages` (`mode == "off"` gives `{"status": "suppressed"}`), `docs/cli.md` `combined` and `bundle` sections.

### Step R2

- Checked: whether a modest executor can perform each item and produce each V-item's evidence. The original items left strings to the executor ("e.g.", "a short note"), so the tests could not be written in advance (PR-008). E-03's placeholder-row approach would change `DataTable.row_count` and `get_row_at(0)`, asserted in `tests/test_package_lifecycle.py`, `tests/test_timing_consumers.py`, and `tests/test_tui_widgets.py` (PR-003). E-02 and E-04 change strings that three existing tests assert, and the plan named none of them (PR-005). The regex `placeholder` in E-01 would never show, because `load_settings` always fills the field with the non-empty default pattern (PR-004). Each item now names the widget id, the exact text, and the tests to update.

### Step R3

- Checked: safety of the new text. E-02's archive warning is accurate: `archive_selected_run` copies run files unredacted, while `pubrun bundle` redacts every member. The regex hint states a real effect: `pubrun.capture.redaction.is_secret_key("PATH", {"redaction": {"sensitive_keys_regex": ""}})` returned `True` in a direct check, so an empty pattern masks every value. That is over-masking, not a leak, and is recorded as Carrier-Declined. E-03's no-match message repeats user-typed search text, which must be passed as `rich.text.Text` so `[/]` cannot crash the pane (PR-001).

### Step R4

- Checked: whether the proposed text is true and whether it conflicts with sibling plans. In a direct `textual` 8.2.8 check, `Checkbox("Enable Auto Start on Import ([core].auto_start)")` rendered `Enable Auto Start on Import (.auto_start)` and `Static("Note: [imports].mode ...")` rendered `Note: .mode ...`, so the proposed labels would lose their keys (PR-001). The old `Standard` label idea "enables pubrun combined" overstated it: `combined` reads timestamps, it is not enabled by the mode (PR-006). The no-run Logs pane is blank at launch, not only after `clear()`, because `on_mount` never calls `clear()` (PR-009). `Tree.BINDINGS` maps `up`, `down`, `enter`; `Screen.BINDINGS` maps `tab`, `shift+tab`, so the help lines are true. Sibling plans `82vut-gez48`, `85bad-mux86`, `48cuf-zix64`, `54ves-jes61`, `66jeq-rop67`, `72bop-ruw96`, and `94wej-gim89` edit the same widgets, and `82vut-gez48` E-03 and `48cuf-zix64` E-01 propose nearly the same strings (PR-002). CI runs three `mypy` platforms and the full suite (PR-010).

### Step S5

- Checked: open questions (none in the plan), questions created by findings, and instruction conflicts. Every question was answerable from repository evidence and is recorded as a decision below. All decisions are reversible text choices. No finding is left `OPEN` or `DEFERRED`, and no human question was raised.

### Findings

| ID | Severity | Scope | Area | Evidence | Finding | Remediation Risk | Decision | Resolution |
|---|---|---|---|---|---|---|---|---|
| PR-001 | HIGH | IN-SCOPE | R4 markup | Direct `textual` 8.2.8 render: `Checkbox("... ([core].auto_start)")` shows `(.auto_start)`; `Static("[imports].mode ...")` shows `.mode` | The new labels and hints name `[core]`, `[imports]`, `[capture.*]`, and the no-match message repeats user text; as plain strings the keys vanish and `[/]` can raise `MarkupError`. The fix would ship text that is still wrong. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Markup rule in the checklist; every bracketed string is given as `rich.text.Text(...)`. Recommendation strength: strong. |
| PR-002 | MEDIUM | IN-SCOPE | R4 cross-plan overlap | `82vut-gez48` E-03 (`#lbl-archive-dest`), `85bad-mux86` E-04, `48cuf-zix64` E-01 and E-04, `54ves-jes61` E-01, `66jeq-rop67` E-01, `72bop-ruw96` E-03/E-04, `94wej-gim89` E-04 | Seven pending plans edit the same widgets, two with nearly the same strings, so a later plan could duplicate a label or empty state. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Sibling overlap rule: read the code first, keep what shipped, add only what is missing. Recommendation strength: medium. |
| PR-003 | HIGH | IN-SCOPE | R2 affected tests | `tests/test_package_lifecycle.py` and `tests/test_timing_consumers.py` assert `row_count` and `get_row_at(0)` on `#packages-table` and `#subprocesses-table` | A placeholder row inside the `DataTable` changes row counts, can be selected by the row cursor, and would be filtered as data. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | E-03 uses `Static` empty-state widgets toggled by `display`; tables keep zero rows. Recommendation strength: strong. |
| PR-004 | MEDIUM | IN-SCOPE | R2 executability | `ConfigPanel.load_settings` sets `#cfg-sensitive-regex` from `resolve_config()`; default pattern in `src/pubrun/resources/default.toml` `[redaction]` is non-empty | An `Input` placeholder only shows when the field is empty, which it never is on load, so the hint would be invisible. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | E-01 uses a `Static` hint below the field. Recommendation strength: strong. |
| PR-005 | MEDIUM | IN-SCOPE | R2 affected tests | `test_copy_methods_without_manifest_reports_unavailable`, `test_refresh_all_clears_all_run_panels_when_last_run_is_removed` (two `== []` assertions), `test_target_path_imports_mode_regex_rejection_nondict_guard_and_sidebar_refresh` (`takes precedence`) | The plan changed strings that existing tests assert without naming them. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | E-02 and E-04 name the tests to update; E-01 keeps `takes precedence`. Recommendation strength: strong. |
| PR-006 | MEDIUM | IN-SCOPE | R4 accuracy | `pubrun.capture.console` `timestamped` set; `docs/cli.md` `combined` section | "Standard (Tee with UTC timestamps; enables pubrun combined)" implies the mode turns on a command; `combined` only needs the timestamps. "Deep (Currently same as Standard)" was accurate. The `full` import mode forcing capture was not mentioned. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | E-01 labels say "needed by pubrun combined" and add a `full`-mode hint. Recommendation strength: medium. |
| PR-007 | MEDIUM | IN-SCOPE | R4 accuracy | `ActionsPanel.display_run` leaves `raw_manifest = None` when the manifest is not a dict (lock-only run) | "Citations require a finalized manifest.json" did not tell the user which condition holds or what to do. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | E-02 message names the missing or unreadable manifest and when a run writes it. Recommendation strength: medium. |
| PR-008 | MEDIUM | IN-SCOPE | R2 executability | Original E-01 "e.g.", "a short note"; E-03 "informative status row" | Strings were left to the executor, so tests could not be written in advance and siblings could drift. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Exact text for every string. Recommendation strength: medium. |
| PR-009 | MEDIUM | UNDER-SCOPE | R4 completeness | `PubrunTUIApp.on_mount` calls `show_onboarding` but not `LogViewer.clear` | With no runs on disk the Logs tab is blank at launch; changing only `clear()` would miss the main case. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | E-04 also writes the hint in `LogViewer.on_mount`. Recommendation strength: medium. |
| PR-010 | MEDIUM | UNDER-SCOPE | R4 validation | `.github/workflows/ci.yml` runs `mypy`, `mypy --platform win32`, `mypy --platform darwin`, and `pytest tests/ -v -p randomly`; `tests/test_package_lifecycle.py`, `tests/test_timing_consumers.py` drive `RunDetailsView` | The plan ran `mypy src/pubrun/tui/` only and omitted the two other suites that drive the changed tables. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Required tests and V-05 use the CI commands and add both suites. Recommendation strength: medium. |
| PR-011 | LOW | IN-SCOPE | Lint obligation carriers | `check.ipd-uncarried-obligation`; review surfaced the empty-regex save behavior and sibling-owned archive and banner work | "Deferred: None" hid real adjacent work. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Five deferred items, each with `Carrier` or `Carrier-Declined`. Recommendation strength: medium. |
| PR-012 | MEDIUM | UNDER-SCOPE | S7 execution contract | Original gate paragraph | The gate lacked never-push, the scope-fence wording, and conditional runner or executor ownership of the transition. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Five-point execution contract. Recommendation strength: strong. |

### Decisions

| ID | Question | Chosen | Alternatives considered | Basis | Reversible |
|---|---|---|---|---|---|
| D-1 | Review tier for `70vug-war37` | `standard` | `simple` | Tier Q4 and Q5 yes; existing tests pin the changed strings | yes |
| D-2 | How to show an empty table | `Static` widget toggled by `display` | Placeholder `DataTable` row | Row-count tests in three suites; cursor selection | yes |
| D-3 | Keep or remove the `auto_start` checkbox | Keep, relabel as legacy | Remove or disable | `tests/test_tui_bugs.py` asserts it is saved; removal is a behavior change | yes |
| D-4 | Regex guidance form | `Static` hint | `Input` placeholder | Field is always filled on load | yes |
| D-5 | Should this plan depend on `82vut-gez48`, `48cuf-zix64`, or `85bad-mux86`? | No; overlap rule | Add `- Item-Dependencies:` edges | `48cuf-zix64` depends on `executed:82vut-gez48` and `85bad-mux86` on `executed:58pox-xop41`; a dependency would delay text fixes for unrelated work, and the runner isolates and revalidates each plan | yes |
| D-6 | Should the TUI docs change? | No | Edit `docs/cli.md` `pubrun ui` section | Docs describe tabs and options but quote none of the changed strings | yes |
| D-7 | Should an empty regex stop masking every value? | No; state the effect in the hint | Change save behavior | Behavior change outside a help-text plan; over-masking is fail-safe | yes |

### Step S6

- Checked: whether the review's edits need another pass. No `E-*` or `V-*` item was added or removed, and `- Item-Dependencies:` and `- Scope-Paths:` did not change. E-03 changed approach (placeholder rows to `Static` widgets) and E-04 gained `LogViewer.on_mount`, so another pass was required. I re-read the revised plan against R1 to R4, confirmed the three test names exist in `tests/test_tui_widgets.py`, checked that the flowchart uses the same messages and conditions as E-03, and swept for stale terms ("placeholder row", "e.g.", "finalized", `mypy src/pubrun/tui/`). No further findings. `aw ipd lint --phase review-finalize` reports `clean`.

AW-REVIEW: DONE


## Round 2

### Step P

- Checked: Complete text, front matter, Mermaid flowchart, `E-01`..`E-05`, `Project conventions`, `Findings`, `Proposed changes`, `Deferred / out of scope`, `Scope check`, `Required tests / validation`, `Spec / documentation sync`, `Open questions`, `V-01`..`V-05`, and `Approval and execution gate` of `.aw/records/plans/pending/20261128-a1128-sdoc-03-70vug-war37-improve-tui-labels-archive-warning-empty-states-and-help.ipd.md` against `.aw/system/workflows/technical-writing/technical-writing.md` requirements 1 through 12 and `.aw/system/workflows/plan-review/steps/p-proofread.md`. Confirmed the Goal flowchart matches E-03's four package empty-state branches and tightened optional-dependency import safety, lock-only stale-state hiding, `#cfg-advanced-note` container placement, and `LogViewer.on_mount` guard.

### Proofreading

#### Changes

| Location | Old text summary | New text summary | Reason |
|---|---|---|---|
| E-01 | Added `#cfg-advanced-note` "above `#config-buttons-container`" without specifying whether inside or outside `VerticalScroll` | Places `#cfg-advanced-note` (`classes="info-value"`) at the bottom of `VerticalScroll(classes="panel-card")` right after `#cfg-redact-argv` (above `#config-buttons-container`) | PR-014; Requirement 5 |
| E-03, E-05, V-03 | Required `Text(...)` in `details.py` without guarding `rich.text.Text` inside `try/except ImportError:`, and hid empty states only when no run was loaded | Requires importing `Text` inside `details.py`'s existing `try/except ImportError:` block (protecting the `no-tui` CI job), hides empty-state widgets on `not self.run_info or not isinstance(manifest, dict)` (covering lock-only runs), guards `isinstance(capture_state, dict)`, and adds lock-only-switch coverage | PR-013; Requirements 5 and 6 |
| E-04 | Wrote no-run hint unconditionally in `LogViewer.on_mount` | Guards `LogViewer.on_mount` hint write with `if self.run_dir is None:` | PR-014; Requirement 5 |

#### Issues

| ID | Location | Ambiguity | Information needed | Recommended answer | Recommendation strength |
|---|---|---|---|---|---|
| (none) | - | No unresolved ambiguities remain after in-place revisions. | None | None | very strong |

### Step T

1. No. No spec, CLI option, output format, file format, or configuration key changes; only TUI labels, hints, empty states, toasts, and help text.
2. No. Does not touch code guarding private data, commits, worktree isolation, merges to main, or the sandbox.
3. No. Five focused items in one task group inside `src/pubrun/tui/` and its tests.
4. Yes. `- Scope-Paths:` explicitly lists all 7 TUI and test files.
5. Yes, narrowly. A bare top-level `rich.text.Text` import in `details.py` breaks the `no-tui` CI job, and existing tests pin several strings and table row counts.

AW-TIER: standard

### Step R1

- Checked: Re-verified every cited symbol, widget ID, CSS rule, and test assertion directly against the tree: `src/pubrun/tui/widgets/config.py` (`_SELECT_OPTIONS:67-86`, `ConfigPanel.compose:198-239`, `load_settings:257-315`, `save_settings:323-408`), `src/pubrun/tui/widgets/actions.py` (`ActionsPanel.compose:254-311`, `display_run:312-360`, `on_button_pressed:381-450`), `src/pubrun/tui/widgets/details.py` (`try/except ImportError:10-27`, `compose:216-226`, `on_mount:227-244`, `show_onboarding:246-264`, `update_packages_pane:471-493`, `update_subprocesses_pane:494-508`), `src/pubrun/tui/widgets/viewer.py` (`compose:71-76`, `clear:78-89`, `display_run_logs:90-147`), `src/pubrun/tui/app.py` (`KeybindHelpModal.compose:35-56`, `PubrunTUIApp.on_mount:129-145`), `src/pubrun/tui/css/style.css` (`#dialog-container:256-260`, `DataTable:197-202`), `.github/workflows/ci.yml` (`no-tui:69-88`), and tests in `tests/test_tui_widgets.py` (`237-285`, `301`, `566-592`, `1794-1795`), `tests/test_tui.py`, and `tests/test_tui_bugs.py` (`294`, `318`, `344`, `699-738`).

### Step R2

- Checked: Ran `aw ipd lint --phase author --agent` (clean, 0 findings) before edits; verified 1:1 `E-01`..`E-05` -> `V-01`..`V-05` bijection, runtime-demonstration reachability, `- Scope-Paths:` completeness, `- Item-Dependencies: none`, and the 5-point execution contract. Caught missing `try/except ImportError:` guard for `rich.text.Text` in `details.py` and lock-only-run stale-state gap (PR-013), plus `#cfg-advanced-note` container placement and `LogViewer.on_mount` guard (PR-014).

### Step R3

- Checked: Full security and privacy rubric. E-02 warns accurately that `Archive Run (ZIP)` is unredacted and points to `pubrun bundle`. E-03 uses `rich.text.Text` for user-typed search text so markup injection (`[/]`) renders literally, while keeping `details.py` safe to import without `rich` (PR-013). `LogViewer` uses `RichLog` (`markup=False` default) and preserves all symlink/containment guards.

### Step R4

- Checked: Engineering rubric across E-01..E-05. Verified `details.py:10-27` guards `textual`/`rich` imports for the `no-tui` CI job (PR-013), verified `update_packages_pane`/`update_subprocesses_pane` early-return behavior on lock-only runs (`manifest is None`) and malformed `capture_state` (PR-013), verified `KeybindHelpModal` line lengths (36-48 chars) fit cleanly in `#dialog-container` (`width: 60`), verified `#lbl-archive-dest` contains no `[` markup chars, and verified `#cfg-advanced-note` inside `VerticalScroll(classes="panel-card")` preserves button-bar space on small terminals (PR-014). Verified right-sizing and `Spec / documentation sync`.

### Step R7

- Checked: Cross-plan consistency across Set `a1128-sdoc` (`76meq-yoq11`, `41kuk-qad81`, `13pah-toz62`, `70vug-war37`, `74jof-kof57`). Onboarding wording (`pubrun exec -- <command>`) matches `41kuk-qad81` E-03; `70vug-war37` has no prerequisite plans and feeds `74jof-kof57` (Order 04). Sibling overlap rule covers all cross-Set TUI plans (`82vut-gez48`, `85bad-mux86`, `48cuf-zix64`, `54ves-jes61`, `66jeq-rop67`, `72bop-ruw96`, `94wej-gim89`).

### Step S5

- Checked: Open questions (none), all Round 2 findings (`PR-013`, `PR-014`), and carrier obligations on all Deferred items. Both findings had Low remediation risk and were fixed in place; all decisions are reversible (`Reversible: yes`). Zero open or blocking questions remain for the human.

### Findings

| ID | Severity | Scope | Area | Evidence | Finding | Remediation Risk | Decision | Resolution |
|---|---|---|---|---|---|---|---|---|
| PR-013 | HIGH | IN-SCOPE | R4/R2 E-03 `no-tui` import safety & lock-only state | `src/pubrun/tui/widgets/details.py:10-27,471-508`; `.github/workflows/ci.yml:69-88` (`no-tui` job); `70vug-war37:66,96-101` | `details.py` does not import `rich.text.Text` yet and must stay importable without `textual`/`rich` in the `no-tui` CI job; a bare top-level `from rich.text import Text` would fail `no-tui` CI. Also, hiding `#pkg-empty-state`/`#sub-empty-state` only when `self.run_info is None` leaves a previous run's empty-state banner visible when switching to a lock-only running run (`manifest is None`), and `packages.capture_state` was read without guarding `isinstance(capture_state, dict)`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Updated E-03 to import `from rich.text import Text` inside `details.py`'s existing `try/except ImportError:` block (with a fallback), hide both empty-state widgets on `not self.run_info or not isinstance(manifest, dict)`, guard `isinstance(capture_state, dict)`, and added lock-only-switch coverage in E-05 and V-03. Recommendation strength: strong. |
| PR-014 | LOW | IN-SCOPE | R4/R2 E-01 placement & E-04 guard | `src/pubrun/tui/widgets/config.py:198-239`; `src/pubrun/tui/widgets/viewer.py:78-95`; `70vug-war37:79,108` | E-01 did not specify whether `#cfg-advanced-note` sits inside `VerticalScroll(classes="panel-card")` or outside it above `#config-buttons-container`, and E-04 wrote the no-run hint unconditionally in `LogViewer.on_mount` without guarding `if self.run_dir is None:`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Placed `#cfg-advanced-note` inside `VerticalScroll(classes="panel-card")` right after `#cfg-redact-argv` (above `#config-buttons-container`) and guarded `LogViewer.on_mount` with `if self.run_dir is None:`. Recommendation strength: medium. |

### Decisions

| ID | Question | Chosen | Alternatives considered | Basis | Reversible |
|---|---|---|---|---|---|
| D-8 | How to import `rich.text.Text` in `details.py` | Inside the existing `try/except ImportError:` block with a fallback | Bare top-level import or `rich_escape` only | Preserves `no-tui` CI importability (`.github/workflows/ci.yml:69-88`) while keeping literal `Text` rendering | yes |
| D-9 | Where to place `#cfg-advanced-note` in `ConfigPanel.compose` | Inside `VerticalScroll(classes="panel-card")` after `#cfg-redact-argv` | Outside `VerticalScroll` above `#config-buttons-container` | Scrolls with the form so small terminals keep vertical room for buttons | yes |

### Step S6

- Checked: Whether Round 2 edits require another pass. No `E-*` or `V-*` items were added or removed, `- Scope-Paths:` and `- Item-Dependencies:` did not change, both Round 2 findings are `FIXED` and swept into E-05 and V-03, and `aw ipd lint --phase review-finalize --agent` will be verified before committing.

AW-REVIEW: DONE
