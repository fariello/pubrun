---
subject: 49qur-map17
subject_type: ipd
---
<!-- aw-managed: review metadata lives in .aw/records/meta/49qur-map17.jsonl; use aw show 49qur-map17; agents read .aw/AGENT_QUICKSTART.md -->
# Review findings: ipd 49qur-map17

## Round 1

### Step P

- Checked: `.aw/records/plans/pending/20261130-a1130-docs-05-49qur-map17-fix-manifest-reference-exec-run-shapes-lock-fields-and-fallb.ipd.md` against `.aw/system/workflows/technical-writing/technical-writing.md` requirements 1 through 12 and `.aw/system/workflows/plan-review/steps/p-proofread.md`.
- Found: `- Concern:` said "three schema fields" when `E-03`, `E-05`, and `MAN-09` cover five (`run.session_id`, `run.profile`, and three `hardware.cpu` fields); line 18 carried legacy `.agents/workflows/` fallback parenthetical boilerplate; line 157 contained two em dashes triggering `IPD-C802` advisories; line 82 recommended dotted `module.function` instead of `path::Symbol`; citations in `E-01`, `E-02`, `E-04`, `## Findings`, and `V-01` used bare symbols or comma-separated path/symbol pairs; and acronyms (`POSIX`, `PID`, `I/O`, `CPU`, `CI`) were unexpanded at first prose use (`PR-003`).

### Proofreading

#### Changes
| Location | Old text summary | New text summary | Reason |
|---|---|---|---|
| `- Concern:` (line 5) | Stated "omits four `.pubrun.lock` fields" and "omits three schema fields" | Stated "four in-process and two `pubrun exec` `.pubrun.lock` fields", `io_counters` `start`/`last` scope, and "five schema-reserved fields" | Fix factual count mismatch with `MAN-09` and sync with `PR-001` (`PR-003`) |
| Line 18 (now line 20) and Validation boilerplate (now line 213) | Legacy `.agents/workflows/` parenthetical and two em dashes (`IPD-C802`) | Clean technical-writing standard pointer and commas matching `51wep-ros36` | Remove legacy boilerplate and clear `IPD-C802` advisories (`PR-003`) |
| `E-01`..`E-05`, `## Project conventions discovered`, `## Findings`, `V-01`, `V-02` | Dotted `module.function` guidance; bare/comma-separated citations; unexpanded `POSIX`, `PID`, `I/O`, `CPU`, `CI` | Canonical `path::Symbol`, `path#Heading text`, and `` `path` "text" `` citations; expanded acronyms on first prose use | `p-proofread.md` Section 11.1 and technical writing Reqs 1, 7, 11 (`PR-003`) |
| `E-01`, `E-03`, `E-04`, `E-05`, `## Findings`, `## Proposed changes`, `V-01`..`V-05` | `status.exit_code` typed as `int` or `absent`; `console` omitted `"off"`/failed exec shape; `E-04` omitted exec lock fields `wrapper_pid` and `exec_wrapper`; `E-05` did not distinguish `io_counters.start`/`last` from `delta`; `E-03` left `output_base_dir` unspecified and used `(observed: ...)` wording | Typed `status.exit_code` as `int`, `null`, or `absent` (noting startup `null`); documented `console` active vs `"off"`/failed exec shapes; added `wrapper_pid`, `exec_wrapper`, and exec lock omissions; distinguished `syscr`/`syscw` (`start`/`last` only) from `delta` (four byte keys); cleaned `capture` wording and full `_resolve_version` chain | Align every planned edit in `docs/manifest.md` with verified runtime code and schema (`PR-001`) |
| `## Required tests / validation`, `V-01`, `V-02`, `V-03` | `V-03` grep escaped backticks inside single quotes (always `exit=1`); table and link checks pointed to `51wep-ros36`; exec probe omitted `PUBRUN_NO_CONFIG_WALK=1` and `--console standard` | Replaced `V-03` grep with `grep -n '"1.0.0"' docs/manifest.md; echo "exit=$?"`; inlined verified table (`mismatched=0`) and link (`broken=0`) scripts; updated exec probe with `PUBRUN_NO_CONFIG_WALK=1` and `--console standard` (`143 15 143 utf-8 True False False`) | Make validation non-tautological, deterministic, and self-contained (`PR-002`) |

#### Issues
| ID | Location | Ambiguity | Information needed | Recommended answer | Recommendation strength |
|---|---|---|---|---|---|

### Step T

- Checked: `.aw/records/plans/pending/20261130-a1130-docs-05-49qur-map17-fix-manifest-reference-exec-run-shapes-lock-fields-and-fallb.ipd.md` front matter, `E-01`..`E-05`, `- Scope-Paths:` (1 path: `docs/manifest.md`), and Set `a1130-docs` orchestrator `63giz-fub32`.
1. No. Updates `docs/manifest.md` only, synchronizing reference documentation with shipped runtime code and `schemas/manifest.schema.json`; no runtime, schema, CLI, or spec contract changes, and all Markdown heading anchors are preserved.
2. No. Touches only `docs/manifest.md` and modifies no code guarding private data, commits, worktree isolation, merges to main, or the sandbox.
3. No. Contains 5 E-items in 1 task group touching 1 file (`Size assessment: standard`).
4. Yes. `- Scope-Paths:` lists `docs/manifest.md`.
5. Yes (bounded). Inaccurate field shapes in the public manifest reference can mislead external manifest consumers (for example expecting `syscr`/`syscw` in `io_counters.delta` or non-null `status.exit_code` in startup manifests), and altering headings would break cross-document anchors.

AW-TIER: standard

### Step R1

- Checked: `docs/manifest.md` (lines 1-833), `src/pubrun/exec_wrapper/runner.py` (lines 1-1324: `_ExecRunRecord._build_timing_dict` lines 356-401, `_ExecRunRecord.to_manifest_dict` lines 403-540, `_write_exec_lock_file` lines 583-638, `run_exec` lines 739-1324), `src/pubrun/exec_wrapper/signals.py` (`ExecSignalForwarder._translate_status` lines 357-378, `to_signals_section` lines 380-390), `src/pubrun/__init__.py` (`_resolve_version` lines 194-233), `src/pubrun/tracker.py` (`Run.__init__` lines 840-875, `Run._write_lock_file` lines 1138-1228, `Run.to_manifest_dict` lines 2880-2936), `src/pubrun/capture/console.py` (`resolve_console_mode` lines 67-120, `ConsoleInterceptor.stop` lines 700-791), `src/pubrun/capture/system_metrics.py` (`get_proc_io` lines 82-119), `src/pubrun/capture/resources.py` (`ResourceWatcher.to_manifest_dict` lines 1185-1223), `src/pubrun/capture/hardware.py` (grep for CPU fields), `src/pubrun/__main__.py` (`exec_parser` `--console` line 5987), `schemas/manifest.schema.json` (`$defs.run` lines 397-455, `$defs.capture` lines 958-1002, `$defs.run_status` lines 1003-1040, `$defs.cpu_record` lines 1491-1536, `$defs.console_stream` lines 1998-2034, `$defs.signals_section` lines 2384-2442), executed plan `51wep-ros36` (lines 186-230), and orchestrator `63giz-fub32`.
- Found: five factual/completeness gaps in `E-01`, `E-03`, `E-04`, and `E-05` (`PR-001`): `io_counters.delta` omits `syscr`/`syscw`; `status.exit_code` is `null` in startup exec manifests; `pubrun exec` omits `stdout`/`stderr`/`combined` when `console.capture_mode == "off"`; `_write_exec_lock_file` writes `wrapper_pid` and `exec_wrapper` and omits `import_mode`/`import_selected_by`/`run_label`; and `capture` rows omitted the `output_base_dir` clarification and defaulted-path rule.

### Step R2

- Checked: `aw ipd lint --phase author --agent` (clean, exit 0, 2 info-only `IPD-C802` advisories on boilerplate line 157), 1:1 E/V bijection (`E-01`..`E-05` <-> `V-01`..`V-05`, `Highest E allocated: 05`), `- Scope-Paths: docs/manifest.md`, `- Item-Dependencies: none`, runtime-demonstration reachability (`V-01` and `V-02` name `run_exec`, `_ExecRunRecord.to_manifest_dict`, `_ExecRunRecord._build_timing_dict`, and `ExecSignalForwarder._translate_status`, verified live printing `143 15 143 utf-8 True False False`), baseline table check (`mismatched=0`) and link check (`broken=0`), and S7 execution contract (all 5 clauses present and compliant).
- Found: `V-03` grep command had backslash-escaped backticks inside single quotes (tautological false pass), table and link scripts referenced `51wep-ros36` instead of being inlined, and the exec-shape probe lacked `PUBRUN_NO_CONFIG_WALK=1` and `--console standard` (`PR-002`).

### Step R3

- Checked: security and privacy across `E-01`..`E-05` (full form).
- Verified: plan edits `docs/manifest.md` only; no secrets, credentials, or personal paths are introduced; and `V-05` runs `python3 scripts/sanitize_paths.py --check --all`.

### Step R4

- Checked: Engineering Rubric (A correctness/data integrity, C architecture/operability, D anti-regression/domain invariants, E testing/verification, F KISS/UX, right-sizing/conceptual density, and spec/documentation sync) plus Set `a1130-docs` orchestrator `63giz-fub32` (zero file overlap across all eight children; `docs/manifest.md` is owned solely by `49qur-map17`, and `examples/minimal-research-workflow/manifest_excerpt.json` is owned by `76qun-wor34`).
- Verified: all 5 E-items are right-sized, cohesive, and executable in focused passes without splitting; heading-preservation invariant protects cross-document anchors; `## Spec / documentation sync` is accurate.

### Step S5

- Checked: `## Open questions` (`None.`), `## Deferred / out of scope (with reason)` (carries valid `- Carrier-Declined:` matching orchestrator `63giz-fub32`), and findings `PR-001`..`PR-003` (all Low Remediation Risk and fixed in place). Zero blocking open questions or human decisions remain.

### Findings

| ID | Severity | Scope | Area | Evidence | Finding | Remediation Risk | Decision | Resolution |
|---|---|---|---|---|---|---|---|---|
| PR-001 | MEDIUM | IN-SCOPE | `r1-references.md` / `r4-engineering.md` A Correctness | `.aw/records/plans/pending/20261130-a1130-docs-05-49qur-map17-fix-manifest-reference-exec-run-shapes-lock-fields-and-fallb.ipd.md:40-44,58,63-67,70` (`E-01`, `E-03`, `E-04`, `E-05`) vs `src/pubrun/capture/resources.py:1215-1222`, `src/pubrun/exec_wrapper/runner.py:269,533,602-631,986-1027,1088,1284-1302`, `src/pubrun/tracker.py:859-862,2909-2910`, `schemas/manifest.schema.json:1024-1029` | Five factual or completeness inaccuracies in planned `docs/manifest.md` edits: (1) `E-05` did not distinguish `io_counters.start`/`last` (which include `syscr`/`syscw`) from `io_counters.delta` (which only includes `rchar`, `wchar`, `read_bytes`, `write_bytes`); (2) `E-01` typed `status.exit_code` as `int` or `absent`, omitting startup-manifest `null` (`int`, `null`, or `absent`); (3) `E-01` omitted that `pubrun exec` writes `encoding`/`line_timestamps` only when console capture is active and log setup succeeds, and omits `stdout`/`stderr`/`combined` when `"off"`; (4) `E-04` omitted the two `pubrun exec` lock-file fields (`wrapper_pid`, `exec_wrapper`) and exec lock omissions (`import_mode`, `import_selected_by`, `run_label`); (5) `E-03` named `output_base_dir` without specifying its clarification or the absolute-when-defaulted case, and used assessment-report wording (`observed:`) in reference prose. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Updated `E-01`, `E-03`, `E-04`, `E-05`, `## Findings`, `## Proposed changes`, `## Scope check`, and `V-01`..`V-05` to match the verified code and schema on all five points (recommendation strength: `very strong`). |
| PR-002 | MEDIUM | UNDER-SCOPE | `r2-executability.md` / `r4-engineering.md` E Testing | `.aw/records/plans/pending/20261130-a1130-docs-05-49qur-map17-fix-manifest-reference-exec-run-shapes-lock-fields-and-fallb.ipd.md:124-128,143-144,170` (`## Required tests / validation`, `V-01`, `V-03`) vs `docs/manifest.md:35`, `51wep-ros36:186-230` | Three validation gaps: (1) `V-03` grep command used backslash-escaped backticks inside single quotes, which search for literal backslashes and falsely pass (`exit=1`) before editing; (2) table-width and link-and-anchor checks pointed to `51wep-ros36` instead of inlining runnable commands; (3) the exec-shape probe omitted `PUBRUN_NO_CONFIG_WALK=1` and `--console standard`, leaving `console.stdout.encoding` and `line_timestamps` unverified. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Replaced the `V-03` command with `grep -n '"1.0.0"' docs/manifest.md; echo "exit=$?"` (confirmed line 35 is the sole match in `docs/manifest.md`); inlined the verified table (`mismatched=0`) and link (`broken=0`) scripts in `## Required tests / validation`; and updated the exec-shape probe with `PUBRUN_NO_CONFIG_WALK=1` and `--console standard` (`143 15 143 utf-8 True False False`) with matching `V-01`/`V-02` assertions (recommendation strength: `very strong`). |
| PR-003 | LOW | IN-SCOPE | `p-proofread.md` / `technical-writing.md` Reqs 1, 7, 11 | `.aw/records/plans/pending/20261130-a1130-docs-05-49qur-map17-fix-manifest-reference-exec-run-shapes-lock-fields-and-fallb.ipd.md:5,18,41-43,49,64,82,88-96,157,160` | `- Concern:` said "three schema fields" while `E-03`/`E-05`/`MAN-09` cover five; line 18 carried legacy `.agents/workflows/` parenthetical boilerplate; line 157 had two em dashes (`IPD-C802`); line 82 recommended dotted `module.function` instead of `path::Symbol`; multiple citations used bare or comma-separated forms; and acronyms (`POSIX`, `PID`, `I/O`, `CPU`, `CI`) were unexpanded at first prose use. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Corrected `- Concern:` count to five schema-reserved fields (and exec lock fields), removed legacy line 18 boilerplate, replaced line 157 em dashes with commas, standardized all citations to `path::Symbol` / `path#Heading text` / `` `path` "text" ``, and expanded acronyms on first prose use (recommendation strength: `strong`). |

### Step S6

- Checked: Round 1 made no additions or removals of `E-*`/`V-*` items and no changes to `- Scope-Paths:` or `- Item-Dependencies:`. Re-read the complete revised plan and confirmed zero stale wording (no `"three schema fields"`, no `int | absent` without `null`, no broken `V-03` grep, no `51wep-ros36` indirection, no legacy `.agents/workflows/` boilerplate) and zero new open questions or ambiguities. Ready to finalize (`Step S7`).

AW-REVIEW: DONE
