# Review findings: ipd hm25wu

- Subject-Id: hm25wu
- Subject-Type: ipd
- Reviewed-At: 2026-11-29
- Reviewer: Claude Opus 5.5
- Verdict: APPROVE WITH REVISIONS APPLIED

## Round 1

### Step P

- Checked: the complete text of `.aw/records/plans/pending/20261128-a1128-bugs-04-hm25wu-fix-out-of-band-reconciliation-engine-sidecar-and-slurm-bugs.ipd.md` against `.aw/system/workflows/technical-writing/technical-writing.md` requirements 1 through 12. The plan was tracked and unchanged at HEAD `ab8363e`, so no pre-review snapshot commit was needed. `aw ipd lint --phase author --agent` before the review: outcome clean, 0 errors, 0 warnings, 6 `IPD-C802` info findings.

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

- Checked: front matter (`- Kind: child`, `- Set: a1128-bugs`, `- Order: 4`, `- Item-Dependencies: none`), `- Scope-Paths:` (six paths), five E-items, and the row for `hm25wu` in orchestrator `u658v4` (line 93; its E-04 confirms `hm25wu` executed).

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
- D: `7q60g8` duplicates `BUG-25`, `BUG-26`, and `BUG-30` part 1 (see R7).
- E: the original plan did not say what the write-time re-check records (PR-007); it now records `skipped_finalized` and writes nothing, and `key` is already in `resolved_keys` so no lower-priority adapter sees the run.
- F: evidence normalization stays with `7q60g8` E-02, with a carrier.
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

- Checked: whether the plan should become its own Set. Seven E-items over four modules in one subsystem exceed the guidance. Decision: no split. All six defects sit on the `reconcile_runs` to sidecar path, and the `u658v4` child table assigns them to one row, which this plan cannot change. An engine-and-sidecar plan and a Slurm plan remain a valid split; the gate names it.

### Step R7

- Checked: pending plans naming these files or functions. `7q60g8` (Set `a1128-edge`, Order 4, `to-review`) proposes the `BUG-25` fix (`EC-23`), the `BUG-26` fix plus evidence normalization (`EC-26`), the `BUG-30` part 1 fix (`EC-27`), and other `squeue` fallback work. `6i97se` (Set `a1128-perf`) and `8h0pq4` (Set `a1128-test`) edit or test `reconcile/engine.py`.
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
| PR-011 | MEDIUM | UNDER-SCOPE | S7 execution contract | Original gate; six `IPD-C802` advisories | The gate lacked the scope fence, never-push, the rule against weakening a failing test, and lifecycle ownership. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Five-point execution contract with conditional runner or `aw ipd finalize hm25wu` ownership. |
| PR-012 | MEDIUM | IN-SCOPE | R7 duplicate work | `7q60g8` `EC-23`, `EC-26`, `EC-27` | A pending plan proposes the same fixes; the plan gave no rule for an already-applied fix. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Already-applied rule in Project conventions; evidence normalization deferred to `7q60g8` with a carrier. |

### Decisions

| ID | Question | Chosen | Alternatives considered | Basis | Reversible |
|---|---|---|---|---|---|
| D-1 | Review tier for `hm25wu` | `standard` | `complex` | Tier Q1 and Q2 no; one subsystem; write-once data noted under Q5 | yes |
| D-2 | Split into more child plans? | No; seven E-items with a size exception | Engine-and-sidecar plan plus Slurm plan | One code path; `u658v4` child table cannot change from here | yes |
| D-3 | How to clean the Slurm environment | Drop `SQUEUE_*` and `SACCT_*` by prefix; pin `SLURM_TIME_FORMAT` | Fixed strip list; clean environment from scratch | Prefix covers all documented filters; keeping `SLURM_CONF` and `SLURM_CLUSTERS` preserves cluster selection | yes |
| D-4 | Strictness of `load_reconciliation` | Schema patterns | Non-empty strings like `status.py` | The builder already enforces the patterns, so no valid sidecar is rejected | yes |
| D-5 | Fix `BUG-26` by catching or by normalizing evidence | Catch `TypeError` here; normalization stays with `7q60g8` | Normalize in `write_reconciliation` | Smallest fix that saves the batch; avoids duplicating `7q60g8` E-02 | yes |
