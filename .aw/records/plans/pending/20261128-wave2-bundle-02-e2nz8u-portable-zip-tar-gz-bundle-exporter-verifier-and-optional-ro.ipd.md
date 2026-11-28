# IPD: Portable zip/tar.gz bundle exporter, verifier, and optional RO-Crate 1.1 metadata

- Date: 2026-11-28
- Kind: child
- Concern: Backlog item `777g1f` requires exporting self-contained `.zip` and `.tar.gz` provenance bundles gated by the generalized structural share-safety validator (`tni9ek`), with optional Research Object Crate (RO-Crate) JavaScript Object Notation for Linking Data (JSON-LD) metadata. No archive builder, atomic writer, tar-header identity scrubber, integrity verifier, or RO-Crate 1.1 graph generator exists in `src/pubrun/bundle/`.
- Scope: Add `src/pubrun/bundle/rocrate.py` (RO-Crate 1.1 JSON-LD builder and graph validator) and `src/pubrun/bundle/export.py` (self-contained run collector with policy-checked `meta_ref` hydration, fail-closed share-safety gate, atomic `.zip` and `.tar.gz` archive writer with scrubbed tar headers, and safe in-memory archive verifier), re-export public symbols from `src/pubrun/bundle/__init__.py`, and add behavioral tests in `tests/test_bundle_rocrate.py` and `tests/test_bundle_export.py`. Command-Line Interface (CLI) wiring and documentation sync are handled by `9po32s`.
- Scope-Paths: src/pubrun/bundle/__init__.py, src/pubrun/bundle/rocrate.py, src/pubrun/bundle/export.py, tests/test_bundle_rocrate.py, tests/test_bundle_export.py
- Item-Dependencies: executed:tni9ek
- Status: to-review
- Short-Description: Export and verify self-contained share-safe zip/tar.gz provenance bundles with optional RO-Crate 1.1 JSON-LD metadata
- Work-Kind: feature
- Priority: high
- From-Backlog: 777g1f
- Set: wave2-bundle
- Order: 2
- Highest E allocated: 04
- Author: Antigravity
- Id: e2nz8u

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md` (`.agents/workflows/technical-writing/technical-writing.md` in a legacy-layout install), including requirement 12 (diagrams).

## Workflow history

- 2026-11-28 to-review (aw set): Authored review-ready child plans for Set wave2-bundle from backlog item 777g1f
- 2026-11-28 draft (Antigravity): created.

## Goal

Assemble, fail-closed gate, atomically write, and independently verify self-contained `.zip` and `.tar.gz` provenance bundles with deterministic archive layout, scrubbed tar metadata headers, SHA-256 member checksums, and optional RO-Crate 1.1 JSON-LD metadata using Python standard-library modules only.

### Bundle export and verification pipeline

```mermaid
flowchart TD
    RUNS["Selected run directories"] --> COLLECT["Collect allowlisted members + policy-checked meta_ref hydration"]
    COLLECT --> REDACT["Redact every member via pubrun.bundle.redact (tni9ek)"]
    REDACT --> MANIFEST["Build bundle_manifest.json (SHA-256 inventory)"]
    MANIFEST --> ROC_OPT{"ro_crate enabled?"}
    ROC_OPT -->|"Yes"| ROC["Build ro-crate-metadata.json from redacted manifests"]
    ROC_OPT -->|"No"| GATE["check_bundle_members_share_safe(...) (tni9ek)"]
    ROC --> GATE
    GATE --> SAFE{"Share-safety gate passed?"}
    SAFE -->|"No"| ABORT["Raise BundleShareSafetyError; write zero archive files"]
    SAFE -->|"Yes"| WRITE["Write deterministic zip or tar.gz (uid=0, uname='') to temp file + fsync + os.replace"]
    WRITE --> VERIFY["verify_bundle(archive): zip-slip, tar-header, SHA-256, RO-Crate, and share-safety checks"]
```

## Detailed Implementation Checklist (TODO)

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: write for a modest executor that cannot hold much in its head. Each E-item is one step (one concern, about one file, executable in one focused pass) and its V-item names each unit it covers with its own check; a plan stays at about 5 E-items and 8 work Scope-Paths, else split it into more child plans (guidance, `IPD-Z603`). Accepted execution states: blocked, failed, pending, performed; terminal gate demands 'performed'.

### Task group 1: RO-Crate 1.1 JSON-LD generator and validator

- [ ] E-01 Create `src/pubrun/bundle/rocrate.py` implementing RO-Crate 1.1 JSON-LD metadata generation and structural graph validation using stdlib only:
  - Implement `build_rocrate_metadata(bundle_manifest, redacted_manifests, file_entries, *, created_at_utc, bundle_name=None, license_id=None) -> Dict[str, Any]` building a conforming RO-Crate 1.1 document (`"@context": "https://w3id.org/ro/crate/1.1/context"`, `"@graph": [...]`):
    - **RO-Crate Metadata File Descriptor**: `@id: "ro-crate-metadata.json"`, `@type: "CreativeWork"`, `conformsTo: {"@id": "https://w3id.org/ro/crate/1.1"}`, `about: {"@id": "./"}`.
    - **Root Data Entity**: `@id: "./"`, `@type: "Dataset"`, `name` (default `"pubrun provenance bundle (<run_id>)"` for 1 run or `"pubrun provenance bundle (<N> runs)"` for multiple runs), `description`, `datePublished` (ISO-8601 Coordinated Universal Time (UTC) `YYYY-MM-DDTHH:MM:SSZ`), `hasPart` referencing every bundled `File` entity, `mentions` referencing every `#run-<safe_run_id>` `CreateAction`, and `license` only when `license_id` is explicitly passed (never inventing a license).
    - **File Data Entities**: for every bundled member in `file_entries` (excluding `ro-crate-metadata.json`), emit `@id` (POSIX archive relative path), `@type: "File"`, `name`, `encodingFormat` (MIME type), `contentSize` (string byte size), and `sha256`.
    - **Contextual provenance entities** built strictly from the already-redacted manifests:
      - `#pubrun-software` (`SoftwareApplication` with `name: "pubrun"`, `version: pubrun.__version__`, `url: "https://github.com/fariello/pubrun"`).
      - Per-run `#run-<safe_run_id>` (`CreateAction` with `name`, `instrument` referencing `#pubrun-software` and optional `#python-<safe_run_id>`, `startTime`/`endTime` ISO-8601 UTC when numeric, `actionStatus` mapped from `status.outcome` to `https://schema.org/CompletedActionStatus`, `FailedActionStatus`, `ActiveActionStatus`, or `PotentialActionStatus`, `object` referencing sanitized input entities, and `result` referencing that run's bundled files and sanitized output entities).
      - Per-run `#python-<safe_run_id>` (`SoftwareApplication` when `python.version` is non-empty) and `#git-<safe_run_id>` (`SoftwareSourceCode` with `version`/`identifier` set to `git.commit` and `codeRepository` set only when `git.remote_url` has `representation == "plain"` and a non-empty sanitized `value`).
      - Sanitized contextual input/output entities (`#input-<safe_run_id>-<idx>`, `#output-<safe_run_id>-<idx>`) derived from `data_files.{inputs,outputs,mixed}` and `artifacts` using basename or sanitized label, `contentSize`, and `sha256`, with zero raw absolute host paths.
    - Guarantee unique `@id` entries across `@graph` and full referential integrity for every internal `{"@id": ...}` link.
  - Implement `validate_rocrate_graph(doc: Dict[str, Any], *, expected_files: Optional[Sequence[str]] = None) -> Tuple[bool, List[str]]` checking `@context`, `@graph` structure, Metadata Descriptor (`ro-crate-metadata.json`), Root Data Entity (`./`), unique `@id` values, internal reference resolution, and (when `expected_files` is provided) complete `hasPart` and `File` coverage.
  - Depends on: none
  - Expected outcome: `src/pubrun/bundle/rocrate.py` generates valid RO-Crate 1.1 JSON-LD graphs strictly from redacted inputs and deterministically detects structural or referential graph defects.
  - Execution state: pending

### Task group 2: Self-contained bundle exporter and archive verifier

- [ ] E-02 Create `src/pubrun/bundle/export.py` and re-export the public bundle Application Programming Interface (API) from `src/pubrun/bundle/__init__.py`:
  - Define exceptions `BundleError`, `BundleShareSafetyError` (carrying `.report: ShareSafetyReport` without echoing any raw leaked value in its message), and `BundleVerificationError`, plus dataclasses `BundleExportOptions`, `BundleExportResult`, and `BundleVerifyResult`.
  - Implement `infer_bundle_format(output_path: Optional[Path], explicit_format: Optional[str]) -> str` supporting `"zip"` and `"tar.gz"` (inferring `"tar.gz"` from `.tar.gz`/`.tgz`, `"zip"` from `.zip`, defaulting to `"zip"` when neither specifies, and validating explicit format choices).
  - Implement `default_bundle_filename(run_ids: Sequence[str], fmt: str, *, created_at_utc: Optional[float] = None) -> str` producing non-identifying names: `pubrun-bundle-<safe_run_id>.<ext>` for one run or `pubrun-bundle-<N>runs-<YYYYMMDD-HHMMSSZ>.<ext>` for multiple runs.
  - Implement `export_bundle(run_dirs: Sequence[Path], options: BundleExportOptions, *, config: Optional[Dict[str, Any]] = None) -> BundleExportResult`:
    - Validate `run_dirs` is non-empty and reject existing `options.output_path` with `FileExistsError` unless `options.force` is `True`.
    - For each run directory, load `manifest.json` (raising `BundleError` if missing, non-regular/escaping symlink, or invalid JSON), hydrate parent `meta_ref` through `src/pubrun/report/utils.py::hydrate_manifest_with_report` (honoring `[report]` allowlist policy), strip transient `"is_hydrated"` keys from hydrated sections so the output stays valid against `schemas/manifest.schema.json`, and record hydration status, inherited sections, and warnings.
    - Collect ONLY allowlisted regular files inside `run_dir` (rejecting escaping symlinks, `.pubrun.lock`, `*.prof`, and arbitrary untracked files): `manifest.json`, optional `config.resolved.json`, optional `events.jsonl` (when `include_events=True`), optional `methods.md` or `methods.tex` (generating `methods.md` from the redacted manifest via `src/pubrun/report/methods.py::generate_report` if neither exists), optional `reconciliation.json`, and (only when `include_logs=True`) `stdout.log`, `stderr.log`, and `console.log` bounded by `options.max_log_bytes` (default 50 MiB, raising `BundleError` if exceeded).
    - Sanitize archive run directory names (`runs/<safe_run_id>/...`, deduplicating collisions), build the combined `IdentityContext` via `IdentityContext.merge(...)` across all unredacted manifests plus runtime identity and `options.redact_literals`/`options.redact_patterns`, redact every collected member via `pubrun.bundle.redact`, serialize strict RFC 8259 JSON (`allow_nan=False` via `pubrun.writer._sanitize_json_value`), generate `bundle_manifest.json` (with `schema_version: "1.0"`, `bundle_type: "pubrun-bundle"`, `pubrun_version`, `created_at_utc`, `format`, `share_safe: True`, `share_safety_version`, `redacted: True`, `ro_crate`, `runs`, `files` with `path`, `sha256`, `size_bytes`, `media_type`), and when `options.ro_crate` is `True`, generate `ro-crate-metadata.json` via `build_rocrate_metadata(...)`.
    - Run `check_bundle_members_share_safe(members, identity=combined_identity, config=resolved_config)` BEFORE writing any output file. On any finding or validator exception, raise `BundleShareSafetyError(report)` with zero files written to disk.
    - Write the archive atomically via a unique temporary sibling file, `flush()`, `os.fsync()`, and `os.replace()` (with Windows `PermissionError` retry and `finally` temp-file cleanup):
      - For `"zip"`: sorted POSIX member names, `ZIP_DEFLATED`, permissions `0o644`, deterministic UTC timestamp (clamped `>= 1980-01-01`).
      - For `"tar.gz"`: sorted POSIX member names, `tarfile.open(..., mode="w:gz", format=tarfile.PAX_FORMAT)`, `mtime = int(created_at_utc)`, `mode = 0o644`, and scrubbed identity headers (`uid = 0`, `gid = 0`, `uname = ""`, `gname = ""`) plus `gzip.GzipFile(filename="", mtime=...)` so neither tar headers nor gzip headers leak local usernames, UIDs, or paths.
  - Implement `verify_bundle(archive_path: Path, *, max_uncompressed_bytes: int = 256 * 1024 * 1024, max_members: int = 10_000, identity: Optional[IdentityContext] = None, config: Optional[Dict[str, Any]] = None) -> BundleVerifyResult`:
    - Inspect `.zip` and `.tar.gz` archives purely in memory (zero extraction to disk): reject unsafe paths (`..`, leading `/`, Windows drive prefixes, backslashes), symlinks, hardlinks, device nodes, duplicate member names, member-count overflow, incremental decompression-bomb byte overflow, and non-empty tar `uname`/`gname` headers.
    - Parse `bundle_manifest.json` strictly (rejecting `NaN`/`Infinity`), check `bundle_type == "pubrun-bundle"` and `share_safe is True`, verify every declared member's byte size and SHA-256 digest and reject undeclared extra files (other than `bundle_manifest.json` and optional `ro-crate-metadata.json`).
    - When `ro-crate-metadata.json` is present, validate it with `validate_rocrate_graph(...)`.
    - Run `check_bundle_members_share_safe(...)` across all members and return `BundleVerifyResult`.
  - Update `src/pubrun/bundle/__init__.py` to export the new public classes, functions, and exceptions.
  - Depends on: E-01
  - Expected outcome: `export_bundle` produces deterministic, self-contained, share-safe `.zip` and `.tar.gz` bundles atomically and refuses unsafe bundles with zero disk side effects; `verify_bundle` detects tampering, traversal, tar-header leaks, RO-Crate errors, and share-safety violations.
  - Execution state: pending

### Task group 3: Behavioral tests for RO-Crate, export, and verification

- [ ] E-03 Create `tests/test_bundle_rocrate.py` covering observable RO-Crate 1.1 generation and validation behavior:
  - Test single-run and multi-run `build_rocrate_metadata` output against `validate_rocrate_graph` (`@context`, Metadata Descriptor, Root Data Entity, `hasPart`, `File` entities, `CreateAction` status mapping, `SoftwareApplication`, `SoftwareSourceCode`, sanitized input/output entities).
  - Verify optional `license_id` is omitted by default and emitted when supplied.
  - Verify `ro-crate-metadata.json` passes `check_json_document_share_safe(...)` with zero leaked paths, hostnames, usernames, or tokens.
  - Test negative graph validation cases: wrong `@context`, missing Metadata Descriptor, duplicate `@id`, dangling internal `@id` reference, and missing `File` entry for an expected bundled file.
  - Depends on: E-01
  - Expected outcome: All tests in `tests/test_bundle_rocrate.py` pass with exit `0`.
  - Execution state: pending

- [ ] E-04 Create `tests/test_bundle_export.py` and run targeted validation commands:
  - Test end-to-end single-run and multi-run export to both `.zip` and `.tar.gz` (with and without `ro_crate=True`, `include_logs=True`, and `include_events=False`), verifying `verify_bundle(...)` returns `valid=True`, `share_safe=True`, and `ro_crate_valid` matches.
  - Verify extracted `runs/<run_id>/manifest.json` validates against `schemas/manifest.schema.json` using `jsonschema`.
  - Verify `.tar.gz` archive headers carry `uid == 0`, `gid == 0`, `uname == ""`, `gname == ""` and gzip header embeds no original filename.
  - Verify parent `meta_ref` hydration: allowed parent `meta.json` hydrates sections cleanly without leaving `"is_hydrated"` in `manifest.json`; policy-blocked external `meta_ref` emits a warning, does not read the external file, and redacts `meta_ref`.
  - Verify allowlisting: `.pubrun.lock`, `phase.prof`, untracked `secret.txt`, and symlinks escaping `run_dir` are excluded/rejected; `max_log_bytes` rejects oversized logs cleanly.
  - Verify fail-closed gate: monkeypatch `pubrun.bundle.export.redact_manifest_for_bundle` to inject a leaked `/home/alice/secret` path or `ghp_...` token and assert `export_bundle` raises `BundleShareSafetyError` with zero raw leaked text in `str(exc)`, zero output file created, and zero leftover `.tmp` files.
  - Verify overwrite refusal (`FileExistsError` when `force=False`; succeeds when `force=True`).
  - Verify `verify_bundle` rejects tampered content (SHA-256 mismatch), undeclared extra member, zip-slip `../escape.txt`, tar symlink member, non-empty tar `uname`, invalid RO-Crate graph, and unredacted member bytes.
  - Run all commands in `## Required tests / validation`.
  - Depends on: E-02, E-03
  - Expected outcome: All bundle, RO-Crate, hydration, subpackage-integrity, and 3-platform `mypy` checks pass with exit `0`.
  - Execution state: pending

## Project conventions discovered (Step 0)

- `src/pubrun/report/utils.py::hydrate_manifest_with_report` sets `"is_hydrated": True` on inherited sections (`hardware`, `process`, `python`, `packages`, `environment`, `git`, `host`), whereas `schemas/manifest.schema.json` enforces `"additionalProperties": false` on those sections; the exporter must strip `"is_hydrated"` before writing bundled `manifest.json` and record inherited sections in `bundle_manifest.json`.
- `src/pubrun/writer.py::_atomic_json_write` establishes the repository's atomic write pattern: unique temp sibling file, `flush()`, `os.fsync()`, Windows `PermissionError` retry loop around `os.replace()`, and `finally` temp-file cleanup.
- `src/pubrun/tracker.py::Run.__init__` generates `run_id = uuid.uuid4().hex[:8]`, and `src/pubrun/status.py::RunInfo` checks `manifest.json`, `events.jsonl`, `stdout.log`, `stderr.log`, `console.log`, and `.pubrun.lock` in each run directory.
- `src/pubrun/report/methods.py::generate_report` generates Markdown or LaTeX computational methods summaries from a manifest dictionary without requiring network or extra dependencies.
- `pyproject.toml` targets Python `>=3.8` with stdlib-only core runtime dependencies (`tomli` on `<3.11`), and CI runs `pytest -p randomly` and 3-platform `mypy`.

## Findings

| ID | Concerns | Severity | Remediation Risk | Persona | Summary |
|---|---|---|---|---|---|
| `BND-03` | schema-compat; self-containment | Medium | Low (`new-module`) | HPC User | Hydrating parent `meta_ref` injects `"is_hydrated": True`, which violates `schemas/manifest.schema.json` (`additionalProperties: false`); stripping the transient marker into `bundle_manifest.json` preserves both self-containment and schema validity. |
| `BND-04` | privacy; archive-security | High | Low (`new-module`) | Security | Python `tarfile` defaults to embedding local `uid`, `gid`, `uname`, and `gname` in `TarInfo` headers and `gzip` embeds source filenames; scrubbing tar and gzip headers prevents silent metadata leaks. |

## Proposed changes (ordered, validatable)

1. `E-01` (`src/pubrun/bundle/rocrate.py`): Add stdlib-only RO-Crate 1.1 JSON-LD builder and structural graph validator operating strictly on redacted manifests and bundle file metadata.
2. `E-02` (`src/pubrun/bundle/export.py`, `src/pubrun/bundle/__init__.py`): Add self-contained run collector (with policy-checked `meta_ref` hydration and allowlisted members), fail-closed share-safety gate, atomic deterministic `.zip`/`.tar.gz` writer with scrubbed tar/gzip headers, and safe in-memory `verify_bundle` checker.
3. `E-03` (`tests/test_bundle_rocrate.py`): Add behavioral unit tests for RO-Crate 1.1 generation, share-safety, and negative graph validation.
4. `E-04` (`tests/test_bundle_export.py`): Add behavioral unit and integration tests for export, hydration, fail-closed refusal, tar-header scrubbing, archive verification, and security tamper cases, then run tests and 3-platform `mypy`.

## Deferred / out of scope (with reason)

- Wiring `pubrun bundle` into `src/pubrun/__main__.py`, updating user/technical documentation (`docs/cli.md`, `docs/architecture.md`, `docs/functional_spec.md`, `README.md`), and running whole-Set CLI and full-suite checks are delivered in Order 03.
  - Carrier: 9po32s
- Including raw external data files or large model checkpoints referenced in `manifest.data_files` or `manifest.artifacts` inside the provenance bundle is out of scope; provenance bundles carry metadata, cryptographic digests, and optional redacted run logs rather than bulk datasets.
  - Carrier-Declined: Backlog item `777g1f` specifies portable provenance bundles, not dataset archival.

## Scope check

- Over-scope: none. Every listed file directly implements or tests portable `.zip`/`.tar.gz` provenance bundle export, integrity/share-safety verification, and optional RO-Crate 1.1 metadata required by backlog item `777g1f`.
- Under-scope: none for Order 02. Share-safety and redaction primitives are delivered by `tni9ek`, and CLI integration and docs are delivered by `9po32s`.

## Required tests / validation

1. `python3 -m pytest tests/test_bundle_share_safety.py tests/test_bundle_redact.py tests/test_bundle_rocrate.py tests/test_bundle_export.py tests/test_hpc_hydration_e2e.py tests/test_report_subpackage_integrity.py -v`
2. `python3 -m pytest tests/test_bundle_rocrate.py tests/test_bundle_export.py -v -p randomly`
3. `python3 -m mypy src/pubrun && python3 -m mypy --platform win32 src/pubrun && python3 -m mypy --platform darwin src/pubrun`

## Spec / documentation sync

N/A for Order 02: user-facing and technical documentation (`docs/cli.md`, `docs/architecture.md`, `docs/functional_spec.md`, `README.md`) is updated in Order 03 (`9po32s`) alongside the `pubrun bundle` CLI subcommand.

## Open questions

None. Archive layout (`bundle_manifest.json`, optional root `ro-crate-metadata.json`, and `runs/<safe_run_id>/...`), RO-Crate 1.1 context (`https://w3id.org/ro/crate/1.1/context`), atomic write semantics, and policy-respecting `meta_ref` hydration align with verified repository conventions and RO-Crate 1.1 rules.

## Validation and cross-check (verify before reporting done)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'. Runtime-demonstration reachability rule: for each `V-*` item demanding the software be observed acting (such as a run, a dispatch, or a transition)—as distinct from items demanding a diff, a file's content, or a test result, which are reachable by construction—name the code path that produces the observation or the sibling `E-*` that creates it, else the demand is UNDER-SCOPE.

- [ ] V-01 validates E-01
  - Required evidence: Pasted output of a fresh-subprocess Python check (exercising `src/pubrun/bundle/rocrate.py::build_rocrate_metadata` and `validate_rocrate_graph` created in `E-01` plus `check_json_document_share_safe` from `tni9ek`) confirming a generated RO-Crate 1.1 JSON-LD document passes both `validate_rocrate_graph` and `check_json_document_share_safe`, plus Command 3 (3-platform `mypy`) exiting `0`.
  - Observed evidence:
  - Result: pending

- [ ] V-02 validates E-02
  - Required evidence: Pasted output of a fresh-subprocess Python check (exercising `src/pubrun/bundle/export.py::export_bundle` and `verify_bundle` created in `E-02`) exporting both a `.zip` and a `.tar.gz` bundle with `ro_crate=True`, confirming `verify_bundle` returns `valid=True` and `share_safe=True`, confirming `.tar.gz` `TarInfo` members have `uid == 0`, `gid == 0`, `uname == ""`, and `gname == ""`, and confirming an injected redaction leak raises `BundleShareSafetyError` with zero output file created, plus Command 3 (3-platform `mypy`) exiting `0`.
  - Observed evidence:
  - Result: pending

- [ ] V-03 validates E-03
  - Required evidence: Pasted output of `python3 -m pytest tests/test_bundle_rocrate.py -v` showing all RO-Crate unit tests passing with exit `0`.
  - Observed evidence:
  - Result: pending

- [ ] V-04 validates E-04
  - Required evidence: Pasted runner output of Commands 1, 2 (when `pytest-randomly` is installed; otherwise note absence and run without `-p randomly`), and 3 from `## Required tests / validation` showing all tests and 3-platform `mypy` exiting `0`.
  - Observed evidence:
  - Result: pending

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

Execution contract (applies once approved by a human):
1. **Open questions and approval:** This plan is a proposal and must not be executed until `tni9ek` is executed and explicit human approval is recorded (`aw ipd set approved e2nz8u --by-human`).
2. **Scope declaration:** `- Scope-Paths:` declares the expected files this plan creates or modifies (`src/pubrun/bundle/__init__.py`, `src/pubrun/bundle/rocrate.py`, `src/pubrun/bundle/export.py`, `tests/test_bundle_rocrate.py`, `tests/test_bundle_export.py`). Keep changes within this scope; justify any delta at finalization with `--scope-reason` or `--scope-ack`.
3. **Validation honesty (hard requirement):** Every `V-*` item must paste actual runner output from this workspace confirming exit `0` and the required behavior; never claim passing tests or type checks that were not actually run.
4. **Commits and push policy:** Commit only files changed for this plan using `aw commit e2nz8u -- <paths>` (never `git add -A`, bare `git add`, `git commit -a`, or raw `git commit`). Never push, tag, or publish.
5. **Lifecycle finalization:** Finalize this plan to `.aw/records/plans/executed/` only after every `E-*` item is `performed` and every `V-*` item is `pass`. When run under `aw oc run` or `aw agy run`, the runner owns `aw ipd finalize e2nz8u`; when executed manually outside a runner, run `aw ipd finalize e2nz8u`.
