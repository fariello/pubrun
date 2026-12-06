---
id: 67wop-pik16
status: reviewed
---
<!-- aw-managed: metadata lives in .aw/records/meta/67wop-pik16.jsonl; use `aw show 67wop-pik16`; agents read .aw/AGENT_QUICKSTART.md -->
# IPD: Document reconcile plugin API, API completeness, and manifest gaps

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md`, including requirement 12 (diagrams).

## Concern

Three reference-documentation completeness gaps were verified against `src/pubrun/` and `schemas/manifest.schema.json`:

1. **Undocumented reconciliation plugin API:** `docs/architecture.md`, `docs/functional_spec.md`, `docs/hpc.md`, and `CHANGELOG.md` advertise third-party out-of-band reconciliation adapters via `register_adapter()` and the `pubrun.reconcile_adapters` Python entry-point group. No reference document explains the `ReconciliationAdapter` protocol, dataclasses, sidecar validation rules, entry-point loading rules, or `pyproject.toml` entry-point syntax (`src/pubrun/reconcile/base.py`, `src/pubrun/reconcile/sidecar.py`, and `src/pubrun/reconcile/__init__.py`).
2. **Incomplete `docs/api.md` semantics:** `docs/api.md#Threading Model` omits seven public input/output (I/O) and provenance functions (`open()`, `register_file()`, `register_input()`, `register_output()`, `print()`, `subprocess.run()`/`Popen()`, and `popen()`). `docs/api.md` Section 8 omits the `src/pubrun/core.py::_should_log_pubrun_print` skip/deduplication rules and forked-process/timestamp behavior under `pubrun.print()`. `docs/api.md` Section 7 (`report()` and `artifact()`) omits inactive-run (`[events].on_inactive_annotate`) and `annotation` event behavior.
3. **Manifest and High-Performance Computing (HPC) hydration and field omissions:** `docs/manifest.md` (`### Inheritance from a parent snapshot (\`meta_ref\`)`) and `docs/hpc.md` (`### Parent snapshots (\`meta_ref\`)`) omit the `pubrun exec` non-hydration rule (`src/pubrun/report/utils.py::hydrate_manifest_with_report` skips hydrating suppressed `python` and `packages` sections when `invocation.entrypoint_type == "exec"`). `docs/manifest.md` (`### File provenance record (\`$defs.file_provenance_record\`)`) also omits ten schema fields (`sha256`, `size_bytes`, `mtime`, `ctime`, `mtime_ns`, `inode`, `device`, `realpath`, `is_symlink`, and `symlink_target`) from its field table.

## Scope

Close these reference-documentation gaps across three declared files: `docs/api.md`, `docs/manifest.md`, and `docs/hpc.md`. Make no Python runtime code or JSON Schema changes.

```mermaid
erDiagram
    RECONCILE_PACKAGE ||--o{ DOCS_API_MD : governs
    RECONCILE_PACKAGE ||--o{ DOCS_HPC_MD : governs
    CORE_AND_FILE_IO ||--o{ DOCS_API_MD : governs
    REPORT_UTILS ||--o{ DOCS_MANIFEST_MD : governs
    REPORT_UTILS ||--o{ DOCS_HPC_MD : governs
    MANIFEST_SCHEMA_JSON ||--o{ DOCS_MANIFEST_MD : governs
```

## Goal

Give operators and Python developers complete, accurate reference documentation for the Command-Line Interface (CLI)-only `pubrun.reconcile` adapter plugin Application Programming Interface (API), the full public API threading and I/O semantics, the `pubrun exec` `meta_ref` non-hydration rule, and the complete `File provenance record` field table.

## Detailed Implementation Checklist (TODO)

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: write for a modest executor that cannot hold much in its head. Each E-item is one step (one concern, about one file, executable in one focused pass) and its V-item names each unit it covers with its own check; a plan stays at about 5 E-items and 8 work Scope-Paths, else split it into more child plans (guidance, `IPD-Z603`). Accepted execution states: blocked, failed, pending, performed; terminal gate demands 'performed'.

### Task group 1: Complete API, manifest, and HPC reference documentation

- [ ] E-01 Add a concise `## 10. Reconciliation Adapter Plugin API (\`pubrun.reconcile\`)` section to `docs/api.md` (after `## 9. Post-hoc Reproducibility Diagnostics`, and add brief summary rows in `docs/api.md#API Summary`) documenting the CLI-only, standard-library-only subpackage contract (never imported by `import pubrun` and never importing `pubrun.core`) directly from `src/pubrun/reconcile/base.py`, `src/pubrun/reconcile/sidecar.py`, and `src/pubrun/reconcile/__init__.py`: `ReconciliationAdapter` protocol (`name`, `priority`, `can_handle(candidate)`, `reconcile_batch(candidates)`), `ReconciliationCandidate`, `ReconciliationObservation`, `AdapterBatchResult`, `AdapterRegistry` (`register`, `unregister`, `get`, `list_adapters`, `load_entry_points`), `register_adapter(adapter, *, replace=False)`, `get_default_registry(*, include_entry_points=True)`, name validation (`_ADAPTER_NAME_RE = r"\A[a-z][a-z0-9_-]{0,63}\Z"`), integer non-boolean `priority` validation, deterministic `(priority, name)` execution order alongside built-in priorities (`slurm=10`, `pbs=11`, `lsf=12`, `sge=13`, `local=20`), sidecar observation constraints (`terminal=True`, `TERMINAL_RECONCILIATION_STATUSES = ("completed", "failed", "interrupted", "crashed")`, `CONFIDENCE_LEVELS = ("high", "medium", "low")`, `reason` matching `_REASON_TOKEN_RE = r"\A[a-z][a-z0-9_]{0,63}\Z"`), entry-point loading behavior (`ADAPTER_ENTRY_POINT_GROUP = "pubrun.reconcile_adapters"`, accepting an adapter class, zero-arg factory, or adapter instance, registering with `replace=False`, and returning non-fatal warnings without raising), and a minimal `pyproject.toml` `[project.entry-points."pubrun.reconcile_adapters"]` example.
  - Depends on: none
  - Expected outcome: An engineer can implement, validate, and register a site-specific reconciliation adapter from `docs/api.md` without reading source code, and the heading produces the stable anchor `api.md#10-reconciliation-adapter-plugin-api-pubrunreconcile`.
  - Execution state: pending

- [ ] E-02 Update `docs/api.md` to: (a) add rows to `docs/api.md#Threading Model` for `open()`, `register_file()`, `register_input()`, `register_output()`, `print()`, `subprocess.run()`/`Popen()`, and `popen()`, stating exact observed thread-safety guarantees and caveats from `src/pubrun/core.py` and `src/pubrun/capture/file_io.py` (run-level `data_files` and budget mutations guarded by `run._data_files_lock` and `FileIoBudgetTracker._lock`, while individual `pubrun.open()` file handles are not thread-shared like `builtins.open()`; `print()` uses per-run `run._print_log_lock` and skips logging in forked child processes; `subprocess.run()`/`Popen()`/`popen()` guard record writes with `_manual_subproc_lock` and per-`Popen` `_pubrun_log_lock`); (b) document under `### \`pubrun.print(*args, **kwargs)\`` that `pubrun.print()` skips appending to `stdout.log` when `file=` is neither `None` nor `sys.stdout`, inside `pubrun.paused()`, when the run's console tee on `sys.stdout` is already recording (`src/pubrun/core.py::_should_log_pubrun_print`), or in a forked child process (`os.getpid() != run.pid`), and adds timestamps when `[console].capture_mode` is `"standard"` or `"deep"`; and (c) state explicitly in Section 7 (`pubrun.report()` and `pubrun.artifact()`) that both follow `[events].on_inactive_annotate` when no run is active (`src/pubrun/core.py::report`, `src/pubrun/core.py::artifact`) and emit an `annotation` event (`"report: <name>"` with `filename` and `summary`, or `"artifact: <filename>"` with `filename`) when a run is active.
  - Depends on: none
  - Expected outcome: `docs/api.md` accurately covers thread safety, skip/deduplication rules, and inactive-run/event semantics for every exported API symbol.
  - Execution state: pending

- [ ] E-03 Update `docs/manifest.md` to: (a) document under `### Inheritance from a parent snapshot (\`meta_ref\`)` that for `pubrun exec` runs (`invocation.entrypoint_type == "exec"`), intentionally suppressed `python` and `packages` sections (`capture_state.status == "suppressed"`) are never hydrated from a parent `meta.json` snapshot (`src/pubrun/report/utils.py::hydrate_manifest_with_report`); and (b) add all ten missing fields (`sha256`, `size_bytes`, `mtime`, `ctime`, `mtime_ns`, `inode`, `device`, `realpath`, `is_symlink`, and `symlink_target`) to `### File provenance record (\`$defs.file_provenance_record\`)` matching exact types and nullability in `schemas/manifest.schema.json` (`$defs.file_provenance_record`, specifically `is_symlink` as non-nullable `bool`, `size_bytes` as `int | null` with `>= 0`, `mtime`/`ctime` as `number | null`, `mtime_ns`/`inode`/`device` as `int | null`, and `realpath`/`symlink_target`/`sha256` as `string | null`).
  - Depends on: none
  - Expected outcome: `docs/manifest.md` documents all 37 properties of `$defs.file_provenance_record` in its field table with exact types and nullability, and accurately states the `pubrun exec` hydration boundary.
  - Execution state: pending

- [ ] E-04 Update `docs/hpc.md` to: (a) link from `### Out-of-band reconciliation (\`pubrun status --reconcile\`)` to the new `pubrun.reconcile` plugin API section in `docs/api.md` using the relative anchor `api.md#10-reconciliation-adapter-plugin-api-pubrunreconcile`; and (b) note under `### Parent snapshots (\`meta_ref\`)` that `pubrun exec` runs keep `python` and `packages` suppressed and do not inherit those two sections from a parent `meta.json` (`src/pubrun/report/utils.py::hydrate_manifest_with_report`).
  - Depends on: E-01
  - Expected outcome: `docs/hpc.md` connects cluster operators directly to the adapter plugin API with a verified relative anchor and accurately documents `pubrun exec` parent hydration behavior.
  - Execution state: pending

## Project conventions discovered (Step 0)

- `docs/api.md`, `docs/manifest.md`, and `docs/hpc.md` use relative markdown links (`manifest.md#...`, `api.md#...`) with a consistent top and bottom navigation bar.
- User-facing docs must contain zero Unicode em dashes (`U+2014`) or en dashes (`U+2013`), per `AGENTS.md`.
- Cite code by symbol (`path::Symbol`, `path::Class.method`, `path::CONSTANT`) and Markdown sections by exact heading (`path#Heading text`) or quoted text (`` `path` "text" ``), rather than bare line numbers (`IPD-C801`).
- Sibling child plans in Set `doc-audit` edit disjoint files (`93ton-fej55` edits `docs/architecture.md`, `docs/configuration.md`, `src/pubrun/resources/default.toml`, `docs/cli.md`, `docs/functional_spec.md`; `95yaf-vir94` edits `README.md` and `examples/`); `96jag-qus13` runs after `67wop-pik16` completes.

## Findings

| ID | Severity | Remediation Risk | Persona | Evidence | Proposed Action |
|---|---|---|---|---|---|
| `DOC-03` | High | Low | Architect, Operator | `src/pubrun/reconcile/base.py`, `src/pubrun/reconcile/sidecar.py`, and `src/pubrun/reconcile/__init__.py` export `ReconciliationAdapter`, `ReconciliationCandidate`, `ReconciliationObservation`, `AdapterBatchResult`, `AdapterRegistry`, `register_adapter`, `get_default_registry`, and `ADAPTER_ENTRY_POINT_GROUP = "pubrun.reconcile_adapters"`, referenced by four docs but undocumented in `docs/api.md` and `docs/hpc.md`. | `E-01`, `E-04` |
| `DOC-06` | Medium | Low | Software Engineer | `docs/api.md#Threading Model` omits seven public I/O functions; Section 8 omits `src/pubrun/core.py::_should_log_pubrun_print` skip/deduplication rules and forked-process/timestamp behavior; Section 7 omits `report()`/`artifact()` inactive-run and `annotation`-event behavior. | `E-02` |
| `DOC-07` | Medium | Low | Software Engineer, Operator | `src/pubrun/report/utils.py::hydrate_manifest_with_report` skips hydrating suppressed `python`/`packages` when `entrypoint_type == "exec"`; `docs/manifest.md` (`### File provenance record (\`$defs.file_provenance_record\`)`) omits ten `stat`/`realpath`/`sha256` fields defined in `schemas/manifest.schema.json`. | `E-03`, `E-04` |

## Proposed changes (ordered, validatable)

1. `docs/api.md` (`E-01`, Remediation Risk: Low): Add concise `## 10. Reconciliation Adapter Plugin API (\`pubrun.reconcile\`)` reference, validation/entry-point rules, `pyproject.toml` snippet, and `API Summary` rows.
2. `docs/api.md` (`E-02`, Remediation Risk: Low): Complete `## Threading Model` table, `pubrun.print()` skip/deduplication/fork/timestamp rules, and Section 7 `report()`/`artifact()` inactive-run and `annotation`-event notes.
3. `docs/manifest.md` (`E-03`, Remediation Risk: Low): Document the `pubrun exec` non-hydration rule under `### Inheritance from a parent snapshot (\`meta_ref\`)` and add all ten missing fields to `### File provenance record (\`$defs.file_provenance_record\`)` against `schemas/manifest.schema.json`.
4. `docs/hpc.md` (`E-04`, Remediation Risk: Low): Cross-link `api.md#10-reconciliation-adapter-plugin-api-pubrunreconcile` from `### Out-of-band reconciliation (\`pubrun status --reconcile\`)` and note the `pubrun exec` non-hydration rule under `### Parent snapshots (\`meta_ref\`)`.

## Deferred / out of scope (with reason)

None within this child plan. Set-level out-of-scope items are tracked on orchestrator `59qut-giv82`: `DOC-10` (`pubrun meta --help`, carrier backlog `51fef-vuv84`) and `DOC-11` (maintainer email unification, resolved on 2026-12-06 and carried by backlog `64gab-kis86`).

## Scope check

- Over-scope: none. Keep the new `pubrun.reconcile` API section concise and reference-focused (no tutorial bloat; Complexity axis guarded).
- Under-scope: none. Every symbol and validation constraint in `src/pubrun/reconcile/base.py` and `sidecar.py` needed to implement and register a plugin, every missing Threading Model / Section 7 / Section 8 detail, and all 37 `$defs.file_provenance_record` fields are covered.

## Required tests / validation

- Cross-check every documented symbol, signature, validation pattern, lock, and default against `src/pubrun/reconcile/base.py`, `src/pubrun/reconcile/sidecar.py`, `src/pubrun/reconcile/__init__.py`, `src/pubrun/core.py`, `src/pubrun/capture/file_io.py`, `src/pubrun/report/utils.py`, and `schemas/manifest.schema.json`.
- Verify every property of `$defs.file_provenance_record` in `schemas/manifest.schema.json` appears as a table row in `docs/manifest.md`'s `File provenance record` table:
  `python3 -c 'import json, pathlib; schema = json.loads(pathlib.Path("schemas/manifest.schema.json").read_text(encoding="utf-8")); props = list(schema["$defs"]["file_provenance_record"]["properties"]); text = pathlib.Path("docs/manifest.md").read_text(encoding="utf-8"); sec = text.split("### File provenance record")[1].split("#### Directory fingerprint summary")[0]; col1 = "\n".join(l.split("|")[1] for l in sec.splitlines() if l.lstrip().startswith("|") and len(l.split("|")) > 2); missing = [k for k in props if f"`{k}`" not in col1]; print("total_props:", len(props), "missing:", missing); assert not missing'`
- Verify all relative markdown links and heading anchors in `docs/api.md`, `docs/manifest.md`, and `docs/hpc.md` (including `api.md#10-reconciliation-adapter-plugin-api-pubrunreconcile` in `docs/hpc.md`) resolve cleanly:
  `python3 -c 'import pathlib, re; slug = lambda s: re.sub(r"[^a-z0-9 _-]", "", s.lower()).replace(" ", "-"); anchors = {p.name: {slug(m.group(1)) for m in re.finditer(r"^#+\s+(.+)$", p.read_text(encoding="utf-8"), re.M)} for p in pathlib.Path("docs").glob("*.md")}; broken = []; [broken.append((f, t)) for f in ["docs/api.md", "docs/manifest.md", "docs/hpc.md"] for t in re.findall(r"\]\(([^)]+)\)", pathlib.Path(f).read_text(encoding="utf-8")) if not t.startswith(("http://", "https://", "mailto:")) and ((t.startswith("#") and t[1:] not in anchors[pathlib.Path(f).name]) or (".md#" in t and not t.startswith("..") and t.split("#", 1)[1] not in anchors.get(t.split("#", 1)[0], set())))]; print("broken_links:", broken); assert not broken'`
- Run a deterministic Unicode dash check over all three edited files confirming zero matches for `U+2013` or `U+2014`:
  `python3 -c 'import pathlib; files = ["docs/api.md", "docs/manifest.md", "docs/hpc.md"]; hits = [(f, i) for f in files for i, l in enumerate(pathlib.Path(f).read_text(encoding="utf-8").splitlines(), 1) if "\u2013" in l or "\u2014" in l]; print("dash_hits:", hits); assert not hits'`

## Spec / documentation sync

This plan directly updates `docs/api.md`, `docs/manifest.md`, and `docs/hpc.md` to match existing code and `schemas/manifest.schema.json`; `docs/functional_spec.md#18.3 Hydration Rules` is updated in sibling `93ton-fej55`.

## Open questions

None.

## Validation and cross-check (verify before reporting done)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'. Runtime-demonstration reachability rule: for each `V-*` item demanding the software be observed acting (such as a run, a dispatch, or a transition), name the code path that produces the observation or the sibling `E-*` that creates it, else the demand is UNDER-SCOPE.

- [ ] V-01 validates E-01
  - Required evidence: Diff of `docs/api.md` confirming `## 10. Reconciliation Adapter Plugin API (\`pubrun.reconcile\`)` and `## API Summary` document `ReconciliationAdapter`, `ReconciliationCandidate`, `ReconciliationObservation`, `AdapterBatchResult`, `AdapterRegistry`, `register_adapter`, `get_default_registry(*, include_entry_points=True)`, `_ADAPTER_NAME_RE`, `_REASON_TOKEN_RE`, `TERMINAL_RECONCILIATION_STATUSES`, `CONFIDENCE_LEVELS`, built-in priorities (`10`/`11`/`12`/`13`/`20`), entry-point loading behavior, and `[project.entry-points."pubrun.reconcile_adapters"]` matching `src/pubrun/reconcile/base.py` and `src/pubrun/reconcile/sidecar.py`.
  - Observed evidence:
  - Result: pending

- [ ] V-02 validates E-02
  - Required evidence: Diff of `docs/api.md` confirming all seven omitted functions appear in `## Threading Model` accurately matching locks in `src/pubrun/core.py` and `src/pubrun/capture/file_io.py`, `pubrun.print()` documents `_should_log_pubrun_print` skip rules plus forked-process skip and timestamp behavior, and Section 7 documents `report()`/`artifact()` inactive-run and `annotation`-event behavior.
  - Observed evidence:
  - Result: pending

- [ ] V-03 validates E-03
  - Required evidence: Diff of `docs/manifest.md` confirming the `pubrun exec` `python`/`packages` non-hydration rule under `### Inheritance from a parent snapshot (\`meta_ref\`)` and all ten added `stat`/`realpath`/`sha256` rows (with `is_symlink` non-nullable `bool`) in `### File provenance record (\`$defs.file_provenance_record\`)`, plus pasted output of the `$defs.file_provenance_record` schema-coverage command showing `missing: []`.
  - Observed evidence:
  - Result: pending

- [ ] V-04 validates E-04
  - Required evidence: Diff of `docs/hpc.md` confirming the `api.md#10-reconciliation-adapter-plugin-api-pubrunreconcile` link under `### Out-of-band reconciliation (\`pubrun status --reconcile\`)` and the `pubrun exec` non-hydration note under `### Parent snapshots (\`meta_ref\`)`, plus pasted outputs of the markdown link/anchor check (`broken_links: []`) and Unicode dash check (`dash_hits: []`) across `docs/api.md`, `docs/manifest.md`, and `docs/hpc.md`.
  - Observed evidence:
  - Result: pending

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

Human approval is required before executing this plan (status must be `approved` via `aw ipd set approved 67wop-pik16 --by-human`; no blocking open questions remain). Follow the agent execution contract:

- **Scope fence:** Declared `scope_paths` (`aw show 67wop-pik16`) are `docs/api.md`, `docs/manifest.md`, and `docs/hpc.md`. Keep edits within those paths; if an out-of-scope edit is required or a declared path needs no edit, justify it via `--scope-reason` or `--scope-ack` at finalize rather than stopping over a scope question (stop only for a genuinely unsafe condition such as an unresolvable concurrent-edit conflict or absent prerequisite symbols).
- **Honesty rule:** You MUST execute every required validation command and paste the actual runner output into `Observed evidence:`; never claim unrun checks or passes.
- **Commits and push:** Commit only files modified for this plan through `aw commit 67wop-pik16 -- <paths>` (never `git add -A` or `git commit -a`). Never push without explicit human instruction.
- **Lifecycle transition:** When running under `aw oc run` or `aw agy run`, the runner owns `aw ipd begin` and `aw ipd finalize`. When executing directly without a runner, run `aw ipd begin` before edits and complete the terminal transition via `aw ipd finalize` once every `E-*` is `performed` and every `V-*` is `pass` (never hand-run `git mv` to `executed/`).
