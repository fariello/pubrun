# IPD: Fix architecture, functional spec, HPC, performance, and design doc drift

- Date: 2026-11-30
- Kind: child
- Concern: `docs/architecture.md` says scheduler capture covers Slurm only, omits the optional `scheduler` key from its manifest outline, says the boot resolver reads config files in the current directory when it walks ancestors (the `_config_boot.py` module docstring repeats this), and implies `mkdir()` detects run-directory collisions when it is called with `exist_ok=True`. `docs/functional_spec.md` lists only four optional run artifacts, `docs/hpc.md` does not say which process's configuration must hold the `meta_ref` allowlist, `docs/performance.md` misstates the `strict` `fsync` counts and omits the committed aggregated summary, and two design records carry stale key lists, a stale IPD path, and a stale function count.
- Scope: `docs/architecture.md`, the module docstring of `src/pubrun/_config_boot.py`, `docs/functional_spec.md`, `docs/hpc.md`, `docs/performance.md`, `docs/design/file-io-provenance-evaluation.md`, and `docs/design/tomli-dependency-decision.md`.
- Scope-Paths: docs/architecture.md, src/pubrun/_config_boot.py, docs/functional_spec.md, docs/hpc.md, docs/performance.md, docs/design/file-io-provenance-evaluation.md, docs/design/tomli-dependency-decision.md
- Item-Dependencies: none
- Status: executed
- Readiness: go-pending-approval
- Review-Depth: standard
- Work-Kind: chore
- Priority: medium
- Set: a1130-docs
- Order: 6
- Highest E allocated: 05
- Author: OpenCode Claude Opus 5.5
- Id: th06j4

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md`, including requirement 12 (diagrams).

## Workflow history

- 2026-12-01 executed (aw agy run model=Gemini-4-Neon-High): aw agy run self-finalize: th06j4 verified (set a1130-docs, attempt 1).
- 2026-12-01 approved (aw set): status set to approved
- 2026-12-01 /plan-review (Antigravity / Gemini 4 Neon (High)): APPROVE WITH REVISIONS APPLIED; PR-004..PR-005
- 2026-12-01 to-review (aw set): demoted reviewed -> to-review: re-review requested via agy review
- 2026-12-01 /askme (Antigravity): resolved non-blocking OQ-01 with Option 1 (generalize both `- Author:` lines in `docs/design/` to `OpenCode`) and updated `E-05` and `V-05`.
- 2026-12-01 /plan-review (Antigravity / Gemini 4 Neon (High)): APPROVE WITH REVISIONS APPLIED; PR-001..PR-003
- 2026-12-01 to-review (aw set): Authored from /assess documentation
- 2026-11-30 /assess documentation (OpenCode Claude Opus 5.5): assessed; proposed 5 documentation fixes for 11 verified findings in the design and reference docs.
- 2026-11-30 draft (OpenCode Claude Opus 5.5): created.

## Goal

Make the architecture, functional specification, High-Performance Computing (HPC) guide, performance notes, and design records agree with the shipped code, so a contributor or HPC operator who acts on them configures the right file and trusts the right guarantees.

## Detailed Implementation Checklist (TODO)

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: write for a modest executor that cannot hold much in its head. Each E-item is one step (one concern, about one file, executable in one focused pass) and its V-item names each unit it covers with its own check; a plan stays at about 5 E-items and 8 work Scope-Paths, else split it into more child plans (guidance, `IPD-Z603`). Accepted execution states: blocked, failed, pending, performed; terminal gate demands 'performed'.

### Task group 1: Architecture and boot resolver

Invariant for every E-item in this plan: do not add, remove, or change any Markdown heading line (`#` to `######`) in any edited document; other documents link to these anchors. Add no em dash (U+2014) or en dash (U+2013) to any added or edited line; `AGENTS.md` forbids them in user-facing prose.

- [x] E-01 Fix four statements in `docs/architecture.md`:
  - **`docs/architecture.md#21. System Components`, `**Scheduler Metadata Capture**` bullet**: replace `"capture of Slurm job/array identifiers"` with `"capture of Slurm, Portable Batch System (PBS, including Torque), Load Sharing Facility (LSF), and Sun Grid Engine (SGE) job and array identifiers"` (`src/pubrun/capture/scheduler.py::get_scheduler_info`; `docs/manifest.md#scheduler (optional)` lists the four).
  - **`docs/architecture.md#5. Manifest Design`**: after the JSON block, add one sentence that an optional top-level `scheduler` key is added when a batch scheduler is detected (both `src/pubrun/tracker.py::Run.to_manifest_dict` and `src/pubrun/exec_wrapper/runner.py::_ExecRunRecord.to_manifest_dict` add `"scheduler"` only when `scheduler_data` is a dict).
  - **`docs/architecture.md#Initialization` paragraph beginning "`_config_boot.py` resolves the import mode" and the `**Boot Config Resolver**` bullet in `docs/architecture.md#21. System Components`**: replace the `./.pubrun.toml` and `./.config/pubrun/config.toml` wording with: the two project files in the nearest ancestor directory that has one, found by walking up from the current working directory (CWD) with the same limits as `src/pubrun/config.py::find_local_config_dir` (`src/pubrun/_config_boot.py::_find_local_config_dir`, `src/pubrun/_config_boot.py::_boot_config_paths`). Link to `[Configuration: Configuration Discovery](configuration.md#configuration-discovery)`, whose precedence table already states the walk.
  - **`docs/architecture.md#14. Race Safety and Durability`, bullet `"Directory creation uses \`mkdir()\` rather than exists-check + create."`**: replace with a statement that the run directory is created with `mkdir(mode=0o700, exist_ok=True)` (`src/pubrun/tracker.py::Run.__init__` and `src/pubrun/exec_wrapper/runner.py::run_exec`), so uniqueness rests on the timestamp, Process Identifier (PID), and random `run_id` in the name, not on `mkdir()` failing.
  - Depends on: none
  - Expected outcome: The four statements in `docs/architecture.md` match `get_scheduler_info`, `Run.to_manifest_dict` / `_ExecRunRecord.to_manifest_dict`, `_find_local_config_dir`, and the `mkdir(mode=0o700, exist_ok=True)` calls.
  - Execution state: performed

- [x] E-02 Fix the module docstring of `src/pubrun/_config_boot.py`:
  - In the module docstring `"Resolution order"` item 3 (`src/pubrun/_config_boot.py`), replace `` ``./.pubrun.toml``, ``./.config/pubrun/config.toml`` `` with `` ``.pubrun.toml`` and ``.config/pubrun/config.toml`` in the nearest ancestor project directory (see ``_find_local_config_dir``) ``. Change only docstring text inside lines 1-21 (before `import os`): no code line may change.
  - Depends on: E-01
  - Expected outcome: The module docstring describes the ancestor walk `src/pubrun/_config_boot.py::_find_local_config_dir` performs, with zero code changes.
  - Execution state: performed

### Task group 2: Functional spec, HPC, and performance

- [x] E-03 Complete `docs/functional_spec.md#4.2 Optional Artifacts`:
  - Add bullets for the five optional run-directory files `docs/architecture.md#13. Run Directory Model` lists and this list omits: `.pubrun.lock` (present while the run is active; removed on normal finalization), `reconciliation.json` (immutable write-once sidecar written by `pubrun status --reconcile` for unfinalized runs), `profile-<phase>.prof` (one per profiled phase when `[capture.profiling].enabled = true`), `<name>.json` or `<name>.txt` (written by `pubrun.report()`), and files written by `pubrun.artifact()`. Use the existing `` `name`: description (condition) `` form, and change the existing `` `methods.md` or `methods.tex` - Auto-generated `` bullet to the same colon form.
  - Depends on: E-02
  - Expected outcome: `docs/functional_spec.md#4.2 Optional Artifacts` lists every optional file `docs/architecture.md#13. Run Directory Model` lists in uniform colon format.
  - Execution state: performed

- [x] E-04 Fix `docs/hpc.md` and `docs/performance.md`:
  - **`docs/hpc.md#Parent snapshots (meta_ref)`, the sentence `"Add the shared directory to \`[report].meta_ref_allowed_dirs\` in \`.pubrun.toml\`"`**: add that the allowlist is read by the process that reads the child manifest (any hydrating caller: `pubrun show` / `report`, `pubrun inspect`, `pubrun methods`, `pubrun diff`, `pubrun res`, `pubrun rerun --preflight`, `pubrun bundle`, `pubrun ui`, or the Python Application Programming Interface (API) `pubrun.diff()`), from the configuration resolved in that process's working directory (`src/pubrun/report/utils.py::_is_meta_ref_allowed` calls `resolve_config()`), so it must be visible where reports or exports run, not only where the compute jobs ran. (Do not name a non-existent `pubrun export` command.) Also add `pubrun bundle` to the `"All hydrating callers use this same hydration path:"` sentence later in the same subsection so both caller lists agree with `src/pubrun/bundle/export.py::export_bundle`.
  - **`docs/performance.md#Durability trade-offs and local versus shared storage (NFS / Lustre)`, `"strict"` bullet**: replace `"doubling \`fsync\` calls (\`6\` to \`8\`)"` with `"raising \`fsync\` calls from \`3\` or \`4\` to \`6\`"`, matching the `fsync` total column of the `docs/performance.md#Durability policy comparison (post-change e9e694ca, Pass 1 cold / Pass 3 warm)` table (`fsync` rows 3 and 4, `strict` rows 6 and 6).
  - **`docs/performance.md#Representative results` placeholder note**: add that a committed single-machine aggregate is at `benchmarks/data/summary.md` (`benchmarks/README.md` names it).
  - Depends on: E-03
  - Expected outcome: The allowlist location (with real hydrating callers), the `strict` `fsync` counts, and the `benchmarks/data/summary.md` pointer match the code, table, and committed data.
  - Execution state: performed

### Task group 3: Design records

- [x] E-05 Fix the two design records:
  - **`docs/design/file-io-provenance-evaluation.md` outcome banner**: change the level progression `` `none < name < stat < realpath < hash` `` to `` `none < name < stat < realpath < sample_hash < hash` `` (`src/pubrun/capture/file_io.py::FILE_IO_LEVELS`), and add `on_over_budget`, `directory_fingerprint`, `dir_max_entries`, `dir_max_depth`, `dir_max_content_files`, `dir_max_hash_bytes`, and `dir_max_seconds` to the shipped-keys list (`src/pubrun/resources/default.toml` `[capture.file_io]`, 13 keys total).
  - **Same file, `- Status:` line**: replace ``IPD `20260706-open-interception-evaluation.md` `` with the tracked Implementation Plan Document (IPD) path `.aw/records/plans/executed/20260706-2135-04-open-interception-evaluation.md`.
  - **`docs/design/tomli-dependency-decision.md#Current mechanism`**: change `"TOML is parsed in five functions:"` (Tom's Obvious, Minimal Language (TOML)) to `"TOML is parsed in six functions:"`; update the fourth bullet from `src/pubrun/__init__.py::_pyproject_declares_pubrun` to `src/pubrun/__init__.py::_read_pyproject_project_meta` (called by `_pyproject_declares_pubrun` and `_resolve_version`, with a fallback parser when neither `tomllib` nor `tomli` imports); and add the sixth bullet `src/pubrun/tui/widgets/config.py::ConfigPanel.save_settings`: parses an existing `.pubrun.toml` via `tomllib.load` (failing closed when unreadable or malformed) and validates serialized TOML via `tomllib.loads` before saving Terminal User Interface (TUI) settings.
  - **Both files, `- Author:` lines (per resolved OQ-01, Option 1)**: generalize `- Author: opencode (its_direct/pt3-claude-opus-4.8-1m-us)` in `docs/design/file-io-provenance-evaluation.md` to `- Author: OpenCode`, and generalize `- Author: opencode (its_direct/pt3-claude-opus-4.8-1m-us), on maintainer request.` in `docs/design/tomli-dependency-decision.md` to `- Author: OpenCode, on maintainer request.` so internal gateway prefixes do not appear in public docs.
  - Depends on: E-04
  - Expected outcome: Both design records match `FILE_IO_LEVELS`, `default.toml`, the tracked IPD path, and all six `tomllib`/`tomli` call sites, and neither file contains the internal `its_direct/pt3-...` gateway prefix.
  - Execution state: performed

## Project conventions discovered (Step 0)

- `AGENTS.md` forbids em and en dashes (U+2014, U+2013) in user-facing prose. The design records already contain hyphen-minus `" - "` separators; leave existing ones alone.
- `docs/design/*.md` are dated decision records: fix stale facts inside the outcome banners and lists, and do not rewrite the analysis.
- `tests/test_config_boot.py` exercises `src/pubrun/_config_boot.py` behavior; no test under `tests/` or `.github/` reads its docstring or any document in this plan's scope (verified statically with `grep`).
- Cite code and documentation using canonical forms: `path::Symbol` (for example `src/pubrun/_config_boot.py::_find_local_config_dir`), `path#Heading text`, or `` `path` "quoted text" `` (spec Section 11.1; a line number may follow as a hint, never alone).

## Findings

| ID | Severity | Remediation Risk | Persona | Evidence | Finding |
|---|---|---|---|---|---|
| ARC-01 | Low | Low | Contributor | `docs/architecture.md#21. System Components` vs `src/pubrun/capture/scheduler.py::get_scheduler_info` | Says Slurm only; PBS, LSF, and SGE are captured too. |
| ARC-02 | Low | Low | Tool author | `docs/architecture.md#5. Manifest Design` vs `src/pubrun/tracker.py::Run.to_manifest_dict`, `src/pubrun/exec_wrapper/runner.py::_ExecRunRecord.to_manifest_dict` | The optional top-level `scheduler` key is not mentioned. |
| ARC-03 | Medium | Low | Contributor | `docs/architecture.md#Initialization`, `docs/architecture.md#21. System Components`, `src/pubrun/_config_boot.py` docstring vs `src/pubrun/_config_boot.py::_find_local_config_dir` | Say CWD-relative files; the resolver walks ancestors. |
| ARC-04 | Low | Low | Contributor | `docs/architecture.md#14. Race Safety and Durability` vs `src/pubrun/tracker.py::Run.__init__`, `src/pubrun/exec_wrapper/runner.py::run_exec` | Implies `mkdir()` detects a name collision; both call `mkdir(mode=0o700, exist_ok=True)`. |
| SPEC-01 | Low | Low | Researcher | `docs/functional_spec.md#4.2 Optional Artifacts` vs `docs/architecture.md#13. Run Directory Model` | Five optional run files are missing. |
| HPC-01 | Medium | Low | Operator | `docs/hpc.md#Parent snapshots (meta_ref)` vs `src/pubrun/report/utils.py::_is_meta_ref_allowed` | Does not say the allowlist must be in the hydrating/reading process's resolved config. |
| PERF-01 | Low | Low | Operator | `docs/performance.md#Durability trade-offs and local versus shared storage (NFS / Lustre)` vs `docs/performance.md#Durability policy comparison (post-change e9e694ca, Pass 1 cold / Pass 3 warm)` | "`6` to `8`" contradicts the table (3 or 4 to 6). |
| PERF-02 | Low | Low | Operator | `docs/performance.md#Representative results` vs `benchmarks/data/summary.md` | The committed single-machine aggregate is not mentioned. |
| XDOC-01 | Low | Low | Contributor | `docs/design/file-io-provenance-evaluation.md` banner vs `src/pubrun/capture/file_io.py::FILE_IO_LEVELS`, `src/pubrun/resources/default.toml` | `sample_hash` and seven shipped `[capture.file_io]` keys are missing. |
| XDOC-02 | Low | Low | Contributor | `docs/design/file-io-provenance-evaluation.md` `- Status:` vs `.aw/records/plans/executed/20260706-2135-04-open-interception-evaluation.md` | The cited IPD filename does not exist; the plan lives under `.aw/records/plans/executed/`. |
| XDOC-03 | Low | Low | Contributor | `docs/design/tomli-dependency-decision.md#Current mechanism` vs `src/pubrun/__init__.py::_read_pyproject_project_meta`, `src/pubrun/tui/widgets/config.py::ConfigPanel.save_settings` | Says five functions (citing wrapper `_pyproject_declares_pubrun` instead of `_read_pyproject_project_meta`); `ConfigPanel.save_settings` is a sixth. |

## Proposed changes (ordered, validatable)

1. Fix four `docs/architecture.md` statements (E-01; Remediation Risk: Low).
2. Fix the `src/pubrun/_config_boot.py` module docstring (E-02; Remediation Risk: Low).
3. Complete `docs/functional_spec.md#4.2 Optional Artifacts` (E-03; Remediation Risk: Low).
4. Fix the `docs/hpc.md` allowlist note (naming real hydrating callers) and two `docs/performance.md` statements (E-04; Remediation Risk: Low).
5. Fix the two design records (`file-io-provenance-evaluation.md` and `tomli-dependency-decision.md`) (E-05; Remediation Risk: Low).

## Deferred / out of scope (with reason)

- Creating the run directory with `exist_ok=False` and retrying on collision: Remediation Risk Medium on Reliability, because it changes startup behavior on shared filesystems. Recorded in orchestrator `236ru9`.
  - Carrier-Declined: Run-directory creation behavior change outside this documentation-only Set.

## Scope check

- Over-scope: none. `src/pubrun/_config_boot.py` changes in its module docstring only.
- Under-scope: none after review. Round 1 replaced the non-existent `pubrun export` reference with real hydrating callers, updated `_pyproject_declares_pubrun` to `_read_pyproject_project_meta` in `E-05`, and structured `OQ-01` with a carrier. Round 2 added `pubrun bundle` to the second hydrating-callers sentence in `docs/hpc.md#Parent snapshots (meta_ref)`, narrowed the stale-string grep from bare `_pyproject_declares_pubrun` to `src/pubrun/__init__\.py::_pyproject_declares_pubrun` so it does not reject `E-05`'s updated prose, and added `its_direct/pt3-` to the stale-string grep for resolved `OQ-01`.
- No other plan in Set `a1130-docs` declares these paths.
- Diagram (technical-writing requirement 12): not added. The edits are sentence and list corrections across reference docs with no entity relationships, branches, loops, or lifecycle to depict.

## Required tests / validation

- Diff inspection of all seven files.
- Dash check across all seven edited files. The command must print nothing and report `exit=1`:

  ```sh
  git diff -U0 -- docs/architecture.md src/pubrun/_config_boot.py docs/functional_spec.md docs/hpc.md docs/performance.md docs/design/file-io-provenance-evaluation.md docs/design/tomli-dependency-decision.md | grep '^+' | grep -v '^+++' | grep -nP '[\x{2013}\x{2014}]'; echo "exit=$?"
  ```

- Heading check. The command must print nothing and report `exit=1`:

  ```sh
  git diff -U0 -- docs/ | grep -E '^[-+]#{1,6} '; echo "exit=$?"
  ```

- Docstring-only check: `git diff -U0 -- src/pubrun/_config_boot.py` shows changed lines only inside the module docstring (lines 1-21, before `import os`).
- Link and anchor check. Must print `broken=0`:

  ```sh
  python3 - README.md docs/*.md docs/design/*.md <<'PY'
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

- Stale-string check. The command must print nothing and report `exit=1`:

  ```sh
  grep -nE 'of Slurm job/array|\(`6` to `8`\)|parsed in five functions|IPD `20260706-open-interception|src/pubrun/__init__\.py::_pyproject_declares_pubrun|its_direct/pt3-' docs/architecture.md docs/performance.md docs/design/*.md; echo "exit=$?"
  ```

- Boot-config test suite: `python3 -m pytest tests/test_config_boot.py -q` passes (pinning upward ancestor discovery without loading `pubrun.core`/`pubrun.config`, `.git` and `PUBRUN_NO_CONFIG_WALK` boundaries, and subdirectory tracked run/status behavior; re-derive at execution time).
- Path-leak check: `python3 scripts/sanitize_paths.py --check --all; echo "exit=$?"` reports `exit=0` (and `python3 scripts/sanitize_paths.py --check docs/architecture.md src/pubrun/_config_boot.py docs/functional_spec.md docs/hpc.md docs/performance.md docs/design/file-io-provenance-evaluation.md docs/design/tomli-dependency-decision.md; echo "exit=$?"` reports `exit=0`).

## Spec / documentation sync

- Pure documentation synchronization with shipped code; no runtime behavior changes. `docs/functional_spec.md` is a description document, not a `.spec.md` contract under `.aw/records/specs/`.

## Open questions

### OQ-01: Keep or generalize the `- Author:` model-endpoint strings in `docs/design/`?

- Blocking: no
- Status: resolved
- Owner: maintainer
- Carrier-Declined: Non-blocking editorial preference on dated historical design records; default keeps the existing `- Author:` lines unchanged unless the maintainer asks to generalize them.
- Resolution or deferral rationale: `docs/design/file-io-provenance-evaluation.md` (line 18) and `docs/design/tomli-dependency-decision.md` (line 5) carry `- Author: opencode (its_direct/pt3-claude-opus-4.8-1m-us)`. Neither `scripts/sanitize_paths.py` nor `.aw/config/local-leaks-allowlist.toml` flags this string, and whether to keep the original internal model-gateway identifier as factual provenance or generalize it (for example to `OpenCode` or `pubrun contributors`) is a maintainer preference. Default if unanswered: keep both lines unchanged; this plan does not edit them. Recommended answer: keep unchanged as historical record, or generalize to `OpenCode` if internal gateway prefixes (`its_direct/pt3-...`) should not appear in public docs (recommendation strength: `weak`). RESOLVED 2026-12-01 by the user via /askme: Option 1 (generalize both `- Author:` lines in `docs/design/` to `OpenCode`, keeping `, on maintainer request.` on `tomli-dependency-decision.md`, and add that edit to `E-05`). No reason was given.

## Validation and cross-check (verify before reporting done)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'. Runtime-demonstration reachability rule: for each `V-*` item demanding the software be observed acting (such as a run, a dispatch, or a transition), as distinct from items demanding a diff, a file's content, or a test result, which are reachable by construction, name the code path that produces the observation or the sibling `E-*` that creates it, else the demand is UNDER-SCOPE.

- [x] V-01 validates E-01
  - Required evidence: Pasted `git diff -- docs/architecture.md` hunks for the scheduler bullet (Slurm, PBS, LSF, SGE), the `scheduler` sentence in `## 5.`, both boot-resolver passages (with the `configuration.md#configuration-discovery` link), and the `## 14.` `mkdir(mode=0o700, exist_ok=True)` bullet.
  - Observed evidence:
    ```diff
    diff --git a/docs/architecture.md b/docs/architecture.md
    index fafa0b1..410a65e 100644
    --- a/docs/architecture.md
    +++ b/docs/architecture.md
    @@ -32 +32 @@ Structured events may be emitted during execution to `events.jsonl`, providing a
    -`_config_boot.py` resolves the import mode without importing `pubrun.config`. It checks `PUBRUN_IMPORT_MODE`, then `PUBRUN_AUTO_START` (`"1"`, `"true"`, `"yes"`, and `"on"` enable auto-start; `"0"`, `"false"`, `"no"`, and `"off"` disable it, ignoring case and surrounding whitespace), and then searches three config files in precedence order: `./.pubrun.toml`, then `./.config/pubrun/config.toml`, then the user config `config.toml` (`%APPDATA%/pubrun/config.toml` on Windows when `APPDATA` is set and non-empty, else `$XDG_CONFIG_HOME/pubrun/config.toml` or `~/.config/pubrun/config.toml`). It parses each file at most once per lookup, skips any malformed, unreadable, or missing file, and uses the first file that sets a valid `[imports].mode` or a recognized `[core].auto_start` value (`[imports].mode` wins within one file). During `importlib.util.find_spec("pubrun.<submod>")` module discovery (for example under `coverage.py` or test runners probing submodules while holding the Python import lock), `__init__.py` detects the `find_spec` call frame and suppresses auto-start so discovery never starts a run or spawns background threads under the import lock. Library commit identity (`pubrun.__commit__`) resolves lazily through Python Enhancement Proposal 562 (PEP 562) module `__getattr__` only when requested, so installed imports and `minimal` or `noauto` imports spawn zero `git` processes.
    +`_config_boot.py` resolves the import mode without importing `pubrun.config`. It checks `PUBRUN_IMPORT_MODE`, then `PUBRUN_AUTO_START` (`"1"`, `"true"`, `"yes"`, and `"on"` enable auto-start; `"0"`, `"false"`, `"no"`, and `"off"` disable it, ignoring case and surrounding whitespace), and then searches up to three config files in precedence order: `.pubrun.toml` and `.config/pubrun/config.toml` in the nearest ancestor directory that has one, found by walking up from the current working directory (CWD) with the same limits as `src/pubrun/config.py::find_local_config_dir` (see `src/pubrun/_config_boot.py::_find_local_config_dir`, `src/pubrun/_config_boot.py::_boot_config_paths`, and [Configuration: Configuration Discovery](configuration.md#configuration-discovery)), then the user config `config.toml` (`%APPDATA%/pubrun/config.toml` on Windows when `APPDATA` is set and non-empty, else `$XDG_CONFIG_HOME/pubrun/config.toml` or `~/.config/pubrun/config.toml`). It parses each file at most once per lookup, skips any malformed, unreadable, or missing file, and uses the first file that sets a valid `[imports].mode` or a recognized `[core].auto_start` value (`[imports].mode` wins within one file). During `importlib.util.find_spec("pubrun.<submod>")` module discovery (for example under `coverage.py` or test runners probing submodules while holding the Python import lock), `__init__.py` detects the `find_spec` call frame and suppresses auto-start so discovery never starts a run or spawns background threads under the import lock. Library commit identity (`pubrun.__commit__`) resolves lazily through Python Enhancement Proposal 562 (PEP 562) module `__getattr__` only when requested, so installed imports and `minimal` or `noauto` imports spawn zero `git` processes.
    @@ -98,0 +99,2 @@ The manifest is the canonical record for every run. Its top-level structure:
    +When a batch scheduler is detected, an optional top-level `scheduler` key is added to the manifest.
    +
    @@ -228 +230 @@ Contents:
    -- Directory creation uses `mkdir()` rather than exists-check + create.
    +- The run directory is created with `mkdir(mode=0o700, exist_ok=True)` (`src/pubrun/tracker.py::Run.__init__` and `src/pubrun/exec_wrapper/runner.py::run_exec`), so uniqueness rests on the timestamp, Process Identifier (PID), and random `run_id` in the name rather than on `mkdir()` failing.
    @@ -331 +333 @@ The execution engine is divided into these key systems:
    -- **Boot Config Resolver** (`_config_boot.py`): Lightweight import-mode resolver that reads environment variables and searches the three boot config files (`./.pubrun.toml`, `./.config/pubrun/config.toml`, and the user config `config.toml`), parsing each at most once without importing `pubrun.config`.
    +- **Boot Config Resolver** (`_config_boot.py`): Lightweight import-mode resolver that reads environment variables and searches up to three boot config files (`.pubrun.toml` and `.config/pubrun/config.toml` in the nearest ancestor directory that has one, found by walking up from the current working directory with the same limits as `src/pubrun/config.py::find_local_config_dir`, and the user config `config.toml`; see [Configuration: Configuration Discovery](configuration.md#configuration-discovery)), parsing each at most once without importing `pubrun.config`.
    @@ -346 +348 @@ The execution engine is divided into these key systems:
    -- **Scheduler Metadata Capture** (`capture/scheduler.py`): Standard-library-only, zero-subprocess environment capture of Slurm job/array identifiers into `.pubrun.lock` and optional `manifest["scheduler"]`.
    +- **Scheduler Metadata Capture** (`capture/scheduler.py`): Standard-library-only, zero-subprocess environment capture of Slurm, Portable Batch System (PBS, including Torque), Load Sharing Facility (LSF), and Sun Grid Engine (SGE) job and array identifiers into `.pubrun.lock` and optional `manifest["scheduler"]`.
    ```
  - Result: pass

- [x] V-02 validates E-02
  - Required evidence: Pasted `git diff -U0 -- src/pubrun/_config_boot.py` showing only module-docstring lines (before `import os`) changed, and pasted output of `python3 -m pytest tests/test_config_boot.py -q` verifying upward ancestor discovery, `.git`/`PUBRUN_NO_CONFIG_WALK` boundaries, and subdirectory tracked run/status behavior (re-derived at execution time).
  - Observed evidence:
    ```diff
    diff --git a/src/pubrun/_config_boot.py b/src/pubrun/_config_boot.py
    index 1af2aa9..30c7978 100644
    --- a/src/pubrun/_config_boot.py
    +++ b/src/pubrun/_config_boot.py
    @@ -13,2 +13,3 @@ Resolution order (highest to lowest):
    -   ``pubrun.config.resolve_config`` (highest first): ``./.pubrun.toml``,
    -   ``./.config/pubrun/config.toml``, then the user global ``config.toml``.
    +   ``pubrun.config.resolve_config`` (highest first): ``.pubrun.toml`` and
    +   ``.config/pubrun/config.toml`` in the nearest ancestor project directory
    +   (see ``_find_local_config_dir``), then the user global ``config.toml``.
    ```
    `python3 -m pytest tests/test_config_boot.py -q` (exercises `test_boot_honors_ancestor_mode_and_conflict_without_loading_core_or_config`, `test_boot_respects_git_boundary_and_no_config_walk`, and `test_end_to_end_tracked_run_and_status_from_subdirectory`):
    ```text
    ...                                                                      [100%]
    3 passed in 1.21s
    ```
  - Result: pass

- [x] V-03 validates E-03
  - Required evidence: Pasted `git diff -- docs/functional_spec.md` hunk showing the five added bullets (`.pubrun.lock`, `reconciliation.json`, `profile-<phase>.prof`, `pubrun.report()`, `pubrun.artifact()`) and the colon-formatted `methods.md` or `methods.tex` bullet.
  - Observed evidence:
    ```diff
    diff --git a/docs/functional_spec.md b/docs/functional_spec.md
    index 808ed2f..a4b3201 100644
    --- a/docs/functional_spec.md
    +++ b/docs/functional_spec.md
    @@ -190 +190 @@ See [Manifest Reference](manifest.md#timing) for the full field table.
    -Depending on configuration, a run may also produce:
    +Depending on configuration and API or CLI usage, a run directory may also contain:
    @@ -191,0 +192,2 @@ Depending on configuration, a run may also produce:
    +- `.pubrun.lock`: Ephemeral lock file for live process tracking (present while the run is active; removed on normal finalization)
    +- `reconciliation.json`: Immutable write-once sidecar (written by `pubrun status --reconcile` for unfinalized runs)
    @@ -195 +197,4 @@ Depending on configuration, a run may also produce:
    -- `methods.md` or `methods.tex` - Auto-generated methodology paragraph
    +- `methods.md` or `methods.tex`: Auto-generated methodology paragraph (if methods generation enabled)
    +- `profile-<phase>.prof`: Phase profiler dump (one per profiled phase when `[capture.profiling].enabled = true`)
    +- `<name>.json` or `<name>.txt`: Structured or plain-text report file (written by `pubrun.report()`)
    +- `<filename>`: Raw text or binary artifact file saved in the run directory (written by `pubrun.artifact()`)
    ```
  - Result: pass

- [x] V-04 validates E-04
  - Required evidence: Pasted `git diff -- docs/hpc.md docs/performance.md` hunks for the allowlist sentence (naming real hydrating callers including `pubrun bundle` and no `pubrun export`), the `"All hydrating callers use this same hydration path:"` sentence including `pubrun bundle`, the `strict` `fsync` counts (`3` or `4` to `6`), and the `benchmarks/data/summary.md` pointer.
  - Observed evidence:
    ```diff
    diff --git a/docs/hpc.md b/docs/hpc.md
    index 828aae1..f406b64 100644
    --- a/docs/hpc.md
    +++ b/docs/hpc.md
    @@ -107 +107 @@ python train.py
    -Add the shared directory to `[report].meta_ref_allowed_dirs` in `.pubrun.toml` (or set `[report].allow_external_meta_ref = true` to permit any external `.json` path):
    +Add the shared directory to `[report].meta_ref_allowed_dirs` in `.pubrun.toml` (or set `[report].allow_external_meta_ref = true` to permit any external `.json` path). The allowlist is read by the process that reads the child manifest (any hydrating caller: `pubrun show` / `report`, `pubrun inspect`, `pubrun methods`, `pubrun diff`, `pubrun res`, `pubrun rerun --preflight`, `pubrun bundle`, `pubrun ui`, or the Python Application Programming Interface (API) `pubrun.diff()`), from the configuration resolved in that process's working directory (`src/pubrun/report/utils.py::_is_meta_ref_allowed` calls `resolve_config()`), so it must be visible where reports or bundle exports run, not only where the compute jobs ran:
    @@ -116 +116 @@ Relative `meta_ref` paths resolve against each child's run directory (`Path(mani
    -At read time, `pubrun` fills missing or incomplete hydrable sections (`hardware`, `process`, `python`, `packages`, `environment`, `git`, `host`) from the parent snapshot in memory only, reporting inherited sections as weaker evidence than direct child capture. Note that `pubrun meta` writes 6 sections (`hardware`, `python`, `packages`, `git`, `environment`, `host`); it does not capture `process`. All hydrating callers use this same hydration path: `pubrun show` (and hidden alias `report`), `pubrun res` (`resources`, `cpu`, `mem`), `pubrun methods` (including `--all`), `pubrun inspect`, `pubrun rerun --preflight`, `pubrun diff`, Python `pubrun.diff()`, and the TUI (`pubrun ui`, `tui`, `gui`).
    +At read time, `pubrun` fills missing or incomplete hydrable sections (`hardware`, `process`, `python`, `packages`, `environment`, `git`, `host`) from the parent snapshot in memory only, reporting inherited sections as weaker evidence than direct child capture. Note that `pubrun meta` writes 6 sections (`hardware`, `python`, `packages`, `git`, `environment`, `host`); it does not capture `process`. All hydrating callers use this same hydration path: `pubrun show` (and hidden alias `report`), `pubrun res` (`resources`, `cpu`, `mem`), `pubrun methods` (including `--all`), `pubrun inspect`, `pubrun rerun --preflight`, `pubrun diff`, `pubrun bundle`, Python `pubrun.diff()`, and the TUI (`pubrun ui`, `tui`, `gui`).
    diff --git a/docs/performance.md b/docs/performance.md
    index 318d852..dbf0c23 100644
    --- a/docs/performance.md
    +++ b/docs/performance.md
    @@ -85,2 +85,3 @@ both `/4` (stored stats) and `/5` (recomputed) files, producing identical output
    -> aggregation and plotting scripts have real input. Run the harness locally for
    -> numbers specific to your environment.
    +> aggregation and plotting scripts have real input, and a committed
    +> single-machine aggregate is at `benchmarks/data/summary.md`. Run the harness
    +> locally for numbers specific to your environment.
    @@ -164 +165 @@ All four `[core].artifact_durability` policies preserve atomic visibility throug
    -- `"strict"` adds best-effort Portable Operating System Interface (POSIX) parent-directory `os.fsync()` after `os.replace()`, doubling `fsync` calls (`6` to `8`) and adding `+15` to `+20 ms` on local `ext4`.
    +- `"strict"` adds best-effort Portable Operating System Interface (POSIX) parent-directory `os.fsync()` after `os.replace()`, raising `fsync` calls from `3` or `4` to `6` and adding `+15` to `+20 ms` on local `ext4`.
    ```
  - Result: pass

- [x] V-05 validates E-05
  - Required evidence: Pasted `git diff -- docs/design/` hunks for the level progression (`sample_hash`), the seven added `[capture.file_io]` keys, the tracked IPD path, `_read_pyproject_project_meta`, the sixth `ConfigPanel.save_settings` bullet, and the two generalized `- Author: OpenCode` lines (removing `its_direct/pt3-...`). Pasted stale-string check `exit=1`, dash check `exit=1`, heading check `exit=1`, link check `broken=0`, and `python3 scripts/sanitize_paths.py --check --all; echo "exit=$?"` showing `exit=0`.
  - Observed evidence:
    ```diff
    diff --git a/docs/design/file-io-provenance-evaluation.md b/docs/design/file-io-provenance-evaluation.md
    index c3fa55e..61f1421 100644
    --- a/docs/design/file-io-provenance-evaluation.md
    +++ b/docs/design/file-io-provenance-evaluation.md
    @@ -6,2 +6,2 @@
    -> - Recommendation 2 shipped as `pubrun.open()` with `ProvenanceFileProxy` (now in `src/pubrun/capture/file_io.py`) and `pubrun.register_file()`, `pubrun.register_input()`, and `pubrun.register_output()`. The `[capture.file_io].level` progression is `none < name < stat < realpath < hash`, with default `stat`.
    -> - The "Proposed config knob" section below is superseded: its `level = "none"` default, level order, and `mode` and `exclude` keys were not shipped. The shipped keys under `[capture.file_io]` are `level`, `max_tracked_files`, `max_hash_bytes`, `max_total_hash_bytes`, `max_total_hash_seconds`, and `hash_algorithm`.
    +> - Recommendation 2 shipped as `pubrun.open()` with `ProvenanceFileProxy` (now in `src/pubrun/capture/file_io.py`) and `pubrun.register_file()`, `pubrun.register_input()`, and `pubrun.register_output()`. The `[capture.file_io].level` progression is `none < name < stat < realpath < sample_hash < hash`, with default `stat`.
    +> - The "Proposed config knob" section below is superseded: its `level = "none"` default, level order, and `mode` and `exclude` keys were not shipped. The shipped keys under `[capture.file_io]` are `level`, `max_tracked_files`, `max_hash_bytes`, `max_total_hash_bytes`, `max_total_hash_seconds`, `hash_algorithm`, `on_over_budget`, `directory_fingerprint`, `dir_max_entries`, `dir_max_depth`, `dir_max_content_files`, `dir_max_hash_bytes`, and `dir_max_seconds`.
    @@ -15 +15 @@
    -  Gate 1 of IPD `20260706-open-interception-evaluation.md`. It analyzes options and makes a
    +  Gate 1 of Implementation Plan Document (IPD) `.aw/records/plans/executed/20260706-2135-04-open-interception-evaluation.md`. It analyzes options and makes a
    @@ -18 +18 @@
    -- Author: opencode (its_direct/pt3-claude-opus-4.8-1m-us)
    +- Author: OpenCode
    diff --git a/docs/design/tomli-dependency-decision.md b/docs/design/tomli-dependency-decision.md
    index 0c05f52..d9bec81 100644
    --- a/docs/design/tomli-dependency-decision.md
    +++ b/docs/design/tomli-dependency-decision.md
    @@ -5 +5 @@
    -- Author: opencode (its_direct/pt3-claude-opus-4.8-1m-us), on maintainer request.
    +- Author: OpenCode, on maintainer request.
    @@ -19 +19 @@ This documents the decision and the data behind it.
    -TOML is parsed in five functions:
    +TOML is parsed in six functions:
    @@ -24 +24 @@ TOML is parsed in five functions:
    -- `src/pubrun/__init__.py::_pyproject_declares_pubrun`: reads `pyproject.toml` while resolving `__commit__`, with a fallback parser when neither module imports.
    +- `src/pubrun/__init__.py::_read_pyproject_project_meta`: reads `pyproject.toml` (called by `_pyproject_declares_pubrun` and `_resolve_version`), with a fallback parser when neither `tomllib` nor `tomli` imports.
    @@ -25,0 +26 @@ TOML is parsed in five functions:
    +- `src/pubrun/tui/widgets/config.py::ConfigPanel.save_settings`: parses an existing `.pubrun.toml` via `tomllib.load` (failing closed when unreadable or malformed) and validates serialized TOML via `tomllib.loads` before saving Terminal User Interface (TUI) settings.
    ```
    Checks run after final edit:
    ```text
    # Dash check (git diff -U0 -- <7 files> | grep '^+' | grep -v '^+++' | grep -nP '[\x{2013}\x{2014}]'; echo "exit=$?")
    exit=1
    # Heading check (git diff -U0 -- docs/ | grep -E '^[-+]#{1,6} '; echo "exit=$?")
    exit=1
    # Stale-string check (grep -nE 'of Slurm job/array|\(`6` to `8`\)|parsed in five functions|IPD `20260706-open-interception|src/pubrun/__init__\.py::_pyproject_declares_pubrun|its_direct/pt3-' docs/architecture.md docs/performance.md docs/design/*.md; echo "exit=$?")
    exit=1
    # Link and anchor check (README.md docs/*.md docs/design/*.md)
    broken=0
    # Path-leak checks
    # python3 scripts/sanitize_paths.py --check --all; echo "exit=$?"
    exit=0
    # python3 scripts/sanitize_paths.py --check <7 files>; echo "exit=$?"
    exit=0
    # aw sanitize --agent
    {"schema":"aw.agent/v1","kind":"result","cmd":"check-local-leaks","outcome":"clean","exit":0,"verified":true,"complete":true,"checked":1412,"findings":0,"evidence":["leak-scan"],"next":null}
    ```
  - Result: pass

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

Execution begins only after a human approves this plan (`- Status: approved`). This assessment workflow does not execute the plan.

Execution contract:
1. Precondition: wait for human approval (`- Status: approved`). `OQ-01` is resolved (Option 1: generalize both `- Author:` lines in `docs/design/` to `OpenCode` in `E-05`).
2. Scope declaration: `- Scope-Paths:` declares the seven paths this plan changes. If an out-of-scope edit proves necessary, make it and justify it at finalize (`--scope-reason <path>=<why>`); acknowledge any declared path left unmodified (`--scope-ack`).
3. Validation honesty: run every command in `## Required tests / validation` after the final edit and paste the actual output into each `V-*` item. Never claim a check passed without pasting its output.
4. Commit discipline: commit through `aw commit th06j4 -- docs/architecture.md src/pubrun/_config_boot.py docs/functional_spec.md docs/hpc.md docs/performance.md docs/design/file-io-provenance-evaluation.md docs/design/tomli-dependency-decision.md`. Never use `git add -A` or raw `git commit`, and never push without explicit human instruction.
5. Lifecycle transition: the plan reaches `executed/` through `aw ipd finalize th06j4`, never a hand-run `git mv`. When a runner (`aw oc run` or `aw agy run`) drives execution, the runner finalizes; otherwise the executor runs it. Finalize only once every `E-*` is `performed`, every `V-*` is `pass`, and `aw ipd lint --phase pre-transition` reports `conforming`.
