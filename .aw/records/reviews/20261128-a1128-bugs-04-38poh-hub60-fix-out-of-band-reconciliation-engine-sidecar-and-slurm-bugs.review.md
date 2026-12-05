---
subject: 38poh-hub60
subject_type: ipd
---
<!-- aw-managed: review metadata lives in .aw/records/meta/38poh-hub60.jsonl; use aw show 38poh-hub60; agents read .aw/AGENT_QUICKSTART.md -->
# Review findings: ipd 38poh-hub60

## Round 1

### Step P

- Checked: the complete text of `.aw/records/plans/pending/20261128-a1128-bugs-04-38poh-hub60-fix-out-of-band-reconciliation-engine-sidecar-and-slurm-bugs.ipd.md` against `.aw/system/workflows/technical-writing/technical-writing.md` requirements 1 through 12. The plan was tracked and unchanged at HEAD `ab8363e`, so no pre-review snapshot commit was needed. `aw ipd lint --phase author --agent` before the review: outcome clean, 0 errors, 0 warnings, 6 `IPD-C802` info findings.

### Proofreading

#### Changes
| Location | Old text summary | New text summary | Reason |
|---|---|---|---|
| Goal | One sentence naming six fixes without explaining reconciliation | Paragraph explaining `pubrun status --reconcile` and the sidecar, then a numbered list of six defects with the symptom measured at HEAD | PR-001, requirement 2 |
| Goal diagram | Happy path only; no error, still-running, or unresolved branches | Adds the invalid-sidecar, `still_running`, `unresolved`, and write-error branches, each labelled with its E-item | PR-010, requirement 12 |
| Checklist | Five E-items; E-01 over three bugs, E-03 over two modules | Seven E-items; each source edit has numbered Changes with line references and one bullet per test with input and HEAD value | PR-002, PR-008 |
| E-02 | Strip list named `SACCT_START` and `SACCT_END` | Drop by `SQUEUE_` and `SACCT_` prefix, pin `SLURM_TIME_FORMAT`, keep `SLURM_CONF` and `SLURM_CLUSTERS` | PR-003 |
| E-03 / Proposed change 3 | "pattern-matched" vs "matching schema and status.py" | Schema patterns via `_ADAPTER_NAME_RE` and `_REASON_TOKEN_RE`; strictness difference with `status.py` stated | PR-004 |
| Spec / documentation sync | "N/A" | `docs/hpc.md`:220 and `docs/functional_spec.md`:594 updated in E-07 | PR-005 |
| V-01 to V-07 | "Paste pytest output showing passing tests" | Named diff hunks, named tests, `-p randomly`, bare `mypy` | PR-009 |
| Approval and execution gate | `standard`, one sentence | `exception` with cohesion rationale; five-point execution contract | PR-002, PR-011 |

#### Issues
| ID | Location | Ambiguity | Information needed | Recommended answer | Recommendation strength |
|---|---|---|---|---|---|

### Step T

- Checked: front matter (`- Kind: child`, `- Set: a1128-bugs`, `- Order: 4`, `- Item-Dependencies: none`), `- Scope-Paths:` (six paths), five E-items, and the row for `38poh-hub60` in orchestrator `20web-xix93` (line 93; its E-04 confirms `38poh-hub60` executed).

1. No: no spec, CLI option, output format, or schema change. `load_reconciliation` is exported but only gets stricter on malformed input.
2. No: none of the listed guarded areas. It does touch write-once data (`reconciliation.json`), which cannot be undone once written.
3. Moderate: four modules in one subsystem (`pubrun.reconcile`).
4. Yes, partly: the original Scope-Paths omitted the two docs that describe the Slurm environment.
5. Medium: a wrong finalized check writes a permanent sidecar onto a completed run; the changes are local and reversible in code.

AW-TIER: standard

### Step R1

- Checked: `src/pubrun/reconcile/engine.py` (`_FINALIZED_MANIFEST_OUTCOMES`:34, `_read_json_dict_readonly`:124, `_extract_manifest_outcome`:136, `_extract_raw_script`:249-270, finalized check :442-454, write path :536-580); `src/pubrun/reconcile/sidecar.py` (`_ADAPTER_NAME_RE` and `_REASON_TOKEN_RE` imports :26-27, builder checks :123-133, `load_reconciliation`:227-251, `json.dumps(..., sort_keys=True, allow_nan=False)` :324-325); `src/pubrun/writer.py::_sanitize_json_value`; `src/pubrun/reconcile/slurm.py` (`_ISO_TS_RE`:37, `_build_sacct_observation`:541-559, `_run_slurm_cmd`:728-750, observation loop :961-1005); `src/pubrun/reconcile/base.py` (`_DEFAULT_REGISTRY_LOCK` RLock :198, `_ensure_builtin_adapters_registered`:201-212, `register_adapter`:215-219); `src/pubrun/status.py` (`_load_reconciliation_sidecar`:409, finalized-over-lock :648-690 and :1268-1283, script fallback :819-827); `src/pubrun/exec_wrapper/identity.py`:772-781.
- Verified by probe (`BUG-25`): a lock plus a `completed` manifest and a stub returning `crashed` produced `reconciliation.json` (`stale sidecar: True`).
- Verified by probe (`BUG-26`): `reconcile_runs` raised `TypeError Object of type PosixPath is not JSON serializable` for an evidence `Path`; the failing run directory held only `.pubrun.lock`. `build_reconciliation_record` keeps `{1: "a", "b": 2}`, and `json.dumps(..., sort_keys=True)` then raises `TypeError '<' not supported between instances of 'str' and 'int'`.
- Verified by probe (`BUG-27`): `candidate_from_run_dir` on an `exec` manifest returned `raw_script: /usr/bin/env`.
- Verified by probe (`BUG-28`): `squeue` `CANCELLED` plus a `.extern`-only `sacct` row gave `observations: {}`.
- Verified by probe (`BUG-29`): the env passed to both commands holds `TZ` and `LC_ALL` only as overrides; all other variables are inherited. The Slurm man pages list no `SACCT_START` or `SACCT_END`; the real filter variables include `SQUEUE_STATES`, `SQUEUE_USERS`, `SQUEUE_NAMES`, `SQUEUE_ALL`, `SQUEUE_FEDERATION`, `SACCT_FEDERATION`, and `SACCT_LOCAL`.
- Verified by probe (`BUG-30` part 2): with `_DEFAULT_REGISTRY.get` wrapped so a thread calls `register_adapter(..., replace=True)` between the check and the register, `get_default_registry` raised `ValueError Reconciliation adapter 'slurm' is already registered`. This is the E-06 test design, so it fails at HEAD.
- Baseline: `python -m pytest tests/test_reconcile_core.py -q --no-cov -p no:cacheprovider` gave `38 passed in 0.84s`.

### Step R2

- Checked: E/V bijection (E-01 to E-07, V-01 to V-07), dependencies (E-04 on E-01, E-02, E-03, E-06; E-05 on E-01 to E-04 and E-06; E-07 on E-02), `- Scope-Paths:` against every file to change, and whether each V-item can be checked from pasted output.
- Found: E-01 covered three bugs and E-03 two modules with no stated changes or test inputs (PR-002, PR-008). V-items accepted "passing tests" without naming tests (PR-009). The original E-02 strip list could not be checked against real Slurm behavior (PR-003).
- Reachability: every V-item demands a diff or test output, so all are reachable by construction.
- `aw ipd lint --phase review-finalize --agent` after revision: outcome clean, 0 errors, 0 warnings, 1 info (`IPD-Z603`, the size advisory the gate's exception addresses).

### Step R3

- Checked: whether any new test can touch state outside `tmp_path`, call a real Slurm tool, or leak global state.
- The registry test runs in a fresh `sys.executable -c` subprocess, so the process-global default registry is never modified in the test process (PR-006).
- The environment test uses `monkeypatch.setenv`, which restores the variables, and a `fake_runner`; no real `squeue` or `sacct` runs.
- No secret or home path appears in any test input.

### Step R4

- Checked: A, C, D, E, F, right-sizing, and spec/documentation sync.
- A: no data migration. Existing sidecars written by pubrun satisfy the new load patterns, because the builder enforces the same regexes.
- C: the finalized check now matches `status.py`, which already trusts a finalized manifest over a leftover lock; the `exec` script order matches `status.py`:819-827.
- D: `87toy-yow49` duplicates `BUG-25`, `BUG-26`, and `BUG-30` part 1 (see R7).
- E: the original plan did not say what the write-time re-check records (PR-007); it now records `skipped_finalized` and writes nothing, and `key` is already in `resolved_keys` so no lower-priority adapter sees the run.
- F: evidence normalization stays with `87toy-yow49` E-02, with a carrier.
- Right-sizing: seven E-items trip `IPD-Z603`; see R6.
- Spec/doc sync: `docs/hpc.md`:220 and `docs/functional_spec.md`:594 describe the query environment and the fallback, both changed by E-02 (PR-005).

### Step R5

- Checked: the plan through the eight viewpoints in `.aw/system/workflows/release-review/00-run-protocol.md` (Review mindset: the eight reviewer personas).
- QA / QC: each fix has a test that fails at HEAD, with the HEAD value stated (PR-008).
- Testing and regression: existing tests that pin env and finalized behavior are named in each Expected outcome.
- UI / UX: no output change other than fewer wrong `crashed` verdicts.
- Architect: fixes stay in their modules; no new cross-module imports.
- Software engineer: the env rule is a prefix rule, not a list, so new Slurm filter variables are covered (PR-003).
- Power user: a user's `SQUEUE_STATES` or `SLURM_TIME_FORMAT` no longer breaks `--reconcile`.
- Novice: the Goal explains reconciliation and the sidecar before naming them (PR-001).
- Stakeholder: `BUG-25` writes a permanent wrong verdict on a successful run; it is the first change.

### Step R6

- Checked: whether the plan should become its own Set. Seven E-items over four modules in one subsystem exceed the guidance. Decision: no split. All six defects sit on the `reconcile_runs` to sidecar path, and the `20web-xix93` child table assigns them to one row, which this plan cannot change. An engine-and-sidecar plan and a Slurm plan remain a valid split; the gate names it.

### Step R7

- Checked: pending plans naming these files or functions. `87toy-yow49` (Set `a1128-edge`, Order 4, `to-review`) proposes the `BUG-25` fix (`EC-23`), the `BUG-26` fix plus evidence normalization (`EC-26`), the `BUG-30` part 1 fix (`EC-27`), and other `squeue` fallback work. `56pum-ciw49` (Set `a1128-perf`) and `75coc-tow30` (Set `a1128-test`) edit or test `reconcile/engine.py`.
- Duplicate work, not file overlap, is the concern: Project conventions now tell the executor to confirm an already-applied fix with this plan's tests and add only missing tests (PR-012). File overlap is handled by the runner's isolated worktrees and merge gate.

### Step S5

- Checked: whether any finding needs the human's decision. None does. Every fix restores the documented write-once and finalized-run contract. Keeping `SLURM_CLUSTERS` is the conservative choice, since removing it could change which cluster is queried. The size exception is reversible and the gate names the alternative split.

### Step S6

- Checked: E-06, E-07, V-06, and V-07 were added and Scope-Paths changed, so a second pass was run over the revised plan: dependencies, the E/V bijection, each new test against the code it targets (the E-06 design was run at HEAD and failed as stated), and lint at `review-finalize`. No new finding.

### Findings

| ID | Severity | Scope | Area | Evidence | Finding | Remediation Risk | Decision | Resolution |
|---|---|---|---|---|---|---|---|---|
| PR-001 | LOW | IN-SCOPE | Writing | Original Goal: one sentence; no explanation of reconciliation or the sidecar | A reader new to the subsystem could not tell what each defect breaks. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Goal explains `--reconcile` and the sidecar, then lists six defects with HEAD symptoms. |
| PR-002 | MEDIUM | IN-SCOPE | R6 right-sizing | Original E-01: three bugs; E-03: two modules | E-items were too broad for one focused pass. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | E-03 is sidecar only; new E-06 (base.py) and E-07 (docs); numbered Changes; `Size assessment: exception` with rationale. |
| PR-003 | HIGH | IN-SCOPE | R4 E correctness | Slurm man pages: no `SACCT_START`/`SACCT_END`; `SQUEUE_NAMES`, `SQUEUE_ALL`, `SACCT_FEDERATION`, `SACCT_LOCAL` exist | The strip list named nonexistent variables and missed real filter variables, so `BUG-29` would stay partly open. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Drop by `SQUEUE_` and `SACCT_` prefix; pin `SLURM_TIME_FORMAT`; keep `SLURM_CONF` and `SLURM_CLUSTERS`. |
| PR-004 | LOW | IN-SCOPE | R4 E precision | Proposed change 3 "pattern-matched" vs E-03 "matching schema and status.py"; `status.py`:435-440 checks non-empty only | The two statements disagreed about how strict the check is. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | E-03 uses `_ADAPTER_NAME_RE` and `_REASON_TOKEN_RE`; Project conventions state the difference with `status.py`; Deferred records why `status.py` stays. |
| PR-005 | LOW | UNDER-SCOPE | R4 doc sync | `docs/hpc.md`:220, `docs/functional_spec.md`:594 | Both docs describe the env as `TZ=UTC`, `LC_ALL=C` and the fallback as `sacct` unavailable only, which E-02 changes. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | E-07 updates both; paths added to Scope-Paths. |
| PR-006 | MEDIUM | UNDER-SCOPE | R3 test isolation | `base.py`:195-198 process-global registry; `tests/test_reconcile_cli.py`:240-315 subprocess pattern | A registry race test in the test process would modify global state and could not force the interleaving. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | E-06 test runs in a fresh subprocess with a deterministic `get` wrapper; probed at HEAD (raises `ValueError`). |
| PR-007 | MEDIUM | IN-SCOPE | R4 E completeness | `engine.py`:536-542; `resolved_keys` set before `try` | The plan did not say what the write-time re-check records or whether a lower adapter then sees the run. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | E-01 Change 2: record `skipped_finalized`, write nothing; key stays resolved. |
| PR-008 | MEDIUM | IN-SCOPE | R2 tests | Original Required tests: one-line topics, no inputs or HEAD values | Tests could pass at HEAD or test the wrong thing. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Each test names its class, inputs, expected values, and the HEAD value; mixed-key evidence case added. |
| PR-009 | MEDIUM | IN-SCOPE | R2 evidence | Original V-01 to V-05 | V-items accepted "passing tests" without naming tests or diff hunks; `mypy` scope unstated. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Each V-item names diff hunks and tests; V-05 uses bare `mypy` (pyproject `files = ["src/pubrun"]`, as CI); `-p randomly`. |
| PR-010 | LOW | IN-SCOPE | Writing (req. 12) | Original diagram: happy path only | The diagram omitted the error, still-running, and unresolved outcomes. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Diagram shows every outcome and the E-item that changes each step. |
| PR-011 | MEDIUM | UNDER-SCOPE | S7 execution contract | Original gate; six `IPD-C802` advisories | The gate lacked the scope fence, never-push, the rule against weakening a failing test, and lifecycle ownership. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Five-point execution contract with conditional runner or `aw ipd finalize 38poh-hub60` ownership. |
| PR-012 | MEDIUM | IN-SCOPE | R7 duplicate work | `87toy-yow49` `EC-23`, `EC-26`, `EC-27` | A pending plan proposes the same fixes; the plan gave no rule for an already-applied fix. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Already-applied rule in Project conventions; evidence normalization deferred to `87toy-yow49` with a carrier. |

### Decisions

| ID | Question | Chosen | Alternatives considered | Basis | Reversible |
|---|---|---|---|---|---|
| D-1 | Review tier for `38poh-hub60` | `standard` | `complex` | Tier Q1 and Q2 no; one subsystem; write-once data noted under Q5 | yes |
| D-2 | Split into more child plans? | No; seven E-items with a size exception | Engine-and-sidecar plan plus Slurm plan | One code path; `20web-xix93` child table cannot change from here | yes |
| D-3 | How to clean the Slurm environment | Drop `SQUEUE_*` and `SACCT_*` by prefix; pin `SLURM_TIME_FORMAT` | Fixed strip list; clean environment from scratch | Prefix covers all documented filters; keeping `SLURM_CONF` and `SLURM_CLUSTERS` preserves cluster selection | yes |
| D-4 | Strictness of `load_reconciliation` | Schema patterns | Non-empty strings like `status.py` | The builder already enforces the patterns, so no valid sidecar is rejected | yes |
| D-5 | Fix `BUG-26` by catching or by normalizing evidence | Catch `TypeError` here; normalization stays with `87toy-yow49` | Normalize in `write_reconciliation` | Smallest fix that saves the batch; avoids duplicating `87toy-yow49` E-02 | yes |

## Round 2

### Step P

- Checked: the complete text of `.aw/records/plans/pending/20261128-a1128-bugs-04-38poh-hub60-fix-out-of-band-reconciliation-engine-sidecar-and-slurm-bugs.ipd.md` against `.aw/system/workflows/technical-writing/technical-writing.md` requirements 1 through 12 after demotion from `reviewed` to `to-review`. `git status --short` was empty before review, and `aw ipd lint --phase author --agent` exited `0` (`outcome: clean`, `error: 0`, `warning: 0`, `info: 1` `IPD-Z603`). Prose structure, technical precision, and the Goal Mermaid diagram (requirement 12) remain clear and complete from Round 1; three concrete improvements were applied in place (PR-013 through PR-015).

### Proofreading

#### Changes
| Location | Old text summary | New text summary | Reason |
|---|---|---|---|
| Front matter | `- Status: to-review` (no `- Readiness:`) | `- Status: reviewed`, `- Readiness: go-pending-approval` | Finalize Round 2 review |
| Workflow history | Demotion entry at top | Prepended Round 2 `/plan-review` entry citing PR-013, PR-014, PR-015 | Record Round 2 outcome |
| E-01 Change 2 | `run_id=_extract_run_id(None, manifest_data)` | `run_id=_extract_run_id(None, manifest_data) or cand.run_id` | PR-014 |
| E-05, Required tests, V-05 | Bare `mypy` only ("exactly as CI does") | `mypy`, `mypy --platform win32`, and `mypy --platform darwin` matching CI (`CONTRIBUTING.md`:43-49) | PR-013 |
| E-06 | Unbounded `thread.join()` without thread-exception capture | Bounded 5-second join (`assert not thread.is_alive()`) and assertion that the worker thread raised no exception | PR-015 |

#### Issues
| ID | Location | Ambiguity | Information needed | Recommended answer | Recommendation strength |
|---|---|---|---|---|---|

### Step T

- Checked: front matter (`- Kind: child`, `- Set: a1128-bugs`, `- Order: 4`, `- Item-Dependencies: none`), eight `- Scope-Paths:`, seven E-items across four modules in `pubrun.reconcile` plus two docs, and orchestrator `20web-xix93` row 4.

1. No: no spec, CLI option, output format, or schema change (`load_reconciliation` only enforces existing schema patterns).
2. No: none of the listed security/commit/sandbox guard areas, though write-once sidecars cannot be overwritten once written.
3. Moderate: four modules in one subsystem (`pubrun.reconcile`) plus two user docs.
4. Yes: all eight modified paths are listed in `- Scope-Paths:`.
5. Medium: a wrong finalized check writes a permanent wrong sidecar; edits are local and reversible in code.

AW-TIER: standard

### Step R1

- Checked independently against the current workspace:
  - `src/pubrun/reconcile/engine.py`: verified `_as_optional_str` (lines 117-121), `_read_json_dict_readonly` (lines 124-133), `_extract_manifest_outcome` (lines 136-149), `_extract_run_id` (lines 152-168), `_extract_raw_script` (lines 249-270), finalized check gated on `if not has_any_lock:` (lines 442-454), terminal write path and `resolved_keys` (lines 536-592), `except (ReconciliationWriteError, OSError, ValueError)` (line 569), and summary aggregation from `outcomes_by_key` (lines 618-640). Confirmed `cand.run_id` fallback in Change 2 prevents dropping `run_id` if a finalized manifest omits `run.run_id` (PR-014).
  - `src/pubrun/status.py`: verified `raw_script_for_liveness` fallback order at lines 819-827 matches E-01 Change 4.
  - `src/pubrun/reconcile/slurm.py`: verified `_ISO_TS_RE` (lines 37-41, matches `%Y-%m-%dT%H:%M:%S`), `_run_slurm_cmd` (lines 728-754), and the observation loop `continue` bug (lines 968-972). Verified `tests/test_reconcile_slurm.py`:386-409 asserts `TZ`/`LC_ALL` individually without pinning exact env key count, and `test_squeue_terminal_fallback_when_sacct_unavailable` (lines 525-562) confirms the fallback assertion shape.
  - `src/pubrun/reconcile/sidecar.py` and `src/pubrun/reconcile/base.py`: verified `_ADAPTER_NAME_RE` and `_REASON_TOKEN_RE` (base.py:26-27, `\A...\Z` anchored so `.match` rejects trailing newlines; imported in sidecar.py:26-27), `load_reconciliation` (sidecar.py:227-251), `_DEFAULT_REGISTRY_LOCK` `RLock` (base.py:198), `_ensure_builtin_adapters_registered` (base.py:201-212), and `register_adapter` (base.py:215-219). Verified existing fixtures in `tests/test_reconcile_core.py` and `tests/test_reconcile_cli.py` (including `test_ansi_stripping_and_zero_dim_in_verbose_and_inspect` at line 450, which routes through `status.py`) will not regress under E-03.
  - `docs/hpc.md`:220, `docs/functional_spec.md`:594, and `CONTRIBUTING.md`:43-49 verified. Found factual inaccuracy in E-05 claiming bare `mypy` alone matches CI (PR-013).

### Step R2

- Checked: E/V bijection (E-01 through E-07, V-01 through V-07), dependency graph, `- Scope-Paths:` completeness, and V-item falsifiability.
- Found: E-05 and V-05 ran only bare `mypy` instead of all three CI platform checks (`mypy`, `mypy --platform win32`, `mypy --platform darwin`) documented in `CONTRIBUTING.md`:43-49 (PR-013).
- Reachability: every V-item demands pasted diffs or command output and is reachable by construction.

### Step R3

- Checked: test isolation, `-p randomly` safety, cross-platform portability, and deadlock/hang safety in E-06. Tightened E-06's subprocess registry test to use a bounded 5-second join (`assert not thread.is_alive()`) and assert that the worker thread recorded no exception (PR-015).

### Step R4

- Checked: A, C, D, E, F, right-sizing, and doc sync. All mechanisms verified sound against source files and existing tests; PR-013 and PR-014 closed the remaining validation and `run_id` fallback gaps.

### Step R5

- Checked through the eight reviewer personas:
  - Testing and regression: aligned E-05/V-05 with CI's three-platform `mypy` gate (PR-013) and bounded E-06's worker-thread join (PR-015).
  - Software engineer: preserved `cand.run_id` in E-01 Change 2 when a finalized manifest omits `run.run_id` (PR-014).
  - QA/QC, Architect, UI/UX, Power user, Novice, Stakeholder: verified Round 1 decisions remain sound with no regressions.

### Step R6

- Checked: Round 1's `Size assessment: exception` with cohesion rationale and non-blocking split alternative remain accurate and justified.

### Step R7

- Checked: confirmed `.aw/records/plans/pending/` still contains `87toy-yow49` (Order 4, `a1128-edge`), `56pum-ciw49` (Order 3, `a1128-perf`), and `75coc-tow30` (Order 2, `a1128-test`); `38poh-hub60`'s duplicate-work guidance and `87toy-yow49` carrier remain accurate.

### Step S5

- Checked: zero open questions require human decision under askme's three-way sort. All three Round 2 findings (PR-013 through PR-015) are Low remediation risk, resolved from repository evidence without changing scope or public contracts.

### Findings

| ID | Severity | Scope | Area | Evidence | Finding | Remediation Risk | Decision | Resolution |
|---|---|---|---|---|---|---|---|---|
| PR-013 | MEDIUM | IN-SCOPE | R2 CI parity | CONTRIBUTING.md:43-49; 38poh-hub60 E-05 line 115, V-05 line 222 | E-05 ran bare `mypy` only and claimed it matched CI, omitting `mypy --platform win32` and `mypy --platform darwin` that CI's `typecheck` job enforces. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Updated E-05, Required tests / validation, and V-05 to run `mypy`, `mypy --platform win32`, and `mypy --platform darwin`. |
| PR-014 | LOW | IN-SCOPE | R4 E-01 Change 2 completeness | src/pubrun/reconcile/engine.py:536-542; 38poh-hub60 E-01 line 68 | Setting `run_id=_extract_run_id(None, manifest_data)` in the write-time re-check drops `cand.run_id` if the finalized manifest omits `run.run_id`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Updated E-01 Change 2 to `run_id=_extract_run_id(None, manifest_data) or cand.run_id`. |
| PR-015 | LOW | IN-SCOPE | R3 E-06 test safety | 38poh-hub60 E-06 line 124 | Unbounded `thread.join()` in the E-06 subprocess test would hang until the 120-second subprocess timeout on a lock regression, and did not explicitly assert the worker thread raised no exception. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Added a 5-second bounded join (`not thread.is_alive()`) and thread-exception check to E-06. |

### Decisions

| ID | Question | Chosen | Alternatives considered | Basis | Reversible |
|---|---|---|---|---|---|
| D-6 | Keep `slurm.py` `squeue` fallback `detail` wording unchanged? | Yes; leave `detail` string unchanged and document widened fallback in `docs/hpc.md` and `docs/functional_spec.md` | Rewrite `detail` to say "no usable row" | Avoids unnecessary string churn; docs and `evidence["query_source"]` already record the fallback cleanly | yes |

### Step S6

- Checked: re-read the full diff of `.aw/records/plans/pending/20261128-a1128-bugs-04-38poh-hub60-fix-out-of-band-reconciliation-engine-sidecar-and-slurm-bugs.ipd.md` after applying PR-013 through PR-015. Confirmed E-01, E-05, E-06, Required tests / validation, and V-05 agree with zero contradictions or stale counts ("both commands"). Verified `aw ipd lint --phase review-finalize --agent` exits `0` (`0` errors, `0` warnings) and `aw check reviews --agent` exits `0` (`conforms`).

AW-REVIEW: DONE
