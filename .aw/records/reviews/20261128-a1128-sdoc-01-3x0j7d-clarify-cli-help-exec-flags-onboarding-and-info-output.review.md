# Review findings: ipd 3x0j7d

- Subject-Id: 3x0j7d
- Subject-Type: ipd
- Reviewed-At: 2026-11-29
- Reviewer: OpenCode (Claude Opus 5.5)
- Verdict: APPROVE WITH REVISIONS APPLIED

## Round 1

### Step P

- Checked: the complete text of `.aw/records/plans/pending/20261128-a1128-sdoc-01-3x0j7d-clarify-cli-help-exec-flags-onboarding-and-info-output.ipd.md` against `.aw/system/workflows/technical-writing/technical-writing.md` requirements 1 through 12. The plan was tracked and unchanged (`git status --short` empty at HEAD `f0c5da1`; last plan commit `d290b7b`), so no pre-review snapshot commit was needed. `aw ipd lint --phase author --agent` exited `0` (`outcome: clean`) before revision. Writing defects: the Goal was one sentence holding four deliverables (requirement 2); the E-items described target text loosely ("a clear description", "a one-line note") instead of giving it (requirement 3); "effective `[console].capture_mode`" was ambiguous between the configured value and the value resolved for the `--info` process. Requirement 12: the four changes are independent text edits, so no diagram is needed (12(c)); the Goal now says so.

### Proofreading

#### Changes
| Location | Old text summary | New text summary | Reason |
|---|---|---|---|
| Goal | One sentence, four deliverables | Numbered list of four deliverables, plus the diagram decision | Requirements 2 and 12(c) |
| E-01 to E-04 | Loose target text in one long sentence per item | Exact help, onboarding, and `--info` strings; one obligation per sub-bullet; named tests | Requirements 2 and 3 |
| E-02 bench text | Inaccurate `--no-submit` and `--no-contribute` descriptions | Text derived from `_run_bench`, `_slurm_wait_and_contribute`, `_contribute` | Accuracy (PR-001) |
| E-04 | "effective capture_mode" | Configured value from `resolve_config`, not `resolve_console_mode` | Ambiguity (PR-003) |
| Deferred list | Three items, no carriers | Six items, each with a carrier | Lint `check.ipd-uncarried-obligation` (PR-011) |
| Gate | One-paragraph instruction | Five-point execution contract | S7 (PR-010) |

#### Issues
| Location | Issue | Disposition |
|---|---|---|
| E-02 | Help text stated behavior the code does not have | Fixed (PR-001, PR-002) |
| E-04 | Term "effective" could mean two different values | Fixed (PR-003) |
| Spec / documentation sync | Said N/A while `docs/cli.md` repeats every changed help string | Fixed (PR-006) |

### Step T

1. Yes. It adds a CLI choice (`pubrun exec --file-level sample_hash`) and changes user-visible help, onboarding, and `pubrun --info` output.
2. No. Text and one parser choice only; no security, privacy, or data-integrity surface.
3. No. Four execution items in two source files (`src/pubrun/__main__.py`, `src/pubrun/status.py`).
4. Yes. `- Scope-Paths:` is present. The review added `docs/cli.md` and `tests/test_status.py`.
5. No. Every change is reversible text; the parser change only widens accepted input.

AW-TIER: standard

### Step R1

- Checked: every cited symbol against the tree at HEAD `f0c5da1`: `src/pubrun/__main__.py` `_DIR_HELP` ("Override the output directory to scan ..."), `exec_parser` `--dir` (uses `_DIR_HELP`) and `--file-level` (choices `["none", "name", "stat", "realpath", "hash"]`), `diff_parser` `--wrap` / `--no-wrap` / `--max-length`, `bench_parser` `--no-contribute` ("Never offer or attempt GitHub publication.") and `--no-submit` ("Skip the end-of-run contribution offer entirely."), hidden `report_parser` description, the top-level epilog `Quick start:`, the bare-`pubrun` empty-state block, the `init` "Getting started:" block, and `_show_info` (banner `pubrun Hardware Diagnostics`, header `--- [ Invocation Details ] ---`); `src/pubrun/status.py::_NO_RUNS_GUIDANCE`; `src/pubrun/resources/default.toml` `[diff]` `wrap = true`, `max_string_length = 300`, `[console]` `capture_mode = "off"`; `src/pubrun/exec_wrapper/runner.py::run_exec` (`output_dir` becomes `core_ov["output_dir"]`, so `--dir` is the write target). Tests that assert the changed strings: `tests/test_cli.py` (`test_info_prints_system_info` asserts the old banner; the bare-`pubrun` and `init` tests assert `Quick start:` and `Getting started:`), `tests/test_cli_negative_paths.py` (asserts `Quick start:`), `tests/test_status.py` (asserts `No runs found.`, `import pubrun`, `pubrun init` from `render_short_list([])`), `tests/test_roots.py` (asserts `No runs found.`).

### Step R2

- Checked: whether a modest executor can perform each E-item and produce each V-item's evidence. The original E-items left the exact strings to the executor, so two executors would ship different text and the tests could not be written in advance (PR-008). E-04 did not say that `tests/test_cli.py::test_info_prints_system_info` asserts the old banner and must change (PR-004). V-03 ran `tests/test_status.py`, whose assertions E-03 affects, while the file was not in Scope-Paths (PR-005). Each item now names the file, the exact text, and the test to extend.

### Step R3

- Checked: safety of the new output. `pubrun --info` gains one config read through `pubrun.config.resolve_config`, which is read-only; E-04 requires a fallback line if it raises, so `--info` still never fails. No new secret or path is printed: `capture_mode` is an enum. All new strings are ASCII, matching the no-em-dash assertion in `tests/test_cli.py::test_pbr_exe_help_and_init_copy`.

### Step R4

- Checked: whether the proposed text is true. `pubrun bench --no-submit` returns before `_print_safe_file_block` and before `--prepare-submission` on the local path, but in the `--submit-file` path and in `_slurm_wait_and_contribute` it only reaches `_contribute(..., no_submit=True)` after the summary block is printed (PR-001). In `pubrun diff`, `--max-length` is ignored by `_fmt` when `wrap` is true, but `_render_table._cell` and `_summarize_change` truncate at `max_length` regardless of `wrap` (PR-002). `resolve_console_mode` applies the `[console].non_tty_mode` override of the current process, so printing it from `--info` would describe the `--info` process, not the user's script, and `import pubrun.full` forces the tee on regardless of `capture_mode` (PR-003). `docs/cli.md` repeats the `bench` rows, the `diff` rows, and the `--info` paragraph verbatim (PR-006). Plans `h3m06z`, `1vjfcg`, and `26vvpj` also add `sample_hash`, and `h3m06z` also edits `_show_info` (PR-007). CI runs `mypy` on three platforms (`.github/workflows/ci.yml`), not on two files (PR-009).

### Step S5

- Checked: open questions (none in the plan), questions created by findings, and instruction conflicts. Every question was answerable from repository evidence and is recorded as a decision below. All decisions are reversible text choices. No finding is left `OPEN` or `DEFERRED`, and no human question was raised.

### Findings

| ID | Severity | Scope | Area | Evidence | Finding | Remediation Risk | Decision | Resolution |
|---|---|---|---|---|---|---|---|---|
| PR-001 | MEDIUM | IN-SCOPE | R4 help accuracy | `src/pubrun/__main__.py::_run_bench` (`if no_submit:` returns before `_print_safe_file_block` and `prepare_submission`); `--submit-file` path and `_slurm_wait_and_contribute` call `_print_safe_file_block` then `_contribute(..., no_submit=...)` | The proposed `--no-submit` text ("suppresses both the summary block and GitHub publication offer") is true only for a local run, and it omitted that `--no-submit` also skips `--prepare-submission`. A help fix that is itself wrong repeats SD-02. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | E-02 gives exact text for both paths. Recommendation strength: strong. |
| PR-002 | MEDIUM | IN-SCOPE | R4 help accuracy | `src/pubrun/analysis/render.py::_fmt` (returns the full string when `wrap`); `_render_table._cell` and `_summarize_change` truncate at `max_length` unconditionally | The proposed `--max-length` text said it applies "in inline mode only with `--no-wrap`" and omitted that `--table` always truncates. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | E-02 `--max-length` text names both views. Recommendation strength: strong. |
| PR-003 | MEDIUM | IN-SCOPE | R4 ambiguity | `src/pubrun/capture/console.py::resolve_console_mode` (non-TTY override, `force_base`); `src/pubrun/_modes.py` `full` sets `force_console` | "Effective capture_mode" could mean the value resolved for the `--info` process, which is wrong when stdout is piped; the note also ignored the `full` mode. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | E-04 prints the configured value from `resolve_config`, with a fallback and a note that covers `full`. Recommendation strength: strong. |
| PR-004 | MEDIUM | IN-SCOPE | R2 affected tests | `tests/test_cli.py::test_info_prints_system_info` asserts `"pubrun Hardware Diagnostics"` | The banner rename breaks an existing test the plan did not name. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | E-04 updates that assertion. Recommendation strength: strong. |
| PR-005 | MEDIUM | UNDER-SCOPE | R2 scope | `tests/test_status.py` asserts `No runs found.`, `import pubrun`, `pubrun init` from `render_short_list([])`; `tests/test_roots.py` asserts `No runs found.` | E-03 changes `_NO_RUNS_GUIDANCE`, whose tests were outside Scope-Paths and outside the regression command. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | `tests/test_status.py` added to Scope-Paths; `tests/test_roots.py` added to the regression command; E-03 keeps the asserted phrases. Recommendation strength: strong. |
| PR-006 | MEDIUM | UNDER-SCOPE | R4 doc sync | `docs/cli.md` `pubrun bench` rows `--no-contribute` / `--no-submit`, `pubrun diff` rows `--wrap` / `--no-wrap` and `--max-length N`, the `pubrun --info` paragraph | The sync section said N/A, but `docs/cli.md` repeats every changed string, and AGENTS.md doc-sync discipline applies to changed CLI behavior. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | E-04 updates those rows; `docs/cli.md` added to Scope-Paths; `docs/functional_spec.md` carried by `cs3zg3`. Recommendation strength: strong. |
| PR-007 | MEDIUM | IN-SCOPE | R4 cross-plan overlap | `h3m06z` E-01 (`sample_hash`, `force_console` in `_show_info`); `1vjfcg` E-01; `26vvpj` E-02 | Four pending plans edit the same parser line, and `h3m06z` edits the same `_show_info` block. Whichever runs later could duplicate a change. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Sibling overlap rule in the checklist; E-04 places the new line after `force_console` if present. Recommendation strength: medium. |
| PR-008 | MEDIUM | IN-SCOPE | R2 executability | Original E-01 "a clear description of progressive levels"; E-03 "include `pubrun exec -- <command>`"; E-04 "a one-line note" | Target text was left to the executor, so the tests could not assert it in advance and onboarding wording could diverge across four surfaces. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Exact strings in E-01 to E-04, plus an ASCII-only text rule. Recommendation strength: medium. |
| PR-009 | MEDIUM | UNDER-SCOPE | R4 validation | `.github/workflows/ci.yml` runs `mypy`, `mypy --platform win32`, `mypy --platform darwin`, and `pytest tests/ -v -p randomly` | The plan ran `mypy` on two files and no full suite. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Required tests and V-04 use the CI commands. Recommendation strength: medium. |
| PR-010 | MEDIUM | UNDER-SCOPE | S7 execution contract | Original gate paragraph | The gate lacked never-push, the scope-fence wording, and conditional runner or executor ownership of the transition. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Five-point execution contract. Recommendation strength: strong. |
| PR-011 | LOW | IN-SCOPE | Lint obligation carriers | `check.ipd-uncarried-obligation` rule for deferred rows | Deferred items named no durable carrier. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Each deferred item names `Carrier` or `Carrier-Declined`. Recommendation strength: medium. |

### Decisions

| ID | Question | Chosen | Alternatives considered | Basis | Reversible |
|---|---|---|---|---|---|
| D-1 | Review tier for `3x0j7d` | `standard` | `complex` | Tier Q1 and Q4 yes, Q2, Q3, Q5 no | yes |
| D-2 | Which console mode should `pubrun --info` print? | Configured `[console].capture_mode` from `resolve_config` | Value from `resolve_console_mode` | That function applies the `--info` process's own non-TTY override | yes |
| D-3 | Should `--no-submit` behavior change to stop skipping `--prepare-submission`? | No; document the current behavior | Change the behavior | This is a help-text plan; Carrier-Declined recorded | yes |
| D-4 | Should `docs/cli.md` be edited here? | Yes, only rows this plan changes | Leave to `cs3zg3` | `cs3zg3` E-02 covers only `sample_hash` and reconciliation, not the `bench`, `diff`, or `--info` text | yes |
| D-5 | Should `docs/functional_spec.md` be edited here? | No; carried by `cs3zg3` | Edit here | `cs3zg3` E-02 already lists the `pubrun exec` synopsis | yes |
| D-6 | Should this plan depend on `h3m06z`? | No; overlap rule instead | Add `- Item-Dependencies: executed:h3m06z` | `h3m06z` depends on `executed:scycky`; a dependency would delay a Priority: high text fix for an unrelated feature | yes |
| D-7 | Should this plan edit `CHANGELOG.md`? | No; Carrier-Declined | Add an entry | Sibling `hs7ist` records the release-notes convention | yes |

### Step S6

- Checked: whether the review's edits need another pass. No `E-*` or `V-*` item was added or removed, and `- Item-Dependencies:` did not change. `- Scope-Paths:` changed (added `docs/cli.md` and `tests/test_status.py`), so another pass was required. I re-read the full revised plan against R1 to R4 and swept for stale terms ("effective" capture mode, `mypy src/pubrun/__main__.py`, "N/A for external docs", the old `--no-submit` wording, and every `E-0n` reference in Proposed changes, dependencies, and V-items). No further findings. `aw ipd lint --phase review-finalize` reports `conforming`.

AW-REVIEW: DONE
