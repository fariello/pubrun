# IPD: Document reconcile plugin API, API completeness, and manifest gaps

- Date: 2026-12-04
- Kind: child
- Concern: Three reference-documentation completeness gaps were verified against `src/pubrun/`: (1) `docs/architecture.md`, `docs/functional_spec.md`, `docs/hpc.md`, and `CHANGELOG.md` advertise third-party reconciliation adapters via `register_adapter()` and the `pubrun.reconcile_adapters` entry-point group, yet no reference doc explains the `ReconciliationAdapter` protocol, dataclasses, validation rules, or `pyproject.toml` entry-point syntax (`src/pubrun/reconcile/base.py` and `src/pubrun/reconcile/__init__.py`); (2) `docs/api.md` omits 7 public I/O and provenance functions (`open()`, `register_file()`, `register_input()`, `register_output()`, `print()`, `subprocess.run`/`Popen`, and `popen()`) from its `## Threading Model` table, omits the `src/pubrun/core.py::_should_log_pubrun_print` skip/deduplication rules under `pubrun.print()`, and omits inactive-run and annotation-event behavior in Section 7 (`report()`/`artifact()`); and (3) `docs/manifest.md` and `docs/hpc.md` omit the `pubrun exec` non-hydration rule (`src/pubrun/report/utils.py::hydrate_manifest_with_report` skips hydrating `python` and `packages` for `entrypoint_type == "exec"`), and `docs/manifest.md` omits `sha256`, `size_bytes`, `mtime`, `ctime`, `mtime_ns`, `inode`, `device`, `realpath`, `is_symlink`, and `symlink_target` from its `File provenance record` field table.
- Scope: Close these reference gaps in `docs/api.md`, `docs/manifest.md`, and `docs/hpc.md`. No Python runtime code changes.
- Scope-Paths: docs/api.md, docs/manifest.md, docs/hpc.md
- Item-Dependencies: none
- Status: to-review
- Work-Kind: chore
- Priority: medium
- Set: doc-audit
- Order: 2
- Highest E allocated: 04
- Author: Antigravity model=Gemini
- Id: tlpmpl

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md`, including requirement 12 (diagrams).

## Workflow history

- 2026-12-04 /assess documentation (Antigravity model=Gemini): assessed; proposed 4 reference-documentation additions covering DOC-03, DOC-06, and DOC-07.

## Goal

Give operators and Python developers complete, accurate reference documentation for the `pubrun.reconcile` adapter plugin contract, the full public API threading and I/O semantics, the `pubrun exec` `meta_ref` non-hydration rule, and the complete `File provenance record` field table.

## Detailed Implementation Checklist (TODO)

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: write for a modest executor that cannot hold much in its head. Each E-item is one step (one concern, about one file, executable in one focused pass) and its V-item names each unit it covers with its own check; a plan stays at about 5 E-items and 8 work Scope-Paths, else split it into more child plans (guidance, `IPD-Z603`). Accepted execution states: blocked, failed, pending, performed; terminal gate demands 'performed'.

### Task group 1: Complete API, manifest, and HPC reference documentation

- [ ] E-01 Add a concise "Reconciliation Adapter Plugin API (`pubrun.reconcile`)" section to `docs/api.md` documenting the CLI-only subpackage contract directly from `src/pubrun/reconcile/base.py` and `src/pubrun/reconcile/__init__.py`: `ReconciliationAdapter` protocol (`name`, `priority`, `can_handle(candidate)`, `reconcile_batch(candidates)`), `ReconciliationCandidate`, `ReconciliationObservation`, `AdapterBatchResult`, `AdapterRegistry`, `register_adapter(adapter, *, replace=False)`, `get_default_registry()`, name/priority validation patterns, deterministic `(priority, name)` execution order alongside built-in priorities (`slurm=10`, `pbs=11`, `lsf=12`, `sge=13`, `local=20`), valid `status`/`confidence` values, and a minimal `pyproject.toml` `[project.entry-points."pubrun.reconcile_adapters"]` example.
  - Depends on: none
  - Expected outcome: An engineer can implement and register a site-specific reconciliation adapter from `docs/api.md` without reading source code.
  - Execution state: pending

- [ ] E-02 Update `docs/api.md` to: (a) inspect locking in `src/pubrun/core.py` and `src/pubrun/capture/file_io.py` and add rows to `## Threading Model` for `open()`, `register_file()`, `register_input()`, `register_output()`, `print()`, `subprocess.run()`/`Popen()`, and `popen()` (stating exact thread-safety guarantees and any caveats observed in code); (b) document under `### pubrun.print(*args, **kwargs)` that `pubrun.print()` skips appending to `stdout.log` when `file=` is not `sys.stdout`, inside `pubrun.paused()`, or when the run's console tee on `sys.stdout` is already recording (`src/pubrun/core.py::_should_log_pubrun_print`); and (c) state explicitly in Section 7 (`pubrun.report()` and `pubrun.artifact()`) that both follow `[events].on_inactive_annotate` when no run is active and emit an `annotation` event when a run is active.
  - Depends on: none
  - Expected outcome: `docs/api.md` accurately covers thread safety and edge-case semantics for every exported API symbol.
  - Execution state: pending

- [ ] E-03 Update `docs/manifest.md` to: (a) document under `### Inheritance from a parent snapshot (meta_ref)` that for `pubrun exec` runs (`invocation.entrypoint_type == "exec"`), intentionally suppressed `python` and `packages` sections are never hydrated from a parent `meta.json` snapshot (`src/pubrun/report/utils.py::hydrate_manifest_with_report`); and (b) add `sha256`, `size_bytes`, `mtime`, `ctime`, `mtime_ns`, `inode`, `device`, `realpath`, `is_symlink`, and `symlink_target` with exact types and nullability from `schemas/manifest.schema.json` (`$defs.file_provenance_record`) to the `File provenance record` field table.
  - Depends on: none
  - Expected outcome: `docs/manifest.md` documents every field of `$defs.file_provenance_record` in the table and accurately states the `pubrun exec` hydration boundary.
  - Execution state: pending

- [ ] E-04 Update `docs/hpc.md` to: (a) link from `### Out-of-band reconciliation` to the new `pubrun.reconcile` plugin API section in `docs/api.md` (with a valid relative anchor); and (b) note under `### Parent snapshots (meta_ref)` that `pubrun exec` runs keep `python` and `packages` suppressed and do not inherit those two sections from a parent `meta.json`.
  - Depends on: E-01
  - Expected outcome: `docs/hpc.md` connects cluster operators directly to the adapter plugin API and accurately documents `pubrun exec` parent hydration behavior.
  - Execution state: pending

## Project conventions discovered (Step 0)

- `docs/api.md`, `docs/manifest.md`, and `docs/hpc.md` use relative markdown links (`manifest.md#...`, `api.md#...`) with a consistent top and bottom navigation bar.
- User-facing docs must contain zero Unicode em or en dashes (`AGENTS.md`).
- Cite code by symbol (`module.function`) or quoted content string rather than bare line numbers (`IPD-C801`).

## Findings

| ID | Severity | Remediation Risk | Persona | Evidence | Proposed Action |
|---|---|---|---|---|---|
| `DOC-03` | High | Low | Architect, Operator | `src/pubrun/reconcile/base.py` and `src/pubrun/reconcile/__init__.py` export `ReconciliationAdapter`, `ReconciliationCandidate`, `ReconciliationObservation`, `AdapterBatchResult`, `AdapterRegistry`, `register_adapter`, `get_default_registry`, and `ADAPTER_ENTRY_POINT_GROUP = "pubrun.reconcile_adapters"`, referenced by four docs but undocumented in `docs/api.md` and `docs/hpc.md`. | `E-01`, `E-04` |
| `DOC-06` | Medium | Low | Software Engineer | `docs/api.md` `## Threading Model` omits 7 public I/O functions; Section 8 omits `src/pubrun/core.py::_should_log_pubrun_print` skip/dedup rules; Section 7 omits `report()`/`artifact()` inactive-run and annotation-event behavior. | `E-02` |
| `DOC-07` | Medium | Low | Software Engineer, Operator | `src/pubrun/report/utils.py::hydrate_manifest_with_report` skips hydrating `python`/`packages` when `entrypoint_type == "exec"`; `docs/manifest.md` `File provenance record` table omits 10 `stat`/`realpath`/`sha256` fields defined in `schemas/manifest.schema.json`. | `E-03`, `E-04` |

## Proposed changes (ordered, validatable)

1. `docs/api.md` (`E-01`, Remediation Risk: Low): Add concise `pubrun.reconcile` adapter plugin API reference and entry-point snippet.
2. `docs/api.md` (`E-02`, Remediation Risk: Low): Complete Threading Model table, `pubrun.print()` deduplication/skip rules, and `report()`/`artifact()` inactive-run/event notes.
3. `docs/manifest.md` (`E-03`, Remediation Risk: Low): Document `pubrun exec` non-hydration rule and complete the `File provenance record` field table against `schemas/manifest.schema.json`.
4. `docs/hpc.md` (`E-04`, Remediation Risk: Low): Cross-link the new `docs/api.md` reconcile plugin section and note the `pubrun exec` non-hydration rule.

## Deferred / out of scope (with reason)

None within this child plan (see orchestrator `ci35jq` for Set-level out-of-scope items `DOC-10` and `DOC-11`).

## Scope check

- Over-scope: none. Keep the new `pubrun.reconcile` API section concise and reference-focused (no tutorial bloat; Complexity axis guarded).
- Under-scope: none. All symbols in `src/pubrun/reconcile/base.py` needed to write and register a plugin are covered.

## Required tests / validation

- Cross-check every documented symbol, signature, and default against `src/pubrun/reconcile/base.py`, `src/pubrun/core.py`, `src/pubrun/capture/file_io.py`, `src/pubrun/report/utils.py`, and `schemas/manifest.schema.json`.
- Verify all markdown links and heading anchors in `docs/api.md`, `docs/manifest.md`, and `docs/hpc.md` resolve cleanly.
- Verify zero Unicode em/en dashes (`U+2014`/`U+2013`) in edited files.

## Spec / documentation sync

This plan directly updates `docs/api.md`, `docs/manifest.md`, and `docs/hpc.md` to match existing code and `schemas/manifest.schema.json`; `docs/functional_spec.md` Section 18.3 is updated in sibling `v1dd6x`.

## Open questions

None.

## Validation and cross-check (verify before reporting done)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'. Runtime-demonstration reachability rule: for each `V-*` item demanding the software be observed acting (such as a run, a dispatch, or a transition), name the code path that produces the observation or the sibling `E-*` that creates it, else the demand is UNDER-SCOPE.

- [ ] V-01 validates E-01
  - Required evidence: Diff of `docs/api.md` confirming `ReconciliationAdapter`, `ReconciliationCandidate`, `ReconciliationObservation`, `AdapterBatchResult`, `AdapterRegistry`, `register_adapter`, `get_default_registry`, built-in priorities (`10`/`11`/`12`/`13`/`20`), and `[project.entry-points."pubrun.reconcile_adapters"]` match `src/pubrun/reconcile/base.py`.
  - Observed evidence:
  - Result: pending

- [ ] V-02 validates E-02
  - Required evidence: Diff of `docs/api.md` confirming all 7 omitted functions appear in `## Threading Model` accurately matching locks in `src/pubrun/core.py` and `src/pubrun/capture/file_io.py`, `pubrun.print()` documents `_should_log_pubrun_print` skip rules, and Section 7 documents inactive-run and annotation-event behavior.
  - Observed evidence:
  - Result: pending

- [ ] V-03 validates E-03
  - Required evidence: Diff of `docs/manifest.md` confirming the `pubrun exec` `python`/`packages` non-hydration rule under `meta_ref` and all 10 `stat`/`realpath`/`sha256` rows in `File provenance record` matching `schemas/manifest.schema.json` (`$defs.file_provenance_record`).
  - Observed evidence:
  - Result: pending

- [ ] V-04 validates E-04
  - Required evidence: Diff of `docs/hpc.md` plus pasted markdown link/anchor check confirming the link to `docs/api.md` resolves and zero em/en dashes appear in `docs/api.md`, `docs/manifest.md`, and `docs/hpc.md`.
  - Observed evidence:
  - Result: pending

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

Human approval is required before executing this plan (optionally run `/plan-review` first). Follow the agent execution contract: run `aw ipd begin` before edits, commit only files modified for this plan through `aw commit tlpmpl -- <paths>`, paste actual validation evidence into `Observed evidence:`, and complete the terminal lifecycle transition via `aw ipd finalize` once every `E-*` is `performed` and every `V-*` is `pass`.
