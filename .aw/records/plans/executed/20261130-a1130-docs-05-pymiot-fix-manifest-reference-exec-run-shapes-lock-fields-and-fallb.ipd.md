# IPD: Fix manifest reference exec-run shapes, lock fields, and fallback values

- Date: 2026-11-30
- Kind: child
- Concern: `docs/manifest.md` documents the in-process Python manifest but not several shapes a `pubrun exec` manifest has: `status.exit_code` and `status.signal`, console `encoding` and `line_timestamps` (and the `"off"` suppression shape), the timing keys exec omits, the missing `pubrun_imports` section, and a `signals.exit_code` of `128 + N` after a signal. It also states a stale `library_version` fallback (`"1.0.0"`), omits four in-process and two `pubrun exec` `.pubrun.lock` fields, says `capture.run_dir` is a full path when it can be relative, omits two `io_counters` keys (in `start`/`last` only), and omits five schema-reserved fields pubrun never writes (`run.session_id`, `run.profile`, and three `hardware.cpu` fields).
- Scope: `docs/manifest.md`.
- Scope-Paths: docs/manifest.md
- Item-Dependencies: none
- Status: executed
- Readiness: go-pending-approval
- Review-Depth: standard
- Work-Kind: chore
- Priority: medium
- Set: a1130-docs
- Order: 5
- Highest E allocated: 05
- Author: OpenCode Claude Opus 5.5
- Id: pymiot

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md`, including requirement 12 (diagrams).

## Workflow history

- 2026-12-01 executed (aw agy run model=Gemini-4-Neon-High): aw agy run self-finalize: pymiot verified (set a1130-docs, attempt 1).
- 2026-12-01 approved (aw set): status set to approved
- 2026-12-01 /plan-review (Antigravity / Gemini 4 Neon (High)): APPROVE WITH REVISIONS APPLIED; PR-001..PR-003
- 2026-12-01 to-review (aw set): Authored from /assess documentation
- 2026-11-30 /assess documentation (OpenCode Claude Opus 5.5): assessed; proposed 5 documentation fixes for 10 verified findings in `docs/manifest.md`.
- 2026-11-30 draft (OpenCode Claude Opus 5.5): created.

## Goal

Make `docs/manifest.md` describe every field a consumer can find in a manifest or `.pubrun.lock` file written by either `import pubrun` or `pubrun exec`, so tools parsing manifests from the reference handle both shapes accurately.

## Detailed Implementation Checklist (TODO)

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: write for a modest executor that cannot hold much in its head. Each E-item is one step (one concern, about one file, executable in one focused pass) and its V-item names each unit it covers with its own check; a plan stays at about 5 E-items and 8 work Scope-Paths, else split it into more child plans (guidance, `IPD-Z603`). Accepted execution states: blocked, failed, pending, performed; terminal gate demands 'performed'.

### Task group 1: Fix `docs/manifest.md`

Invariant for every E-item in this plan: do not add, remove, or change any Markdown heading line (`#` to `######`) in `docs/manifest.md`; other documents link to its anchors (for example `docs/manifest.md#Meta Snapshot`, anchor `manifest.md#meta-snapshot`). Add no em dash (U+2014) or en dash (U+2013) to any added or edited line; `AGENTS.md` forbids them in user-facing prose. Keep every table row's cell count equal to its header's.

Background, verified at assessment and review time with `pubrun exec --console standard -- sh -c 'echo hi; kill -TERM $$'`: the finalized manifest's `status` was `{"outcome": "interrupted", "exit_code": 143, "signal": 15, ...}`, `signals.exit_code` was `143`, `console.stdout` had `"encoding": "utf-8"` and `"line_timestamps": true`, `timing` had `cpu_time_seconds` but no `hardware_wait_seconds` or `background_hardware_seconds`, and there was no `pubrun_imports` key.

- [x] E-01 Document the `pubrun exec` status, signals, and console shapes:
  - **`docs/manifest.md#status` table**: add rows `exit_code` (`int | null | absent`; present on `pubrun exec` runs: `null` in the startup manifest before the wrapped command exits, then the wrapped command's exit code once finalized, including `128 + N` when terminated by signal `N`; absent on in-process Python runs) and `signal` (`int | null | absent`; present on `pubrun exec` runs: the positive Portable Operating System Interface (POSIX) signal number that terminated the wrapped command, else `null`; absent on in-process Python runs) (`src/pubrun/exec_wrapper/runner.py::_ExecRunRecord.to_manifest_dict`, `schemas/manifest.schema.json` `$defs.run_status`).
  - **`docs/manifest.md#signals` table, `exit_code` row**: add that on `pubrun exec` runs, a command killed by POSIX signal `N` records `128 + N` (for example `143` for `SIGTERM`, signal 15) (`src/pubrun/exec_wrapper/signals.py::ExecSignalForwarder._translate_status`).
  - **`docs/manifest.md#console` table, `stdout` and `stderr` rows**: add that on `pubrun exec` runs with active console capture (`"basic"`, `"standard"`, or `"deep"`) when log setup succeeds, those objects also include `encoding` (always `"utf-8"`) and `line_timestamps` (`bool`: `true` for `"standard"` and `"deep"`, `false` for `"basic"`). Note in the paragraph below the table (or in those rows) that when `capture_mode` is `"off"` on `pubrun exec`, the section contains only `capture_mode` and `capture_state: {"status": "suppressed"}` (`stdout`, `stderr`, and `combined` are omitted), and when `pubrun exec` log setup fails, `stdout` and `stderr` omit `encoding` and `line_timestamps` (`src/pubrun/exec_wrapper/runner.py::run_exec`).
  - Depends on: none
  - Expected outcome: The `status`, `signals`, and `console` sections in `docs/manifest.md` describe the exact `pubrun exec` field shapes, including startup `null` and `"off"` suppression.
  - Execution state: performed

- [x] E-02 Document the exec timing and `pubrun_imports` omissions:
  - **`docs/manifest.md#timing` table, `hardware_wait_seconds` and `background_hardware_seconds` rows**: add that both are absent on `pubrun exec` runs (`src/pubrun/exec_wrapper/runner.py::_ExecRunRecord._build_timing_dict` does not write them, because `pubrun exec` captures hardware synchronously before spawning the child).
  - **`docs/manifest.md#pubrun_imports` lead paragraph**: add that this top-level section is absent on `pubrun exec` manifests, because no Python import selects a mode in the wrapper process (`src/pubrun/exec_wrapper/runner.py::_ExecRunRecord.to_manifest_dict`).
  - Depends on: E-01
  - Expected outcome: A consumer reading `docs/manifest.md` knows which timing keys and top-level sections a `pubrun exec` manifest omits.
  - Execution state: performed

- [x] E-03 Fix the `run` and `capture` tables:
  - **`docs/manifest.md#run` table, `library_version` row**: change the fallback `"1.0.0"` to `"0.0.0+unknown"` and state the resolution chain: resolved from `importlib.metadata`, a verified source checkout's `pyproject.toml`, or packaged `_build_meta.json`, falling back to `"0.0.0+unknown"` when metadata is unavailable (`src/pubrun/__init__.py::_resolve_version` `"Deterministic unknown fallback (replaces stale \"1.0.0\")"`).
  - **Same section**: directly below the `## run` table (before `**library_commit resolution semantics:**`), add a sentence matching `docs/manifest.md#hardware.gpus[]`: `` `schemas/manifest.schema.json` (`$defs.run`) also defines `session_id` and `profile` as schema-reserved optional fields (not populated by current runtime capture). ``
  - **`docs/manifest.md#capture` table, `output_base_dir` and `run_dir` rows**: clarify on `output_base_dir` that it follows the configured `output_dir` (relative when `output_dir` is relative, absolute when `output_dir` is absolute or defaulted to `<cwd>/runs`), and replace `"Full path to this run's directory."` on `run_dir` with `"Path to this run's directory, as configured: relative when `output_dir` is relative (for example `out/pubrun-...` under `PUBRUN_OUTPUT_DIR=./out`), or absolute when `output_dir` is absolute or defaulted."` (`src/pubrun/tracker.py::Run.__init__`, `src/pubrun/tracker.py::Run.to_manifest_dict`, `src/pubrun/exec_wrapper/runner.py::run_exec`, `src/pubrun/exec_wrapper/runner.py::_ExecRunRecord.to_manifest_dict`).
  - Depends on: E-02
  - Expected outcome: The `run` and `capture` sections match `src/pubrun/__init__.py::_resolve_version`, `schemas/manifest.schema.json` (`$defs.run`), and configured relative or absolute run paths.
  - Execution state: performed

- [x] E-04 Fix the `docs/manifest.md#Lock File (.pubrun.lock)` table:
  - Add rows for the four optional fields written by `src/pubrun/tracker.py::Run._write_lock_file` that the table omits: `run_label` (`string`; optional user-supplied human-readable label for the run, omitted when unset; in-process Python runs only), `parent_run_id` (`string`; optional parent run identifier when explicitly recorded under an active `PUBRUN_PARENT_RUN_ID`, omitted when unset; written by both in-process and `pubrun exec` runs), `module_name` (`string`; optional resolved Python module or package name for `python -m <module>` runs, omitted otherwise), and `inline_code` (`string`; optional whitespace-collapsed, bounded, redacted preview of inline code for `python -c` runs, omitted otherwise). Describe each consistently with the matching `invocation` or `run` field.
  - Add rows for the two `pubrun exec` lock-file fields written by `src/pubrun/exec_wrapper/runner.py::_write_exec_lock_file` that the table omits: `wrapper_pid` (`int`; present on `pubrun exec` runs only: Process Identifier (PID) of the `pubrun exec` wrapper process, while `pid` holds the wrapped child's PID) and `exec_wrapper` (`bool`; `true` on `pubrun exec` runs, absent on in-process Python runs).
  - Clarify on `pid`, `import_mode`, and `import_selected_by` (or in a concise note below the table) that on `pubrun exec` runs, `pid` holds the wrapped child's PID and `import_mode` and `import_selected_by` are omitted.
  - Depends on: E-03
  - Expected outcome: Every key written by `src/pubrun/tracker.py::Run._write_lock_file` or `src/pubrun/exec_wrapper/runner.py::_write_exec_lock_file` appears accurately in the lock-file table.
  - Execution state: performed

- [x] E-05 Fix the `resources.io_counters` and `hardware.cpu` descriptions:
  - **`docs/manifest.md#resources` table, `io_counters` row**: update the key list to distinguish `start`/`last` from `delta`: `start` and `last` include `rchar`/`wchar` (bytes through `read()`/`write()`, including cache), `read_bytes`/`write_bytes` (bytes to/from storage), and `syscr`/`syscw` (read and write system-call counts) (`src/pubrun/capture/system_metrics.py::get_proc_io`), whereas `delta` contains only the four byte counters `rchar`, `wchar`, `read_bytes`, and `write_bytes` (`src/pubrun/capture/resources.py::ResourceWatcher.to_manifest_dict`). Do not state that `syscr` or `syscw` appear in `delta`.
  - **`docs/manifest.md#hardware.cpu` table**: add a sentence directly below the table matching `docs/manifest.md#hardware.gpus[]`: `` `schemas/manifest.schema.json` (`$defs.cpu_record`) also defines `physical_cores`, `clock_speed_mhz`, and `floating_point_precision` as schema-reserved optional fields (not populated by current runtime capture). ``
  - Depends on: E-04
  - Expected outcome: The `io_counters` input/output (I/O) keys (including the `start`/`last` versus `delta` split) and the schema-reserved Central Processing Unit (CPU) fields match `get_proc_io`, `ResourceWatcher.to_manifest_dict`, and `schemas/manifest.schema.json`.
  - Execution state: performed

## Project conventions discovered (Step 0)

- `AGENTS.md` forbids em and en dashes (U+2014, U+2013) in user-facing prose.
- `docs/manifest.md` already documents schema-reserved fields with `"Schema-reserved optional field (not populated by current runtime capture)"` (`subprocesses` `resolved_executable`) and `` `schemas/manifest.schema.json` (`$defs.gpu_record`) also defines ... `` (`hardware.gpus[]`); reuse that phrasing.
- `AGENTS.md#Matrix-validation discipline` covers schema and output-shape changes; this plan changes neither, only their documentation.
- No test under `tests/` or `.github/` reads `docs/manifest.md` (verified statically with `grep -rn "manifest\.md" tests/ .github/` exiting `1`).
- Cite code and documentation using canonical forms: `path::Symbol` (for example `src/pubrun/exec_wrapper/runner.py::_ExecRunRecord.to_manifest_dict`), `path#Heading text`, or `` `path` "quoted text" `` (spec Section 11.1; a line number may follow as a hint, never alone).

## Findings

| ID | Severity | Remediation Risk | Persona | Evidence | Finding |
|---|---|---|---|---|---|
| MAN-01 | Medium | Low | Tool author | `docs/manifest.md#status` vs `src/pubrun/exec_wrapper/runner.py::_ExecRunRecord.to_manifest_dict` | Exec manifests carry `status.exit_code` (`null` in startup manifest, `int` finalized) and `status.signal`; undocumented. |
| MAN-02 | Low | Low | Tool author | `docs/manifest.md#console` vs `src/pubrun/exec_wrapper/runner.py::run_exec` | Exec console objects carry `encoding` and `line_timestamps` when active, and omit `stdout`/`stderr`/`combined` when `"off"`; undocumented. |
| MAN-03 | Low | Low | Tool author | `docs/manifest.md#run` (`library_version`) vs `src/pubrun/__init__.py::_resolve_version` | The fallback is `"0.0.0+unknown"`, not `"1.0.0"`. |
| MAN-04 | Low | Low | Operator | `docs/manifest.md#Lock File (.pubrun.lock)` vs `src/pubrun/tracker.py::Run._write_lock_file`, `src/pubrun/exec_wrapper/runner.py::_write_exec_lock_file` | `run_label`, `parent_run_id`, `module_name`, `inline_code`, `wrapper_pid`, and `exec_wrapper` are omitted, and exec lock-file omissions (`import_mode`, `import_selected_by`) are undocumented. |
| MAN-05 | Low | Low | Tool author | `docs/manifest.md#timing` vs `src/pubrun/exec_wrapper/runner.py::_ExecRunRecord._build_timing_dict` | Exec omits `hardware_wait_seconds` and `background_hardware_seconds`; undocumented. |
| MAN-06 | Low | Low | Tool author | `docs/manifest.md#pubrun_imports` vs `src/pubrun/exec_wrapper/runner.py::_ExecRunRecord.to_manifest_dict` | The `pubrun_imports` section is absent from exec manifests; undocumented. |
| MAN-07 | Low | Low | Tool author | `docs/manifest.md#capture` (`run_dir`, `output_base_dir`) vs `src/pubrun/tracker.py::Run.__init__`, `src/pubrun/exec_wrapper/runner.py::run_exec` | `run_dir` is documented as a full path, but it is relative when `output_dir` is relative and absolute when absolute or defaulted. |
| MAN-08 | Low | Low | Tool author | `docs/manifest.md#resources` (`io_counters`) vs `src/pubrun/capture/system_metrics.py::get_proc_io`, `src/pubrun/capture/resources.py::ResourceWatcher.to_manifest_dict` | `syscr` and `syscw` are emitted in `io_counters.start` and `io_counters.last` (not in `delta`) and are omitted from the reference. |
| MAN-09 | Low | Low | Tool author | `docs/manifest.md#hardware.cpu`, `docs/manifest.md#run` vs `schemas/manifest.schema.json` (`$defs.cpu_record`, `$defs.run`) | Five schema-defined fields pubrun never writes (`run.session_id`, `run.profile`, and three CPU fields) are not flagged as schema-reserved. |
| MAN-10 | Low | Low | Tool author | `docs/manifest.md#signals` (`exit_code`) vs `src/pubrun/exec_wrapper/signals.py::ExecSignalForwarder._translate_status` | Exec records `128 + N` after POSIX signal `N`; the row lists only clean, exception, and `SystemExit` codes. |

## Proposed changes (ordered, validatable)

1. Document `pubrun exec` `status`, `signals`, and `console` fields (including startup `null` and `"off"` suppression) (E-01; Remediation Risk: Low).
2. Document `pubrun exec` timing and `pubrun_imports` omissions (E-02; Remediation Risk: Low).
3. Fix the `library_version` fallback chain, schema-reserved `run` fields, and relative/absolute `capture` paths (E-03; Remediation Risk: Low).
4. Add four in-process and two `pubrun exec` lock-file fields and note exec lock-file omissions (E-04; Remediation Risk: Low).
5. Document `syscr`/`syscw` in `io_counters.start`/`last` (not `delta`) and the schema-reserved CPU fields (E-05; Remediation Risk: Low).

## Deferred / out of scope (with reason)

- Removing the never-written `run.session_id`, `run.profile`, and three `$defs.cpu_record` fields from `schemas/manifest.schema.json`, or populating them: Remediation Risk Medium on Compatibility, because a schema change needs the full Continuous Integration (CI) matrix and may affect external validators. Recorded in orchestrator `236ru9`.
  - Carrier-Declined: Schema change outside this documentation-only Set.

## Scope check

- Over-scope: none. Only `docs/manifest.md` changes.
- Under-scope: none after review. Review added the `pubrun exec` lock-file fields (`wrapper_pid`, `exec_wrapper`), `status.exit_code` startup `null`, `console` `"off"` omission, and the `io_counters` `start`/`last` versus `delta` key split. The example `manifest_excerpt.json` is owned by sibling `ykopkz`.
- No other plan in Set `a1130-docs` declares `docs/manifest.md`.
- Diagram (technical-writing requirement 12): not added. The edits update reference table rows and short notes in a single file with no entity relationships, branches, loops, or lifecycle to depict.

## Required tests / validation

- Diff inspection of `docs/manifest.md`.
- Exec-shape probe (code paths `src/pubrun/exec_wrapper/runner.py::run_exec`, `src/pubrun/exec_wrapper/runner.py::_ExecRunRecord.to_manifest_dict`, `src/pubrun/exec_wrapper/runner.py::_ExecRunRecord._build_timing_dict`, and `src/pubrun/exec_wrapper/signals.py::ExecSignalForwarder._translate_status`). Paste its output:

  ```sh
  export PUBRUN_OUTPUT_DIR="$(mktemp -d)" PUBRUN_NO_CONFIG_WALK=1
  PYTHONPATH=src python3 -m pubrun exec --console standard -- sh -c 'echo hi; kill -TERM $$' >/dev/null 2>&1
  python3 -c "import json,glob,os; m=json.load(open(glob.glob(os.environ['PUBRUN_OUTPUT_DIR']+'/*/manifest.json')[0])); print(m['status'].get('exit_code'), m['status'].get('signal'), m['signals']['exit_code'], m['console']['stdout'].get('encoding'), m['console']['stdout'].get('line_timestamps'), 'pubrun_imports' in m, 'hardware_wait_seconds' in m['timing'])"
  rm -rf "$PUBRUN_OUTPUT_DIR"; unset PUBRUN_OUTPUT_DIR PUBRUN_NO_CONFIG_WALK
  ```

  At review time it printed `143 15 143 utf-8 True False False`.
- Stale fallback check. The command must print nothing and report `exit=1`:

  ```sh
  grep -n '"1.0.0"' docs/manifest.md; echo "exit=$?"
  ```

- Dash check. The command must print nothing and report `exit=1`:

  ```sh
  git diff -U0 -- docs/manifest.md | grep '^+' | grep -v '^+++' | grep -nP '[\x{2013}\x{2014}]'; echo "exit=$?"
  ```

- Heading check. The command must print nothing and report `exit=1`:

  ```sh
  git diff -U0 -- docs/manifest.md | grep -E '^[-+]#{1,6} '; echo "exit=$?"
  ```

- Table check. Must print `mismatched=0`:

  ```sh
  python3 - docs/manifest.md <<'PY'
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

- Link and anchor check. Must print `broken=0`:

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

- Path-leak check: `python3 scripts/sanitize_paths.py --check --all; echo "exit=$?"` must report `exit=0`.

## Spec / documentation sync

- Pure documentation synchronization with shipped code; no runtime or schema behavior changes.

## Open questions

None.

## Validation and cross-check (verify before reporting done)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'. Runtime-demonstration reachability rule: for each `V-*` item demanding the software be observed acting (such as a run, a dispatch, or a transition), as distinct from items demanding a diff, a file's content, or a test result, which are reachable by construction, name the code path that produces the observation or the sibling `E-*` that creates it, else the demand is UNDER-SCOPE.

- [x] V-01 validates E-01
  - Required evidence: Pasted `git diff -- docs/manifest.md` hunks adding `status.exit_code` (`int | null | absent`, noting startup `null`), `status.signal`, the `128 + N` sentence, `console` `encoding`/`line_timestamps` for active exec capture, and the exec `"off"`/failed-setup note. Pasted exec-shape probe output whose first five values (`143 15 143 utf-8 True`) match the documented fields (code paths `src/pubrun/exec_wrapper/runner.py::run_exec`, `src/pubrun/exec_wrapper/runner.py::_ExecRunRecord.to_manifest_dict`, and `src/pubrun/exec_wrapper/signals.py::ExecSignalForwarder._translate_status`).
  - Observed evidence:
    ```diff
    @@ -159,3 +161,3 @@ Console capture metadata.
    -| `stdout` | object | `{"captured": bool, "path": string \| null, "lines_captured": int \| null}`. |
    -| `stderr` | object | `{"captured": bool, "path": string \| null, "lines_captured": int \| null}`. |
    -| `combined` | object | `{"captured": bool, "path": string \| null, "lines_captured": int \| null}`. Always `{"captured": false, "path": null, "lines_captured": null}`, because `pubrun` writes only the split logs. |
    +| `stdout` | object \| absent | `{"captured": bool, "path": string \| null, "lines_captured": int \| null}`. On `pubrun exec` runs with active console capture (`"basic"`, `"standard"`, or `"deep"`) when log setup succeeds, also includes `encoding` (always `"utf-8"`) and `line_timestamps` (`bool`: `true` for `"standard"` and `"deep"`, `false` for `"basic"`). |
    +| `stderr` | object \| absent | `{"captured": bool, "path": string \| null, "lines_captured": int \| null}`. On `pubrun exec` runs with active console capture (`"basic"`, `"standard"`, or `"deep"`) when log setup succeeds, also includes `encoding` (always `"utf-8"`) and `line_timestamps` (`bool`: `true` for `"standard"` and `"deep"`, `false` for `"basic"`). |
    +| `combined` | object \| absent | `{"captured": bool, "path": string \| null, "lines_captured": int \| null}`. Always `{"captured": false, "path": null, "lines_captured": null}` when present, because `pubrun` writes only the split logs. |
    @@ -170,2 +172,5 @@ started), or `"failed"` (when the interceptor could not start).
    -For `pubrun exec`, if a background process still holds the stdout or stderr pipe after the tee join
    -timeout, `pubrun exec` writes `capture_state.status = "partial"` with detail
    +For `pubrun exec`, when `capture_mode` is `"off"`, the section contains only `capture_mode` and
    +`capture_state: {"status": "suppressed"}` (`stdout`, `stderr`, and `combined` are omitted). When
    +`pubrun exec` log setup fails, `capture_state.status` is `"failed"` and `stdout` and `stderr` omit
    +`encoding` and `line_timestamps`. If a background process still holds the stdout or stderr pipe
    +after the tee join timeout, `pubrun exec` writes `capture_state.status = "partial"` with detail
    @@ -357 +362 @@ OS signals received during execution and the process exit code. This section is
    -| `exit_code` | int \| null | Process exit code at finalization. Records codes from `sys.exit()`, `exit()`, `quit()`, and unhandled exceptions (`1`). At interpreter-exit finalization, records `0` only when the main module finished normally, records `raise SystemExit(N)` in the main module on Python 3.12 and later, and leaves `exit_code` as `null` otherwise. |
    +| `exit_code` | int \| null | Process exit code at finalization. Records codes from `sys.exit()`, `exit()`, `quit()`, and unhandled exceptions (`1`). At interpreter-exit finalization, records `0` only when the main module finished normally, records `raise SystemExit(N)` in the main module on Python 3.12 and later, and leaves `exit_code` as `null` otherwise. On `pubrun exec` runs, records the wrapped command's exit code, or `128 + N` when terminated by POSIX signal `N` (for example `143` for `SIGTERM`, signal 15). |
    @@ -632,0 +640,2 @@ Run outcome.
    +| `exit_code` | int \| null \| absent | Present on `pubrun exec` runs: `null` in the startup manifest before the wrapped command exits, then the wrapped command's exit code once finalized (including `128 + N` when terminated by signal `N`). Absent on in-process Python runs. |
    +| `signal` | int \| null \| absent | Present on `pubrun exec` runs: the positive Portable Operating System Interface (POSIX) signal number that terminated the wrapped command, else `null`. Absent on in-process Python runs. |
    ```
    ```text
    === Exec-shape probe ===
    143 15 143 utf-8 True False False
    === Extra probe: pubrun exec --console off ===
    console_off: {'capture_mode': 'off', 'capture_state': {'status': 'suppressed'}}
    ```
  - Result: pass

- [x] V-02 validates E-02
  - Required evidence: Pasted `git diff -- docs/manifest.md` hunks for the two timing rows and the `pubrun_imports` lead, and the last two probe values (`False False`) they describe (code paths `src/pubrun/exec_wrapper/runner.py::_ExecRunRecord._build_timing_dict` and `src/pubrun/exec_wrapper/runner.py::_ExecRunRecord.to_manifest_dict`).
  - Observed evidence:
    ```diff
    @@ -67,2 +69,2 @@ Durations are therefore **not** recomputed as `ended_at_utc - started_at_utc`. S
    -| `hardware_wait_seconds` | float \| null | Time finalization spent waiting (up to 2 s) for background hardware capture to finish. A sub-interval of `finalization_overhead_seconds`; do not add it to that value. |
    -| `background_hardware_seconds` | float \| null | How long the background hardware, host, and filesystem capture took. It runs concurrently with your code, so it **overlaps** `workload_seconds` and must not be added to it. `0.0` when `[capture.hardware].depth = "off"` (collected synchronously during startup instead). |
    +| `hardware_wait_seconds` | float \| null \| absent | Time finalization spent waiting (up to 2 s) for background hardware capture to finish. A sub-interval of `finalization_overhead_seconds`; do not add it to that value. Absent on `pubrun exec` runs, which capture hardware synchronously before spawning the child. |
    +| `background_hardware_seconds` | float \| null \| absent | How long the background hardware, host, and filesystem capture took. It runs concurrently with your code, so it **overlaps** `workload_seconds` and must not be added to it. `0.0` when `[capture.hardware].depth = "off"` (collected synchronously during startup instead). Absent on `pubrun exec` runs, which capture hardware synchronously before spawning the child. |
    @@ -597 +604 @@ Run-level capture metadata.
    -Import-mode provenance metadata. Records how pubrun was imported, which mode was selected, and whether any conflicts occurred.
    +Import-mode provenance metadata. Records how pubrun was imported, which mode was selected, and whether any conflicts occurred. Absent on `pubrun exec` manifests, because no Python import selects a mode in the wrapper process.
    ```
    ```text
    === Exec-shape probe (last two values: 'pubrun_imports' in m, 'hardware_wait_seconds' in m['timing']) ===
    143 15 143 utf-8 True False False
    ```
  - Result: pass

- [x] V-03 validates E-03
  - Required evidence: Pasted `git diff -- docs/manifest.md` hunks for `library_version`, the schema-reserved `run` fields sentence, and the `output_base_dir`/`run_dir` rows. Pasted output of `grep -n '"1.0.0"' docs/manifest.md; echo "exit=$?"` showing `exit=1`.
  - Observed evidence:
    ```diff
    @@ -35 +35 @@ Run identity.
    -| `library_version` | string \| null | Installed or active `pubrun` package version string (resolved from package metadata via `importlib.metadata`, or fallback `"1.0.0"` when metadata is unavailable). |
    +| `library_version` | string \| null | Installed or active `pubrun` package version string, resolved from `importlib.metadata`, a verified source checkout's `pyproject.toml`, or packaged `_build_meta.json`, falling back to `"0.0.0+unknown"` when metadata is unavailable. |
    @@ -38,0 +39,2 @@ Run identity.
    +`schemas/manifest.schema.json` (`$defs.run`) also defines `session_id` and `profile` as schema-reserved optional fields (not populated by current runtime capture).
    +
    @@ -585,2 +592,2 @@ Run-level capture metadata.
    -| `output_base_dir` | string | The base output directory (e.g., `"./runs"`). |
    -| `run_dir` | string | Full path to this run's directory. |
    +| `output_base_dir` | string | Base output directory, following the configured `output_dir`: relative when `output_dir` is relative (for example `"out"` under `PUBRUN_OUTPUT_DIR=./out`), or absolute when `output_dir` is absolute or defaulted to `<cwd>/runs`. |
    +| `run_dir` | string | Path to this run's directory, as configured: relative when `output_dir` is relative (for example `out/pubrun-...` under `PUBRUN_OUTPUT_DIR=./out`), or absolute when `output_dir` is absolute or defaulted. |
    ```
    ```text
    === Stale fallback check ===
    exit=1
    === Extra probe: relative PUBRUN_OUTPUT_DIR=./out ===
    capture_paths: out out/pubrun-sh-20261201T220829Z-1010054-7fedfbf9
    ```
  - Result: pass

- [x] V-04 validates E-04
  - Required evidence: Pasted `git diff -- docs/manifest.md` hunk adding `run_label`, `parent_run_id`, `module_name`, `inline_code`, `wrapper_pid`, and `exec_wrapper` rows plus the exec lock-file clarification (`pid`, omitted `import_mode`/`import_selected_by`), and pasted table check `mismatched=0`.
  - Observed evidence:
    ```diff
    @@ -694 +703,2 @@ While a run is active, a `.pubrun.lock` JSON file exists in the run directory. I
    -| `pid` | int | Process ID of the running script. |
    +| `pid` | int | Process Identifier (PID) of the running script on in-process Python runs, or of the wrapped child process on `pubrun exec` runs. |
    +| `wrapper_pid` | int | Present on `pubrun exec` runs only: PID of the `pubrun exec` wrapper process, while `pid` holds the wrapped child's PID. |
    @@ -703,2 +713,5 @@ While a run is active, a `.pubrun.lock` JSON file exists in the run directory. I
    -| `import_mode` | string \| null | The active import mode (`"auto"`, `"noauto"`, `"nopatch"`, `"noconsole"`, `"minimal"`, or `"full"`). |
    -| `import_selected_by` | string \| null | Who selected the mode (e.g., `"pubrun"`, `"pubrun.noauto"`). |
    +| `import_mode` | string \| null | The active import mode (`"auto"`, `"noauto"`, `"nopatch"`, `"noconsole"`, `"minimal"`, or `"full"`). Omitted on `pubrun exec` runs. |
    +| `import_selected_by` | string \| null | Who selected the mode (e.g., `"pubrun"`, `"pubrun.noauto"`). Omitted on `pubrun exec` runs. |
    +| `exec_wrapper` | bool | `true` on `pubrun exec` runs; absent on in-process Python runs. |
    +| `module_name` | string | Optional resolved Python module or package name when executed via `python -m <module>`; omitted otherwise. |
    +| `inline_code` | string | Optional whitespace-collapsed, bounded (up to 200 characters), and redacted preview of inline code passed via `python -c`; omitted otherwise. |
    @@ -706,0 +720,2 @@ While a run is active, a `.pubrun.lock` JSON file exists in the run directory. I
    +| `run_label` | string | Optional user-supplied human-readable label for the run, omitted when unset; in-process Python runs only. |
    +| `parent_run_id` | string | Optional parent run identifier when explicitly recorded under an active `PUBRUN_PARENT_RUN_ID`, omitted when unset; written by both in-process Python and `pubrun exec` runs. |
    ```
    ```text
    === Table check ===
    mismatched=0
    ```
  - Result: pass

- [x] V-05 validates E-05
  - Required evidence: Pasted `git diff -- docs/manifest.md` hunks for `io_counters` (`syscr`/`syscw` in `start`/`last` only, four byte keys in `delta`) and the schema-reserved CPU sentence. Pasted dash-check `exit=1`, heading-check `exit=1`, `mismatched=0`, `broken=0`, and `python3 scripts/sanitize_paths.py --check --all; echo "exit=$?"` showing `exit=0`.
  - Observed evidence:
    ```diff
    @@ -409,0 +415,2 @@ Physical hardware details.
    +`schemas/manifest.schema.json` (`$defs.cpu_record`) also defines `physical_cores`, `clock_speed_mhz`, and `floating_point_precision` as schema-reserved optional fields (not populated by current runtime capture).
    +
    @@ -480 +487 @@ Runtime resource utilization, sampled by a background thread.
    -| `io_counters` | object \| absent | Per-**process** cumulative I/O byte counters from Linux `/proc/self/io`, present when `system_metrics` is on. `{"start": {...}, "last": {...}, "delta": {...}}` with `rchar`/`wchar` (bytes through read()/write(), incl. cache) and `read_bytes`/`write_bytes` (bytes to/from storage). The `delta` is this run's I/O volume. Linux-only; omitted elsewhere. |
    +| `io_counters` | object \| absent | Per-**process** cumulative input/output (I/O) counters from Linux `/proc/<pid>/io` (`/proc/self/io` for in-process runs), present when `system_metrics` is on. `{"start": {...}, "last": {...}, "delta": {...}}`: `start` and `last` include `rchar`/`wchar` (bytes through `read()`/`write()`, including cache), `read_bytes`/`write_bytes` (bytes to/from storage), and `syscr`/`syscw` (read and write system-call counts), whereas `delta` contains only the four byte counters `rchar`, `wchar`, `read_bytes`, and `write_bytes` (this run's I/O volume). Linux-only; omitted elsewhere. |
    ```
    ```text
    === Dash check ===
    exit=1
    === Heading check ===
    exit=1
    === Table check ===
    mismatched=0
    === Link and anchor check ===
    broken=0
    === Path-leak check ===
    exit=0
    ```
  - Result: pass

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
