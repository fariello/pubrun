# Review findings: ipd 1vjfcg

- Subject-Id: 1vjfcg
- Subject-Type: ipd
- Reviewed-At: 2026-11-29
- Reviewer: OpenCode (Claude Opus 5.5)
- Verdict: APPROVE WITH REVISIONS APPLIED

## Round 1

### Step P

- Checked: the complete text of `.aw/records/plans/pending/20261128-a1128-usecase-02-1vjfcg-add-exec-preflight-sample-hash-and-pbs-lsf-sge-scheduler-cap.ipd.md` against `.aw/system/workflows/technical-writing/technical-writing.md` requirements 1 through 12. The plan was tracked and unchanged (`git status --short` empty at HEAD `edcd02e`), so no pre-review snapshot commit was needed. `aw ipd lint --phase author --agent` exited `0` (`outcome: clean`) before revision. Writing defects: long multi-clause E-item sentences that each held several obligations (requirement 2), undefined acronyms PBS, LSF, SGE, and HPC (requirement 1), and the term "env vars" used for a field the schema forbids. Requirement 12: the existing flowchart covered only the preflight branch. The scheduler detection order has four branches, so a second flowchart was added (requirement 12(b)). Both diagrams use the text's terms.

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

1. Yes. It adds a CLI choice (`pubrun exec --file-level sample_hash`), a new preflight check name and finding codes in JSON output, new `scheduler.kind` values in `manifest.json`, and it amends approved spec `rnh8y4`.
2. No. It touches capture, preflight, and status display. The only privacy-related point is `job_name` redaction, which reuses `_redact_job_name`.
3. No. Four execution items in two task groups, in three closely related modules (`capture/scheduler.py`, `report/reproducibility.py`, `__main__.py`).
4. Yes. `- Scope-Paths:` is present. The review added `src/pubrun/status.py` (wording only), `docs/manifest.md`, `docs/functional_spec.md`, and the `rnh8y4` spec file.
5. Yes, moderately. A schema-invalid `scheduler` section would make every PBS, LSF, or SGE manifest fail validation, and a false SGE detection would add a `scheduler` section to non-HPC runs. Both are reversible code changes.

AW-TIER: standard

### Step R1

- Checked: every cited path and symbol against the tree at HEAD `edcd02e`: `src/pubrun/__main__.py` `exec_parser.add_argument("--file-level", ...)` (choices `["none", "name", "stat", "realpath", "hash"]`), `status_parser` `--job` help ("matching Slurm array_job_id"); `src/pubrun/capture/scheduler.py::get_scheduler_info` and `_redact_job_name`; `schemas/manifest.schema.json` `$defs.scheduler_section` (`additionalProperties: false`, eight properties) and `$defs.executable_identity` (`path`, `real_path`, `size_bytes`, `sha256`, `sha256_skipped`, `container`); `src/pubrun/report/reproducibility.py::_preflight_source` (script branch reads `script_dict.get("size")`), `DEFAULT_MAX_HASH_BYTES`, `_stream_file_digest`, `should_fail_strict`; `src/pubrun/exec_wrapper/identity.py::resolve_executable` (returns `os.path.abspath`) and `DEFAULT_MAX_EXECUTABLE_HASH_BYTES` (64 MiB); `src/pubrun/status.py::_group_key_for_run`, the `--job` filter in `filter_runs`, and the two "Slurm array" tips; `src/pubrun/capture/file_io.py::compute_sample_windows` (one full window up to 3 MiB). Cited tests `tests/test_reproducibility.py` and `tests/test_scheduler.py` do not exist (PR-009). The real scheduler tests are in `tests/test_slurm_grouping.py`.

### Step R2

- Checked: whether a modest executor can perform each E-item and produce each V-item's evidence in order. V-01 to V-03 cited a test file that only E-04 created (PR-010). E-02 left the check-name coexistence and the no-hash case undefined (PR-005, PR-006). E-03 did not say how `array_job_id` is derived, which is the field grouping uses (PR-002). V-01's "multi-MiB" file could be at or below 3 MiB, where sampling is a full read (PR-008). Each item now names its file, its tests, and its exact expected values.

### Step R3

- Checked: privacy and safety of the new behavior. `job_name` from PBS, LSF, or SGE can contain user text, so the plan now requires `_redact_job_name` (PR-004). `src/pubrun/bundle/redact.py` already redacts `scheduler.job_id` and `scheduler.array_job_id` for every kind, so share-safe bundles need no change. The E-02 branch must not execute the recorded binary or run a `--version` probe, which keeps preflight read-only and offline as `compare_with_current_environment` documents (PR-007). Scheduler capture stays zero-subprocess, and V-03 pins it by patching `subprocess.run` and `subprocess.Popen` to raise.

### Step R4

- Checked: engineering soundness, domain invariants, and spec and documentation sync. The returned dict must match the closed schema (PR-001). A bare `JOB_ID` is too generic for SGE detection; `__main__.py` bench detection already requires `SGE_ROOT` or `SGE_O_HOST` (PR-003). Approved spec `rnh8y4` declares PBS, LSF, and SGE detection a non-goal, and `docs/manifest.md` and `docs/functional_spec.md` describe the old behavior (PR-011). The AGENTS.md matrix rule applies to a capture output shape change, and the plan named no `mypy` step (PR-013). Sibling plan `h3m06z` proposes the same `sample_hash` choice and an `exec` preflight branch with different finding names (PR-014).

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
| PR-011 | MEDIUM | UNDER-SCOPE | R4 spec and doc sync | `rnh8y4` spec "Supporting non-Slurm array environment variables in this first iteration" (non-goal) and "Slurm-only detection in v1"; `docs/manifest.md` "currently Slurm"; `docs/functional_spec.md` 11.22 synopsis `--file-level none\|name\|stat\|realpath\|hash`; `status.py` tips "in a Slurm array" | The sync section omitted an approved spec and two documents that describe the old behavior, and user-facing strings still said Slurm only. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | E-04 and the sync section cover all of them; Scope-Paths extended; `status.py` limited to wording. Recommendation strength: strong. |
| PR-012 | MEDIUM | UNDER-SCOPE | S7 execution contract | Original gate paragraph | The gate lacked the paste-actual-output rule, never-push, the scope-fence wording, and conditional runner or executor ownership of the transition. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Five-point execution contract. Recommendation strength: strong. |
| PR-013 | MEDIUM | UNDER-SCOPE | R4 validation discipline | `AGENTS.md` "Matrix-validation discipline"; `.github/workflows/ci.yml` `mypy`, `mypy --platform win32`, `mypy --platform darwin` | A capture output shape change needs CI matrix confirmation, and the plan ran no type checks. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Required tests and V-04 add the three `mypy` checks and record CI matrix confirmation as outstanding until the maintainer pushes. Recommendation strength: medium. |
| PR-014 | MEDIUM | IN-SCOPE | R4 cross-plan overlap | `20261128-a1128-func-02-h3m06z-...ipd.md` E-01 (`sample_hash`) and E-02 (`entrypoint_executable`, `preflight_executable_changed`, `entrypoint_container_image`) | Two pending plans edit the same parser line and the same preflight branch with different finding names. Whichever runs second could add a duplicate or rename a shipped code. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Sibling overlap rule in the checklist; container check assigned to `h3m06z` with a carrier; V-02 accepts the names that shipped first. Recommendation strength: medium. |
| PR-015 | LOW | IN-SCOPE | Lint obligation carriers | `aw ipd lint --phase review-finalize`: `check.ipd-uncarried-obligation` on the deferred rows | Deferred items had no durable carrier. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Each deferred item names `Carrier` or `Carrier-Declined`. Recommendation strength: medium. |

### Decisions

| ID | Question | Chosen | Alternatives considered | Basis | Reversible |
|---|---|---|---|---|---|
| D-1 | Review tier for `1vjfcg` | `standard` | `complex` | Tier Q1 and Q5 yes, Q2 and Q3 no; four items in three related modules | yes |
| D-2 | Should the scheduler section carry environment variables? | No; drop `env_vars` | Add an `env_vars` property to the schema | `schemas/manifest.schema.json` `$defs.scheduler_section` `additionalProperties: false`; `environment.variables` already records variables under `[capture.environment]` policy | yes |
| D-3 | How is `array_job_id` derived for PBS, LSF, and SGE? | PBS: id before `[`; LSF: `LSB_JOBID` when `LSB_JOBINDEX` > 0; SGE: `JOB_ID` when `SGE_TASK_ID` is set and not `undefined` | Always set `array_job_id = job_id` (would group every non-array job) | `status.py::_group_key_for_run`; `filter_runs` `--job` match | yes |
| D-4 | What marks an SGE job? | `JOB_ID` plus `SGE_TASK_ID`, `SGE_ROOT`, or `SGE_O_HOST` | `JOB_ID` alone | `__main__.py` `_sge_markers`; `docs/hpc.md` precedence line | yes |
| D-5 | Do `exec` runs keep `entrypoint_script` beside `entrypoint_executable`? | No; emit only `entrypoint_executable` | Keep both (breaks `--fail-on unknown` for matching runs) | `reproducibility.py::should_fail_strict` `not_checked` rule | yes |
| D-6 | Should this plan verify local container images? | No; assigned to sibling `h3m06z` | Add `entrypoint_container_image` here too | `h3m06z` E-02 already proposes it | yes |
| D-7 | Should the "Slurm array" wording in `status.py` be fixed here or deferred? | Fix here, wording only; add `status.py` to Scope-Paths | Defer to a follow-up plan | `status.py` tips; users of the new schedulers would see wrong advice | yes |
| D-8 | Should this plan edit `CHANGELOG.md`? | No; Carrier-Declined (release-notes workflow) | Add an `### Added` entry | Sibling `hs7ist` records the same convention | yes |
| D-9 | Should the plan be split, given advisory `IPD-Z603` (9 work paths)? | No | Split doc sync into its own child | Three of the paths are wording-only or doc edits; one E-item per module; split adds orchestration without reducing risk | yes |
| D-10 | Should spec `rnh8y4` be amended or a new spec written? | Amend in place, declared in Scope-Paths and the sync section | New spec for non-Slurm capture | AGENTS.md "A PLAN MAY AMEND A SPEC, AND MUST DECLARE IT"; the change is a narrow extension | yes |

### Step S6

- Checked: whether the review's edits need another pass. No `E-*` or `V-*` item was added or removed, and `- Item-Dependencies:` did not change. `- Scope-Paths:` changed (added `src/pubrun/status.py`, `docs/manifest.md`, `docs/functional_spec.md`, and the `rnh8y4` spec file), so rule 1 required another pass. I re-read the full revised plan against R1 to R4 and swept for stale terms (`env_vars`, `test_scheduler.py`, `test_reproducibility.py`, "multi-MiB", `size` vs `size_bytes`, `CHANGELOG.md` in scope, every `E-0n` reference in diagrams, dependencies, Proposed changes, and V-items). The sweep found one defect: after declining the changelog edit, `CHANGELOG.md` was still in Scope-Paths and V-04. I removed both in the same pass. No further findings. `aw ipd lint --phase review-finalize` reports `advisory` only (`IPD-Z603`, 9 work Scope-Paths, addressed in D-9).

AW-REVIEW: DONE
