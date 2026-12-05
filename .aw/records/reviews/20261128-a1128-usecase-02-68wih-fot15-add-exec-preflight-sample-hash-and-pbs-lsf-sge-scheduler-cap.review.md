---
subject: 68wih-fot15
subject_type: ipd
---
<!-- aw-managed: review metadata lives in .aw/records/meta/68wih-fot15.jsonl; use aw show 68wih-fot15; agents read .aw/AGENT_QUICKSTART.md -->
# Review findings: ipd 68wih-fot15

## Round 1

### Step P

- Checked: the complete text of `.aw/records/plans/pending/20261128-a1128-usecase-02-68wih-fot15-add-exec-preflight-sample-hash-and-pbs-lsf-sge-scheduler-cap.ipd.md` against `.aw/system/workflows/technical-writing/technical-writing.md` requirements 1 through 12. The plan was tracked and unchanged (`git status --short` empty at HEAD `edcd02e`), so no pre-review snapshot commit was needed. `aw ipd lint --phase author --agent` exited `0` (`outcome: clean`) before revision. Writing defects: long multi-clause E-item sentences that each held several obligations (requirement 2), undefined acronyms PBS, LSF, SGE, and HPC (requirement 1), and the term "env vars" used for a field the schema forbids. Requirement 12: the existing flowchart covered only the preflight branch. The scheduler detection order has four branches, so a second flowchart was added (requirement 12(b)). Both diagrams use the text's terms.

### Proofreading

#### Changes
| Location | Old text summary | New text summary | Reason |
|---|---|---|---|
| Goal | One sentence holding three deliverables; PBS, LSF, SGE not expanded | Numbered list of three deliverables; acronyms expanded on first use | Requirements 1 and 2 |
| Goal diagrams | One flowchart (preflight) | Preflight flowchart relabelled "Existing branch" / "New branch"; new detection-order flowchart | Requirement 12(b), 12(e) |
| E-01 to E-04 | Single long sentences per item | Each item split into labelled sub-bullets (one obligation per line) | Requirement 2 |
| E-03 | "bounded sanitized env vars", `env_vars` key | Exact allowed key list from the schema | Accuracy (PR-001) |
| Proposed changes | Four items, test and doc work merged | Six items, each naming its owning E-item | Requirement 3 |
| Deferred list | Two items, no carriers | Five items, each with a carrier | Lint `check.ipd-uncarried-obligation` (PR-015) |
| Gate | One-paragraph instruction | Five-point execution contract | S7 (PR-012) |

#### Issues
| Location | Issue | Disposition |
|---|---|---|
| Whole plan | Long dense sentences make the contract hard to follow for a modest executor | Fixed by splitting |
| E-03 | "env vars" named a field that the schema rejects | Fixed (PR-001) |
| Required tests | Cited test files that do not exist | Fixed (PR-009) |

### Step T

1. Yes. It adds a CLI choice (`pubrun exec --file-level sample_hash`), a new preflight check name and finding codes in JSON output, new `scheduler.kind` values in `manifest.json`, and it amends approved spec `86duv-tig80`.
2. No. It touches capture, preflight, and status display. The only privacy-related point is `job_name` redaction, which reuses `_redact_job_name`.
3. No. Four execution items in two task groups, in three closely related modules (`capture/scheduler.py`, `report/reproducibility.py`, `__main__.py`).
4. Yes. `- Scope-Paths:` is present. The review added `src/pubrun/status.py` (wording only), `docs/manifest.md`, `docs/functional_spec.md`, and the `86duv-tig80` spec file.
5. Yes, moderately. A schema-invalid `scheduler` section would make every PBS, LSF, or SGE manifest fail validation, and a false SGE detection would add a `scheduler` section to non-HPC runs. Both are reversible code changes.

AW-TIER: standard

### Step R1

- Checked: every cited path and symbol against the tree at HEAD `edcd02e`: `src/pubrun/__main__.py` `exec_parser.add_argument("--file-level", ...)` (choices `["none", "name", "stat", "realpath", "hash"]`), `status_parser` `--job` help ("matching Slurm array_job_id"); `src/pubrun/capture/scheduler.py::get_scheduler_info` and `_redact_job_name`; `schemas/manifest.schema.json` `$defs.scheduler_section` (`additionalProperties: false`, eight properties) and `$defs.executable_identity` (`path`, `real_path`, `size_bytes`, `sha256`, `sha256_skipped`, `container`); `src/pubrun/report/reproducibility.py::_preflight_source` (script branch reads `script_dict.get("size")`), `DEFAULT_MAX_HASH_BYTES`, `_stream_file_digest`, `should_fail_strict`; `src/pubrun/exec_wrapper/identity.py::resolve_executable` (returns `os.path.abspath`) and `DEFAULT_MAX_EXECUTABLE_HASH_BYTES` (64 MiB); `src/pubrun/status.py::_group_key_for_run`, the `--job` filter in `filter_runs`, and the two "Slurm array" tips; `src/pubrun/capture/file_io.py::compute_sample_windows` (one full window up to 3 MiB). Cited tests `tests/test_reproducibility.py` and `tests/test_scheduler.py` do not exist (PR-009). The real scheduler tests are in `tests/test_slurm_grouping.py`.

### Step R2

- Checked: whether a modest executor can perform each E-item and produce each V-item's evidence in order. V-01 to V-03 cited a test file that only E-04 created (PR-010). E-02 left the check-name coexistence and the no-hash case undefined (PR-005, PR-006). E-03 did not say how `array_job_id` is derived, which is the field grouping uses (PR-002). V-01's "multi-MiB" file could be at or below 3 MiB, where sampling is a full read (PR-008). Each item now names its file, its tests, and its exact expected values.

### Step R3

- Checked: privacy and safety of the new behavior. `job_name` from PBS, LSF, or SGE can contain user text, so the plan now requires `_redact_job_name` (PR-004). `src/pubrun/bundle/redact.py` already redacts `scheduler.job_id` and `scheduler.array_job_id` for every kind, so share-safe bundles need no change. The E-02 branch must not execute the recorded binary or run a `--version` probe, which keeps preflight read-only and offline as `compare_with_current_environment` documents (PR-007). Scheduler capture stays zero-subprocess, and V-03 pins it by patching `subprocess.run` and `subprocess.Popen` to raise.

### Step R4

- Checked: engineering soundness, domain invariants, and spec and documentation sync. The returned dict must match the closed schema (PR-001). A bare `JOB_ID` is too generic for SGE detection; `__main__.py` bench detection already requires `SGE_ROOT` or `SGE_O_HOST` (PR-003). Approved spec `86duv-tig80` declares PBS, LSF, and SGE detection a non-goal, and `docs/manifest.md` and `docs/functional_spec.md` describe the old behavior (PR-011). The AGENTS.md matrix rule applies to a capture output shape change, and the plan named no `mypy` step (PR-013). Sibling plan `72bop-ruw96` proposes the same `sample_hash` choice and an `exec` preflight branch with different finding names (PR-014).

### Step S5

- Checked: open questions (none in the plan), questions created by findings, and instruction conflicts. Every question was answerable from repository evidence and is recorded as a decision below. No decision is irreversible: the new check and finding names, kinds, and wording are unreleased additions (`CHANGELOG.md` `## [Unreleased]`). No finding is left `OPEN` or `DEFERRED`, so nothing needs escalation, and no human question was raised.
- HOW demonstrations: the field mappings in PR-002 are data mappings, not new mechanisms. Their outcome is demonstrated by the existing grouping code read in this review (`_group_key_for_run` keys on `(scheduler_kind or "slurm", array_job_id)`), and V-03 demands the rollup and `--job` output.

### Findings

| ID | Severity | Scope | Area | Evidence | Finding | Remediation Risk | Decision | Resolution |
|---|---|---|---|---|---|---|---|---|
| PR-001 | HIGH | IN-SCOPE | R1 / R4 schema contract | `schemas/manifest.schema.json` `$defs.scheduler_section` `"additionalProperties": false` with properties `kind, job_id, array_job_id, array_task_id, array_task_count, job_name, partition, capture_state` | E-03 and Proposed change 3 returned an `env_vars` key and "bounded sanitized env vars". Every PBS, LSF, or SGE manifest would fail schema validation. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | E-03 lists the exact allowed keys and forbids others. V-03 validates each section against the schema. Recommendation strength: very strong. |
| PR-002 | HIGH | IN-SCOPE | R2 / R4 grouping | `src/pubrun/status.py::_group_key_for_run` `return (r.scheduler_kind or "slurm", r.array_job_id)`; `filter_runs` `--job` exact match on `array_job_id`, `job_id`, `group_id` | The plan claimed array rollups and `--job` drilldown but never said how `array_job_id` is derived. Without it, PBS, LSF, and SGE arrays never group. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | E-03 gives the per-scheduler mapping, sets `array_job_id` only for array tasks, and states the `--job` semantics. Recommendation strength: very strong. |
| PR-003 | MEDIUM | IN-SCOPE | R4 D false positives | `src/pubrun/__main__.py` `_sge_markers` requires `SGE_ROOT` or `SGE_O_HOST`; `tests/test_bench_command.py` clears `JOB_ID` as a generic variable | Detecting SGE from `JOB_ID` alone would add a `scheduler` section to unrelated runs. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | SGE requires `JOB_ID` plus an SGE marker. Order Slurm, PBS, LSF, SGE matches `docs/hpc.md` "precedence Slurm > PBS > LSF > SGE". V-03 tests the bare `JOB_ID` case. Recommendation strength: strong. |
| PR-004 | MEDIUM | IN-SCOPE | R3 privacy | `src/pubrun/capture/scheduler.py::_redact_job_name` applied to `SLURM_JOB_NAME` | The plan did not require redaction of non-Slurm job names. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | E-03 requires `_redact_job_name` for all schedulers. Recommendation strength: strong. |
| PR-005 | MEDIUM | IN-SCOPE | R2 output contract | `_preflight_source` emits `entrypoint_script` `not_checked` for non-script types; `should_fail_strict` fails `--fail-on unknown` on any `not_checked` check | It was undefined whether `exec` runs keep the `entrypoint_script` check beside the new one. A leftover `not_checked` would make `--fail-on unknown` fail even when the executable matches. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | E-02 emits only `entrypoint_executable` for `exec` runs. V-02 case 1 asserts no `entrypoint_script` check. Recommendation strength: strong. |
| PR-006 | MEDIUM | IN-SCOPE | R1 / R2 field names and limits | `$defs.executable_identity` `size_bytes`, `sha256_skipped`; `identity.py` `DEFAULT_MAX_EXECUTABLE_HASH_BYTES = 67_108_864`; `reproducibility.py` `DEFAULT_MAX_HASH_BYTES` | The branch did not define the no-hash case (large binaries record `sha256_skipped`), the over-limit case, or a non-executable file. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | E-02 defines `not_checked` over `max_hash_bytes`, a `size_bytes` fallback with `preflight_executable_size_mismatch`, and `preflight_executable_not_executable`. V-02 tests the size case. Recommendation strength: strong. |
| PR-007 | MEDIUM | IN-SCOPE | R3 read-only preflight | `compare_with_current_environment` docstring "Strictly read-only, offline ... Never executes recorded commands"; `identity.py` `allow_version_probe` | The plan did not forbid running the recorded binary or a `--version` probe during preflight. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | E-02 "Safety" line. Recommendation strength: strong. |
| PR-008 | MEDIUM | IN-SCOPE | R2 evidence strength | `file_io.py::compute_sample_windows` "Files up to SAMPLE_THRESHOLD_BYTES (3 MiB) use one full window" | V-01's "multi-MiB file" could be read in full, so it would not prove bounded sampling. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | E-01 and V-01 use a file larger than 3 MiB and assert `bytes_hashed = 3145728`. Recommendation strength: strong. |
| PR-009 | MEDIUM | IN-SCOPE | R1 citations | `ls tests/`: no `test_reproducibility.py` or `test_scheduler.py`; real files `test_reproducibility_preflight.py`, `test_reproducibility_e2e.py`, `test_slurm_grouping.py`, `test_exec_cli.py`, `test_exec_runner.py`, `test_exec_consumers.py`, `test_status.py` | The validation command named two test files that do not exist. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Regression command lists the real files. Recommendation strength: very strong. |
| PR-010 | MEDIUM | IN-SCOPE | R2 sequencing | Original E-04 "add behavior tests in `tests/test_exec_and_scheduler_parity.py`"; V-01 to V-03 cite that file | V-01 to V-03 needed tests that only E-04 wrote, so they could not be checked after their own E-items. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | E-01 to E-03 each write their own tests; E-04 holds docs, spec, and the full run. No E or V item was added or removed. Recommendation strength: medium. |
| PR-011 | MEDIUM | UNDER-SCOPE | R4 spec and doc sync | `86duv-tig80` spec "Supporting non-Slurm array environment variables in this first iteration" (non-goal) and "Slurm-only detection in v1"; `docs/manifest.md` "currently Slurm"; `docs/functional_spec.md` 11.22 synopsis `--file-level none\|name\|stat\|realpath\|hash`; `status.py` tips "in a Slurm array" | The sync section omitted an approved spec and two documents that describe the old behavior, and user-facing strings still said Slurm only. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | E-04 and the sync section cover all of them; Scope-Paths extended; `status.py` limited to wording. Recommendation strength: strong. |
| PR-012 | MEDIUM | UNDER-SCOPE | S7 execution contract | Original gate paragraph | The gate lacked the paste-actual-output rule, never-push, the scope-fence wording, and conditional runner or executor ownership of the transition. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Five-point execution contract. Recommendation strength: strong. |
| PR-013 | MEDIUM | UNDER-SCOPE | R4 validation discipline | `AGENTS.md` "Matrix-validation discipline"; `.github/workflows/ci.yml` `mypy`, `mypy --platform win32`, `mypy --platform darwin` | A capture output shape change needs CI matrix confirmation, and the plan ran no type checks. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Required tests and V-04 add the three `mypy` checks and record CI matrix confirmation as outstanding until the maintainer pushes. Recommendation strength: medium. |
| PR-014 | MEDIUM | IN-SCOPE | R4 cross-plan overlap | `20261128-a1128-func-02-72bop-ruw96-...ipd.md` E-01 (`sample_hash`) and E-02 (`entrypoint_executable`, `preflight_executable_changed`, `entrypoint_container_image`) | Two pending plans edit the same parser line and the same preflight branch with different finding names. Whichever runs second could add a duplicate or rename a shipped code. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Sibling overlap rule in the checklist; container check assigned to `72bop-ruw96` with a carrier; V-02 accepts the names that shipped first. Recommendation strength: medium. |
| PR-015 | LOW | IN-SCOPE | Lint obligation carriers | `aw ipd lint --phase review-finalize`: `check.ipd-uncarried-obligation` on the deferred rows | Deferred items had no durable carrier. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Each deferred item names `Carrier` or `Carrier-Declined`. Recommendation strength: medium. |

### Decisions

| ID | Question | Chosen | Alternatives considered | Basis | Reversible |
|---|---|---|---|---|---|
| D-1 | Review tier for `68wih-fot15` | `standard` | `complex` | Tier Q1 and Q5 yes, Q2 and Q3 no; four items in three related modules | yes |
| D-2 | Should the scheduler section carry environment variables? | No; drop `env_vars` | Add an `env_vars` property to the schema | `schemas/manifest.schema.json` `$defs.scheduler_section` `additionalProperties: false`; `environment.variables` already records variables under `[capture.environment]` policy | yes |
| D-3 | How is `array_job_id` derived for PBS, LSF, and SGE? | PBS: id before `[`; LSF: `LSB_JOBID` when `LSB_JOBINDEX` > 0; SGE: `JOB_ID` when `SGE_TASK_ID` is set and not `undefined` | Always set `array_job_id = job_id` (would group every non-array job) | `status.py::_group_key_for_run`; `filter_runs` `--job` match | yes |
| D-4 | What marks an SGE job? | `JOB_ID` plus `SGE_TASK_ID`, `SGE_ROOT`, or `SGE_O_HOST` | `JOB_ID` alone | `__main__.py` `_sge_markers`; `docs/hpc.md` precedence line | yes |
| D-5 | Do `exec` runs keep `entrypoint_script` beside `entrypoint_executable`? | No; emit only `entrypoint_executable` | Keep both (breaks `--fail-on unknown` for matching runs) | `reproducibility.py::should_fail_strict` `not_checked` rule | yes |
| D-6 | Should this plan verify local container images? | No; assigned to sibling `72bop-ruw96` | Add `entrypoint_container_image` here too | `72bop-ruw96` E-02 already proposes it | yes |
| D-7 | Should the "Slurm array" wording in `status.py` be fixed here or deferred? | Fix here, wording only; add `status.py` to Scope-Paths | Defer to a follow-up plan | `status.py` tips; users of the new schedulers would see wrong advice | yes |
| D-8 | Should this plan edit `CHANGELOG.md`? | No; Carrier-Declined (release-notes workflow) | Add an `### Added` entry | Sibling `69puy-fex94` records the same convention | yes |
| D-9 | Should the plan be split, given advisory `IPD-Z603` (9 work paths)? | No | Split doc sync into its own child | Three of the paths are wording-only or doc edits; one E-item per module; split adds orchestration without reducing risk | yes |
| D-10 | Should spec `86duv-tig80` be amended or a new spec written? | Amend in place, declared in Scope-Paths and the sync section | New spec for non-Slurm capture | AGENTS.md "A PLAN MAY AMEND A SPEC, AND MUST DECLARE IT"; the change is a narrow extension | yes |

### Step S6

- Checked: whether the review's edits need another pass. No `E-*` or `V-*` item was added or removed, and `- Item-Dependencies:` did not change. `- Scope-Paths:` changed (added `src/pubrun/status.py`, `docs/manifest.md`, `docs/functional_spec.md`, and the `86duv-tig80` spec file), so rule 1 required another pass. I re-read the full revised plan against R1 to R4 and swept for stale terms (`env_vars`, `test_scheduler.py`, `test_reproducibility.py`, "multi-MiB", `size` vs `size_bytes`, `CHANGELOG.md` in scope, every `E-0n` reference in diagrams, dependencies, Proposed changes, and V-items). The sweep found one defect: after declining the changelog edit, `CHANGELOG.md` was still in Scope-Paths and V-04. I removed both in the same pass. No further findings. `aw ipd lint --phase review-finalize` reports `advisory` only (`IPD-Z603`, 9 work Scope-Paths, addressed in D-9).

AW-REVIEW: DONE


## Round 2

### Step P

- Checked: the complete text of `.aw/records/plans/pending/20261128-a1128-usecase-02-68wih-fot15-add-exec-preflight-sample-hash-and-pbs-lsf-sge-scheduler-cap.ipd.md` against `.aw/system/workflows/technical-writing/technical-writing.md` requirements 1 through 12 and Section 11.1 code-citation rules. The plan was tracked and unchanged (`git status --short` empty), so no pre-review snapshot commit was needed. `aw ipd lint --phase author --agent` exited `0` (`outcome: clean`, advisory `IPD-Z603` only) before revision. Writing and citation fixes: expanded SHA-256, MiB, and POSIX on first use (requirement 1); replaced short code/heading references (`FILE_IO_LEVELS`, `compute_sample_windows`, `exec_wrapper.identity.resolve_executable`, `status.py::_VALID_SCHEDULER_KINDS`, `**Preflight (--preflight):**`, `"Monitoring Slurm job arrays"`, `## scheduler (optional)`) with exact repository paths, symbols, and headings (Section 11.1). Requirement 12: both Mermaid flowcharts (preflight branch and scheduler detection order) match the revised prose and use the same entity and step names.

### Proofreading

#### Changes
| Location | Old text summary | New text summary | Reason |
|---|---|---|---|
| Goal, E-01, E-02 | Unexpanded SHA-256, MiB, and POSIX on first use | Expanded on first use | Requirement 1 |
| E-01, E-02, E-03, Findings | Shortened symbol paths (`FILE_IO_LEVELS`, `exec_wrapper.identity.resolve_executable`, `status.py::_VALID_SCHEDULER_KINDS`) | Full repo-relative `path::Symbol` citations | Code citations (Section 11.1) |
| E-04, Spec / documentation sync | Approximate doc headings (`**Preflight (--preflight):**`, `"Monitoring Slurm job arrays"`, `## scheduler (optional)`) and misquoted lock-file row (`"currently Slurm"`) | Exact headings and quoted strings verified against `docs/cli.md`, `docs/hpc.md`, and `docs/manifest.md` | Accuracy and Section 11.1 (PR-204) |
| Sibling overlap rule, Gate | Named only `72bop-ruw96` for E-01 and E-02 | Also notes `41kuk-qad81`, `93suc-fig51`, and `96dof-muv52` for E-01 and E-04 | Cross-plan consistency |

#### Issues
| ID | Location | Ambiguity | Information needed | Recommended answer | Recommendation strength |
|---|---|---|---|---|---|
| None | - | No unresolved proofreading ambiguity remains after Round 2 revisions. | None | None | very strong |

### Step T

1. Yes. The plan adds a CLI choice (`pubrun exec --file-level sample_hash`), adds a preflight check (`entrypoint_executable`) and finding codes in JSON output, emits new `scheduler.kind` values (`pbs`, `lsf`, `sge`) in `manifest.json` and `.pubrun.lock`, and amends approved spec `86duv-tig80`.
2. No. It does not touch code guarding private data stores, commits, worktree isolation, merges to main, or the sandbox; job-name redaction reuses `src/pubrun/capture/scheduler.py::_redact_job_name`.
3. No. Four execution items in two task groups touch three closely related production modules (`__main__.py`, `report/reproducibility.py`, `capture/scheduler.py`), plus two wording strings in `status.py`, test-session env isolation in `tests/conftest.py`, one new test file, and doc/spec sync.
4. Yes. `- Scope-Paths:` lists every modified file (Round 2 added `tests/conftest.py` and `docs/configuration.md`).
5. Yes, moderately. Un-isolated PBS/LSF/SGE variables would leak into non-scheduler tests on HPC nodes, and schema-invalid scheduler payloads or mishandled PBS/LSF/SGE edge cases would break manifest validation or grouping; all changes are reversible code, test, and doc edits.

AW-TIER: standard

### Step R1

- Checked: every cited file, symbol, heading, and test path against the current checkout: `src/pubrun/__main__.py` (`exec_parser`, `status_parser`, `_run_inspect`, `_run_rerun`, `_sge_markers`), `src/pubrun/capture/scheduler.py::get_scheduler_info` and `_redact_job_name`, `src/pubrun/report/reproducibility.py::_preflight_source`, `_preflight_runtime`, `_preflight_packages`, `_preflight_invocation`, `compare_with_current_environment`, `should_fail_strict`, `src/pubrun/exec_wrapper/identity.py::resolve_executable` and `build_exec_invocation`, `src/pubrun/exec_wrapper/runner.py::run_exec`, `src/pubrun/capture/file_io.py::FILE_IO_LEVELS` and `compute_sample_windows`, `src/pubrun/core.py::_FILE_IO_LEVELS`, `src/pubrun/status.py::_group_key_for_run`, `filter_runs`, `close_out_crashed_run`, `_VALID_SCHEDULER_KINDS`, and the two `"Slurm array"` tips, `src/pubrun/bundle/redact.py` (scheduler `job_id`/`array_job_id` redaction), `src/pubrun/reconcile/slurm.py` (`kind == "slurm"`), `src/pubrun/resources/default.toml`, `schemas/manifest.schema.json` (`$defs.scheduler_section`, `$defs.executable_identity`), `tests/conftest.py::_isolate_user_config`, `tests/test_slurm_grouping.py`, `tests/test_exec_cli.py`, `tests/test_exec_consumers.py`, all nine regression test files listed in `Required tests / validation`, `.github/workflows/ci.yml` (`mypy` checks), `CHANGELOG.md` (`## [Unreleased]`), `docs/cli.md`, `docs/configuration.md`, `docs/functional_spec.md`, `docs/hpc.md`, `docs/manifest.md`, spec `86duv-tig80`, orchestrator `25wic-kaz36`, and sibling `72bop-ruw96`. Found inaccurate doc citations and missing doc/spec sync targets (PR-204).

### Step R2

- Checked: E/V bijection (4 E-items to 4 V-items), scope fence (`- Scope-Paths:`), dependencies (`Item-Dependencies: none`), runtime-demonstration reachability for V-01 through V-04 (`pubrun exec` -> `run_exec` -> `file_io`; `pubrun inspect/rerun --preflight` -> `_preflight_source` -> `should_fail_strict`; `get_scheduler_info` -> `schemas/manifest.schema.json` -> `pubrun status` / `--job`), and execution contract. Found underspecified edge cases in E-02 (`OSError` on read, `basename` fallback, `os.name != "nt"`, relative `path`) and E-03 (PBS non-bracketed `array_job_id`, LSF malformed `LSB_JOBINDEX`, SGE case-insensitive `undefined`), plus unverified E-02 branches in V-02 (`preflight_executable_not_executable`, `max_hash_bytes` skip, `unknown` no-hash/same-size path, `shutil.which` hint, and no-execution safety test) (PR-202, PR-203).

### Step R3

- Checked: privacy, safety, and read-only guarantees across E-01 through E-03. `_redact_job_name` covers PBS/LSF/SGE job names; `src/pubrun/bundle/redact.py` already redacts `scheduler.job_id` and `scheduler.array_job_id` for all kinds; `src/pubrun/status.py::_sanitize_terminal_text` strips ANSI/control characters before display; E-02 restricts `shutil.which` hint lookup to `os.path.basename` and forbids executing the binary or running `--version` probes (now verified by a sentinel-executable test in V-02, PR-203); E-03 remains strictly zero-subprocess.

### Step R4

- Checked: engineering rubric (A, C, D, E, F), right-sizing/conceptual density, test-suite isolation, and spec/doc sync. Found that `tests/conftest.py::_isolate_user_config` strips only `SLURM_*`, which would leak live PBS, LSF, or SGE allocation variables into non-scheduler tests once E-03 ships (PR-201). Found missing doc/spec sync targets (`docs/configuration.md`, `docs/cli.md` status options, `docs/functional_spec.md` section 11.11 and `PUBRUN_GROUP_ARRAYS`, `docs/manifest.md` scheduler field table, and `86duv-tig80` R-04 tip wording and R-06 test isolation) (PR-204). Evaluated right-sizing despite advisory `IPD-Z603` (12 Scope-Paths: 3 production logic files, 1 two-string wording edit, 1 one-line test-isolation fixture edit, 1 new test file, 6 doc/spec sync files): each E-item is one focused, single-pass concern and splitting would add orchestration overhead without lowering risk (D-201).

### Step S5

- Checked: open questions (none in the plan), questions raised by Round 2 findings, and reversibility. All Round 2 decisions follow existing repository contracts (`86duv-tig80`, `reproducibility.py::_preflight_source`, `identity.py::resolve_executable`, `AGENTS.md` doc-sync and spec-amendment rules) and govern unreleased features (`CHANGELOG.md` `## [Unreleased]`), so every decision is reversible (`Reversible: yes`). No finding remains `OPEN` or `DEFERRED`, so no escalation or human question is required.

### Findings

| ID | Severity | Scope | Area | Evidence | Finding | Remediation Risk | Decision | Resolution |
|---|---|---|---|---|---|---|---|---|
| PR-201 | MEDIUM | UNDER-SCOPE | R4 D/E test isolation | `tests/conftest.py::_isolate_user_config` (`key.startswith("SLURM_")`); `tests/test_slurm_grouping.py::TestSchedulerCaptureAndCrashCloseout.test_zero_subprocess_slurm_capture_redaction_and_non_slurm_none` (`assert get_scheduler_info() is None`); `86duv-tig80` R-06 & AC-02 | Extending `get_scheduler_info` to PBS, LSF, and SGE without updating `tests/conftest.py::_isolate_user_config` causes live PBS, LSF, or SGE allocation variables to leak into non-scheduler tests when `pytest` runs on those clusters. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Added `tests/conftest.py` to `- Scope-Paths:`, E-03 (strip ambient `PBS_*`, `LSB_*`, `SGE_*`, `JOB_ID`, `JOB_NAME`, `QUEUE` alongside `SLURM_*`), Proposed changes, V-03, and V-04. Recommendation strength: very strong. |
| PR-202 | MEDIUM | IN-SCOPE | R2 / R4 edge cases | `68wih-fot15` E-03 (PBS/LSF/SGE rules); `src/pubrun/capture/scheduler.py::get_scheduler_info` (`SLURM_ARRAY_TASK_COUNT` `ValueError` catch) | E-03 left three scheduler edge cases underspecified: PBS `array_job_id` when `PBS_ARRAY_INDEX`/`PBS_ARRAYID` is set on a non-bracketed `PBS_JOBID` (or empty prefix before `[`), non-integer `LSB_JOBINDEX` raising `ValueError`, and case sensitivity plus marker behavior of `SGE_TASK_ID=undefined`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Specified exact PBS `\[(\d+)\]` / non-bracketed fallback, LSF `ValueError`-safe positive-int parsing, and SGE case-insensitive `undefined` marker/non-array handling in E-03 and V-03. Recommendation strength: strong. |
| PR-203 | MEDIUM | UNDER-SCOPE | R2 / R4 E-02 contract and V-02 coverage | `68wih-fot15` E-02 & V-02; `src/pubrun/report/reproducibility.py::_preflight_source` (`OSError` read path, `check_hashes=False` `unknown` path); `src/pubrun/exec_wrapper/identity.py::resolve_executable` (`os.name != "nt"`) | E-02 did not specify `OSError` handling during `_stream_file_digest`, relative `path` resolution, `os.name != "nt"` gating, or `basename` fallback for `shutil.which`. V-02 omitted tests for `preflight_executable_not_executable`, `max_hash_bytes` skip, no-hash/same-size `unknown`, `shutil.which` hint, and no-execution safety. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Tightened E-02 contract for all four edge cases and extended V-02 to assert POSIX non-executable, `max_hash_bytes`, `unknown`, `shutil.which` hint, and sentinel no-execution safety. Recommendation strength: strong. |
| PR-204 | MEDIUM | UNDER-SCOPE | R1 / R4 spec and doc sync | `docs/cli.md` (`**Preflight (\`--preflight\`):**`, lines 1071/1084/1085 `"Slurm array"`); `docs/configuration.md` (`group_arrays`, `PUBRUN_GROUP_ARRAYS`); `docs/functional_spec.md` (`PUBRUN_GROUP_ARRAYS`, section 11.11); `docs/manifest.md` (lock-file row `"live and crashed Slurm tasks"`, `## \`scheduler\` (optional)` field table); `86duv-tig80` R-04 (`"in a Slurm array"`) and R-06 | E-04 omitted `docs/configuration.md`, `docs/cli.md` status-option wording, `docs/functional_spec.md` status/env wording, `docs/manifest.md` scheduler field-table rows, and `86duv-tig80` R-04 tip wording and R-06 test isolation, and misquoted `docs/manifest.md` lock-file row as `"currently Slurm"`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Added `docs/configuration.md` to `- Scope-Paths:` and updated E-04, Proposed changes, Spec / documentation sync, and V-04 with exact headings, quoted strings, and `86duv-tig80` R-04/R-06 amendments. Recommendation strength: strong. |

### Decisions

| ID | Question | Chosen | Alternatives considered | Basis | Reversible |
|---|---|---|---|---|---|
| D-201 | Should `68wih-fot15` be split into smaller child IPDs given advisory `IPD-Z603` (12 Scope-Paths)? | Keep as one child IPD | Split doc sync or scheduler capture into a separate child | Only 3 production logic files (`__main__.py`, `reproducibility.py`, `scheduler.py`) are modified; 6 paths are doc/spec sync, 1 is 2 wording strings, 1 is 1 line in `conftest.py`, and 1 is the new test file; each E-item is one focused pass | yes |
| D-202 | Should `tests/conftest.py` strip ambient PBS, LSF, and SGE variables alongside `SLURM_*`? | Yes; strip `PBS_*`, `LSB_*`, `SGE_*`, `JOB_ID`, `JOB_NAME`, `QUEUE` and restore on teardown | Strip only `SLURM_*` (breaks tests on PBS/LSF/SGE clusters) | `tests/conftest.py::_isolate_user_config` and `86duv-tig80` R-06 / AC-02 | yes |
| D-203 | How should PBS derive `array_job_id` when `PBS_ARRAY_INDEX`/`PBS_ARRAYID` is set on a non-bracketed `PBS_JOBID`? | Use non-empty trimmed prefix before `[` if `[` is present, else trimmed `PBS_JOBID` | Omit `array_job_id` when `[` is absent (breaks grouping for non-bracketed PBS fixtures/Torque) | `src/pubrun/status.py::_group_key_for_run` groups on `(scheduler_kind, array_job_id)` | yes |
| D-204 | How should E-02 handle `OSError` while reading a resolved executable for SHA-256? | Mirror `entrypoint_script`: emit `mismatch`, `evidence_status="unavailable"`, `WARN`, `impact="material"`, finding `preflight_executable_missing` | Emit `unknown` (would silently pass `--fail-on mismatch` on an unreadable executable) | `src/pubrun/report/reproducibility.py::_preflight_source` script branch `OSError` path | yes |

### Step S6

- Checked: whether Round 2 edits require another pass. `- Scope-Paths:` changed (added `tests/conftest.py` and `docs/configuration.md`), so rule 1 required a second pass. I re-read the entire revised plan from line 1 to line 217 against R1 through R4 and swept all sections (`Goal`, diagrams, sibling overlap rule, `E-01`..`E-04`, `Findings`, `Proposed changes`, `Scope check`, `Spec / documentation sync`, `V-01`..`V-04`, and `Approval and execution gate`). The sweep caught two stale sentences: `Scope check` did not mention `tests/conftest.py`, and gate item 1 still said `"for E-01 and E-02"` instead of `"for E-01, E-02, and E-04"`. Fixed both in place. Verified `aw ipd lint --phase review-finalize --agent` exits `0` (`outcome: clean`, advisory `IPD-Z603` only). No further findings.

AW-REVIEW: DONE
