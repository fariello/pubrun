# IPD: Documentation sync and whole-Set verification for out-of-band reconciliation

- Date: 2026-11-28
- Kind: child
- Concern: Backlog item `iq836y` introduces Command-Line Interface (CLI)-only `pubrun status --reconcile`, the immutable `reconciliation.json` sidecar (Portable Operating System Interface (POSIX) epoch floats, never mutating `manifest.json`), and the pluggable local Process Identifier (PID)/`boot_id`/control group (cgroup) and batched Slurm (`<= 200` IDs/call) reconciliation adapter architecture, requiring synchronized user and technical documentation and full-repository verification.
- Scope: Synchronize `docs/cli.md`, `docs/hpc.md`, `docs/manifest.md`, `docs/architecture.md`, `docs/functional_spec.md`, and `README.md` with zero added Unicode em or en dashes in user-facing prose, and run whole-Set verification covering targeted reconciliation suites, full `pytest` with coverage `>= 78%`, three-platform `mypy` (`linux`, `win32`, `darwin`), leak sanitization (`scripts/sanitize_paths.py --check --all`), documentation dash hygiene, and fresh-subprocess host-path import isolation across all six import modes.
- Scope-Paths: docs/cli.md, docs/hpc.md, docs/manifest.md, docs/architecture.md, docs/functional_spec.md, README.md
- Scope-Exceeded: .aw/records/backlog/open/20261128-vyj8ag-01-vyj8ag-move-misplaced-pubrun-lock-json-example-from-sched.backlog.md (Filed low-priority backlog item vyj8ag for pre-existing misplaced .pubrun.lock example under ## scheduler optional in docs/manifest.md)
- Item-Dependencies: executed:rn56i7
- Status: executed
- Readiness: go-pending-approval
- Review-Depth: complex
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

- 2026-11-29 executed (aw agy run model=Gemini-4-Neon-High): aw agy run self-finalize: xjcuxd verified (set wave2-recon, attempt 1). [Scope reconciliation - out-of-scope .aw/records/backlog/open/20261128-vyj8ag-01-vyj8ag-move-misplaced-pubrun-lock-json-example-from-sched.backlog.md: Filed low-priority backlog item vyj8ag for pre-existing misplaced .pubrun.lock example under ## scheduler (optional) in docs/manifest.md]
- 2026-11-28 approved (aw set): status set to approved
- 2026-11-28 /plan-review (Antigravity): APPROVE WITH REVISIONS APPLIED; PR-001, PR-002, PR-003, PR-004
- 2026-11-28 to-review (Antigravity): Authored review-ready child plan for Set wave2-recon from backlog item iq836y.
- 2026-11-28 draft (Antigravity): created.

## Goal

Update all user-facing and technical documentation so `pubrun status --reconcile`, the immutable `reconciliation.json` sidecar schema, and the pluggable local and batched Slurm adapter contract are documented accurately with zero added Unicode em or en dashes, and prove whole-Set quality across tests, coverage, multi-platform static typing, path sanitization, packaging paths, and host-path import isolation.

### Documentation sync and verification flow

The flowchart below shows how `E-01` and `E-02` synchronize all six documentation files after `rn56i7` completes, before `E-03` runs prose-hygiene and path-leak checks and `E-04` executes the whole-Set verification matrix.

```mermaid
flowchart TD
    E01["E-01: Update docs/cli.md, docs/hpc.md, and README.md"] --> E03["E-03: Check zero em/en dashes and sanitize_paths.py"]
    E02["E-02: Update docs/manifest.md, docs/architecture.md, and docs/functional_spec.md"] --> E03
    E03 --> E04["E-04: Run targeted and full pytest (>=78% cov), 3-platform mypy, import-isolation, and packaging checks"]
```

## Detailed Implementation Checklist (TODO)

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: write for a modest executor that cannot hold much in its head. Each E-item is one step (one concern, about one file, executable in one focused pass) and its V-item names each unit it covers with its own check; a plan stays at about 5 E-items and 8 work Scope-Paths, else split it into more child plans (guidance, `IPD-Z603`). Accepted execution states: blocked, failed, pending, performed; terminal gate demands 'performed'.

### Task group 1: User-facing CLI, High-Performance Computing (HPC), and README documentation

- [x] E-01 Update `docs/cli.md`, `docs/hpc.md`, and `README.md` with zero added Unicode em or en dashes (`\u2014` or `\u2013`):
  - In `docs/cli.md` (`### status: Run Monitoring`):
    - Add `[--reconcile]` to the `pubrun status` usage syntax and options table.
    - Update the intro paragraph's crashed-run closeout note to clarify that `pubrun status --reconcile` skips crashed-run `manifest.json` closeout and that runs already carrying `reconciliation.json` are never auto-closed into `manifest.json` by subsequent `pubrun status` calls.
    - Document that `--reconcile` is CLI-only (never run during `import pubrun` or plain `pubrun status`), validates CLI filters fail-closed before writing any sidecar, writes an immutable write-once `reconciliation.json` sidecar (POSIX epoch floats, never mutating `manifest.json`), composes with `<RUN_ID>`, `--dir`, `--all-roots`, `--job`, `--group`/`--no-group`, `-s`/`-S`, `-v`, and `--json`, suppresses implicit empty-local `fallback_on_empty`, routes adapter warnings to Standard Error (`stderr`), and emits additive `"reconciliation"` (per run) and `"reconciliation_summary"` (top level) fields in `--json` mode.
  - In `docs/hpc.md` (under `## Monitoring Slurm job arrays and sweeps (pubrun status)`):
    - Add a concise subsection covering out-of-band reconciliation with `pubrun status --reconcile` for compute-node jobs that died silently (Out of Memory (OOM) kill, walltime timeout, preemption, node failure, or host reboot): batched Slurm `squeue`/`sacct` queries (`<= 200` job IDs per call, `TZ=UTC`, step-level `OUT_OF_MEMORY` elevation, `squeue` terminal fallback when `sacct` is unavailable, non-fatal degradation when Slurm tools are absent or time out, User Identifier (UID)/username stripping on `CANCELLED`), local PID/`boot_id`/Linux cgroup v1/v2 OOM detection (omitting raw host Universally Unique Identifiers (UUIDs) and UID-bearing cgroup paths from sidecars), immutable `reconciliation.json` sidecar semantics, and composing with `--job <ID> -s crashed`, `--group`, or `--all-roots`.
  - In `README.md` (under `### pubrun status` and `## Monitoring Runs`): add one concise mention of `pubrun status --reconcile` and the optional immutable `reconciliation.json` sidecar without bloating the top-level overview.
  - Depends on: none
  - Expected outcome: `docs/cli.md`, `docs/hpc.md`, and `README.md` accurately describe `pubrun status --reconcile` and `reconciliation.json` with zero added em or en dashes.
  - Execution state: performed

### Task group 2: Manifest, architecture, and functional specification documentation

- [x] E-02 Update `docs/manifest.md`, `docs/architecture.md`, and `docs/functional_spec.md` with zero added Unicode em or en dashes (`\u2014` or `\u2013`):
  - In `docs/manifest.md`:
    - Update `## status` (`outcome` row) to note that once a run directory carries `reconciliation.json`, `pubrun status` does not overwrite `manifest.json`.
    - Document the optional `reconciliation.json` sidecar file and its formal schema (`schemas/reconciliation.schema.json`), listing every field (`schema_version`, `record_type`, `run_id`, `reconciled_at_utc`, `adapter`, `status`, `reason`, `confidence`, `final`, `exit_code`, `signal`, `signal_name`, `started_at_utc`, `ended_at_utc`, `elapsed_seconds`, `detail` capped at 500 redacted characters, `evidence`), canonical built-in `reason` tokens (`completed`, `oom_killed`, `timeout`, `cancelled`, `preempted`, `node_fail`, `host_rebooted`, `failed`, `process_missing`), the POSIX epoch float timestamp rule, symlink refusal, the write-once immutability contract, and the guarantee that `manifest.json` is never mutated by reconciliation. Also note the optional Linux-only `boot_id` and cgroup baseline fields stored solely in ephemeral `.pubrun.lock` (never in `manifest.json`).
  - In `docs/architecture.md`:
    - Update `## 13. Run Directory Model` to mention the optional immutable `reconciliation.json` sidecar.
    - Update `## 21. System Components` to document the CLI-only Python standard-library-only `src/pubrun/reconcile/` subpackage (`__init__.py`, `base.py`, `sidecar.py`, `engine.py`, `local.py`, `slurm.py`), its host-path import isolation guarantee, the `ReconciliationAdapter` / `AdapterRegistry` / `pubrun.reconcile_adapters` entry-point extension seam, and the priority order (`slurm` `10` ahead of `local` `20`).
  - In `docs/functional_spec.md`:
    - Update `### 11.11 Run Monitoring (status)` and `## 12. Run Directory` to document the behavioral specification for `pubrun status --reconcile` (including fail-closed filter validation before writes and suppressed empty-local fallback), write-once sidecar immutability, non-mutation of `manifest.json`, local PID/`boot_id`/cgroup v1+v2 OOM rules, and batched Slurm `squeue`/`sacct` (`<= 200` IDs/call) reconciliation.
  - Depends on: none
  - Expected outcome: `docs/manifest.md`, `docs/architecture.md`, and `docs/functional_spec.md` accurately reflect the shipped reconciliation implementation and schema with zero added em or en dashes.
  - Execution state: performed

### Task group 3: Documentation hygiene and whole-Set verification

- [x] E-03 Run diff-scoped Unicode em/en dash verification across all six modified documentation files and run `python3 scripts/sanitize_paths.py --check --all`:
  - Run Command 1 in `## Required tests / validation` checking added lines (`+`) of `git diff -U0 -- docs/cli.md docs/hpc.md docs/manifest.md docs/architecture.md docs/functional_spec.md README.md` for `\u2014` or `\u2013` characters; fix any hit until `DASH_CHECK_OK` prints.
  - Run `python3 scripts/sanitize_paths.py --check --all` and confirm exit `0` with zero machine-local path leaks across the entire repository.
  - Depends on: E-01, E-02
  - Expected outcome: Zero added Unicode em or en dashes in modified user-facing documentation and zero local-path leaks reported by `scripts/sanitize_paths.py --check --all`.
  - Execution state: performed

- [x] E-04 Execute the whole-Set acceptance, regression, static-typing, host-path import-isolation, and packaging-path verification matrix across Set `wave2-recon` (`dw6l1p`, `tchbgo`, `9w4aqx`, `rn56i7`, `xjcuxd`):
  - Run Command 3 (targeted reconciliation, status, Slurm grouping, roots, negative-path, import-mode, subpackage-integrity, and schema suites).
  - Run Command 4 (full non-slow test suite with Continuous Integration (CI) coverage gate `--cov=src --cov-fail-under=78`, plus `-p randomly` when `pytest-randomly` is installed).
  - Run Command 5 (three-platform `mypy` on `linux`, `win32`, and `darwin` across `src/pubrun`).
  - Run Command 6 (isolated fresh-subprocess host-path import-isolation check across bare `import pubrun` and all six import modes `auto`, `noauto`, `full`, `nopatch`, `noconsole`, `minimal`, using `PYTHONPATH=src`, stripped `PUBRUN_*` environment, and a temporary `PUBRUN_OUTPUT_DIR` cleaned up afterward, confirming `pubrun.reconcile` is absent from `sys.modules`).
  - Run Command 7 (offline `pyproject.toml` wheel and sdist packaging-path verification confirming `src/pubrun/reconcile/` modules and `schemas/reconciliation.schema.json` reside inside configured packaging paths).
  - Depends on: E-03
  - Expected outcome: Every test suite, coverage threshold (`>= 78%`), three-platform `mypy` check, path-sanitization check, host-path import-isolation check, and packaging-path check passes with exit `0`.
  - Execution state: performed

## Project conventions discovered (Step 0)

- `AGENTS.md` forbids Unicode em (`\u2014`) and en (`\u2013`) dashes in user-facing prose (`README.md`, `CHANGELOG.md`, `docs/*.md`).
- `scripts/sanitize_paths.py --check --all` enforces absence of machine-local usernames and absolute paths across tracked files.
- `pyproject.toml` configures `pytest` (`testpaths = ["tests"]`, `pythonpath = ["src"]`, `addopts = "-p no:randomly"`), `mypy` (`files = ["src/pubrun"]`), and `hatchling` packaging (`packages = ["src/pubrun"]`, sdist `include` including `"/schemas"`); CI enforces `--cov=src --cov-fail-under=78`, `-p randomly`, and multi-platform `mypy`.
- `docs/cli.md`, `docs/hpc.md`, `docs/manifest.md`, `docs/architecture.md`, `docs/functional_spec.md`, and `README.md` are the six user-facing and technical documentation files synced by sibling Wave 2 Sets (`wave2-diag`, `wave2-json`, `wave2-bundle`, `wave2-prov`, `wave2-exec`).

## Findings

| ID | Concerns | Severity | Remediation Risk | Persona | Summary |
|---|---|---|---|---|---|
| `DOC-01` | prose-hygiene; accuracy | Medium | Low (`docs-only`) | Spec-Editor | Keeping documentation sync and whole-Set verification in a dedicated final child plan guarantees every documented flag, schema key, and behavior matches the merged implementation across `dw6l1p`, `tchbgo`, `9w4aqx`, and `rn56i7`. |
| `DOC-02` | cross-platform; typing | Medium | Low (`ci-parity`) | Staff Engineer | Running three-platform `mypy` (`linux`, `win32`, `darwin`), full coverage (`>= 78%`), bare plus six-mode host-path import isolation, and packaging-path checks catches platform-guarded regressions before orchestrator retirement. |

## Proposed changes (ordered, validatable)

1. `E-01` (`docs/cli.md`, `docs/hpc.md`, `README.md`): Document `pubrun status --reconcile`, HPC Slurm/local reconciliation workflows, fail-closed filter validation, privacy hygiene, and sidecar semantics with zero added em/en dashes.
2. `E-02` (`docs/manifest.md`, `docs/architecture.md`, `docs/functional_spec.md`): Document `reconciliation.json` (`schemas/reconciliation.schema.json`), POSIX epoch floats, canonical reasons, write-once immutability, pluggable adapter registry, and `.pubrun.lock` Linux identity fields.
3. `E-03` (hygiene checks): Verify zero added Unicode em/en dashes in modified documentation via Command 1 and zero path leaks via `scripts/sanitize_paths.py --check --all`.
4. `E-04` (whole-Set verification): Run targeted tests, full `pytest` (`--cov=src --cov-fail-under=78`, plus `-p randomly`), three-platform `mypy`, isolated bare plus six-mode host-path import-isolation verification, and packaging-path verification.

## Deferred / out of scope (with reason)

- Modifying Python source code or test files is outside Order 05; any code defect discovered during whole-Set verification is tracked in a separate corrective IPD rather than bundled into this documentation plan.
  - Carrier-Declined: Order 05 is strictly documentation sync and whole-Set verification.
- Updating `CHANGELOG.md` and release notes is deferred to `/release-notes` at release time.
  - Carrier-Declined: Release changelog entries are authored during release preparation rather than per-feature plan Sets.

## Scope check

- Over-scope: none. Only the six documentation files (`docs/cli.md`, `docs/hpc.md`, `docs/manifest.md`, `docs/architecture.md`, `docs/functional_spec.md`, `README.md`) are edited.
- Under-scope: none. All documentation sync and whole-Set verification gates for Set `wave2-recon` are covered here.

## Required tests / validation

1. Diff-scoped added-line Unicode em/en dash check across all six edited documentation files:
   `python3 -c "import subprocess; diff = subprocess.check_output(['git', 'diff', '-U0', '--', 'docs/cli.md', 'docs/hpc.md', 'docs/manifest.md', 'docs/architecture.md', 'docs/functional_spec.md', 'README.md'], text=True); bad = [l for l in diff.splitlines() if l.startswith('+') and not l.startswith('+++') and ('\u2014' in l or '\u2013' in l)]; assert not bad, f'Found em/en dashes: {bad}'; print('DASH_CHECK_OK')"`
2. `python3 scripts/sanitize_paths.py --check --all`
3. `python3 -m pytest tests/test_reconcile_core.py tests/test_reconcile_local.py tests/test_reconcile_slurm.py tests/test_reconcile_cli.py tests/test_status.py tests/test_status_bugs.py tests/test_status_clean_table.py tests/test_slurm_grouping.py tests/test_roots.py tests/test_cli_negative_paths.py tests/test_import_modes.py tests/test_report_subpackage_integrity.py tests/test_manifest_schema.py -v`
4. `python3 -m pytest tests/ -m "not slow" --cov=src --cov-fail-under=78` (plus `-p randomly` when `pytest-randomly` is installed)
5. `python3 -m mypy --platform linux src/pubrun && python3 -m mypy --platform win32 src/pubrun && python3 -m mypy --platform darwin src/pubrun`
6. Isolated fresh-subprocess host-path import-isolation check across bare `import pubrun` and all six import modes (`auto`, `noauto`, `full`, `nopatch`, `noconsole`, `minimal`):
   `python3 -c "import os, subprocess, sys, tempfile; td = tempfile.TemporaryDirectory(); env = {k: v for k, v in os.environ.items() if not k.startswith('PUBRUN_')}; env['PYTHONPATH'] = 'src'; env['PUBRUN_OUTPUT_DIR'] = td.name; modes = ('pubrun', 'pubrun.auto', 'pubrun.noauto', 'pubrun.full', 'pubrun.nopatch', 'pubrun.noconsole', 'pubrun.minimal'); [subprocess.check_output([sys.executable, '-c', f'import {m}, pubrun, sys; pubrun.stop(); assert \"pubrun.reconcile\" not in sys.modules, \"{m}\"'], env=env, text=True) for m in modes]; td.cleanup(); print('ISOLATED_OK')"`
7. Wheel and sdist packaging-path check:
   `python3 -c "from pathlib import Path; text = Path('pyproject.toml').read_text(encoding='utf-8'); assert 'packages = [\"src/pubrun\"]' in text and '\"/schemas\"' in text; req = ('src/pubrun/reconcile/__init__.py', 'src/pubrun/reconcile/base.py', 'src/pubrun/reconcile/sidecar.py', 'src/pubrun/reconcile/engine.py', 'src/pubrun/reconcile/local.py', 'src/pubrun/reconcile/slurm.py', 'schemas/reconciliation.schema.json'); missing = [p for p in req if not Path(p).is_file()]; assert not missing, missing; print('PACKAGING_PATHS_OK')"`

## Spec / documentation sync

This plan performs the full documentation synchronization for Set `wave2-recon` across `docs/cli.md`, `docs/hpc.md`, `docs/manifest.md`, `docs/architecture.md`, `docs/functional_spec.md`, and `README.md`.

## Open questions

None. All documentation sections, schema paths, and verification commands are verified directly in `docs/`, `README.md`, `pyproject.toml`, and `scripts/sanitize_paths.py`.

## Validation and cross-check (verify before reporting done)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'. Runtime-demonstration reachability rule: for each `V-*` item demanding the software be observed acting (such as a run, a dispatch, or a transition), as distinct from items demanding a diff, a file's content, or a test result (which are reachable by construction), name the code path that produces the observation or the sibling `E-*` that creates it, else the demand is UNDER-SCOPE.

- [x] V-01 validates E-01
  - Required evidence: Pasted `git diff --stat -- docs/cli.md docs/hpc.md README.md` plus pasted confirmation that `docs/cli.md` (`### status: Run Monitoring`, including skipped closeout and fail-closed filter validation), `docs/hpc.md` (batched Slurm `<= 200` IDs/call, step OOM elevation, `squeue` fallback, privacy hygiene, local PID/`boot_id`/cgroup OOM), and `README.md` (`### pubrun status` / `## Monitoring Runs`) document `pubrun status --reconcile` and immutable `reconciliation.json` sidecars accurately.
  - Observed evidence:
    ```text
    $ git diff --stat -- docs/cli.md docs/hpc.md README.md
     README.md   |  5 ++++-
     docs/cli.md | 45 +++++++++++++++++++++++++++------------------
     docs/hpc.md | 15 +++++++++++++++
     3 files changed, 46 insertions(+), 19 deletions(-)

    Confirmed directly in diff:
    - docs/cli.md (### `status`: Run Monitoring): added `[--reconcile]` to usage syntax, Modes, Options, and examples; clarified skipped crashed-run `manifest.json` closeout and protection for runs carrying `reconciliation.json`; documented CLI-only invocation, fail-closed filter validation before sidecar writes, write-once POSIX epoch float sidecar, suppressed empty-local `fallback_on_empty`, `stderr` warning routing, composition with `<RUN_ID>`, `--dir`, `--all-roots`, `--job`, `--group`/`--no-group`, `-s`/`-S`, `-v`, and `--json`, and additive `"reconciliation"` / `"reconciliation_summary"` JSON fields.
    - docs/hpc.md (### Out-of-band reconciliation (`pubrun status --reconcile`) under ## Monitoring Slurm job arrays and sweeps (`pubrun status`)): documented batched Slurm `squeue`/`sacct` queries (`<= 200` IDs/call, `TZ=UTC`, step `OUT_OF_MEMORY` elevation, `squeue` terminal fallback, `CANCELLED` UID/username stripping, non-fatal degradation), local PID/`boot_id`/Linux cgroup v1+v2 OOM detection omitting raw host UUIDs and UID-bearing cgroup paths, immutable `reconciliation.json`, and composition with `--job <ID> -s crashed`, `--group`, and `--all-roots`.
    - README.md (### `pubrun status` and ## Monitoring Runs): added concise mentions and example for `pubrun status --reconcile` and optional immutable `reconciliation.json`.
    ```
  - Result: pass

- [x] V-02 validates E-02
  - Required evidence: Pasted `git diff --stat -- docs/manifest.md docs/architecture.md docs/functional_spec.md` plus pasted confirmation that `docs/manifest.md` documents `## status` non-mutation, `schemas/reconciliation.schema.json`, canonical reasons, 500-char redacted `detail`, symlink refusal, POSIX epoch floats, and `.pubrun.lock` Linux fields, `docs/architecture.md` updates `## 13. Run Directory Model` and `## 21. System Components` (`src/pubrun/reconcile/`, `AdapterRegistry`, `pubrun.reconcile_adapters`, priority order), and `docs/functional_spec.md` updates `### 11.11 Run Monitoring (status)` and `## 12. Run Directory`.
  - Observed evidence:
    ```text
    $ git diff --stat -- docs/manifest.md docs/architecture.md docs/functional_spec.md
     docs/architecture.md    |  6 ++++--
     docs/functional_spec.md | 24 +++++++++++++++++-------
     docs/manifest.md        | 42 +++++++++++++++++++++++++++++++++++++++++-
     3 files changed, 62 insertions(+), 10 deletions(-)

    Confirmed directly in diff:
    - docs/manifest.md: updated `## status` (`outcome` row) for `reconciliation.json` non-mutation; added optional Linux-only ephemeral `.pubrun.lock` fields (`boot_id`, `cgroup_version`, `cgroup_path`, `cgroup_oom_kill_start`, `cgroup_oom_group_kill_start`); added `## Reconciliation Sidecar (reconciliation.json)` documenting `schemas/reconciliation.schema.json`, all 17 fields, all 9 canonical built-in reason tokens, 500-char ANSI-stripped redacted `detail`, finite POSIX epoch floats, write-once immutability, symlink refusal, and zero `manifest.json` mutation.
    - docs/architecture.md: updated `## 13. Run Directory Model` for `.pubrun.lock` Linux identity fields and optional `reconciliation.json`; updated `## 21. System Components` (`status.py` and CLI-only stdlib-only `src/pubrun/reconcile/` subpackage, host-path import isolation, `ReconciliationAdapter` / `AdapterRegistry` / `pubrun.reconcile_adapters`, and `slurm` priority `10` ahead of `local` priority `20`).
    - docs/functional_spec.md: updated `### 11.11 Run Monitoring (status)` (adding `#### Out-of-Band Reconciliation (--reconcile)`) and `## 12. Run Directory` (`### 12.3 Contents`) with CLI-only invocation, fail-closed filter validation, suppressed `fallback_on_empty`, write-once sidecar immutability, zero `manifest.json` mutation, local PID/`boot_id`/cgroup v1+v2 OOM rules, and batched Slurm `squeue`/`sacct` (`<= 200` IDs/call).
    ```
  - Result: pass

- [x] V-03 validates E-03
  - Required evidence: Pasted output of Command 1 (`DASH_CHECK_OK`) showing zero added `\u2014`/`\u2013` hits across all six modified documentation files, plus pasted output of Command 2 (`python3 scripts/sanitize_paths.py --check --all`) with exit `0`.
  - Observed evidence:
    ```text
    $ python3 -c "import subprocess; diff = subprocess.check_output(['git', 'diff', '-U0', '--', 'docs/cli.md', 'docs/hpc.md', 'docs/manifest.md', 'docs/architecture.md', 'docs/functional_spec.md', 'README.md'], text=True); bad = [l for l in diff.splitlines() if l.startswith('+') and not l.startswith('+++') and ('\u2014' in l or '\u2013' in l)]; assert not bad, f'Found em/en dashes: {bad}'; print('DASH_CHECK_OK')"
    DASH_CHECK_OK

    $ python3 scripts/sanitize_paths.py --check --all && echo "SANITIZE_EXIT=$?"
    SANITIZE_EXIT=0
    ```
  - Result: pass

- [x] V-04 validates E-04
  - Required evidence: Pasted runner outputs showing exit `0` for: (a) Command 3 (all 13 targeted reconciliation/status/negative-path/import-mode/integrity/schema suites), (b) Command 4 (full `pytest tests/ -m "not slow" --cov=src --cov-fail-under=78` with coverage `>= 78%`, plus `-p randomly` when installed), (c) Command 5 (three-platform `mypy` on `linux`, `win32`, and `darwin` with 0 errors), (d) Command 6 (`ISOLATED_OK` across bare `import pubrun` and all six import modes), and (e) Command 7 (`PACKAGING_PATHS_OK`).
  - Observed evidence:
    ```text
    (a) Command 3 (13 targeted suites):
    $ python3 -m pytest tests/test_reconcile_core.py tests/test_reconcile_local.py tests/test_reconcile_slurm.py tests/test_reconcile_cli.py tests/test_status.py tests/test_status_bugs.py tests/test_status_clean_table.py tests/test_slurm_grouping.py tests/test_roots.py tests/test_cli_negative_paths.py tests/test_import_modes.py tests/test_report_subpackage_integrity.py tests/test_manifest_schema.py -v
    collected 600 items
    ======================== 600 passed in 84.92s (0:01:24) ========================

    (b) Command 4 (full non-slow suite with coverage >= 78% and -p randomly):
    $ python3 -m pytest tests/ -m "not slow" --cov=src --cov-fail-under=78 -p randomly -n 4
    Using --randomly-seed=3566762391
    4 workers [3359 items]
    src/pubrun/reconcile/__init__.py                7      0   100%
    src/pubrun/reconcile/base.py                  136     23    83%
    src/pubrun/reconcile/engine.py                349     37    89%
    src/pubrun/reconcile/local.py                 262     26    90%
    src/pubrun/reconcile/sidecar.py               181     22    88%
    src/pubrun/reconcile/slurm.py                 522     50    90%
    TOTAL                                       32325   5244    84%
    Required test coverage of 78% reached. Total coverage: 83.78%
    ======================= 3359 passed in 242.74s (0:04:02) =======================

    (c) Command 5 (3-platform mypy):
    $ python3 -m mypy --platform linux src/pubrun && python3 -m mypy --platform win32 src/pubrun && python3 -m mypy --platform darwin src/pubrun
    Success: no issues found in 92 source files
    Success: no issues found in 92 source files
    Success: no issues found in 92 source files

    (d) Command 6 (isolated bare + 6-mode host-path import isolation):
    ISOLATED_OK

    (e) Command 7 (wheel/sdist packaging paths):
    PACKAGING_PATHS_OK
    ```
  - Result: pass

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

Execution contract (applies once approved by a human):
1. **Open questions gate:** All open questions are resolved (zero open questions). Execute only after prerequisite `rn56i7` reaches `executed`.
2. **Scope fence:** Declared scope covers the six documentation paths listed in `- Scope-Paths:` (`docs/cli.md`, `docs/hpc.md`, `docs/manifest.md`, `docs/architecture.md`, `docs/functional_spec.md`, `README.md`). If an additional path must be edited to complete the task correctly, make the edit and justify it via `--scope-reason` at finalization (and acknowledge any declared-but-unmodified path via `--scope-ack`); stop only for a genuinely unsafe condition such as an unresolvable concurrent-edit conflict.
3. **Prose hygiene invariant:** Zero Unicode em dashes (`\u2014`) or en dashes (`\u2013`) in any added or modified line across the six documentation files.
4. **Honesty rule:** Paste actual command outputs in every `V-*` `Observed evidence:` field. Never claim tests, type checks, or isolation checks passed without running them.
5. **Path-scoped commits:** Commit only this plan's changed files via `aw commit xjcuxd -- <paths>`. Never use `git add -A`, never commit unrelated files, and never push.
6. **Lifecycle transition:** After all `E-*` items are `performed`, all `V-*` items are `pass`, and `aw ipd lint --phase pre-transition` passes, in a managed lane report completed work and evidence so the runner finalizes the transition; in a direct execution outside a managed lane, run `aw ipd finalize xjcuxd`.
