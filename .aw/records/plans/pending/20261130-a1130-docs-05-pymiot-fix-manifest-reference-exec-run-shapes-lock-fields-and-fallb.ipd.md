# IPD: Fix manifest reference exec-run shapes, lock fields, and fallback values

- Date: 2026-11-30
- Kind: child
- Concern: `docs/manifest.md` documents the in-process Python manifest but not several shapes a `pubrun exec` manifest has: `status.exit_code` and `status.signal`, console `encoding` and `line_timestamps`, the timing keys exec omits, the missing `pubrun_imports` section, and a `signals.exit_code` of `128 + N` after a signal. It also states a stale `library_version` fallback (`"1.0.0"`), omits four `.pubrun.lock` fields, says `capture.run_dir` is a full path when it can be relative, omits two `io_counters` keys, and omits three schema fields pubrun never writes.
- Scope: `docs/manifest.md`.
- Scope-Paths: docs/manifest.md
- Item-Dependencies: none
- Status: to-review
- Work-Kind: chore
- Priority: medium
- Set: a1130-docs
- Order: 5
- Highest E allocated: 05
- Author: OpenCode Claude Opus 5.5
- Id: pymiot

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md` (`.agents/workflows/technical-writing/technical-writing.md` in a legacy-layout install), including requirement 12 (diagrams).

## Workflow history

- 2026-12-01 to-review (aw set): Authored from /assess documentation
- 2026-11-30 /assess documentation (OpenCode Claude Opus 5.5): assessed; proposed 5 documentation fixes for 10 verified findings in `docs/manifest.md`.
- 2026-11-30 draft (OpenCode Claude Opus 5.5): created.

## Goal

Make `docs/manifest.md` describe every field a consumer can find in a manifest written by either `import pubrun` or `pubrun exec`, so tools parsing manifests from the reference handle both shapes.

## Detailed Implementation Checklist (TODO)

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: write for a modest executor that cannot hold much in its head. Each E-item is one step (one concern, about one file, executable in one focused pass) and its V-item names each unit it covers with its own check; a plan stays at about 5 E-items and 8 work Scope-Paths, else split it into more child plans (guidance, `IPD-Z603`). Accepted execution states: blocked, failed, pending, performed; terminal gate demands 'performed'.

### Task group 1: Fix `docs/manifest.md`

Invariant for every E-item in this plan: do not add, remove, or change any Markdown heading line (`#` to `######`) in `docs/manifest.md`; other documents link to its anchors (for example `manifest.md#meta-snapshot`). Add no em dash (U+2014) or en dash (U+2013) to any added or edited line; `AGENTS.md` forbids them in user-facing prose. Keep every table row's cell count equal to its header's.

Background, verified at assessment time with `pubrun exec -- sh -c 'echo hi; kill -TERM $$'`: the manifest's `status` was `{"outcome": "interrupted", "exit_code": 143, "signal": 15, ...}`, `signals.exit_code` was `143`, `timing` had `cpu_time_seconds` but no `hardware_wait_seconds` or `background_hardware_seconds`, and there was no `pubrun_imports` key.

- [ ] E-01 Document the `pubrun exec` status, signals, and console shapes:
  - **`## \`status\`` table**: add rows `exit_code` (int \| absent; present on `pubrun exec` runs: the wrapped command's exit code) and `signal` (int \| null \| absent; present on `pubrun exec` runs: the number of the signal that terminated the command, else `null`) (`src/pubrun/exec_wrapper/runner.py`, `_ExecRunRecord.to_manifest_dict`).
  - **`## \`signals\`` table, `exit_code` row**: add that on `pubrun exec` runs a command killed by signal N records `128 + N` (`src/pubrun/exec_wrapper/signals.py`), for example `143` for `SIGTERM`.
  - **`## \`console\`` table, `stdout` and `stderr` rows**: add that `pubrun exec` also writes `encoding` (always `"utf-8"`) and `line_timestamps` (bool; `true` for `standard` and `deep` modes) in those objects (`src/pubrun/exec_wrapper/runner.py::run_exec`).
  - Depends on: none
  - Expected outcome: The `status`, `signals`, and `console` tables describe the exec-run fields.
  - Execution state: pending

- [ ] E-02 Document the exec timing and `pubrun_imports` omissions:
  - **`## \`timing\`` table, `hardware_wait_seconds` and `background_hardware_seconds` rows**: add that both are absent on `pubrun exec` runs (`_ExecRunRecord._build_timing_dict` does not write them).
  - **`## \`pubrun_imports\`` lead paragraph**: add that the section is absent on `pubrun exec` manifests, because no Python import selects a mode in the wrapper process.
  - Depends on: E-01
  - Expected outcome: A consumer reading the reference knows which keys an exec manifest omits.
  - Execution state: pending

- [ ] E-03 Fix the `run` and `capture` tables:
  - **`## \`run\`` table, `library_version` row**: change the fallback `"1.0.0"` to `"0.0.0+unknown"` (`src/pubrun/__init__.py::_resolve_version`, comment "Deterministic unknown fallback (replaces stale \"1.0.0\")").
  - **Same table**: add a sentence below the table that `schemas/manifest.schema.json` also defines `run.session_id` and `run.profile`, which pubrun does not write.
  - **`## \`capture\`` table, `output_base_dir` and `run_dir` rows**: replace "Full path to this run's directory." with "Path to this run's directory, as configured: relative when `output_dir` is relative (observed: `PUBRUN_OUTPUT_DIR=./out` records `out/pubrun-...`)."
  - Depends on: E-02
  - Expected outcome: The `run` and `capture` rows match `_resolve_version` and the observed relative path.
  - Execution state: pending

- [ ] E-04 Fix the `## Lock File (\`.pubrun.lock\`)` table:
  - Add rows for the four optional fields `src/pubrun/tracker.py`, `Run._write_lock_file`, writes and the table omits: `run_label` (string, omitted when unset), `parent_run_id` (string, present under `PUBRUN_PARENT_RUN_ID`), `module_name` (string, present for `python -m` runs), and `inline_code` (string, present for `python -c` runs). Describe each the same way the matching `invocation` or `run` field is described.
  - Depends on: E-03
  - Expected outcome: Every key `_write_lock_file` can write appears in the lock-file table.
  - Execution state: pending

- [ ] E-05 Fix the `resources.io_counters` and `hardware.cpu` descriptions:
  - **`## \`resources\`` table, `io_counters` row**: add `syscr` and `syscw` (read and write system-call counts) to the listed keys (`src/pubrun/capture/system_metrics.py::get_proc_io`, `wanted` set).
  - **`### \`hardware.cpu\`` table**: add a sentence below it that `schemas/manifest.schema.json` (`$defs.cpu_record`) also defines `physical_cores`, `clock_speed_mhz`, and `floating_point_precision`, which current capture does not write.
  - Depends on: E-04
  - Expected outcome: The `io_counters` keys and reserved CPU fields match `get_proc_io` and the schema.
  - Execution state: pending

## Project conventions discovered (Step 0)

- `AGENTS.md` forbids em and en dashes (U+2014, U+2013) in user-facing prose.
- `docs/manifest.md` already documents schema-reserved fields with a "Schema-reserved optional field (not populated by current runtime capture)" phrasing (`subprocesses` `resolved_executable`); reuse it.
- `## Matrix-validation discipline` in `AGENTS.md` covers schema and output-shape changes; this plan changes neither, only their documentation.
- No test under `tests/` reads `docs/manifest.md`.
- Cite code by SYMBOL (`module.function`) or by a quoted content string, with a line number only appended to one of those and never alone: an offset expires before this plan executes (advisory `IPD-C801`).

## Findings

| ID | Severity | Remediation Risk | Persona | Evidence | Finding |
|---|---|---|---|---|---|
| MAN-01 | Medium | Low | Tool author | `## status` vs `_ExecRunRecord.to_manifest_dict` | Exec manifests carry `status.exit_code` and `status.signal`; undocumented. |
| MAN-02 | Low | Low | Tool author | `## console` vs `exec_wrapper/runner.py::run_exec` | Exec console objects carry `encoding` and `line_timestamps`; undocumented. |
| MAN-03 | Low | Low | Tool author | `run.library_version` vs `src/pubrun/__init__.py::_resolve_version` | The fallback is `"0.0.0+unknown"`, not `"1.0.0"`. |
| MAN-04 | Low | Low | Operator | Lock-file table vs `Run._write_lock_file` | `run_label`, `parent_run_id`, `module_name`, `inline_code` are omitted. |
| MAN-05 | Low | Low | Tool author | `## timing` vs `_ExecRunRecord._build_timing_dict` | Exec omits two hardware timing keys; undocumented. |
| MAN-06 | Low | Low | Tool author | `## pubrun_imports` vs observed exec manifest | The section is absent from exec manifests; undocumented. |
| MAN-07 | Low | Low | Tool author | `capture.run_dir` vs observed relative path | Documented as a full path; it is relative when `output_dir` is relative. |
| MAN-08 | Low | Low | Tool author | `io_counters` vs `get_proc_io` | `syscr`/`syscw` omitted. |
| MAN-09 | Low | Low | Tool author | `hardware.cpu`, `run` vs `schemas/manifest.schema.json` | Five schema-defined fields pubrun never writes are not flagged as reserved. |
| MAN-10 | Low | Low | Tool author | `signals.exit_code` vs observed `143` | Exec records `128 + N` after a signal; the row lists only clean, exception, and `SystemExit` codes. |

## Proposed changes (ordered, validatable)

1. Document exec `status`, `signals`, and `console` fields (E-01; Remediation Risk: Low).
2. Document exec timing and `pubrun_imports` omissions (E-02; Remediation Risk: Low).
3. Fix the `library_version` fallback, reserved `run` fields, and relative `run_dir` (E-03; Remediation Risk: Low).
4. Add four lock-file fields (E-04; Remediation Risk: Low).
5. Add `syscr`/`syscw` and the reserved CPU fields (E-05; Remediation Risk: Low).

## Deferred / out of scope (with reason)

- Removing the never-written `run.session_id`, `run.profile`, and three `cpu_record` fields from `schemas/manifest.schema.json`, or populating them: Remediation Risk Medium on Compatibility, because a schema change needs the full CI matrix and may affect external validators. Recorded in orchestrator `236ru9`.
  - Carrier-Declined: Schema change outside this documentation-only Set.

## Scope check

- Over-scope: none. Only `docs/manifest.md` changes.
- Under-scope: none. The example `manifest_excerpt.json` is owned by sibling `ykopkz`.
- No other plan in Set `a1130-docs` declares `docs/manifest.md`.
- Diagram (technical-writing requirement 12): not added. The edits are table rows with no flow to depict.

## Required tests / validation

- Diff inspection of `docs/manifest.md`.
- Exec-shape probe (code path `pubrun exec`, `_ExecRunRecord.to_manifest_dict`). Paste its output:

  ```sh
  export PUBRUN_OUTPUT_DIR="$(mktemp -d)"; PYTHONPATH=src python3 -m pubrun exec -- sh -c 'kill -TERM $$' >/dev/null 2>&1
  python3 -c "import json,glob,os; m=json.load(open(glob.glob(os.environ['PUBRUN_OUTPUT_DIR']+'/*/manifest.json')[0])); print(m['status'].get('exit_code'), m['status'].get('signal'), m['signals']['exit_code'], 'pubrun_imports' in m, 'hardware_wait_seconds' in m['timing'])"
  rm -rf "$PUBRUN_OUTPUT_DIR"; unset PUBRUN_OUTPUT_DIR
  ```

  At assessment time it printed `143 15 143 False False`.
- Dash check. The command must print nothing and report `exit=1`:

  ```sh
  git diff -U0 -- docs/manifest.md | grep '^+' | grep -v '^+++' | grep -nP '[\x{2013}\x{2014}]'; echo "exit=$?"
  ```

- Heading check. The command must print nothing and report `exit=1`:

  ```sh
  git diff -U0 -- docs/manifest.md | grep -E '^[-+]#{1,6} '; echo "exit=$?"
  ```

- Table check. Reuse the table-width script from executed plan `pqcx6o` `## Required tests / validation` on `docs/manifest.md`; it must print `mismatched=0`.
- Link and anchor check. Reuse the link script from executed plan `pqcx6o` on `README.md docs/*.md`; it must print `broken=0`.
- `python3 scripts/sanitize_paths.py --check --all` exits 0.

## Spec / documentation sync

- Pure documentation synchronization with shipped code; no runtime or schema behavior changes.

## Open questions

None.

## Validation and cross-check (verify before reporting done)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'. Runtime-demonstration reachability rule: for each `V-*` item demanding the software be observed acting (such as a run, a dispatch, or a transition)—as distinct from items demanding a diff, a file's content, or a test result, which are reachable by construction—name the code path that produces the observation or the sibling `E-*` that creates it, else the demand is UNDER-SCOPE.

- [ ] V-01 validates E-01
  - Required evidence: Pasted `git diff -- docs/manifest.md` hunks adding `status.exit_code`, `status.signal`, the `128 + N` sentence, and `encoding`/`line_timestamps`. Pasted exec-shape probe output whose first three values match the documented fields (code path `_ExecRunRecord.to_manifest_dict`).
  - Observed evidence:
  - Result: pending

- [ ] V-02 validates E-02
  - Required evidence: Pasted `git diff -- docs/manifest.md` hunks for the two timing rows and the `pubrun_imports` lead, and the last two probe values (`False False`) they describe.
  - Observed evidence:
  - Result: pending

- [ ] V-03 validates E-03
  - Required evidence: Pasted `git diff -- docs/manifest.md` hunks for `library_version`, the reserved `run` fields sentence, and the `run_dir` row. Pasted output of `grep -n 'fallback \`"1.0.0"\`' docs/manifest.md; echo "exit=$?"` showing `exit=1`.
  - Observed evidence:
  - Result: pending

- [ ] V-04 validates E-04
  - Required evidence: Pasted `git diff -- docs/manifest.md` hunk adding the `run_label`, `parent_run_id`, `module_name`, and `inline_code` rows, and pasted table check `mismatched=0`.
  - Observed evidence:
  - Result: pending

- [ ] V-05 validates E-05
  - Required evidence: Pasted `git diff -- docs/manifest.md` hunks for `syscr`/`syscw` and the reserved CPU sentence. Pasted dash-check `exit=1`, heading-check `exit=1`, `mismatched=0`, `broken=0`, and `python3 scripts/sanitize_paths.py --check --all; echo "exit=$?"` showing `exit=0`.
  - Observed evidence:
  - Result: pending

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

Execution begins only after a human approves this plan (`- Status: approved`). This assessment workflow does not execute the plan.

Execution contract:
1. Precondition: wait for human approval (`- Status: approved`). No blocking open questions exist.
2. Scope declaration: `- Scope-Paths:` declares the one path this plan changes. If an out-of-scope edit proves necessary, make it and justify it at finalize (`--scope-reason <path>=<why>`); acknowledge any declared path left unmodified (`--scope-ack`).
3. Validation honesty: run every command in `## Required tests / validation` after the final edit and paste the actual output into each `V-*` item. Never claim a check passed without pasting its output.
4. Commit discipline: commit through `aw commit pymiot -- docs/manifest.md`. Never use `git add -A` or raw `git commit`, and never push without explicit human instruction.
5. Lifecycle transition: the plan reaches `executed/` through `aw ipd finalize pymiot`, never a hand-run `git mv`. When a runner (`aw oc run` or `aw agy run`) drives execution, the runner finalizes; otherwise the executor runs it. Finalize only once every `E-*` is `performed`, every `V-*` is `pass`, and `aw ipd lint --phase pre-transition` reports `conforming`.
