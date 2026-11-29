# Review findings: ipd iuo5kh

- Subject-Id: iuo5kh
- Subject-Type: ipd
- Reviewed-At: 2026-11-29
- Reviewer: OpenCode (Claude Opus 5.5)
- Verdict: APPROVE WITH REVISIONS APPLIED

## Round 1

### Step P

- Checked: the complete text of `.aw/records/plans/pending/20261128-a1128-usecase-04-iuo5kh-add-worked-hpc-array-ml-train-eval-and-exec-bundle-examples.ipd.md` against `.aw/system/workflows/technical-writing/technical-writing.md` requirements 1 through 12. The plan described each example in one long sentence, named a command that does not exist, used undefined terms (hydration, share-safe), and had no diagram although it describes three multi-step processes with a branch. The revision gives each example ordered steps, defines the terms in the Goal, and adds a Mermaid flowchart whose node names match the E-items.

### Proofreading

#### Changes
| Location | Old text summary | New text summary | Reason |
|---|---|---|---|
| Goal | One sentence listing three workflows | Numbered list of the three examples, a terms list, and a flowchart | Requirements 2, 1, 9, 12 |
| Checklist preamble | Execution-state rule only | Eight rules every example must follow, each tied to harness code | PR-003, PR-004, PR-008, PR-009 |
| E-01 to E-03 | One sentence each | Ordered steps with exact commands, JSON fields to check, and measured prototype results | Requirements 2, 3, 6; PR-001, PR-002, PR-005, PR-006, PR-007 |
| E-04 | README edit plus harness run in one item | E-04 (README, `docs/research-use.md`, `CHANGELOG.md`) and E-05 (harness runs) | PR-010 |
| Conventions | Harness described as per-directory only | Shared directory of `verify_all.py`, CI platforms, real command names | PR-003, PR-008 |
| Deferred list | Item without carrier | `Carrier-Declined` and a `Carrier: ogpfbh` row | PR-012 |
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

- Checked: Set `a1128-usecase` and other Sets that edit the same files. Orchestrator `vyqd2t` lists `iuo5kh` as Order 04 with no dependency; siblings `ll3flk`, `1vjfcg`, `ogpfbh` do not edit `examples/`, `README.md`, or `tests/test_examples_smoke.py`. `1vjfcg` changes `pubrun exec --file-level` and preflight, and `ogpfbh` adds a Python `label` and status label display; neither changes the commands or fields E-01 to E-03 check, and the gate tells the executor to keep checks that still hold. Outside the Set, `cs3zg3` (Set `a1128-func`) edits `README.md` CLI Reference and summary sections, not "Examples"; the runner's worktree isolation and merge gate handle a same-file edit. `vslh3s` (Set `a1128-test`) runs `examples/verify_all.py` as validation and benefits from the new examples passing. The orchestrator `vyqd2t` `- Scope-Paths:` union lacks `docs/research-use.md` and `CHANGELOG.md`, which this review added (PR-014).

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
| PR-012 | MEDIUM | IN-SCOPE | S7 gate | Original gate: commit then "perform the post-gate lifecycle transition"; Deferred item had no carrier | No scope fence, honesty rule, or conditional lifecycle owner; deferred work had no carrier. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Five-point execution contract; `Carrier-Declined` and `Carrier: ogpfbh` rows. Recommendation strength: strong. |
| PR-013 | LOW | IN-SCOPE | P writing | Technical writing standard requirement 12 | Three multi-step processes with a branch and no diagram. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Mermaid flowchart added; names match the E-items. Recommendation strength: strong. |
| PR-014 | LOW | IN-SCOPE | R7 cross-plan | Orchestrator `vyqd2t` `- Scope-Paths:` | The orchestrator's union lacks `docs/research-use.md` and `CHANGELOG.md`, which this review added. This review may edit only `iuo5kh`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | DEFERRED | The orchestrator's own review adds the two paths. Below the gate threshold; does not affect execution of `iuo5kh`. Carrier: vyqd2t. Recommendation strength: medium. |

### Decisions

| ID | Question | Chosen | Alternatives considered | Basis | Reversible |
|---|---|---|---|---|---|
| D-1 | Review tier for `iuo5kh` | `standard` | `simple` | Tier Q2 and Q5 yes | yes |
| D-2 | Where does the HPC example put its allowlist? | `hpc_project/.pubrun.toml`, commands run from there | Working-directory `.pubrun.toml`; `allow_external_meta_ref = true` | `verify_all.py` shared directory; allowlist is the documented HPC pattern in `docs/hpc.md` | yes |
| D-3 | What does the ML example compare? | Phase timing and data files via `diff --json`; hyperparameters via `eval_summary.json` | Claim `diff` shows annotations | Prototype output | yes |
| D-4 | Username and hostname absence check | Whole-word pattern matching the validator | Substring test | `_matches_identity_needles`; `AW_RUNNER` false hit | yes |
| D-5 | Split E-04? | Yes, into E-04 (docs) and E-05 (harnesses) | Keep one item | One concern per item | yes |
| D-6 | Edit `tests/test_examples_smoke.py`? | Only if a run shows it cannot check a new example; else `--scope-ack` | Add per-example assertions now | Glob discovery already covers the new scripts | yes |

### Step S6

- Checked: whether the review's edits need another pass. E-04 was split (`- Highest E allocated:` advanced to 05, V-05 written), two Scope-Paths were added, and E-01 to E-03 were rewritten, so another pass was required. I re-read the revised plan against R1 to R4 and R7, confirmed each V-item maps to exactly one E-item, re-ran the whole-word identity check on the prototype archive (no hit), and ran `aw ipd lint --phase review-finalize`, which reports clean. No further finding.

AW-REVIEW: DONE
