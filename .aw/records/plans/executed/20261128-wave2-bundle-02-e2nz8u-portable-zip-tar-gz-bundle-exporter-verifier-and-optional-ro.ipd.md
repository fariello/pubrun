# IPD: Portable zip/tar.gz bundle exporter, verifier, and optional RO-Crate 1.1 metadata

- Date: 2026-11-28
- Kind: child
- Concern: Backlog item `777g1f` requires exporting self-contained `.zip` and `.tar.gz` provenance bundles gated by the generalized structural share-safety validator (`tni9ek`), with optional Research Object Crate (RO-Crate) JavaScript Object Notation for Linking Data (JSON-LD) metadata. No archive builder, atomic writer, tar-header identity scrubber, integrity verifier, or RO-Crate 1.1 graph generator exists in `src/pubrun/bundle/`.
- Scope: Add `src/pubrun/bundle/rocrate.py` (RO-Crate 1.1 JSON-LD builder and graph validator) and `src/pubrun/bundle/export.py` (self-contained run collector with policy-checked `meta_ref` hydration, fail-closed share-safety gate, atomic `.zip` and `.tar.gz` archive writer with scrubbed tar headers, and safe in-memory archive verifier), re-export public symbols from `src/pubrun/bundle/__init__.py`, and add behavioral tests in `tests/test_bundle_rocrate.py` and `tests/test_bundle_export.py`. Command-Line Interface (CLI) wiring and documentation sync are handled by `9po32s`.
- Scope-Paths: src/pubrun/bundle/__init__.py, src/pubrun/bundle/rocrate.py, src/pubrun/bundle/export.py, tests/test_bundle_rocrate.py, tests/test_bundle_export.py
- Item-Dependencies: executed:tni9ek
- Status: executed
- Readiness: go-pending-approval
- Review-Depth: complex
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

- 2026-11-29 executed (aw agy run model=Gemini-4-Neon-High): aw agy run self-finalize: e2nz8u verified (set wave2-bundle, attempt 1).
- 2026-11-28 approved (aw set): status set to approved
- 2026-11-28 /plan-review (Antigravity): APPROVE WITH REVISIONS APPLIED; PR-001, PR-002, PR-003, PR-004, PR-005, PR-006, PR-007
- 2026-11-28 to-review (aw set): Authored review-ready child plans for Set wave2-bundle from backlog item 777g1f
- 2026-11-28 draft (Antigravity): created.

## Goal

Assemble, fail-closed gate, atomically write, and independently verify self-contained `.zip` and `.tar.gz` provenance bundles with deterministic archive layout, scrubbed tar and gzip metadata headers, Secure Hash Algorithm 256 (SHA-256) member checksums, and optional RO-Crate 1.1 JSON-LD metadata using Python standard-library modules and existing internal `pubrun` helpers with zero new third-party dependencies.

### Bundle export and verification pipeline

```mermaid
flowchart TD
    RUNS["Selected run directories"] --> COLLECT["Collect allowlisted regular files + policy-checked meta_ref hydration (strip is_hydrated)"]
    COLLECT --> ID["Build combined IdentityContext from raw + hydrated manifests, runtime, and user patterns"]
    ID --> REDACT["Redact every member via per-type pubrun.bundle.redact helpers (tni9ek)"]
    REDACT --> MANIFEST["Build bundle_manifest.json (SHA-256 inventory; sanitized hydration metadata)"]
    MANIFEST --> ROC_OPT{"ro_crate enabled?"}
    ROC_OPT -->|"Yes"| ROC["Build ro-crate-metadata.json from redacted manifests + file inventory"]
    ROC_OPT -->|"No"| GATE["check_bundle_members_share_safe(...) (tni9ek)"]
    ROC --> GATE
    GATE --> SAFE{"Share-safety gate passed?"}
    SAFE -->|"No"| ABORT["Raise BundleShareSafetyError; write zero archive files"]
    SAFE -->|"Yes"| WRITE["Write deterministic zip (0o100644) or gzip(filename='')+tar(PAX, uid/gid=0, uname/gname='') via temporary file + fsync + os.replace"]
    WRITE --> VERIFY["verify_bundle(archive): in-memory zip/tar-slip, symlink, bomb, tar/gzip header, SHA-256, RO-Crate, and share-safety checks"]
```

## Detailed Implementation Checklist (TODO)

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: write for a modest executor that cannot hold much in its head. Each E-item is one step (one concern, about one file, executable in one focused pass) and its V-item names each unit it covers with its own check; a plan stays at about 5 E-items and 8 work Scope-Paths, else split it into more child plans (guidance, `IPD-Z603`). Accepted execution states: blocked, failed, pending, performed; terminal gate demands 'performed'.

### Task group 1: RO-Crate 1.1 JSON-LD generator and validator

- [x] E-01 Create `src/pubrun/bundle/rocrate.py` implementing RO-Crate 1.1 JSON-LD metadata generation and structural graph validation using Python standard-library modules only (adding zero new third-party dependencies):
  - **Imports and typing:** Use `from __future__ import annotations` and Python `>=3.8`-compatible standard-library typing. Access `pubrun.__version__` lazily inside `build_rocrate_metadata(...)` (never triggering `pubrun.core` or auto-start side effects at module import time).
  - **Metadata builder (`build_rocrate_metadata(bundle_manifest, redacted_manifests, file_entries, *, created_at_utc, bundle_name=None, license_id=None) -> Dict[str, Any]`):** Emit a conforming RO-Crate 1.1 document (`"@context": "https://w3id.org/ro/crate/1.1/context"`, `"@graph": [...]`):
    - **RO-Crate Metadata File Descriptor:** `@id: "ro-crate-metadata.json"`, `@type: "CreativeWork"`, `conformsTo: {"@id": "https://w3id.org/ro/crate/1.1"}`, `about: {"@id": "./"}`.
    - **Root Data Entity:** `@id: "./"`, `@type: "Dataset"`, `name` (default `"pubrun provenance bundle (<run_id>)"` for 1 run or `"pubrun provenance bundle (<N> runs)"` for multiple runs), `description`, `datePublished` (ISO-8601 Coordinated Universal Time (UTC) `YYYY-MM-DDTHH:MM:SSZ`), `hasPart` referencing every bundled `File` entity in `file_entries` (excluding `ro-crate-metadata.json`; callers include `bundle_manifest.json` plus every `runs/<safe_run_id>/...` file), `mentions` referencing every `#run-<safe_run_id>` `CreateAction`, and `license` only when `license_id` is explicitly passed and non-empty (emitting `{"@id": license_id}` when `license_id` starts with `http://` or `https://`, or the plain Software Package Data Exchange (SPDX) string `license_id` otherwise; never inventing a license).
    - **File Data Entities:** For every bundled member in `file_entries` (excluding `ro-crate-metadata.json`), emit `@id` (Portable Operating System Interface (POSIX) archive relative path), `@type: "File"`, `name`, `encodingFormat` (Multipurpose Internet Mail Extensions (MIME) type), `contentSize` (string byte size), and `sha256`.
    - **Contextual provenance entities** built strictly from the already-redacted manifests:
      - `#pubrun-software`: `@type: "SoftwareApplication"`, `name: "pubrun"`, `version: pubrun.__version__`, `url: "https://github.com/fariello/pubrun"`.
      - Per-run `#run-<safe_run_id>`: `@type: "CreateAction"`, `name`, `instrument` referencing `#pubrun-software` plus optional `#python-<safe_run_id>` and optional `#git-<safe_run_id>`, `startTime`/`endTime` formatted as ISO-8601 UTC only when `timing.started_at_utc`/`ended_at_utc` is a finite non-`bool` number convertible via `datetime.fromtimestamp(..., tz=timezone.utc)`, `actionStatus` mapped deterministically from `status.outcome` (`"completed"` -> `CompletedActionStatus`, `"failed"`/`"crashed"`/`"interrupted"` -> `FailedActionStatus`, `"running"` -> `ActiveActionStatus`, `"partial"`/`"unknown"`/`"ghost"`/other -> `PotentialActionStatus`, each prefixed with `https://schema.org/`), `object` referencing sanitized input and mixed entities, and `result` referencing that run's bundled files and sanitized output and mixed entities.
      - Per-run `#python-<safe_run_id>`: `@type: "SoftwareApplication"`, emitted when `python.version` is a non-empty string.
      - Per-run `#git-<safe_run_id>`: `@type: "SoftwareSourceCode"`, emitted when `git.commit` is a non-empty string or a sanitized plain `git.remote_url` is present, with `version` and `identifier` set to `git.commit` when present and `codeRepository` set only when `git.remote_url` has `representation == "plain"` and a non-empty string `value`.
      - Sanitized contextual input, output, and mixed entities (`#input-<safe_run_id>-<idx>`, `#output-<safe_run_id>-<idx>`, `#io-<safe_run_id>-<idx>`): each carrying `@type: "File"` (never added to Root Data Entity `hasPart`), derived from `data_files.{inputs,outputs,mixed}` and `artifacts` using a cross-platform safe basename (`PurePosixPath(path.replace("\\", "/")).name`) or sanitized `label`, `contentSize` (`str(size_bytes)` when `size_bytes` is a non-`bool` integer `>= 0`), and `sha256` (extracted from `rec["sha256"]`, `rec["digest"]["value"]` when `algorithm == "sha256"`, or `artifact["hash"]["value"]` when `algorithm == "sha256"`), with zero raw absolute host paths.
    - Guarantee unique `@id` entries across `@graph` and full referential integrity for every internal `{"@id": ...}` link.
  - **Graph validator (`validate_rocrate_graph(doc: Dict[str, Any], *, expected_files: Optional[Sequence[str]] = None) -> Tuple[bool, List[str]]`):** Verify `@context == "https://w3id.org/ro/crate/1.1/context"`, `@graph` is a non-empty list of dicts each carrying non-empty string `@id` and `@type`, Metadata Descriptor (`ro-crate-metadata.json` with `conformsTo` and `about: {"@id": "./"}`), Root Data Entity (`./` with `Dataset` type), unique `@id` values, resolution of every internal `{"@id": ...}` reference (treating `http://`, `https://`, and `urn:` URIs as external references), and (when `expected_files` is provided) complete `hasPart` and `File` coverage for every expected file.
  - Depends on: none
  - Expected outcome: `src/pubrun/bundle/rocrate.py` generates valid RO-Crate 1.1 JSON-LD graphs strictly from redacted inputs and deterministically detects structural or referential graph defects.
  - Execution state: performed

### Task group 2: Self-contained bundle exporter and archive verifier

- [x] E-02 Create `src/pubrun/bundle/export.py` and re-export the public bundle Application Programming Interface (API) from `src/pubrun/bundle/__init__.py`:
  - **Imports and typing:** Use `from __future__ import annotations` and Python `>=3.8`-compatible standard-library typing. Import `pubrun.bundle.redact`, `pubrun.bundle.share_safety`, and `pubrun.bundle.rocrate` directly (preserving the `pubrun.bundle.export.redact_manifest_for_bundle` monkeypatch seam for `E-04`), and import `pubrun.writer._sanitize_json_value`, `pubrun.report.utils.hydrate_manifest_with_report`, `pubrun.report.methods.generate_report`, and `pubrun.config.resolve_config` lazily inside functions so `import pubrun.bundle` incurs zero extra startup overhead or auto-start side effects.
  - **Exceptions and public dataclasses (aligned with `9po32s`):**
    - Exceptions: `BundleError`, `BundleShareSafetyError` (carrying `.report: ShareSafetyReport` without echoing any raw leaked value in `str(exc)`), and `BundleVerificationError`.
    - `BundleExportOptions`: `output_path: Optional[Path] = None`, `format: Optional[str] = None`, `ro_crate: bool = False`, `license_id: Optional[str] = None`, `bundle_name: Optional[str] = None`, `include_logs: bool = False`, `include_events: bool = True`, `max_log_bytes: int = 50 * 1024 * 1024`, `redact_literals: Tuple[str, ...] = ()`, `redact_patterns: Tuple[str, ...] = ()`, `force: bool = False`, `created_at_utc: Optional[float] = None`.
    - `BundleExportResult`: `output_path: Path`, `format: str`, `share_safe: bool`, `share_safety_version: int`, `ro_crate: bool`, `run_ids: Tuple[str, ...]`, `file_count: int`, `total_bytes: int`, `archive_bytes: int`, `files: Tuple[Dict[str, Any], ...]`, `warnings: Tuple[str, ...]`, and `to_dict() -> Dict[str, Any]`.
    - `BundleVerifyResult`: `archive_path: Path`, `format: Optional[str]`, `valid: bool`, `share_safe: bool`, `share_safety_version: int`, `ro_crate_present: bool`, `ro_crate_valid: Optional[bool]`, `file_count: int`, `run_ids: Tuple[str, ...]`, `errors: Tuple[str, ...]`, `share_safety_findings: Tuple[ShareSafetyFinding, ...]`, and `to_dict() -> Dict[str, Any]`.
  - **Format and naming helpers:**
    - `infer_bundle_format(output_path: Optional[Path], explicit_format: Optional[str]) -> str`: support `"zip"` and `"tar.gz"` (infer `"tar.gz"` from `.tar.gz`/`.tgz`, `"zip"` from `.zip`, default to `"zip"` when neither specifies, and raise `ValueError` on unsupported explicit format values).
    - `default_bundle_filename(run_ids: Sequence[str], fmt: str, *, created_at_utc: Optional[float] = None) -> str`: produce non-identifying names `pubrun-bundle-<safe_run_id>.<ext>` for one run or `pubrun-bundle-<N>runs-<YYYYMMDD-HHMMSSZ>.<ext>` for multiple runs.
  - **Exporter (`export_bundle(run_dirs: Sequence[Path], options: BundleExportOptions, *, config: Optional[Dict[str, Any]] = None) -> BundleExportResult`):**
    - Validate `run_dirs` is non-empty, each `run_dir` is an existing directory, `options.max_log_bytes >= 0`, `options.output_path` is resolved (defaulting to `Path(default_bundle_filename(...))` when `None`), and an existing destination raises `FileExistsError` unless `options.force` is `True`.
    - For each run directory, verify `manifest.json` via `os.lstat` and path containment (raising `BundleError` if missing, a symlink, non-regular, outside `run_dir`, invalid UTF-8, invalid JSON, or non-dict), hydrate parent `meta_ref` through `src/pubrun/report/utils.py::hydrate_manifest_with_report` (which enforces `[report]` allowlist policy via `pubrun.config.resolve_config()`), strip transient `"is_hydrated"` keys from hydrated sections so bundled `manifest.json` stays valid against `schemas/manifest.schema.json`, and retain both raw and hydrated unredacted manifests for `IdentityContext` extraction.
    - Collect ONLY allowlisted regular files inside `run_dir`: silently exclude non-allowlisted files (such as `.pubrun.lock`, `*.prof`, and arbitrary untracked files), and raise `BundleError` if any present allowlisted entry is a symlink, non-regular file (directory, FIFO, device), or resolves outside `run_dir`. Allowlisted files: `manifest.json`, optional `config.resolved.json`, optional `events.jsonl` (when `include_events=True`), optional `methods.md` and/or `methods.tex` (generating `methods.md` from the redacted manifest via `src/pubrun/report/methods.py::generate_report` if neither exists), optional `reconciliation.json`, and (only when `include_logs=True`) `stdout.log`, `stderr.log`, and `console.log` checked against `options.max_log_bytes` (default 50 mebibytes (MiB), `52,428,800` bytes) via `lstat` and bounded read (`max_log_bytes + 1`), raising `BundleError` if exceeded.
    - Sanitize archive run directory names (`runs/<safe_run_id>/...`, deduplicating collisions deterministically as `<safe_run_id>-2`, `<safe_run_id>-3`, ...).
    - Build the combined `IdentityContext` via `IdentityContext.merge(...)` across BOTH raw and hydrated unredacted manifests of every selected run, runtime identity, and `options.redact_literals`/`options.redact_patterns` (propagating `ValueError` / wrapping as `BundleError` on invalid patterns).
    - Redact every collected member using the exact per-type redactor from `tni9ek` (`pubrun.bundle.redact`): `manifest.json` -> `redact_manifest_for_bundle`; `config.resolved.json` -> `redact_config_for_bundle`; `reconciliation.json` -> `redact_json_document_for_bundle`; `events.jsonl` -> `redact_events_jsonl_for_bundle` (raising `BundleError` on malformed JSON/JSONL); `methods.md`, `methods.tex` (including generated `methods.md`), and logs -> `redact_text_for_bundle`. Serialize JSON documents as strict Request for Comments (RFC) 8259 JSON (`allow_nan=False` via lazy `pubrun.writer._sanitize_json_value`).
    - Build `bundle_manifest.json` with `schema_version: "1.0"`, `bundle_type: "pubrun-bundle"`, `pubrun_version`, `created_at_utc`, `format`, `share_safe: True`, `share_safety_version`, `redacted: True`, `ro_crate`, `runs` (recording only share-safe per-run metadata: `run_id`, `archive_dir`, `hydration_status`, `inherited_sections`, and scrubbed hydration warnings via `redact_text_for_bundle`, never raw `meta_ref`, `resolved_path`, or unredacted `identity_mismatches`), and `files` (covering every `runs/<safe_run_id>/...` member with `path`, `sha256`, `size_bytes`, `media_type`). When `options.ro_crate` is `True`, build `ro-crate-metadata.json` via `build_rocrate_metadata(...)` with `file_entries` covering `bundle_manifest.json` plus every entry in `bundle_manifest["files"]`.
    - Run `check_bundle_members_share_safe(members, identity=combined_identity, config=resolved_config)` across ALL archive members (including `bundle_manifest.json` and `ro-crate-metadata.json`) BEFORE creating any output file. On any finding or validator failure, raise `BundleShareSafetyError(report)` with zero files written to disk.
    - Write the archive atomically via a unique temporary sibling file, `flush()`, `os.fsync()`, and `os.replace()` (with Windows `PermissionError` retry and `finally` temporary-file cleanup):
      - For `"zip"`: sorted POSIX member names, `ZIP_DEFLATED`, `ZipInfo.create_system = 3`, `ZipInfo.external_attr = (0o100644 & 0xFFFF) << 16`, deterministic UTC timestamp clamped to `[1980-01-01, 2107-12-31]`.
      - For `"tar.gz"`: wrap the binary temporary file with `gzip.GzipFile(filename="", mode="wb", fileobj=raw_f, mtime=int(created_at_utc))` and open `tarfile.open(fileobj=gz_f, mode="w", format=tarfile.PAX_FORMAT)` (NOT `mode="w:gz"`, avoiding double gzipping and gzip FNAME leaks); write sorted POSIX member names with `type = tarfile.REGTYPE`, `mtime = int(created_at_utc)`, `mode = 0o644`, `pax_headers = {}`, and scrubbed identity headers (`uid = 0`, `gid = 0`, `uname = ""`, `gname = ""`; zero local User Identifiers (UIDs), Group Identifiers (GIDs), usernames, or paths).
  - **Verifier (`verify_bundle(archive_path: Path, *, max_uncompressed_bytes: int = 256 * 1024 * 1024, max_members: int = 10_000, identity: Optional[IdentityContext] = None, config: Optional[Dict[str, Any]] = None) -> BundleVerifyResult`):**
    - Return `BundleVerifyResult(valid=False, ...)` on all archive, format, integrity, RO-Crate, or share-safety failures (never crashing with uncaught archive exceptions and never extracting files to disk). Pass `identity` directly to `check_bundle_members_share_safe(...)` (defaulting to `None` so bundles verify portably across machines without false positives from the verifier's own username).
    - Inspect `.zip` and `.tar.gz` archives purely in memory: reject missing/non-regular/corrupt archives, unsafe paths (`..`, leading `/`, Windows drive prefixes, backslashes, NUL bytes), encrypted zip entries (`flag_bits & 0x1`), zip symlinks or special modes (`stat.S_ISLNK` / non-regular `external_attr`), tar symlinks/hardlinks/device nodes/non-regular types, duplicate member names, member-count overflow (`> max_members`), incremental chunk-read byte overflow (`> max_uncompressed_bytes`, never trusting declared archive headers alone), gzip embedded FNAME (`flags & 0x08`), and non-empty tar `uname`/`gname`, non-zero `uid`/`gid`, or PAX header identity overrides.
    - Parse `bundle_manifest.json` strictly (`parse_constant` rejecting `NaN`/`Infinity`), check `schema_version == "1.0"`, `bundle_type == "pubrun-bundle"`, and `share_safe is True`, verify every declared member in `files` exists with matching non-`bool` integer `size_bytes` and SHA-256 digest (rejecting duplicate or missing entries), reject undeclared extra members (other than `bundle_manifest.json` and optional `ro-crate-metadata.json`), and fail if `ro_crate is True` yet `ro-crate-metadata.json` is absent.
    - When `ro-crate-metadata.json` is present, parse strictly and validate with `validate_rocrate_graph(doc, expected_files=[m for m in members if m != "ro-crate-metadata.json"])`.
    - Run `check_bundle_members_share_safe(members, identity=identity, config=config)` across all members and return `BundleVerifyResult`.
  - Update `src/pubrun/bundle/__init__.py` to export the new public classes, functions, and exceptions via `__all__`.
  - Depends on: E-01
  - Expected outcome: `export_bundle` produces deterministic, self-contained, share-safe `.zip` and `.tar.gz` bundles atomically and refuses unsafe bundles with zero disk side effects; `verify_bundle` detects tampering, traversal, header leaks, RO-Crate errors, and share-safety violations in memory without crashing.
  - Execution state: performed

### Task group 3: Behavioral tests for RO-Crate, export, and verification

- [x] E-03 Create `tests/test_bundle_rocrate.py` covering observable RO-Crate 1.1 generation and validation behavior:
  - Test single-run and multi-run `build_rocrate_metadata` output against `validate_rocrate_graph` (`@context`, Metadata Descriptor, Root Data Entity, `hasPart` including `bundle_manifest.json`, `File` entities, all `status.outcome` -> `actionStatus` mappings, non-finite/`bool` timestamp safety, `SoftwareApplication`, `SoftwareSourceCode` linked from `CreateAction`, `data_files.{inputs,outputs,mixed}`, `artifacts[*].hash`, and cross-platform Windows/POSIX path basenames).
  - Verify optional `license_id` is omitted by default, emitted as `{"@id": url}` for URLs, and emitted as a plain SPDX string for bare SPDX IDs without creating dangling internal `@id` references.
  - Verify `ro-crate-metadata.json` passes `check_json_document_share_safe(...)` with zero leaked paths, hostnames, usernames, or tokens.
  - Test negative graph validation cases: wrong `@context`, missing Metadata Descriptor, duplicate `@id`, dangling internal `@id` reference, external URI tolerance (`conformsTo`), and missing `File` entry for an expected bundled file.
  - Depends on: E-01
  - Expected outcome: All tests in `tests/test_bundle_rocrate.py` pass with exit `0`.
  - Execution state: performed

- [x] E-04 Create `tests/test_bundle_export.py` and run targeted validation commands:
  - Test end-to-end single-run and multi-run export (including colliding `run_id` deduplication and optional `reconciliation.json`) to both `.zip` and `.tar.gz` (with and without `ro_crate=True`, `include_logs=True`, and `include_events=False`), verifying `verify_bundle(...)` returns `valid=True`, `share_safe=True`, and `ro_crate_valid` matches.
  - Verify extracted `runs/<safe_run_id>/manifest.json` validates against `schemas/manifest.schema.json` using `jsonschema`.
  - Verify `.tar.gz` archive headers carry `uid == 0`, `gid == 0`, `uname == ""`, `gname == ""` and gzip header has zero FNAME flag/filename, and `.zip` entries carry `0o100644` Unix file mode in `external_attr`.
  - Verify parent `meta_ref` hydration: allowed parent `meta.json` (including a distinct parent hostname) hydrates sections cleanly without leaving `"is_hydrated"` in `manifest.json` and scrubs both parent and child hostnames; policy-blocked external `meta_ref` (including under a `/home/alice/...` path) emits a warning, does not read the external file, redacts `meta_ref`, and keeps `bundle_manifest.json` share-safe without leaking raw paths.
  - Verify allowlisting: `.pubrun.lock`, `phase.prof`, and untracked `secret.txt` are excluded cleanly; an allowlisted file that is a symlink escaping `run_dir` raises `BundleError`; `max_log_bytes` rejects oversized logs cleanly.
  - Verify fail-closed gate: monkeypatch `pubrun.bundle.export.redact_manifest_for_bundle` to inject a leaked `/home/alice/secret` path or `ghp_...` token and assert `export_bundle` raises `BundleShareSafetyError` with zero raw leaked text in `str(exc)`, zero output file created, and zero leftover `.tmp` files.
  - Verify overwrite refusal (`FileExistsError` when `force=False`; succeeds when `force=True`), `infer_bundle_format` validation, and `default_bundle_filename` determinism.
  - Verify `verify_bundle` returns `BundleVerifyResult(valid=False, ...)` (never raising) for tampered content (SHA-256 mismatch), missing declared member, undeclared extra member, `ro_crate: true` with missing `ro-crate-metadata.json`, zip-slip `../escape.txt` and backslash/drive paths, zip symlink member, duplicate member names, decompression bomb exceeding `max_uncompressed_bytes`, member count exceeding `max_members`, tar symlink/hardlink member, non-empty tar `uname`/`gname`, non-zero tar `uid`/`gid`, gzip FNAME header, invalid RO-Crate graph, corrupt archive, and unredacted member bytes.
  - Run all commands in `## Required tests / validation`.
  - Depends on: E-02, E-03
  - Expected outcome: All bundle, RO-Crate, hydration, subpackage-integrity, and 3-platform `mypy` checks pass with exit `0`.
  - Execution state: performed

## Project conventions discovered (Step 0)

- `src/pubrun/report/utils.py::hydrate_manifest_with_report` enforces `[report]` allowlist policy via `pubrun.config.resolve_config()`, sets `"is_hydrated": True` on inherited sections (`hardware`, `process`, `python`, `packages`, `environment`, `git`, `host`), and embeds raw `meta_ref`/`resolved_path` strings in `warnings` (and raw hostnames in `identity_mismatches`). Because `schemas/manifest.schema.json` enforces `"additionalProperties": false` on those sections and `check_bundle_members_share_safe` rejects raw host paths, the exporter must strip `"is_hydrated"` before writing bundled `manifest.json`, scrub warnings before placing them in `bundle_manifest.json`, and extract `IdentityContext` needles from both raw and hydrated manifests.
- `src/pubrun/writer.py::_atomic_json_write` establishes the repository's atomic write pattern: unique temporary sibling file, `flush()`, `os.fsync()`, Windows `PermissionError` retry loop around `os.replace()`, and `finally` temporary-file cleanup. Because `src/pubrun/writer.py` imports `pubrun.config` (`tomli` on `<3.11`), importing `_sanitize_json_value` lazily inside `export.py` keeps `import pubrun.bundle` lightweight.
- `src/pubrun/tracker.py::Run.__init__` generates `run_id = uuid.uuid4().hex[:8]`, and `src/pubrun/status.py::RunInfo` checks `manifest.json`, `events.jsonl`, `stdout.log`, `stderr.log`, `console.log`, and `.pubrun.lock` in each run directory.
- `src/pubrun/report/methods.py::generate_report` generates Markdown or LaTeX computational methods summaries from a manifest dictionary without requiring network or extra dependencies.
- `schemas/manifest.schema.json` defines `status.outcome` as an 8-value enum (`running`, `completed`, `failed`, `interrupted`, `crashed`, `partial`, `unknown`, `ghost`), stores artifact digests under `#/$defs/artifact.properties.hash` (`{"algorithm", "value"}`), and stores data-file digests under `#/$defs/file_provenance_record` (`sha256` or `digest`).
- `pyproject.toml` targets Python `>=3.8` with zero new third-party dependencies (`tomli` on `<3.11`), sets `pythonpath = ["src"]` for `pytest` only, and CI runs `pytest -p randomly` and 3-platform `mypy`.

## Findings

| ID | Concerns | Severity | Remediation Risk | Persona | Summary |
|---|---|---|---|---|---|
| `BND-03` | schema-compat; self-containment | Medium | Low (`new-module`) | HPC User | Hydrating parent `meta_ref` injects `"is_hydrated": True`, which violates `schemas/manifest.schema.json` (`additionalProperties: false`), and embeds raw paths in `warnings`; stripping `"is_hydrated"` and recording scrubbed hydration metadata in `bundle_manifest.json` preserves both schema validity and share-safety. |
| `BND-04` | privacy; archive-security | High | Low (`new-module`) | Security | Python `tarfile` defaults to embedding local `uid`, `gid`, `uname`, and `gname` in `TarInfo` headers and `tarfile.open(..., mode="w:gz")` embeds source filenames in gzip headers; wrapping `gzip.GzipFile(filename="", mtime=...)` with `tarfile.open(fileobj=..., mode="w", format=PAX_FORMAT)` and scrubbed `TarInfo` fields prevents silent metadata leaks. |

## Proposed changes (ordered, validatable)

1. `E-01` (`src/pubrun/bundle/rocrate.py`): Add standard-library-only RO-Crate 1.1 JSON-LD builder and structural graph validator operating strictly on redacted manifests and bundle file metadata (covering `bundle_manifest.json`, `data_files.{inputs,outputs,mixed}`, `artifacts[*].hash`, URL vs SPDX `license_id`, and 8-outcome `actionStatus` mapping).
2. `E-02` (`src/pubrun/bundle/export.py`, `src/pubrun/bundle/__init__.py`): Add self-contained run collector (with policy-checked `meta_ref` hydration, `"is_hydrated"` stripping, allowlisted regular-file checks, and per-type `pubrun.bundle.redact` calls), fail-closed share-safety gate, atomic deterministic `.zip` (`0o100644`) and `.tar.gz` (`gzip.GzipFile(filename="")` + `tarfile.open(mode="w", PAX_FORMAT)` with scrubbed `uid`/`gid`/`uname`/`gname`) writer, safe in-memory `verify_bundle` checker, and aligned public dataclasses/exports.
3. `E-03` (`tests/test_bundle_rocrate.py`): Add behavioral unit tests for RO-Crate 1.1 generation, `license_id` URL/SPDX forms, share-safety, and negative graph validation.
4. `E-04` (`tests/test_bundle_export.py`): Add behavioral unit and integration tests for export, hydration, fail-closed refusal, tar/gzip header scrubbing, archive verification, and security tamper cases, then run tests and 3-platform `mypy`.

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

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'. Runtime-demonstration reachability rule: for each `V-*` item demanding the software be observed acting (such as a run, a dispatch, or a transition), as distinct from items demanding a diff, a file's content, or a test result, which are reachable by construction, name the code path that produces the observation or the sibling `E-*` that creates it, else the demand is UNDER-SCOPE.

- [x] V-01 validates E-01
  - Required evidence: Pasted output of a fresh-subprocess Python check run with `PYTHONPATH=src` and `PUBRUN_IMPORT_MODE=minimal` (with `PUBRUN_AUTO_START` and `PUBRUN_RUN_MODE_OVERRIDE` unset, exercising `src/pubrun/bundle/rocrate.py::build_rocrate_metadata` and `validate_rocrate_graph` created in `E-01` plus `check_json_document_share_safe` from `tni9ek`) confirming a generated RO-Crate 1.1 JSON-LD document (covering `bundle_manifest.json`, `data_files.mixed`, `artifacts[*].hash`, and both URL and bare SPDX `license_id`) passes both `validate_rocrate_graph` and `check_json_document_share_safe`, plus Command 3 (3-platform `mypy`) exiting `0`.
  - Observed evidence: Fresh-subprocess check (`env -u PUBRUN_AUTO_START -u PUBRUN_RUN_MODE_OVERRIDE PYTHONPATH=src PUBRUN_IMPORT_MODE=minimal python3 -c ...`) exited `0` with `pubrun.get_current_run() is None` and zero eager imports of `pubrun.writer`, `pubrun.config`, `pubrun.report.utils`, or `pubrun.report.methods`: `V-01 url: valid=True share_safe=True nodes=10` and `V-01 spdx: valid=True share_safe=True nodes=10`; Command 3 (`python3 -m mypy src/pubrun && python3 -m mypy --platform win32 src/pubrun && python3 -m mypy --platform darwin src/pubrun`) -> `Success: no issues found in 90 source files` x3 (exit `0`).
  - Result: pass

- [x] V-02 validates E-02
  - Required evidence: Pasted output of a fresh-subprocess Python check run with `PYTHONPATH=src` and `PUBRUN_IMPORT_MODE=minimal` (with `PUBRUN_AUTO_START` and `PUBRUN_RUN_MODE_OVERRIDE` unset, exercising `src/pubrun/bundle/export.py::export_bundle` and `verify_bundle` created in `E-02`) exporting both a `.zip` and a `.tar.gz` bundle with `ro_crate=True`, confirming `verify_bundle` returns `valid=True` and `share_safe=True`, confirming `.tar.gz` `TarInfo` members have `uid == 0`, `gid == 0`, `uname == ""`, `gname == ""` and zero gzip FNAME flag, and confirming an injected redaction leak raises `BundleShareSafetyError` with zero raw leaked text in `str(exc)` and zero output file created, plus Command 3 (3-platform `mypy`) exiting `0`.
  - Observed evidence: Fresh-subprocess check (`env -u PUBRUN_AUTO_START -u PUBRUN_RUN_MODE_OVERRIDE PYTHONPATH=src PUBRUN_IMPORT_MODE=minimal python3 -c ...`) exited `0` with `pubrun.get_current_run() is None` and zero eager imports of `pubrun.writer`, `pubrun.config`, `pubrun.report.utils`, or `pubrun.report.methods`: `V-02 zip: valid=True share_safe=True ro_crate_valid=True files=4`, `V-02 tar.gz: valid=True share_safe=True ro_crate_valid=True files=4` (confirmed `uid == 0`, `gid == 0`, `uname == ""`, `gname == ""`, and `(hdr[3] & 0x08) == 0`), `V-02 leak_refusal: refused=True findings=1 file_exists=False` (confirmed leaked token absent from `str(exc)`); Command 3 (`mypy` on `linux`, `win32`, `darwin`) -> `Success: no issues found in 90 source files` x3 (exit `0`).
  - Result: pass

- [x] V-03 validates E-03
  - Required evidence: Pasted output of `python3 -m pytest tests/test_bundle_rocrate.py -v` showing all RO-Crate unit tests passing with exit `0`.
  - Observed evidence: `python3 -m pytest tests/test_bundle_rocrate.py -v` -> `collected 21 items ... 21 passed in 0.28s` (exit `0`).
  - Result: pass

- [x] V-04 validates E-04
  - Required evidence: Pasted runner output of Commands 1, 2 (when `pytest-randomly` is installed; otherwise note absence and run without `-p randomly`), and 3 from `## Required tests / validation` showing all tests and 3-platform `mypy` exiting `0`.
  - Observed evidence: Command 1 (`python3 -m pytest tests/test_bundle_share_safety.py tests/test_bundle_redact.py tests/test_bundle_rocrate.py tests/test_bundle_export.py tests/test_hpc_hydration_e2e.py tests/test_report_subpackage_integrity.py -v`) -> `collected 150 items ... 150 passed in 10.36s` (exit `0`, 0 warnings); Command 2 (`python3 -m pytest tests/test_bundle_rocrate.py tests/test_bundle_export.py -v -p randomly`) -> `Using --randomly-seed=4083384513 ... collected 35 items ... 35 passed in 2.27s` (exit `0`, 0 warnings); Command 3 (`python3 -m mypy src/pubrun && python3 -m mypy --platform win32 src/pubrun && python3 -m mypy --platform darwin src/pubrun`) -> `Success: no issues found in 90 source files` x3 (exit `0`); coverage check (`pytest tests/test_bundle_rocrate.py tests/test_bundle_export.py --cov=pubrun.bundle`) -> `__init__.py` 100%, `rocrate.py` 84%, `export.py` 83%; `python3 scripts/sanitize_paths.py --check --all` exited `0`.
  - Result: pass

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

Execution contract (applies once approved by a human):
1. **Open questions and approval:** This plan is a proposal and must not be executed until `tni9ek` is executed and explicit human approval is recorded (`aw ipd set approved e2nz8u --by-human`).
2. **Scope declaration:** `- Scope-Paths:` declares the expected files this plan creates or modifies (`src/pubrun/bundle/__init__.py`, `src/pubrun/bundle/rocrate.py`, `src/pubrun/bundle/export.py`, `tests/test_bundle_rocrate.py`, `tests/test_bundle_export.py`). Keep changes within this scope; justify any delta at finalization with `--scope-reason` or `--scope-ack`.
3. **Validation honesty (hard requirement):** Every `V-*` item must paste actual runner output from this workspace confirming exit `0` and the required behavior; never claim passing tests or type checks that were not actually run.
4. **Commits and push policy:** Commit only files changed for this plan using `aw commit e2nz8u -- <paths>` (never `git add -A`, bare `git add`, `git commit -a`, or raw `git commit`). Never push, tag, or publish.
5. **Lifecycle finalization:** Finalize this plan to `.aw/records/plans/executed/` only after every `E-*` item is `performed` and every `V-*` item is `pass`. When run under `aw oc run` or `aw agy run`, the runner owns `aw ipd finalize e2nz8u`; when executed manually outside a runner, run `aw ipd finalize e2nz8u`.
