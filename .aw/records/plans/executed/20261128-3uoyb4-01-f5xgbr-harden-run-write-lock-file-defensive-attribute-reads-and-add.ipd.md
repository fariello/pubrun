# IPD: Harden Run._write_lock_file defensive attribute reads and add regression tests

- Date: 2026-11-28
- Kind: child
- Concern: Backlog item `3uoyb4` reported that `src/pubrun/tracker.py::Run._write_lock_file` accessed `self.invocation_data` and `self.scheduler_data` directly instead of using `getattr(self, ..., None)`. On minimal `Run.__new__(Run)` instances, that direct access raised `AttributeError` inside the outer `try/except`, prevented `.pubrun.lock` creation, and failed `tests/test_redaction.py::TestValueHeuristics::test_lock_file_argv_redaction_fails_closed` with `FileNotFoundError`. Commit `56bb648b` (Implementation Plan Document (IPD) `dw6l1p`) already switched `invocation_data` and `scheduler_data` to `getattr(self, ..., None)`, so `test_lock_file_argv_redaction_fails_closed` now passes. However, `Run._write_lock_file` still performs direct optional-attribute reads on `self.git_data`, `self.config`, `self.script_name` (evaluated eagerly as the fallback argument in `getattr(self, "_lock_script_name", self.script_name)`), and `self.group_id` (second read). In addition, no dedicated regression test covers unset or malformed optional attributes on minimal `Run.__new__(Run)` instances.
- Scope: Replace the remaining direct optional-attribute reads in `src/pubrun/tracker.py::Run._write_lock_file` (`git_data`, `config`, `_lock_script_name` / `script_name`, and `group_id`) with defensive `getattr(self, ..., None)` lookups while preserving the existing `invocation_data`, `scheduler_data`, and `parent_run_id` guards, and add behavioral regression tests in `tests/test_runtime_safety.py`.
- Scope-Paths: src/pubrun/tracker.py, tests/test_runtime_safety.py
- Item-Dependencies: none
- Status: executed
- Readiness: go-pending-approval
- Review-Depth: standard
- Short-Description: Finish defensive getattr reads in Run._write_lock_file and add minimal-Run regression tests covering backlog item 3uoyb4
- Work-Kind: bug
- Priority: high
- From-Backlog: 3uoyb4
- Blocks-Release: next
- Set: 3uoyb4
- Order: 1
- Highest E allocated: 02
- Author: Antigravity
- Id: f5xgbr

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md` (`.agents/workflows/technical-writing/technical-writing.md` in a legacy-layout install), including requirement 12 (diagrams).

## Workflow history

- 2026-11-29 executed (aw agy run model=Gemini-4-Neon-High): aw agy run self-finalize: f5xgbr verified (set 3uoyb4, attempt 1).
- 2026-11-29 approved (aw set): status set to approved
- 2026-11-29 /plan-review (Antigravity): APPROVE WITH REVISIONS APPLIED; PR-001, PR-002
- 2026-11-29 to-review (aw set): Authored review-ready IPD graduating backlog item 3uoyb4
- 2026-11-29 draft (Antigravity): created.

## Goal

Ensure `src/pubrun/tracker.py::Run._write_lock_file` writes `.pubrun.lock` without raising `AttributeError` whenever optional attributes (`invocation_data`, `scheduler_data`, `git_data`, `config`, `_lock_script_name`, `script_name`, `group_id`, or `parent_run_id`) are unset or malformed on a minimal `Run.__new__(Run)` instance, and lock that behavior with dedicated regression tests.

### Defensive attribute resolution flow in `Run._write_lock_file`

The flowchart below shows how `Run._write_lock_file` resolves optional attributes defensively inside its outer best-effort `try/except` block before writing `.pubrun.lock`.

```mermaid
flowchart TD
    START["Run._write_lock_file() starts"] --> GIT["Read git_data via getattr(self, 'git_data', None)"]
    GIT --> GIT_OK{"git_data is dict?"}
    GIT_OK -->|"Yes"| GIT_SET["Set git_commit = git_data.get('commit')"]
    GIT_OK -->|"No"| GIT_NONE["Keep git_commit = None"]
    GIT_SET --> CFG["Read config via getattr(self, 'config', None) and redact argv and sys_argv"]
    GIT_NONE --> CFG
    CFG --> RED_OK{"redact_argv with config succeeds?"}
    RED_OK -->|"Yes"| SCRIPT["Resolve script_name via getattr(self, '_lock_script_name', None)"]
    RED_OK -->|"No"| RED_FB["Retry redact_argv with config=None; on failure fall back to []"]
    RED_FB --> SCRIPT
    SCRIPT --> SCR_SET{"script_name is None?"}
    SCR_SET -->|"Yes"| SCR_FB["Fall back to getattr(self, 'script_name', None)"]
    SCR_SET -->|"No"| OPT["Read invocation_data, scheduler_data, group_id, parent_run_id via getattr(self, ..., None)"]
    SCR_FB --> OPT
    OPT --> WRITE["Write lock_data atomically to self.run_dir / '.pubrun.lock'"]
```

## Detailed Implementation Checklist (TODO)

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: write for a modest executor that cannot hold much in its head. Each E-item is one step (one concern, about one file, executable in one focused pass) and its V-item names each unit it covers with its own check; a plan stays at about 5 E-items and 8 work Scope-Paths, else split it into more child plans (guidance, `IPD-Z603`). Accepted execution states: blocked, failed, pending, performed; terminal gate demands 'performed'.

### Task group 1: Complete defensive attribute reads in `Run._write_lock_file`

- [x] E-01 Replace the remaining direct optional-attribute reads in `src/pubrun/tracker.py::Run._write_lock_file` with `getattr(self, ..., None)` lookups:
  - Keep the existing defensive reads for `invocation_data`, `scheduler_data`, and `parent_run_id` unchanged:
    - `invocation_data = getattr(self, "invocation_data", None)`
    - `scheduler_data = getattr(self, "scheduler_data", None)`
    - `raw_parent_run_id = getattr(self, "parent_run_id", None)`
  - Read `git_data = getattr(self, "git_data", None)` before checking `isinstance(git_data, dict)` so an unset `git_data` yields `git_commit = None` instead of raising `AttributeError` into the outer `except Exception:` guard.
  - Read `config = getattr(self, "config", None)` inside the inner redaction `try:` block before calling `redact_argv(_raw_lock_argv, config)` and `redact_argv(_raw_sys_argv, config)` so an unset `config` passes `None` directly instead of triggering an avoidable `AttributeError` into the fallback `except Exception:` block, and a raising `config` descriptor still falls back to `redact_argv(..., None)` instead of aborting lock-file creation.
  - Replace `"script": getattr(self, "_lock_script_name", self.script_name)` with a two-step lookup so Python does not evaluate `self.script_name` eagerly:
    - `script_name = getattr(self, "_lock_script_name", None)`
    - If `script_name is None`, set `script_name = getattr(self, "script_name", None)`.
    - Store `"script": script_name` in `lock_data`.
  - Replace `if isinstance(getattr(self, "group_id", None), str) and self.group_id:` with `raw_group_id = getattr(self, "group_id", None)` followed by `if isinstance(raw_group_id, str) and raw_group_id: lock_data["group_id"] = raw_group_id`.
  - Keep the required identity reads (`self.pid`, `self.started_at_utc`, `self.run_id`, `self.run_dir`, `self.LOCK_FILENAME`), fail-closed `redact_argv` fallback, Linux lock identity capture via `_read_linux_lock_identity()`, atomic write via `_atomic_json_write(..., durability="atomic")`, and outer best-effort `try/except` guard unchanged.
  - Depends on: none
  - Expected outcome: `Run._write_lock_file` writes `.pubrun.lock` without raising `AttributeError` when any optional attribute (`invocation_data`, `scheduler_data`, `git_data`, `config`, `_lock_script_name`, `script_name`, `group_id`, or `parent_run_id`) is unset on a `Run` instance, while preserving identical `.pubrun.lock` output for fully initialized `Run` instances.
  - Execution state: performed

### Task group 2: Behavioral regression tests and validation

- [x] E-02 Add behavioral regression tests for `Run._write_lock_file` defensive attribute reads in `tests/test_runtime_safety.py` and run all required validation commands:
  - Add unit tests in `tests/test_runtime_safety.py` (alongside `test_write_lock_file_survives_deleted_cwd`) that exercise `Run._write_lock_file` directly on minimal `Run.__new__(Run)` instances and assert observable `.pubrun.lock` file contents (do not inspect production source code with `ast`, `inspect`, regex, or substring matching):
    1. **Unset optional attributes:** Construct a minimal `Run.__new__(Run)` instance with only `run_dir`, `run_id`, `pid`, `started_at_utc`, and `_lock_script_name` (omitting `script_name`, `invocation_data`, `scheduler_data`, `git_data`, `config`, `group_id`, and `parent_run_id`). Set `sys.argv` via `monkeypatch.setattr` to `["train.py", "--token", "SecretLockVal123"]`, call `_write_lock_file()`, and assert `.pubrun.lock` exists, parses as valid JavaScript Object Notation (JSON), records `script` equal to the assigned `_lock_script_name`, sets `git_commit` to `None`, omits `"SecretLockVal123"` from the serialized file while recording `argv == ["--token", "[REDACTED]"]` and `sys_argv == ["train.py", "--token", "[REDACTED]"]` (proving default redaction ran rather than failing closed to `[]`), and omits `module_name`, `inline_code`, `scheduler`, `group_id`, and `parent_run_id`.
    2. **Script-name fallback matrix:** Verify that a minimal `Run.__new__(Run)` instance with `script_name` set and `_lock_script_name` unset writes `"script": script_name`, and that a minimal instance with both `_lock_script_name` and `script_name` unset still writes `.pubrun.lock` with `"script": None`.
    3. **Malformed optional attributes:** On a minimal `Run.__new__(Run)` instance, set `git_data="not-a-dict"`, `config="not-a-dict"`, `invocation_data=["not-a-dict"]`, `scheduler_data=123`, `group_id=42`, and `parent_run_id=""`, set `sys.argv` via `monkeypatch.setattr` to `["train.py", "--token", "SecretLockVal123"]`, call `_write_lock_file()`, and assert `.pubrun.lock` is written with `git_commit is None`, `argv == ["--token", "[REDACTED]"]`, `sys_argv == ["train.py", "--token", "[REDACTED]"]`, `"SecretLockVal123"` omitted from the serialized file, and without `module_name`, `inline_code`, `scheduler`, `group_id`, or `parent_run_id`.
    4. **Populated optional attributes:** On a minimal `Run.__new__(Run)` instance, set `git_data={"commit": "deadbeef"}`, `config={"redaction": {"sensitive_keys_regex": "(?i)(my_custom_flag)"}}`, `invocation_data={"module_name": "pkg.worker", "inline_code": "print(1)"}`, `scheduler_data={"kind": "slurm", "job_id": "9001", "array_job_id": "", "job_name": 99}`, `group_id="grp-alpha"`, and `parent_run_id="parent01"`, set `sys.argv` via `monkeypatch.setattr` to `["train.py", "--my_custom_flag", "CustomSecretVal456"]`, call `_write_lock_file()`, and assert `.pubrun.lock` records `git_commit == "deadbeef"`, `argv == ["--my_custom_flag", "[REDACTED]"]`, `sys_argv == ["train.py", "--my_custom_flag", "[REDACTED]"]`, omits `"CustomSecretVal456"` from the serialized file (proving `self.config` is read and forwarded to `redact_argv` rather than silently dropped to `None`), and records `module_name == "pkg.worker"`, `inline_code == "print(1)"`, `scheduler == {"kind": "slurm", "job_id": "9001"}`, `group_id == "grp-alpha"`, and `parent_run_id == "parent01"`.
  - Run all commands in `## Required tests / validation`.
  - Depends on: E-01
  - Expected outcome: The new regression tests in `tests/test_runtime_safety.py`, `tests/test_redaction.py::TestValueHeuristics::test_lock_file_argv_redaction_fails_closed`, related lock-file suites, randomized `-p randomly` runs, and three-platform `mypy` all pass with exit `0`.
  - Execution state: performed

## Project conventions discovered (Step 0)

- `pyproject.toml` targets Python `>=3.8` (`requires-python = ">=3.8"`), sets `addopts = "-p no:randomly"` for deterministic local runs while Continuous Integration (CI) in `.github/workflows/ci.yml` runs `pytest -p randomly` and runs `mypy` on Linux, `win32`, and `darwin`.
- `src/pubrun/tracker.py::Run._write_lock_file` was already updated in commit `56bb648b` (IPD `dw6l1p`) to read `invocation_data = getattr(self, "invocation_data", None)` and `scheduler_data = getattr(self, "scheduler_data", None)`, and in commit `5b8f250` (IPD `ue4o74`) to read `raw_parent_run_id = getattr(self, "parent_run_id", None)`.
- Backlog item `3uoyb4` was filed in the parallel execution lane for executed IPD `9e14zx` (commit `c1217b54`) seven seconds after commit `56bb648b`, against an earlier checkout before `dw6l1p` merged. On current `HEAD`, `tests/test_redaction.py::TestValueHeuristics::test_lock_file_argv_redaction_fails_closed` already passes. However, `self.git_data`, `self.config`, `self.script_name` (as an eager default argument to `getattr`), and the second read of `self.group_id` remain unguarded in `Run._write_lock_file`, and no dedicated regression test covers defensive optional-attribute handling.
- `tests/test_runtime_safety.py::test_write_lock_file_survives_deleted_cwd` establishes the home for direct `Run._write_lock_file` safety tests.

## Findings

| ID | Concerns | Severity | Remediation Risk | Persona | Summary |
|---|---|---|---|---|---|
| `LK-01` | runtime-safety; partial-instance-resilience | High | Low (`reliability`) | Maintainer | Backlog item `3uoyb4` identified silent `.pubrun.lock` omission when `Run._write_lock_file` accessed unset attributes directly on a minimal `Run.__new__(Run)` instance. Commit `56bb648b` fixed `invocation_data` and `scheduler_data`, but `self.git_data`, `self.config`, eager `self.script_name` evaluation in `getattr(self, "_lock_script_name", self.script_name)`, and the second `self.group_id` read still access `self` directly. |
| `LK-02` | testing; regression-coverage | Medium | Low (`maintainability`) | Maintainer | No dedicated regression test exercises `Run._write_lock_file` across unset, malformed, and populated optional attributes (`invocation_data`, `scheduler_data`, `git_data`, `config`, `_lock_script_name`, `script_name`, `group_id`, and `parent_run_id`). |

## Proposed changes (ordered, validatable)

1. `E-01` (`src/pubrun/tracker.py`): Update `Run._write_lock_file` to read `git_data`, `config`, `_lock_script_name` / `script_name`, and `group_id` through `getattr(self, ..., None)` alongside the existing `invocation_data`, `scheduler_data`, and `parent_run_id` guards.
2. `E-02` (`tests/test_runtime_safety.py`): Add behavioral unit tests verifying `Run._write_lock_file` with unset optional attributes, `_lock_script_name` / `script_name` fallback cases, malformed optional attribute types (including non-dict `config`), and populated optional attributes (including custom `config` redaction rules), then run all required `pytest` and `mypy` checks.

## Deferred / out of scope (with reason)

None. All requirements of backlog item `3uoyb4` are covered in this plan. Both `src/pubrun/exec_wrapper/runner.py::_write_exec_lock_file` and `tests/test_redaction.py::TestValueHeuristics::test_lock_file_argv_redaction_fails_closed` require no changes and are out of scope: `_ExecRunRecord` is an internal record class initialized by `run_exec()` in the same module, backlog item `3uoyb4` scopes strictly to `src/pubrun/tracker.py::Run._write_lock_file`, and `test_lock_file_argv_redaction_fails_closed` already tests fail-closed `argv` redaction on a minimal `Run.__new__(Run)` instance and passes.

## Scope check

- Over-scope: none. Only `src/pubrun/tracker.py` (the method named in `3uoyb4`) and `tests/test_runtime_safety.py` (dedicated regression tests for that method) are modified.
- Under-scope: none. Every optional attribute accessed by `Run._write_lock_file` is read defensively via `getattr`, and both the original failing test (`tests/test_redaction.py::TestValueHeuristics::test_lock_file_argv_redaction_fails_closed`) and the new regression matrix in `tests/test_runtime_safety.py` are verified.

## Required tests / validation

1. `python3 -m pytest tests/test_redaction.py tests/test_runtime_safety.py tests/test_status.py tests/test_reconcile_core.py -v`
2. `python3 -m pytest tests/test_redaction.py tests/test_runtime_safety.py -v -p randomly`
3. `python3 -m mypy && python3 -m mypy --platform win32 && python3 -m mypy --platform darwin`

## Spec / documentation sync

Not applicable. This change hardens internal attribute reads inside the private method `src/pubrun/tracker.py::Run._write_lock_file` and adds unit tests; no user-facing command-line interface (CLI) flags, configuration keys, `.pubrun.lock` schema fields, or public Application Programming Interface (API) signatures change.

## Open questions

None. Backlog item `3uoyb4` specifies the exact method (`src/pubrun/tracker.py::Run._write_lock_file`) and failing test (`tests/test_redaction.py::TestValueHeuristics::test_lock_file_argv_redaction_fails_closed`), commit `56bb648b` was verified directly in git history, and all remaining unguarded optional attribute reads in `Run._write_lock_file` were inspected in the workspace.

## Validation and cross-check (verify before reporting done)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'. Runtime-demonstration reachability rule: for each `V-*` item demanding the software be observed acting (such as a run, a dispatch, or a transition), as distinct from items demanding a diff, a file's content, or a test result (which are reachable by construction), name the code path that produces the observation or the sibling `E-*` that creates it, else the demand is UNDER-SCOPE.

- [x] V-01 validates E-01
  - Required evidence: Pasted output of (1) `git diff -- src/pubrun/tracker.py` showing `git_data`, `config`, `_lock_script_name` / `script_name`, and `group_id` read defensively via `getattr(self, ..., None)` in `Run._write_lock_file` alongside the retained `invocation_data`, `scheduler_data`, and `parent_run_id` guards, (2) `python3 -m pytest tests/test_redaction.py::TestValueHeuristics::test_lock_file_argv_redaction_fails_closed -v` exiting `0` with `PASSED`, and (3) Command 3 (`mypy` on Linux, `win32`, and `darwin`) exiting `0` with zero issues.
  - Observed evidence:
    1. `git diff -- src/pubrun/tracker.py` (exit `0`):
       ```diff
       diff --git a/src/pubrun/tracker.py b/src/pubrun/tracker.py
       index 946b70b..5d17d89 100644
       --- a/src/pubrun/tracker.py
       +++ b/src/pubrun/tracker.py
       @@ -997,8 +997,9 @@ class Run:
                for status queries.  Best-effort -- never crashes the host script."""
                try:
                    git_commit = None
       -            if isinstance(self.git_data, dict):
       -                git_commit = self.git_data.get("commit")
       +            git_data = getattr(self, "git_data", None)
       +            if isinstance(git_data, dict):
       +                git_commit = git_data.get("commit")
                    # Get compact import provenance
                    _import_mode = None
                    _import_selected_by = None
       @@ -1017,8 +1018,9 @@ class Run:
                    try:
                        from pubrun.capture.redaction import redact_argv
                        try:
       -                    _lock_argv = redact_argv(_raw_lock_argv, self.config)
       -                    _sys_argv = redact_argv(_raw_sys_argv, self.config)
       +                    config = getattr(self, "config", None)
       +                    _lock_argv = redact_argv(_raw_lock_argv, config)
       +                    _sys_argv = redact_argv(_raw_sys_argv, config)
                        except Exception:
                            _lock_argv = redact_argv(_raw_lock_argv, None)
                            _sys_argv = redact_argv(_raw_sys_argv, None)
       @@ -1031,10 +1033,14 @@ class Run:
                    except OSError:
                        cwd_str = ""

       +            script_name = getattr(self, "_lock_script_name", None)
       +            if script_name is None:
       +                script_name = getattr(self, "script_name", None)
       +
                    lock_data: Dict[str, Any] = {
                        "pid": self.pid,
                        "started_at_utc": self.started_at_utc,
       -                "script": getattr(self, "_lock_script_name", self.script_name),
       +                "script": script_name,
                        "run_id": self.run_id,
                        "hostname": platform.node(),
                        "git_commit": git_commit,
       @@ -1059,8 +1065,9 @@ class Run:
                                sched_subset[skey] = sval
                        if sched_subset:
                            lock_data["scheduler"] = sched_subset
       -            if isinstance(getattr(self, "group_id", None), str) and self.group_id:
       -                lock_data["group_id"] = self.group_id
       +            raw_group_id = getattr(self, "group_id", None)
       +            if isinstance(raw_group_id, str) and raw_group_id:
       +                lock_data["group_id"] = raw_group_id
                    raw_parent_run_id = getattr(self, "parent_run_id", None)
                    if isinstance(raw_parent_run_id, str) and raw_parent_run_id:
                        lock_data["parent_run_id"] = raw_parent_run_id
       ```
       Existing `invocation_data = getattr(self, "invocation_data", None)`, `scheduler_data = getattr(self, "scheduler_data", None)`, and `raw_parent_run_id = getattr(self, "parent_run_id", None)` guards remain intact.
    2. `python3 -m pytest tests/test_redaction.py::TestValueHeuristics::test_lock_file_argv_redaction_fails_closed -v` (exit `0`):
       ```text
       collected 1 item

       tests/test_redaction.py::TestValueHeuristics::test_lock_file_argv_redaction_fails_closed PASSED [100%]

       ============================== 1 passed in 0.13s ===============================
       ```
    3. `python3 -m mypy && python3 -m mypy --platform win32 && python3 -m mypy --platform darwin` (exit `0`):
       ```text
       Success: no issues found in 92 source files
       Success: no issues found in 92 source files
       Success: no issues found in 92 source files
       ```
  - Result: pass

- [x] V-02 validates E-02
  - Required evidence: Pasted output of Commands 1, 2, and 3 from `## Required tests / validation` all exiting `0`, with the new `Run._write_lock_file` defensive-attribute regression tests in `tests/test_runtime_safety.py` (exercising unset optional attributes with exact `argv`/`sys_argv` redaction, `_lock_script_name` / `script_name` fallback cases, malformed optional attribute types including non-dict `config`, and populated optional attributes including custom `config` redaction through `src/pubrun/tracker.py::Run._write_lock_file` updated in `E-01`) and `tests/test_redaction.py::TestValueHeuristics::test_lock_file_argv_redaction_fails_closed` visibly listed as `PASSED`.
  - Observed evidence:
    1. Command 1: `python3 -m pytest tests/test_redaction.py tests/test_runtime_safety.py tests/test_status.py tests/test_reconcile_core.py -v` (exit `0`, relevant lines and summary):
       ```text
       collected 226 items
       ...
       tests/test_redaction.py::TestValueHeuristics::test_lock_file_argv_redaction_fails_closed PASSED [ 21%]
       ...
       tests/test_runtime_safety.py::test_write_lock_file_survives_deleted_cwd PASSED [ 28%]
       tests/test_runtime_safety.py::test_write_lock_file_handles_unset_optional_attributes PASSED [ 28%]
       tests/test_runtime_safety.py::test_write_lock_file_script_name_fallback_matrix PASSED [ 29%]
       tests/test_runtime_safety.py::test_write_lock_file_handles_malformed_optional_attributes PASSED [ 29%]
       tests/test_runtime_safety.py::test_write_lock_file_records_populated_optional_attributes PASSED [ 30%]
       ...
       ============================= 226 passed in 13.71s =============================
       ```
    2. Command 2: `python3 -m pytest tests/test_redaction.py tests/test_runtime_safety.py -v -p randomly` (exit `0`, seed `2425676109`, relevant lines and summary):
       ```text
       Using --randomly-seed=2425676109
       collected 77 items
       ...
       tests/test_redaction.py::TestValueHeuristics::test_lock_file_argv_redaction_fails_closed PASSED [ 58%]
       ...
       tests/test_runtime_safety.py::test_write_lock_file_records_populated_optional_attributes PASSED [ 68%]
       ...
       tests/test_runtime_safety.py::test_write_lock_file_script_name_fallback_matrix PASSED [ 80%]
       ...
       tests/test_runtime_safety.py::test_write_lock_file_handles_malformed_optional_attributes PASSED [ 87%]
       tests/test_runtime_safety.py::test_write_lock_file_handles_unset_optional_attributes PASSED [ 88%]
       tests/test_runtime_safety.py::test_write_lock_file_survives_deleted_cwd PASSED [ 89%]
       ...
       ============================== 77 passed in 6.95s ==============================
       ```
    3. Command 3: `python3 -m mypy && python3 -m mypy --platform win32 && python3 -m mypy --platform darwin` (exit `0`):
       ```text
       Success: no issues found in 92 source files
       Success: no issues found in 92 source files
       Success: no issues found in 92 source files
       ```
  - Result: pass

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

1. **Open questions and approval:** This plan is a proposal and must not be executed until all blocking open questions are resolved (none remain) and explicit human approval is recorded (`aw ipd set approved f5xgbr --by-human`).
2. **Scope declaration:** `- Scope-Paths:` declares the expected files this plan modifies (`src/pubrun/tracker.py`, `tests/test_runtime_safety.py`). Keep changes within this scope; if execution genuinely requires editing an additional file or leaving a declared file untouched, make the necessary change and justify the delta at finalization with `--scope-reason` (per out-of-scope path) or `--scope-ack` (per declared-but-unmodified path) rather than stopping mid-run. Stop and report only on a genuinely unsafe condition (such as an unresolvable concurrent-edit conflict or missing prerequisite symbols).
3. **Validation honesty (hard requirement):** Every `V-*` item must paste actual runner output from this workspace confirming exit `0` and the required behavior; never claim passing tests or type checks that were not actually run.
4. **Commits and push policy:** Commit only files changed for this plan using `aw commit f5xgbr -- <paths>` (never `git add -A`, bare `git add`, `git commit -a`, or raw `git commit`). Never push, tag, or publish.
5. **Lifecycle finalization:** On completion, finalize this plan to `.aw/records/plans/executed/` only after every `E-*` item is `performed` and every `V-*` item is `pass`. When run under `aw oc run` or `aw agy run`, the runner owns `aw ipd finalize f5xgbr`; when executed manually outside a runner, the executor runs `aw ipd finalize f5xgbr` (never hand-roll `git mv` to `executed/`).
