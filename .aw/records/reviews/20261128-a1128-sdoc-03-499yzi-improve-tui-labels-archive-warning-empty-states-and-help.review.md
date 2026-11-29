# Review findings: ipd 499yzi

- Subject-Id: 499yzi
- Subject-Type: ipd
- Reviewed-At: 2026-11-29
- Reviewer: OpenCode (Claude Opus 5.5)
- Verdict: APPROVE WITH REVISIONS APPLIED

## Round 1

### Step P

- Checked: the complete text of `.aw/records/plans/pending/20261128-a1128-sdoc-03-499yzi-improve-tui-labels-archive-warning-empty-states-and-help.ipd.md` against `.aw/system/workflows/technical-writing/technical-writing.md` requirements 1 through 12. The plan was tracked and unchanged (`git status --short` empty at HEAD `0b4e912`; last plan commit `d290b7b`), so no pre-review snapshot commit was needed. `aw ipd lint --phase author --agent` exited `0` (`outcome: clean`) before revision. Writing defects: the Goal was one sentence holding four deliverables (requirement 2); E-items packed several obligations into one "Expected outcome" sentence and gave approximate text ("e.g.", "a short note") instead of the text to ship (requirement 3); "unfinalized citation error is vague" did not say which condition the message covers. Requirement 12: the packages empty state is a choice among four messages, so a flowchart was added (12(b)); the other changes are independent strings (12(c)).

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

- Checked: whether the proposed text is true and whether it conflicts with sibling plans. In a direct `textual` 8.2.8 check, `Checkbox("Enable Auto Start on Import ([core].auto_start)")` rendered `Enable Auto Start on Import (.auto_start)` and `Static("Note: [imports].mode ...")` rendered `Note: .mode ...`, so the proposed labels would lose their keys (PR-001). The old `Standard` label idea "enables pubrun combined" overstated it: `combined` reads timestamps, it is not enabled by the mode (PR-006). The no-run Logs pane is blank at launch, not only after `clear()`, because `on_mount` never calls `clear()` (PR-009). `Tree.BINDINGS` maps `up`, `down`, `enter`; `Screen.BINDINGS` maps `tab`, `shift+tab`, so the help lines are true. Sibling plans `dri5dn`, `ogpfbh`, `ycln5u`, `yr2aww`, `9y3v5i`, `h3m06z`, and `15v5mh` edit the same widgets, and `dri5dn` E-03 and `ycln5u` E-01 propose nearly the same strings (PR-002). CI runs three `mypy` platforms and the full suite (PR-010).

### Step S5

- Checked: open questions (none in the plan), questions created by findings, and instruction conflicts. Every question was answerable from repository evidence and is recorded as a decision below. All decisions are reversible text choices. No finding is left `OPEN` or `DEFERRED`, and no human question was raised.

### Findings

| ID | Severity | Scope | Area | Evidence | Finding | Remediation Risk | Decision | Resolution |
|---|---|---|---|---|---|---|---|---|
| PR-001 | HIGH | IN-SCOPE | R4 markup | Direct `textual` 8.2.8 render: `Checkbox("... ([core].auto_start)")` shows `(.auto_start)`; `Static("[imports].mode ...")` shows `.mode` | The new labels and hints name `[core]`, `[imports]`, `[capture.*]`, and the no-match message repeats user text; as plain strings the keys vanish and `[/]` can raise `MarkupError`. The fix would ship text that is still wrong. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Markup rule in the checklist; every bracketed string is given as `rich.text.Text(...)`. Recommendation strength: strong. |
| PR-002 | MEDIUM | IN-SCOPE | R4 cross-plan overlap | `dri5dn` E-03 (`#lbl-archive-dest`), `ogpfbh` E-04, `ycln5u` E-01 and E-04, `yr2aww` E-01, `9y3v5i` E-01, `h3m06z` E-03/E-04, `15v5mh` E-04 | Seven pending plans edit the same widgets, two with nearly the same strings, so a later plan could duplicate a label or empty state. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Sibling overlap rule: read the code first, keep what shipped, add only what is missing. Recommendation strength: medium. |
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
| D-1 | Review tier for `499yzi` | `standard` | `simple` | Tier Q4 and Q5 yes; existing tests pin the changed strings | yes |
| D-2 | How to show an empty table | `Static` widget toggled by `display` | Placeholder `DataTable` row | Row-count tests in three suites; cursor selection | yes |
| D-3 | Keep or remove the `auto_start` checkbox | Keep, relabel as legacy | Remove or disable | `tests/test_tui_bugs.py` asserts it is saved; removal is a behavior change | yes |
| D-4 | Regex guidance form | `Static` hint | `Input` placeholder | Field is always filled on load | yes |
| D-5 | Should this plan depend on `dri5dn`, `ycln5u`, or `ogpfbh`? | No; overlap rule | Add `- Item-Dependencies:` edges | `ycln5u` depends on `executed:dri5dn` and `ogpfbh` on `executed:ll3flk`; a dependency would delay text fixes for unrelated work, and the runner isolates and revalidates each plan | yes |
| D-6 | Should the TUI docs change? | No | Edit `docs/cli.md` `pubrun ui` section | Docs describe tabs and options but quote none of the changed strings | yes |
| D-7 | Should an empty regex stop masking every value? | No; state the effect in the hint | Change save behavior | Behavior change outside a help-text plan; over-masking is fail-safe | yes |

### Step S6

- Checked: whether the review's edits need another pass. No `E-*` or `V-*` item was added or removed, and `- Item-Dependencies:` and `- Scope-Paths:` did not change. E-03 changed approach (placeholder rows to `Static` widgets) and E-04 gained `LogViewer.on_mount`, so another pass was required. I re-read the revised plan against R1 to R4, confirmed the three test names exist in `tests/test_tui_widgets.py`, checked that the flowchart uses the same messages and conditions as E-03, and swept for stale terms ("placeholder row", "e.g.", "finalized", `mypy src/pubrun/tui/`). No further findings. `aw ipd lint --phase review-finalize` reports `clean`.

AW-REVIEW: DONE
