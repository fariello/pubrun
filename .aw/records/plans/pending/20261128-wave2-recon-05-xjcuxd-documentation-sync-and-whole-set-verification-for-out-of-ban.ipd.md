# IPD: Documentation sync and whole-Set verification for out-of-band reconciliation

- Date: 2026-11-28
- Kind: child
- Concern: Backlog item `iq836y` introduces Command-Line Interface (CLI)-only `pubrun status --reconcile`, the immutable `reconciliation.json` sidecar (Portable Operating System Interface (POSIX) epoch floats, never mutating `manifest.json`), and the pluggable local Process Identifier (PID)/`boot_id`/control group (cgroup) and batched Slurm (`<= 200` IDs/call) reconciliation adapter architecture, requiring synchronized user and technical documentation and full-repository verification.
- Scope: Synchronize `docs/cli.md`, `docs/hpc.md`, `docs/manifest.md`, `docs/architecture.md`, `docs/functional_spec.md`, and `README.md` with zero added Unicode em or en dashes in user-facing prose, and run whole-Set verification covering targeted reconciliation suites, full `pytest` with coverage `>= 78%`, three-platform `mypy` (`linux`, `win32`, `darwin`), leak sanitization (`scripts/sanitize_paths.py --check --all`), documentation dash hygiene, and fresh-subprocess host-path import isolation across all six import modes.
- Scope-Paths: docs/cli.md, docs/hpc.md, docs/manifest.md, docs/architecture.md, docs/functional_spec.md, README.md
- Item-Dependencies: executed:rn56i7
- Status: to-review
- Short-Description: Synchronize docs and README for pubrun status --reconcile and reconciliation.json, and execute whole-Set test, typing, and isolation verification
- Work-Kind: feature
- Priority: medium
- From-Backlog: iq836y
- Set: wave2-recon
- Order: 5
- Highest E allocated: 04
- Author: Antigravity
- Id: xjcuxd

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md` (`.agents/workflows/technical-writing/technical-writing.md` in a legacy-layout install), including requirement 12 (diagrams).

## Workflow history

- 2026-11-28 to-review (Antigravity): Authored review-ready child plan for Set wave2-recon from backlog item iq836y.
- 2026-11-28 draft (Antigravity): created.

## Goal

Update all user-facing and technical documentation so `pubrun status --reconcile`, the immutable `reconciliation.json` sidecar schema, and the pluggable local and batched Slurm adapter contract are documented accurately with zero added Unicode em or en dashes, and prove whole-Set quality across tests, coverage, multi-platform static typing, path sanitization, and host-path import isolation.

## Detailed Implementation Checklist (TODO)

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: write for a modest executor that cannot hold much in its head. Each E-item is one step (one concern, about one file, executable in one focused pass) and its V-item names each unit it covers with its own check; a plan stays at about 5 E-items and 8 work Scope-Paths, else split it into more child plans (guidance, `IPD-Z603`). Accepted execution states: blocked, failed, pending, performed; terminal gate demands 'performed'.

### Task group 1: User-facing CLI, HPC, and README documentation

- [ ] E-01 Update `docs/cli.md`, `docs/hpc.md`, and `README.md` with zero added Unicode em or en dashes (`\u2014` or `\u2013`):
  - In `docs/cli.md` (`### status: Run Monitoring`):
    - Add `[--reconcile]` to the `pubrun status` usage syntax and options table.
    - Document that `--reconcile` is CLI-only (never run during `import pubrun` or plain `pubrun status`), writes an immutable write-once `reconciliation.json` sidecar (POSIX epoch floats, never mutating `manifest.json`), composes with `<RUN_ID>`, `--dir`, `--all-roots`, `--job`, `-s`/`-S`, `-v`, and `--json`, suppresses implicit empty-local `fallback_on_empty`, routes adapter warnings to `stderr`, and emits additive `"reconciliation"` (per run) and `"reconciliation_summary"` (top level) fields in `--json` mode.
  - In `docs/hpc.md` (under `## Monitoring Slurm job arrays and sweeps (pubrun status)`):
    - Add a concise subsection covering out-of-band reconciliation with `pubrun status --reconcile` for compute-node jobs that died silently (OOM kill, walltime timeout, preemption, node failure, or host reboot): batched Slurm `squeue`/`sacct` queries (`<= 200` job IDs per call, `TZ=UTC`, step-level `OUT_OF_MEMORY` elevation), local PID/`boot_id`/Linux cgroup v1/v2 OOM detection, immutable `reconciliation.json` sidecar semantics, and composing with `--job <ID> -s crashed` or `--all-roots`.
  - In `README.md`: add one concise mention of `pubrun status --reconcile` alongside the existing `pubrun status` monitoring summary without bloating the top-level overview.
  - Depends on: none
  - Expected outcome: `docs/cli.md`, `docs/hpc.md`, and `README.md` accurately describe `pubrun status --reconcile` and `reconciliation.json` with zero added em or en dashes.
  - Execution state: pending

### Task group 2: Manifest, architecture, and functional specification documentation

- [ ] E-02 Update `docs/manifest.md`, `docs/architecture.md`, and `docs/functional_spec.md` with zero added Unicode em or en dashes (`\u2014` or `\u2013`):
  - In `docs/manifest.md`: document the optional `reconciliation.json` sidecar file and its formal schema (`schemas/reconciliation.schema.json`), listing every field (`schema_version`, `record_type`, `run_id`, `reconciled_at_utc`, `adapter`, `status`, `reason`, `confidence`, `final`, `exit_code`, `signal`, `signal_name`, `started_at_utc`, `ended_at_utc`, `elapsed_seconds`, `detail`, `evidence`), the POSIX epoch float timestamp rule, the write-once immutability contract, and the guarantee that `manifest.json` is never mutated by reconciliation. Also note the optional Linux-only `boot_id` and cgroup baseline fields stored solely in ephemeral `.pubrun.lock` (never in `manifest.json`).
  - In `docs/architecture.md`: document the CLI-only `src/pubrun/reconcile/` subpackage (`base.py`, `sidecar.py`, `engine.py`, `local.py`, `slurm.py`), its host-path import isolation guarantee, the `ReconciliationAdapter` / `AdapterRegistry` / `pubrun.reconcile_adapters` entry-point extension seam, and the priority order (`slurm` `10` ahead of `local` `20`).
  - In `docs/functional_spec.md`: document the behavioral specification for `pubrun status --reconcile`, write-once sidecar immutability, non-mutation of `manifest.json`, local PID/`boot_id`/cgroup v1+v2 OOM rules, and batched Slurm `squeue`/`sacct` (`<= 200` IDs/call) reconciliation.
  - Depends on: none
  - Expected outcome: `docs/manifest.md`, `docs/architecture.md`, and `docs/functional_spec.md` accurately reflect the shipped reconciliation implementation and schema with zero added em or en dashes.
  - Execution state: pending

### Task group 3: Documentation hygiene and whole-Set verification

- [ ] E-03 Run diff-scoped Unicode em/en dash verification across all six modified documentation files and run `python3 scripts/sanitize_paths.py --check --all`:
  - Check `git diff -- docs/cli.md docs/hpc.md docs/manifest.md docs/architecture.md docs/functional_spec.md README.md` for any added `\u2014` or `\u2013` characters; fix any hit until 0 added dashes remain.
  - Run `python3 scripts/sanitize_paths.py --check --all` and confirm exit `0` with zero machine-local path leaks across the entire repository.
  - Depends on: E-01, E-02
  - Expected outcome: Zero added Unicode em or en dashes in modified user-facing docs and zero local-path leaks reported by `scripts/sanitize_paths.py --check --all`.
  - Execution state: pending

- [ ] E-04 Execute the whole-Set acceptance, regression, static-typing, and host-path import-isolation verification matrix across Set `wave2-recon` (`dw6l1p`, `tchbgo`, `9w4aqx`, `rn56i7`, `xjcuxd`):
  - Targeted reconciliation and status regression suite:
    `python3 -m pytest tests/test_reconcile_core.py tests/test_reconcile_local.py tests/test_reconcile_slurm.py tests/test_reconcile_cli.py tests/test_status.py tests/test_status_bugs.py tests/test_status_clean_table.py tests/test_slurm_grouping.py tests/test_roots.py tests/test_report_subpackage_integrity.py tests/test_manifest_schema.py -v`
  - Full non-slow test suite with coverage gate (`>= 78%`):
    `python3 -m pytest tests/ -m "not slow" --cov=src --cov-fail-under=78` (and run with `-p randomly` if `pytest-randomly` is installed).
  - Three-platform static typing verification:
    `python3 -m mypy --platform linux src/pubrun`, `python3 -m mypy --platform win32 src/pubrun`, and `python3 -m mypy --platform darwin src/pubrun`.
  - Fresh-subprocess host-path import-isolation verification across all six import modes (`auto`, `noauto`, `full`, `nopatch`, `noconsole`, `minimal`) confirming `pubrun.reconcile` is not in `sys.modules` after `import pubrun.<mode>`.
  - Depends on: E-03
  - Expected outcome: Every test suite, coverage threshold (`>= 78%`), three-platform `mypy` check, path-sanitization check, and host-path import-isolation check passes with exit `0`.
  - Execution state: pending

## Project conventions discovered (Step 0)

- `AGENTS.md` forbids Unicode em (`—`) and en (`–`) dashes in user-facing prose (`README.md`, `CHANGELOG.md`, `docs/*.md`).
- `scripts/sanitize_paths.py --check --all` enforces absence of machine-local usernames and absolute paths across tracked files.
- `pyproject.toml` configures `pytest` (`testpaths = ["tests"]`, `pythonpath = ["src"]`, `addopts = "-p no:randomly"`) and `mypy` (`files = ["src/pubrun"]`); CI enforces `--cov=src --cov-fail-under=78`, `-p randomly`, and multi-platform `mypy`.
- `docs/cli.md`, `docs/hpc.md`, `docs/manifest.md`, `docs/architecture.md`, `docs/functional_spec.md`, and `README.md` are the six user-facing and technical documentation files synced by sibling Wave 2 Sets (`wave2-diag`, `wave2-json`, `wave2-bundle`, `wave2-prov`, `wave2-exec`).

## Findings

| ID | Concerns | Severity | Remediation Risk | Persona | Summary |
|---|---|---|---|---|---|
| `DOC-01` | prose-hygiene; accuracy | Medium | Low (`docs-only`) | Spec-Editor | Keeping documentation sync and whole-Set verification in a dedicated final child plan guarantees every documented flag, schema key, and behavior matches the merged implementation across `dw6l1p`, `tchbgo`, `9w4aqx`, and `rn56i7`. |
| `DOC-02` | cross-platform; typing | Medium | Low (`ci-parity`) | Staff Engineer | Running three-platform `mypy` (`linux`, `win32`, `darwin`), full coverage (`>= 78%`), and six-mode host-path import isolation catches platform-guarded typing regressions before orchestrator retirement. |

## Proposed changes (ordered, validatable)

1. `E-01` (`docs/cli.md`, `docs/hpc.md`, `README.md`): Document `pubrun status --reconcile`, HPC Slurm/local reconciliation workflows, and sidecar semantics with zero added em/en dashes.
2. `E-02` (`docs/manifest.md`, `docs/architecture.md`, `docs/functional_spec.md`): Document `reconciliation.json` (`schemas/reconciliation.schema.json`), POSIX epoch floats, write-once immutability, pluggable adapter registry, and `.pubrun.lock` Linux identity fields.
3. `E-03` (hygiene checks): Verify zero added Unicode em/en dashes in modified docs and zero path leaks via `scripts/sanitize_paths.py --check --all`.
4. `E-04` (whole-Set verification): Run targeted tests, full `pytest` (`--cov=src --cov-fail-under=78`, plus `-p randomly`), three-platform `mypy`, and six-mode host-path import-isolation verification.

## Deferred / out of scope (with reason)

- Modifying Python source code or test files is outside Order 05; any defect discovered during whole-Set verification must STOP and be reported or tracked in a corrective plan rather than expanding `Scope-Paths`.
  - Carrier-Declined: Order 05 is strictly documentation sync and whole-Set verification.
- Updating `CHANGELOG.md` and release notes is deferred to `/release-notes` at release time.
  - Carrier-Declined: Release changelog entries are authored during release preparation rather than per-feature plan Sets.

## Scope check

- Over-scope: none. Only the six documentation files (`docs/cli.md`, `docs/hpc.md`, `docs/manifest.md`, `docs/architecture.md`, `docs/functional_spec.md`, `README.md`) are edited.
- Under-scope: none. All documentation sync and whole-Set verification gates for Set `wave2-recon` are covered here.

## Required tests / validation

1. Diff-scoped Unicode em/en dash check across `docs/cli.md`, `docs/hpc.md`, `docs/manifest.md`, `docs/architecture.md`, `docs/functional_spec.md`, and `README.md`
2. `python3 scripts/sanitize_paths.py --check --all`
3. `python3 -m pytest tests/test_reconcile_core.py tests/test_reconcile_local.py tests/test_reconcile_slurm.py tests/test_reconcile_cli.py tests/test_status.py tests/test_status_bugs.py tests/test_status_clean_table.py tests/test_slurm_grouping.py tests/test_roots.py tests/test_report_subpackage_integrity.py tests/test_manifest_schema.py -v`
4. `python3 -m pytest tests/ -m "not slow" --cov=src --cov-fail-under=78` (plus `-p randomly` when installed)
5. `python3 -m mypy --platform linux src/pubrun && python3 -m mypy --platform win32 src/pubrun && python3 -m mypy --platform darwin src/pubrun`
6. Fresh-subprocess host-path import-isolation check across all six import modes (`auto`, `noauto`, `full`, `nopatch`, `noconsole`, `minimal`)

## Spec / documentation sync

This plan performs the full documentation synchronization for Set `wave2-recon` across `docs/cli.md`, `docs/hpc.md`, `docs/manifest.md`, `docs/architecture.md`, `docs/functional_spec.md`, and `README.md`.

## Open questions

None. All documentation sections, schema paths, and verification commands are verified directly in `docs/`, `README.md`, `pyproject.toml`, and `scripts/sanitize_paths.py`.

## Validation and cross-check (verify before reporting done)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'. Runtime-demonstration reachability rule: for each `V-*` item demanding the software be observed acting (such as a run, a dispatch, or a transition)—as distinct from items demanding a diff, a file's content, or a test result, which are reachable by construction—name the code path that produces the observation or the sibling `E-*` that creates it, else the demand is UNDER-SCOPE.

- [ ] V-01 validates E-01
  - Required evidence: Pasted `git diff --stat -- docs/cli.md docs/hpc.md README.md` plus pasted confirmation that `docs/cli.md`, `docs/hpc.md`, and `README.md` document `pubrun status --reconcile`, batched Slurm `squeue`/`sacct` (`<= 200` IDs/call), local PID/`boot_id`/cgroup OOM detection, and immutable `reconciliation.json` sidecars accurately.
  - Observed evidence:
  - Result: pending

- [ ] V-02 validates E-02
  - Required evidence: Pasted `git diff --stat -- docs/manifest.md docs/architecture.md docs/functional_spec.md` plus pasted confirmation that `docs/manifest.md` documents `schemas/reconciliation.schema.json` and POSIX epoch floats, `docs/architecture.md` documents `src/pubrun/reconcile/` and `AdapterRegistry`/`pubrun.reconcile_adapters`, and `docs/functional_spec.md` documents the behavioral contract.
  - Observed evidence:
  - Result: pending

- [ ] V-03 validates E-03
  - Required evidence: Pasted diff-scoped dash-check output showing 0 added `\u2014`/`\u2013` hits across all six modified documentation files, plus pasted `python3 scripts/sanitize_paths.py --check --all` output with exit `0`.
  - Observed evidence:
  - Result: pending

- [ ] V-04 validates E-04
  - Required evidence: Pasted runner output showing exit `0` for: (a) targeted reconciliation/status/integrity/schema `pytest` run, (b) full `pytest tests/ -m "not slow" --cov=src --cov-fail-under=78` (with coverage percentage `>= 78%`, plus `-p randomly` when installed), (c) three-platform `mypy` (`linux`, `win32`, `darwin`) with 0 errors, and (d) fresh-subprocess check confirming `pubrun.reconcile` is not loaded in `sys.modules` across all six import modes.
  - Observed evidence:
  - Result: pending

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

Execution contract (applies once approved by a human):
1. **Open questions gate:** All open questions are resolved (zero open questions).
2. **Scope fence:** Modify only the six paths listed in `Scope-Paths` (`docs/cli.md`, `docs/hpc.md`, `docs/manifest.md`, `docs/architecture.md`, `docs/functional_spec.md`, `README.md`). Do not expand scope; if verification reveals a code bug, STOP and report.
3. **Honesty rule:** Paste actual command outputs in every `V-*` `Observed evidence:` field. Never claim tests or type checks passed without running them.
4. **Path-scoped commits:** Commit only this plan's changed files via `aw commit xjcuxd -- <paths>`. Never use `git add -A`, never commit unrelated files, and never push.
5. **Lifecycle transition:** After all `E-*` items are `performed`, all `V-*` items are `pass`, and `aw ipd lint --phase pre-transition` passes, finalize the plan through `aw ipd finalize xjcuxd` (or report completed work and evidence so the runner finalizes the transition in a managed lane).
