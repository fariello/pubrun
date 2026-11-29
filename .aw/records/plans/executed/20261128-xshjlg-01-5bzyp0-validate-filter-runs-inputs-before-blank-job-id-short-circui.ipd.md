# IPD: Validate filter_runs inputs before blank job_id short-circuit

- Date: 2026-11-28
- Kind: child
- Concern: Backlog item `xshjlg` reports that `src/pubrun/status.py::filter_runs` returns `[]` at step 0 when `job_id` is a blank or whitespace-only string (or a non-string value that normalizes to `""`), before validating `status_filter` (`--status`), `not_status_filter` (`--not-status`), and `older_than` (`--older-than`). Running `pubrun status --job '' -s bogus_status` (or passing a blank `--job` with an invalid `--not-status` or `--older-than`) therefore exits `0` with zero matching runs instead of failing closed with `ValueError` and exit code `1`.
- Scope: Move all input validation in `src/pubrun/status.py::filter_runs` (`_validate_limit`, `_validate_status_tokens` for `status_filter` and `not_status_filter`, and `_parse_older_than_days` for `older_than`) ahead of the blank `job_id` short-circuit, and add unit and command-line interface (CLI) behavioral regression tests in `tests/test_status.py`.
- Scope-Paths: src/pubrun/status.py, tests/test_status.py
- Item-Dependencies: none
- Status: executed
- Readiness: go-pending-approval
- Review-Depth: standard
- Short-Description: Validate status_filter, not_status_filter, and older_than in filter_runs before returning early on blank job_id
- Work-Kind: bug
- Priority: low
- From-Backlog: xshjlg
- Blocks-Release: next
- Set: xshjlg
- Order: 1
- Highest E allocated: 02
- Author: Antigravity
- Id: 5bzyp0

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md` (`.agents/workflows/technical-writing/technical-writing.md` in a legacy-layout install), including requirement 12 (diagrams).

## Workflow history

- 2026-11-29 executed (aw agy run model=Gemini-4-Neon-High): aw agy run self-finalize: 5bzyp0 verified (set xshjlg, attempt 1).
- 2026-11-29 approved (aw set): status set to approved
- 2026-11-29 /plan-review (Antigravity): APPROVE; no findings
- 2026-11-29 to-review (aw set): Authored review-ready IPD graduating backlog item xshjlg
- 2026-11-29 draft (Antigravity): created.

## Goal

Ensure `src/pubrun/status.py::filter_runs` validates `limit`, `status_filter`, `not_status_filter`, and `older_than` before returning `[]` for a blank or non-string `job_id`. Invalid filter inputs must always raise `ValueError` (causing `pubrun status` to exit with code `1`), and unit and CLI regression tests must verify this behavior.

### Input validation and short-circuit order in `filter_runs`

```mermaid
flowchart TD
    START["filter_runs() starts"] --> LIM["Validate limit via _validate_limit(limit)"]
    LIM --> ST{"status_filter truthy?"}
    ST -->|"Yes"| ST_VAL["Parse allowed tokens and call _validate_status_tokens(allowed, flag_name='--status')"]
    ST -->|"No"| NST{"not_status_filter truthy?"}
    ST_VAL --> NST
    NST -->|"Yes"| NST_VAL["Parse excluded tokens and call _validate_status_tokens(excluded, flag_name='--not-status')"]
    NST -->|"No"| AGE{"older_than is not None?"}
    NST_VAL --> AGE
    AGE -->|"Yes"| AGE_VAL["Parse older_than_days via _parse_older_than_days(older_than)"]
    AGE -->|"No"| JOB{"job_id is not None?"}
    AGE_VAL --> JOB
    JOB -->|"Yes"| JOB_NORM["Normalize target_job = job_id.strip() if isinstance(job_id, str) else ''"]
    JOB -->|"No"| REST["Apply allowed, excluded, filter_str, not_filter_str, older_than_days, exit_code, and limit"]
    JOB_NORM --> JOB_EMPTY{"target_job empty?"}
    JOB_EMPTY -->|"Yes"| RET_EMPTY["Return []"]
    JOB_EMPTY -->|"No"| JOB_FLT["Filter runs by array_job_id, job_id, or group_id"]
    JOB_FLT --> REST
    REST --> RET["Return filtered runs"]
```

## Detailed Implementation Checklist (TODO)

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: write for a modest executor that cannot hold much in its head. Each E-item is one step (one concern, about one file, executable in one focused pass) and its V-item names each unit it covers with its own check; a plan stays at about 5 E-items and 8 work Scope-Paths, else split it into more child plans (guidance, `IPD-Z603`). Accepted execution states: blocked, failed, pending, performed; terminal gate demands 'performed'.

### Task group 1: Validate all inputs before blank `job_id` short-circuiting in `filter_runs`

- [x] E-01 Reorder input validation ahead of blank `job_id` short-circuiting in `src/pubrun/status.py::filter_runs`:
  - Keep `_validate_limit(limit)` first.
  - Validate and parse `status_filter` before filtering:
    - Initialize `allowed: Optional[List[str]] = None`.
    - When `status_filter` is truthy, compute `allowed = [s.strip().lower() for s in status_filter.split(",") if s.strip()]` and call `_validate_status_tokens(allowed, flag_name="--status")`.
  - Validate and parse `not_status_filter` before filtering:
    - Initialize `excluded: Optional[List[str]] = None`.
    - When `not_status_filter` is truthy, compute `excluded = [s.strip().lower() for s in not_status_filter.split(",") if s.strip()]` and call `_validate_status_tokens(excluded, flag_name="--not-status")`.
  - Validate and parse `older_than` before filtering:
    - Initialize `older_than_days: Optional[float] = None`.
    - When `older_than is not None`, compute `older_than_days = _parse_older_than_days(older_than)`.
  - Run the `job_id` filter immediately after all four validators pass:
    - When `job_id is not None`, compute `target_job = job_id.strip() if isinstance(job_id, str) else ""`.
    - When `target_job` is empty, return `[]`.
    - Otherwise filter `runs` to entries where `r.array_job_id == target_job or r.job_id == target_job or r.group_id == target_job`.
  - Apply the remaining filters using the validated values without changing existing filter semantics:
    - Status inclusion: when `allowed is not None`, keep runs with `r.status.lower() in allowed` if `allowed` is non-empty, or set `runs = []` if `allowed` is empty (preserving the behavior where `status_filter=",,,"` matches zero runs while `status_filter=None` and `status_filter=""` do not filter by status).
    - Status exclusion: when `excluded` is non-empty, exclude runs with `r.status.lower() in excluded`.
    - Search inclusion (`filter_str`) and exclusion (`not_filter_str`): keep existing case-insensitive regular expression matching and literal substring fallback on `re.error` unchanged.
    - Age filter: when `older_than_days is not None`, keep runs with `r.started_at_utc is not None` and `(now - r.started_at_utc) / 86400.0 >= older_than_days`.
    - Exit code filter (`exit_code`) and count slicing (`limit`, with `limit == 0` returning `[]`): keep unchanged.
  - Keep the signature, parameter defaults, return type, and `ValueError` messages of `filter_runs`, `_validate_limit`, `_validate_status_tokens`, and `_parse_older_than_days` unchanged.
  - Depends on: none
  - Expected outcome: `filter_runs` raises `ValueError` whenever `limit`, `status_filter`, `not_status_filter`, or `older_than` is invalid even when `job_id` is `""`, whitespace-only, or non-string, and returns `[]` on blank `job_id` only when all validated inputs are valid.
  - Execution state: performed

### Task group 2: Behavioral regression tests and validation

- [x] E-02 Add behavioral unit and CLI regression tests for blank `job_id` validation order in `tests/test_status.py` and run all required validation commands:
  - Extend `tests/test_status.py::TestFilterRunsValidationAndLimit` with tests that call `filter_runs` and `pubrun.__main__.main` directly and assert observable return values, exceptions, exit codes, and `stderr` / `stdout` output (do not inspect production source code with `ast`, `inspect`, regular expressions, or substring matching):
    1. **Blank `job_id` with invalid `status_filter` or `not_status_filter`:** Parametrize over blank and non-string `job_id` values (`""`, `"   "`, `"\t\n"`, and a non-string value such as `123`) and both `status_filter` and `not_status_filter` (`"bogus_status"` and `"completed,bogus_status"`). Call `filter_runs` on both populated and empty `runs` lists, and assert `ValueError` is raised with a message containing `"bogus_status"`, the corresponding flag name (`"--status"` or `"--not-status"`), and every status in `VALID_STATUSES`.
    2. **Blank `job_id` with invalid `older_than`:** Parametrize over blank `job_id` values (`""`, `"   "`) and invalid `older_than` values (`"bogus"`, `""`, `"-5d"`, `"nan"`). Call `filter_runs` on both populated and empty `runs` lists, and assert `ValueError` is raised with `"Invalid --older-than"` in the message.
    3. **Blank `job_id` with valid filters and non-blank padded `job_id`:** Assert `filter_runs` returns `[]` when `job_id` is `""` or `"   "` and all other filters are valid (`status_filter="completed"`, `not_status_filter="failed"`, `older_than="1d"`, `limit=5`, or `None`). Also assert that a non-blank padded `job_id` (for example `" 2352979 "`) matches a run whose `job_id`, `array_job_id`, or `group_id` equals `"2352979"`, and that `status_filter=",,,"` combined with an invalid `older_than` still raises `ValueError`.
    4. **CLI end-to-end fail-closed behavior:** Invoke `pubrun.__main__.main` in-process against a temporary runs directory containing at least one manifest for:
       - `["pubrun", "status", "--dir", str(runs_dir), "--job", "", "-s", "bogus_status"]`
       - `["pubrun", "status", "--dir", str(runs_dir), "--job", "   ", "--not-status", "bogus_status"]`
       - `["pubrun", "status", "--dir", str(runs_dir), "--job", "", "--older-than", "bogus"]`
       Assert each invocation raises `SystemExit` with code `1`, prints the validation error on `stderr`, and prints nothing on `stdout`. Also invoke `["pubrun", "status", "--dir", str(runs_dir), "--job", "", "-s", "completed"]` and assert it completes without `SystemExit` (exit `0`) and reports zero matching runs.
  - Run all commands in `## Required tests / validation`.
  - Depends on: E-01
  - Expected outcome: The new regression tests in `tests/test_status.py`, existing status and Slurm grouping test suites, randomized `-p randomly` runs, and three-platform `mypy` checks all pass with exit `0`.
  - Execution state: performed

## Project conventions discovered (Step 0)

- `pyproject.toml` targets Python `>=3.8` (`requires-python = ">=3.8"`) and configures `addopts = "-p no:randomly"` for deterministic local `pytest` runs, while Continuous Integration (CI) in `.github/workflows/ci.yml` runs `pytest -p randomly` and runs `mypy` on Linux, `win32`, and `darwin`.
- `src/pubrun/status.py::filter_runs` already validates `limit` via `_validate_limit(limit)` at the top of the function, validates `status_filter` and `not_status_filter` via `_validate_status_tokens`, and validates `older_than` via `_parse_older_than_days`. Only the blank `job_id` short-circuit (`if not target_job: return []`) returns before the status and age validators execute.
- `src/pubrun/__main__.py::_run_status` wraps its standard `filter_runs(..., job_id=job_id)` call in `try ... except ValueError as e: _print_error(str(e)); sys.exit(1)`. Fixing `src/pubrun/status.py::filter_runs` makes `pubrun status --job '' -s bogus_status`, `--not-status bogus_status`, and `--older-than bogus` fail closed with exit code `1` without editing `src/pubrun/__main__.py`.
- `src/pubrun/__main__.py::_run_status_cross_root` and the `--reconcile` preflight block in `src/pubrun/__main__.py::_run_status` already call `filter_runs([], ..., job_id=None)` before scanning or reconciling; both continue to work unchanged.
- `tests/test_status.py::TestFilterRunsValidationAndLimit` is the existing home for fail-closed validation regression tests on `filter_runs`.

## Findings

| ID | Concerns | Severity | Remediation Risk | Persona | Summary |
|---|---|---|---|---|---|
| `FR-01` | correctness; fail-closed-validation | Low | Low (`correctness`) | Maintainer | In `src/pubrun/status.py::filter_runs`, a blank, whitespace-only, or non-string `job_id` returns `[]` before `_validate_status_tokens` and `_parse_older_than_days` execute, allowing invalid `--status`, `--not-status`, and `--older-than` values to pass silently. |
| `FR-02` | testing; regression-coverage | Low | Low (`maintainability`) | Maintainer | `tests/test_status.py::TestFilterRunsValidationAndLimit` tests invalid `limit`, `status_filter`, and `not_status_filter` individually, but does not test invalid filters combined with a blank `job_id` at either the `filter_runs` or `pubrun status` CLI level. |

## Proposed changes (ordered, validatable)

1. `E-01` (`src/pubrun/status.py`): Validate and parse `limit`, `status_filter`, `not_status_filter`, and `older_than` at the top of `filter_runs` before the blank `job_id` short-circuit and run filtering, preserving all existing filter semantics and error messages.
2. `E-02` (`tests/test_status.py`): Add unit and CLI regression tests to `TestFilterRunsValidationAndLimit` covering blank and non-string `job_id` combined with invalid and valid `status_filter`, `not_status_filter`, and `older_than` inputs, then run all required `pytest` and `mypy` checks.

## Deferred / out of scope (with reason)

None. All requirements of backlog item `xshjlg` are addressed by this plan. No changes are needed in `src/pubrun/__main__.py`, `src/pubrun/status.py::clean_runs`, or `src/pubrun/tui/widgets/actions.py`: `_run_status` already catches `ValueError` from `filter_runs` and exits with code `1`, and neither `clean_runs` nor `ActionsPanel._preview_prune_candidates` accepts `job_id`. Changing whether a blank `--job ''` with valid filters returns zero matches versus raising an error is out of scope because backlog item `xshjlg` explicitly specifies moving blank `job_id` short-circuiting after all input validators.

## Scope check

- Over-scope: none. Only `src/pubrun/status.py` (containing `filter_runs`) and `tests/test_status.py` (containing `TestFilterRunsValidationAndLimit`) are modified.
- Under-scope: none. All three bypassed validators named in `xshjlg` (`status_filter`, `not_status_filter`, and `older_than`) plus `limit` are validated before blank `job_id` returns `[]`, and both direct `filter_runs` calls and end-to-end `pubrun status` CLI invocations are tested.

## Required tests / validation

1. `python3 -m pytest tests/test_status.py tests/test_status_bugs.py tests/test_slurm_grouping.py tests/test_cli_negative_paths.py -v`
2. `python3 -m pytest tests/test_status.py tests/test_status_bugs.py tests/test_slurm_grouping.py -v -p randomly`
3. `python3 -m mypy && python3 -m mypy --platform win32 && python3 -m mypy --platform darwin`

## Spec / documentation sync

Not applicable. This change fixes an input-validation ordering defect in `src/pubrun/status.py::filter_runs` so invalid `--status`, `--not-status`, and `--older-than` values consistently raise `ValueError` even when `--job` is blank; no CLI flags, configuration keys, manifest schemas, or public Application Programming Interface (API) signatures change.

## Open questions

None. Backlog item `xshjlg` names the exact function (`src/pubrun/status.py::filter_runs`), the bypassed validators (`status_filter`, `not_status_filter`, and `older_than`), the expected fail-closed behavior (`ValueError` before blank `job_id` short-circuiting), and the CLI reproduction (`pubrun status --job '' -s bogus_status`).

## Validation and cross-check (verify before reporting done)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'. Runtime-demonstration reachability rule: for each `V-*` item demanding the software be observed acting (such as a run, a dispatch, or a transition), as distinct from items demanding a diff, a file's content, or a test result (which are reachable by construction), name the code path that produces the observation or the sibling `E-*` that creates it, else the demand is UNDER-SCOPE.

- [x] V-01 validates E-01
  - Required evidence: Pasted output of (1) `git diff -- src/pubrun/status.py` showing `filter_runs` running `_validate_limit`, `_validate_status_tokens` for `status_filter` and `not_status_filter`, and `_parse_older_than_days` for `older_than` before the blank `job_id` early return (`if not target_job: return []`), and (2) Command 3 (`mypy` on Linux, `win32`, and `darwin`) exiting `0` with zero issues.
  - Observed evidence:
    1. `git diff -- src/pubrun/status.py` (exit 0):
       ```diff
       diff --git a/src/pubrun/status.py b/src/pubrun/status.py
       index dbb0c90..c7ed0a5 100644
       --- a/src/pubrun/status.py
       +++ b/src/pubrun/status.py
       @@ -1049,6 +1049,21 @@ def filter_runs(
            """Filter a list of runs by search pattern, status, job/group ID, age limit, limit count, and exit code."""
            _validate_limit(limit)

       +    # Validate status and age filter inputs before any early return (such as a blank job_id).
       +    allowed: Optional[List[str]] = None
       +    if status_filter:
       +        allowed = [s.strip().lower() for s in status_filter.split(",") if s.strip()]
       +        _validate_status_tokens(allowed, flag_name="--status")
       +
       +    excluded: Optional[List[str]] = None
       +    if not_status_filter:
       +        excluded = [s.strip().lower() for s in not_status_filter.split(",") if s.strip()]
       +        _validate_status_tokens(excluded, flag_name="--not-status")
       +
       +    older_than_days: Optional[float] = None
       +    if older_than is not None:
       +        older_than_days = _parse_older_than_days(older_than)
       +
            # 0. Filter by scheduler job_id / array_job_id / group_id (exact match after trim)
            if job_id is not None:
                target_job = job_id.strip() if isinstance(job_id, str) else ""
       @@ -1063,21 +1078,16 @@ def filter_runs(
                    )
                ]

       -    # 1. Filter by status (validate non-empty tokens against VALID_STATUSES)
       -    if status_filter:
       -        allowed = [s.strip().lower() for s in status_filter.split(",") if s.strip()]
       -        _validate_status_tokens(allowed, flag_name="--status")
       +    # 1. Filter by status (tokens already validated against VALID_STATUSES)
       +    if allowed is not None:
                if allowed:
                    runs = [r for r in runs if r.status.lower() in allowed]
                else:
                    runs = []

       -    # 1b. Exclude by status (validate non-empty tokens against VALID_STATUSES)
       -    if not_status_filter:
       -        excluded = [s.strip().lower() for s in not_status_filter.split(",") if s.strip()]
       -        _validate_status_tokens(excluded, flag_name="--not-status")
       -        if excluded:
       -            runs = [r for r in runs if r.status.lower() not in excluded]
       +    # 1b. Exclude by status (tokens already validated against VALID_STATUSES)
       +    if excluded:
       +        runs = [r for r in runs if r.status.lower() not in excluded]

            # 2. Filter by search string/regex
            if filter_str:
       @@ -1115,10 +1125,8 @@ def filter_runs(
                        (r.run_id and q in r.run_id.lower())
                    )]

       -    # 3. Filter by age (older_than). An invalid value raises rather than
       -    # silently disabling the filter, which would widen cleanup to every run.
       -    if older_than is not None:
       -        older_than_days = _parse_older_than_days(older_than)
       +    # 3. Filter by age (older_than already validated and parsed above)
       +    if older_than_days is not None:
                now = time.time()
                filtered = []
                for r in runs:
       ```
    2. `python3 -m mypy && python3 -m mypy --platform win32 && python3 -m mypy --platform darwin` (exit 0):
       ```text
       Success: no issues found in 92 source files
       Success: no issues found in 92 source files
       Success: no issues found in 92 source files
       ```
  - Result: pass

- [x] V-02 validates E-02
  - Required evidence: Pasted output of Commands 1, 2, and 3 from `## Required tests / validation` all exiting `0`, with the new blank-`job_id` unit and CLI regression tests in `tests/test_status.py::TestFilterRunsValidationAndLimit` (exercising `src/pubrun/status.py::filter_runs` updated in `E-01` both directly and via `pubrun.__main__.main`) visibly listed as `PASSED`.
  - Observed evidence:
    1. Command 1 (`python3 -m pytest tests/test_status.py tests/test_status_bugs.py tests/test_slurm_grouping.py tests/test_cli_negative_paths.py -v`, exit 0):
       ```text
       collected 263 items
       ...
       tests/test_status.py::TestFilterRunsValidationAndLimit::test_blank_or_non_string_job_id_still_validates_status_filters[bogus_status-status_filter---status-] PASSED [ 34%]
       tests/test_status.py::TestFilterRunsValidationAndLimit::test_blank_or_non_string_job_id_still_validates_status_filters[bogus_status-status_filter---status-   ] PASSED [ 34%]
       tests/test_status.py::TestFilterRunsValidationAndLimit::test_blank_or_non_string_job_id_still_validates_status_filters[bogus_status-status_filter---status-\t\n] PASSED [ 34%]
       tests/test_status.py::TestFilterRunsValidationAndLimit::test_blank_or_non_string_job_id_still_validates_status_filters[bogus_status-status_filter---status-123] PASSED [ 35%]
       tests/test_status.py::TestFilterRunsValidationAndLimit::test_blank_or_non_string_job_id_still_validates_status_filters[bogus_status-not_status_filter---not-status-] PASSED [ 35%]
       tests/test_status.py::TestFilterRunsValidationAndLimit::test_blank_or_non_string_job_id_still_validates_status_filters[bogus_status-not_status_filter---not-status-   ] PASSED [ 36%]
       tests/test_status.py::TestFilterRunsValidationAndLimit::test_blank_or_non_string_job_id_still_validates_status_filters[bogus_status-not_status_filter---not-status-\t\n] PASSED [ 36%]
       tests/test_status.py::TestFilterRunsValidationAndLimit::test_blank_or_non_string_job_id_still_validates_status_filters[bogus_status-not_status_filter---not-status-123] PASSED [ 36%]
       tests/test_status.py::TestFilterRunsValidationAndLimit::test_blank_or_non_string_job_id_still_validates_status_filters[completed,bogus_status-status_filter---status-] PASSED [ 37%]
       tests/test_status.py::TestFilterRunsValidationAndLimit::test_blank_or_non_string_job_id_still_validates_status_filters[completed,bogus_status-status_filter---status-   ] PASSED [ 37%]
       tests/test_status.py::TestFilterRunsValidationAndLimit::test_blank_or_non_string_job_id_still_validates_status_filters[completed,bogus_status-status_filter---status-\t\n] PASSED [ 38%]
       tests/test_status.py::TestFilterRunsValidationAndLimit::test_blank_or_non_string_job_id_still_validates_status_filters[completed,bogus_status-status_filter---status-123] PASSED [ 38%]
       tests/test_status.py::TestFilterRunsValidationAndLimit::test_blank_or_non_string_job_id_still_validates_status_filters[completed,bogus_status-not_status_filter---not-status-] PASSED [ 38%]
       tests/test_status.py::TestFilterRunsValidationAndLimit::test_blank_or_non_string_job_id_still_validates_status_filters[completed,bogus_status-not_status_filter---not-status-   ] PASSED [ 39%]
       tests/test_status.py::TestFilterRunsValidationAndLimit::test_blank_or_non_string_job_id_still_validates_status_filters[completed,bogus_status-not_status_filter---not-status-\t\n] PASSED [ 39%]
       tests/test_status.py::TestFilterRunsValidationAndLimit::test_blank_or_non_string_job_id_still_validates_status_filters[completed,bogus_status-not_status_filter---not-status-123] PASSED [ 39%]
       tests/test_status.py::TestFilterRunsValidationAndLimit::test_blank_job_id_still_validates_older_than[bogus-] PASSED [ 40%]
       tests/test_status.py::TestFilterRunsValidationAndLimit::test_blank_job_id_still_validates_older_than[bogus-   ] PASSED [ 40%]
       tests/test_status.py::TestFilterRunsValidationAndLimit::test_blank_job_id_still_validates_older_than[-] PASSED [ 41%]
       tests/test_status.py::TestFilterRunsValidationAndLimit::test_blank_job_id_still_validates_older_than[-   ] PASSED [ 41%]
       tests/test_status.py::TestFilterRunsValidationAndLimit::test_blank_job_id_still_validates_older_than[-5d-] PASSED [ 41%]
       tests/test_status.py::TestFilterRunsValidationAndLimit::test_blank_job_id_still_validates_older_than[-5d-   ] PASSED [ 42%]
       tests/test_status.py::TestFilterRunsValidationAndLimit::test_blank_job_id_still_validates_older_than[nan-] PASSED [ 42%]
       tests/test_status.py::TestFilterRunsValidationAndLimit::test_blank_job_id_still_validates_older_than[nan-   ] PASSED [ 42%]
       tests/test_status.py::TestFilterRunsValidationAndLimit::test_blank_job_id_with_valid_filters_and_padded_job_id PASSED [ 43%]
       tests/test_status.py::TestFilterRunsValidationAndLimit::test_cli_status_blank_job_id_fails_closed_on_invalid_filters PASSED [ 43%]
       ...
       ============================= 263 passed in 16.93s =============================
       ```
    2. Command 2 (`python3 -m pytest tests/test_status.py tests/test_status_bugs.py tests/test_slurm_grouping.py -v -p randomly`, exit 0):
       ```text
       Using --randomly-seed=1514766206
       collected 215 items
       ...
       tests/test_status.py::TestFilterRunsValidationAndLimit::test_cli_status_blank_job_id_fails_closed_on_invalid_filters PASSED [ 58%]
       tests/test_status.py::TestFilterRunsValidationAndLimit::test_blank_job_id_with_valid_filters_and_padded_job_id PASSED [ 60%]
       ...
       ============================= 215 passed in 9.37s ==============================
       ```
    3. Command 3 (`python3 -m mypy && python3 -m mypy --platform win32 && python3 -m mypy --platform darwin`, exit 0):
       ```text
       Success: no issues found in 92 source files
       Success: no issues found in 92 source files
       Success: no issues found in 92 source files
       ```
    4. Focused `python3 -m pytest tests/test_status.py::TestFilterRunsValidationAndLimit -v` (exit 0): `36 passed in 0.23s`.
  - Result: pass

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

1. **Open questions and approval:** This plan is a proposal and must not be executed until all blocking open questions are resolved (none remain) and explicit human approval is recorded (`aw ipd set approved 5bzyp0 --by-human`).
2. **Scope declaration:** `- Scope-Paths:` declares the expected files this plan modifies (`src/pubrun/status.py`, `tests/test_status.py`). Keep changes within this scope; if execution genuinely requires editing an additional file or leaving a declared file untouched, make the necessary change and justify the delta at finalization with `--scope-reason` (per out-of-scope path) or `--scope-ack` (per declared-but-unmodified path) rather than stopping mid-run. Stop and report only on a genuinely unsafe condition (such as an unresolvable concurrent-edit conflict or missing prerequisite symbols).
3. **Validation honesty (hard requirement):** Every `V-*` item must paste actual runner output from this workspace confirming exit `0` and the required behavior; never claim passing tests or type checks that were not actually run.
4. **Commits and push policy:** Commit only files changed for this plan using `aw commit 5bzyp0 -- <paths>` (never `git add -A`, bare `git add`, `git commit -a`, or raw `git commit`). Never push, tag, or publish.
5. **Lifecycle finalization:** On completion, finalize this plan to `.aw/records/plans/executed/` only after every `E-*` item is `performed` and every `V-*` item is `pass`. When run under `aw oc run` or `aw agy run`, the runner owns `aw ipd finalize 5bzyp0`; when executed manually outside a runner, the executor runs `aw ipd finalize 5bzyp0` (never hand-roll `git mv` to `executed/`).
