# IPD: Fix configuration reference import-mode, redaction, env-var, and depth drift

- Date: 2026-11-30
- Kind: child
- Concern: `docs/configuration.md` says `[core].auto_start = false` is equivalent to `[imports].mode = "noauto"` when `[imports].mode` wins within a file; lists `PUBRUN_AUTO_START` as a configuration-layer variable; implies `[redaction].representation` governs argv values and omits the value heuristics applied to every environment variable; omits how invalid display variables behave; presents the `depth` keys of four capture engines as graded levels when only `"off"` is checked, and omits their `enabled` switch; and omits that caller provenance skips any frame whose path contains `pubrun`. The `default.toml` header and `representation` comments carry the same gaps.
- Scope: `docs/configuration.md` and the comments (not the values) in `src/pubrun/resources/default.toml`.
- Scope-Paths: docs/configuration.md, src/pubrun/resources/default.toml
- Item-Dependencies: none
- Status: executed
- Readiness: go-pending-approval
- Review-Depth: standard
- Work-Kind: chore
- Priority: medium
- Set: a1130-docs
- Order: 3
- Highest E allocated: 05
- Author: OpenCode Claude Opus 5.5
- Id: mwjvg3

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md`, including requirement 12 (diagrams).

## Workflow history

- 2026-12-01 executed (aw agy run model=Gemini-4-Neon-High): aw agy run self-finalize: mwjvg3 verified (set a1130-docs, attempt 1).
- 2026-12-01 approved (aw set): status set to approved
- 2026-12-01 /plan-review (Antigravity / Gemini 4 Neon (High)): APPROVE WITH REVISIONS APPLIED; PR-001..PR-003
- 2026-12-01 to-review (aw set): Authored from /assess documentation
- 2026-11-30 /assess documentation (OpenCode Claude Opus 5.5): assessed; proposed 5 documentation fixes for 10 verified findings in `docs/configuration.md` and `src/pubrun/resources/default.toml` comments.
- 2026-11-30 draft (OpenCode Claude Opus 5.5): created.

## Goal

Make the configuration reference and the shipped `default.toml` comments describe how import mode, redaction, display variables, and capture switches actually resolve, so a user who edits a config file from the reference gets the behavior the reference promises.

## Detailed Implementation Checklist (TODO)

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: write for a modest executor that cannot hold much in its head. Each E-item is one step (one concern, about one file, executable in one focused pass) and its V-item names each unit it covers with its own check; a plan stays at about 5 E-items and 8 work Scope-Paths, else split it into more child plans (guidance, `IPD-Z603`). Accepted execution states: blocked, failed, pending, performed; terminal gate demands 'performed'.

### Task group 1: `docs/configuration.md`

Invariant for every E-item in this plan: do not add, remove, or change any Markdown heading line (`#` to `######`), and add no em dash (U+2014) or en dash (U+2013) to any added or edited line. `AGENTS.md` forbids those dashes in user-facing prose. In `default.toml`, change comment lines only: no key, value, or table header may change.

- [x] E-01 Fix the import-mode statements in `docs/configuration.md`:
  - **`[core]` table, `auto_start` row**: replace "Equivalent to `[imports].mode = \"noauto\"` when set to `false`." with: consulted only when the same config file does not set `[imports].mode`; within one file `[imports].mode` wins (`src/pubrun/_config_boot.py::resolve_import_mode`, which checks `[imports].mode` before `[core].auto_start` for each file). Add that a file written by `pubrun init` or `pubrun --create-config` copies `default.toml` (`src/pubrun/__main__.py::_create_config`) and so sets `[imports].mode = "auto"`; in such a file set `[imports].mode = "noauto"` to disable auto-start.
  - **`## Configuration Discovery` precedence table, priority 2 row**: remove `PUBRUN_AUTO_START=false` from the example column (preferred), or qualify it: it is read only once at import time to choose the import mode (`src/pubrun/_config_boot.py::resolve_import_mode`) and is not a layer of `src/pubrun/config.py::resolve_config`.
  - Depends on: none
  - Expected outcome: The `auto_start` row and the priority 2 row match `resolve_import_mode` and `resolve_config`.
  - Execution state: performed

- [x] E-02 Fix the `### \`[redaction]\`` section of `docs/configuration.md`:
  - **`representation` row**: state that it applies to environment-variable values only. A sensitive command-line value is always replaced by the literal string `"[REDACTED]"` (`src/pubrun/capture/redaction.py::redact_argv`). Add that any value other than `"hashed"` is treated as `"redacted"` (`src/pubrun/capture/redaction.py::redact_value` returns the redacted form unless `src/pubrun/capture/redaction.py::_get_representation` returns `"hashed"`).
  - **After the `**Default sensitive_keys_regex:**` block**: add a short paragraph stating that when `[redaction].env_enabled = true` (the default; skipped when `env_enabled = false`, `src/pubrun/capture/redaction.py::redact_env_vars`), the value of every environment variable whose name does not match the regex is still scanned (`src/pubrun/capture/redaction.py::_redact_value_string_heuristics`): credentials in `scheme://user:pass@host` and `scheme://token@host` Uniform Resource Identifiers (URIs), `sk-` prefixed Application Programming Interface (API) keys, and the word after `bearer`, `token`, or `auth` are replaced with `[REDACTED]`, and a value that parses as JavaScript Object Notation (JSON) is redacted key by key.
  - **`[!IMPORTANT]` note**: keep it, and add that the `{"representation": "redacted"}` object is the environment-variable form.
  - Depends on: E-01
  - Expected outcome: The `[redaction]` section matches `redact_argv`, `redact_value`, `redact_env_vars`, and `_redact_value_string_heuristics`.
  - Execution state: performed

- [x] E-03 Fix the `## Environment Variables` table in `docs/configuration.md`:
  - **`PUBRUN_COLOR`, `PUBRUN_ICONS`, and `PUBRUN_ELAPSED_FORMAT` rows**: state that `PUBRUN_COLOR` and `PUBRUN_ICONS` also accept `1`/`true`/`yes`/`on`/`force` (as `always`) and `0`/`false`/`no`/`off` (as `never`) (`src/pubrun/report/output.py::_normalize_display_mode`), and that an unrecognized non-empty value for any of the three overwrites the config-file layer (`src/pubrun/config.py::_resolve_layers_with_anchor`) and then falls back to `auto` (`hms` for the elapsed format), even when a config file sets a different value. Observed at assessment time with `.pubrun.toml` setting `elapsed_format = "units"` and `icons = "always"`: `PUBRUN_ELAPSED_FORMAT=bogus` gave `hms` and `PUBRUN_ICONS=bogus` gave plain text on a pipe.
  - **After the table**: add one sentence stating that the benchmark and batch-submission scripts read their own variables (`PUBRUN_UNREDACTED`, `PUBRUN_REDACTED_OUT`, `PUBRUN_PY`, `PUBRUN_REPO`, `PUBRUN_BENCH_ARGS`, the `PUBRUN_BENCH_FILE_*` and `PUBRUN_BENCH_IO_TARGET` workload variables, and the scheduler options `PUBRUN_PARTITION`, `PUBRUN_ACCOUNT`, `PUBRUN_EXCLUDE`, `PUBRUN_QUEUE`, `PUBRUN_PROJECT`, `PUBRUN_PE`), and link to `../benchmarks/README.md` and `hpc.md` for them.
  - Depends on: E-02
  - Expected outcome: The three display rows state accepted and invalid values, and the benchmark variables are discoverable from the table.
  - Execution state: performed

- [x] E-04 Fix the capture-switch and caller-provenance rows in `docs/configuration.md`:
  - **`[capture.process]`, `[capture.host]`, `[capture.python]`, `[capture.git]` `depth` rows**: state that only `"off"` changes behavior; every other value captures the same fields (`src/pubrun/capture/process.py::get_process_info`, `src/pubrun/capture/host.py::get_host`, `src/pubrun/capture/python_runtime.py::get_python_runtime`, and `src/pubrun/capture/git.py::get_git` each compare `depth` only with `"off"`).
  - **Same four tables**: add an `enabled` row (bool, default `true`): `false` suppresses the section, like `depth = "off"`. The key is not in `default.toml`, so it defaults to `true` (`cfg.get("enabled", True)` in each engine).
  - **`[imports]` table, `record_provenance` and `provenance_path_mode` rows**: after "pubrun records the caller's file name exactly as Python reports it", add that pubrun skips any stack frame whose file path contains `pubrun`, `importlib`, or `<frozen` (`src/pubrun/_bootstrap.py::_get_caller_info`), so a script stored under a directory whose name contains `pubrun` is recorded as the next outer frame, or as no caller.
  - Depends on: E-03
  - Expected outcome: The four `depth` rows and new `enabled` rows match the engines, and the provenance rows name the frame filter.
  - Execution state: performed

### Task group 2: `src/pubrun/resources/default.toml` comments

- [x] E-05 Fix two comment blocks in `src/pubrun/resources/default.toml`:
  - **Header `# Resolution Order` item 2**: add the environment variables `src/pubrun/config.py::resolve_config` also reads that the list omits: `PUBRUN_LABEL` and `PUBRUN_PROFILE`. Move `PUBRUN_IMPORT_MODE` out of item 2's flat list into a separate comment line stating that `PUBRUN_RUN_MODE_OVERRIDE` (`src/pubrun/_bootstrap.py::select_mode`), `PUBRUN_IMPORT_MODE`, and `PUBRUN_AUTO_START` (`src/pubrun/_config_boot.py::resolve_import_mode`) choose the import mode at import time.
  - **`[redaction]` `representation` comment**: state that it applies to environment-variable values, and that a sensitive command-line value always becomes `[REDACTED]`.
  - Keep the strings `tests/test_cli.py::TestCliErgonomicsAndCompat2ge0ea.test_default_toml_comments_accuracy_and_gpu_clock_active` requires: `PUBRUN_OUTPUT_DIR`, `.config/pubrun/config.toml`, `RESERVED (no effect)`, `[imports].mode`, `"off"`, and `env_enabled = true`.
  - Depends on: E-04
  - Expected outcome: The `default.toml` header lists every configuration-layer variable, separates the import-mode variables accurately, the redaction comment matches `redact_argv`, and no key or value changed.
  - Execution state: performed

## Project conventions discovered (Step 0)

- `AGENTS.md` forbids em and en dashes (U+2014, U+2013) in user-facing prose.
- `src/pubrun/resources/default.toml` is printed verbatim by `pubrun show default config` and copied by `pubrun init` and `pubrun --create-config`; its comments are user-facing documentation.
- `tests/test_cli.py::TestCliErgonomicsAndCompat2ge0ea.test_default_toml_comments_accuracy_and_gpu_clock_active` asserts substrings of the printed `default.toml` (listed in E-05).
- The `default.toml` `[core]` `auto_start` comment ("Legacy fallback when [imports].mode is unset ...") is already accurate; this plan does not change it.
- Executed plan `pqcx6o` is the model for the dash, heading, table, and link checks used here.
- Cite code by `path::Symbol`, Markdown headings by `path#Heading text`, or quoted text by `` `path` "text" ``, with a line number appended only as a hint and never alone (advisory `IPD-C801`).

## Findings

| ID | Severity | Remediation Risk | Persona | Evidence | Finding |
|---|---|---|---|---|---|
| CFG-01 | Medium | Low | Operator | `docs/configuration.md#[core]` `auto_start` row vs `src/pubrun/_config_boot.py::resolve_import_mode` | Says `auto_start = false` equals `[imports].mode = "noauto"`; in a `pubrun init` or `--create-config` file `[imports].mode = "auto"` wins and auto-start stays on. |
| CFG-02 | Medium | Low | Security reviewer | `docs/configuration.md#[redaction]` `representation` row vs `src/pubrun/capture/redaction.py::redact_argv`, `src/pubrun/capture/redaction.py::redact_value` | `representation` affects environment values only; argv always becomes `"[REDACTED]"`; any value other than `"hashed"` acts as `"redacted"`. |
| CFG-03 | Low | Low | Operator | `docs/configuration.md#Environment Variables` `PUBRUN_COLOR`/`PUBRUN_ICONS`/`PUBRUN_ELAPSED_FORMAT` rows vs `src/pubrun/report/output.py::_normalize_display_mode`, `src/pubrun/config.py::_resolve_layers_with_anchor` | Synonyms (including `force`) are undocumented, and an invalid value silently overrides the config file and falls back to `auto`/`hms`. |
| CFG-04 | Low | Low | Security reviewer | `docs/configuration.md#[redaction]` vs `src/pubrun/capture/redaction.py::redact_env_vars`, `src/pubrun/capture/redaction.py::_redact_value_string_heuristics` | URI credential, `sk-` key, bearer token, and JSON scanning of non-sensitive variables (when `env_enabled = true`) is undocumented, so users cannot predict partial redaction in values. |
| CFG-05 | Low | Low | Operator | `docs/configuration.md#[capture.process]`/`[capture.host]`/`[capture.python]`/`[capture.git]` `depth` rows vs `src/pubrun/capture/process.py::get_process_info`, `host.py::get_host`, `python_runtime.py::get_python_runtime`, `git.py::get_git` | The rows imply graded depth; only `"off"` is checked. |
| CFG-06 | Low | Low | Operator | `docs/configuration.md#Configuration Discovery` priority 2 row vs `src/pubrun/config.py::resolve_config` | Lists `PUBRUN_AUTO_START` as a configuration-layer variable; it is boot-only. |
| CFG-07 | Low | Low | Researcher | `docs/configuration.md#[imports]` `record_provenance` row vs `src/pubrun/_bootstrap.py::_get_caller_info` | Says the caller file is recorded exactly; frames whose path contains `pubrun`, `importlib`, or `<frozen` are skipped. |
| CFG-08 | Low | Low | Operator | `docs/configuration.md` four capture tables vs `cfg.get("enabled", True)` in `get_process_info`, `get_host`, `get_python_runtime`, `get_git` | The `enabled` switch is undocumented. |
| CFG-09 | Low | Low | High-Performance Computing (HPC) operator | `docs/configuration.md#Environment Variables` vs `src/pubrun/_bench/scripts/*.sh` | Benchmark and scheduler variables are absent with no pointer to where they are documented. |
| CFG-11 | Low | Low | Operator | `src/pubrun/resources/default.toml` header `# Resolution Order` vs `src/pubrun/config.py::resolve_config`, `src/pubrun/_bootstrap.py::select_mode`, `src/pubrun/_config_boot.py::resolve_import_mode` | Omits `PUBRUN_LABEL` and `PUBRUN_PROFILE`, and does not separate the import-mode variables. |

## Proposed changes (ordered, validatable)

1. Fix the `auto_start` row and the priority 2 example (E-01; Remediation Risk: Low).
2. Fix the `[redaction]` representation scope and document the value heuristics (E-02; Remediation Risk: Low).
3. Document display-variable synonyms and invalid values, and point to the benchmark variables (E-03; Remediation Risk: Low).
4. Document `depth = "off"` as the only effective value, the `enabled` switch, and the caller frame filter (E-04; Remediation Risk: Low).
5. Fix the `default.toml` header and `representation` comments (E-05; Remediation Risk: Low).

## Deferred / out of scope (with reason)

- Rejecting or warning on invalid `PUBRUN_COLOR`, `PUBRUN_ICONS`, and `PUBRUN_ELAPSED_FORMAT` values instead of letting them override the config file: Remediation Risk Medium on Functionality, because it changes display resolution. Recorded in orchestrator `236ru9`.
  - Carrier-Declined: Runtime display-variable validation outside this documentation-only Set.
- Narrowing the `_get_caller_info` frame filter so a user path containing `pubrun` is not skipped: Remediation Risk Medium on Functionality (provenance output changes). Recorded in orchestrator `236ru9`.
  - Carrier-Declined: Runtime provenance behavior change outside this documentation-only Set.
- The legacy `[diff].ignore` key read by `src/pubrun/core.py::diff`: not documented here, because the shipped `default.toml` always defines `ignore_standard`, so `ignore` is never consulted. Recorded in orchestrator `236ru9` as a candidate for removal.
  - Carrier-Declined: Dead-key removal is a code change outside this documentation-only Set.

## Scope check

- Over-scope: none. Only the two declared files change, and only comments in `default.toml`.
- Under-scope: none. The README statements of the same facts are owned by sibling `wjwssz`.
- No other plan in Set `a1130-docs` declares these paths. Sibling Set `a1130-bugs` plans have not declared their Scope-Paths at assessment time; if one later declares `default.toml`, the runner's merge-and-revalidate gate reconciles the overlap.
- Diagram (technical-writing requirement 12): not added. The steps are row and comment edits with no flow to depict.

## Required tests / validation

- Diff inspection of both files.
- Dash check. For each edited file `<f>`, the command must print nothing and report `exit=1`:

  ```sh
  git diff -U0 -- <f> | grep '^+' | grep -v '^+++' | grep -nP '[\x{2013}\x{2014}]'; echo "exit=$?"
  ```

- Heading check. The command must print nothing and report `exit=1`:

  ```sh
  git diff -U0 -- docs/configuration.md | grep -E '^[-+]#{1,6} '; echo "exit=$?"
  ```

- Comment-only check. The command must print nothing and report `exit=1` (every changed `default.toml` line is a comment or blank):

  ```sh
  git diff -U0 -- src/pubrun/resources/default.toml | grep -E '^[-+]' | grep -vE '^(\+\+\+|---)' | grep -vE '^[-+][[:space:]]*(#|$)'; echo "exit=$?"
  ```

- Table check (from executed plan `pqcx6o`). The command must print `mismatched=0`:

  ```sh
  python3 - docs/configuration.md <<'PY'
  import re, sys, pathlib
  bad = 0
  for f in sys.argv[1:]:
      lines = re.sub(r"```.*?```", lambda m: "\n" * m.group(0).count("\n"), pathlib.Path(f).read_text(encoding="utf-8"), flags=re.S).split("\n")
      width = None
      for n, line in enumerate(lines, 1):
          s = line.strip()
          if not s.startswith("|"):
              width = None; continue
          cells = len(re.split(r"(?<!\\)\|", re.sub(r"`[^`]*`", "x", s).strip("|")))
          if width is None:
              width = cells
          elif cells != width:
              bad += 1; print("MISMATCH %s:%d header=%d row=%d" % (f, n, width, cells))
  print("mismatched=%d" % bad)
  PY
  ```

- Link and anchor check (from executed plan `pqcx6o`). The command must print `broken=0`:

  ```sh
  python3 - README.md docs/*.md <<'PY'
  import re, sys, pathlib
  def load(p):
      body = re.sub(r"```.*?```", "", p.read_text(encoding="utf-8"), flags=re.S)
      return body, {re.sub(r"[^\w\- ]", "", h.lower()).replace(" ", "-") for h in re.findall(r"^#{1,6} +(.+?) *$", body, flags=re.M)}
  bad = 0
  for f in sys.argv[1:]:
      p = pathlib.Path(f); body, own = load(p)
      for t in re.findall(r"\]\(([^)\s]+)\)", body):
          if t.startswith(("http://", "https://", "mailto:")):
              continue
          path, _, anchor = t.partition("#")
          target = p.parent / path if path else p
          if path.startswith("file:") or not target.exists():
              bad += 1; print("BROKEN", f, t); continue
          if anchor and target.suffix == ".md" and anchor not in (own if not path else load(target)[1]):
              bad += 1; print("BROKEN", f, t)
  print("broken=%d" % bad)
  PY
  ```

- `python3 -m pytest tests/test_cli.py -k "default_toml" -q` passes (validating that `pubrun show default config` succeeds and preserves the documented `default.toml` comment invariants).
- `python3 scripts/sanitize_paths.py --check --all` exits 0.

## Spec / documentation sync

- Pure documentation synchronization with shipped code; no runtime behavior changes. Sibling `wjwssz` states the auto-start, precedence, and argv-redaction facts in `README.md`; use consistent wording.

## Open questions

None.

## Validation and cross-check (verify before reporting done)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'. Runtime-demonstration reachability rule: for each `V-*` item demanding the software be observed acting (such as a run, a dispatch, or a transition)—as distinct from items demanding a diff, a file's content, or a test result, which are reachable by construction—name the code path that produces the observation or the sibling `E-*` that creates it, else the demand is UNDER-SCOPE.

- [x] V-01 validates E-01
  - Required evidence: Pasted `git diff -- docs/configuration.md` hunks for the `auto_start` row (naming the within-file precedence, `pubrun init`, and `--create-config`) and the priority 2 row. Pasted output of `grep -n 'Equivalent to \`\[imports\].mode = "noauto"\`' docs/configuration.md; echo "exit=$?"` showing `exit=1`.
  - Observed evidence:
    ```diff
    @@ -15,3 +15,3 @@
     | 1 (highest) | API overrides | `pubrun.start(output_dir="./my_runs")` |
    -| 2 | Environment variables | `PUBRUN_OUTPUT_DIR=/scratch/runs`, `PUBRUN_AUTO_START=false` |
    +| 2 | Environment variables | `PUBRUN_OUTPUT_DIR=/scratch/runs` |
     | 3 | Local project config | Nearest ancestor `.pubrun.toml` and/or `.config/pubrun/config.toml` (walking up from CWD up to 64 levels, stopping at `.git`, `Path.home()`, mount boundaries, or POSIX world-writable ancestors; disable walking with `PUBRUN_NO_CONFIG_WALK=1`) |
    @@ -57,3 +57,3 @@ Core behaviors governing run initialization and storage.
     | `label` | string | *(none)* | Optional user-supplied human-readable run label recorded in `manifest["run"]["run_label"]` and `.pubrun.lock["run_label"]` (trimmed and sanitized; blank values are omitted). Overridden by `PUBRUN_LABEL` or `pubrun.start(label="...")`. |
    -| `auto_start` | bool | `true` | If `true`, `import pubrun` automatically starts a trace. If `false`, you must call `pubrun.start()` explicitly. Equivalent to `[imports].mode = "noauto"` when set to `false`. |
    +| `auto_start` | bool | `true` | If `true`, `import pubrun` automatically starts a trace. If `false`, you must call `pubrun.start()` explicitly. This key is consulted only when the same config file does not also set `[imports].mode`, because `[imports].mode` wins within one file. A file written by `pubrun init` or `pubrun --create-config` copies `default.toml` and sets `[imports].mode = "auto"`, so set `[imports].mode = "noauto"` in those files to disable auto-start. |
     | `artifact_durability` | string | `"fsync"` | Explicit disk-synchronization policy for `manifest.json` and `config.resolved.json`, separate from atomic visibility. Valid values: `"fsync"` (default), `"finalize"`, `"atomic"`, `"strict"`. Invalid values log one warning per distinct value and fall back to `"fsync"`. See [Artifact durability policy](#artifact-durability-policy) below. |
    ```
    ```text
    $ grep -n 'Equivalent to `\[imports\].mode = "noauto"`' docs/configuration.md; echo "exit=$?"
    exit=1
    ```
  - Result: pass

- [x] V-02 validates E-02
  - Required evidence: Pasted `git diff -- docs/configuration.md` hunks for the `representation` row (environment-only, argv `"[REDACTED]"`, non-`hashed` fallback), the new heuristics paragraph (`env_enabled = true` condition, URI, `sk-`, bearer/token/auth, JSON), and the `[!IMPORTANT]` note.
  - Observed evidence:
    ```diff
    @@ -131 +131 @@ Security policies for preventing secret leakage into manifest files.
    -| `representation` | string | `"redacted"` | How detected secrets are masked: `"redacted"` (destructive) or `"hashed"` (SHA-256). |
    +| `representation` | string | `"redacted"` | How detected sensitive environment-variable values are masked: `"redacted"` (destructive) or `"hashed"` (SHA-256). Applies to environment-variable values only; a sensitive command-line value is always replaced by the literal string `"[REDACTED]"` regardless of this setting. Any value other than `"hashed"` is treated as `"redacted"`. |
    @@ -139,0 +140,2 @@ Security policies for preventing secret leakage into manifest files.
    +When `[redaction].env_enabled = true` (the default; skipped when `env_enabled = false`), `pubrun` still scans the value of every environment variable whose name does not match `sensitive_keys_regex`. In those values, credentials in `scheme://user:pass@host` and `scheme://token@host` Uniform Resource Identifiers (URIs), `sk-` prefixed Application Programming Interface (API) keys, `Authorization` or `Proxy-Authorization` header credentials, and the word after `bearer`, `token`, or `auth` are replaced with `[REDACTED]`. A value that parses as JavaScript Object Notation (JSON) is redacted key by key.
    +
    @@ -141 +143 @@ Security policies for preventing secret leakage into manifest files.
    -> Redaction is **destructive by default**. Raw values are replaced with `{"representation": "redacted"}` and no hashes are generated, to prevent brute-force rainbow table attacks. Switch to `representation = "hashed"` only if you need to verify whether a secret changed across runs.
    +> Redaction is **destructive by default**. Sensitive environment-variable values are replaced with `{"representation": "redacted"}` (the environment-variable form; sensitive command-line values always become the literal string `"[REDACTED]"`) and no hashes are generated, to prevent brute-force rainbow table attacks. Switch to `representation = "hashed"` only if you need to verify whether a secret changed across runs.
    ```
  - Result: pass

- [x] V-03 validates E-03
  - Required evidence: Pasted `git diff -- docs/configuration.md` hunks for the three display rows (including `force` synonym and config-layer override on unrecognized values) and the benchmark-variable sentence. Pasted table check `mismatched=0` and link check `broken=0`.
  - Observed evidence:
    ```diff
    @@ -423,5 +429,5 @@ Controls the lock-free user-level run-root registry (`pubrun roots` and `pubrun
     | `FORCE_COLOR` | Any non-empty value (other than `"0"`) forces ANSI color output even when stdout is not a TTY (overridden by `--no-color` or `NO_COLOR`). |
    -| `PUBRUN_COLOR` | Override `[display].color` (`"auto"`, `"always"`, or `"never"`). Overridden by CLI `--color`/`--no-color`, `NO_COLOR`, and `FORCE_COLOR`. |
    -| `PUBRUN_ICONS` | Override `[display].icons` (`"auto"`, `"always"`, or `"never"`) for status icons in `status` and `clean` tables. |
    -| `PUBRUN_ELAPSED_FORMAT` | Override `[display].elapsed_format` (`"hms"`, `"units"`, or `"compact"`) for elapsed durations in `pubrun status`. |
    +| `PUBRUN_COLOR` | Override `[display].color` (`"auto"`, `"always"`, or `"never"`). Also accepts `1`/`true`/`yes`/`on`/`force` (as `"always"`) and `0`/`false`/`no`/`off` (as `"never"`), case-insensitive. An unrecognized non-empty value overwrites the config-file layer and falls back to `"auto"`, even when a config file sets a different value. Overridden by CLI `--color`/`--no-color`, `NO_COLOR`, and `FORCE_COLOR`. |
    +| `PUBRUN_ICONS` | Override `[display].icons` (`"auto"`, `"always"`, or `"never"`) for status icons in `status` and `clean` tables. Also accepts `1`/`true`/`yes`/`on`/`force` (as `"always"`) and `0`/`false`/`no`/`off` (as `"never"`), case-insensitive. An unrecognized non-empty value overwrites the config-file layer and falls back to `"auto"`, even when a config file sets a different value. |
    +| `PUBRUN_ELAPSED_FORMAT` | Override `[display].elapsed_format` (`"hms"`, `"units"`, or `"compact"`) for elapsed durations in `pubrun status`. An unrecognized non-empty value overwrites the config-file layer and falls back to `"hms"`, even when a config file sets a different value. |
     | `PUBRUN_GROUP_ARRAYS` | Override `[display].group_arrays` (`"auto"`, `"always"`, or `"never"`) for scheduler array and `group_id` rollup grouping in `pubrun status`. Invalid values log a warning and fall back cleanly. |
    @@ -433,2 +439,4 @@ Controls the lock-free user-level run-root registry (`pubrun roots` and `pubrun

    +The benchmark and batch-submission scripts read their own environment variables (`PUBRUN_UNREDACTED`, `PUBRUN_REDACTED_OUT`, `PUBRUN_PY`, `PUBRUN_REPO`, `PUBRUN_BENCH_ARGS`, the `PUBRUN_BENCH_FILE_*` and `PUBRUN_BENCH_IO_TARGET` workload variables, and the scheduler options `PUBRUN_PARTITION`, `PUBRUN_ACCOUNT`, `PUBRUN_EXCLUDE`, `PUBRUN_QUEUE`, `PUBRUN_PROJECT`, `PUBRUN_PE`); see the [Benchmarks README](../benchmarks/README.md) and the [HPC guide](hpc.md) for details.
    +
     ---
    ```
    ```text
    === TABLE CHECK ===
    mismatched=0
    === LINK CHECK ===
    broken=0
    ```
  - Result: pass

- [x] V-04 validates E-04
  - Required evidence: Pasted `git diff -- docs/configuration.md` hunks showing the four `depth` rows, the four new `enabled` rows, and the provenance frame-filter sentence. Pasted table check `mismatched=0`.
  - Observed evidence:
    ```diff
    @@ -85,5 +85,5 @@ Controls import-time behavior. These settings determine what happens when `impor
     | `on_conflict` | string | `"warn"` | What to do if a later import requests a different mode: `"ignore"`, `"warn"`, or `"error"`. |
    -| `record_provenance` | bool | `true` | **Reserved (currently without effect).** Intended to toggle import-mode provenance recording. Regardless of this setting, `pubrun` always records the caller's file name exactly as Python reports it (often an absolute path), its line number, and its function name. |
    +| `record_provenance` | bool | `true` | **Reserved (currently without effect).** Intended to toggle import-mode provenance recording. Regardless of this setting, `pubrun` always records the caller's file name exactly as Python reports it (often an absolute path), its line number, and its function name. While walking the call stack, `pubrun` skips any frame whose file path contains `pubrun`, `importlib`, or `<frozen`, so a script stored under a directory whose name contains `pubrun` is recorded as the next outer frame, or as no caller. |
     | `provenance_depth` | int | `3` | **Reserved (currently without effect).** Intended to set the number of external caller frames captured for diagnostics. |
    -| `provenance_path_mode` | string | `"relative"` | **Reserved (currently without effect).** Intended to control how caller paths appear in provenance (`"absolute"`, `"relative"`, `"basename"`, or `"redacted"`). Regardless of this setting, `pubrun` records the caller's file name exactly as Python reports it (often an absolute path), its line number, and its function name. |
    +| `provenance_path_mode` | string | `"relative"` | **Reserved (currently without effect).** Intended to control how caller paths appear in provenance (`"absolute"`, `"relative"`, `"basename"`, or `"redacted"`). Regardless of this setting, `pubrun` records the caller's file name exactly as Python reports it (often an absolute path), its line number, and its function name. While walking the call stack, `pubrun` skips any frame whose file path contains `pubrun`, `importlib`, or `<frozen`, so a script stored under a directory whose name contains `pubrun` is recorded as the next outer frame, or as no caller. |
     | `max_requests` | int | `50` | **Reserved (currently without effect).** Intended to configure the maximum number of import-mode requests retained in metadata. Currently, at most 50 requests are kept (hard-coded). |
    @@ -174 +176,2 @@ When `mode` is not `"off"`, `pubrun` captures packages twice: a startup snapshot
    -| `depth` | string | `"standard"` | Capture depth for process metadata (PID, user, etc.). `"off"` suppresses the section (`capture_state.status = "suppressed"`) without collecting it. |
    +| `enabled` | bool | `true` | Set to `false` to suppress the section (`capture_state.status = "suppressed"`), like `depth = "off"`. Not listed in `default.toml`, so it defaults to `true`. |
    +| `depth` | string | `"standard"` | Only `"off"` changes behavior, suppressing process metadata (PID, user, etc.) with `capture_state.status = "suppressed"`; every other value captures the same fields. |
    @@ -180 +183,2 @@ When `mode` is not `"off"`, `pubrun` captures packages twice: a startup snapshot
    -| `depth` | string | `"standard"` | Capture depth for OS-level machine details. `"off"` suppresses the section (`capture_state.status = "suppressed"`) without collecting it. |
    +| `enabled` | bool | `true` | Set to `false` to suppress the section (`capture_state.status = "suppressed"`), like `depth = "off"`. Not listed in `default.toml`, so it defaults to `true`. |
    +| `depth` | string | `"standard"` | Only `"off"` changes behavior, suppressing OS-level machine details with `capture_state.status = "suppressed"`; every other value captures the same fields. |
    @@ -186 +190,2 @@ When `mode` is not `"off"`, `pubrun` captures packages twice: a startup snapshot
    -| `depth` | string | `"standard"` | Capture depth for Python runtime details. `"off"` suppresses the section (`capture_state.status = "suppressed"`) without collecting it. |
    +| `enabled` | bool | `true` | Set to `false` to suppress the section (`capture_state.status = "suppressed"`), like `depth = "off"`. Not listed in `default.toml`, so it defaults to `true`. |
    +| `depth` | string | `"standard"` | Only `"off"` changes behavior, suppressing Python runtime details with `capture_state.status = "suppressed"`; every other value captures the same fields. |
    @@ -192 +197,2 @@ When `mode` is not `"off"`, `pubrun` captures packages twice: a startup snapshot
    -| `depth` | string | `"standard"` | Capture depth for Git repository state. `"off"` suppresses the section (`capture_state.status = "suppressed"`) without collecting it. |
    +| `enabled` | bool | `true` | Set to `false` to suppress the section (`capture_state.status = "suppressed"`), like `depth = "off"`. Not listed in `default.toml`, so it defaults to `true`. |
    +| `depth` | string | `"standard"` | Only `"off"` changes behavior, suppressing Git repository state with `capture_state.status = "suppressed"`; every other value captures the same fields. |
    ```
    ```text
    === TABLE CHECK ===
    mismatched=0
    ```
  - Result: pass

- [x] V-05 validates E-05
  - Required evidence: Pasted `git diff -- src/pubrun/resources/default.toml`, comment-only check `exit=1`, and the pasted tail of `python3 -m pytest tests/test_cli.py -k "default_toml" -q` verifying that `pubrun show default config` succeeds and preserves the documented `default.toml` comment invariants (re-derived at execution time). Pasted dash-check `exit=1` for both files, heading-check `exit=1`, and `python3 scripts/sanitize_paths.py --check --all; echo "exit=$?"` showing `exit=0`.
  - Observed evidence:
    ```diff
    diff --git a/src/pubrun/resources/default.toml b/src/pubrun/resources/default.toml
    index 96fd03a..d14f441 100644
    --- a/src/pubrun/resources/default.toml
    +++ b/src/pubrun/resources/default.toml
    @@ -9,12 +9,14 @@
     # Resolution Order (highest to lowest precedence):
     #   1. Explicit API arguments (e.g., pubrun.start(capture={"hardware": {"depth": "deep"}}))
     #   2. Environment variables:
    -#      PUBRUN_IMPORT_MODE, PUBRUN_IMPORT_CONFLICT, PUBRUN_OUTPUT_DIR,
    -#      PUBRUN_META_REF, PUBRUN_GROUP, PUBRUN_NO_CONFIG_WALK,
    +#      PUBRUN_IMPORT_CONFLICT, PUBRUN_OUTPUT_DIR, PUBRUN_META_REF,
    +#      PUBRUN_GROUP, PUBRUN_LABEL, PUBRUN_PROFILE, PUBRUN_NO_CONFIG_WALK,
     #      PUBRUN_REGISTER_ROOT, PUBRUN_STATE_DIR, PUBRUN_DEBUG, NO_COLOR,
     #      FORCE_COLOR, PUBRUN_COLOR, PUBRUN_ICONS, PUBRUN_ELAPSED_FORMAT,
     #      PUBRUN_GROUP_ARRAYS, PUBRUN_RESULTS_DIR, PUBRUN_PARENT_RUN_ID,
     #      PUBRUN_ALLOW_NESTED
    +#      (Import mode is chosen at import time by PUBRUN_RUN_MODE_OVERRIDE,
    +#      PUBRUN_IMPORT_MODE, and PUBRUN_AUTO_START.)
     #   3. Local project overrides (nearest ancestor .pubrun.toml over .config/pubrun/config.toml)
     #   4. User home defaults (~/.config/pubrun/config.toml)
     #   5. This default file.
    @@ -183,9 +185,11 @@ on_inactive_annotate = "ignore"
     # database connection strings, bearer tokens, and signing keys.
     sensitive_keys_regex = "(?i)(password|secret|token|api_key|key|auth|cred|private|conn_str|connection_string|database_url|dsn|signing|bearer)"

    -# How detected sensitive values are masked before writing to disk.
    +# How detected sensitive environment-variable values are masked before writing
    +# to disk. Applies to environment-variable values only; a sensitive
    +# command-line value always becomes [REDACTED].
     # Values:
    -#   "redacted" - Value replaced with a generic [REDACTED] marker (default).
    +#   "redacted" - Value replaced with a destructive redacted marker (default).
     #   "hashed"   - Value replaced with a SHA-256 hash, allowing change detection
     #                across runs without exposing the raw value.
     representation = "redacted"
    ```
    ```text
    === COMMENT-ONLY CHECK ===
    exit=1
    === PYTEST default_toml ===
    .                                                                        [100%]
    1 passed, 123 deselected in 0.55s
    === DASH CHECK docs/configuration.md ===
    exit=1
    === DASH CHECK src/pubrun/resources/default.toml ===
    exit=1
    === HEADING CHECK ===
    exit=1
    === SANITIZE PATHS ===
    exit=0
    ```
  - Result: pass

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

Execution begins only after a human approves this plan (`- Status: approved`). This assessment workflow does not execute the plan.

Execution contract:
1. Precondition: wait for human approval (`- Status: approved`). No blocking open questions exist.
2. Scope declaration: `- Scope-Paths:` declares the two paths this plan changes. If an out-of-scope edit proves necessary, make it and justify it at finalize (`--scope-reason <path>=<why>`); acknowledge any declared path left unmodified (`--scope-ack`).
3. Validation honesty: run every command in `## Required tests / validation` after the final edit and paste the actual output into each `V-*` item. Never claim a check passed without pasting its output.
4. Commit discipline: commit through `aw commit mwjvg3 -- docs/configuration.md src/pubrun/resources/default.toml`. Never use `git add -A` or raw `git commit`, and never push without explicit human instruction.
5. Lifecycle transition: the plan reaches `executed/` through `aw ipd finalize mwjvg3`, never a hand-run `git mv`. When a runner (`aw oc run` or `aw agy run`) drives execution, the runner finalizes; otherwise the executor runs it. Finalize only once every `E-*` is `performed`, every `V-*` is `pass`, and `aw ipd lint --phase pre-transition` reports `conforming`.
