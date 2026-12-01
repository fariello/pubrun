# IPD: Fix architecture, functional spec, HPC, performance, and design doc drift

- Date: 2026-11-30
- Kind: child
- Concern: `docs/architecture.md` says scheduler capture covers Slurm only, omits the optional `scheduler` key from its manifest outline, says the boot resolver reads config files in the current directory when it walks ancestors (the `_config_boot.py` module docstring repeats this), and implies `mkdir()` detects run-directory collisions when it is called with `exist_ok=True`. `docs/functional_spec.md` lists only four optional run artifacts, `docs/hpc.md` does not say which process's configuration must hold the `meta_ref` allowlist, `docs/performance.md` misstates the `strict` `fsync` counts and omits the committed aggregated summary, and two design records carry stale key lists, a stale IPD path, and a stale function count.
- Scope: `docs/architecture.md`, the module docstring of `src/pubrun/_config_boot.py`, `docs/functional_spec.md`, `docs/hpc.md`, `docs/performance.md`, `docs/design/file-io-provenance-evaluation.md`, and `docs/design/tomli-dependency-decision.md`.
- Scope-Paths: docs/architecture.md, src/pubrun/_config_boot.py, docs/functional_spec.md, docs/hpc.md, docs/performance.md, docs/design/file-io-provenance-evaluation.md, docs/design/tomli-dependency-decision.md
- Item-Dependencies: none
- Status: to-review
- Work-Kind: chore
- Priority: medium
- Set: a1130-docs
- Order: 6
- Highest E allocated: 05
- Author: OpenCode Claude Opus 5.5
- Id: th06j4

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md` (`.agents/workflows/technical-writing/technical-writing.md` in a legacy-layout install), including requirement 12 (diagrams).

## Workflow history

- 2026-12-01 to-review (aw set): Authored from /assess documentation
- 2026-11-30 /assess documentation (OpenCode Claude Opus 5.5): assessed; proposed 5 documentation fixes for 11 verified findings in the design and reference docs.
- 2026-11-30 draft (OpenCode Claude Opus 5.5): created.

## Goal

Make the architecture, functional specification, HPC guide, performance notes, and design records agree with the shipped code, so a contributor or HPC operator who acts on them configures the right file and trusts the right guarantees.

## Detailed Implementation Checklist (TODO)

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: write for a modest executor that cannot hold much in its head. Each E-item is one step (one concern, about one file, executable in one focused pass) and its V-item names each unit it covers with its own check; a plan stays at about 5 E-items and 8 work Scope-Paths, else split it into more child plans (guidance, `IPD-Z603`). Accepted execution states: blocked, failed, pending, performed; terminal gate demands 'performed'.

### Task group 1: Architecture and boot resolver

Invariant for every E-item in this plan: do not add, remove, or change any Markdown heading line (`#` to `######`) in any edited document; other documents link to these anchors. Add no em dash (U+2014) or en dash (U+2013) to any added or edited line; `AGENTS.md` forbids them in user-facing prose.

- [ ] E-01 Fix four statements in `docs/architecture.md`:
  - **`## 21. System Components`, `**Scheduler Metadata Capture**` bullet**: replace "capture of Slurm job/array identifiers" with "capture of Slurm, PBS, LSF, and SGE job and array identifiers" (`src/pubrun/capture/scheduler.py`; `docs/manifest.md` `## \`scheduler\` (optional)` lists the four).
  - **`## 5. Manifest Design`**: after the JSON block, add one sentence that an optional top-level `scheduler` key is added when a batch scheduler is detected (observed: a run with no scheduler variables writes exactly the 24 keys shown, and `_ExecRunRecord.to_manifest_dict` adds `scheduler` only when `scheduler_data` is a dict).
  - **`### Initialization` paragraph beginning "`_config_boot.py` resolves the import mode" and the `**Boot Config Resolver**` bullet in `## 21.`**: replace the `./.pubrun.toml` and `./.config/pubrun/config.toml` wording with: the two project files in the nearest ancestor directory that has one, found by walking up from the current directory with the same limits as `pubrun.config.find_local_config_dir` (`src/pubrun/_config_boot.py::_find_local_config_dir`, `_boot_config_paths`). `docs/configuration.md` row 3 of its precedence table already states the walk; link to it.
  - **`## 14. Race Safety and Durability`, bullet "Directory creation uses `mkdir()` rather than exists-check + create."**: replace with a statement that the run directory is created with `mkdir(mode=0o700, exist_ok=True)` (`src/pubrun/tracker.py`, `Run` startup), so uniqueness rests on the timestamp, PID, and random `run_id` in the name, not on `mkdir()` failing.
  - Depends on: none
  - Expected outcome: The four statements match `scheduler.py`, the observed key set, `_find_local_config_dir`, and the `mkdir` call.
  - Execution state: pending

- [ ] E-02 Fix the module docstring of `src/pubrun/_config_boot.py`:
  - In "Resolution order", item 3, replace "``./.pubrun.toml``, ``./.config/pubrun/config.toml``" with "``.pubrun.toml`` and ``.config/pubrun/config.toml`` in the nearest ancestor project directory (see ``_find_local_config_dir``)". Change only docstring text: no code line may change.
  - Depends on: E-01
  - Expected outcome: The docstring describes the ancestor walk the module performs.
  - Execution state: pending

### Task group 2: Functional spec, HPC, and performance

- [ ] E-03 Complete `docs/functional_spec.md` `### 4.2 Optional Artifacts`:
  - Add bullets for the optional run-directory files `docs/architecture.md` `## 13. Run Directory Model` lists and this list omits: `.pubrun.lock` (present while the run is active), `reconciliation.json` (written by `pubrun status --reconcile`), `profile-<phase>.prof` (one per profiled phase), files written by `pubrun.report()`, and files written by `pubrun.artifact()`. Use the existing "`name`: description (condition)" form, and change the existing "`methods.md` or `methods.tex` - Auto-generated" bullet to the same colon form.
  - Depends on: E-02
  - Expected outcome: `### 4.2` lists every optional file `## 13.` lists.
  - Execution state: pending

- [ ] E-04 Fix `docs/hpc.md` and `docs/performance.md`:
  - **`docs/hpc.md`, the sentence "Add the shared directory to `[report].meta_ref_allowed_dirs` in `.pubrun.toml`"**: add that the allowlist is read by the process that reads the child manifest (`pubrun report`, `pubrun show`, `pubrun export`, or the API), from the configuration resolved in that process's working directory (`src/pubrun/report/utils.py::_is_meta_ref_allowed` calls `resolve_config()`), so it must be visible where the reports run, not only where the jobs ran.
  - **`docs/performance.md`, `#### Durability trade-offs and local versus shared storage (NFS / Lustre)`, `"strict"` bullet**: replace "doubling `fsync` calls (`6` to `8`)" with "raising `fsync` calls from `3` or `4` to `6`", matching the `fsync` total column of the `#### Durability policy comparison` table (`fsync` rows 3 and 4, `strict` rows 6 and 6).
  - **`docs/performance.md`, `## Representative results` placeholder note**: add that a committed single-machine aggregate is at `benchmarks/data/summary.md` (`benchmarks/README.md` names it).
  - Depends on: E-03
  - Expected outcome: The allowlist location, the `strict` counts, and the summary pointer match the code and the committed data.
  - Execution state: pending

### Task group 3: Design records

- [ ] E-05 Fix the two design records:
  - **`docs/design/file-io-provenance-evaluation.md` status banner**: change the level progression "`none < name < stat < realpath < hash`" to "`none < name < stat < realpath < sample_hash < hash`" (`src/pubrun/capture/file_io.py::FILE_IO_LEVELS`), and add `on_over_budget`, `directory_fingerprint`, `dir_max_entries`, `dir_max_depth`, `dir_max_content_files`, `dir_max_hash_bytes`, and `dir_max_seconds` to the shipped-keys list (`src/pubrun/resources/default.toml` `[capture.file_io]`).
  - **Same file, `- Status:` line**: replace "IPD `20260706-open-interception-evaluation.md`" with the tracked path `.aw/records/plans/executed/20260706-2135-04-open-interception-evaluation.md`.
  - **`docs/design/tomli-dependency-decision.md` `## Current mechanism`**: change "TOML is parsed in five functions:" to "six functions" and add the bullet `src/pubrun/tui/widgets/config.py::ConfigPanel.save_settings`: reads an existing `.pubrun.toml` before saving TUI settings, failing closed when it cannot parse it.
  - Depends on: E-04
  - Expected outcome: Both records match `FILE_IO_LEVELS`, `default.toml`, the tracked IPD path, and the six `tomllib.load` call sites.
  - Execution state: pending

## Project conventions discovered (Step 0)

- `AGENTS.md` forbids em and en dashes (U+2014, U+2013) in user-facing prose. The design records already contain hyphen-minus " - " separators; leave existing ones alone.
- `docs/design/*.md` are dated decision records: fix stale facts inside the status banners and lists, and do not rewrite the analysis.
- `tests/test_config_boot.py` exercises `_config_boot.py` behavior; no test reads its docstring or any document in this plan's scope.
- Cite code by SYMBOL (`module.function`) or by a quoted content string, with a line number only appended to one of those and never alone: an offset expires before this plan executes (advisory `IPD-C801`).

## Findings

| ID | Severity | Remediation Risk | Persona | Evidence | Finding |
|---|---|---|---|---|---|
| ARC-01 | Low | Low | Contributor | `## 21.` Scheduler bullet vs `capture/scheduler.py` | Says Slurm only; PBS, LSF, and SGE are captured too. |
| ARC-02 | Low | Low | Tool author | `## 5.` JSON vs `_ExecRunRecord.to_manifest_dict` | The optional `scheduler` key is not mentioned. |
| ARC-03 | Medium | Low | Contributor | `### Initialization`, `## 21.` Boot bullet, `_config_boot.py` docstring vs `_find_local_config_dir` | Say CWD-relative files; the resolver walks ancestors. |
| ARC-04 | Low | Low | Contributor | `## 14.` vs `tracker.py` `mkdir(mode=0o700, exist_ok=True)` | Implies `mkdir()` detects a name collision; it does not. |
| SPEC-01 | Low | Low | Researcher | `functional_spec.md` `### 4.2` vs `architecture.md` `## 13.` | Five optional run files are missing. |
| HPC-01 | Medium | Low | Operator | `hpc.md` allowlist sentence vs `_is_meta_ref_allowed` | Does not say the allowlist must be in the reading process's config. |
| PERF-01 | Low | Low | Operator | `performance.md` `"strict"` bullet vs its own table | "`6` to `8`" contradicts the table (3 or 4 to 6). |
| PERF-02 | Low | Low | Operator | `## Representative results` vs `benchmarks/data/summary.md` | The committed aggregate is not mentioned. |
| XDOC-01 | Low | Low | Contributor | `file-io-provenance-evaluation.md` banner vs `FILE_IO_LEVELS`, `default.toml` | `sample_hash` and seven shipped keys are missing. |
| XDOC-02 | Low | Low | Contributor | `file-io-provenance-evaluation.md` `- Status:` vs tracked plans | The cited IPD filename does not exist; the plan lives under `.aw/records/plans/executed/`. |
| XDOC-03 | Low | Low | Contributor | `tomli-dependency-decision.md` vs `tomllib.load` call sites | Says five functions; `ConfigPanel.save_settings` is a sixth. |

## Proposed changes (ordered, validatable)

1. Fix four `docs/architecture.md` statements (E-01; Remediation Risk: Low).
2. Fix the `_config_boot.py` docstring (E-02; Remediation Risk: Low).
3. Complete the functional-spec artifact list (E-03; Remediation Risk: Low).
4. Fix the HPC allowlist note and two performance statements (E-04; Remediation Risk: Low).
5. Fix the two design records (E-05; Remediation Risk: Low).

## Deferred / out of scope (with reason)

- Creating the run directory with `exist_ok=False` and retrying on collision: Remediation Risk Medium on Reliability, because it changes startup behavior on shared filesystems. Recorded in orchestrator `236ru9`.
  - Carrier-Declined: Run-directory creation behavior change outside this documentation-only Set.

## Scope check

- Over-scope: none. `src/pubrun/_config_boot.py` changes in its module docstring only.
- Under-scope: none.
- No other plan in Set `a1130-docs` declares these paths.
- Diagram (technical-writing requirement 12): not added. The edits are sentence and list changes with no flow to depict.

## Required tests / validation

- Diff inspection of all seven files.
- Dash check. For each edited file `<f>`, the command must print nothing and report `exit=1`:

  ```sh
  git diff -U0 -- <f> | grep '^+' | grep -v '^+++' | grep -nP '[\x{2013}\x{2014}]'; echo "exit=$?"
  ```

- Heading check. The command must print nothing and report `exit=1`:

  ```sh
  git diff -U0 -- docs/ | grep -E '^[-+]#{1,6} '; echo "exit=$?"
  ```

- Docstring-only check: `git diff -U0 -- src/pubrun/_config_boot.py` shows changed lines only inside the module docstring.
- Link and anchor check. Reuse the link script from executed plan `pqcx6o` `## Required tests / validation` on `README.md docs/*.md docs/design/*.md`; it must print `broken=0`.
- Stale-string check. The command must print nothing and report `exit=1`:

  ```sh
  grep -nE 'of Slurm job/array|\(`6` to `8`\)|parsed in five functions|IPD `20260706-open-interception' docs/architecture.md docs/performance.md docs/design/*.md; echo "exit=$?"
  ```

- `python3 -m pytest tests/test_config_boot.py -q` passes.
- `python3 scripts/sanitize_paths.py --check --all` exits 0.

## Spec / documentation sync

- Pure documentation synchronization with shipped code; no runtime behavior changes. `docs/functional_spec.md` is a description document, not a `.spec.md` contract under `.aw/records/specs/`.

## Open questions

- Q1 (non-blocking): `docs/design/file-io-provenance-evaluation.md` and `docs/design/tomli-dependency-decision.md` carry `- Author:` lines naming an internal model identifier. Keep them as the factual record, or replace them with a generic author? Default: keep them unchanged; this plan does not edit those lines.

## Validation and cross-check (verify before reporting done)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'. Runtime-demonstration reachability rule: for each `V-*` item demanding the software be observed acting (such as a run, a dispatch, or a transition)—as distinct from items demanding a diff, a file's content, or a test result, which are reachable by construction—name the code path that produces the observation or the sibling `E-*` that creates it, else the demand is UNDER-SCOPE.

- [ ] V-01 validates E-01
  - Required evidence: Pasted `git diff -- docs/architecture.md` hunks for the scheduler bullet, the `scheduler` sentence in `## 5.`, both boot-resolver passages, and the `## 14.` `mkdir` bullet.
  - Observed evidence:
  - Result: pending

- [ ] V-02 validates E-02
  - Required evidence: Pasted `git diff -- src/pubrun/_config_boot.py` showing only docstring lines changed, and the tail of `python3 -m pytest tests/test_config_boot.py -q` showing it passed.
  - Observed evidence:
  - Result: pending

- [ ] V-03 validates E-03
  - Required evidence: Pasted `git diff -- docs/functional_spec.md` hunk showing the five added bullets and the reworded `methods.md` bullet.
  - Observed evidence:
  - Result: pending

- [ ] V-04 validates E-04
  - Required evidence: Pasted `git diff -- docs/hpc.md docs/performance.md` hunks for the allowlist sentence, the `strict` counts, and the `benchmarks/data/summary.md` pointer.
  - Observed evidence:
  - Result: pending

- [ ] V-05 validates E-05
  - Required evidence: Pasted `git diff -- docs/design/` hunks for the level progression, the seven keys, the IPD path, and the six-function list. Pasted stale-string check `exit=1`, dash check `exit=1` for each edited file, heading check `exit=1`, link check `broken=0`, and `python3 scripts/sanitize_paths.py --check --all; echo "exit=$?"` showing `exit=0`.
  - Observed evidence:
  - Result: pending

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

Execution begins only after a human approves this plan (`- Status: approved`). This assessment workflow does not execute the plan.

Execution contract:
1. Precondition: wait for human approval (`- Status: approved`). Q1 is non-blocking and has a default.
2. Scope declaration: `- Scope-Paths:` declares the seven paths this plan changes. If an out-of-scope edit proves necessary, make it and justify it at finalize (`--scope-reason <path>=<why>`); acknowledge any declared path left unmodified (`--scope-ack`).
3. Validation honesty: run every command in `## Required tests / validation` after the final edit and paste the actual output into each `V-*` item. Never claim a check passed without pasting its output.
4. Commit discipline: commit through `aw commit th06j4 -- docs/architecture.md src/pubrun/_config_boot.py docs/functional_spec.md docs/hpc.md docs/performance.md docs/design/file-io-provenance-evaluation.md docs/design/tomli-dependency-decision.md`. Never use `git add -A` or raw `git commit`, and never push without explicit human instruction.
5. Lifecycle transition: the plan reaches `executed/` through `aw ipd finalize th06j4`, never a hand-run `git mv`. When a runner (`aw oc run` or `aw agy run`) drives execution, the runner finalizes; otherwise the executor runs it. Finalize only once every `E-*` is `performed`, every `V-*` is `pass`, and `aw ipd lint --phase pre-transition` reports `conforming`.
