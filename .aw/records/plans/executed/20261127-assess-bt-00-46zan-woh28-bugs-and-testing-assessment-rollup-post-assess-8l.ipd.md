---
id: 46zan-woh28
status: executed
---
<!-- aw-managed: metadata lives in .aw/records/meta/46zan-woh28.jsonl; use `aw show 46zan-woh28`; agents read .aw/AGENT_QUICKSTART.md -->
# IPD: Bugs and testing assessment rollup (post-assess-8l)

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md` (`.agents/workflows/technical-writing/technical-writing.md` in a legacy-layout install), including requirement 12 (diagrams).

## Concern

Consolidated remediation of 31 confirmed product bugs (8 High, 16 Medium, 7 Low) and 28 de-duplicated testing gaps (5 High, 17 Medium, 6 Low) identified by parallel `/assess bugs` and `/assess testing` audits on `pubrun` post-`assess-8l` (`512ee68` / `8f2aacd`).

## Scope

Coordinate ten file-disjoint child Implementation Plan Documents (IPDs) (`19dur-boj89`, `95pok-jif66`, `97zuv-vec42`, `83zos-xoh71`, `98rov-gut62`, `35voj-bej35`, `97puc-zis77`, `78cem-waw91`, `44jaz-mif46`, `36tab-qug20`) across `src/pubrun/`, `tests/`, `benchmarks/`, `docs/`, `.github/workflows/ci.yml`, `.github/scripts/`, `examples/verify_all.py`, and `tox.ini`. This orchestrator edits no product code, tests, docs, or CI files directly; all work is delegated to the ten child IPDs below.

## Goal

Fix all 31 confirmed correctness, security, data-integrity, and rendering defects and close all 28 de-duplicated testing, isolation, coverage, and Continuous Integration (CI) enforcement gaps discovered after Set `assess-8l` landed. All ten child IPDs have mutually disjoint `- Scope-Paths:` (73 distinct files across the Set) so they can be reviewed and executed safely in parallel without merge contention.

### Set execution topology

```mermaid
flowchart LR
    ORCH["46zan-woh28 (Order 00: Orchestrator)"]
    C01["19dur-boj89 (01: Core, Lock, Status)"]
    C02["95pok-jif66 (02: Redaction, Win Subprocess, Console, Liveness)"]
    C03["97zuv-vec42 (03: Explicit API, File I/O, Core Tests)"]
    C04["83zos-xoh71 (04: TUI Bugs and Security Tests)"]
    C05["98rov-gut62 (05: CLI, Combined, Diff Render, Diagnostics)"]
    C06["35voj-bej35 (06: Bench Env, Filesystem Probe, Scaling, Intake)"]
    C07["97puc-zis77 (07: Resources, Hardware, Repro, Snapshot Tests)"]
    C08["78cem-waw91 (08: Conftest Isolation and Assertion Hardening)"]
    C09["44jaz-mif46 (09: CI Packaging, Workflow Security, Tox)"]
    C10["36tab-qug20 (10: Slow Markers and Compat/Bench Hygiene)"]

    ORCH --> C01
    ORCH --> C02
    ORCH --> C03
    ORCH --> C04
    ORCH --> C05
    ORCH --> C06
    ORCH --> C07
    ORCH --> C08
    ORCH --> C09
    ORCH --> C10
```

## Detailed Implementation Checklist (TODO)


> Its own E-*/V-* items were NOT performed; the runner superseded them by enforcing the ordering, the isolation and the per-child merge gate.

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: write for a modest executor that cannot hold much in its head. Each E-item is one step (one concern, about one file, executable in one focused pass) and its V-item names each unit it covers with its own check; a plan stays at about 5 E-items and 8 work Scope-Paths, else split it into more child plans (guidance, `IPD-Z603`). Accepted execution states: blocked, failed, pending, performed; terminal gate demands 'performed'.

### Task group 1: Verify bug-fix and paired regression children reach `executed`

- [ ] E-01 CONFIRM 19dur-boj89 REACHED executed
  - Depends on: none
  - Expected outcome: Child `19dur-boj89` (Order 01: core lifecycle, lock ordering, config safety, status classification, and `docs/architecture.md` / `docs/functional_spec.md` sync) is finalized in `.aw/records/plans/executed/` with `- Status: executed`.
  - Execution state: pending

- [ ] E-02 CONFIRM 95pok-jif66 REACHED executed
  - Depends on: none
  - Expected outcome: Child `95pok-jif66` (Order 02: redaction security, Windows subprocess splitting, console resume, and liveness parity) is finalized in `.aw/records/plans/executed/` with `- Status: executed`.
  - Execution state: pending

- [ ] E-03 CONFIRM 97zuv-vec42 REACHED executed
  - Depends on: none
  - Expected outcome: Child `97zuv-vec42` (Order 03: explicit Application Programming Interface (API) `popen`/`print`/`phase`, file I/O streaming hash timing, and core/capture test hardening) is finalized in `.aw/records/plans/executed/` with `- Status: executed`.
  - Execution state: pending

- [ ] E-04 CONFIRM 83zos-xoh71 REACHED executed
  - Depends on: none
  - Expected outcome: Child `83zos-xoh71` (Order 04: Terminal User Interface (TUI) markup crash, live-to-completed hydration, stale panel reset, config expansion, and TUI archive/prune/pinning tests) is finalized in `.aw/records/plans/executed/` with `- Status: executed`.
  - Execution state: pending

- [ ] E-05 CONFIRM 98rov-gut62 REACHED executed
  - Depends on: none
  - Expected outcome: Child `98rov-gut62` (Order 05: Command-Line Interface (CLI) directory selectors, `--dir` expansion, bounded combined streaming, diff fast-path and array/ANSI render, show fixes, `docs/cli.md` sync, and run signal tests) is finalized in `.aw/records/plans/executed/` with `- Status: executed`.
  - Execution state: pending

- [ ] E-06 CONFIRM 35voj-bej35 REACHED executed
  - Depends on: none
  - Expected outcome: Child `35voj-bej35` (Order 06: bench `PUBRUN_*` environment isolation, filesystem mount-point live probing, `scaling_bench` scrub keys, `pull_submissions` retag, and benchmark test caching/isolation) is finalized in `.aw/records/plans/executed/` with `- Status: executed`.
  - Execution state: pending

### Task group 2: Verify testing coverage, isolation, and CI children reach `executed`

- [ ] E-07 CONFIRM 97puc-zis77 REACHED executed
  - Depends on: none
  - Expected outcome: Child `97puc-zis77` (Order 07: `ResourceWatcher` failure states, hardware parser/timeout boundaries, `meta_snapshot` containment, seed scan caps, and checks/methods coverage) is finalized in `.aw/records/plans/executed/` with `- Status: executed`.
  - Execution state: pending

- [ ] E-08 CONFIRM 78cem-waw91 REACHED executed
  - Depends on: none
  - Expected outcome: Child `78cem-waw91` (Order 08: `conftest.py` host user-config isolation and 7 module cache resets, tightened assertions, and signal sleep/pinning cleanup) is finalized in `.aw/records/plans/executed/` with `- Status: executed`.
  - Execution state: pending

- [ ] E-09 CONFIRM 44jaz-mif46 REACHED executed
  - Depends on: none
  - Expected outcome: Child `44jaz-mif46` (Order 09: CI `packaging` wheel bench enforcement with `pytest` and `PUBRUN_REQUIRE_WHEEL_TEST=1`, multi-line `run:`/`script:` workflow injection scan, `.github/scripts/` import-state isolation, `tox.ini` and `examples/verify_all.py` isolation, and dead CLI test monkeypatch/pinning fixes) is finalized in `.aw/records/plans/executed/` with `- Status: executed`.
  - Execution state: pending

- [ ] E-10 CONFIRM 36tab-qug20 REACHED executed
  - Depends on: none
  - Expected outcome: Child `36tab-qug20` (Order 10: `@pytest.mark.slow` markers, formatting-tolerant stdlib and structured PyYAML workflow assertions in `tests/test_compatibility.py`, and `sys.path`/`sys.modules` isolation in package/startup benchmark tests) is finalized in `.aw/records/plans/executed/` with `- Status: executed`.
  - Execution state: pending

## Child IPDs, sequence, and dependencies

| Order | Id | File | What it does | Depends on |
|---|---|---|---|---|
| 01 | `19dur-boj89` | `20261127-assess-bt-01-19dur-boj89-core-lifecycle-lock-ordering-config-safety-and-status-classi.ipd.md` | Fixes `BUG-C1`, `BUG-C2`, `BUG-C3`, `BUG-C4`, `BUG-C6`, `BUG-C7`, `BUG-C8`, `BUG-C9`, `BUG-C10`, plus `TEST-U11` (`close_out_crashed_run` + root skip guard in `tests/test_status.py`), and syncs `docs/architecture.md` and `docs/functional_spec.md`. | none |
| 02 | `95pok-jif66` | `20261127-assess-bt-02-95pok-jif66-redaction-security-windows-subprocess-splitting-console-resu.ipd.md` | Fixes `BUG-E1`, `BUG-E2`, `BUG-E4`, `BUG-E9` with behavioral security and capture regression tests. | none |
| 03 | `97zuv-vec42` | `20261127-assess-bt-03-97zuv-vec42-core-explicit-api-file-io-streaming-timing-and-capture-test.ipd.md` | Fixes `BUG-C5`, `BUG-E3` and closes `TEST-C1`/`TEST-I3` (4 `pubrun-hw` tests), `TEST-C2`, `TEST-C5`, `TEST-C6`, `TEST-C7` (manual `Path.cwd`), `TEST-C9` (`file_io`), and `TEST-I7` (`tests/test_runtime_safety.py` sleeps). | none |
| 04 | `83zos-xoh71` | `20261127-assess-bt-04-83zos-xoh71-tui-markup-crash-live-hydration-stale-panels-config-expansio.ipd.md` | Fixes `BUG-U1`, `BUG-U2`/`TEST-U2`, `BUG-U4`, `BUG-U5` (TUI `ConfigPanel`) and closes `TEST-U1`, `TEST-U5`, `TEST-U8`. | none |
| 05 | `98rov-gut62` | `20261127-assess-bt-05-98rov-gut62-cli-selectors-combined-streaming-diff-array-rendering-and-di.ipd.md` | Fixes `BUG-U3`, `BUG-U5` (CLI `--dir`), `BUG-U6`, `BUG-U7`, `BUG-U8`, `BUG-U9`, `BUG-U10`, `BUG-U11`, `BUG-U12`, closes `TEST-U4`, `TEST-U9`, and syncs `docs/cli.md`. | none |
| 06 | `35voj-bej35` | `20261127-assess-bt-06-35voj-bej35-bench-env-isolation-filesystem-live-probing-scaling-scrub-an.ipd.md` | Fixes `BUG-E5`, `BUG-E6`, `BUG-E7`, `BUG-E8` and closes `TEST-I5` (benchmark script test isolation) and `TEST-I6` (`benchmarks/test_benchmarks.py` harness caching). | none |
| 07 | `97puc-zis77` | `20261127-assess-bt-07-97puc-zis77-capture-resource-hardware-reproducibility-and-snapshot-test.ipd.md` | Closes `TEST-C3`, `TEST-C4`, `TEST-U6`, `TEST-U7`, and `TEST-U10` across capture, reproducibility, snapshot, checks, and methods suites. | none |
| 08 | `78cem-waw91` | `20261127-assess-bt-08-78cem-waw91-global-test-isolation-assertion-hardening-and-sleep-or-pinni.ipd.md` | Closes `TEST-C7` (`tests/conftest.py` + `load_user_config()`), `TEST-I4` (7 cache resets), `TEST-C8`, `TEST-C9` (`tests/test_signals.py`), `TEST-I7` (`tests/test_signals.py` sleeps), and `TEST-I10`. | none |
| 09 | `44jaz-mif46` | `20261127-assess-bt-09-44jaz-mif46-ci-packaging-wheel-bench-enforcement-workflow-security-scan.ipd.md` | Closes `TEST-I1`, `TEST-I2`, `TEST-I5` (`.github/scripts/test_extract_attachment_url.py`, `.github/scripts/test_validate_benchmark_submission.py`), `TEST-I8` (`tests/test_bench_command.py`, `tests/test_cli.py`), `TEST-I9` (`tox.ini`, `examples/verify_all.py`, CI), and `TEST-U3`. | none |
| 10 | `36tab-qug20` | `20261127-assess-bt-10-36tab-qug20-slow-test-markers-and-workflow-or-benchmark-test-isolation-c.ipd.md` | Closes `TEST-I6` (`@pytest.mark.slow` markers), `TEST-I8` (workflow checks in `tests/test_compatibility.py`), and `TEST-I5` (`sys.path`/`sys.modules` isolation in `tests/test_package_benchmark.py` and `tests/test_startup_benchmark.py`). | none |

## Completion criteria (the whole Set is done only when)

- Core lifecycle non-dict config guards, post-manifest lock removal, lockless `outcome: "running"` classification, `SystemExit`/`bool` exit codes, `find_run()` stripping/ambiguity, `_merge_and_migrate()` races, `close_out_crashed_run()` tests, and `docs/architecture.md`/`docs/functional_spec.md` updates are fixed and verified. Owner: `19dur-boj89`
- Redaction boolean-flag and `[REDACTED]]` leaks, Windows mid-token quote splitting, post-migration console error tracking, and liveness spy/Windows `ERROR_ACCESS_DENIED` parity are fixed and verified. Owner: `95pok-jif66`
- `pubrun.popen()` Portable Operating System Interface (POSIX) signal decoding, small-chunk streaming hash timing, symlink-escape containment tests, `file_io` pending-digest/concurrent cap tests, and the 4 `pubrun-hw` race tests in `tests/test_explicit_api.py` are fixed and verified. Owner: `97zuv-vec42`
- TUI `ActionsPanel` markup crash, `RunDetailsView` live-to-completed hydration, empty-run panel clearing, `ConfigPanel` `$VAR`/`~` expansion, and archive/prune/pinning tests are fixed and verified. Owner: `83zos-xoh71`
- CLI `status`/`combined` directory paths, `--dir` expansion, bounded `combined` streaming, `diff` direct-path guard, multiset array/American National Standards Institute (ANSI) diff rendering, `show <section> <run>` swap, `--last` upfront validation, `bench --prepare-submission` exit code, `show --utc`, `docs/cli.md` sync, and `pubrun run` signal forwarding tests are fixed and verified. Owner: `98rov-gut62`
- Packaged bench `PUBRUN_*` env isolation, mount-point live probing, `scaling_bench` scrub skip-key alignment, `pull_submissions` retag label handling, and `benchmarks/test_benchmarks.py` harness caching/isolation are fixed and verified. Owner: `35voj-bej35`
- `ResourceWatcher` failure states, `hardware.py` parser/timeout boundaries, `meta_snapshot` containment, `_has_recorded_seed_annotation` scan caps, and `checks.py`/`methods.py` coverage gaps are closed and verified. Owner: `97puc-zis77`
- `tests/conftest.py` host user-config isolation and 7 module-level cache resets, tightened assertions across API/edge/import/capture/events/signals suites, and fixed-sleep/private-slot cleanup are completed and verified. Owner: `78cem-waw91`
- CI `packaging` wheel bench enforcement (`pytest` + `PUBRUN_REQUIRE_WHEEL_TEST=1`), multi-line `run:`/`script:` workflow injection scanning, `.github/scripts/` import-state isolation, `examples/verify_all.py` CI and `XDG_CONFIG_HOME`/`APPDATA`/`PUBRUN_*` isolation, `tox.ini` `tui` and `[testenv:extra]` updates, and CLI/bench test-hygiene fixes are completed and verified. Owner: `44jaz-mif46`
- `@pytest.mark.slow` markers, formatting-tolerant stdlib and structured PyYAML workflow assertions in `tests/test_compatibility.py`, and `sys.path`/`sys.modules` isolation in `tests/test_package_benchmark.py` and `tests/test_startup_benchmark.py` are completed and verified. Owner: `36tab-qug20`

## Cross-IPD validation

- All ten child IPDs maintain strictly disjoint `- Scope-Paths:` across 73 distinct files (zero file overlap within Set `assess-bt`).
- Every bug-fixing child runs 3-OS `mypy` (Linux, `win32`, `darwin`) alongside its targeted `pytest -p randomly` suite (`19dur-boj89`, `95pok-jif66`, `97zuv-vec42`, `83zos-xoh71`, `98rov-gut62`, `35voj-bej35`).
- All testing-hardening children verify deterministic randomized execution (`pytest -p randomly`) and isolation contracts (`97puc-zis77`, `78cem-waw91`, `44jaz-mif46`, `36tab-qug20`); `44jaz-mif46` also validates CI workflow YAML, `tox.ini`, `tests/test_compatibility.py -k workflow`, `.github/scripts/` collection cleanliness, and `examples/verify_all.py`, while `36tab-qug20` validates `-m "not slow"` deselection and benchmark-test import cleanliness.

## Deferred / out of scope (with reason)

- Background `pubrun-hw` manifest refresh race specifically in `tests/test_explicit_api.py::test_report_and_artifact_reject_blank_and_reserved_names_case_insensitively`: already graduated from backlog item `58joq-ser94` into pending plan `59dif-cav55` (child `97zuv-vec42` fixes the other four affected tests in `tests/test_explicit_api.py` without touching that test).
  - Carrier: 59dif-cav55
  - Carrier-Evidence: .aw/records/plans/executed/20261127-pubrunhwfix-01-59dif-cav55-fix-background-pubrun-hw-manifest-refresh-race-in-test-repor.ipd.md
- Eager top-level import of `pubrun.capture.packages` from `src/pubrun/report/methods.py` when `capture.packages.mode == "off"`: already graduated from backlog item `97wit-gub19` into pending plan `15buf-ziq26`.
  - Carrier: 15buf-ziq26
  - Carrier-Evidence: .aw/records/plans/executed/20261127-avoidpubload-01-15buf-ziq26-avoid-loading-pubrun-capture-packages-from-report-methods-py.ipd.md
- `ResourceWarning: Implicitly cleaning up <HTTPError 302 ...>` observed once during `pytest tests/ -p randomly` (unclosed synthetic `urllib.error.HTTPError` collected during `tests/test_commit_identity.py`): non-failing warning from an existing mock object, low risk and outside the audited bug/testing rubric.
  - Carrier-Declined: Single non-failing garbage-collection warning from an existing mock `HTTPError`; zero functional or test-flakiness impact and not worth expanding test-suite scope outside the audited findings.

## Scope check

- Over-scope: none. Every child maps directly to concrete, reproduced bugs or empirically verified testing/coverage gaps from the parallel `/assess bugs` and `/assess testing` runs on HEAD `512ee68` / `8f2aacd`, with zero defect or test-case overlap against pending plans `59dif-cav55` (disjoint test method in `tests/test_explicit_api.py` relative to `97zuv-vec42`) and `15buf-ziq26` (disjoint test class in `tests/test_import_modes.py` relative to `78cem-waw91`), serialized safely by isolated worktrees and the merge-and-revalidate gate.
- Under-scope: none. All 31 confirmed bugs and all 28 de-duplicated testing findings (out of 30 raw findings across 3 testing slices, with `TEST-U2` merged into `BUG-U2` and `TEST-I3` merged into `TEST-C1`) are explicitly assigned to children `19dur-boj89` through `36tab-qug20`.

## Required tests / validation

This orchestrator executes no code or tests directly. Bug-fixing children (`19dur-boj89`, `95pok-jif66`, `97zuv-vec42`, `83zos-xoh71`, `98rov-gut62`, `35voj-bej35`) run targeted `pytest -p randomly` plus 3-OS `mypy` validation, testing-hardening children (`97puc-zis77`, `78cem-waw91`, `44jaz-mif46`, `36tab-qug20`) run targeted `pytest -p randomly` plus isolation/YAML/marker checks, and the runner's merge-and-revalidate gate validates the combined `main` HEAD as each child integrates.

## Open questions

None. All 31 bugs and 28 testing gaps have deterministic, unambiguous fixes anchored in existing `pubrun` contracts and test patterns.

## Validation and cross-check (verify before reporting the Set complete)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'. Runtime-demonstration reachability rule: for each `V-*` item demanding the software be observed acting (such as a run, a dispatch, or a transition), as distinct from items demanding a diff, a file's content, or a test result (which are reachable by construction), name the code path that produces the observation or the sibling `E-*` that creates it, else the demand is UNDER-SCOPE.

- [ ] V-01 validates E-01
  - Required evidence: `19dur-boj89` resides in `.aw/records/plans/executed/` with `- Status: executed`, all `E-*`/`V-*` items `performed`/`pass`, and pasted `aw ipd lint --phase post-transition` confirmation (`conforming`).
  - Observed evidence:
  - Result: pending

- [ ] V-02 validates E-02
  - Required evidence: `95pok-jif66` resides in `.aw/records/plans/executed/` with `- Status: executed`, all `E-*`/`V-*` items `performed`/`pass`, and pasted `aw ipd lint --phase post-transition` confirmation (`conforming`).
  - Observed evidence:
  - Result: pending

- [ ] V-03 validates E-03
  - Required evidence: `97zuv-vec42` resides in `.aw/records/plans/executed/` with `- Status: executed`, all `E-*`/`V-*` items `performed`/`pass`, and pasted `aw ipd lint --phase post-transition` confirmation (`conforming`).
  - Observed evidence:
  - Result: pending

- [ ] V-04 validates E-04
  - Required evidence: `83zos-xoh71` resides in `.aw/records/plans/executed/` with `- Status: executed`, all `E-*`/`V-*` items `performed`/`pass`, and pasted `aw ipd lint --phase post-transition` confirmation (`conforming`).
  - Observed evidence:
  - Result: pending

- [ ] V-05 validates E-05
  - Required evidence: `98rov-gut62` resides in `.aw/records/plans/executed/` with `- Status: executed`, all `E-*`/`V-*` items `performed`/`pass`, and pasted `aw ipd lint --phase post-transition` confirmation (`conforming`).
  - Observed evidence:
  - Result: pending

- [ ] V-06 validates E-06
  - Required evidence: `35voj-bej35` resides in `.aw/records/plans/executed/` with `- Status: executed`, all `E-*`/`V-*` items `performed`/`pass`, and pasted `aw ipd lint --phase post-transition` confirmation (`conforming`).
  - Observed evidence:
  - Result: pending

- [ ] V-07 validates E-07
  - Required evidence: `97puc-zis77` resides in `.aw/records/plans/executed/` with `- Status: executed`, all `E-*`/`V-*` items `performed`/`pass`, and pasted `aw ipd lint --phase post-transition` confirmation (`conforming`).
  - Observed evidence:
  - Result: pending

- [ ] V-08 validates E-08
  - Required evidence: `78cem-waw91` resides in `.aw/records/plans/executed/` with `- Status: executed`, all `E-*`/`V-*` items `performed`/`pass`, and pasted `aw ipd lint --phase post-transition` confirmation (`conforming`).
  - Observed evidence:
  - Result: pending

- [ ] V-09 validates E-09
  - Required evidence: `44jaz-mif46` resides in `.aw/records/plans/executed/` with `- Status: executed`, all `E-*`/`V-*` items `performed`/`pass`, and pasted `aw ipd lint --phase post-transition` confirmation (`conforming`).
  - Observed evidence:
  - Result: pending

- [ ] V-10 validates E-10
  - Required evidence: `36tab-qug20` resides in `.aw/records/plans/executed/` with `- Status: executed`, all `E-*`/`V-*` items `performed`/`pass`, and pasted `aw ipd lint --phase post-transition` confirmation (`conforming`).
  - Observed evidence:
  - Result: pending

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

1. **Open questions and approval:** Do not execute this Set until explicit human approval is recorded (`aw set approved assess-bt --by-human` or per-plan `aw ipd set approved <id6> --by-human`).
2. **Scope declaration:** `- Scope-Paths:` declares only this orchestrator file (`.aw/records/plans/pending/20261127-assess-bt-00-46zan-woh28-bugs-and-testing-assessment-rollup-post-assess-8l.ipd.md`). This orchestrator modifies no product code, tests, docs, or CI files directly; if manual finalization ever touches an out-of-scope file or leaves a declared path untouched, justify the delta at finalization with `--scope-reason` or `--scope-ack`. Stop and report only on a genuinely unsafe condition (such as a failed child retirement prerequisite or unresolvable concurrent-edit conflict).
3. **Validation honesty:** Every child validation and every manual orchestrator `V-*` verification MUST paste actual command output from this workspace verbatim; never claim verification without running the command.
4. **Commits and push policy:** Each child commits only its own declared `Scope-Paths` through `aw commit <child-id6> -- <paths>` (never `git add -A`, `git commit -a`, or raw `git commit`). Never push, tag, or publish without explicit human instruction.
5. **Lifecycle finalization:** When executed by a runner (`aw oc run` or `aw agy run`), the runner retires `46zan-woh28` to `.aw/records/plans/executed/` automatically once all ten children (`19dur-boj89` through `36tab-qug20`) reach `executed` on disk. When retired manually outside a runner, verify all ten `V-*` items pass, run `aw ipd lint --phase pre-transition` on `46zan-woh28`, and finalize via `aw ipd finalize 46zan-woh28` (never a hand-rolled `git mv` to `executed/`).
