# IPD: Standardize versioned --json and --jsonl output and deterministic exit codes across pubrun read commands

- Date: 2026-11-28
- Kind: orchestrator
- Concern: Backlog item `w5gpy9` requires standardizing versioned `--json` and `--jsonl` machine-readable output and deterministic `0`/`1`/`2` exit codes across all seven pubrun Command-Line Interface (CLI) read commands (`status`, `show`, `inspect`, `diff`, `methods`, `roots`, `res`), emitting strict Request for Comments (RFC) 8259 JavaScript Object Notation (JSON) with `schema_version` and `pubrun_version` on Standard Output (`stdout`) while routing all warnings and notices to Standard Error (`stderr`).
- Scope: Coordination of four right-sized child plans for Set `wave2-json`: `hr8zi7` (Order 01: Python standard-library-only `src/pubrun/report/json_output.py` RFC 8259 JSON/JSON Lines (JSONL) envelope emitter, `src/pubrun/report/__init__.py` docstring update, host-path import-isolation guard in `tests/test_report_subpackage_integrity.py`, and unit tests in `tests/test_json_output.py`), `5rjn6a` (Order 02: structured payload and JSONL stream builders in `src/pubrun/report/diagnostics.py` and `src/pubrun/report/methods.py` plus unit tests in `tests/test_structured_read_builders.py`), `27ret4` (Order 03: CLI wiring across all seven read commands and aliases in `src/pubrun/__main__.py`, targeted updates to exact-key tests in `tests/test_roots.py` and `tests/test_reproducibility_e2e.py`, and end-to-end subprocess test matrix in `tests/test_json_cli_output.py`), and `faez0s` (Order 04: documentation sync across `docs/cli.md`, `docs/architecture.md`, `docs/functional_spec.md`, and `README.md` plus whole-Set verification). This orchestrator modifies no product code, tests, or documentation.
- Scope-Paths: .aw/records/plans/pending/20261128-wave2-json-00-lvduv6-standardize-versioned-json-and-jsonl-output-and-deterministi.ipd.md
- Item-Dependencies: executed:hr8zi7, executed:5rjn6a, executed:27ret4, executed:faez0s
- Status: executed
- Readiness: go-pending-approval
- Review-Depth: orchestrator
- Coverage: pass
- Coverage-Fingerprint: 9b88d380598827f60081660417b6ab055b67c8510b3b44c3518749a3ab300cf7
- Coverage-Checked: 2026-11-28 by host-default
- Short-Description: Orchestrate Set wave2-json delivering uniform RFC 8259 --json/--jsonl envelopes, stderr warning routing, and 0/1/2 exit codes across all pubrun read commands
- Work-Kind: feature
- Priority: medium
- From-Backlog: w5gpy9
- Set: wave2-json
- Order: 0
- Highest E allocated: 04
- Author: Antigravity
- Id: lvduv6

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md` (`.agents/workflows/technical-writing/technical-writing.md` in a legacy-layout install), including requirement 12 (diagrams).

## Workflow history

- 2026-11-29 executed (aw agy run model=Gemini-4-Neon-High): RETIRED as the orchestrator rollup step of a runner Set completion, not executed by an agent: every child of Set wave2-json reached executed, so the runner (run run-20261128T230842Z-4182069) retired this Order-0 plan as bookkeeping. Its own E-*/V-* items were NOT performed; the runner superseded them by enforcing the ordering, the isolation and the per-child merge gate. Justifying children: hr8zi7, 5rjn6a, 27ret4, faez0s.
- 2026-11-28 approved (aw set): status set to approved
- 2026-11-28 /plan-review (Antigravity): APPROVE WITH REVISIONS APPLIED; PR-001, PR-002, PR-003
- 2026-11-28 coverage pass (aw agy run): fingerprint 9b88d3805988, model by host-default
- 2026-11-28 coverage pass (aw agy run): fingerprint 40c53a91013c, model by host-default
- 2026-11-28 to-review (Antigravity): Authored review-ready orchestrator plan for Set wave2-json from backlog item w5gpy9.
- 2026-11-28 draft (Antigravity): created.

## Goal

Deliver all requirements of backlog item `w5gpy9` through four right-sized child plans so every pubrun read command (`status`, `show`/`report`, `inspect`, `diff`, `methods`, `roots`, `res`/`resources`/`cpu`/`mem`) emits strict RFC 8259 `--json` and `--jsonl` output with `schema_version` and `pubrun_version` on `stdout`, routes all warnings and notices to `stderr`, and enforces deterministic `0`/`1`/`2` exit codes.

### Set dependency architecture

The diagram below shows how the four child plans (`hr8zi7`, `5rjn6a`, `27ret4`, `faez0s`) sequence their dependencies and feed into Order 00 orchestrator retirement (`lvduv6`).

```mermaid
flowchart TD
    C1["01 hr8zi7: Shared RFC 8259 JSON/JSONL envelope emitter and isolation guard"]
    C2["02 5rjn6a: Structured read payload builders for show, res, and methods"]
    C3["03 27ret4: CLI wiring, stderr routing, exit codes, and end-to-end tests"]
    C4["04 faez0s: Documentation sync and whole-Set verification"]
    ORCH["00 lvduv6: Orchestrator retirement"]

    C1 --> C3
    C2 --> C3
    C3 --> C4
    C1 --> ORCH
    C2 --> ORCH
    C3 --> ORCH
    C4 --> ORCH
```

## Detailed Implementation Checklist (TODO)


> Its own E-*/V-* items were NOT performed; the runner superseded them by enforcing the ordering, the isolation and the per-child merge gate.

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: write for a modest executor that cannot hold much in its head. Each E-item is one step (one concern, about one file, executable in one focused pass) and its V-item names each unit it covers with its own check; a plan stays at about 5 E-items and 8 work Scope-Paths, else split it into more child plans (guidance, `IPD-Z603`). Accepted execution states: blocked, failed, pending, performed; terminal gate demands 'performed'.

### Task group 1: Child plan execution confirmation

- [ ] E-01 CONFIRM hr8zi7 REACHED executed
  - Depends on: none
  - Expected outcome: `.aw/records/plans/executed/20261128-wave2-json-01-hr8zi7-shared-rfc-8259-json-and-jsonl-envelope-emitter-and-host-imp.ipd.md` exists with `- Status: executed`, all `E-*` items `performed`, and all `V-*` items `pass`.
  - Execution state: pending

- [ ] E-02 CONFIRM 5rjn6a REACHED executed
  - Depends on: none
  - Expected outcome: `.aw/records/plans/executed/20261128-wave2-json-02-5rjn6a-structured-read-payload-builders-for-show-res-and-methods.ipd.md` exists with `- Status: executed`, all `E-*` items `performed`, and all `V-*` items `pass`.
  - Execution state: pending

- [ ] E-03 CONFIRM 27ret4 REACHED executed
  - Depends on: E-01, E-02
  - Expected outcome: `.aw/records/plans/executed/20261128-wave2-json-03-27ret4-cli-wiring-for-uniform-json-jsonl-stderr-routing-and-determi.ipd.md` exists with `- Status: executed`, all `E-*` items `performed`, and all `V-*` items `pass`.
  - Execution state: pending

- [ ] E-04 CONFIRM faez0s REACHED executed
  - Depends on: E-03
  - Expected outcome: `.aw/records/plans/executed/20261128-wave2-json-04-faez0s-documentation-sync-and-whole-set-verification-for-uniform-js.ipd.md` exists with `- Status: executed`, all `E-*` items `performed`, and all `V-*` items `pass`.
  - Execution state: pending

## Child IPDs, sequence, and dependencies

| Order | Id | File | What it does | Depends on |
|---|---|---|---|---|
| 01 | `hr8zi7` | `20261128-wave2-json-01-hr8zi7-shared-rfc-8259-json-and-jsonl-envelope-emitter-and-host-imp.ipd.md` | Build the Python standard-library-only `src/pubrun/report/json_output.py` strict RFC 8259 JSON/JSONL envelope emitter (`schema_version`, `pubrun_version`, non-finite float sanitization, `BrokenPipeError`-safe streaming, diff/config JSONL iterators, `--json`/`--jsonl` mutual exclusion), update `src/pubrun/report/__init__.py`, guard host-path import isolation across bare `import pubrun`, all six import modes, and same-process coexistence with callable `pubrun.report()` in `tests/test_report_subpackage_integrity.py`, and add unit tests in `tests/test_json_output.py`. | none |
| 02 | `5rjn6a` | `20261128-wave2-json-02-5rjn6a-structured-read-payload-builders-for-show-res-and-methods.ipd.md` | Add pure structured payload and JSONL builders (`build_show_payload`, `build_lock_only_logs_payload`, `iter_show_section_jsonl`, `build_resources_payload`, `iter_resources_jsonl`) to `src/pubrun/report/diagnostics.py` and `build_methods_payload` to `src/pubrun/report/methods.py` returning warnings separately without changing human text rendering, plus unit tests in `tests/test_structured_read_builders.py`. | none |
| 03 | `27ret4` | `20261128-wave2-json-03-27ret4-cli-wiring-for-uniform-json-jsonl-stderr-routing-and-determi.ipd.md` | Wire uniform `--json` and `--jsonl`, versioned envelopes, `stderr` warning/notice routing, and deterministic `0`/`1`/`2` exit codes across all seven read commands and aliases (`status`, `show`/`report`, `inspect`, `diff`, `methods`, `roots`, `res`/`resources`/`cpu`/`mem`) in `src/pubrun/__main__.py`, update the two exact-key assertions in `tests/test_roots.py` and `tests/test_reproducibility_e2e.py`, and add the end-to-end subprocess test matrix in `tests/test_json_cli_output.py`. | 01, 02 |
| 04 | `faez0s` | `20261128-wave2-json-04-faez0s-documentation-sync-and-whole-set-verification-for-uniform-js.ipd.md` | Synchronize `docs/cli.md`, `docs/architecture.md`, `docs/functional_spec.md`, and `README.md` with zero added Unicode em or en dashes, and execute the whole-Set test, coverage (`>= 78%`), three-platform `mypy` (`linux`, `win32`, `darwin`), leak-sanitization, dash-hygiene, isolated host-path import-isolation, and wheel-package path verification suite. | 03 |

## Completion criteria (the whole Set is done only when)

- `src/pubrun/report/json_output.py` provides strict RFC 8259 JSON and JSONL serialization (`schema_version: "1.0"`, `pubrun_version: pubrun.__version__`, non-dict and header-overwrite guards, non-finite float and path-key sanitization, cycle-safe traversal allowing shared non-circular references, `BrokenPipeError`-safe flushing and streaming, deterministic diff/config JSONL record iterators, and `--json`/`--jsonl` mutual exclusion), stays unimported on bare `import pubrun` and all six import modes while coexisting with callable `pubrun.report()`, and passes `tests/test_json_output.py`, `tests/test_report_subpackage_integrity.py`, and three-platform `mypy` (`linux`, `win32`, `darwin`). Owner: `hr8zi7`.
- `src/pubrun/report/diagnostics.py` and `src/pubrun/report/methods.py` expose structured JSON and JSONL builders for `show` (all depths using lazy `pubrun.report.reproducibility.assess_run`, `logs`/`env`/`packages`, lock-only logs, binary 10 mebibytes (MiB) `MAX_JSON_LOG_BYTES` JSON cap versus unbounded O(1)-memory eager-warning JSONL streaming), `res`/`cpu`/`mem` (all metrics, full-run summary versus `--last`-windowed samples, aligned process-tree series), and `methods` (single and `--all` aggregate) that return warnings separately for `stderr` routing while leaving human text output unchanged, verified by `tests/test_structured_read_builders.py`, existing diagnostics/methods regression suites, and three-platform `mypy`. Owner: `5rjn6a`.
- `src/pubrun/__main__.py` wires `--json` and `--jsonl` uniformly across `status`, `show`/`report` (including all five `show config` forms and single-run/multi-run lock-only `show logs`), `inspect`, `diff`, `methods`, `roots`, and `res`/`resources`/`cpu`/`mem` (preserving `_dump_strict_json` for out-of-scope commands and existing `_run_resources` mock expectations in `tests/test_cli.py`), emitting strict RFC 8259 JSON/JSONL with `schema_version` and `pubrun_version` and zero American National Standards Institute (ANSI) escapes on `stdout`, routing all warnings/notices to `stderr`, enforcing deterministic `0`/`1`/`2` exit codes, and passing `tests/test_json_cli_output.py`, `tests/test_roots.py`, `tests/test_reproducibility_e2e.py`, all existing CLI regression suites, and three-platform `mypy`. Owner: `27ret4`.
- `docs/cli.md`, `docs/architecture.md`, `docs/functional_spec.md`, and `README.md` document the standardized `--json`/`--jsonl` contracts, the `inspect` versus `rerun --preflight --json` key distinction, the `roots` functional specification, and exit codes with zero added Unicode em or en dashes, and whole-Set verification passes all 18 targeted Set/CLI/report test suites, full `pytest` (`--cov=src --cov-fail-under=78`, plus `-p randomly` when installed), three-platform `mypy` (`linux`, `win32`, `darwin`), `scripts/sanitize_paths.py --check --all`, concrete documentation dash checks, isolated fresh-subprocess host-path import isolation, and `pyproject.toml` wheel-package path checks. Owner: `faez0s`.

## Cross-IPD validation

- Disjoint `Scope-Paths` and parallel safety: `hr8zi7` (Order 01) and `5rjn6a` (Order 02) modify strictly disjoint file sets and have zero dependencies on each other; `27ret4` (Order 03, depending on `executed:hr8zi7` and `executed:5rjn6a`) integrates both into `src/pubrun/__main__.py` and verifies combined CLI behavior in `tests/test_json_cli_output.py`.
- `faez0s` (Order 04, depending on `executed:27ret4`) validates end-to-end integration across `hr8zi7`, `5rjn6a`, `27ret4`, and `faez0s` by running all 18 targeted Set and CLI/report regression suites, full `pytest` (`--cov=src --cov-fail-under=78`, plus `-p randomly` when installed), three-platform `mypy` (`linux`, `win32`, `darwin`), `scripts/sanitize_paths.py --check --all`, concrete documentation em/en dash checks, isolated fresh-subprocess host-path import isolation (`pubrun.report.json_output`, `diagnostics`, `methods`, `checks`), and `pyproject.toml` wheel-package path verification.

## Deferred / out of scope (with reason)

- Non-read or specialized commands (`rerun`, `self-check`, `bench`, `clean`, `combined`, `meta`, `run`, `init`, `cite`, `ui`) are excluded because backlog item `w5gpy9` scopes explicitly to `status`, `show`, `inspect`, `diff`, `methods`, `roots`, and `res` (and preserving `rerun --preflight --json` leaves its `j["assessment"]` assertion in `tests/test_reproducibility_e2e.py` unchanged because `assess_run()` is not mutated, while `27ret4` updates only the `inspect --json` assertion in that file).
  - Carrier-Declined: Outside the seven read commands requested by backlog item `w5gpy9`.
- Crash root-cause diagnostics (`crash_diagnosis` in `inspect` and `extensions` in `diff`) are handled separately by Set `wave2-diag`; `hr8zi7`'s additive envelope passes those keys through unchanged regardless of execution order.
  - Carrier: ewol09
- Out-of-band local Process Identifier (PID)/cgroup and Slurm reconciliation (`pubrun status --reconcile`) is tracked separately.
  - Carrier: iq836y
- Portable provenance bundle export (`pubrun bundle`) is tracked separately by Set `wave2-bundle`.
  - Carrier: n9ivn1

## Scope check

- Over-scope: none. Every child plan directly delivers strict RFC 8259 `--json`/`--jsonl` envelopes (`schema_version`, `pubrun_version`), `stderr` warning routing, deterministic `0`/`1`/`2` exit codes, tests, and documentation across the seven read commands named by backlog item `w5gpy9`.
- Under-scope: none. Every requirement of backlog item `w5gpy9` and every cross-cutting repository quality gate is assigned to an explicit child plan (`hr8zi7`, `5rjn6a`, `27ret4`, `faez0s`) in `## Child IPDs, sequence, and dependencies`.

## Required tests / validation

This orchestrator runs no commands directly. Each child runs its own targeted `pytest` and three-platform `mypy` (`linux`, `win32`, `darwin`) checks during execution (`hr8zi7` covering `tests/test_json_output.py` and `tests/test_report_subpackage_integrity.py`; `5rjn6a` covering `tests/test_structured_read_builders.py`, `tests/test_show_sections.py`, `tests/test_methods_multi.py`, `tests/test_diagnostics_seams.py`, `tests/test_reports.py`, and `tests/test_templates.py`; `27ret4` covering `tests/test_json_cli_output.py` plus 11 CLI regression suites), and child `faez0s` executes the whole-Set acceptance, all 18 targeted Set/CLI/report suites, full `pytest` with coverage (`>= 78%`, plus `-p randomly` when installed), three-platform `mypy` (`linux`, `win32`, `darwin`), `scripts/sanitize_paths.py --check --all`, concrete documentation em/en dash check, isolated fresh-subprocess host-path import isolation check, and `pyproject.toml` wheel-package path check.

## Open questions

None. All read-command parsers, existing JSON schemas, exact-key test assertions, host-path import isolation rules, and exit-code expectations are verified in `src/pubrun/__main__.py`, `src/pubrun/report/diagnostics.py`, `src/pubrun/report/methods.py`, `src/pubrun/roots.py`, `tests/test_roots.py`, `tests/test_reproducibility_e2e.py`, `tests/test_cli_negative_paths.py`, and `tests/test_report_subpackage_integrity.py`.

## Validation and cross-check (verify before reporting the Set complete)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'. Runtime-demonstration reachability rule: for each `V-*` item demanding the software be observed acting (such as a run, a dispatch, or a transition), as distinct from items demanding a diff, a file's content, or a test result (which are reachable by construction), name the code path that produces the observation or the sibling `E-*` that creates it, else the demand is UNDER-SCOPE.

- [ ] V-01 validates E-01
  - Required evidence: Pasted confirmation that `.aw/records/plans/executed/20261128-wave2-json-01-hr8zi7-shared-rfc-8259-json-and-jsonl-envelope-emitter-and-host-imp.ipd.md` exists, carries `- Status: executed`, has all `E-*` performed and all `V-*` passed, and passes `aw ipd lint --phase post-transition`.
  - Observed evidence:
  - Result: pending

- [ ] V-02 validates E-02
  - Required evidence: Pasted confirmation that `.aw/records/plans/executed/20261128-wave2-json-02-5rjn6a-structured-read-payload-builders-for-show-res-and-methods.ipd.md` exists, carries `- Status: executed`, has all `E-*` performed and all `V-*` passed, and passes `aw ipd lint --phase post-transition`.
  - Observed evidence:
  - Result: pending

- [ ] V-03 validates E-03
  - Required evidence: Pasted confirmation that `.aw/records/plans/executed/20261128-wave2-json-03-27ret4-cli-wiring-for-uniform-json-jsonl-stderr-routing-and-determi.ipd.md` exists, carries `- Status: executed`, has all `E-*` performed and all `V-*` passed, and passes `aw ipd lint --phase post-transition`.
  - Observed evidence:
  - Result: pending

- [ ] V-04 validates E-04
  - Required evidence: Pasted confirmation that `.aw/records/plans/executed/20261128-wave2-json-04-faez0s-documentation-sync-and-whole-set-verification-for-uniform-js.ipd.md` exists, carries `- Status: executed`, has all `E-*` performed and all `V-*` passed, and passes `aw ipd lint --phase post-transition`.
  - Observed evidence:
  - Result: pending

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

Execution contract (applies once approved by a human):
1. **Open questions and approval:** All open questions are resolved (zero open questions). No child plan may execute until explicit human approval is recorded (`aw ipd set approved wave2-json --by-human`).
2. **Scope declaration and execution order:** `- Scope-Paths:` declares only this orchestrator file (`.aw/records/plans/pending/20261128-wave2-json-00-lvduv6-standardize-versioned-json-and-jsonl-output-and-deterministi.ipd.md`); this Order-0 orchestrator performs no code, test, or documentation edits. `hr8zi7` (Order 01) and `5rjn6a` (Order 02) have disjoint `Scope-Paths` and may execute in parallel or in either order; `27ret4` (Order 03) executes after both reach `executed`; `faez0s` (Order 04) executes after `27ret4` reaches `executed`, each in an isolated worktree through the merge-and-revalidate gate. Any scope delta at manual finalization requires `--scope-reason` or `--scope-ack`.
3. **Validation honesty (hard requirement):** When finalized manually outside a runner, every `V-*` `Observed evidence:` field must paste actual verification command output from this workspace confirming each child plan reached `executed` and passed `aw ipd lint --phase post-transition`; never claim checks passed without running them.
4. **Commits and push policy:** Any manual lifecycle commit must use `aw commit` scoped strictly to this plan's files (never `git add -A`, bare `git add`, `git commit -a`, or raw `git commit`). Never push, tag, or publish.
5. **Lifecycle finalization:** Under `aw oc run` or `aw agy run`, once every child (`hr8zi7`, `5rjn6a`, `27ret4`, `faez0s`) reaches `executed`, the runner owns retiring `lvduv6` to `.aw/records/plans/executed/`. When finalized manually outside a runner, run `aw ipd lint --phase pre-transition` and then `aw ipd finalize lvduv6` only after every `E-*` item is `performed` and every `V-*` item is `pass`.
