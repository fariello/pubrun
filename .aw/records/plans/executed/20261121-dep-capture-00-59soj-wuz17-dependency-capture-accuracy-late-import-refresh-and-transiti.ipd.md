---
id: 59soj-wuz17
status: executed
---
<!-- aw-managed: metadata lives in .aw/records/meta/59soj-wuz17.jsonl; use `aw show 59soj-wuz17`; agents read .aw/AGENT_QUICKSTART.md -->
# IPD: Dependency capture accuracy, late-import refresh, and transitive resolution

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md` (`.agents/workflows/technical-writing/technical-writing.md` in a legacy-layout install), including requirement 12 (diagrams).

## Concern

Accurate import-to-distribution identity resolution, recursive marker-aware transitive closure, startup-to-finalization package refresh and merge, performance benchmarking, and documentation sync.

## Scope

Coordinate four ordered child plans graduating backlog item `81xor-yub15` across distribution identity resolution and caching, recursive marker-aware transitive resolution, startup-to-finalization manifest lifecycle and consumer integration, and benchmarking plus documentation and whole-Set validation.

## Goal

Graduate backlog item `81xor-yub15` (`.aw/records/backlog/graduated/20261121-pubrun-improve-01-81xor-yub15-dependency-capture.backlog.md`) into four bounded, independently verifiable child Implementation Plan Documents (IPDs). Together, the four child plans capture libraries imported after `import pubrun`, resolve import module names to installed Python distribution names on Python 3.8 through 3.14 using only the Python standard library, and compute a truthful recursive marker-aware transitive closure. They also benchmark startup and finalization overhead separately in small and large environments, and synchronize the manifest schema, default configuration comments, and user documentation.

### Set structure and execution sequence

The child table and text below are normative. These diagrams summarize the execution sequence and artifact relationships in Set `dep-capture`.

```mermaid
flowchart TD
    C1["38xuc-bab77: Distribution identity resolution, caching, and module edge cases"] --> C2["46riy-wat80: Recursive marker-aware transitive dependency resolution"]
    C2 --> C3["91dok-quq76: Startup-to-finalization package merge, manifest schema, and report integration"]
    C3 --> C4["27wij-sek59: Package capture benchmarking, documentation sync, and whole-Set verification"]
    C4 --> O0["59soj-wuz17: Set complete"]
```

```mermaid
erDiagram
    BACKLOG_W4HXKH ||--|| ORCHESTRATOR_6S7K9E : graduates_to
    ORCHESTRATOR_6S7K9E ||--|| CHILD_UIL22C : coordinates
    ORCHESTRATOR_6S7K9E ||--|| CHILD_FDQKRZ : coordinates
    ORCHESTRATOR_6S7K9E ||--|| CHILD_IJIPNX : coordinates
    ORCHESTRATOR_6S7K9E ||--|| CHILD_IFLQSL : coordinates
```

## Detailed Implementation Checklist (TODO)


> Its own E-*/V-* items were NOT performed; the runner superseded them by enforcing the ordering, the isolation and the per-child merge gate.

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: write for a modest executor that cannot hold much in its head. Each E-item is one step (one concern, about one file, executable in one focused pass) and its V-item names each unit it covers with its own check; a plan stays at about 5 E-items and 8 work Scope-Paths, else split it into more child plans (guidance, `IPD-Z603`). Accepted execution states: blocked, failed, pending, performed; terminal gate demands 'performed'.

### Task group 1: Confirm child IPD execution

- [ ] E-01 CONFIRM 38xuc-bab77 REACHED executed
  - Depends on: none
  - Expected outcome: Child plan `38xuc-bab77` (`20261121-dep-capture-01-38xuc-bab77-distribution-identity-resolution-caching-and-module-edge-cas.ipd.md`) is in `.aw/records/plans/executed/` with `- Status: executed`, all `E-*` items marked `performed`, and all `V-*` items marked `pass`.
  - Execution state: pending

- [ ] E-02 CONFIRM 46riy-wat80 REACHED executed
  - Depends on: E-01
  - Expected outcome: Child plan `46riy-wat80` (`20261121-dep-capture-02-46riy-wat80-recursive-marker-aware-transitive-dependency-resolution.ipd.md`) is in `.aw/records/plans/executed/` with `- Status: executed`, all `E-*` items marked `performed`, and all `V-*` items marked `pass`.
  - Execution state: pending

- [ ] E-03 CONFIRM 91dok-quq76 REACHED executed
  - Depends on: E-02
  - Expected outcome: Child plan `91dok-quq76` (`20261121-dep-capture-03-91dok-quq76-startup-to-finalization-package-merge-manifest-schema-and-re.ipd.md`) is in `.aw/records/plans/executed/` with `- Status: executed`, all `E-*` items marked `performed`, and all `V-*` items marked `pass`.
  - Execution state: pending

- [ ] E-04 CONFIRM 27wij-sek59 REACHED executed
  - Depends on: E-03
  - Expected outcome: Child plan `27wij-sek59` (`20261121-dep-capture-04-27wij-sek59-package-capture-benchmarking-documentation-sync-and-whole-se.ipd.md`) is in `.aw/records/plans/executed/` with `- Status: executed`, all `E-*` items marked `performed`, and all `V-*` items marked `pass`.
  - Execution state: pending

## Child IPDs, sequence, and dependencies

| Order | Id | File | What it does | Depends on |
|---|---|---|---|---|
| 01 | `38xuc-bab77` | `20261121-dep-capture-01-38xuc-bab77-distribution-identity-resolution-caching-and-module-edge-cas.ipd.md` | Implements Python Enhancement Proposal (PEP) 503 normalization, a single-pass environment-fingerprinted distribution index and cache with Python 3.8 through 3.14 support, safe concurrent `sys.modules` snapshotting without importing modules, shared lookup helpers compatible with `repro-check`, genuine `top-level-installed` root filtering via `importlib.metadata`, explicit handling of mismatched import/distribution names, namespace packages, ambiguous distributions, standard-library modules, local-only modules, PEP 610 editable installs (without leaking `direct_url.json` URLs), and missing metadata while keeping `get_packages()` schema-valid until `91dok-quq76`, plus deterministic fixture tests. | none |
| 02 | `46riy-wat80` | `20261121-dep-capture-02-46riy-wat80-recursive-marker-aware-transitive-dependency-resolution.ipd.md` | Adds a Python standard-library PEP 508 requirement and marker evaluator with PEP 440 version comparison and legacy marker aliases (`src/pubrun/capture/_markers.py`), refactors `imported-transitive` mode to compute a recursive, cycle-safe, extra-honest closure that exposes missing applicable dependencies and unparseable markers as `partial` capture with `91dok-quq76`-compatible `unresolved` entries, and adds transitive behavioral tests. | 01 |
| 03 | `91dok-quq76` | `20261121-dep-capture-03-91dok-quq76-startup-to-finalization-package-merge-manifest-schema-and-re.ipd.md` | Extends `schemas/manifest.schema.json` additively (`$defs.unresolved_package_record`, `snapshot_stage`, `unresolved`, `local_modules`, `coverage_notes`, `import_names`, `observed_at`), implements non-mutating `merge_package_snapshots()` retaining removed startup modules and computing transitive closure once (`include_transitive=False`) without a global import hook, wires finalization refresh into `Run._finalize_state()`, updates `src/pubrun/report/methods.py` (PEP 503 highlights), `src/pubrun/report/diagnostics.py` (shared `[ Packages ]` renderer and `unresolved` summary), and `src/pubrun/tui/widgets/details.py` (`_filter_package_rows` null-version guard), and adds lifecycle and schema tests. | 02 |
| 04 | `27wij-sek59` | `20261121-dep-capture-04-27wij-sek59-package-capture-benchmarking-documentation-sync-and-whole-se.ipd.md` | Adds a local, non-publishing startup-versus-finalization benchmark across small (10 dists), large (300 dists), and ambient environments (`benchmarks/package_capture_bench.py`) plus `tests/test_package_benchmark.py`, extends `benchmarks/scenarios.py` (`feature-packages-transitive`), records single-machine measured results and limits in `docs/performance.md` (preserving `## Representative results` placeholder), reconciles `src/pubrun/resources/default.toml`, `docs/manifest.md`, `docs/configuration.md`, and `docs/architecture.md` with zero added em/en dashes, and runs full-Set validation. | 03 |

## Completion criteria (the whole Set is done only when)

- Modules whose import name differs from their installed distribution name resolve accurately using standard metadata facilities with a Python 3.8 and 3.9 fallback, cached per environment fingerprint with defined invalidation, without importing target libraries or crashing the host. Namespace, ambiguous, standard-library, local-only, editable (without leaking `direct_url.json` URLs), `top-level-installed`, missing-metadata, and concurrent `sys.modules` mutation cases produce deterministic, truthful outcomes and degrade to `partial` capture with explicit reasons when resolution fails or stays ambiguous. Owner: `38xuc-bab77`.
- `imported-transitive` mode computes a recursive, cycle-safe closure of applicable PEP 508 declared dependencies using a pure standard-library marker evaluator supporting PEP 440 comparisons and legacy aliases. It handles optional extras without mislabeling unrequested installed extras as required, propagates parent-requested extras, exposes missing applicable transitive dependencies or unparseable markers as `partial` capture rather than `complete`, and keeps `imported-only` as the default mode. Owner: `46riy-wat80`.
- Importing `pubrun` before loading a synthetic distribution records that distribution in the final manifest while keeping the startup snapshot truthful, retains distributions observed at startup even if deleted from `sys.modules` before finalization, handles mid-run mode switches and `mode = "off"` (`"mode"` omitted), and avoids installing a global import hook by default. Final manifests validate against `schemas/manifest.schema.json` alongside legacy v1.0 manifests, and `methods.py`, `diagnostics.py`, and Terminal User Interface (TUI) details rendering (`_filter_package_rows`) handle null versions, PEP 503 highlight matching, and `unresolved` entries safely. Owner: `91dok-quq76`.
- Local, non-publishing benchmarks measure startup and finalization package capture separately in small (10 distributions), large (300 distributions), and ambient environments (with optional shared-storage `--workdir`), comparing against `mode = "off"` across cold and warm passes. Single-machine results with environment, Git revision, detected filesystem type, workload, repetitions, and dispersion are recorded in `docs/performance.md` while keeping `## Representative results` untouched as a placeholder, `src/pubrun/resources/default.toml`, `docs/manifest.md`, `docs/configuration.md`, and `docs/architecture.md` are reconciled with zero added em or en dashes, and whole-Set regression verification passes. Owner: `27wij-sek59`.

## Cross-IPD validation

- Identity-to-transitive contract: child `38xuc-bab77` establishes canonical distribution resolution, PEP 503 normalization (`normalize_package_name`), and shared lookup (`get_installed_distribution_versions`) consumed by both `46riy-wat80` (recursive transitive closure) and sibling Set `repro-check` (`25wov-muv19`), verified by running `tests/test_package_resolution.py` alongside `tests/test_package_transitive.py` and `tests/test_manifest_schema.py` in `46riy-wat80`. Owner: `46riy-wat80`.
- Capture-to-manifest-and-report contract: child `91dok-quq76` integrates the resolver from `38xuc-bab77` and transitive closure from `46riy-wat80` into `Run._bootstrap_engines()` and `Run._finalize_state()`, validating both startup and final manifests against `schemas/manifest.schema.json` and verifying late-imported highlighted distributions appear in `methods.md` and `pubrun show packages`. Owner: `91dok-quq76`.
- Whole-Set regression, benchmark, and hygiene verification: child `27wij-sek59` executes `pytest tests/ -v`, `pytest benchmarks/test_benchmarks.py benchmarks/test_share_safety.py -o addopts="" -v`, `python3 examples/verify_all.py`, `python3 scripts/sanitize_paths.py --check --all`, `git status --short`, and the diff-scoped em/en dash check after `38xuc-bab77`, `46riy-wat80`, and `91dok-quq76` complete. Owner: `27wij-sek59`.

## Deferred / out of scope (with reason)

- Default global import hook (`sys.meta_path` or `builtins.__import__` patching): explicitly excluded by `81xor-yub15` to preserve host-program behavior and zero-overhead import paths; transient mid-run import-then-delete limitations are documented honestly instead.
  - Carrier-Declined: explicitly excluded by backlog item 81xor-yub15; transient mid-run unload limitation is documented in 91dok-quq76 and 27wij-sek59.
- Mandatory third-party `packaging` dependency or scientific-framework dependencies (`scikit-learn`, `Pillow`, `numpy`): explicitly prohibited by `81xor-yub15`; all resolution, marker evaluation, and tests use the Python standard library and deterministic local fixtures.
  - Carrier-Declined: explicitly prohibited by backlog item 81xor-yub15.
- Reproducibility preflight assessment logic: owned by sibling Set `repro-check` (`83pih-ted52`, backlog item `66gir-rir63`), which consumes `normalize_package_name` and `get_installed_distribution_versions` from `src/pubrun/capture/packages.py` rather than building a second package resolver.
  - Carrier: 83pih-ted52
- External benchmark submission, GitHub Gist creation, GitHub Issue posting, and High-Performance Computing (HPC) scheduler job submission: out of scope and prohibited without explicit maintainer authorization.
  - Carrier-Declined: prohibited by policy without explicit maintainer authorization.
- Multi-operating-system and multi-Python Continuous Integration (CI) matrix execution (`ubuntu-latest`, `ubuntu-24.04`, `windows-latest`, `macos-latest` across Python 3.8 through 3.14 in `.github/workflows/ci.yml`): cannot run inside a single local Linux worktree and must pass on pull request or push before release; noted explicitly by `27wij-sek59`.
  - Carrier-Declined: executed automatically by GitHub Actions CI (.github/workflows/ci.yml) on pull request or push; unavailable in a single local Linux worktree.

## Scope check

- Over-scope: none. Every child plan addresses only the dependency capture, identity resolution, caching, transitive closure, startup/finalization refresh, benchmarking, schema, and documentation requirements of `81xor-yub15`.
- Under-scope: none. All five implementation guidance items, all six acceptance criteria, and all shared validation and documentation requirements in `81xor-yub15` are assigned to child plans `38xuc-bab77`, `46riy-wat80`, `91dok-quq76`, and `27wij-sek59`.

## Required tests / validation

This orchestrator plan runs no tests directly. Whole-Set validation is performed by its child plans:

- Child `38xuc-bab77` runs `pytest tests/test_package_resolution.py tests/test_capture_engines.py tests/test_edge_cases.py tests/test_new_features.py tests/test_manifest_schema.py -v`.
- Child `46riy-wat80` runs `pytest tests/test_package_transitive.py tests/test_package_resolution.py tests/test_new_features.py tests/test_capture_engines.py tests/test_edge_cases.py tests/test_manifest_schema.py -v`.
- Child `91dok-quq76` runs `pytest tests/test_package_lifecycle.py tests/test_manifest_schema.py tests/test_package_resolution.py tests/test_package_transitive.py tests/test_capture_engines.py tests/test_edge_cases.py tests/test_new_features.py tests/test_tracker.py tests/test_reports.py tests/test_show_sections.py tests/test_methods_multi.py tests/test_tui.py tests/test_quality.py -v`.
- Child `27wij-sek59` runs `python3 benchmarks/package_capture_bench.py --small-count 10 --large-count 300 --repetitions 10 --cold-runs 3`, `pytest tests/test_package_benchmark.py -v`, `pytest tests/ -v`, `pytest benchmarks/test_benchmarks.py benchmarks/test_share_safety.py -o addopts="" -v`, `python3 examples/verify_all.py`, `python3 scripts/sanitize_paths.py --check --all`, `git status --short`, and the diff-scoped em/en dash check over updated documentation files.

## Open questions

### OQ-01: Proposed additive manifest field names under `packages`

- Blocking: no
- Status: resolved
- Owner: plan author (binding upon plan approval)
- Resolution or deferral rationale: Backlog item `81xor-yub15` notes that new manifest and API field names are proposals rather than pre-approved contracts. Child `91dok-quq76` proposes additive optional fields in `schemas/manifest.schema.json`: `snapshot_stage`, `unresolved`, `local_modules`, and `coverage_notes` on `$defs.packages_section`, and `import_names` and `observed_at` on `$defs.package_record` (plus `$defs.unresolved_package_record`). All existing required fields remain unchanged so legacy v1.0 manifests stay valid. The maintainer may rename any proposed field during review before approving `91dok-quq76`.

### OQ-02: Shared-storage benchmark availability during local execution

- Blocking: no
- Status: resolved
- Owner: plan author (binding upon plan approval)
- Resolution or deferral rationale: Local developer machines and CI runners normally expose only local storage (such as `ext4` or `tmpfs`), while shared Network File System (NFS) or Lustre storage is available only on cluster nodes. Child `27wij-sek59` records the detected filesystem type via `src/pubrun/capture/filesystem.py::get_filesystem`, documents local-storage scope honestly, and provides an optional `--workdir` argument on `benchmarks/package_capture_bench.py` so the maintainer can re-run the identical benchmark on shared storage without code changes.

## Validation and cross-check (verify before reporting the Set complete)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'. Runtime-demonstration reachability rule: for each `V-*` item demanding the software be observed acting (such as a run, a dispatch, or a transition) (as distinct from items demanding a diff, a file's content, or a test result, which are reachable by construction), name the code path that produces the observation or the sibling `E-*` that creates it, else the demand is UNDER-SCOPE.

- [ ] V-01 validates E-01
  - Required evidence: Path `.aw/records/plans/executed/20261121-dep-capture-01-38xuc-bab77-distribution-identity-resolution-caching-and-module-edge-cas.ipd.md` exists, shows `- Status: executed`, has all `E-*` items `performed` and all `V-*` items `pass`, and `aw ipd lint --phase post-transition` exits 0 on it.
  - Observed evidence:
  - Result: pending

- [ ] V-02 validates E-02
  - Required evidence: Path `.aw/records/plans/executed/20261121-dep-capture-02-46riy-wat80-recursive-marker-aware-transitive-dependency-resolution.ipd.md` exists, shows `- Status: executed`, has all `E-*` items `performed` and all `V-*` items `pass`, and `aw ipd lint --phase post-transition` exits 0 on it.
  - Observed evidence:
  - Result: pending

- [ ] V-03 validates E-03
  - Required evidence: Path `.aw/records/plans/executed/20261121-dep-capture-03-91dok-quq76-startup-to-finalization-package-merge-manifest-schema-and-re.ipd.md` exists, shows `- Status: executed`, has all `E-*` items `performed` and all `V-*` items `pass`, and `aw ipd lint --phase post-transition` exits 0 on it.
  - Observed evidence:
  - Result: pending

- [ ] V-04 validates E-04
  - Required evidence: Path `.aw/records/plans/executed/20261121-dep-capture-04-27wij-sek59-package-capture-benchmarking-documentation-sync-and-whole-se.ipd.md` exists, shows `- Status: executed`, has all `E-*` items `performed` and all `V-*` items `pass`, and `aw ipd lint --phase post-transition` exits 0 on it.
  - Observed evidence:
  - Result: pending

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

This orchestrator plan coordinates Set `dep-capture` (`38xuc-bab77`, `46riy-wat80`, `91dok-quq76`, `27wij-sek59`) and executes no application code directly.

Execution contract:
1. Open questions: all open questions (`OQ-01`, `OQ-02`) are resolved for review and become binding upon human approval of this Set (`- Status: approved`).
2. Scope declaration: this orchestrator declares only its own plan file as `- Scope-Paths:` for lifecycle retirement; it executes no application code and adds no non-confirmation checklist items.
3. Honesty rule (HARD MUST): confirm child completion only by inspecting the executed child plan files on disk and running `aw ipd lint --phase post-transition`, pasting actual runner output and exit codes into each `V-*` `Observed evidence:` field; never claim a child reached `executed` without verifying its file state.
4. Commit and push discipline: retire this orchestrator via `aw commit` path-scoped to its moved plan file (or let the `aw` runner retire it); never use `git add -A`, `git add .`, or `git commit -a`; never push without explicit human instruction.
5. Lifecycle transition on completion: once all four child plans (`38xuc-bab77`, `46riy-wat80`, `91dok-quq76`, `27wij-sek59`) reach `executed` on disk, this orchestrator must reach `.aw/records/plans/executed/` with `- Status: executed` through `aw ipd finalize`. Under an `aw` runner, the runner automatically retires the orchestrator once every child is `executed` and coverage passes; in standalone execution, run `aw ipd finalize 59soj-wuz17` directly. Never hand-roll a raw `git mv` to `.aw/records/plans/executed/`.
