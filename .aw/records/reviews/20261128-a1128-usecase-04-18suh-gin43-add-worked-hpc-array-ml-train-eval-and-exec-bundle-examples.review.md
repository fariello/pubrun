---
subject: 18suh-gin43
subject_type: ipd
---
<!-- aw-managed: review metadata lives in .aw/records/meta/18suh-gin43.jsonl; use aw show 18suh-gin43; agents read .aw/AGENT_QUICKSTART.md -->
# Review findings: ipd 18suh-gin43

## Round 1

### Step P

- Checked: the complete text of `.aw/records/plans/pending/20261128-a1128-usecase-04-18suh-gin43-add-worked-hpc-array-ml-train-eval-and-exec-bundle-examples.ipd.md` against `.aw/system/workflows/technical-writing/technical-writing.md` requirements 1 through 12. The plan described each example in one long sentence, named a command that does not exist, used undefined terms (hydration, share-safe), and had no diagram although it describes three multi-step processes with a branch. The revision gives each example ordered steps, defines the terms in the Goal, and adds a Mermaid flowchart whose node names match the E-items.

### Proofreading

#### Changes
| Location | Old text summary | New text summary | Reason |
|---|---|---|---|
| Goal | One sentence listing three workflows | Numbered list of the three examples, a terms list, and a flowchart | Requirements 2, 1, 9, 12 |
| Checklist preamble | Execution-state rule only | Eight rules every example must follow, each tied to harness code | PR-003, PR-004, PR-008, PR-009 |
| E-01 to E-03 | One sentence each | Ordered steps with exact commands, JSON fields to check, and measured prototype results | Requirements 2, 3, 6; PR-001, PR-002, PR-005, PR-006, PR-007 |
| E-04 | README edit plus harness run in one item | E-04 (README, `docs/research-use.md`, `CHANGELOG.md`) and E-05 (harness runs) | PR-010 |
| Conventions | Harness described as per-directory only | Shared directory of `verify_all.py`, CI platforms, real command names | PR-003, PR-008 |
| Deferred list | Item without carrier | `Carrier-Declined` and a `Carrier: 85bad-mux86` row | PR-012 |
| V-01 to V-05 | "paste output" | Named commands, fields, and absence checks | PR-011 |
| Gate | Short instruction with unconditional transition | Five-point execution contract | PR-012 |

#### Issues
| Location | Issue | Disposition |
|---|---|---|
| E-01 | `pubrun snapshot` does not exist | Fixed (PR-001) |
| E-01 | Hydration needs an allowlist the plan never set | Fixed (PR-002) |
| E-02 | Claimed `diff` would show the hyperparameter change | Fixed (PR-005) |
| Gate | No scope fence, honesty rule, or conditional lifecycle owner | Fixed (PR-012) |

### Step T

1. No. The plan adds example scripts and documentation only; no spec, CLI option, output format, or configuration key changes.
2. Yes, in part. E-03 asserts that the share-safe bundle redacts a secret, a username, and a hostname. The example does not change redaction code, but a weak check would teach users a false safety claim, and a committed secret-looking literal would trip `gitleaks`.
3. No. Five items in two task groups: three new files, three documentation files, one test file.
4. Yes. `- Scope-Paths:` is present; the review added `docs/research-use.md` and `CHANGELOG.md`.
5. Yes. A fragile example breaks `examples/verify_all.py`, which runs every example in one shared directory, so a leaked `.pubrun.toml` or an ambiguous run selector can break other examples and CI.

AW-TIER: standard

### Step R1

- Checked: every command, flag, symbol, and JSON field the plan names, against the tree at HEAD `da57d99`. `python -m pubrun --help` lists no `snapshot` command; `pubrun meta --help` shows `--basic|--standard|--deep|--out` and names `PUBRUN_META_REF`. `src/pubrun/config.py::resolve_config` reads `PUBRUN_META_REF`; `src/pubrun/capture/scheduler.py::get_scheduler_info` reads `SLURM_ARRAY_JOB_ID` and `SLURM_ARRAY_TASK_ID`. `pubrun status --json --job` returns `matched_runs` and `runs[].scheduler` (`src/pubrun/__main__.py::_run_status`). `pubrun exec` has `-i`, `-o`, `--label` (recorded as `run.run_label`). `pubrun bundle` takes run selectors, `-o`, `--json`, `--verify`. `pubrun.noauto` exports `tracked_run`, `phase`, `annotate`, `report`, `diff`, `register_output`, `register_input`. `README.md` section "Examples" holds both "no dedicated worked example yet" bullets and "`00_*` through `12_*`"; `docs/research-use.md` says "all 13 numbered scripts". Harness behavior confirmed in `tests/test_examples_smoke.py::test_example_runs_and_creates_manifest` and `examples/verify_all.py::main`.

### Step R2

- Checked: whether a modest executor can write each example and produce each V-item's evidence. I prototyped all three workflows under `tmp/` (gitignored) on CPython 3.12. Example 13: with an allowlist in a subdirectory, `status --json --job` matched 3 runs with task IDs 0 to 2, `show --json` from that subdirectory gave `hydrated ['packages']`, the same command from the shared directory gave `blocked_by_policy`, and `diff --json` reported `scheduler.array_task_id` and `scheduler.job_id`; total about 2 seconds. Example 14: `diff --json` listed phases `data_prep`, `eval`, `train` and `data_files.available` true; annotations did not appear in the diff. Example 15: `exec` recorded `run_label`, inputs, outputs, and a redacted `OPENAI_API_KEY`; `bundle` and `bundle --verify` exited 0 with `valid` and `share_safe` true; the archive held no secret, username, or hostname. A corrupt archive made `bundle --verify` exit 1. The original V-items said only "paste output"; they now name the fields and absence checks.

### Step R3

- Checked: secret and identity handling in E-03 and committed text. The default pattern `DEFAULT_SECRET_REGEX` in `src/pubrun/capture/redaction.py` matches `OPENAI_API_KEY`. The raw manifest contains the username and hostname and the bundle does not, so the absence check is meaningful. A plain substring test for the username fails falsely when the name is a common word: in the prototype the word `runner` (the GitHub Actions username) appeared inside the variable name `AW_RUNNER`. The validator uses a whole-word pattern (`src/pubrun/bundle/share_safety.py::_matches_identity_needles`); E-03 now uses the same pattern, which found no hit in the prototype archive. Dummy secrets are built at runtime so `gitleaks` and the local-leak hook (`.pre-commit-config.yaml`) do not flag them.

### Step R4

- Checked: correctness and anti-regression of the examples against the shared harness. `examples/verify_all.py::main` runs all numbered examples and then `minimal-research-workflow/analysis.py` in one directory, so a `.pubrun.toml` in that directory would apply to every later example, and "latest run" selectors would pick another example's run. Rules 2 and 3 forbid both. CI runs the smoke test on Windows and macOS with Python 3.8 to 3.14; rule 6 requires `sys.executable`, no shell syntax, `json.dumps` for TOML path values, and Python 3.8 syntax. `src/pubrun/config.py::find_local_config_dir` walks upward from the working directory, so a config in a subdirectory affects only commands run there.

### Step R7

- Checked: Set `a1128-usecase` and other Sets that edit the same files. Orchestrator `25wic-kaz36` lists `18suh-gin43` as Order 04 with no dependency; siblings `58pox-xop41`, `68wih-fot15`, `85bad-mux86` do not edit `examples/`, `README.md`, or `tests/test_examples_smoke.py`. `68wih-fot15` changes `pubrun exec --file-level` and preflight, and `85bad-mux86` adds a Python `label` and status label display; neither changes the commands or fields E-01 to E-03 check, and the gate tells the executor to keep checks that still hold. Outside the Set, `96dof-muv52` (Set `a1128-func`) edits `README.md` CLI Reference and summary sections, not "Examples"; the runner's worktree isolation and merge gate handle a same-file edit. `62xim-yax54` (Set `a1128-test`) runs `examples/verify_all.py` as validation and benefits from the new examples passing. The orchestrator `25wic-kaz36` `- Scope-Paths:` union lacks `docs/research-use.md` and `CHANGELOG.md`, which this review added (PR-014).

### Step S5

- Checked: open questions (none in the plan), questions created by findings, and instruction conflicts. Every question was answerable from the repository or from a prototype, so none is the human's to decide. Each resolution is recorded below.

### Findings

| ID | Severity | Scope | Area | Evidence | Finding | Remediation Risk | Decision | Resolution |
|---|---|---|---|---|---|---|---|---|
| PR-001 | HIGH | IN-SCOPE | R1 accuracy | `python -m pubrun --help` lists no `snapshot`; `pubrun meta --help` describes the parent snapshot | E-01 told the executor to run `pubrun snapshot`, which does not exist. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | E-01 uses `python -m pubrun meta --basic --out ...`; V-01 greps for the wrong name. Recommendation strength: very strong. |
| PR-002 | HIGH | IN-SCOPE | R2 feasibility | `src/pubrun/report/utils.py::_is_meta_ref_allowed`; prototype `show --json` gave `blocked_by_policy` without an allowlist | The example could not show hydration; the plan's "verifies inheritance" outcome was unreachable as written. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | E-01 writes `meta_ref_allowed_dirs` in `hpc_project/.pubrun.toml` and runs `show` from there; prototype gave `hydrated`. Recommendation strength: strong. |
| PR-003 | HIGH | IN-SCOPE | R4 anti-regression | `examples/verify_all.py::main` uses one `tempfile.TemporaryDirectory` for all scripts | A `.pubrun.toml` or other state written in the working directory would change every later example, including `minimal-research-workflow`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Rule 2 forbids config in the working directory; V-01 checks it is absent. Recommendation strength: strong. |
| PR-004 | MEDIUM | IN-SCOPE | R4 correctness | Shared `runs/` in `verify_all.py`; examples 09 and 11 use the latest run | "Latest run" selection would pick another example's run. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Rule 3 requires exact run directories or IDs; E-03 selects by `run.run_label`. Recommendation strength: strong. |
| PR-005 | MEDIUM | IN-SCOPE | R1 accuracy | Prototype: `pubrun.diff` on two runs with different `annotate` values reported only resource keys | E-02 implied `diff` shows the hyperparameter change; annotations live in `events.jsonl`, not the manifest. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | E-02 checks phase timing and data files from `diff --json` and shows hyperparameters through `eval_summary.json`. Recommendation strength: strong. |
| PR-006 | MEDIUM | IN-SCOPE | R3 secrets | Prototype archive: `runner` occurs inside `AW_RUNNER`; `_matches_identity_needles` uses word boundaries | A substring check for the username would fail falsely on CI, where the username is `runner`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | E-03 uses the validator's whole-word pattern and a 3-character minimum. Recommendation strength: strong. |
| PR-007 | MEDIUM | IN-SCOPE | R3 secrets | `.pre-commit-config.yaml` hooks `gitleaks` and `check-local-leaks` | A literal dummy key in the example could be flagged or teach a bad pattern. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Rule 7 builds the value at runtime; V-03 greps for a whole literal. Recommendation strength: strong. |
| PR-008 | MEDIUM | IN-SCOPE | R4 portability | `.github/workflows/ci.yml` job `test`: 3 OS, Python 3.8 to 3.14, `pytest tests/` | The plan did not say the smoke test runs the examples on Windows and old Python. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Rule 6 lists the portability constraints; V-05 records CI as outstanding. Recommendation strength: strong. |
| PR-009 | LOW | IN-SCOPE | R2 executability | `examples/09_cli_methods.py` and `11_cli_report.py` call `[sys.executable, "-m", "pubrun", ...]` | The plan gave no invocation or failure convention. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Rules 4, 5, and 8 set the invocation, `--json` parsing, failure exits, and docstring. Recommendation strength: medium. |
| PR-010 | MEDIUM | UNDER-SCOPE | R1 scope | `docs/research-use.md` "all 13 numbered scripts"; `CHANGELOG.md` `[Unreleased]` | Two more user documents state the example set; E-04 mixed documentation with harness runs. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Added both paths; split into E-04 (docs) and E-05 (harnesses). Recommendation strength: strong. |
| PR-011 | MEDIUM | IN-SCOPE | R2 validation | Original V-01 to V-04 | V-items said only "paste output" and would accept a pass without the key checks. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Each V-item names the command, the JSON fields, and the absence checks. Recommendation strength: strong. |
| PR-012 | MEDIUM | IN-SCOPE | S7 gate | Original gate: commit then "perform the post-gate lifecycle transition"; Deferred item had no carrier | No scope fence, honesty rule, or conditional lifecycle owner; deferred work had no carrier. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Five-point execution contract; `Carrier-Declined` and `Carrier: 85bad-mux86` rows. Recommendation strength: strong. |
| PR-013 | LOW | IN-SCOPE | P writing | Technical writing standard requirement 12 | Three multi-step processes with a branch and no diagram. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Mermaid flowchart added; names match the E-items. Recommendation strength: strong. |
| PR-014 | LOW | IN-SCOPE | R7 cross-plan | Orchestrator `25wic-kaz36` `- Scope-Paths:` | The orchestrator's union lacks `docs/research-use.md` and `CHANGELOG.md`, which this review added. This review may edit only `18suh-gin43`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | DEFERRED | The orchestrator's own review adds the two paths. Below the gate threshold; does not affect execution of `18suh-gin43`. Carrier: 25wic-kaz36. Recommendation strength: medium. |

### Decisions

| ID | Question | Chosen | Alternatives considered | Basis | Reversible |
|---|---|---|---|---|---|
| D-1 | Review tier for `18suh-gin43` | `standard` | `simple` | Tier Q2 and Q5 yes | yes |
| D-2 | Where does the HPC example put its allowlist? | `hpc_project/.pubrun.toml`, commands run from there | Working-directory `.pubrun.toml`; `allow_external_meta_ref = true` | `verify_all.py` shared directory; allowlist is the documented HPC pattern in `docs/hpc.md` | yes |
| D-3 | What does the ML example compare? | Phase timing and data files via `diff --json`; hyperparameters via `eval_summary.json` | Claim `diff` shows annotations | Prototype output | yes |
| D-4 | Username and hostname absence check | Whole-word pattern matching the validator | Substring test | `_matches_identity_needles`; `AW_RUNNER` false hit | yes |
| D-5 | Split E-04? | Yes, into E-04 (docs) and E-05 (harnesses) | Keep one item | One concern per item | yes |
| D-6 | Edit `tests/test_examples_smoke.py`? | Only if a run shows it cannot check a new example; else `--scope-ack` | Add per-example assertions now | Glob discovery already covers the new scripts | yes |

### Step S6

- Checked: whether the review's edits need another pass. E-04 was split (`- Highest E allocated:` advanced to 05, V-05 written), two Scope-Paths were added, and E-01 to E-03 were rewritten, so another pass was required. I re-read the revised plan against R1 to R4 and R7, confirmed each V-item maps to exactly one E-item, re-ran the whole-word identity check on the prototype archive (no hit), and ran `aw ipd lint --phase review-finalize`, which reports clean. No further finding.

AW-REVIEW: DONE


## Round 2

### Step P

- Checked: the complete text of `.aw/records/plans/pending/20261128-a1128-usecase-04-18suh-gin43-add-worked-hpc-array-ml-train-eval-and-exec-bundle-examples.ipd.md` against `.aw/system/workflows/technical-writing/technical-writing.md` requirements 1 through 12 and Section 11.1 code-citation rules. The plan was tracked and unchanged (`git status --short` empty), so no pre-review snapshot commit was needed. `aw ipd lint --phase author --agent` exited `0` (`outcome: clean`, 0 findings) before revision. Writing fixes: expanded HPC, ML, CLI, and UTF-8 on first use (requirement 1), aligned the Mermaid flowchart nodes (`A4`, `C2`, `C4`) with the updated E-01 and E-03 steps (requirement 12(d)-(e)), and kept all structural markers intact.

### Proofreading

#### Changes
| Location | Old text summary | New text summary | Reason |
|---|---|---|---|
| Goal, Rule 4, E-03 Step 7 | Unexpanded acronyms HPC, ML, CLI, UTF-8 | Expanded on first use | Requirement 1 (PR-204) |
| Goal, Mermaid diagram, E-01 Step 4, Proposed changes, V-01 | Called `--job` an array rollup and omitted plain `status --json` | Explicitly checks both `status --json` (`array_groups` rollup) and `status --json --job` (per-task drill-down) | Accuracy (PR-201) |
| E-03 Step 7, Proposed changes | Unconditional `getpass.getuser()`/`socket.gethostname()` raw-text check | Container-safe `try/except`, skips degenerate tokens, checks bundled manifest identity fields and JSON string values | Accuracy and portability (PR-202) |
| E-04, E-05, V-05 | Hardcoded `16 passed` as the V-05 bar | Re-derived bar from `examples/[0-9]*.py` with 16 noted as authoring-time context | Rubric G re-derivation rule (PR-203) |
| V-04 | GNU-only `grep -nP` dash check | Portable Python one-liner dash check | Portability (PR-204) |

#### Issues
| ID | Location | Ambiguity | Information needed | Recommended answer | Recommendation strength |
|---|---|---|---|---|---|
| None | - | No unresolved proofreading ambiguity remains after Round 2 revisions. | None | None | very strong |

### Step T

1. No. The plan adds three example scripts and updates documentation; no spec, CLI option, output format, or configuration key changes.
2. Yes, in part. E-03 verifies share-safety redaction of a runtime dummy secret, username, and hostname, and committed scripts must not trip `gitleaks` or `check-local-leaks`.
3. No. Five execution items across two task groups covering three new example scripts, three documentation files, and one existing smoke test file.
4. Yes. `- Scope-Paths:` lists all seven files accurately.
5. Yes. Because `examples/verify_all.py` executes every example in one shared temporary directory and `tests/test_examples_smoke.py` runs across three operating systems and Python 3.8 to 3.14, a leaked config file, ambiguous run selector, or brittle identity check can break unrelated examples or CI.

AW-TIER: standard

### Step R1

- Checked: every cited file, command, symbol, and JSON key against the current checkout: `tests/test_examples_smoke.py::test_example_runs_and_creates_manifest`, `examples/verify_all.py::main`, `examples/` listing (`00`..`12`, 13 scripts), `README.md` lines 49-60 (`"no dedicated worked example yet"`, ``00_*` through `12_*``), `docs/research-use.md` line 45 (`"all 13 numbered scripts"`), `CHANGELOG.md` (`## [Unreleased]` > `### Documentation`), `src/pubrun/core.py::tracked_run` (`run_dir` property), `src/pubrun/core.py::diff`, `src/pubrun/core.py::report` (writes `{name}.json` in `run.run_dir`), `src/pubrun/tracker.py` (`self.run_dir` path creation), `src/pubrun/report/utils.py::_is_meta_ref_allowed`, `src/pubrun/report/diagnostics.py` (`parent_metadata` in `show --json`), `src/pubrun/analysis/regression.py::diff_phase_timings` (`phases[].name`), `src/pubrun/resources/default.toml` (`[diff].ignore_standard`, `[capture.environment].mode = "filtered"`, `[redaction]`), `src/pubrun/bundle/export.py` (`BundleExportResult.to_dict`, `BundleVerifyResult.to_dict`), `src/pubrun/bundle/share_safety.py` (`_DEGENERATE_IDENTITY_LOWER`, `_is_valid_identity_token`, `_matches_identity_needles`, `_is_scrub_skip_key`, `try/except` around `getpass.getuser()` and `socket.gethostname()`), `tests/test_slurm_grouping.py` (`--job` omits `array_groups`), and orchestrator `25wic-kaz36`.

### Step R2

- Checked: E/V bijection (5 E-items to 5 V-items), scope fence, dependencies, runtime-demonstration reachability, re-derivation convention, and execution contract. Found that Goal/Proposed changes claimed E-01 shows the `pubrun status` array rollup while E-01 Step 4 only ran `--job` (which omits `array_groups`), and Step 5 did not specify resolving `<task 0 run_dir>` to an absolute path when `cwd` is `hpc_project/` (PR-201). Found that E-05 and V-05 hardcoded `"16 passed"` as a V-item bar instead of re-deriving from `examples/[0-9]*.py` at execution time (PR-203). All five V-items are reachable via the scripts and harnesses created/invoked by E-01 through E-05.

### Step R3

- Checked: secret and identity handling in E-03. Confirmed `OPENAI_API_KEY` matches `DEFAULT_SECRET_REGEX` and is redacted under default `[capture.environment].mode = "filtered"`. Found that E-03 Step 7 called `getpass.getuser()`/`socket.gethostname()` without `try/except` and scanned raw JSON text without excluding `_DEGENERATE_IDENTITY_LOWER` (`"unknown"`, `"localhost"`, `"local"`) or JSON schema keys (such as `"user"`, `"host"`, `"run"`), which can cause false failures in containers or on machines with common usernames/hostnames (PR-202).

### Step R4

- Checked: engineering rubric (A, C, D, E, F), portability, idempotency, right-sizing, and doc sync. Found GNU-only `grep -nP` in V-04, missing `--force` for idempotent re-runs of `exec_demo/bundle.zip` in E-03 Step 5, and missing `p["name"]` key detail in E-02 Step 5 (PR-204). Each E-item is one focused, single-pass concern; no split is needed.

### Step R7

- Checked: consistency with orchestrator `25wic-kaz36` and sibling children `58pox-xop41`, `68wih-fot15`, and `85bad-mux86` in Set `a1128-usecase`. Confirmed that Round 1 deferred finding PR-014 is already resolved on disk: `25wic-kaz36` `- Scope-Paths:` now includes `docs/research-use.md` and `CHANGELOG.md`.

### Step S5

- Checked: open questions (none in the plan), Round 2 findings, and reversibility. All four Round 2 findings were fixed in place with Low Remediation Risk; every decision is reversible (`Reversible: yes`). Round 1 deferred PR-014 is already resolved in `25wic-kaz36`. No finding remains `OPEN` or `DEFERRED`, and no human question is needed.

### Findings

| ID | Severity | Scope | Area | Evidence | Finding | Remediation Risk | Decision | Resolution |
|---|---|---|---|---|---|---|---|---|
| PR-201 | MEDIUM | IN-SCOPE | R1 / R2 E-01 rollup vs drill-down | `18suh-gin43` Goal, E-01 Steps 4-5, Proposed changes; `tests/test_slurm_grouping.py:334-338`; `86duv-tig80` R-06 (`--job` omits `array_groups`) | Goal and Proposed changes claimed E-01 shows the `pubrun status` array rollup, but E-01 Step 4 only ran `status --json --job <id>` (ungrouped drill-down, which omits `array_groups`). Step 5 also ran `pubrun show <task 0 run_dir>` from `cwd=hpc_project/` without requiring an absolute path. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Updated E-01 Step 4 (plus Goal, diagram, Proposed changes, and V-01) to check both `status --json` (`array_groups` rollup) and `status --json --job` (per-task drill-down), and Step 5 to pass `str(Path(task0_run_dir).resolve())`. Recommendation strength: strong. |
| PR-202 | MEDIUM | IN-SCOPE | R3 / R4 E-03 identity check safety | `18suh-gin43` E-03 Step 7; `src/pubrun/bundle/share_safety.py:595,753-760,932-945,617-627` (`_DEGENERATE_IDENTITY_LOWER`, `_is_valid_identity_token`, `_is_scrub_skip_key`) | E-03 Step 7 called `getpass.getuser()`/`socket.gethostname()` without `try/except` and scanned raw JSON text without skipping degenerate tokens (`unknown`, `localhost`, `local`) or JSON keys (`user`, `host`, `run`), risking false failures in containers or on common usernames/hostnames. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Updated E-03 Step 7 (and Proposed changes) to wrap identity lookups in `try/except Exception`, skip tokens `< 3` chars or in `{"unknown", "localhost", "local"}`, verify bundled `manifest.json` identity fields are redacted, and scan JSON string values (not keys) plus non-JSON text. Recommendation strength: strong. |
| PR-203 | MEDIUM | IN-SCOPE | R2 re-derivation convention | `18suh-gin43` E-05 & V-05 (`16 passed`); `.aw/system/workflows/plan-review/steps/r2-executability.md:65` (collected test counts cannot serve as a V-item bar) | E-05 and V-05 hardcoded `16 passed` as the pass bar for the glob-driven `tests/test_examples_smoke.py`, violating Rubric G's re-derivation rule. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Rewrote E-05 and V-05 to require zero failures and zero skips across every script collected from `examples/[0-9]*.py` at execution time, explicitly naming the three new scripts (with 16 as authoring-time context). Recommendation strength: strong. |
| PR-204 | LOW | IN-SCOPE | P / R2 / R4 writing and portability | `18suh-gin43` Goal, Rule 4, E-02 Step 5, E-03 Step 5, V-04 (`grep -nP`); `src/pubrun/analysis/regression.py:373` (`phases[].name`) | Acronyms HPC, ML, CLI, and UTF-8 were unexpanded on first use; V-04 used GNU-only `grep -nP`; E-02 Step 5 omitted the `"name"` key on `phases` entries; E-03 Step 5 omitted `--force` for idempotent re-runs of `exec_demo/bundle.zip`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Expanded acronyms on first use, replaced `grep -nP` in V-04 with a portable Python one-liner, specified `p["name"]` in E-02 Step 5, and added `--force` in E-03 Step 5. Recommendation strength: medium. |

### Decisions

| ID | Question | Chosen | Alternatives considered | Basis | Reversible |
|---|---|---|---|---|---|
| D-201 | Should E-01 check both `status --json` (rollup) and `status --json --job` (drill-down)? | Yes; check both commands | Check only `--job` and drop "array rollup" from Goal | Goal explicitly targets array rollup; `86duv-tig80` R-06 specifies `array_groups` is emitted only without `--job` | yes |
| D-202 | How should E-03 Step 7 check username/hostname redaction without container/key false positives? | Wrap lookups in `try/except`, skip `< 3` chars and `_DEGENERATE_IDENTITY_LOWER`, verify bundled manifest identity fields, and scan JSON string values | Raw-text whole-word scan on all members | `src/pubrun/bundle/share_safety.py` lines 595, 753-760, 932-945 | yes |
| D-203 | How should V-05 express the smoke-test pass bar? | Require all collected `examples/[0-9]*.py` scripts to pass with zero failures/skips, naming the 3 new scripts (16 noted as context) | Hardcode `16 passed` | `.aw/system/workflows/plan-review/steps/r2-executability.md:65` | yes |

### Step S6

- Checked: whether Round 2 edits require another pass. No `E-*` or `V-*` item was added or removed, and neither `- Scope-Paths:` nor `- Item-Dependencies:` changed. I re-read the entire revised plan (lines 1-242) across Goal, Mermaid diagram, Rules 1-8, E-01..E-05, Proposed changes, Scope check, Spec / documentation sync, V-01..V-05, and the execution gate. The sweep caught one stale phrase in Proposed changes item 3 (still describing raw username/hostname absence without `--force` or non-degenerate qualification), which was reconciled in place. No further findings.

AW-REVIEW: DONE
