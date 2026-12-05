---
subject: 41kuk-qad81
subject_type: ipd
---
<!-- aw-managed: review metadata lives in .aw/records/meta/41kuk-qad81.jsonl; use aw show 41kuk-qad81; agents read .aw/AGENT_QUICKSTART.md -->
# Review findings: ipd 41kuk-qad81

## Round 1

### Step P

- Checked: the complete text of `.aw/records/plans/pending/20261128-a1128-sdoc-01-41kuk-qad81-clarify-cli-help-exec-flags-onboarding-and-info-output.ipd.md` against `.aw/system/workflows/technical-writing/technical-writing.md` requirements 1 through 12. The plan was tracked and unchanged (`git status --short` empty at HEAD `f0c5da1`; last plan commit `d290b7b`), so no pre-review snapshot commit was needed. `aw ipd lint --phase author --agent` exited `0` (`outcome: clean`) before revision. Writing defects: the Goal was one sentence holding four deliverables (requirement 2); the E-items described target text loosely ("a clear description", "a one-line note") instead of giving it (requirement 3); "effective `[console].capture_mode`" was ambiguous between the configured value and the value resolved for the `--info` process. Requirement 12: the four changes are independent text edits, so no diagram is needed (12(c)); the Goal now says so.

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

- Checked: whether the proposed text is true. `pubrun bench --no-submit` returns before `_print_safe_file_block` and before `--prepare-submission` on the local path, but in the `--submit-file` path and in `_slurm_wait_and_contribute` it only reaches `_contribute(..., no_submit=True)` after the summary block is printed (PR-001). In `pubrun diff`, `--max-length` is ignored by `_fmt` when `wrap` is true, but `_render_table._cell` and `_summarize_change` truncate at `max_length` regardless of `wrap` (PR-002). `resolve_console_mode` applies the `[console].non_tty_mode` override of the current process, so printing it from `--info` would describe the `--info` process, not the user's script, and `import pubrun.full` forces the tee on regardless of `capture_mode` (PR-003). `docs/cli.md` repeats the `bench` rows, the `diff` rows, and the `--info` paragraph verbatim (PR-006). Plans `72bop-ruw96`, `68wih-fot15`, and `93suc-fig51` also add `sample_hash`, and `72bop-ruw96` also edits `_show_info` (PR-007). CI runs `mypy` on three platforms (`.github/workflows/ci.yml`), not on two files (PR-009).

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
| PR-006 | MEDIUM | UNDER-SCOPE | R4 doc sync | `docs/cli.md` `pubrun bench` rows `--no-contribute` / `--no-submit`, `pubrun diff` rows `--wrap` / `--no-wrap` and `--max-length N`, the `pubrun --info` paragraph | The sync section said N/A, but `docs/cli.md` repeats every changed string, and AGENTS.md doc-sync discipline applies to changed CLI behavior. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | E-04 updates those rows; `docs/cli.md` added to Scope-Paths; `docs/functional_spec.md` carried by `96dof-muv52`. Recommendation strength: strong. |
| PR-007 | MEDIUM | IN-SCOPE | R4 cross-plan overlap | `72bop-ruw96` E-01 (`sample_hash`, `force_console` in `_show_info`); `68wih-fot15` E-01; `93suc-fig51` E-02 | Four pending plans edit the same parser line, and `72bop-ruw96` edits the same `_show_info` block. Whichever runs later could duplicate a change. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Sibling overlap rule in the checklist; E-04 places the new line after `force_console` if present. Recommendation strength: medium. |
| PR-008 | MEDIUM | IN-SCOPE | R2 executability | Original E-01 "a clear description of progressive levels"; E-03 "include `pubrun exec -- <command>`"; E-04 "a one-line note" | Target text was left to the executor, so the tests could not assert it in advance and onboarding wording could diverge across four surfaces. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Exact strings in E-01 to E-04, plus an ASCII-only text rule. Recommendation strength: medium. |
| PR-009 | MEDIUM | UNDER-SCOPE | R4 validation | `.github/workflows/ci.yml` runs `mypy`, `mypy --platform win32`, `mypy --platform darwin`, and `pytest tests/ -v -p randomly` | The plan ran `mypy` on two files and no full suite. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Required tests and V-04 use the CI commands. Recommendation strength: medium. |
| PR-010 | MEDIUM | UNDER-SCOPE | S7 execution contract | Original gate paragraph | The gate lacked never-push, the scope-fence wording, and conditional runner or executor ownership of the transition. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Five-point execution contract. Recommendation strength: strong. |
| PR-011 | LOW | IN-SCOPE | Lint obligation carriers | `check.ipd-uncarried-obligation` rule for deferred rows | Deferred items named no durable carrier. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Each deferred item names `Carrier` or `Carrier-Declined`. Recommendation strength: medium. |

### Decisions

| ID | Question | Chosen | Alternatives considered | Basis | Reversible |
|---|---|---|---|---|---|
| D-1 | Review tier for `41kuk-qad81` | `standard` | `complex` | Tier Q1 and Q4 yes, Q2, Q3, Q5 no | yes |
| D-2 | Which console mode should `pubrun --info` print? | Configured `[console].capture_mode` from `resolve_config` | Value from `resolve_console_mode` | That function applies the `--info` process's own non-TTY override | yes |
| D-3 | Should `--no-submit` behavior change to stop skipping `--prepare-submission`? | No; document the current behavior | Change the behavior | This is a help-text plan; Carrier-Declined recorded | yes |
| D-4 | Should `docs/cli.md` be edited here? | Yes, only rows this plan changes | Leave to `96dof-muv52` | `96dof-muv52` E-02 covers only `sample_hash` and reconciliation, not the `bench`, `diff`, or `--info` text | yes |
| D-5 | Should `docs/functional_spec.md` be edited here? | No; carried by `96dof-muv52` | Edit here | `96dof-muv52` E-02 already lists the `pubrun exec` synopsis | yes |
| D-6 | Should this plan depend on `72bop-ruw96`? | No; overlap rule instead | Add `- Item-Dependencies: executed:72bop-ruw96` | `72bop-ruw96` depends on `executed:53yep-dov19`; a dependency would delay a Priority: high text fix for an unrelated feature | yes |
| D-7 | Should this plan edit `CHANGELOG.md`? | No; Carrier-Declined | Add an entry | Sibling `69puy-fex94` records the release-notes convention | yes |

### Step S6

- Checked: whether the review's edits need another pass. No `E-*` or `V-*` item was added or removed, and `- Item-Dependencies:` did not change. `- Scope-Paths:` changed (added `docs/cli.md` and `tests/test_status.py`), so another pass was required. I re-read the full revised plan against R1 to R4 and swept for stale terms ("effective" capture mode, `mypy src/pubrun/__main__.py`, "N/A for external docs", the old `--no-submit` wording, and every `E-0n` reference in Proposed changes, dependencies, and V-items). No further findings. `aw ipd lint --phase review-finalize` reports `conforming`.

AW-REVIEW: DONE


## Round 2

### Step P

- Checked: Complete text, front matter, `E-01`..`E-04`, `Project conventions`, `Findings`, `Proposed changes`, `Deferred / out of scope`, `Scope check`, `Required tests / validation`, `Spec / documentation sync`, `Open questions`, `V-01`..`V-04`, and `Approval and execution gate` of `.aw/records/plans/pending/20261128-a1128-sdoc-01-41kuk-qad81-clarify-cli-help-exec-flags-onboarding-and-info-output.ipd.md` against `.aw/system/workflows/technical-writing/technical-writing.md` requirements 1 through 12 and `.aw/system/workflows/plan-review/steps/p-proofread.md`. Confirmed technical writing quality is strong, requirement 12(c) justifies no diagram for four independent text/parser edits, and tightened two executability/robustness details in E-01, E-04, and V-04.

### Proofreading

#### Changes

| Location | Old text summary | New text summary | Reason |
|---|---|---|---|
| E-01 | Asserted `"where the new run folder is written"` in `pubrun exec --help` without collapsing whitespace | Collapses whitespace in `stdout` before matching multi-word help phrase (consistent with E-02) | PR-013; Requirement 6 |
| E-04, V-04 | Used `resolve_config().get("console", {}).get(...)` without inner `try`/`except` or `_section`, and did not check ASCII/no-dash rule in V-04 | Uses `pubrun.config._section(pubrun.config.resolve_config(), "console").get("capture_mode", "off")` inside its own inner `try`/`except Exception:`, and adds a portable Python ASCII/no-dash check over added lines in V-04 plus the subtitle assertion | PR-012; Requirements 5 and 6 |

#### Issues

| ID | Location | Ambiguity | Information needed | Recommended answer | Recommendation strength |
|---|---|---|---|---|---|
| (none) | - | No unresolved ambiguities remain after in-place revisions. | None | None | very strong |

### Step T

1. Yes. Adds `sample_hash` to `pubrun exec --file-level` choices and updates user-visible CLI help, onboarding, and `pubrun --info` text.
2. No. Does not touch code guarding private data, commits, worktree isolation, merges to main, or the sandbox.
3. No. Four focused items across two source files (`src/pubrun/__main__.py`, `src/pubrun/status.py`), one doc (`docs/cli.md`), and four test files.
4. Yes. `- Scope-Paths:` explicitly lists all 7 files.
5. No. Pure text and additive parser choice; easily reversible.

AW-TIER: standard

### Step R1

- Checked: Re-verified every cited symbol, parser option, doc row, test assertion, and sibling plan directly against the tree: `src/pubrun/__main__.py` (`_show_info:4518-4557`, top-level `parser` epilog:4936-4941, `_DIR_HELP:4964`, `bench_parser` `--no-contribute`:5117 / `--no-submit`:5125, `diff_parser` `--wrap`/`--no-wrap`/`--max-length`:5327-5330, `report_parser`:5407-5426, `exec_parser` `--dir`:5527 / `--file-level`:5533, `init` guidance:6190-6201, bare-`pubrun` empty state:6247-6270, `_run_bench` and `_slurm_wait_and_contribute`:2915-3213), `src/pubrun/exec_wrapper/runner.py:653,713-714,838,851` (confirmed no secondary `file_level` allowlist rejects `sample_hash`), `src/pubrun/status.py::_NO_RUNS_GUIDANCE:1916-1920`, `src/pubrun/analysis/render.py` (`_fmt:171`, `_summarize_change:728`, `_render_table:769`), `docs/cli.md` (`bench`:410,414; `diff`:637-638; `exec`:696; `--info`:1209-1215), `tests/test_cli.py` (`test_report_help:60`, `test_diff_help:69`, `test_info_prints_system_info:112`, `test_pbr_exe_help_and_init_copy:2425`), `tests/test_exec_cli.py`, `tests/test_cli_negative_paths.py`, `tests/test_status.py:1681-1703`, `tests/test_roots.py:505-516`, and sibling plans `76meq-yoq11`, `13pah-toz62`, `70vug-war37`, `74jof-kof57`, `72bop-ruw96`, `96dof-muv52`, `93suc-fig51`, `68wih-fot15`. Confirmed `tests/test_cli.py:114` is the only test in the repo asserting `"pubrun Hardware Diagnostics"` and no test asserts `"Invocation Details"`.

### Step R2

- Checked: Ran `aw ipd lint --phase author --agent` (clean, 0 findings) before edits; verified 1:1 `E-01`..`E-04` -> `V-01`..`V-04` bijection, runtime-demonstration reachability, `- Scope-Paths:` completeness, `- Item-Dependencies: none`, and the 5-point execution contract. Caught missing whitespace-collapse instruction in E-01 `--help` assertion (PR-013) and missing ASCII/no-dash verification and subtitle check in V-04 (PR-012).

### Step R3

- Checked: Full security and privacy rubric. `pubrun --info` adds one read-only config lookup (`pubrun.config.resolve_config`) printing only the `capture_mode` enum (no paths, usernames, hostnames, or secrets). Hardened E-04 to wrap config lookup in its own inner `try/except Exception:` and use `pubrun.config._section(...)` so a malformed or unreadable `.pubrun.toml` cannot suppress `signal_hooks`/`env override` or raise `AttributeError` (PR-012).

### Step R4

- Checked: Engineering rubric across E-01..E-04. Verified `_run_bench` (`--no-submit` local vs `--submit-file` vs Slurm wait), `analysis/render.py` (`_fmt` vs `_render_table` vs `_summarize_change`), `runner.py` (`file_level="sample_hash"` passthrough), `docs/cli.md` row alignment, and `tests/test_cli.py:2438` (`test_pbr_exe_help_and_init_copy` no-em-dash check). Verified right-sizing (4 focused items) and truthful `Spec / documentation sync`.

### Step R7

- Checked: Cross-plan consistency across Set `a1128-sdoc` (`76meq-yoq11`, `41kuk-qad81`, `13pah-toz62`, `70vug-war37`, `74jof-kof57`) and overlapping plans (`72bop-ruw96`, `68wih-fot15`, `93suc-fig51`, `96dof-muv52`). Verified `13pah-toz62` depends on `executed:41kuk-qad81` and reuses `41kuk-qad81`'s `pubrun exec -- <command>` onboarding wording, `74jof-kof57` depends on `executed:41kuk-qad81`, and the sibling overlap rule accurately coordinates `--file-level sample_hash` and `72bop-ruw96`'s `force_console` line in `_show_info`.

### Step S5

- Checked: Open questions (none), all Round 2 findings (`PR-012`, `PR-013`), and carrier obligations on all Deferred items. Both findings had Low remediation risk and were fixed in place; all decisions are reversible (`Reversible: yes`). Zero open or blocking questions remain for the human.

### Findings

| ID | Severity | Scope | Area | Evidence | Finding | Remediation Risk | Decision | Resolution |
|---|---|---|---|---|---|---|---|---|
| PR-012 | MEDIUM | IN-SCOPE | R4/R2 E-04 error isolation & verification | `src/pubrun/__main__.py::_show_info:4529-4550`; `src/pubrun/config.py::_section:90`; `41kuk-qad81:83,174` | E-04 read `resolve_config().get("console", {}).get("capture_mode", "off")` without specifying an inner `try/except Exception:` inside `_show_info`'s enclosing `try` block or using `pubrun.config._section(...)`, so a config error would skip `signal_hooks`/`env override` and a malformed non-dict `[console]` would raise `AttributeError`. V-04 also omitted checking the ASCII-only / no-em-en-dash rule on changed lines of `docs/cli.md` and CLI strings and omitted the live-probe subtitle check. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Updated E-04 to use `pubrun.config._section(pubrun.config.resolve_config(), "console").get("capture_mode", "off")` inside its own inner `try/except Exception:`, and updated V-04 to verify the live-probe subtitle and run a portable Python ASCII/no-dash check over added lines of `docs/cli.md`, `src/pubrun/__main__.py`, and `src/pubrun/status.py`. Recommendation strength: strong. |
| PR-013 | LOW | IN-SCOPE | R2 E-01 test robustness | `41kuk-qad81:52` vs `41kuk-qad81:66` | E-01 asserted the multi-word phrase `"where the new run folder is written"` in `pubrun exec --help` without collapsing whitespace, unlike E-02 which explicitly collapses whitespace to avoid `argparse` line-wrap splits under narrow `COLUMNS`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Updated E-01's test instruction to collapse whitespace in `stdout` before matching `"where the new run folder is written"`. Recommendation strength: medium. |

### Decisions

| ID | Question | Chosen | Alternatives considered | Basis | Reversible |
|---|---|---|---|---|---|
| D-8 | How to read `[console].capture_mode` safely in `_show_info` | `pubrun.config._section(pubrun.config.resolve_config(), "console").get("capture_mode", "off")` inside an inner `try/except Exception:` | Bare `.get("console", {}).get(...)` in the outer `try` | Matches `core.py:168`, `events.py:40`, `writer.py:85` and prevents skipping `signal_hooks`/`env override` on config failure | yes |

### Step S6

- Checked: Whether Round 2 edits require another pass. No `E-*` or `V-*` items were added or removed, `- Scope-Paths:` and `- Item-Dependencies:` did not change, both Round 2 findings are `FIXED` and swept into matching V-items, and `aw ipd lint --phase review-finalize --agent` will be verified before committing.

AW-REVIEW: DONE
