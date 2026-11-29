# IPD: Add pubrun exec wrapper for arbitrary non-Python executables

- Date: 2026-11-28
- Kind: orchestrator
- Concern: Backlog item `knwww5` requires adding a dedicated `pubrun exec` Command-Line Interface (CLI) subcommand (preserving `pubrun run` for Python import-mode override) that wraps arbitrary non-Python executables (Rust, C++, R, DuckDB, containers) and records a schema-valid manifest, executable identity, process-tree Resident Set Size (RSS) and Central Processing Unit (CPU) usage, `--input`/`--output` file registration, a `PUBRUN_PARENT_RUN_ID` double-tracking guard, and Teletypewriter (TTY)-safe signal forwarding (avoiding `start_new_session=True` on interactive TTYs).
- Scope: Coordination of four right-sized child plans for Set `wave2-exec`: `ue4o74` (Order 01: manifest schema `$defs.executable_identity` + `"exec"` entrypoint type, target Process Identifier (PID) process-tree `ResourceWatcher` + `get_proc_io(pid=...)` + `record_rusage_floor`, and `PUBRUN_PARENT_RUN_ID` boot guard + `run.parent_run_id` linkage), `0838pf` (Order 02: stdlib-only `src/pubrun/exec_wrapper/` executable identity inspector, container parser, TTY-safe signal forwarder with Portable Operating System Interface (POSIX) `wait4` reaping, `run_exec` runner with `--input`/`--output` registration, and `[capture.exec]` defaults), `hnzvdb` (Order 03: downstream `status`, `show`, `res`/`cpu`/`mem`, `inspect`/reproducibility, and `methods` support for `entrypoint_type == "exec"` manifests), and `bfzzgp` (Order 04: `pubrun exec` CLI wiring in `src/pubrun/__main__.py`, end-to-end CLI tests, documentation sync across `docs/` and `README.md`, and whole-Set verification). This orchestrator modifies no product code, tests, or documentation.
- Scope-Paths: .aw/records/plans/pending/20261128-wave2-exec-00-aibu4s-add-pubrun-exec-wrapper-for-arbitrary-non-python-executables.ipd.md
- Item-Dependencies: executed:ue4o74, executed:0838pf, executed:hnzvdb, executed:bfzzgp
- Status: executed
- Readiness: go-pending-approval
- Review-Depth: orchestrator
- Coverage: pass
- Coverage-Fingerprint: d2c97563760dbae445398a3a437fc7fb787361b3f858aa3c67684cb9236c0451
- Coverage-Checked: 2026-11-28 by host-default
- Short-Description: Orchestrate Set wave2-exec delivering pubrun exec wrapper, executable identity, tree RSS/CPU, --input/--output registration, PUBRUN_PARENT_RUN_ID guard, and TTY-safe signal forwarding
- Work-Kind: feature
- Priority: high
- From-Backlog: knwww5
- Set: wave2-exec
- Order: 0
- Highest E allocated: 04
- Author: Antigravity
- Id: aibu4s

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md` (`.agents/workflows/technical-writing/technical-writing.md` in a legacy-layout install), including requirement 12 (diagrams).

## Workflow history

- 2026-11-29 executed (aw agy run model=Gemini-4-Neon-High): RETIRED as the orchestrator rollup step of a runner Set completion, not executed by an agent: every child of Set wave2-exec reached executed, so the runner (run run-20261128T230842Z-4182069) retired this Order-0 plan as bookkeeping. Its own E-*/V-* items were NOT performed; the runner superseded them by enforcing the ordering, the isolation and the per-child merge gate. Justifying children: ue4o74, 0838pf, hnzvdb, bfzzgp.
- 2026-11-28 approved (aw set): status set to approved
- 2026-11-28 /plan-review (Antigravity): APPROVE WITH REVISIONS APPLIED; PR-001, PR-002, PR-003
- 2026-11-28 coverage pass (aw agy run): fingerprint d2c97563760d, model by host-default
- 2026-11-28 coverage pass (aw agy run): fingerprint fd21ea31cffa, model by host-default
- 2026-11-28 to-review (aw set): Authored review-ready orchestrator plan for Set wave2-exec from backlog item knwww5
- 2026-11-28 draft (Antigravity): created.

## Goal

Deliver all requirements of backlog item `knwww5` through four ordered, right-sized child plans so users can wrap arbitrary non-Python executables with `pubrun exec` while keeping `pubrun run` unchanged for Python import-mode overrides.

### Set dependency architecture

The flowchart below shows the execution order and dependency edges across the four child plans of Set `wave2-exec` (`ue4o74`, `0838pf`, `hnzvdb`, and `bfzzgp`, with `0838pf` and `hnzvdb` eligible to run in parallel after `ue4o74`) feeding into Order 00 orchestrator retirement (`aibu4s`).

```mermaid
flowchart TD
    C1["01 ue4o74: Manifest schema, target-PID tree ResourceWatcher, and PUBRUN_PARENT_RUN_ID guard"]
    C2["02 0838pf: Executable identity, TTY-safe signal forwarder, and pubrun.exec_wrapper runner"]
    C3["03 hnzvdb: Downstream status, show, reproducibility, and methods exec support"]
    C4["04 bfzzgp: pubrun exec CLI, docs sync, and whole-Set verification"]
    ORCH["00 aibu4s: Orchestrator retirement"]

    C1 --> C2
    C1 --> C3
    C1 --> C4
    C2 --> C4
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

- [ ] E-01 CONFIRM ue4o74 REACHED executed
  - Depends on: none
  - Expected outcome: `.aw/records/plans/executed/20261128-wave2-exec-01-ue4o74-manifest-schema-executable-identity-target-pid-tree-resource.ipd.md` exists with `- Status: executed`, all `E-*` items `performed`, and all `V-*` items `pass`.
  - Execution state: pending

- [ ] E-02 CONFIRM 0838pf REACHED executed
  - Depends on: E-01
  - Expected outcome: `.aw/records/plans/executed/20261128-wave2-exec-02-0838pf-executable-identity-inspector-tty-safe-signal-forwarder-and.ipd.md` exists with `- Status: executed`, all `E-*` items `performed`, and all `V-*` items `pass`.
  - Execution state: pending

- [ ] E-03 CONFIRM hnzvdb REACHED executed
  - Depends on: E-01
  - Expected outcome: `.aw/records/plans/executed/20261128-wave2-exec-03-hnzvdb-downstream-status-show-reproducibility-and-methods-support-f.ipd.md` exists with `- Status: executed`, all `E-*` items `performed`, and all `V-*` items `pass`.
  - Execution state: pending

- [ ] E-04 CONFIRM bfzzgp REACHED executed
  - Depends on: E-01, E-02, E-03
  - Expected outcome: `.aw/records/plans/executed/20261128-wave2-exec-04-bfzzgp-wire-pubrun-exec-cli-subcommand-synchronize-docs-and-run-who.ipd.md` exists with `- Status: executed`, all `E-*` items `performed`, and all `V-*` items `pass`.
  - Execution state: pending

## Child IPDs, sequence, and dependencies

| Order | Id | File | What it does | Depends on |
|---|---|---|---|---|
| 01 | `ue4o74` | `20261128-wave2-exec-01-ue4o74-manifest-schema-executable-identity-target-pid-tree-resource.ipd.md` | Extend `schemas/manifest.schema.json` with `"exec"` entrypoint type and `$defs.executable_identity`, parameterize `src/pubrun/capture/resources.py::ResourceWatcher` and `src/pubrun/capture/system_metrics.py::get_proc_io` for target `root_pid` + `record_rusage_floor`, implement the `PUBRUN_PARENT_RUN_ID` boot guard in `src/pubrun/core.py` and `run.parent_run_id` linkage in `src/pubrun/tracker.py`, and add tests in `tests/test_manifest_schema.py` and `tests/test_exec_foundation.py`. | none |
| 02 | `0838pf` | `20261128-wave2-exec-02-0838pf-executable-identity-inspector-tty-safe-signal-forwarder-and.ipd.md` | Build the stdlib-only `src/pubrun/exec_wrapper/` package (`identity.py`, `signals.py`, `runner.py`) with executable identity + bounded Secure Hash Algorithm 256-bit (SHA-256) + container parsing + allowlisted-only version probes, TTY-safe signal forwarding (never `start_new_session=True` on interactive TTYs), POSIX `wait4` reaping, `--input`/`--output` registration, `PUBRUN_PARENT_RUN_ID` guard, and `[capture.exec]` defaults in `src/pubrun/resources/default.toml`, plus unit/integration tests in `tests/test_exec_identity.py` and `tests/test_exec_runner.py`. | 01 |
| 03 | `hnzvdb` | `20261128-wave2-exec-03-hnzvdb-downstream-status-show-reproducibility-and-methods-support-f.ipd.md` | Update `src/pubrun/status.py`, `src/pubrun/report/diagnostics.py`, `src/pubrun/report/reproducibility.py`, and `src/pubrun/report/methods.py` to render and assess `entrypoint_type == "exec"` manifests, `invocation.executable`, `run.parent_run_id`, and suppressed `python`/`packages` honestly across `status`, `show`, `res`/`cpu`/`mem`, `inspect`, and `methods`, plus unit tests in `tests/test_exec_consumers.py`. | 01 |
| 04 | `bfzzgp` | `20261128-wave2-exec-04-bfzzgp-wire-pubrun-exec-cli-subcommand-synchronize-docs-and-run-who.ipd.md` | Wire `pubrun exec` into `src/pubrun/__main__.py` (preserving `pubrun run` unchanged, protecting child flags in `_preprocess_argv*`, and supporting non-Python lock-only `rerun`), add end-to-end CLI tests in `tests/test_exec_cli.py`, synchronize `docs/cli.md`, `docs/architecture.md`, `docs/functional_spec.md`, `docs/manifest.md`, and `README.md`, and execute the whole-Set test, coverage, three-platform `mypy`, packaging, and leak-sanitization suite. | 01, 02, 03 |

## Completion criteria (the whole Set is done only when)

- `schemas/manifest.schema.json` validates `"exec"` manifests with `$defs.executable_identity` (including explicit `container` sub-property types) and `run.parent_run_id` while keeping all existing manifests valid; `src/pubrun/capture/resources.py::ResourceWatcher` and `src/pubrun/capture/system_metrics.py::get_proc_io` monitor a target `root_pid` process tree with PID validation, post-`stop()` `record_rusage_floor` / `capture_state` invariants, and zero-argument monkeypatch + Win32 `_WIN_RSS_API` compatibility; and `src/pubrun/core.py::_execute_boot_sequence` + `src/pubrun/tracker.py::Run` enforce the `PUBRUN_PARENT_RUN_ID` auto-start double-tracking guard and record `parent_run_id` in both `.pubrun.lock` and `manifest["run"]["parent_run_id"]` on nested/explicit runs. Owner: `ue4o74`.
- `src/pubrun/exec_wrapper/` (`identity.py`, `signals.py`, `runner.py`) and `[capture.exec]` / `PUBRUN_PARENT_RUN_ID` / `PUBRUN_ALLOW_NESTED` in `src/pubrun/resources/default.toml` record schema-valid manifests (honoring `ArtifactWriter`'s fork guard and complete live `.pubrun.lock` fields with `exec_wrapper=True`), executable identity (magic-byte format, bounded SHA-256, container metadata, allowlisted-only version probes, and redacted `invocation.inputs`), target process-tree RSS/CPU with POSIX `wait4` `rusage` floor, `--input` and deferred `--output` file registration, `PUBRUN_PARENT_RUN_ID` propagation and nested guard, deadlock-free console teeing, Ghost Mode fallback, exit codes `126`/`127`/`128+N`, and TTY-safe signal forwarding (`start_new_session=False` on interactive TTYs, `start_new_session=True` + `os.killpg` on POSIX non-TTY). Owner: `0838pf`.
- `src/pubrun/status.py`, `src/pubrun/report/diagnostics.py`, `src/pubrun/report/reproducibility.py`, and `src/pubrun/report/methods.py` render and assess `entrypoint_type == "exec"` manifests cleanly across `status` (including `close_out_crashed_run` and `render_inspect`/`render_verbose_list`), `show` (`print_report`, `_print_packages_block`), `res`/`cpu`/`mem` (`print_resources_report`), `inspect` (base and `--preflight`, skipping `subprocess_tracking_off`/`sparse_or_legacy_manifest` false positives), and `methods` (single-run escaped Markdown/LaTeX and `generate_report_multi` `Executable` variance) with terminal sanitization (`_sanitize_inline`, no `Colors.DIM`) and without `<interactive or module>`, `None (vunknown)`, `Python unknown`, or false Python-runtime/package warnings while preserving exact existing behavior for Python runs. Owner: `hnzvdb`.
- `src/pubrun/__main__.py` exposes `pubrun exec` (listed under `Command groups:` `Setup & run:` and `Available core commands`) with lazy dispatch, strict exit-`2` validation, child-flag preservation in `_preprocess_argv*`, non-Python lock-only `pubrun rerun` reconstruction (with and without `sys_argv`), and untouched `pubrun run`; `docs/cli.md`, `docs/architecture.md`, `docs/functional_spec.md`, `docs/manifest.md`, and `README.md` document the feature with zero added Unicode em or en dashes; and all targeted tests, full `pytest` (`--cov=src --cov-fail-under=78`), three-platform `mypy`, `scripts/sanitize_paths.py --check --all`, host-import isolation (`pubrun.exec_wrapper` not loaded on `import pubrun`), and wheel-inclusion checks pass. Owner: `bfzzgp`.

## Cross-IPD validation

- Disjoint Scope-Paths and parallel safety: `ue4o74` (Order 01) establishes the schema, `ResourceWatcher(root_pid=...)`, and `PUBRUN_PARENT_RUN_ID` foundation; `0838pf` (Order 02) and `hnzvdb` (Order 03) depend only on `executed:ue4o74` and have strictly disjoint `Scope-Paths`, allowing parallel execution; `bfzzgp` (Order 04, depending on `executed:ue4o74`, `executed:0838pf`, and `executed:hnzvdb`) integrates all three into `src/pubrun/__main__.py` and runs the combined end-to-end and full regression suite.
- `0838pf` verifies that `run_exec` composes cleanly with `ue4o74` (`schemas/manifest.schema.json`, `ResourceWatcher(root_pid=...)`, `record_rusage_floor`, and the `PUBRUN_PARENT_RUN_ID` boot guard) using real subprocesses and `jsonschema` validation.
- `hnzvdb` verifies that `status`, `show`, `res`/`cpu`/`mem`, `inspect`/reproducibility (base and `--preflight`), and `methods` (single-run and multi-run) consume `ue4o74`-conforming `exec` manifests without regressing Python runs or host import isolation (`tests/test_report_subpackage_integrity.py`).
- `bfzzgp` verifies end-to-end integration across `ue4o74`, `0838pf`, `hnzvdb`, and `src/pubrun/__main__.py` via fresh-subprocess `pubrun exec` + `status`/`show`/`res`/`inspect`/`methods`/`rerun` tests in `tests/test_exec_cli.py`, full `pytest` (`--cov=src --cov-fail-under=78`), three-platform `mypy` (`linux`, `win32`, `darwin`), `scripts/sanitize_paths.py --check --all`, fresh-subprocess host-import isolation check, modified-line documentation em/en dash check, and wheel-inclusion check for `pubrun/exec_wrapper/`.

## Deferred / out of scope (with reason)

- Intercepting file opens inside non-Python binaries via `strace`, `ptrace`, or `LD_PRELOAD` is excluded; `pubrun exec` uses explicit `--input`/`--output` registration for zero-privilege portability across Linux, macOS, Windows, and High-Performance Computing (HPC) clusters.
  - Carrier-Declined: Backlog item `knwww5` specifies explicit `--input`/`--output` registration rather than Operating System (OS) syscall interception.
- Dedicated `exec`-specific Textual User Interface (TUI) widgets in `src/pubrun/tui/app.py` are excluded from this Set (baseline list/detail support is inherited automatically from `src/pubrun/status.py::RunInfo`).
  - Carrier-Declined: Not requested by backlog item `knwww5`.
- Uniform `--json`/`--jsonl` envelope standardization across pre-existing read commands (`status`, `show`, `inspect`, `diff`, `methods`, `roots`, `res`) is handled separately.
  - Carrier: w5gpy9
- Out-of-band local PID/cgroup and Slurm `squeue`/`sacct` reconciliation (`pubrun status --reconcile`) is handled separately.
  - Carrier: iq836y
- Sample-hashed directory fingerprinting for large dataset directories is handled separately.
  - Carrier: r5ywsa

## Scope check

- Over-scope: none. Every child plan maps directly to the dedicated `pubrun exec` subcommand, preserved `pubrun run`, manifest recording, executable identity, tree RSS/CPU, `--input`/`--output` registration, `PUBRUN_PARENT_RUN_ID` double-tracking guard, and TTY-safe signal forwarding required by backlog item `knwww5`, plus downstream read-path compatibility, documentation, and verification.
- Under-scope: none. Every requirement of backlog item `knwww5` and every cross-cutting quality gate is assigned to an explicit child plan (`ue4o74`, `0838pf`, `hnzvdb`, `bfzzgp`) in `## Child IPDs, sequence, and dependencies`.

## Required tests / validation

This orchestrator runs no commands directly. Each child runs its own targeted unit, schema, regression, and three-platform `mypy` checks during execution (`ue4o74` including `tests/test_capture.py`, `tests/test_env_capture.py`, `tests/test_platform_capture_seams.py`, `tests/test_runtime_safety.py`; `0838pf` including `tests/test_config.py`; and `hnzvdb` including `tests/test_reports.py`), and child `bfzzgp` executes the whole-Set acceptance, host-import isolation, packaging, and regression suite: `tests/test_exec_foundation.py`, `tests/test_exec_identity.py`, `tests/test_exec_runner.py`, `tests/test_exec_consumers.py`, `tests/test_exec_cli.py`, `tests/test_manifest_schema.py`, `tests/test_cli.py`, `tests/test_cli_seams.py`, `tests/test_cli_negative_paths.py`, `tests/test_resources.py`, `tests/test_import_modes.py`, `tests/test_status.py`, `tests/test_show_sections.py`, `tests/test_reproducibility_assessment.py`, `tests/test_methods_multi.py`, `tests/test_report_subpackage_integrity.py`, full `pytest tests/ -m "not slow" --cov=src --cov-fail-under=78` (plus `-p randomly` when `pytest-randomly` is installed), three-platform `mypy` (`linux`, `win32`, `darwin`), `scripts/sanitize_paths.py --check --all`, modified-line documentation em/en dash check, fresh-subprocess host-import isolation check, and wheel-inclusion check for `pubrun/exec_wrapper/`.

## Open questions

None. All schema definitions, `ResourceWatcher` process-tree polling, `file_io` registration semantics, `_execute_boot_sequence` hooks, TTY vs non-TTY POSIX session rules, and CLI preprocessing invariants are grounded in the current repository.

## Validation and cross-check (verify before reporting the Set complete)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'. Runtime-demonstration reachability rule: for each `V-*` item demanding the software be observed acting (such as a run, a dispatch, or a transition), as distinct from items demanding a diff, a file's content, or a test result (which are reachable by construction), name the code path that produces the observation or the sibling `E-*` that creates it, else the demand is UNDER-SCOPE.

- [ ] V-01 validates E-01
  - Required evidence: Pasted confirmation that `.aw/records/plans/executed/20261128-wave2-exec-01-ue4o74-manifest-schema-executable-identity-target-pid-tree-resource.ipd.md` exists, carries `- Status: executed`, has all `E-*` performed and all `V-*` passed, and passes `aw ipd lint --phase post-transition`.
  - Observed evidence:
  - Result: pending

- [ ] V-02 validates E-02
  - Required evidence: Pasted confirmation that `.aw/records/plans/executed/20261128-wave2-exec-02-0838pf-executable-identity-inspector-tty-safe-signal-forwarder-and.ipd.md` exists, carries `- Status: executed`, has all `E-*` performed and all `V-*` passed, and passes `aw ipd lint --phase post-transition`.
  - Observed evidence:
  - Result: pending

- [ ] V-03 validates E-03
  - Required evidence: Pasted confirmation that `.aw/records/plans/executed/20261128-wave2-exec-03-hnzvdb-downstream-status-show-reproducibility-and-methods-support-f.ipd.md` exists, carries `- Status: executed`, has all `E-*` performed and all `V-*` passed, and passes `aw ipd lint --phase post-transition`.
  - Observed evidence:
  - Result: pending

- [ ] V-04 validates E-04
  - Required evidence: Pasted confirmation that `.aw/records/plans/executed/20261128-wave2-exec-04-bfzzgp-wire-pubrun-exec-cli-subcommand-synchronize-docs-and-run-who.ipd.md` exists, carries `- Status: executed`, has all `E-*` performed and all `V-*` passed, and passes `aw ipd lint --phase post-transition`.
  - Observed evidence:
  - Result: pending

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

Execution contract (applies once approved by a human):
1. **Open questions and approval:** All open questions are resolved (zero open questions). No child plan may execute until explicit human approval is recorded (`aw ipd set approved wave2-exec --by-human`).
2. **Scope declaration and execution order:** `- Scope-Paths:` declares only this orchestrator file (`.aw/records/plans/pending/20261128-wave2-exec-00-aibu4s-add-pubrun-exec-wrapper-for-arbitrary-non-python-executables.ipd.md`); this Order-0 orchestrator performs no code, test, or documentation edits. `ue4o74` (Order 01) executes first; `0838pf` (Order 02) and `hnzvdb` (Order 03) have strictly disjoint `Scope-Paths` and may execute in parallel or in either order after `ue4o74`; `bfzzgp` (Order 04) executes after `ue4o74`, `0838pf`, and `hnzvdb` reach `executed`, each in an isolated worktree through the merge-and-revalidate gate. Any scope delta at manual finalization requires `--scope-reason` or `--scope-ack`.
3. **Validation honesty (hard requirement):** When finalized manually outside a runner, every `V-*` `Observed evidence:` field must paste actual verification command output from this workspace confirming each child plan reached `executed` and passed `aw ipd lint --phase post-transition`; never claim checks passed without running them.
4. **Commits and push policy:** Any manual lifecycle commit must use `aw commit` scoped strictly to this plan's files (never `git add -A`, bare `git add`, `git commit -a`, or raw `git commit`). Never push, tag, or publish.
5. **Lifecycle finalization:** Under `aw oc run` or `aw agy run`, once every child (`ue4o74`, `0838pf`, `hnzvdb`, `bfzzgp`) reaches `executed`, the runner owns retiring `aibu4s` to `.aw/records/plans/executed/`. When finalized manually outside a runner, run `aw ipd lint --phase pre-transition` and then `aw ipd finalize aibu4s` only after every `E-*` item is `performed` and every `V-*` item is `pass`.
