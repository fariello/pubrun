---
subject: 13pah-toz62
subject_type: ipd
---
<!-- aw-managed: review metadata lives in .aw/records/meta/13pah-toz62.jsonl; use aw show 13pah-toz62; agents read .aw/AGENT_QUICKSTART.md -->
# Review findings: ipd 13pah-toz62

## Round 1

### Step P

- Checked: the complete text of `.aw/records/plans/pending/20261128-a1128-sdoc-02-13pah-toz62-make-cli-error-and-empty-state-messages-actionable.ipd.md` against `.aw/system/workflows/technical-writing/technical-writing.md` requirements 1 through 12. The plan was tracked and unchanged at HEAD `6c70f78` (last commit `d290b7b`), so no pre-review snapshot commit was needed. `aw ipd lint --phase author --agent` before the review: outcome clean, 0 findings.

### Proofreading

#### Changes
| Location | Old text summary | New text summary | Reason |
|---|---|---|---|
| Goal | One sentence, "six" paths, "exact next command" | Numbered list of five messages with the symbol and command for each; states the append-after-first-sentence rule; points to Deferred for the sixth | PR-001, PR-005, requirements 2 and 5 |
| E-01 | Hints described loosely; diff "same recovery hint" | Three numbered message changes with required tokens; filtered diff messages left unchanged; named tests | PR-004, PR-005 |
| E-02 | Hardcoded section list | Sections from `SHOW_SECTIONS`; stdout empty; named test | PR-006 |
| E-03 | Logs/events hint always printed | Redaction hint always; logs and events hints only when a finding's member matches; human and `--json` modes | PR-007 |
| E-04 | Sort commands and add close matches | Removed (owned by `93suc-fig51`) | PR-001 |
| E-05 | Diagnostics change plus "tests cover all five items" | Diagnostics change with its own tests; JSON warnings unchanged; `exec --sample-interval` | PR-003, PR-008 |
| Deferred | "None" | `93suc-fig51` carrier with the two tests that pin unsorted order; two Carrier-Declined items | PR-001 |
| V-01 to V-05 | V-04 removed; mypy on two files; V-01 via `PUBRUN_OUTPUT_DIR` | Code paths named; `--dir` fixtures; CI `mypy` | PR-004, PR-009 |
| Gate | One sentence with "move this IPD to executed/" | Five-point execution contract | PR-002 |

#### Issues
| ID | Location | Ambiguity | Information needed | Recommended answer | Recommendation strength |
|---|---|---|---|---|---|

### Step T

- Checked: front matter (`- Kind: child`, `- Set: a1128-sdoc`, `- Order: 2`, `- Item-Dependencies: executed:41kuk-qad81`), six Scope-Paths, five E-items in one task group, and the `13pah-toz62` row in orchestrator `76meq-yoq11`.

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
- `aw ipd lint --phase review-finalize --agent` after revision: outcome clean, 0 findings. `aw check plans` reports nothing for `13pah-toz62`.

### Step R3

- Checked: E-03 against the non-echo rule. The hint lines are fixed text plus a decision based on `finding.member` suffixes, which are archive member names already printed in the finding lines; they print no finding value. The existing test asserts the injected secret and home path never appear. No other trust boundary changes.

### Step R4

- Checked: rubric D (invariants: exit codes, stdout empty on errors, JSON unchanged, non-echo, existing substring tests), E (named tests per item), F (reuse `SHOW_SECTIONS` and the `pubrun.status` vocabulary instead of new wording; hints only when they apply), right-sizing (one surface per item), spec and documentation sync (re-checked `docs/` and `README.md`).
- Found: PR-004, PR-005, PR-006, PR-007, PR-008.

### Step R7

- Checked: Set `a1128-sdoc` siblings (`41kuk-qad81` reviewed, adds `pubrun exec -- <command>` to `_NO_RUNS_GUIDANCE` and onboarding; `70vug-war37` TUI only; `74jof-kof57` docstrings; orchestrator `76meq-yoq11` depends on this plan) and pending plans outside the Set naming the same symbols: `93suc-fig51` (E-01 duplicates E-04), `30duh-qaz42` and `86rav-dew58` (internal alignment in `print_resources_report`, no message conflict), `76joj-xun68` and `51roj-mit87` (share-safety internals, no CLI hint conflict).
- Found: PR-001.

### Step S5

- Checked: pre-existing open questions (none) and questions raised by findings. Each was resolved from repository evidence and recorded below; all are reversible, so no blocking question was added. No finding is left `OPEN` or `DEFERRED`.

### Step S6

- Checked: the review removed E-04 and V-04, which triggers a second pass. The second pass re-read every remaining item, the Deferred section, and the gate; swept for stale references (`E-04`, `V-04`, `difflib`, `_PRIMARY_COMMANDS`, "six", "all five items") and found them only in the Findings table (preserved author text) and in the Deferred note that explains the removal. Re-lint clean.

AW-REVIEW: DONE

### Findings

| ID | Severity | Scope | Area | Evidence | Finding | Remediation Risk | Decision | Resolution |
|---|---|---|---|---|---|---|---|---|
| PR-001 | HIGH | OVER-SCOPE | R7 cross-plan | `93suc-fig51` E-01 "Sort `_PRIMARY_COMMANDS` alphabetically with `difflib` close-match suggestions"; `93suc-fig51` proposed change `n=3` and `"Did you mean: <matches>?"`; this plan E-04 `n=1` and `did you mean '<match>'?` | Two pending plans with no dependency between them make the same change with different output, so whichever runs second rewrites or contradicts the first. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | E-04 and V-04 removed; Deferred with `Carrier: 93suc-fig51`, noting the two tests that pin unsorted order (`tests/test_cli_negative_paths.py` "choose from: init, report-bug,", `tests/test_cli_seams.py` "choose from: init,"). |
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
| D-2 | Which plan owns the unknown-command suggestion | `93suc-fig51` | Keep in `13pah-toz62`; keep in both | `93suc-fig51` finding `UX-12` was verified live and its Set is UI/UX; removal from this plan is the default over-scope fix | yes |
| D-3 | Wording source for the empty-directory hint | Mirror `pubrun.status._NO_RUNS_GUIDANCE` and `41kuk-qad81` E-03 (`import pubrun`, `pubrun exec -- <command>`) plus `--dir` | New independent wording | One onboarding vocabulary across commands | yes |
| D-4 | When to print bundle logs/events hints | Only when a finding's member is a log file (and `--include-logs` was given) or `events.jsonl` | Always print | Avoids advice that does not apply | yes |
| D-5 | Cover `_run_report_multi` too? | No (Carrier-Declined) | Add the same handler | Its runs are already resolved by `filter_runs`, so a missing selector does not reach it | yes |


## Round 2

### Step P

- Checked: the complete text of `.aw/records/plans/pending/20261128-a1128-sdoc-02-13pah-toz62-make-cli-error-and-empty-state-messages-actionable.ipd.md` against `.aw/system/workflows/technical-writing/technical-writing.md` requirements 1 through 12 and `.aw/system/workflows/plan-review/steps/p-proofread.md`. The plan was tracked and unchanged (`git status --short` empty), so no pre-review snapshot commit was needed. `aw ipd lint --phase author --agent` exited `0` (`outcome: clean`, `findings: 0`) before edits. Fixed a broken Markdown heading anchor in `Spec / documentation sync`, expanded `Terminal User Interface (TUI)` and `Continuous Integration (CI)` on first use, added the requirement 12(c) diagram rationale to `Goal`, added the ASCII-only / no-em-or-en-dash text rule, and tightened test and validation specifications across E-01..E-05 and V-01..V-05.

### Proofreading

#### Changes
| Location | Old text summary | New text summary | Reason |
|---|---|---|---|
| Goal | No diagram rationale | Notes that five independent error/notice text updates across two modules need no diagram per technical-writing requirement 12(c) | PR-014; Requirement 12(c) |
| Detailed Implementation Checklist header | No character-set / dash rule for new CLI strings | Adds ASCII-only / no-em-or-en-dash rule matching Windows consoles and sibling `41kuk-qad81` | PR-012; Requirements 5 and 7 |
| E-01, V-01 | Tested only 0-positional-arg `diff` runs and named "hint tokens" generically; omitted `import pubrun` token check | Explicitly covers both unfiltered `_run_diff` branches (0-arg and 1-arg) with concrete asserted tokens, plus `import pubrun`, `pubrun exec`, `--dir`, and `pubrun status` | PR-011; Requirements 5 and 6 |
| E-02, V-02 | E-02 test did not assert empty stdout or `--json`/`--jsonl` | E-02 test runs default, `--json`, and `--jsonl` modes and asserts `res.stdout == ""` alongside exit `1` and stderr tokens | PR-013; Requirement 6 |
| E-03, Proposed changes #3, V-03 | Matched `finding.member` with `endswith`, no deduplication rule, and tested only manifest-only refusal | Matches POSIX basename (`PurePosixPath(finding.member).name`) against `pubrun.bundle.export._LOG_FILENAMES` and `"events.jsonl"` (when not `--no-events`), prints each hint at most once, and adds positive behavioral tests for log-file and `events.jsonl` findings | PR-010; Requirements 4, 5, and 6 |
| E-05, V-05, Required tests | Omitted `TestResourceMonitoring.test_print_resources_report_no_samples` pointer, `[events].enabled`/`--sample-interval` assertions, ASCII/no-dash check, and CI multi-platform `mypy` | Names the test pointer, asserts `[events].enabled` and `--sample-interval`, adds the portable ASCII/no-dash diff check, and requires `mypy`, `mypy --platform win32`, and `mypy --platform darwin` | PR-012, PR-013; Requirement 6 |
| Deferred, Required tests, Spec / documentation sync | Unexpanded `TUI` and `CI`; invalid heading anchor `docs/cli.md#Fail-closed share-safety gate` | Expanded `Terminal User Interface (TUI)` and `Continuous Integration (CI)`; replaced anchor with quoted-text citation `` `docs/cli.md` "**Fail-closed share-safety gate:**" `` | PR-014; Check P Section 11.1 and Requirement 1 |

#### Issues
| ID | Location | Ambiguity | Information needed | Recommended answer | Recommendation strength |
|---|---|---|---|---|---|
| (none) | - | No unresolved ambiguities remain after in-place revisions. | None | None | very strong |

### Step T

- Checked: front matter (`- Kind: child`, `- Set: a1128-sdoc`, `- Order: 2`, `- Item-Dependencies: executed:41kuk-qad81`), six Scope-Paths, four E-items (`E-01`, `E-02`, `E-03`, `E-05`) in one task group, and the `13pah-toz62` row in orchestrator `76meq-yoq11`.

1. Yes, narrowly: user-facing CLI stderr error messages and text-mode resource notices gain appended guidance; exit codes, stdout content, and JSON schemas stay unchanged.
2. Yes, narrowly: E-03 edits the `BundleShareSafetyError` CLI handler in `src/pubrun/__main__.py::_run_bundle`, which enforces the non-echoing private-data boundary of `pubrun bundle`.
3. No: four focused items across two source modules (`src/pubrun/__main__.py`, `src/pubrun/report/diagnostics.py`) and four test files.
4. Yes: `- Scope-Paths:` lists all six modified files explicitly.
5. No: reversible text and handler edits with bounded test coverage and no data or schema migration.

AW-TIER: standard

### Step R1

- Checked: independently verified every cited symbol, caller, config key, doc anchor, and test against the repository tree: `src/pubrun/__main__.py` (`_print_error:23`, `_format_no_runs_error:43` and all six callers at lines `283`, `464`, `1393`, `4018`, `4417`, `5802`; `_get_manifest_path:217` and all callers at lines `351`, `653`, `1023`, `1024`, `1058`, `1206`, `1515`, `1791`, `2107`; `--dir` flag on `inspect`, `bundle`, `clean`, `combined`, `cpu`, `diff`, `mem`, `methods`, `report`, `rerun`, `res`, `exec`, `show`, `status`, `ui`; `_run_diff:968` unfiltered branches at `1054` and `1065` and filtered branches at `1052` and `1063`; `_run_report:1485` handlers at `1751-1757`; `_run_report_multi:1760`; `_run_bundle:4187` `BundleShareSafetyError` handler at `4476-4486`; `show` dispatch at `5758-5847`); `src/pubrun/report/diagnostics.py` (`SHOW_SECTIONS:20`, `print_report:701` and `_load_and_hydrate_manifest:1977` confirming both convert `FileNotFoundError` to `DiagnosticsError` so `_run_report` only sees `FileNotFoundError` from `_get_manifest_path`; `print_resources_report:1621` notices at `1817`, `1831`, `1859`; `build_resources_payload:2430` warnings at `2600`, `2603`); `src/pubrun/bundle/export.py` (`_LOG_FILENAMES:63`, `BundleShareSafetyError:81`, `events.jsonl` member naming at `726`); `src/pubrun/status.py` (`_NO_RUNS_GUIDANCE:1916`, filtered empty-state text at `2420`, `2458`, `2733`); `src/pubrun/resources/default.toml` (`[events].enabled = true:156`, `[capture.resources].depth = "standard":342`, `sample_interval_seconds = 15:355`); `src/pubrun/tui/widgets/resources.py` (exists); `docs/cli.md` (`### \`bundle\`: Portable Provenance Bundle Export:469`, bold paragraph `**Fail-closed share-safety gate:**` at `519`); `.github/workflows/ci.yml` (`mypy`, `mypy --platform win32`, `mypy --platform darwin` at `257-262`); `pyproject.toml` (`[tool.mypy]:125`); tests `tests/test_cli_negative_paths.py:113-155,443`, `tests/test_cli_seams.py:151`, `tests/test_bundle_cli.py:682-725`, `tests/test_cli_diff_bugs.py:170-185`, `tests/test_reports.py:446-465`, `tests/test_json_cli_output.py:848-853`, `tests/test_cli.py:1433`.
- Found: `docs/cli.md#Fail-closed share-safety gate` was an invalid Markdown heading anchor (PR-014); all code symbols, callers, config defaults, and test assertions otherwise verified accurate.

### Step R2

- Checked: `E-01`, `E-02`, `E-03`, `E-05` to `V-01`, `V-02`, `V-03`, `V-05` 1:1 bijection (`Highest E allocated: 05` preserved without reusing deleted `E-04`); `- Scope-Paths:` covers every file edited by all four items; `- Item-Dependencies: executed:41kuk-qad81` accurately captures the onboarding-wording prerequisite; runtime-demonstration reachability verified for V-01 (`main` show branch -> `_format_no_runs_error`; `_run_diff` unfiltered 0-arg and 1-arg branches), V-02 (`_run_report` -> `_get_manifest_path` raising `FileNotFoundError`), V-03 (`_run_bundle` -> `export_bundle` raising `BundleShareSafetyError`), and V-05 (`_run_resources` -> `print_resources_report`); 5-point execution contract complete and conforming (scope fence with `--scope-reason`/`--scope-ack`, honesty rule, `aw commit 13pah-toz62 -- <paths>`, conditional finalize ownership).
- Found: PR-010, PR-011, PR-012, PR-013.

### Step R3

- Checked: full security and privacy rubric across all four E-items, focusing on E-03 (`_run_bundle` `BundleShareSafetyError` refusal). Verified the new hint lines are static text only and never interpolate `finding.location`, `finding.message`, secrets, paths, usernames, or hostnames. Verified E-03 preserves fail-closed refusal (`exit 1`, zero archive files written, empty stdout in human and `--json` modes) and now explicitly tests the non-echoing invariant across manifest-only, log-file, and `events.jsonl` refusal paths. Confirmed E-01, E-02, and E-05 introduce no new input parsing, subprocess execution, or sensitive-data exposure.

### Step R4

- Checked: engineering rubric A, C, D, E, F, right-sizing, and `Spec / documentation sync`. Verified invariants (exit codes, empty stdout on errors, unchanged JSON payloads/warnings, existing substring assertions, non-echoing bundle refusal), reuse of `SHOW_SECTIONS`, `pubrun.bundle.export._LOG_FILENAMES`, and `pubrun.status` vocabulary, right-sizing (four focused one-surface items with colocated tests), multi-platform CI `mypy` parity, ASCII/no-em-dash constraint for Windows console compatibility, and truthful `Spec / documentation sync` (`grep` across `docs/` and `README.md` confirmed zero verbatim quotes of the modified messages).
- Found: PR-010 (missing positive tests for E-03 conditional hint branches + basename/`_LOG_FILENAMES`/deduplication), PR-011 (missing 1-positional-run `_run_diff` test and concrete tokens in E-01), PR-012 (CI multi-platform `mypy` and ASCII/no-dash rule), PR-013 (E-02 empty stdout / `--json`/`--jsonl` test and E-05 `[events].enabled`/`--sample-interval` assertions).

### Step R7

- Checked: Set `a1128-sdoc` siblings (`76meq-yoq11`, `41kuk-qad81`, `70vug-war37`, `74jof-kof57`) and pending plans outside the Set touching the same symbols (`93suc-fig51` owns `_SubcommandAwareArgumentParser.error` per Deferred `Carrier: 93suc-fig51`; `53yep-dov19` edits `_run_report`'s `RunInProgressOrCrashedError` lock-only branch, disjoint from E-02's `FileNotFoundError` handler; `30duh-qaz42` and `86rav-dew58` do not conflict with `print_resources_report` empty notices; `76joj-xun68` and `51roj-mit87` edit bundle internals, disjoint from `_run_bundle` stderr hints). Confirmed `41kuk-qad81` (now `reviewed`, `go-pending-approval`) supplies the exact `pubrun exec -- <command>` onboarding wording `13pah-toz62` mirrors.

### Step S5

- Checked: pre-existing open questions (none), all Round 2 findings (`PR-010`..`PR-014`), and carrier obligations on all Deferred items (`93suc-fig51` plus two `Carrier-Declined` items). All five Round 2 findings had Low remediation risk and were fixed in place; all decisions are reversible (`Reversible: yes`). Zero open or blocking questions remain for the human.

### Step S6

- Checked: whether Round 2 edits require another pass. No `E-*` or `V-*` items were added or removed, `- Scope-Paths:` and `- Item-Dependencies:` did not change, every Round 2 fix was swept across `Goal`, checklist items, `Proposed changes`, `Required tests / validation`, `Spec / documentation sync`, and `V-*` items, and no new ambiguities or findings were introduced. `aw ipd lint --phase review-finalize --agent` will be verified before committing.

AW-REVIEW: DONE

### Findings

| ID | Severity | Scope | Area | Evidence | Finding | Remediation Risk | Decision | Resolution |
|---|---|---|---|---|---|---|---|---|
| PR-010 | MEDIUM | UNDER-SCOPE | R4 E / R2 E-03 tests and matching | `13pah-toz62` E-03/V-03; `src/pubrun/__main__.py::_run_bundle:4476-4486`; `src/pubrun/bundle/export.py::_LOG_FILENAMES:63`; `tests/test_bundle_cli.py::test_real_gate_share_safety_refusal_in_process:682-725` | E-03 adds two conditional stderr hints (log-file finding with `--include-logs`, and `events.jsonl` finding) but specifies only a manifest-only test that verifies their absence, leaving both positive branches untested. It also uses `endswith` instead of POSIX basename matching against `_LOG_FILENAMES` / `"events.jsonl"` (with `not no_events`) and does not require deduplicating hints across multiple findings. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Updated E-03, Proposed changes #3, and V-03 to match `PurePosixPath(finding.member).name` against `pubrun.bundle.export._LOG_FILENAMES` and `"events.jsonl"` (when not `--no-events`), emit each hint at most once, and add positive behavioral tests in `tests/test_bundle_cli.py` for both a log-file finding (`include_logs=True`) and an `events.jsonl` finding with non-echoing assertions. Recommendation strength: strong. |
| PR-011 | MEDIUM | IN-SCOPE | R4 E / R2 E-01 diff test coverage | `13pah-toz62` E-01/V-01; `src/pubrun/__main__.py::_run_diff:1050-1066`; `tests/test_cli_diff_bugs.py::TestDiffManifestPath.test_single_manifest_path_alone_exits_1:170-175` | E-01 edits both unfiltered `_run_diff` messages (1-positional-run at line 1054 and 0-positional-run at line 1065), but point 4 only tests `diff` against 0-run and 1-run directories (both hit the 0-positional-run branch), leaving the 1-positional-run hint untested and leaving diff hint tokens unspecified; point 4 also omitted asserting `import pubrun` in the empty-directory case. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Updated E-01 point 4 and V-01 to assert `import pubrun`, `pubrun exec`, and `--dir` in the empty-directory case, and to test both unfiltered `_run_diff` branches (0-positional-arg and 1-positional-arg) with concrete asserted tokens. Recommendation strength: strong. |
| PR-012 | MEDIUM | UNDER-SCOPE | R4 E / R2 CI validation and Windows console text | `.github/workflows/ci.yml:257-262` (`mypy`, `mypy --platform win32`, `mypy --platform darwin`); `13pah-toz62` Required tests and V-05; `41kuk-qad81:46,143,176` | Validation ran only `mypy`, omitting `mypy --platform win32` and `mypy --platform darwin` that CI executes, and the plan omitted the ASCII-only / no-em-or-en-dash rule for newly added user-facing CLI strings. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Added the ASCII-only / no-em-or-en-dash text rule to the checklist header, added a portable Python diff check to V-05, and updated Required tests and V-05 to run `mypy`, `mypy --platform win32`, and `mypy --platform darwin`. Recommendation strength: strong. |
| PR-013 | LOW | IN-SCOPE | R2 / R4 E test assertions | `13pah-toz62` E-02, E-05; `tests/test_reports.py::TestResourceMonitoring.test_print_resources_report_no_samples:446-465` | E-02 requires empty stdout including with `--json` and `--jsonl` but its test did not check `stdout == ""` or `--json`/`--jsonl`; E-05 requires `[events].enabled = false` and `pubrun exec --sample-interval` in the notice but its test assertions checked only `sample_interval_seconds` and `depth` and omitted the `TestResourceMonitoring.test_print_resources_report_no_samples` symbol pointer. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Updated E-02/V-02 to test default, `--json`, and `--jsonl` modes asserting empty stdout, and updated E-05/V-05 to name the test pointer and assert `[events].enabled` and `--sample-interval` alongside `sample_interval_seconds` and `depth`. Recommendation strength: medium. |
| PR-014 | LOW | IN-SCOPE | R1 / Check P citations and technical writing | `13pah-toz62:99,110,114`; `docs/cli.md:469,519` (`**Fail-closed share-safety gate:**` is bold prose, not a heading); `technical-writing.md` reqs 1 and 12(c) | `docs/cli.md#Fail-closed share-safety gate` used Markdown heading-anchor syntax for a bold paragraph; `TUI` and `CI` were unexpanded on first use; Goal omitted the requirement 12(c) diagram rationale. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Replaced the broken anchor with quoted-text citation `` `docs/cli.md` "**Fail-closed share-safety gate:**" ``, expanded `Terminal User Interface (TUI)` and `Continuous Integration (CI)` on first use, and added the requirement 12(c) note to Goal. Recommendation strength: medium. |

### Decisions

| ID | Question | Chosen | Alternatives considered | Basis | Reversible |
|---|---|---|---|---|---|
| D-6 | How should E-03 match bundle finding members for conditional hints? | Match `PurePosixPath(finding.member).name` against `pubrun.bundle.export._LOG_FILENAMES` (with `include_logs`) and `"events.jsonl"` (with `not no_events`), deduplicated to at most one line each | String `endswith(...)` with hardcoded log filenames | Reuses canonical `_LOG_FILENAMES` (`src/pubrun/bundle/export.py:63`), avoids false suffix matches, and prevents duplicate hint lines | yes |
| D-7 | Should E-03 add positive tests for the log-file and `events.jsonl` refusal branches in `tests/test_bundle_cli.py`? | Yes, add behavioral tests for both positive branches alongside the manifest-only test | Keep only the manifest-only negative assertion | Both branches are new conditional behavior on a security-boundary handler (`src/pubrun/__main__.py::_run_bundle:4476-4486`) | yes |
| D-8 | Which `mypy` invocations should `13pah-toz62` require? | `mypy`, `mypy --platform win32`, and `mypy --platform darwin` | Bare `mypy` only | Matches `.github/workflows/ci.yml:257-262` and sibling plans `41kuk-qad81` and `76meq-yoq11` | yes |
