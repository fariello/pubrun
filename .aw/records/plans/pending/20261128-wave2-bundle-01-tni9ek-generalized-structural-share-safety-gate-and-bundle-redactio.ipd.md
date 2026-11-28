# IPD: Generalized structural share-safety gate and bundle redaction engine

- Date: 2026-11-28
- Kind: child
- Concern: Backlog item `777g1f` requires exporting portable provenance bundles with a fail-closed share-safety redaction gate modeled on `src/pubrun/_bench/share_safety.py` while reusing `src/pubrun/capture/redaction.py`. Today, `src/pubrun/_bench/share_safety.py` validates only benchmark result JavaScript Object Notation (JSON) dictionaries and must remain standalone-importable for Continuous Integration (CI) benchmark intake via `benchmarks/share_safety.py`. No generalized validator or schema-preserving redaction engine exists for full `pubrun` run artifacts (`manifest.json`, `config.resolved.json`, `events.jsonl`, `methods.md` or `methods.tex`, and optional console logs).
- Scope: Create the `src/pubrun/bundle/` subpackage with two standard-library-only (stdlib-only) core modules: `src/pubrun/bundle/share_safety.py` (generalized fail-closed structural, identity, and token share-safety gate across run manifests, JSON documents, JSON Lines (JSONL) event streams, and text files) and `src/pubrun/bundle/redact.py` (schema-preserving redaction engine reusing `src/pubrun/capture/redaction.py`), exported from `src/pubrun/bundle/__init__.py` and verified by behavioral unit tests in `tests/test_bundle_share_safety.py` and `tests/test_bundle_redact.py`. Does not modify `src/pubrun/_bench/share_safety.py` or wire archive writing or Command-Line Interface (CLI) flags (covered by `e2nz8u` and `9po32s`).
- Scope-Paths: src/pubrun/bundle/__init__.py, src/pubrun/bundle/share_safety.py, src/pubrun/bundle/redact.py, tests/test_bundle_share_safety.py, tests/test_bundle_redact.py
- Item-Dependencies: none
- Status: to-review
- Short-Description: Add stdlib structural share-safety validator and schema-valid run artifact redaction engine under src/pubrun/bundle/
- Work-Kind: feature
- Priority: high
- From-Backlog: 777g1f
- Set: wave2-bundle
- Order: 1
- Highest E allocated: 04
- Author: Antigravity
- Id: tni9ek

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md` (`.agents/workflows/technical-writing/technical-writing.md` in a legacy-layout install), including requirement 12 (diagrams).

## Workflow history

- 2026-11-28 to-review (aw set): Authored review-ready child plans for Set wave2-bundle from backlog item 777g1f
- 2026-11-28 draft (Antigravity): created.

## Goal

Build a fail-closed structural share-safety gate and a schema-preserving run-artifact redaction engine under `src/pubrun/bundle/` so that every file included in a `pubrun` provenance bundle is scrubbed of home paths, usernames, hostnames, secrets, and tokens while keeping `manifest.json` valid against `schemas/manifest.schema.json`.

### Redaction and share-safety architecture

```mermaid
flowchart TD
    RAW["Unredacted run artifacts (manifest, config, events, methods, logs)"] --> ID["IdentityContext.from_manifest_and_runtime(...)"]
    RAW --> REDACT["pubrun.bundle.redact (reuses pubrun.capture.redaction)"]
    ID --> REDACT
    REDACT --> OUT["Redacted member bytes (schema-valid manifest.json, strict JSONL, text)"]
    OUT --> GATE["pubrun.bundle.share_safety.check_bundle_members_share_safe(...)"]
    ID --> GATE
    GATE --> DEC{"All structural, home-path, identity, token, and parse checks pass?"}
    DEC -->|"Yes"| SAFE["ShareSafetyReport(safe=True, findings=())"]
    DEC -->|"No (or validator exception)"| FAIL["ShareSafetyReport(safe=False, findings=(...)) with zero raw values echoed"]
```

## Detailed Implementation Checklist (TODO)

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: write for a modest executor that cannot hold much in its head. Each E-item is one step (one concern, about one file, executable in one focused pass) and its V-item names each unit it covers with its own check; a plan stays at about 5 E-items and 8 work Scope-Paths, else split it into more child plans (guidance, `IPD-Z603`). Accepted execution states: blocked, failed, pending, performed; terminal gate demands 'performed'.

### Task group 1: Generalized structural share-safety validator

- [ ] E-01 Create `src/pubrun/bundle/__init__.py` and `src/pubrun/bundle/share_safety.py` implementing the fail-closed structural share-safety validator modeled on `src/pubrun/_bench/share_safety.py`:
  - Use `from __future__ import annotations`, Python `>=3.8`-compatible stdlib typing, and zero third-party imports (importing only stdlib modules and `src/pubrun/capture/redaction.py`). Keep `src/pubrun/bundle/__init__.py` free of `pubrun.core` or auto-start side effects so `tests/test_report_subpackage_integrity.py` stays green.
  - Define constants `BUNDLE_SHARE_SAFETY_VERSION = 1`, `REDACTED = "<redacted>"`, and `_REDACTION_MARKERS = frozenset({"<redacted>", "[REDACTED]"})`.
  - Define immutable dataclasses:
    - `IdentityContext(home_dirs, usernames, hostnames, extra_literals, extra_patterns)` with two classmethods:
      - `from_manifest_and_runtime(manifest, *, include_runtime=True, extra_literals=(), extra_patterns=())`: extracts observed needles from `manifest` before redaction (`host.hostname` and its short label before the first dot when length `>= 3` and lowercase is not `"localhost"` or `"local"`; plain `process.user.username`; Portable Operating System Interface (POSIX) `/home/<user>` or `/Users/<user>` and Windows `<drive>:\Users\<user>` home prefixes from `capture.run_dir`, `invocation.working_directory.path`, and `environment.variables` keys `HOME`, `USERPROFILE`, `USER`, `LOGNAME`, `USERNAME`, `HOSTNAME`, `HOST`). When `include_runtime=True`, appends best-effort live machine needles (`os.path.expanduser("~")`, `getpass.getuser()`, `platform.node()`, `socket.gethostname()`, `socket.getfqdn()`, plus short labels length `>= 3` excluding `"localhost"` and `"local"`). Compiles `extra_patterns` via `re.compile(...)` (raising `ValueError` on invalid regex) and sorts literal/path needles longest-first with deduplication.
      - `merge(contexts: Sequence[IdentityContext]) -> IdentityContext`: merges multiple `IdentityContext` instances (used by multi-run bundling in `e2nz8u`), deduplicating all tuples and sorting path/literal needles longest-first.
    - `ShareSafetyFinding(member: str, location: str, rule_id: str, message: str)` and `ShareSafetyReport(safe: bool, version: int, findings: Tuple[ShareSafetyFinding, ...])` with `to_dict() -> Dict[str, Any]`. Enforce the hard invariant that neither `message` nor `location` ever echoes a raw leaked secret, username, hostname, or path value.
  - Implement `check_manifest_share_safe(manifest, *, member="manifest.json", identity=None, config=None) -> ShareSafetyReport` enforcing five structural rule groups:
    1. **Required-redacted manifest fields** (when present and non-null): `host.hostname == "<redacted>"`; `process.user.username` must be a dict with `representation` in `("redacted", "suppressed", "unavailable")` (rejecting `"plain"` and `"hashed"`); `process.user.uid` and `process.user.gid` must be `None`; `python.executable`, `python.prefix`, `python.base_prefix`, `python.virtual_env` must equal `"<redacted>"`; every non-null element of `python.sys_path` must equal `"<redacted>"`; `capture.output_base_dir` and `capture.run_dir` must equal `"<redacted>"`; `invocation.working_directory.path` and `invocation.working_directory.real_path` must equal `"<redacted>"`; `git.repo_root` must equal `"<redacted>"`; `meta_ref` must equal `"<redacted>"`; every `path` and `mount_point` inside `filesystem` subsection dicts must equal `"<redacted>"`; `config.resolved_config_path` must equal `"<redacted>"` or `"config.resolved.json"`; `config.sources_path` and `config.source_files[*].path` must equal `"<redacted>"`; `packages.records[*].location` must equal `"<redacted>"`; `console.{stdout,stderr,combined}.path` must equal `"<redacted>"` or a safe bare filename (`"stdout.log"`, `"stderr.log"`, `"console.log"`); `scheduler.job_id` and `scheduler.array_job_id` must equal `"<redacted>"`.
    2. **Sensitive and identifying environment variables**: every entry in `environment.variables` whose `name` matches `pubrun.capture.redaction.is_secret_key(name, config)` or the identifying environment variable set (`USER`, `LOGNAME`, `USERNAME`, `HOME`, `USERPROFILE`, `HOMEPATH`, `HOMEDRIVE`, `HOSTNAME`, `HOST`, `COMPUTERNAME`, `SLURM_NODELIST`, `SLURMD_NODENAME`, `SLURM_SUBMIT_DIR`, `SLURM_SUBMIT_HOST`, `SLURM_JOB_USER`, `SSH_CONNECTION`, `SSH_CLIENT`, `SSH_TTY`, `PWD`, `OLDPWD`, `TMPDIR`, `TEMP`, `TMP`, `XDG_CONFIG_HOME`, `XDG_DATA_HOME`, `XDG_STATE_HOME`, `XDG_CACHE_HOME`, `XDG_RUNTIME_DIR`, `VIRTUAL_ENV`, `CONDA_PREFIX`, `PYTHONPATH`, `PATH`) must NOT have `representation == "plain"`.
    3. **Git remote Uniform Resource Identifier (URI) safety**: if `git.remote_url` has `representation == "plain"`, reject embedded URI credentials (`scheme://user:pass@`, `scheme://token@`), local file paths (`file://`, `/`, or Windows drive paths), and any matched home-path, token, or `IdentityContext` needle.
    4. **Home and user-profile path scan**: scan all serialized strings for POSIX `(?:/home|/Users)/[A-Za-z0-9._-]+` and Windows `[A-Za-z]:(?:\\+|/)[Uu]sers(?:\\+|/)[^/\\"\s]+` (tolerating JSON-escaped backslashes, matching `src/pubrun/_bench/share_safety.py::_HOME_PATH_RE`).
    5. **Token, credential, and identity scan**: reuse `pubrun.capture.redaction` patterns (`_DIAG_URI_USERPASS_RE`, `_DIAG_URI_TOKEN_RE`, `_BEARER_TOKEN_RE`, `_PREFIXED_KEY_VALUE_RE`, `_OPENAI_KEY_RE`, `_get_secret_pattern(config)`) plus high-confidence token detectors (GitHub `gh[pousr]_[A-Za-z0-9]{20,}`, `github_pat_[A-Za-z0-9_]{20,}`, GitLab `glpat-[A-Za-z0-9_-]{20,}`, Amazon Web Services (AWS) `A(?:KIA|SIA)[0-9A-Z]{16}`, Hugging Face `hf_[A-Za-z0-9]{20,}`, Slack `xox[baprs]-[A-Za-z0-9-]{10,}`, Privacy-Enhanced Mail (PEM) private key headers `-----BEGIN [A-Z0-9 ]*PRIVATE KEY-----`, JSON Web Tokens (JWT) `eyJ[A-Za-z0-9_-]{10,}\.eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}`), check unredacted secret-named JSON keys against `is_secret_key`, and scan strings for `IdentityContext` path needles (literal match) and bare username/hostname needles (identifier-boundary regex `(?<![A-Za-z0-9_])...(?![A-Za-z0-9_])`, skipping fixed non-identifying contract marker keys such as `schema_version`, `manifest_type`, `bundle_type`, `capture_state.status`, `os_name`, `architecture`, `implementation`, `fstype`, `environment_kind`, `library_version`, `library_commit`, `git.commit`, and `@context`).
  - Implement `check_json_document_share_safe(...)`, `check_text_share_safe(...)`, and `check_bundle_members_share_safe(members: Mapping[str, bytes], *, identity=None, config=None) -> ShareSafetyReport` that routes each member by suffix/name (`*/manifest.json`, `*.json`, `*.jsonl`, `*.md`, `*.tex`, `*.log`, `*.txt`), rejects unknown or binary extensions, rejects invalid UTF-8 and malformed JSON/JSONL, and catches any unexpected exception to return `safe=False` with a safe `validator_error` finding (strictly fail-closed).
  - Depends on: none
  - Expected outcome: `src/pubrun/bundle/share_safety.py` enforces all structural, home-path, identity, token, and parse checks fail-closed without echoing raw values or modifying `src/pubrun/_bench/share_safety.py`.
  - Execution state: pending

### Task group 2: Schema-preserving bundle redaction engine

- [ ] E-02 Create `src/pubrun/bundle/redact.py` reusing `src/pubrun/capture/redaction.py` and re-export core symbols from `src/pubrun/bundle/__init__.py`:
  - Implement marker-safe substring scrubbing (modeled on `src/pubrun/_bench/harness.py::_scrub_segment` and `_scrub_string`) that splits around `"<redacted>"` and `"[REDACTED]"` so short usernames or hostnames never corrupt existing redaction markers, applies path/literal needles longest-first, and applies bare username/hostname needles only at identifier boundaries (`(?<![A-Za-z0-9_])...(?![A-Za-z0-9_])`) while preserving fixed contract marker keys.
  - Implement `redact_manifest_for_bundle(manifest, *, identity, config=None) -> Tuple[Dict[str, Any], Dict[str, int]]`:
    - Operate on `copy.deepcopy(manifest)` without mutating caller data, returning `(redacted_manifest, counts_by_category)`.
    - Apply schema-valid redactions matching every structural rule in `E-01` so the resulting dictionary remains valid against `schemas/manifest.schema.json`:
      - Set `host.hostname`, `capture.output_base_dir`, `capture.run_dir`, `invocation.working_directory.{path,real_path}`, `python.{executable,prefix,base_prefix,virtual_env}`, `python.sys_path[*]`, `git.repo_root`, `meta_ref`, `filesystem.*.{path,mount_point}`, `config.{resolved_config_path,sources_path}`, `config.source_files[*].path`, `packages.records[*].location`, and `scheduler.{job_id,array_job_id}` to `"<redacted>"` when present and non-null.
      - Set `process.user.username` to `{"representation": "redacted"}` when present and set `process.user.uid` and `process.user.gid` to `None`.
      - Redact `environment.variables[*]` entries matching `is_secret_key(name, config)` or the identifying environment variable set to `{"representation": "redacted"}`; scrub remaining `"plain"` entries with `capture/redaction.py::_redact_value_string_heuristics`, token regexes, home-path scrubber, and `IdentityContext`.
      - Sanitize `git.remote_url`: when `representation == "plain"`, run `_redact_value_string_heuristics`; if the result is a local path (`file://`, leading `/`, or Windows drive path) or still contains home paths, credentials, tokens, or `IdentityContext` needles, replace the `redacted_value` object with `{"representation": "redacted"}`.
      - Sanitize path-bearing provenance entries (`invocation.script.{path,real_path}`, `invocation.inputs[*]`, `data_files.{inputs,outputs,mixed}[*]`, `artifacts[*]`, `subprocesses[*]`, `console.{stdout,stderr,combined}.path`) by replacing home prefixes and `IdentityContext` paths while preserving basenames, sizes, and cryptographic hashes, and pass `invocation.argv`, `subprocesses[*].argv`, `invocation.command_line`, `invocation.rerun_command`, `invocation.inline_code`, `errors.records[*]`, `signals.exit_exception`, `pubrun_imports`, and `extensions` through `pubrun.capture.redaction.redact_argv`, `_redact_any`, and `_redact_diagnostic_message` followed by token, home-path, and `IdentityContext` scrubbing.
  - Implement `redact_config_for_bundle(config_doc, *, identity, config=None) -> Dict[str, Any]` (redacting `core.output_dir`, `core.meta_ref`, `report.meta_ref_allowed_dirs`, `registry.state_dir`, sensitive keys via `_redact_any`, home paths, tokens, and identity needles).
  - Implement `redact_events_jsonl_for_bundle(raw_jsonl, *, identity, config=None) -> str` (parsing each non-empty line with `json.loads`, raising `ValueError` on malformed JSON so callers fail closed, redacting via `_redact_any` plus home-path/token/identity scrubbing, and serializing strict RFC 8259 JSONL with `allow_nan=False` via `pubrun.writer._sanitize_json_value`).
  - Implement `redact_text_for_bundle(raw_text, *, identity, config=None) -> str` (redacting Markdown, LaTeX, and console logs line-by-line via `_redact_diagnostic_message`, token regexes, home-path regexes, and `IdentityContext` needles).
  - Re-export the public share-safety and redaction symbols in `src/pubrun/bundle/__init__.py` via `__all__`.
  - Depends on: E-01
  - Expected outcome: Redacting realistic run artifacts produces schema-valid `manifest.json`, strict JSONL, and clean text that pass `check_bundle_members_share_safe(...)` while preserving non-identifying scientific provenance.
  - Execution state: pending

### Task group 3: Behavioral unit tests and verification

- [ ] E-03 Create `tests/test_bundle_share_safety.py` testing observable validator behavior and fail-closed invariants:
  - Test each required-redacted manifest field individually (unredacted `host.hostname`, plain and hashed `process.user.username`, non-null `uid`/`gid`, `python.*`, `capture.*`, `invocation.working_directory.*`, `git.repo_root`, `filesystem.*`, `config.*`, `packages.records[*].location`, `scheduler.job_id`/`array_job_id`, secret and identifying `environment.variables`, and credential-bearing or local `git.remote_url`).
  - Test POSIX and Windows home-path detection (`/home/alice/...`, `/Users/bob/...`, `C:\Users\alice\...`, JSON-escaped `C:\\Users\\alice\\...`, `C:/Users/bob/...`).
  - Test token detection across Bearer tokens, `sk-...`, `ghp_...`, `github_pat_...`, `glpat-...`, `AKIA...`, `hf_...`, `xoxb-...`, PEM private key headers, JWTs, embedded URI credentials, and unredacted sensitive JSON keys.
  - Test `IdentityContext` detection (username, Fully Qualified Domain Name (FQDN), short hostname, `extra_literals`, `extra_patterns`) across `manifest.json`, `events.jsonl`, `config.resolved.json`, and text logs, plus non-false-positive coverage for short usernames (e.g., `"ed"`, `"pub"`, `"run"`) against fixed contract markers and redaction markers.
  - Assert that `ShareSafetyFinding.message`, `ShareSafetyFinding.location`, and `ShareSafetyReport.to_dict()` never contain any raw leaked secret, username, hostname, or path string.
  - Test fail-closed behavior on invalid UTF-8 bytes, malformed JSON, malformed JSONL, disallowed binary member extensions (e.g., `profile.prof`), and an injected internal exception during validation.
  - Depends on: E-01
  - Expected outcome: All tests in `tests/test_bundle_share_safety.py` pass with exit `0` and prove fail-closed leak rejection without raw-value echoing.
  - Execution state: pending

- [ ] E-04 Create `tests/test_bundle_redact.py` and run targeted validation commands:
  - Test `redact_manifest_for_bundle` on a richly populated unredacted manifest (covering every schema section including `host`, `process`, `python`, `packages`, `environment`, `git`, `hardware`, `resources`, `console`, `subprocesses`, `artifacts`, `data_files`, `filesystem`, `scheduler`, `config`, `errors`, `signals`, `pubrun_imports`, `extensions`), asserting:
    1. Input manifest is not mutated.
    2. Output passes `check_manifest_share_safe(...)` with `safe is True`.
    3. Output validates against `schemas/manifest.schema.json` with `jsonschema.validate(...)`.
    4. Scientific provenance fields (Central Processing Unit (CPU) and Graphics Processing Unit (GPU) models, Operating System (OS) name, Python version, package names/versions, git commit/branch/dirty, timing, resource peaks, file basenames/sizes/sha256 digests, status/exit code) remain intact.
  - Test `redact_config_for_bundle`, `redact_events_jsonl_for_bundle` (including strict `NaN`/`Inf` sanitization and `ValueError` on malformed JSONL), and `redact_text_for_bundle` (console logs and Markdown/LaTeX methods text containing paths, hostnames, usernames, and tokens), asserting all outputs pass `check_bundle_members_share_safe(...)`.
  - Test `extra_literals` and `extra_patterns` scrubbing and verify `tests/test_report_subpackage_integrity.py`, `benchmarks/test_share_safety.py`, and 3-platform `mypy` pass.
  - Depends on: E-02, E-03
  - Expected outcome: All new and regression tests and 3-platform `mypy` pass with exit `0`.
  - Execution state: pending

## Project conventions discovered (Step 0)

- `src/pubrun/_bench/share_safety.py` defines `SHARE_SAFETY_VERSION = 1`, `REDACTED = "<redacted>"`, `_HOME_PATH_RE`, `check_share_safe`, and `check_share_safe_text`, and is loaded standalone by path from `benchmarks/share_safety.py` without importing `pubrun`. It must stay untouched and standalone.
- `src/pubrun/_bench/harness.py::_scrub_segment` and `_scrub_string` demonstrate marker-safe substring scrubbing (splitting around `<redacted>` and applying identifier boundaries to bare usernames/hostnames while skipping fixed schema keys).
- `src/pubrun/capture/redaction.py` provides `is_secret_key`, `redact_argv`, `_redact_any`, `_redact_value_string_heuristics`, `_redact_diagnostic_message`, `_get_secret_pattern`, `_DIAG_URI_USERPASS_RE`, `_DIAG_URI_TOKEN_RE`, `_BEARER_TOKEN_RE`, `_PREFIXED_KEY_VALUE_RE`, and `_OPENAI_KEY_RE`.
- `schemas/manifest.schema.json` enforces `"additionalProperties": false` on core manifest sections and types `process.user.username`, `git.remote_url`, and `environment.variables[*].value` as `#/$defs/redacted_value` objects (`{"representation": "redacted"}`) while typing `process.user.uid` and `process.user.gid` as `["integer", "null"]`.
- `src/pubrun/writer.py::_sanitize_json_value` sanitizes non-finite floats (`NaN`, `Inf`, `-Inf`) to `None` for strict RFC 8259 JSON serialization (`allow_nan=False`).
- `tests/test_report_subpackage_integrity.py::test_no_mode_module_shadows_a_pubrun_subpackage` dynamically imports every subpackage under `src/pubrun/` across all six import modes; `src/pubrun/bundle/` must import cleanly with stdlib-only dependencies and zero auto-start side effects.
- `pyproject.toml` targets Python `>=3.8` and CI runs `pytest -p randomly` and 3-platform `mypy` (`linux`, `win32`, `darwin`).

## Findings

| ID | Concerns | Severity | Remediation Risk | Persona | Summary |
|---|---|---|---|---|---|
| `BND-01` | privacy; security | High | Low (`new-subpackage`) | Researcher / Security | `src/pubrun/_bench/share_safety.py` covers only benchmark JSON fields and cannot validate full run manifests, configs, event streams, or logs; a generalized fail-closed validator is required. |
| `BND-02` | schema-compat; privacy | Medium | Low (`new-subpackage`) | Maintainer | Naive string replacement of `process.user.username` or `environment.variables[*].value` with `"<redacted>"` violates `schemas/manifest.schema.json` (`redacted_value` object schema); bundle redaction must emit schema-valid redaction objects. |

## Proposed changes (ordered, validatable)

1. `E-01` (`src/pubrun/bundle/__init__.py`, `src/pubrun/bundle/share_safety.py`): Add `IdentityContext`, `ShareSafetyFinding`, `ShareSafetyReport`, and fail-closed structural, home-path, identity, and token validators across manifests, JSON documents, JSONL streams, and text members.
2. `E-02` (`src/pubrun/bundle/redact.py`, `src/pubrun/bundle/__init__.py`): Add schema-preserving run-artifact redaction functions reusing `src/pubrun/capture/redaction.py` and export the public symbols from `src/pubrun/bundle/__init__.py`.
3. `E-03` (`tests/test_bundle_share_safety.py`): Add behavioral unit tests for every structural rule, home-path pattern, token pattern, `IdentityContext` rule, non-echo invariant, and fail-closed error path.
4. `E-04` (`tests/test_bundle_redact.py`): Add behavioral unit tests for schema-valid manifest redaction, config/events/text redaction, provenance preservation, and run regression and 3-platform `mypy` checks.

## Deferred / out of scope (with reason)

- Portable `.zip` and `.tar.gz` archive assembly, `bundle_manifest.json` checksum generation, archive verification, and optional Research Object Crate (RO-Crate) 1.1 JSON for Linking Data (JSON-LD) metadata generation are delivered in Order 02.
  - Carrier: e2nz8u
- The `pubrun bundle` CLI subcommand, user/technical documentation updates, and whole-Set end-to-end verification are delivered in Order 03.
  - Carrier: 9po32s
- Modifying `src/pubrun/_bench/share_safety.py` is explicitly out of scope so CI benchmark intake via `benchmarks/share_safety.py` stays standalone and unaffected.
  - Carrier-Declined: Benchmark intake requires standalone file-path import of `src/pubrun/_bench/share_safety.py` without importing `pubrun`.

## Scope check

- Over-scope: none. Every listed file directly implements or tests the generalized share-safety gate and run-artifact redaction engine required by backlog item `777g1f`.
- Under-scope: none for Order 01. Archive packaging, RO-Crate metadata, CLI wiring, and docs are explicitly assigned to `e2nz8u` and `9po32s` in Set `wave2-bundle`.

## Required tests / validation

1. `python3 -m pytest tests/test_bundle_share_safety.py tests/test_bundle_redact.py tests/test_redaction.py tests/test_report_subpackage_integrity.py benchmarks/test_share_safety.py -v`
2. `python3 -m pytest tests/test_bundle_share_safety.py tests/test_bundle_redact.py -v -p randomly`
3. `python3 -m mypy src/pubrun && python3 -m mypy --platform win32 src/pubrun && python3 -m mypy --platform darwin src/pubrun`

## Spec / documentation sync

N/A for Order 01: user-facing and technical documentation (`docs/cli.md`, `docs/architecture.md`, `docs/functional_spec.md`, `README.md`) is synchronized in Order 03 (`9po32s`) once the `pubrun bundle` CLI and archive contract are wired.

## Open questions

None. All manifest field types are verified against `schemas/manifest.schema.json`, redaction primitives exist in `src/pubrun/capture/redaction.py`, and structural gate conventions are established by `src/pubrun/_bench/share_safety.py`.

## Validation and cross-check (verify before reporting done)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'. Runtime-demonstration reachability rule: for each `V-*` item demanding the software be observed acting (such as a run, a dispatch, or a transition)—as distinct from items demanding a diff, a file's content, or a test result, which are reachable by construction—name the code path that produces the observation or the sibling `E-*` that creates it, else the demand is UNDER-SCOPE.

- [ ] V-01 validates E-01
  - Required evidence: Pasted output of a fresh-subprocess Python check (exercising `src/pubrun/bundle/share_safety.py::check_manifest_share_safe` and `check_bundle_members_share_safe` created in `E-01`) demonstrating that an unredacted hostname, a POSIX home path, a leaked token (`ghp_...`), and invalid JSON each produce `safe=False` with zero raw leaked strings in `report.to_dict()`, plus `git diff -- src/pubrun/_bench/share_safety.py` returning empty output, and Command 3 (3-platform `mypy`) exiting `0`.
  - Observed evidence:
  - Result: pending

- [ ] V-02 validates E-02
  - Required evidence: Pasted output of a fresh-subprocess Python check (exercising `src/pubrun/bundle/redact.py::redact_manifest_for_bundle`, `redact_events_jsonl_for_bundle`, and `redact_text_for_bundle` created in `E-02` together with `check_bundle_members_share_safe` from `E-01` and `jsonschema.validate` against `schemas/manifest.schema.json`) confirming the redacted manifest validates against `schemas/manifest.schema.json` and passes `check_bundle_members_share_safe(...)` with `safe=True`, plus Command 3 (3-platform `mypy`) exiting `0`.
  - Observed evidence:
  - Result: pending

- [ ] V-03 validates E-03
  - Required evidence: Pasted output of `python3 -m pytest tests/test_bundle_share_safety.py -v` (and `-p randomly` when `pytest-randomly` is installed) showing all share-safety unit tests passing with exit `0`.
  - Observed evidence:
  - Result: pending

- [ ] V-04 validates E-04
  - Required evidence: Pasted runner output of Commands 1, 2 (when `pytest-randomly` is installed; otherwise note absence and run without `-p randomly`), and 3 from `## Required tests / validation` showing all tests (including `tests/test_report_subpackage_integrity.py` and `benchmarks/test_share_safety.py`) and 3-platform `mypy` exiting `0`.
  - Observed evidence:
  - Result: pending

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

Execution contract (applies once approved by a human):
1. **Open questions and approval:** This plan is a proposal and must not be executed until explicit human approval is recorded (`aw ipd set approved tni9ek --by-human`).
2. **Scope declaration:** `- Scope-Paths:` declares the expected files this plan creates or modifies (`src/pubrun/bundle/__init__.py`, `src/pubrun/bundle/share_safety.py`, `src/pubrun/bundle/redact.py`, `tests/test_bundle_share_safety.py`, `tests/test_bundle_redact.py`). Keep changes within this scope; if execution genuinely requires an additional file or leaving a declared file untouched, justify the delta at finalization with `--scope-reason` or `--scope-ack`.
3. **Validation honesty (hard requirement):** Every `V-*` item must paste actual runner output from this workspace confirming exit `0` and the required behavior; never claim passing tests or type checks that were not actually run.
4. **Commits and push policy:** Commit only files changed for this plan using `aw commit tni9ek -- <paths>` (never `git add -A`, bare `git add`, `git commit -a`, or raw `git commit`). Never push, tag, or publish.
5. **Lifecycle finalization:** Finalize this plan to `.aw/records/plans/executed/` only after every `E-*` item is `performed` and every `V-*` item is `pass`. When run under `aw oc run` or `aw agy run`, the runner owns `aw ipd finalize tni9ek`; when executed manually outside a runner, run `aw ipd finalize tni9ek`.
