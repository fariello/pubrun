# IPD: Generalized structural share-safety gate and bundle redaction engine

- Date: 2026-11-28
- Kind: child
- Concern: Backlog item `777g1f` requires exporting portable provenance bundles with a fail-closed share-safety redaction gate modeled on `src/pubrun/_bench/share_safety.py` while reusing `src/pubrun/capture/redaction.py`. Today, `src/pubrun/_bench/share_safety.py` validates only benchmark result JavaScript Object Notation (JSON) dictionaries and must remain standalone-importable for Continuous Integration (CI) benchmark intake via `benchmarks/share_safety.py`. No generalized validator or schema-preserving redaction engine exists for full `pubrun` run artifacts (`manifest.json`, `config.resolved.json`, `events.jsonl`, `methods.md` or `methods.tex`, and optional console logs).
- Scope: Create the `src/pubrun/bundle/` subpackage with two core modules adding zero new third-party dependencies: `src/pubrun/bundle/share_safety.py` (generalized fail-closed structural, identity, and token share-safety gate across run manifests, configuration documents, JSON documents, JSON Lines (JSONL) event streams, and text files) and `src/pubrun/bundle/redact.py` (schema-preserving redaction engine reusing `src/pubrun/capture/redaction.py` and lazily using `src/pubrun/writer.py::_sanitize_json_value`), exported from `src/pubrun/bundle/__init__.py` and verified by behavioral unit tests in `tests/test_bundle_share_safety.py` and `tests/test_bundle_redact.py`. Does not modify `src/pubrun/_bench/share_safety.py` or wire archive writing or Command-Line Interface (CLI) flags (covered by `e2nz8u` and `9po32s`).
- Scope-Paths: src/pubrun/bundle/__init__.py, src/pubrun/bundle/share_safety.py, src/pubrun/bundle/redact.py, tests/test_bundle_share_safety.py, tests/test_bundle_redact.py
- Item-Dependencies: none
- Status: executed
- Readiness: go-pending-approval
- Review-Depth: complex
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

- 2026-11-29 executed (aw agy run model=Gemini-4-Neon-High): aw agy run self-finalize: tni9ek verified (set wave2-bundle, attempt 1).
- 2026-11-28 approved (aw set): status set to approved
- 2026-11-28 /plan-review (Antigravity): APPROVE WITH REVISIONS APPLIED; PR-001, PR-002, PR-003, PR-004, PR-005, PR-006, PR-007
- 2026-11-28 to-review (aw set): Authored review-ready child plans for Set wave2-bundle from backlog item 777g1f
- 2026-11-28 draft (Antigravity): created.

## Goal

Build a fail-closed structural share-safety gate and a schema-preserving run-artifact redaction engine under `src/pubrun/bundle/` so that every file included in a `pubrun` provenance bundle is scrubbed of home paths, usernames, hostnames, secrets, and tokens while keeping `manifest.json` valid against `schemas/manifest.schema.json`.

### Redaction and share-safety architecture

```mermaid
flowchart TD
    RAW["Unredacted run artifacts (manifest, config, JSON, events JSONL, methods, logs)"] --> ID["IdentityContext.from_manifest_and_runtime(...)"]
    CFG["Optional pubrun config (normalized to union with DEFAULT_SECRET_REGEX; redaction forced on)"] --> REDACT
    CFG --> GATE
    RAW --> REDACT["pubrun.bundle.redact (reuses pubrun.capture.redaction)"]
    ID --> REDACT
    REDACT --> OUT["Redacted member bytes (schema-valid manifest.json, strict RFC 8259 JSON/JSONL, text)"]
    OUT --> GATE["pubrun.bundle.share_safety.check_bundle_members_share_safe(...)"]
    ID --> GATE
    GATE --> DEC{"All structural, home-path, identity, token, key, and strict parse checks pass?"}
    DEC -->|"Yes"| SAFE["ShareSafetyReport(safe=True, version=1, findings=())"]
    DEC -->|"No (or validator exception)"| FAIL["ShareSafetyReport(safe=False, version=1, findings=(...)) with zero raw values echoed"]
```

## Detailed Implementation Checklist (TODO)

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: write for a modest executor that cannot hold much in its head. Each E-item is one step (one concern, about one file, executable in one focused pass) and its V-item names each unit it covers with its own check; a plan stays at about 5 E-items and 8 work Scope-Paths, else split it into more child plans (guidance, `IPD-Z603`). Accepted execution states: blocked, failed, pending, performed; terminal gate demands 'performed'.

### Task group 1: Generalized structural share-safety validator

- [x] E-01 Create `src/pubrun/bundle/__init__.py` and `src/pubrun/bundle/share_safety.py` implementing the fail-closed structural share-safety validator modeled on `src/pubrun/_bench/share_safety.py`:
  - **Imports and typing:** Use `from __future__ import annotations`, Python `>=3.8`-compatible standard-library (stdlib) typing (use `typing.Pattern[str]`, not runtime-subscripted `re.Pattern[str]`), and zero third-party imports in `share_safety.py` (importing only stdlib modules and `src/pubrun/capture/redaction.py`). Keep `src/pubrun/bundle/__init__.py` free of `pubrun.core` or auto-start side effects so `tests/test_report_subpackage_integrity.py` stays green.
  - **Shared constants and config policy:**
    - Define `BUNDLE_SHARE_SAFETY_VERSION = 1`, `REDACTED = "<redacted>"`, `_REDACTION_MARKERS = frozenset({"<redacted>", "[REDACTED]"})`, `_SAFE_CONSOLE_FILENAMES = frozenset({"stdout.log", "stderr.log", "console.log"})`, `_SAFE_CONFIG_FILENAMES = frozenset({"config.resolved.json"})`, and shared canonical sets `_IDENTIFYING_ENV_VARS` (uppercase) and `_SCRUB_SKIP_KEYS` reused by `src/pubrun/bundle/redact.py`.
    - Normalize any optional `config` through an internal helper so bundle validation and redaction ALWAYS enforce `env_enabled=True`, `argv_enabled=True`, and `representation="redacted"`, and check secret keys against the **union** of `pubrun.capture.redaction.DEFAULT_SECRET_REGEX` (`config=None`) and any custom `config["redaction"]["sensitive_keys_regex"]` (user config may only widen, never narrow or disable, secret detection).
    - Define `_is_safe_redacted_value(obj) -> bool`: returns `True` only when `obj` is a `dict` whose `"representation"` is in `("redacted", "suppressed", "unavailable")` AND whose `"value"`, `"hash"`, and `"hash_value"` keys are absent or `None` (rejecting `"plain"`, `"hashed"`, and malformed objects carrying lingering secret values).
  - **Immutable dataclasses:**
    - `IdentityContext(home_dirs, usernames, hostnames, extra_literals, extra_patterns)` with `extra_patterns: Tuple[Pattern[str], ...]` and two classmethods:
      - `from_manifest_and_runtime(manifest, *, include_runtime=True, extra_literals=(), extra_patterns=())`: extracts observed needles from `manifest` before redaction:
        - `host.hostname` and its short label before the first dot (when length `>= 3` and lowercase is not `"localhost"` or `"local"`).
        - Plain `process.user.username` value.
        - Portable Operating System Interface (POSIX) `/home/<user>` or `/Users/<user>` and Windows `<drive>:\Users\<user>` (storing both `\` and `/` slash forms for Windows home prefixes) from `capture.run_dir`, `capture.output_base_dir`, `invocation.working_directory.{path,real_path}`, `invocation.script.{path,real_path}`, `python.{executable,prefix,base_prefix,virtual_env}`, `git.repo_root`, `filesystem.*.{path,mount_point}`, and `environment.variables` matching (case-insensitively) `HOME`, `USERPROFILE`, `USER`, `LOGNAME`, `USERNAME`, `HOSTNAME`, `HOST`, `COMPUTERNAME`, `SLURMD_NODENAME`, `SLURM_SUBMIT_HOST`, `SLURM_JOB_USER`, `PBS_O_HOST`, and `PBS_O_LOGNAME`.
        - When `include_runtime=True`, appends best-effort live machine needles (`os.path.expanduser("~")`, `getpass.getuser()`, `platform.node()`, `socket.gethostname()`, `socket.getfqdn()`, plus short labels length `>= 3` excluding `"localhost"` and `"local"`).
        - Filter out degenerate or placeholder needles across all sources: empty strings, `_REDACTION_MARKERS`, generic fallback `"unknown"` (from `src/pubrun/capture/process.py::get_process_info`), `"localhost"`, `"local"`, and degenerate home paths (`"~"`, `"/"`, `"\\"`, or length `< 3`).
        - Filter out empty strings and `_REDACTION_MARKERS` from `extra_literals`. Compile `extra_patterns` via `re.compile(...)` (raising `ValueError` on invalid regex OR on any pattern that matches the empty string `""`, preventing zero-width loops or self-rejection). Sort literal and path needles longest-first with deduplication.
      - `merge(contexts: Sequence[IdentityContext]) -> IdentityContext`: merges multiple `IdentityContext` instances (used by multi-run bundling in `e2nz8u`), deduplicating all tuples (including compiled `extra_patterns`) and sorting path and literal needles longest-first.
    - `ShareSafetyFinding(member: str, location: str, rule_id: str, message: str)` and `ShareSafetyReport(safe: bool, version: int, findings: Tuple[ShareSafetyFinding, ...])` with `to_dict() -> Dict[str, Any]`. Enforce the hard invariant that neither `message` nor `location` ever echoes a raw leaked secret, username, hostname, or path value (when a free-form dict key itself triggers a leak finding, format that path segment in `location` as `<redacted-key>`).
  - **Manifest validator (`check_manifest_share_safe(manifest, *, member="manifest.json", identity=None, config=None) -> ShareSafetyReport`):** Reject non-dict `manifest` fail-closed and enforce five structural rule groups:
    1. **Required-redacted manifest fields** (when present and non-null):
       - `host.hostname == "<redacted>"`;
       - `process.user.username` satisfies `_is_safe_redacted_value(...)`; `process.user.uid` and `process.user.gid` must be `None`;
       - `python.executable`, `python.prefix`, `python.base_prefix`, `python.virtual_env`, and every non-null element of `python.sys_path` must equal `"<redacted>"`;
       - `capture.output_base_dir`, `capture.run_dir`, `invocation.working_directory.path`, `invocation.working_directory.real_path`, `git.repo_root`, `meta_ref`, `config.sources_path`, `config.source_files[*].path`, `packages.records[*].location`, `subprocesses[*].cwd`, `scheduler.job_id`, `scheduler.array_job_id`, and every `path` and `mount_point` inside `filesystem` subsection dicts must equal `"<redacted>"`;
       - `config.resolved_config_path` must equal `"<redacted>"` or `"config.resolved.json"`;
       - `console.{stdout,stderr,combined}.path` must equal `"<redacted>"` or a safe bare filename in `_SAFE_CONSOLE_FILENAMES` (`"stdout.log"`, `"stderr.log"`, `"console.log"`).
    2. **Sensitive and identifying environment variables:** Every entry in `environment.variables` whose `name` matches union-normalized `is_secret_key` OR whose `name.upper()` is in `_IDENTIFYING_ENV_VARS` (`USER`, `LOGNAME`, `USERNAME`, `SUDO_USER`, `HOME`, `USERPROFILE`, `HOMEPATH`, `HOMEDRIVE`, `APPDATA`, `LOCALAPPDATA`, `USERDOMAIN`, `USERDOMAIN_ROAMINGPROFILE`, `MAIL`, `HOSTNAME`, `HOST`, `COMPUTERNAME`, `SLURM_NODELIST`, `SLURM_JOB_NODELIST`, `SLURMD_NODENAME`, `SLURM_SUBMIT_DIR`, `SLURM_SUBMIT_HOST`, `SLURM_JOB_USER`, `SLURM_JOB_ID`, `SLURM_ARRAY_JOB_ID`, `PBS_O_HOST`, `PBS_O_WORKDIR`, `PBS_O_LOGNAME`, `SSH_CONNECTION`, `SSH_CLIENT`, `SSH_TTY`, `SSH_AUTH_SOCK`, `PWD`, `OLDPWD`, `TMPDIR`, `TEMP`, `TMP`, `XDG_CONFIG_HOME`, `XDG_DATA_HOME`, `XDG_STATE_HOME`, `XDG_CACHE_HOME`, `XDG_RUNTIME_DIR`, `VIRTUAL_ENV`, `CONDA_PREFIX`, `PYTHONPATH`, `PATH`, `PUBRUN_OUTPUT_DIR`, `PUBRUN_META_REF`, `PUBRUN_STATE_DIR`, `PUBRUN_RESULTS_DIR`) MUST have a `value` satisfying `_is_safe_redacted_value(...)` (rejecting `"plain"`, `"hashed"`, and stale-value dicts).
    3. **Git remote Uniform Resource Identifier (URI) safety:** If `git.remote_url` is present and not `None`, either it satisfies `_is_safe_redacted_value(...)` OR it has `representation == "plain"` with a string `value` that contains NO embedded URI userinfo (rejecting any `_DIAG_URI_USERPASS_RE` or `_DIAG_URI_TOKEN_RE` match, even with `[REDACTED]@`), NO local file path (`file://`, leading `/`, or Windows drive path), NO Secure Copy Protocol (SCP)-like non-`git` user prefix (`<user>@<host>:` where `<user>` is not `"git"`), and NO matched home-path, token, or `IdentityContext` needle.
    4. **Home and user-profile path scan:** Scan all serialized strings and JSON dict keys for POSIX `(?:/home|/Users)/[A-Za-z0-9._-]+` and Windows `[A-Za-z]:(?:\\+|/)[Uu]sers(?:\\+|/)[^/\\"\s]+` (tolerating JSON-escaped backslashes, modeled on `src/pubrun/_bench/share_safety.py::_HOME_PATH_RE`).
    5. **Token, credential, key, and identity scan:**
       - Reuse `pubrun.capture.redaction` patterns (`_DIAG_URI_USERPASS_RE`, `_DIAG_URI_TOKEN_RE`, `_BEARER_TOKEN_RE`, `_PREFIXED_KEY_VALUE_RE`, `_OPENAI_KEY_RE`, and union-normalized `_get_secret_pattern(config)`) plus high-confidence token detectors: GitHub `gh[pousr]_[A-Za-z0-9]{20,}`, `github_pat_[A-Za-z0-9_]{20,}`, GitLab `glpat-[A-Za-z0-9_-]{20,}`, Amazon Web Services (AWS) `A(?:KIA|SIA)[0-9A-Z]{16}`, Hugging Face `hf_[A-Za-z0-9]{20,}`, Slack `xox[baprs]-[A-Za-z0-9-]{10,}`, Privacy-Enhanced Mail (PEM) private key headers `-----BEGIN [A-Z0-9 ]*PRIVATE KEY-----`, and JSON Web Tokens (JWT) `eyJ[A-Za-z0-9_-]{10,}\.eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}`.
       - For `_DIAG_URI_USERPASS_RE` and `_DIAG_URI_TOKEN_RE` on non-`git.remote_url` strings, treat a match as a leak UNLESS the entire userinfo portion is already in `_REDACTION_MARKERS` (for `_DIAG_URI_USERPASS_RE`, both user and password must be in `_REDACTION_MARKERS`, so half-redacted `postgres://alice:[REDACTED]@db` is rejected while `postgres://<redacted>@db` or `https://[REDACTED]@host` passes).
       - Check JSON dict keys against union-normalized `is_secret_key`: the associated value must be `None`, a string in `_REDACTION_MARKERS`, or satisfy `_is_safe_redacted_value(...)`. Also scan every JSON dict key itself for home paths, tokens, and `IdentityContext` needles (sanitizing unsafe key names to `<redacted-key>` in `location`).
       - Scan strings (splitting around `_REDACTION_MARKERS` first so markers are never matched) for `IdentityContext` needles: literal substring match for `home_dirs` and `extra_literals`, identifier-boundary regex `(?<![A-Za-z0-9_])...(?![A-Za-z0-9_])` for bare `usernames` and `hostnames`, and regex search for `extra_patterns`. Skip bare username/hostname boundary scans on fixed non-identifying contract and schema-enum keys in `_SCRUB_SKIP_KEYS` (`schema_version`, `manifest_type`, `bundle_type`, `format`, `media_type`, `@context`, `@type`, `conformsTo`, `encodingFormat`, `actionStatus`, `status` inside `capture_state`, `outcome`, `entrypoint_type`, `console_capture_mode`, `capture_mode`, `mode`, `source`, `snapshot_stage`, `observed_at`, `reason`, `duration_clock`, `elapsed_basis`, `interval_scope`, `kind`, `representation`, `algorithm`, `role`, `open_disposition`, `registration_source`, `entry_type`, `hash_status`, `observation_time`, `evidence_source`, `evidence_strength`, `hash_algorithm`, `os_name`, `architecture`, `implementation`, `fstype`, `environment_kind`, `library_version`, `library_commit`, `commit` inside `git`, `sha256`).
  - **Document, text, and bundle-member validators:** Implement `check_json_document_share_safe(...)`, `check_config_share_safe(...)` (checking `core.output_dir`, `core.meta_ref`, `registry.state_dir`, and elements of `report.meta_ref_allowed_dirs` equal `"<redacted>"` or `"[REDACTED]"` whenever non-empty, plus `check_json_document_share_safe`), `check_text_share_safe(...)`, and `check_bundle_members_share_safe(members: Mapping[str, bytes], *, identity=None, config=None) -> ShareSafetyReport`. Route members by exact POSIX basename (`PurePosixPath(member).name`) and suffix: basename `"manifest.json"` -> `check_manifest_share_safe`; basename `"config.resolved.json"` -> `check_config_share_safe`; other `*.json` (including `bundle_manifest.json`, `ro-crate-metadata.json`, `reconciliation.json`) -> `check_json_document_share_safe`; `*.jsonl` -> per-line strict JSON parse + `check_json_document_share_safe`; `*.md`, `*.tex`, `*.log`, `*.txt` -> `check_text_share_safe`. Reject unknown or binary extensions, invalid UTF-8, malformed JSON/JSONL, and non-Request for Comments (RFC) 8259 `NaN`/`Infinity` constants (`parse_constant`). Catch any unexpected exception and return `safe=False` with a `validator_error` finding whose `message` records only `type(exc).__name__` (never `str(exc)`), guaranteeing strictly fail-closed non-echo behavior.
  - Depends on: none
  - Expected outcome: `src/pubrun/bundle/share_safety.py` enforces all structural, config, home-path, identity, token, key, and strict parse checks fail-closed without echoing raw values or modifying `src/pubrun/_bench/share_safety.py`.
  - Execution state: performed

### Task group 2: Schema-preserving bundle redaction engine

- [x] E-02 Create `src/pubrun/bundle/redact.py` reusing `src/pubrun/capture/redaction.py` and re-export core symbols from `src/pubrun/bundle/__init__.py`:
  - **Shared marker-safe string scrubber:** Implement marker-safe substring and pattern scrubbing (modeled on `src/pubrun/_bench/harness.py::_scrub_segment` and `_scrub_string`, reusing the canonical token patterns, `_HOME_PATH_RE`, `_IDENTIFYING_ENV_VARS`, `_SCRUB_SKIP_KEYS`, `_REDACTION_MARKERS`, and union-normalized config helper from `src/pubrun/bundle/share_safety.py`):
    - Split around `"<redacted>"` and `"[REDACTED]"` so short usernames, hostnames, literals, or `extra_patterns` never corrupt existing redaction markers.
    - Replace URI credentials so BOTH user and password in `scheme://user:pass@host` (including capture-time half-redacted `scheme://user:[REDACTED]@host`) become `scheme://<redacted>@host`, and `scheme://token@host` (when `token` is not already in `_REDACTION_MARKERS`) becomes `scheme://<redacted>@host`.
    - Apply high-confidence token regexes (`_BEARER_TOKEN_RE`, `_PREFIXED_KEY_VALUE_RE`, `_OPENAI_KEY_RE`, GitHub/GitLab/AWS/Hugging Face/Slack/PEM/JWT), `_HOME_PATH_RE`, `IdentityContext` `home_dirs` and `extra_literals` (literal match, longest-first), `extra_patterns` (regex substitution), and bare `usernames`/`hostnames` (identifier-boundary regex `(?<![A-Za-z0-9_])...(?![A-Za-z0-9_])`), preserving fixed contract and schema-enum keys in `_SCRUB_SKIP_KEYS`.
  - **Manifest redaction (`redact_manifest_for_bundle(manifest, *, identity, config=None) -> Tuple[Dict[str, Any], Dict[str, int]]`):**
    - Operate on `copy.deepcopy(manifest)` without mutating caller data, returning `(redacted_manifest, counts_by_category)`.
    - Apply schema-valid structural redactions matching every rule in `E-01` so the result remains valid against `schemas/manifest.schema.json`:
      - Set `host.hostname`, `capture.output_base_dir`, `capture.run_dir`, `invocation.working_directory.{path,real_path}`, `python.{executable,prefix,base_prefix,virtual_env}`, `python.sys_path[*]`, `git.repo_root`, `meta_ref`, `filesystem.*.{path,mount_point}`, `config.sources_path`, `config.source_files[*].path`, `packages.records[*].location`, `subprocesses[*].cwd`, and `scheduler.{job_id,array_job_id}` to `"<redacted>"` when present and non-null.
      - Preserve `config.resolved_config_path` when equal to `"config.resolved.json"`, else set non-null values to `"<redacted>"`; preserve `console.{stdout,stderr,combined}.path` when in `_SAFE_CONSOLE_FILENAMES` (`"stdout.log"`, `"stderr.log"`, `"console.log"`), else set non-null values to `"<redacted>"`.
      - Set `process.user.username` to `{"representation": "redacted"}` when present and set `process.user.uid` and `process.user.gid` to `None`.
      - Redact `environment.variables[*]` entries matching union-normalized `is_secret_key` or `name.upper() in _IDENTIFYING_ENV_VARS` to `{"representation": "redacted"}`; scrub remaining `"plain"` entries with bundle-normalized `_redact_value_string_heuristics` plus the shared bundle string scrubber.
      - Sanitize `git.remote_url`: when `representation == "plain"`, check if the value is a local path (`file://`, leading `/`, or Windows drive path), contains any embedded URI userinfo (including already-redacted `[REDACTED]@`), uses an SCP-like non-`git` user prefix (`<user>@<host>:`), or matches any home path, token, or `IdentityContext` needle; if so, replace the `redacted_value` object with `{"representation": "redacted"}`. Replace `"hashed"` or malformed `redacted_value` objects with `{"representation": "redacted"}`.
      - Sanitize path-bearing provenance entries (`invocation.script.{path,real_path}`, `invocation.inputs[*].{path,real_path}`, `data_files.{inputs,outputs,mixed}[*].{path,realpath,symlink_target,label,hash_status_detail,metadata}`, `artifacts[*].{path,label}`, `subprocesses[*].resolved_executable`) by applying the shared string scrubber (replacing home prefixes, tokens, and `IdentityContext` needles while preserving basenames, sizes, and cryptographic hashes). Note `file_provenance_record` uses `realpath` without an underscore (`schemas/manifest.schema.json#/$defs/file_provenance_record`).
      - Pass `invocation.argv` and `subprocesses[*].argv` through bundle-normalized `pubrun.capture.redaction.redact_argv` (with `argv_enabled=True` and union secret patterns); pass `invocation.command_line`, `invocation.rerun_command`, `invocation.inline_code`, `subprocesses[*].error`, `errors.records[*].{message,traceback}`, and `signals.exit_exception` through bundle-normalized `_redact_diagnostic_message`; pass `pubrun_imports`, `extensions`, and `data_files.*[*].metadata` through bundle-normalized `_redact_any` (also scrubbing any unsafe dict keys in free-form dicts).
      - Run a final belt-and-suspenders whole-manifest recursive string scrub pass (respecting `_SCRUB_SKIP_KEYS`, `redacted_value` objects, and schema-typed fields) so un-enumerated string fields such as `run.run_label`, `run.group_id`, `packages.unresolved[*].detail`, `packages.coverage_notes[*]`, `config.notices[*]`, `scheduler.job_name`, and every `capture_state.{detail,warnings}` are scrubbed consistently with `E-01`.
  - **Config, generic JSON, JSONL, and text redaction:**
    - Implement `redact_config_for_bundle(config_doc, *, identity, config=None) -> Dict[str, Any]` (non-mutating; redacting non-empty `core.output_dir`, `core.meta_ref`, `registry.state_dir`, and non-empty elements of `report.meta_ref_allowed_dirs` to `"<redacted>"`, then applying bundle-normalized `_redact_any` and the shared string scrubber across values and free-form keys).
    - Implement `redact_json_document_for_bundle(doc, *, identity, config=None) -> Any` (non-mutating generic JSON redactor for allowlisted JSON members such as `reconciliation.json` used by `e2nz8u`, applying bundle-normalized `_redact_any` plus the shared string scrubber across values and dict keys while preserving `_SCRUB_SKIP_KEYS`).
    - Implement `redact_events_jsonl_for_bundle(raw_jsonl, *, identity, config=None) -> str` (parsing each non-empty line with `json.loads`, raising `ValueError` on malformed JSON so callers fail closed, redacting via `redact_json_document_for_bundle`, and serializing strict RFC 8259 JSONL with `allow_nan=False` by lazily importing `pubrun.writer._sanitize_json_value` inside the function so importing `pubrun.bundle` incurs zero `pubrun.config`/`tomli` import overhead).
    - Implement `redact_text_for_bundle(raw_text, *, identity, config=None) -> str` (redacting Markdown, LaTeX, and console logs line-by-line via bundle-normalized `_redact_diagnostic_message` followed by the shared bundle string scrubber).
  - Re-export the public share-safety and redaction symbols (including `redact_json_document_for_bundle` and `check_config_share_safe`) in `src/pubrun/bundle/__init__.py` via `__all__`.
  - Depends on: E-01
  - Expected outcome: Redacting realistic run artifacts produces schema-valid `manifest.json`, clean `config.resolved.json` and generic JSON, strict RFC 8259 JSONL, and clean text that pass `check_bundle_members_share_safe(...)` while preserving non-identifying scientific provenance.
  - Execution state: performed

### Task group 3: Behavioral unit tests and verification

- [x] E-03 Create `tests/test_bundle_share_safety.py` testing observable validator behavior and fail-closed invariants:
  - Test each required-redacted manifest field individually: unredacted `host.hostname`, plain and hashed `process.user.username`, malformed `{"representation": "redacted", "value": "leaked"}` dicts, non-null `uid`/`gid`, `python.*`, `capture.*`, `invocation.working_directory.*`, `git.repo_root`, `filesystem.*`, `config.*`, `packages.records[*].location`, `subprocesses[*].cwd`, non-bare `console.stdout.path`, `scheduler.job_id`/`array_job_id`, secret and identifying `environment.variables` (including `"hashed"` representation and mixed-case Windows `UserProfile`/`ComputerName`), and credential-bearing (including `[REDACTED]@`), SCP-like non-`git`, or local `git.remote_url`.
  - Test `config.resolved.json` structural checks (`core.output_dir`, `core.meta_ref`, `registry.state_dir`, `report.meta_ref_allowed_dirs` when non-empty) and exact POSIX-basename routing (`manifest.json` and `runs/r1/manifest.json` vs `bundle_manifest.json` vs `runs/r1/config.resolved.json`).
  - Test user-config hardening: passing a narrower `config["redaction"]["sensitive_keys_regex"]` or `env_enabled=False`/`argv_enabled=False` must NEVER disable default secret detection.
  - Test POSIX and Windows home-path detection (`/home/alice/...`, `/Users/bob/...`, `C:\Users\alice\...`, JSON-escaped `C:\\Users\\alice\\...`, `C:/Users/bob/...`).
  - Test token and URI-credential detection across Bearer tokens, `sk-...`, `ghp_...`, `github_pat_...`, `glpat-...`, `AKIA...`, `hf_...`, `xoxb-...`, PEM private key headers, JWTs, unredacted and half-redacted (`postgres://alice:[REDACTED]@db`) URI credentials (while accepting fully redacted `postgres://<redacted>@db` and `https://[REDACTED]@host` in non-`git.remote_url` strings), unredacted sensitive JSON keys, and secrets/home paths inside JSON dict keys.
  - Test `IdentityContext` detection (username, Fully Qualified Domain Name (FQDN), short hostname, `extra_literals`, `extra_patterns`, empty-matching regex rejection with `ValueError`, filtering of degenerate `"unknown"`/`"/"`/`"~"`/`"<redacted>"`) across `manifest.json`, `events.jsonl`, `config.resolved.json`, and text logs, plus non-false-positive coverage for short or enum-colliding usernames (e.g., `"ed"`, `"pub"`, `"run"`, `"slurm"`, `"script"`) against fixed contract and schema-enum markers and redaction markers.
  - Assert that `ShareSafetyFinding.message`, `ShareSafetyFinding.location` (including when a free-form dict key itself contains a secret or home path), and `ShareSafetyReport.to_dict()` never contain any raw leaked secret, username, hostname, or path string.
  - Test fail-closed behavior on invalid UTF-8 bytes, malformed JSON, non-dict `manifest.json`, malformed JSONL, non-RFC-8259 `NaN`/`Infinity` JSON/JSONL, disallowed binary member extensions (e.g., `profile.prof`), and an injected internal exception whose `str(exc)` contains a fake secret (verifying only `type(exc).__name__` appears in the `validator_error` finding).
  - Depends on: E-01
  - Expected outcome: All tests in `tests/test_bundle_share_safety.py` pass with exit `0` and prove fail-closed leak rejection without raw-value echoing.
  - Execution state: performed

- [x] E-04 Create `tests/test_bundle_redact.py` and run targeted validation commands:
  - Test `redact_manifest_for_bundle` on a richly populated unredacted manifest (covering every schema section including `host`, `process`, `python`, `packages` with `unresolved` and `coverage_notes`, `environment` including `"hashed"` and mixed-case Windows vars, `git`, `hardware`, `resources`, `console` with both bare and non-home absolute paths, `subprocesses` with `argv`, `cwd`, `resolved_executable`, and `error`, `artifacts`, `data_files` with `path`, `realpath`, `symlink_target`, `hash_status_detail`, and `metadata`, `filesystem`, `scheduler` with `job_name`, `config` with `notices`, `errors`, `signals`, `pubrun_imports`, `extensions` with unsafe dict keys, and `run.run_label`), asserting:
    1. Input manifest is not mutated.
    2. Output passes `check_manifest_share_safe(...)` with `safe is True` (including when `config` sets `argv_enabled=False`, `env_enabled=False`, `representation="hashed"`, or a narrower `sensitive_keys_regex`, and when the manifest contains capture-time half-redacted `postgres://alice:[REDACTED]@db` or `https://[REDACTED]@github.com/org/repo`).
    3. Output validates against `schemas/manifest.schema.json` with `jsonschema.validate(...)`, including when the username collides with a manifest enum such as `"slurm"` or `"script"`.
    4. Scientific provenance fields (Central Processing Unit (CPU) and Graphics Processing Unit (GPU) models, Operating System (OS) name, Python version, package names/versions, git commit/branch/dirty, timing, resource peaks, file basenames/sizes/sha256 digests, status/exit code, bare `config.resolved.json`, and bare `stdout.log`) remain intact.
  - Test `redact_config_for_bundle`, `redact_json_document_for_bundle` (for allowlisted generic JSON such as `reconciliation.json`), `redact_events_jsonl_for_bundle` (including strict `NaN`/`Inf` sanitization and `ValueError` on malformed JSONL), and `redact_text_for_bundle` (console logs and Markdown/LaTeX methods text containing paths, hostnames, usernames, half-redacted URIs, and tokens), asserting all outputs pass `check_bundle_members_share_safe(...)`.
  - Test `extra_literals` and `extra_patterns` scrubbing (preserving `<redacted>` and `[REDACTED]`) and verify `tests/test_report_subpackage_integrity.py`, `benchmarks/test_share_safety.py`, and 3-platform `mypy` pass.
  - Depends on: E-02, E-03
  - Expected outcome: All new and regression tests and 3-platform `mypy` pass with exit `0`.
  - Execution state: performed

## Project conventions discovered (Step 0)

- `src/pubrun/_bench/share_safety.py` defines `SHARE_SAFETY_VERSION = 1`, `REDACTED = "<redacted>"`, `_HOME_PATH_RE`, `check_share_safe`, and `check_share_safe_text`, and is loaded standalone by path from `benchmarks/share_safety.py` without importing `pubrun`. It must stay untouched and standalone.
- `src/pubrun/_bench/harness.py::_scrub_segment` and `_scrub_string` demonstrate marker-safe substring scrubbing (splitting around `<redacted>` and applying identifier boundaries to bare usernames/hostnames while skipping fixed schema keys).
- `src/pubrun/capture/redaction.py` provides `DEFAULT_SECRET_REGEX`, `is_secret_key`, `redact_argv`, `_redact_any`, `_redact_value_string_heuristics`, `_redact_diagnostic_message`, `_get_secret_pattern`, `_DIAG_URI_USERPASS_RE`, `_DIAG_URI_TOKEN_RE`, `_BEARER_TOKEN_RE`, `_PREFIXED_KEY_VALUE_RE`, and `_OPENAI_KEY_RE`. Because `_get_secret_pattern(config)` replaces `DEFAULT_SECRET_REGEX` when a custom `sensitive_keys_regex` is set, `redact_argv` skips redaction when `argv_enabled=False`, and `_redact_value_string_heuristics` leaves `scheme://user:[REDACTED]@host` and `scheme://[REDACTED]@host` matching `_DIAG_URI_*_RE`, `pubrun.bundle` must normalize config (union with `DEFAULT_SECRET_REGEX`, forcing redaction on) and handle marker-redacted URI userinfo consistently between `redact.py` and `share_safety.py`.
- `schemas/manifest.schema.json` enforces `"additionalProperties": false` on core manifest sections, types `process.user.username`, `git.remote_url`, and `environment.variables[*].value` as `#/$defs/redacted_value` objects (`{"representation": "redacted"}`) while typing `process.user.uid` and `process.user.gid` as `["integer", "null"]`, uses `realpath` (no underscore) plus `symlink_target`, `hash_status_detail`, and `metadata` on `#/$defs/file_provenance_record`, and defines strict string enums across manifest sections that must not be corrupted by bare-username scrubbing.
- `src/pubrun/capture/process.py::get_process_info` falls back to `username = "unknown"` when `getpass.getuser()` fails; `IdentityContext` must exclude `"unknown"` and degenerate home paths (`"/"`, `"~"`).
- `src/pubrun/writer.py::_sanitize_json_value` sanitizes non-finite floats (`NaN`, `Inf`, `-Inf`) to `None` for strict RFC 8259 JSON serialization (`allow_nan=False`); because `src/pubrun/writer.py` imports `pubrun.config` (`tomli` on `<3.11`), importing `_sanitize_json_value` lazily inside `redact_events_jsonl_for_bundle` keeps `import pubrun.bundle` stdlib-lightweight.
- `tests/test_report_subpackage_integrity.py::test_no_mode_module_shadows_a_pubrun_subpackage` dynamically imports every subpackage under `src/pubrun/` across all six import modes; `src/pubrun/bundle/` must import cleanly with zero auto-start side effects.
- `pyproject.toml` targets Python `>=3.8` and CI runs `pytest -p randomly` and 3-platform `mypy` (`linux`, `win32`, `darwin`).

## Findings

| ID | Concerns | Severity | Remediation Risk | Persona | Summary |
|---|---|---|---|---|---|
| `BND-01` | privacy; security | High | Low (`new-subpackage`) | Researcher / Security | `src/pubrun/_bench/share_safety.py` covers only benchmark JSON fields and cannot validate full run manifests, configs, event streams, or logs; a generalized fail-closed validator is required. |
| `BND-02` | schema-compat; privacy | Medium | Low (`new-subpackage`) | Maintainer | Naive string replacement of `process.user.username` or `environment.variables[*].value` with `"<redacted>"` violates `schemas/manifest.schema.json` (`redacted_value` object schema); bundle redaction must emit schema-valid redaction objects. |

## Proposed changes (ordered, validatable)

1. `E-01` (`src/pubrun/bundle/__init__.py`, `src/pubrun/bundle/share_safety.py`): Add `IdentityContext`, `ShareSafetyFinding`, `ShareSafetyReport`, shared canonical skip/env/token constants, union-normalized config handling, and fail-closed structural, config, home-path, identity, token, dict-key, and strict RFC 8259 parse validators across manifests, configs, JSON documents, JSONL streams, and text members.
2. `E-02` (`src/pubrun/bundle/redact.py`, `src/pubrun/bundle/__init__.py`): Add schema-preserving run-artifact redaction functions (`redact_manifest_for_bundle`, `redact_config_for_bundle`, `redact_json_document_for_bundle`, `redact_events_jsonl_for_bundle`, `redact_text_for_bundle`) reusing `src/pubrun/capture/redaction.py` and lazy `pubrun.writer._sanitize_json_value`, and export the public symbols from `src/pubrun/bundle/__init__.py`.
3. `E-03` (`tests/test_bundle_share_safety.py`): Add behavioral unit tests for every structural and config rule, union-config hardening, home-path pattern, URI/token pattern, dict-key scanning, `IdentityContext` edge cases, non-echo invariant, and fail-closed error path.
4. `E-04` (`tests/test_bundle_redact.py`): Add behavioral unit tests for schema-valid manifest redaction, config/generic-JSON/events/text redaction, provenance preservation, and run regression and 3-platform `mypy` checks.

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

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'. Runtime-demonstration reachability rule: for each `V-*` item demanding the software be observed acting (such as a run, a dispatch, or a transition), as distinct from items demanding a diff, a file's content, or a test result, which are reachable by construction, name the code path that produces the observation or the sibling `E-*` that creates it, else the demand is UNDER-SCOPE.

- [x] V-01 validates E-01
  - Required evidence: Pasted output of a fresh-subprocess Python check run with `PYTHONPATH=src` and clean `PUBRUN_*` environment (exercising `src/pubrun/bundle/share_safety.py::check_manifest_share_safe` and `check_bundle_members_share_safe` created in `E-01`) demonstrating that an unredacted hostname, a POSIX home path, a leaked token (`ghp_...`), a half-redacted URI (`postgres://alice:[REDACTED]@db`), a `"hashed"` identifying env var, and invalid JSON each produce `safe=False` with zero raw leaked strings in `report.to_dict()`, plus `git diff -- src/pubrun/_bench/share_safety.py` returning empty output, and Command 3 (3-platform `mypy`) exiting `0`.
  - Observed evidence: Fresh-subprocess check (`env -u PUBRUN_* PYTHONPATH=src python3 -c ...`) exited `0`: `V-01 PASS unredacted_host: safe=False rules=['unredacted_manifest_field']`, `V-01 PASS posix_home: safe=False rules=['home_path']`, `V-01 PASS ghp_token: safe=False rules=['github_token']`, `V-01 PASS half_uri: safe=False rules=['uri_credentials']`, `V-01 PASS hashed_env: safe=False rules=['unredacted_env_var']`, `V-01 PASS invalid_json: safe=False rules=['invalid_json']` (zero raw leaked strings echoed in `report.to_dict()`); `git diff -- src/pubrun/_bench/share_safety.py` returned empty output (`BENCH_DIFF:`); Command 3 (`python3 -m mypy src/pubrun && python3 -m mypy --platform win32 src/pubrun && python3 -m mypy --platform darwin src/pubrun`) -> `Success: no issues found in 81 source files` x3 (exit `0`).
  - Result: pass

- [x] V-02 validates E-02
  - Required evidence: Pasted output of a fresh-subprocess Python check run with `PYTHONPATH=src` and clean `PUBRUN_*` environment (exercising `src/pubrun/bundle/redact.py::redact_manifest_for_bundle`, `redact_config_for_bundle`, `redact_json_document_for_bundle`, `redact_events_jsonl_for_bundle`, and `redact_text_for_bundle` created in `E-02` together with `check_bundle_members_share_safe` from `E-01` and `jsonschema.validate` against `schemas/manifest.schema.json`) confirming the redacted manifest validates against `schemas/manifest.schema.json` and all redacted members pass `check_bundle_members_share_safe(...)` with `safe=True`, plus Command 3 (3-platform `mypy`) exiting `0`.
  - Observed evidence: Fresh-subprocess check (`env -u PUBRUN_* PYTHONPATH=src python3 -c ...`) exited `0`: `V-02 PASS: schema=valid safe=True version=1 findings=0 counts={'structural': 9, 'home_paths': 1, 'identity': 2}`; isolated import check under `PUBRUN_IMPORT_MODE=minimal` confirmed `import pubrun.bundle` loads only stdlib plus `pubrun.capture.redaction` (zero `pubrun.writer` / `pubrun.config` import overhead); Command 3 (`mypy` on `linux`, `win32`, `darwin`) -> `Success: no issues found in 81 source files` x3 (exit `0`).
  - Result: pass

- [x] V-03 validates E-03
  - Required evidence: Pasted output of `python3 -m pytest tests/test_bundle_share_safety.py -v` (and `-p randomly` when `pytest-randomly` is installed) showing all share-safety unit tests passing with exit `0`.
  - Observed evidence: `python3 -m pytest tests/test_bundle_share_safety.py -v` -> `collected 88 items ... 88 passed` (exit `0`); `python3 -m pytest tests/test_bundle_share_safety.py -q -p randomly` -> `88 passed in 0.32s` (exit `0`).
  - Result: pass

- [x] V-04 validates E-04
  - Required evidence: Pasted runner output of Commands 1, 2 (when `pytest-randomly` is installed; otherwise note absence and run without `-p randomly`), and 3 from `## Required tests / validation` showing all tests (including `tests/test_report_subpackage_integrity.py` and `benchmarks/test_share_safety.py`) and 3-platform `mypy` exiting `0`.
  - Observed evidence: Command 1 (`python3 -m pytest tests/test_bundle_share_safety.py tests/test_bundle_redact.py tests/test_redaction.py tests/test_report_subpackage_integrity.py benchmarks/test_share_safety.py -q`) -> `173 passed in 7.25s` (exit `0`); Command 2 (`python3 -m pytest tests/test_bundle_share_safety.py tests/test_bundle_redact.py -q -p randomly`) -> `97 passed in 1.90s` (exit `0`); Command 3 (`python3 -m mypy src/pubrun && python3 -m mypy --platform win32 src/pubrun && python3 -m mypy --platform darwin src/pubrun`) -> `Success: no issues found in 81 source files` x3 (exit `0`); additional coverage check (`--cov=src/pubrun/bundle`) -> `97 passed in 2.20s`, 90% coverage (`__init__.py` 100%, `redact.py` 90%, `share_safety.py` 90%); `python3 scripts/sanitize_paths.py --check --all` exited `0`.
  - Result: pass

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

Execution contract (applies once approved by a human):
1. **Open questions and approval:** This plan is a proposal and must not be executed until explicit human approval is recorded (`aw ipd set approved tni9ek --by-human`).
2. **Scope declaration:** `- Scope-Paths:` declares the expected files this plan creates or modifies (`src/pubrun/bundle/__init__.py`, `src/pubrun/bundle/share_safety.py`, `src/pubrun/bundle/redact.py`, `tests/test_bundle_share_safety.py`, `tests/test_bundle_redact.py`). Keep changes within this scope; if execution genuinely requires an additional file or leaving a declared file untouched, justify the delta at finalization with `--scope-reason` or `--scope-ack`.
3. **Validation honesty (hard requirement):** Every `V-*` item must paste actual runner output from this workspace confirming exit `0` and the required behavior; never claim passing tests or type checks that were not actually run.
4. **Commits and push policy:** Commit only files changed for this plan using `aw commit tni9ek -- <paths>` (never `git add -A`, bare `git add`, `git commit -a`, or raw `git commit`). Never push, tag, or publish.
5. **Lifecycle finalization:** Finalize this plan to `.aw/records/plans/executed/` only after every `E-*` item is `performed` and every `V-*` item is `pass`. When run under `aw oc run` or `aw agy run`, the runner owns `aw ipd finalize tni9ek`; when executed manually outside a runner, run `aw ipd finalize tni9ek`.
