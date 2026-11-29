# Review findings: ipd ykk38s

- Subject-Id: ykk38s
- Subject-Type: ipd
- Reviewed-At: 2026-11-29
- Reviewer: Claude Opus 5.5
- Verdict: APPROVE WITH REVISIONS APPLIED

## Round 1

### Step P

- Checked: the complete text of `.aw/records/plans/pending/20261128-a1128-sdoc-02-ykk38s-make-cli-error-and-empty-state-messages-actionable.ipd.md` against `.aw/system/workflows/technical-writing/technical-writing.md` requirements 1 through 12. The plan was tracked and unchanged at HEAD `6c70f78` (last commit `d290b7b`), so no pre-review snapshot commit was needed. `aw ipd lint --phase author --agent` before the review: outcome clean, 0 findings.

### Proofreading

#### Changes
| Location | Old text summary | New text summary | Reason |
|---|---|---|---|
| Goal | One sentence, "six" paths, "exact next command" | Numbered list of five messages with the symbol and command for each; states the append-after-first-sentence rule; points to Deferred for the sixth | PR-001, PR-005, requirements 2 and 5 |
| E-01 | Hints described loosely; diff "same recovery hint" | Three numbered message changes with required tokens; filtered diff messages left unchanged; named tests | PR-004, PR-005 |
| E-02 | Hardcoded section list | Sections from `SHOW_SECTIONS`; stdout empty; named test | PR-006 |
| E-03 | Logs/events hint always printed | Redaction hint always; logs and events hints only when a finding's member matches; human and `--json` modes | PR-007 |
| E-04 | Sort commands and add close matches | Removed (owned by `26vvpj`) | PR-001 |
| E-05 | Diagnostics change plus "tests cover all five items" | Diagnostics change with its own tests; JSON warnings unchanged; `exec --sample-interval` | PR-003, PR-008 |
| Deferred | "None" | `26vvpj` carrier with the two tests that pin unsorted order; two Carrier-Declined items | PR-001 |
| V-01 to V-05 | V-04 removed; mypy on two files; V-01 via `PUBRUN_OUTPUT_DIR` | Code paths named; `--dir` fixtures; CI `mypy` | PR-004, PR-009 |
| Gate | One sentence with "move this IPD to executed/" | Five-point execution contract | PR-002 |

#### Issues
| ID | Location | Ambiguity | Information needed | Recommended answer | Recommendation strength |
|---|---|---|---|---|---|

### Step T

- Checked: front matter (`- Kind: child`, `- Set: a1128-sdoc`, `- Order: 2`, `- Item-Dependencies: executed:3x0j7d`), six Scope-Paths, five E-items in one task group, and the `ykk38s` row in orchestrator `39h53h`.

1. Yes, narrowly: stderr wording of user-facing errors changes; exit codes, stdout, and JSON stay unchanged.
2. No: none of the guarded areas. E-03 prints after the share-safety gate and must not echo findings, which the existing test guards.
3. No: one module plus one diagnostics function.
4. Yes: Scope-Paths lists every file.
5. Low: text-only changes; a mistake breaks a substring test or shows a wrong hint; nothing is lost.

AW-TIER: standard

### Step R1

- Checked: `src/pubrun/__main__.py` (`_print_error`, `_format_no_runs_error` and its six callers in `_get_manifest_path`, `_run_methods_aggregate`, `_run_show_config`, `_run_combined`, `_run_bundle`, `main`; `_run_diff` four insufficient-runs messages; `_run_report` handlers; `_run_report_multi`; `_run_bundle` `BundleShareSafetyError` handler and `include_logs`/`no_events` parameters; `--dir` on every read subparser; `_SubcommandAwareArgumentParser.error`; `show` section normalization in `main`); `src/pubrun/report/diagnostics.py` (`SHOW_SECTIONS`, `print_resources_report` three notices, `build_resources_payload` warnings); `src/pubrun/status.py` (`_NO_RUNS_GUIDANCE`, filtered empty-state text); `src/pubrun/resources/default.toml` (`[capture.resources]` `depth`, `sample_interval_seconds = 15`; `[events]` `enabled`); `src/pubrun/bundle/export.py::_LOG_FILENAMES`; tests `tests/test_cli_negative_paths.py` (`TestDiagnosticsNegativePaths`, `TestTopLevelCliInProcess`), `tests/test_cli_seams.py`, `tests/test_reports.py`, `tests/test_json_cli_output.py`, `tests/test_bundle_cli.py::test_real_gate_share_safety_refusal_in_process`.
- Found: the two filtered `_run_diff` messages already carry a hint; only the unfiltered ones lack it (PR-005). The `_get_manifest_path` `FileNotFoundError` reaches the generic `Failed to generate diagnostic report:` handler, as the plan says. All config keys the plan names exist with the stated defaults.

### Step R2

- Checked: E/V bijection after removing E-04/V-04 (E-01, E-02, E-03, E-05 with V-01, V-02, V-03, V-05), dependencies (serial chain in one file; E-05 now depends on E-03), Scope-Paths against the files each item edits, and whether each V-item demand can be produced.
- Reachability: V-01 by `main` show branch -> `_format_no_runs_error` and `_run_diff` unfiltered branch with an existing empty `--dir`; V-02 by `_run_report` -> `_get_manifest_path` raising `FileNotFoundError`; V-05 by `_run_resources` -> `print_resources_report`. The original V-01 relied on `PUBRUN_OUTPUT_DIR` without saying the directory must exist; replaced by `--dir`.
- Found: PR-003 (tests for E-01 to E-04 were all in E-05), PR-009 (mypy invocation differed from CI).
- `aw ipd lint --phase review-finalize --agent` after revision: outcome clean, 0 findings. `aw check plans` reports nothing for `ykk38s`.

### Step R3

- Checked: E-03 against the non-echo rule. The hint lines are fixed text plus a decision based on `finding.member` suffixes, which are archive member names already printed in the finding lines; they print no finding value. The existing test asserts the injected secret and home path never appear. No other trust boundary changes.

### Step R4

- Checked: rubric D (invariants: exit codes, stdout empty on errors, JSON unchanged, non-echo, existing substring tests), E (named tests per item), F (reuse `SHOW_SECTIONS` and the `pubrun.status` vocabulary instead of new wording; hints only when they apply), right-sizing (one surface per item), spec and documentation sync (re-checked `docs/` and `README.md`).
- Found: PR-004, PR-005, PR-006, PR-007, PR-008.

### Step R7

- Checked: Set `a1128-sdoc` siblings (`3x0j7d` reviewed, adds `pubrun exec -- <command>` to `_NO_RUNS_GUIDANCE` and onboarding; `499yzi` TUI only; `x4ggi3` docstrings; orchestrator `39h53h` depends on this plan) and pending plans outside the Set naming the same symbols: `26vvpj` (E-01 duplicates E-04), `jgjmr4` and `nigkvw` (internal alignment in `print_resources_report`, no message conflict), `gjtlc8` and `wr3nlm` (share-safety internals, no CLI hint conflict).
- Found: PR-001.

### Step S5

- Checked: pre-existing open questions (none) and questions raised by findings. Each was resolved from repository evidence and recorded below; all are reversible, so no blocking question was added. No finding is left `OPEN` or `DEFERRED`.

### Step S6

- Checked: the review removed E-04 and V-04, which triggers a second pass. The second pass re-read every remaining item, the Deferred section, and the gate; swept for stale references (`E-04`, `V-04`, `difflib`, `_PRIMARY_COMMANDS`, "six", "all five items") and found them only in the Findings table (preserved author text) and in the Deferred note that explains the removal. Re-lint clean.

AW-REVIEW: DONE

### Findings

| ID | Severity | Scope | Area | Evidence | Finding | Remediation Risk | Decision | Resolution |
|---|---|---|---|---|---|---|---|---|
| PR-001 | HIGH | OVER-SCOPE | R7 cross-plan | `26vvpj` E-01 "Sort `_PRIMARY_COMMANDS` alphabetically with `difflib` close-match suggestions"; `26vvpj` proposed change `n=3` and `"Did you mean: <matches>?"`; this plan E-04 `n=1` and `did you mean '<match>'?` | Two pending plans with no dependency between them make the same change with different output, so whichever runs second rewrites or contradicts the first. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | E-04 and V-04 removed; Deferred with `Carrier: 26vvpj`, noting the two tests that pin unsorted order (`tests/test_cli_negative_paths.py` "choose from: init, report-bug,", `tests/test_cli_seams.py` "choose from: init,"). |
| PR-002 | MEDIUM | UNDER-SCOPE | G execution contract | Original gate "move this IPD to `.aw/records/plans/executed/` as a post-gate lifecycle step" | Gate lacked the scope-fence justification rule, honesty rule, and conditional finalize ownership, and implied a hand move. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Five-point execution contract added. |
| PR-003 | MEDIUM | IN-SCOPE | R4 right-sizing | Original E-05 "Behavioral tests in ... cover all five items" | Tests for four surfaces were deferred to the last item, so E-01 to E-04 could be marked performed with no test. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Each E-item names its own tests and test file. |
| PR-004 | MEDIUM | IN-SCOPE | R4 D invariants / R2 | `tests/test_cli_negative_paths.py::TestDiagnosticsNegativePaths.test_empty_dir_vs_zero_match_messages` "No runs found in"; `tests/test_json_cli_output.py` "No events.jsonl file found" | The plan did not say to keep the existing first sentences that tests match, and the V-items named no assertion tokens. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Append-after-first-sentence rule in the Goal and each item; required tokens in tests and V-items. |
| PR-005 | LOW | IN-SCOPE | R1 accuracy | `_run_diff` "Widen the filter or pass two run directories explicitly." | Two of the four diff messages already carry a hint; the plan implied all needed one. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | E-01 changes only the two unfiltered messages. |
| PR-006 | LOW | IN-SCOPE | R4 F reuse | `src/pubrun/report/diagnostics.py::SHOW_SECTIONS` | E-02 hardcoded `logs, env, packages`, which would drift if sections change. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Section list built from `SHOW_SECTIONS`. |
| PR-007 | MEDIUM | IN-SCOPE | R4 F UX | `_run_bundle` `include_logs`, `no_events`; `src/pubrun/bundle/export.py::_LOG_FILENAMES` | E-03 always suggested omitting `--include-logs` or passing `--no-events`, which misleads when logs were not included or the finding is in the manifest. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Logs and events hints print only when a finding's member matches; test asserts their absence for a manifest-only finding. |
| PR-008 | LOW | IN-SCOPE | R4 D | `build_resources_payload` warnings "No events.jsonl file found. No per-sample resource series available." | The plan did not say whether JSON warnings change. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | E-05 states JSON warnings stay unchanged; Deferred Carrier-Declined. |
| PR-009 | LOW | IN-SCOPE | R4 E | `.github/workflows/ci.yml` "run: mypy"; `pyproject.toml` `[tool.mypy]` | Validation ran mypy on two files instead of the configured CI command. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | V-05 and Required tests use `mypy`. |

### Decisions

| ID | Question | Chosen | Alternatives considered | Basis | Reversible |
|---|---|---|---|---|---|
| D-1 | Review tier | `standard` | `simple` | Tier answer 1 yes (user-facing error text) | yes |
| D-2 | Which plan owns the unknown-command suggestion | `26vvpj` | Keep in `ykk38s`; keep in both | `26vvpj` finding `UX-12` was verified live and its Set is UI/UX; removal from this plan is the default over-scope fix | yes |
| D-3 | Wording source for the empty-directory hint | Mirror `pubrun.status._NO_RUNS_GUIDANCE` and `3x0j7d` E-03 (`import pubrun`, `pubrun exec -- <command>`) plus `--dir` | New independent wording | One onboarding vocabulary across commands | yes |
| D-4 | When to print bundle logs/events hints | Only when a finding's member is a log file (and `--include-logs` was given) or `events.jsonl` | Always print | Avoids advice that does not apply | yes |
| D-5 | Cover `_run_report_multi` too? | No (Carrier-Declined) | Add the same handler | Its runs are already resolved by `filter_runs`, so a missing selector does not reach it | yes |
