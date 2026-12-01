# IPD: Shared scheduler CLI helpers for PBS, LSF, and SGE reconciliation

- Date: 2026-11-30
- Kind: child
- Concern: Backlog item `fw6yj1` asks for out-of-band reconciliation adapters for Portable Batch System (PBS), Load Sharing Facility (LSF), and Sun Grid Engine (SGE). The three adapters need the same subprocess, batching, warning, and parsing logic. Writing that logic three times would let the copies drift apart.
- Scope: Add one private, standard-library-only helper module, `src/pubrun/reconcile/_scheduler_cli.py`, and its unit tests. The module holds input validation, ID batching, safe subprocess execution, text sanitizing, bounded warnings, timestamp, duration, memory, and signal parsing, and a job-ID reuse guard. This plan adds no adapter and changes no existing file.
- Scope-Paths: src/pubrun/reconcile/_scheduler_cli.py, tests/test_reconcile_scheduler_cli.py
- Item-Dependencies: none
- Status: executed
- Readiness: go-pending-approval
- Review-Depth: standard
- Work-Kind: feature
- Priority: low
- From-Backlog: fw6yj1
- Set: sched-recon
- Order: 1
- Highest E allocated: 03
- Author: Claude Opus 5.5
- Id: nayeq7

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md`, including requirement 12 (diagrams).

## Workflow history

- 2026-12-01 executed (aw agy run model=Gemini-4-Neon-High): aw agy run self-finalize: nayeq7 verified (set sched-recon, attempt 1).
- 2026-12-01 approved (aw set): status set to approved
- 2026-12-01 /plan-review (Antigravity / Gemini 4 Neon (High)): APPROVE WITH REVISIONS APPLIED; PR-001..PR-005
- 2026-12-01 to-review (aw set): status set to to-review
- 2026-12-01 draft (Claude Opus 5.5): created.

## Goal

Give the PBS (`hgfk8u`), LSF (`vz6eqy`), and SGE (`z4ubi0`) Command-Line Interface (CLI) reconciliation adapters one tested set of helpers, so that each adapter file holds only its scheduler's command line, output parser, and state mapping. The helpers copy the safety rules that the Slurm adapter (`src/pubrun/reconcile/slurm.py`) already follows: no shell, a bounded timeout, a Coordinated Universal Time (UTC) time zone, the C locale, at most 200 IDs per call, and a bounded number of warnings.

The class diagram shows which helpers each adapter uses. The adapters are added by the later children; this plan adds only `_scheduler_cli`.

```mermaid
classDiagram
    class _scheduler_cli {
        +SCHED_MAX_BATCH_SIZE = 200
        +SCHED_DEFAULT_TIMEOUT_SECONDS = 15.0
        +MAX_WARNINGS_PER_TOOL = 5
        +STDERR_SNIPPET_LIMIT = 200
        +START_SKEW_SECONDS = 300.0
        +validate_batch_size()
        +validate_timeout_seconds()
        +chunk_ids()
        +resolve_binary()
        +build_scheduler_env()
        +run_scheduler_cmd()
        +sanitize_text()
        +truncate_snippet()
        +BoundedWarnings
        +parse_scheduler_timestamp_utc()
        +parse_duration_seconds()
        +parse_memory_bytes()
        +resolve_signal_name()
        +signal_exit_fields()
        +start_time_matches()
        +scheduler_ids()
    }
    class PbsReconciliationAdapter
    class LsfReconciliationAdapter
    class SgeReconciliationAdapter
    PbsReconciliationAdapter ..> _scheduler_cli : uses
    LsfReconciliationAdapter ..> _scheduler_cli : uses
    SgeReconciliationAdapter ..> _scheduler_cli : uses
```

## Detailed Implementation Checklist (TODO)

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: write for a modest executor that cannot hold much in its head. Each E-item is one step (one concern, about one file, executable in one focused pass) and its V-item names each unit it covers with its own check; a plan stays at about 5 E-items and 8 work Scope-Paths, else split it into more child plans (guidance, `IPD-Z603`). Accepted execution states: blocked, failed, pending, performed; terminal gate demands 'performed'.

### Task group 1: Subprocess, batching, and warning helpers

- [x] E-01 Create `src/pubrun/reconcile/_scheduler_cli.py` with a module docstring, `from __future__ import annotations`, standard-library imports only (Python 3.8 compatible typing), and these public names:
  - Constants: `SCHED_MAX_BATCH_SIZE = 200`, `SCHED_DEFAULT_TIMEOUT_SECONDS = 15.0`, `MAX_WARNINGS_PER_TOOL = 5`, `STDERR_SNIPPET_LIMIT = 200`, and `START_SKEW_SECONDS = 300.0`.
  - `validate_batch_size(value: Any, maximum: int = SCHED_MAX_BATCH_SIZE) -> int`. Raise `ValueError` when `value` is a `bool`, is not an `int`, is below 1, or is above `maximum`. Return `value` otherwise.
  - `validate_timeout_seconds(value: Any) -> float`. Raise `ValueError` when `value` is a `bool`, is not an `int` or `float`, is not finite, or is 0 or less. Return `float(value)` otherwise.
  - `chunk_ids(ids: Sequence[str], batch_size: int) -> List[List[str]]`. Validate `batch_size` with `validate_batch_size`, remove duplicates while keeping first-seen order, and return slices of at most `batch_size` IDs.
  - `resolve_binary(configured: Optional[str], default_name: str) -> Optional[str]`. Return `shutil.which(default_name)` when `configured` is `None`. Return `None` when `configured` is empty or only whitespace, without searching `PATH`. Otherwise return `configured.strip()`.
  - `build_scheduler_env(*, strip_prefixes: Sequence[str] = (), strip_names: Sequence[str] = (), overrides: Optional[Mapping[str, str]] = None) -> Dict[str, str]`. Copy `os.environ` without mutating it, convert non-empty `strip_prefixes` to a `tuple` (ignoring any empty string prefix) and `strip_names` to a `set`, drop every key that starts with one of those prefixes or equals one of those names, set `TZ=UTC` and `LC_ALL=C`, then apply `overrides`.
  - `run_scheduler_cmd(runner: Callable[..., Any], cmd: List[str], *, timeout_seconds: float, env: Mapping[str, str]) -> Any`. Call `runner(cmd, shell=False, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=timeout_seconds, env=dict(env))`. When `sys.modules` already holds `pubrun.capture.subprocesses` and it exposes a callable `disable_spy`, make the call inside `with disable_spy():`. Do not import that module when it is not loaded. Copy the pattern in `src/pubrun/reconcile/slurm.py::SlurmReconciliationAdapter._run_slurm_cmd`. Let exceptions from `runner` propagate; each adapter handles them.
  - `sanitize_text(raw: Any) -> str`. Return `""` for a non-string. Remove American National Standards Institute (ANSI) escape sequences (copy the expression in `src/pubrun/reconcile/slurm.py::_ANSI_ESC_RE`, do not import it), replace each American Standard Code for Information Interchange (ASCII) control character (`ord(ch) < 32`) and Delete character (`DEL`, `0x7F`) with a space, and collapse runs of whitespace to one space.
  - `truncate_snippet(raw: Any, limit: int = STDERR_SNIPPET_LIMIT) -> str`. Sanitize first. Return `""` when `limit <= 0`, return the sanitized text unchanged when `len(cleaned) <= limit`, return `cleaned[:limit]` when `1 <= limit <= 3`, and otherwise return `cleaned[: limit - 3] + "..."`.
  - `class BoundedWarnings`. The constructor takes `tool: str` and `limit: int = MAX_WARNINGS_PER_TOOL`; raise `ValueError` when `limit` is a `bool`, is not an `int`, or is negative. `add(message: str) -> None` keeps the first `limit` messages and counts the rest. `finish() -> List[str]` returns a new list containing the kept messages and, when any were dropped, one final message `"Suppressed <N> additional <tool> warning(s)."` without mutating internal state (idempotent on repeated calls).
  - Depends on: none
  - Expected outcome: The module imports with no third-party package and no `pubrun.core`, and each listed name exists with the stated behavior.
  - Execution state: performed

### Task group 2: Parsing and identity helpers

- [x] E-02 Add the parsing and identity helpers to `src/pubrun/reconcile/_scheduler_cli.py`:
  - `parse_scheduler_timestamp_utc(raw: Any) -> Optional[float]`. Return a finite Portable Operating System Interface (POSIX) epoch `float`, or `None`. Treat the text as UTC, because every adapter runs its command with `TZ=UTC`. Accept exactly these forms, after stripping and collapsing whitespace:
    - The C `ctime` form `Www Mmm D HH:MM:SS YYYY`, for example `"Mon Nov 30 10:00:00 2026"` and `"Mon Nov  3 09:05:07 2026"` (PBS and Son of Grid Engine). Restrict `Www` to the seven English three-letter weekday abbreviations (`"Mon"` through `"Sun"`, any case).
    - The LSF form with **exactly one** four-digit year: either `Mmm D HH:MM[:SS] YYYY` or `Mmm D YYYY HH:MM[:SS]`, for example `"Nov 30 10:00:00 2026"` and `"Nov 30 2026 10:00"`. Default omitted seconds to `0`. Return `None` when no year is present (never guess a year) or when two years are present. Return `None` when the text ends in an estimate marker (` L`, ` E`, or ` X`, as in `"Nov 30 10:00 2026 L"`), because an estimate is not a recorded time.
    - The Univa and Altair Grid Engine form `MM/DD/YYYY HH:MM:SS[.fff]`, for example `"11/30/2026 10:00:00.123"`. Convert any fractional digit sequence (`.\d+`) to microseconds by right-padding with `"0"` to six digits and taking the first six digits (`int(frac.ljust(6, "0")[:6])`, matching `src/pubrun/reconcile/slurm.py::_parse_slurm_timestamp_utc`).
    - A non-`bool` `int` or `float` that converts to `float` without `OverflowError`, is finite, and is greater than `0`, returned as a `float` epoch.
    - Return `None` for `None`, `""`, `"-"`, `"-/-"`, `"N/A"`, and `"unknown"` (any case), and for any other text or unsupported type.
    - Map month names with a fixed English table (`"Jan"` to `"Dec"`, any case). Do not use `time.strptime` or `datetime.strptime` with `%a` or `%b`, because those depend on the process locale. Validate calendar and time bounds with `datetime(..., tzinfo=timezone.utc)` (catching `ValueError`) and compute the epoch as `(dt - datetime(1970, 1, 1, tzinfo=timezone.utc)).total_seconds()` (or catch `(ValueError, OverflowError, OSError)` around `dt.timestamp()`, so Windows pre-1970 dates never raise `OSError`), returning `None` if not finite.
  - `parse_duration_seconds(raw: Any) -> Optional[float]`. Return `None` for any non-string. Accept `HH:MM:SS` with one or more hour digits and two-digit minutes and seconds in `00` to `59` (`"01:02:03"` is `3723.0`, `"100:00:00"` is `360000.0`), `"<N> second(s)"`, `"<N>s"` (case-insensitive unit, optional whitespace between `<N>` and unit), and a bare non-negative decimal (`"300"`, `"300.5"`), where `<N>` matches `[0-9]+(?:\.[0-9]+)?` and converts to a finite `float`. Return `None` for negative values, leading `+`, underscores, scientific notation, out-of-range minutes or seconds, non-finite values, empty strings, or other text.
  - `parse_memory_bytes(raw: Any) -> Optional[int]`. Return `None` for any non-string. Accept a non-negative decimal matching `[0-9]+(?:\.[0-9]+)?` followed by optional whitespace and an optional unit, matched case-insensitively. Accept `""`, `b`, `k`, `kb`, `kib`, `kbytes`, `m`, `mb`, `mib`, `mbytes`, `g`, `gb`, `gib`, `gbytes`, `t`, `tb`, `tib`, and `tbytes`. Multiply each unit by its power of 1024 (`1` for `""`/`b` up to `1024**4` for `t*`). Use exact `int(num) * multiplier` when no decimal point is present, and otherwise compute `float(num) * multiplier` guarded against `OverflowError` and non-finite values, rounding to the nearest `int`. Examples: `"1048576kb"` is `1073741824`, `"123 Mbytes"` is `128974848`, `"1.5G"` is `1610612736`, and `"0.000B"` is `0`. Return `None` for a negative value, `NaN`, infinity, or an unknown unit.
  - `resolve_signal_name(sig: int) -> str`. Return `signal.Signals(sig).name`, falling back to a fixed table for signals 1 to 15, 24, and 25 (copy `src/pubrun/reconcile/slurm.py::_POSIX_SIGNAL_NAMES`), then to `f"SIG{sig}"`.
  - `signal_exit_fields(sig: Any) -> Optional[Tuple[int, int, str]]`. For a non-`bool` `int` from 1 to 64, return `(128 + sig, sig, resolve_signal_name(sig))`. Return `None` otherwise.
  - `start_time_matches(candidate_started_at: Optional[float], job_started_at: Optional[float], job_ended_at: Optional[float], *, skew_seconds: float = START_SKEW_SECONDS) -> bool`. Raise `ValueError` when `skew_seconds` is a `bool`, is not an `int` or `float`, is not finite, or is negative. Treat `None` or any non-finite timestamp as unknown. Return `False` when `candidate_started_at` and `job_started_at` are both known and `candidate_started_at < job_started_at - skew_seconds`. Return `False` when `candidate_started_at` and `job_ended_at` are both known and `candidate_started_at > job_ended_at + skew_seconds`. Return `True` otherwise. The adapters use this check to reject a record that belongs to an older job with a reused ID.
  - `scheduler_ids(candidate: ReconciliationCandidate, kind: str) -> Optional[Tuple[str, Optional[str], Optional[str]]]`. When `candidate.scheduler` is a `dict` whose `kind` equals `kind`, return the stripped string values of `job_id`, `array_job_id`, and `array_task_id`. Treat a non-string or blank value as `None`. Return `None` when `job_id` is `None`, or when the dictionary or kind does not match.
  - Depends on: E-01
  - Expected outcome: Each helper returns the stated value for each listed example and `None` (or `False`) for each listed rejection.
  - Execution state: performed

### Task group 3: Unit tests

- [x] E-03 Create `tests/test_reconcile_scheduler_cli.py`. Each test calls the helpers and asserts on return values, raised exceptions, or the arguments a fake `runner` received. No test reads source code. Cover:
  - `validate_batch_size` accepts 1 and 200 and rejects 0, -1, 201, `True`, and `"5"`. `validate_timeout_seconds` accepts 1 and 0.5 and rejects 0, -1.0, `float("nan")`, `float("inf")`, and `True`.
  - `chunk_ids` with 450 distinct IDs plus 2 duplicates returns chunks of 200, 200, and 50 in first-seen order; empty input returns `[]`; invalid `batch_size` raises `ValueError`.
  - `resolve_binary` with `None` (monkeypatched `shutil.which`), `""`, `"  "`, and `" /opt/pbs/bin/qstat "`.
  - `build_scheduler_env` strips a listed prefix (passing a `list` for `strip_prefixes`, including an ignored empty string `""`) and a listed name, keeps other keys, sets `TZ=UTC` and `LC_ALL=C`, applies an override, and does not mutate `os.environ`.
  - `run_scheduler_cmd` passes `shell=False`, `capture_output=True`, `text=True`, `encoding="utf-8"`, `errors="replace"`, the timeout, and the environment to a fake `runner`, and lets `runner` exceptions propagate. A second test removes `pubrun.capture.subprocesses` from `sys.modules` via `monkeypatch.delitem(..., raising=False)` and asserts that `run_scheduler_cmd` completes without importing it. A third test imports `pubrun.capture.subprocesses`, records `src/pubrun/capture/subprocesses.py::_spy_depth` inside the fake `runner`, and asserts that the depth is 1 or more during the call and returns to its prior value afterwards.
  - `sanitize_text` removes an ANSI color sequence and control characters/DEL, collapses whitespace, and returns `""` for non-strings. `truncate_snippet` cuts a 300-character string to 200 characters ending in `...`, leaves short strings unchanged, and respects `limit <= 3` and `limit == 0`.
  - `BoundedWarnings` with 7 messages returns 5 messages plus `"Suppressed 2 additional qstat warning(s)."`, with 3 messages returns exactly those 3, returns identical results when `finish()` is called twice, and rejects negative or `bool` `limit`.
  - `parse_scheduler_timestamp_utc` for every accepted example (including `.5` and `.123456789` fractional seconds and numeric epochs) and every rejected value listed in E-02 (including missing year, duplicate year, estimate markers ` L`/` E`/` X`, invalid weekday, invalid calendar date, `0`, `-1`, `True`, `float("nan")`, `float("inf")`, and `10**400`), comparing against epochs computed with `calendar.timegm`.
  - `parse_duration_seconds` (valid forms plus non-string, negative, `01:99:00`, `+300`, `nan`, `inf`), `parse_memory_bytes` (valid forms plus bare integer, non-string, negative, `NaN`, `inf`, unknown unit), `resolve_signal_name` and `signal_exit_fields` (`9` gives `(137, 9, "SIGKILL")`, `15` gives `(143, 15, "SIGTERM")`, unmapped `60` gives `(188, 60, "SIG60")`, and `0`, `-1`, `65`, `True`, `"9"` give `None`), and `start_time_matches` (inside the window, 301 seconds before the job start, 301 seconds after the job end, unknown/`None`/non-finite values, and invalid `skew_seconds`).
  - `scheduler_ids` for a matching kind, a different kind, a non-dict, a blank `job_id`, and non-string fields.
  - Depends on: E-01, E-02
  - Expected outcome: `python3 -m pytest tests/test_reconcile_scheduler_cli.py -v` passes with zero failures and zero skips.
  - Execution state: performed

## Project conventions discovered (Step 0)

- `src/pubrun/reconcile/slurm.py::SlurmReconciliationAdapter._run_slurm_cmd` sets `TZ=UTC` and `LC_ALL=C`, removes `SQUEUE_*` and `SACCT_*` variables, calls the injected `runner` with `shell=False`, and wraps the call in `disable_spy()` only when `pubrun.capture.subprocesses` is already in `sys.modules`.
- `src/pubrun/reconcile/slurm.py::_MAX_WARNINGS_PER_TOOL` limits warnings to `5` per tool and adds one `"Suppressed N additional ... warning(s)."` line.
- `src/pubrun/reconcile/__init__.py` states that the package uses only the Python standard library and never imports `pubrun.core`. `tests/test_report_subpackage_integrity.py` checks that `import pubrun` does not load `pubrun.reconcile`. Note that importing `pubrun.reconcile.*` directly in a fresh interpreter executes `src/pubrun/__init__.py`, which loads `pubrun.core`; verifying `_scheduler_cli.py` in isolation therefore stubs the parent `pubrun` and `pubrun.reconcile` packages in `sys.modules`.
- `src/pubrun/reconcile/base.py::ReconciliationCandidate.scheduler` is an optional `dict`, filled by `src/pubrun/reconcile/engine.py::_extract_scheduler` from `.pubrun.lock` and `manifest.json`. `src/pubrun/capture/scheduler.py::get_scheduler_info` writes `kind` as `"pbs"`, `"lsf"`, or `"sge"` with string `job_id`, `array_job_id`, and `array_task_id`.
- Research `f13s5j` (`.aw/records/research/20261130-sched-recon-01-f13s5j-pbs-lsf-sge-accounting-cli-formats.claude-opus.findings.md`) records the timestamp, duration, and memory formats used here. None was checked on a live cluster.
- Tests run with `python3 -m pytest <file> -v`, and type checks in `.github/workflows/ci.yml` (`typecheck` job) run `mypy --python-version 3.10` plus `mypy --platform <p>` for `linux`, `win32`, and `darwin`.

## Findings

| ID | Concerns | Severity | Remediation Risk | Persona | Summary |
|---|---|---|---|---|---|
| `SRC-01` | maintainability | Medium | Low | Architect | Three adapters need the same subprocess, batching, and warning rules. One shared module keeps them identical. |
| `SRC-02` | correctness | High | Low | Domain Expert | PBS, LSF, and SGE print local-format dates with English month names. Locale-dependent `strptime` with `%b` can fail on a non-English host, so a fixed month table is used. |
| `SRC-03` | correctness; safety | High | Low | Red-Teamer | PBS and SGE job numbers wrap and are reused. Without a start-time check, an adapter could attach an old job's outcome to a new run. |

## Proposed changes (ordered, validatable)

1. `E-01` (`src/pubrun/reconcile/_scheduler_cli.py`): constants, input validation, ID batching, binary lookup, environment building, safe command execution, text sanitizing, and bounded warnings.
2. `E-02` (`src/pubrun/reconcile/_scheduler_cli.py`): timestamp, duration, memory, and signal parsing, the job-ID reuse guard, and candidate ID extraction.
3. `E-03` (`tests/test_reconcile_scheduler_cli.py`): behavior tests for every helper.

## Deferred / out of scope (with reason)

- Moving `src/pubrun/reconcile/slurm.py` onto these helpers is not part of this plan. The Slurm adapter is executed, tested, and in use, and a refactor would risk a regression for no user-visible gain.
  - Carrier-Declined: the Slurm adapter is stable, and the duplicated code is small.
- The PBS adapter that uses these helpers is added by sibling child `hgfk8u` (Order 2).
  - Carrier: hgfk8u
- The LSF adapter that uses these helpers is added by sibling child `vz6eqy` (Order 3).
  - Carrier: vz6eqy
- The SGE adapter that uses these helpers is added by sibling child `z4ubi0` (Order 4).
  - Carrier: z4ubi0

## Scope check

- Over-scope: none. The plan adds one new source file and one new test file.
- Under-scope: none for Order 1. Adapters, registration, and documentation belong to Orders 2 to 6 of Set `sched-recon`.

## Required tests / validation

1. `python3 -m pytest tests/test_reconcile_scheduler_cli.py -v`
2. `python3 -m mypy --python-version 3.10 src/pubrun/reconcile/_scheduler_cli.py` and `for p in linux win32 darwin; do python3 -m mypy --platform "$p" src/pubrun/reconcile/_scheduler_cli.py || exit 1; done`
3. `python3 -m pytest tests/test_report_subpackage_integrity.py -v`, to show that `import pubrun` still does not load `pubrun.reconcile`.

## Spec / documentation sync

Not applicable for Order 1. The module is private (leading underscore). Child `qdem95` (Order 6) lists it in `docs/architecture.md#21. System Components`.

## Open questions

None. The formats come from research `f13s5j`. Live-cluster confirmation is carried by backlog item `yxptdx` through the adapter children.

## Validation and cross-check (verify before reporting done)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'. Runtime-demonstration reachability rule: for each `V-*` item demanding the software be observed acting (such as a run, a dispatch, or a transition), as distinct from items demanding a diff, a file's content, or a test result (which are reachable by construction), name the code path that produces the observation or the sibling `E-*` that creates it, else the demand is UNDER-SCOPE.

- [x] V-01 validates E-01
  - Required evidence: Paste the lines of `python3 -m pytest tests/test_reconcile_scheduler_cli.py -v` for the validation, chunking, binary, environment, command (including `disable_spy` active and unloaded-module isolation), sanitizing, snippet-truncation, and `BoundedWarnings` tests, each marked `PASSED`. Paste the output of `python3 -c "import sys, types; p = types.ModuleType('pubrun'); p.__path__ = ['src/pubrun']; r = types.ModuleType('pubrun.reconcile'); r.__path__ = ['src/pubrun/reconcile']; sys.modules['pubrun'] = p; sys.modules['pubrun.reconcile'] = r; import pubrun.reconcile._scheduler_cli; print(sorted(k for k in sys.modules if k.startswith('pubrun.')))"` and show that it lists no `pubrun.core` and no `pubrun.capture.subprocesses` (stubbing `pubrun` and `pubrun.reconcile` avoids triggering `src/pubrun/__init__.py` eager core boot and auto-start).
  - Observed evidence:
    ```text
    tests/test_reconcile_scheduler_cli.py::test_module_constants PASSED      [  0%]
    tests/test_reconcile_scheduler_cli.py::test_validate_batch_size_accepts_valid[1] PASSED [  1%]
    tests/test_reconcile_scheduler_cli.py::test_validate_batch_size_accepts_valid[50] PASSED [  1%]
    tests/test_reconcile_scheduler_cli.py::test_validate_batch_size_accepts_valid[200] PASSED [  2%]
    tests/test_reconcile_scheduler_cli.py::test_validate_batch_size_rejects_invalid[0] PASSED [  3%]
    tests/test_reconcile_scheduler_cli.py::test_validate_batch_size_rejects_invalid[-1] PASSED [  3%]
    tests/test_reconcile_scheduler_cli.py::test_validate_batch_size_rejects_invalid[201] PASSED [  4%]
    tests/test_reconcile_scheduler_cli.py::test_validate_batch_size_rejects_invalid[True] PASSED [  5%]
    tests/test_reconcile_scheduler_cli.py::test_validate_batch_size_rejects_invalid[False] PASSED [  5%]
    tests/test_reconcile_scheduler_cli.py::test_validate_batch_size_rejects_invalid[5] PASSED [  6%]
    tests/test_reconcile_scheduler_cli.py::test_validate_batch_size_rejects_invalid[1.5] PASSED [  7%]
    tests/test_reconcile_scheduler_cli.py::test_validate_batch_size_rejects_invalid[None] PASSED [  7%]
    tests/test_reconcile_scheduler_cli.py::test_validate_batch_size_custom_maximum PASSED [  8%]
    tests/test_reconcile_scheduler_cli.py::test_validate_timeout_seconds_accepts_valid[1-1.0] PASSED [  9%]
    tests/test_reconcile_scheduler_cli.py::test_validate_timeout_seconds_accepts_valid[0.5-0.5] PASSED [  9%]
    tests/test_reconcile_scheduler_cli.py::test_validate_timeout_seconds_accepts_valid[15.0-15.0] PASSED [ 10%]
    tests/test_reconcile_scheduler_cli.py::test_validate_timeout_seconds_rejects_invalid[0] PASSED [ 11%]
    tests/test_reconcile_scheduler_cli.py::test_validate_timeout_seconds_rejects_invalid[0.0] PASSED [ 11%]
    tests/test_reconcile_scheduler_cli.py::test_validate_timeout_seconds_rejects_invalid[-1.0] PASSED [ 12%]
    tests/test_reconcile_scheduler_cli.py::test_validate_timeout_seconds_rejects_invalid[nan] PASSED [ 13%]
    tests/test_reconcile_scheduler_cli.py::test_validate_timeout_seconds_rejects_invalid[inf] PASSED [ 13%]
    tests/test_reconcile_scheduler_cli.py::test_validate_timeout_seconds_rejects_invalid[-inf] PASSED [ 14%]
    tests/test_reconcile_scheduler_cli.py::test_validate_timeout_seconds_rejects_invalid[True] PASSED [ 15%]
    tests/test_reconcile_scheduler_cli.py::test_validate_timeout_seconds_rejects_invalid[False] PASSED [ 15%]
    tests/test_reconcile_scheduler_cli.py::test_validate_timeout_seconds_rejects_invalid[5] PASSED [ 16%]
    tests/test_reconcile_scheduler_cli.py::test_validate_timeout_seconds_rejects_invalid[None] PASSED [ 17%]
    tests/test_reconcile_scheduler_cli.py::test_validate_timeout_seconds_rejects_invalid[overflow_int] PASSED [ 17%]
    tests/test_reconcile_scheduler_cli.py::test_chunk_ids_deduplicates_and_splits_in_order PASSED [ 18%]
    tests/test_reconcile_scheduler_cli.py::test_chunk_ids_empty_and_invalid_batch_size PASSED [ 19%]
    tests/test_reconcile_scheduler_cli.py::test_resolve_binary_behavior PASSED [ 19%]
    tests/test_reconcile_scheduler_cli.py::test_build_scheduler_env_strips_and_overrides_without_mutating_environ PASSED [ 20%]
    tests/test_reconcile_scheduler_cli.py::test_run_scheduler_cmd_passes_safe_arguments_and_propagates_exceptions PASSED [ 21%]
    tests/test_reconcile_scheduler_cli.py::test_run_scheduler_cmd_does_not_import_subprocesses_when_unloaded PASSED [ 21%]
    tests/test_reconcile_scheduler_cli.py::test_run_scheduler_cmd_activates_disable_spy_when_loaded PASSED [ 22%]
    tests/test_reconcile_scheduler_cli.py::test_sanitize_text_strips_ansi_controls_and_handles_non_strings PASSED [ 23%]
    tests/test_reconcile_scheduler_cli.py::test_truncate_snippet_bounds_and_edge_limits PASSED [ 23%]
    tests/test_reconcile_scheduler_cli.py::test_bounded_warnings_cap_idempotence_and_validation PASSED [ 24%]
    ```
    Isolated import check output (no `pubrun.core` and no `pubrun.capture.subprocesses`):
    ```text
    ['pubrun.reconcile', 'pubrun.reconcile._scheduler_cli']
    ```
  - Result: pass

- [x] V-02 validates E-02
  - Required evidence: Paste the lines of the same pytest run for the timestamp, duration, memory, signal, `start_time_matches`, and `scheduler_ids` tests, each marked `PASSED`. Paste the output of `python3 -m mypy --python-version 3.10 src/pubrun/reconcile/_scheduler_cli.py` and the three-platform `mypy` loop showing `Success: no issues found` for Python 3.10, `linux`, `win32`, and `darwin`.
  - Observed evidence:
    ```text
    tests/test_reconcile_scheduler_cli.py::test_parse_scheduler_timestamp_utc_valid[Mon Nov 30 10:00:00 2026-1796032800.0] PASSED [ 25%]
    tests/test_reconcile_scheduler_cli.py::test_parse_scheduler_timestamp_utc_valid[Mon Nov  3 09:05:07 2026-1793696707.0] PASSED [ 25%]
    tests/test_reconcile_scheduler_cli.py::test_parse_scheduler_timestamp_utc_valid[sun jan 1 00:00:00 2026-1767225600.0] PASSED [ 26%]
    tests/test_reconcile_scheduler_cli.py::test_parse_scheduler_timestamp_utc_valid[Nov 30 10:00:00 2026-1796032800.0] PASSED [ 27%]
    tests/test_reconcile_scheduler_cli.py::test_parse_scheduler_timestamp_utc_valid[Nov 30 10:00 2026-1796032800.0] PASSED [ 27%]
    tests/test_reconcile_scheduler_cli.py::test_parse_scheduler_timestamp_utc_valid[Nov 30 2026 10:00-1796032800.0] PASSED [ 28%]
    tests/test_reconcile_scheduler_cli.py::test_parse_scheduler_timestamp_utc_valid[Nov 30 2026 10:00:00-1796032800.0] PASSED [ 29%]
    tests/test_reconcile_scheduler_cli.py::test_parse_scheduler_timestamp_utc_valid[11/30/2026 10:00:00-1796032800.0] PASSED [ 29%]
    tests/test_reconcile_scheduler_cli.py::test_parse_scheduler_timestamp_utc_valid[11/30/2026 10:00:00.123-1796032800.123] PASSED [ 30%]
    tests/test_reconcile_scheduler_cli.py::test_parse_scheduler_timestamp_utc_valid[11/30/2026 10:00:00.5-1796032800.5] PASSED [ 31%]
    tests/test_reconcile_scheduler_cli.py::test_parse_scheduler_timestamp_utc_valid[11/30/2026 10:00:00.123456789-1796032800.123456] PASSED [ 31%]
    tests/test_reconcile_scheduler_cli.py::test_parse_scheduler_timestamp_utc_valid[1796032800-1796032800.0] PASSED [ 32%]
    tests/test_reconcile_scheduler_cli.py::test_parse_scheduler_timestamp_utc_valid[1796032800.25-1796032800.25] PASSED [ 33%]
    tests/test_reconcile_scheduler_cli.py::test_parse_scheduler_timestamp_utc_valid[Fri Jan  1 00:00:00 1960--315619200.0] PASSED [ 33%]
    tests/test_reconcile_scheduler_cli.py::test_parse_scheduler_timestamp_utc_rejected[None] PASSED [ 34%]
    tests/test_reconcile_scheduler_cli.py::test_parse_scheduler_timestamp_utc_rejected[] PASSED [ 35%]
    tests/test_reconcile_scheduler_cli.py::test_parse_scheduler_timestamp_utc_rejected[   ] PASSED [ 35%]
    tests/test_reconcile_scheduler_cli.py::test_parse_scheduler_timestamp_utc_rejected[-] PASSED [ 36%]
    tests/test_reconcile_scheduler_cli.py::test_parse_scheduler_timestamp_utc_rejected[-/-] PASSED [ 37%]
    tests/test_reconcile_scheduler_cli.py::test_parse_scheduler_timestamp_utc_rejected[N/A] PASSED [ 37%]
    tests/test_reconcile_scheduler_cli.py::test_parse_scheduler_timestamp_utc_rejected[n/a] PASSED [ 38%]
    tests/test_reconcile_scheduler_cli.py::test_parse_scheduler_timestamp_utc_rejected[unknown] PASSED [ 39%]
    tests/test_reconcile_scheduler_cli.py::test_parse_scheduler_timestamp_utc_rejected[UNKNOWN] PASSED [ 39%]
    tests/test_reconcile_scheduler_cli.py::test_parse_scheduler_timestamp_utc_rejected[Nov 30 10:00] PASSED [ 40%]
    tests/test_reconcile_scheduler_cli.py::test_parse_scheduler_timestamp_utc_rejected[Nov 30 10:00:00] PASSED [ 41%]
    tests/test_reconcile_scheduler_cli.py::test_parse_scheduler_timestamp_utc_rejected[Nov 30 2026 10:00 2026] PASSED [ 41%]
    tests/test_reconcile_scheduler_cli.py::test_parse_scheduler_timestamp_utc_rejected[Nov 30 2026 10:00:00 2026] PASSED [ 42%]
    tests/test_reconcile_scheduler_cli.py::test_parse_scheduler_timestamp_utc_rejected[Nov 30 10:00 2026 L] PASSED [ 43%]
    tests/test_reconcile_scheduler_cli.py::test_parse_scheduler_timestamp_utc_rejected[Nov 30 10:00 2026 E] PASSED [ 43%]
    tests/test_reconcile_scheduler_cli.py::test_parse_scheduler_timestamp_utc_rejected[Nov 30 10:00 2026 X] PASSED [ 44%]
    tests/test_reconcile_scheduler_cli.py::test_parse_scheduler_timestamp_utc_rejected[Nov 30 2026 10:00 L] PASSED [ 45%]
    tests/test_reconcile_scheduler_cli.py::test_parse_scheduler_timestamp_utc_rejected[Foo Nov 30 10:00:00 2026] PASSED [ 45%]
    tests/test_reconcile_scheduler_cli.py::test_parse_scheduler_timestamp_utc_rejected[Mon Foo 30 10:00:00 2026] PASSED [ 46%]
    tests/test_reconcile_scheduler_cli.py::test_parse_scheduler_timestamp_utc_rejected[Mon Feb 30 10:00:00 2026] PASSED [ 47%]
    tests/test_reconcile_scheduler_cli.py::test_parse_scheduler_timestamp_utc_rejected[02/30/2026 10:00:00] PASSED [ 47%]
    tests/test_reconcile_scheduler_cli.py::test_parse_scheduler_timestamp_utc_rejected[13/01/2026 10:00:00] PASSED [ 48%]
    tests/test_reconcile_scheduler_cli.py::test_parse_scheduler_timestamp_utc_rejected[11/30/2026 25:00:00] PASSED [ 49%]
    tests/test_reconcile_scheduler_cli.py::test_parse_scheduler_timestamp_utc_rejected[11/30/2026 10:00:00.] PASSED [ 49%]
    tests/test_reconcile_scheduler_cli.py::test_parse_scheduler_timestamp_utc_rejected[0] PASSED [ 50%]
    tests/test_reconcile_scheduler_cli.py::test_parse_scheduler_timestamp_utc_rejected[0.0] PASSED [ 50%]
    tests/test_reconcile_scheduler_cli.py::test_parse_scheduler_timestamp_utc_rejected[-1] PASSED [ 51%]
    tests/test_reconcile_scheduler_cli.py::test_parse_scheduler_timestamp_utc_rejected[-100.5] PASSED [ 52%]
    tests/test_reconcile_scheduler_cli.py::test_parse_scheduler_timestamp_utc_rejected[True] PASSED [ 52%]
    tests/test_reconcile_scheduler_cli.py::test_parse_scheduler_timestamp_utc_rejected[False] PASSED [ 53%]
    tests/test_reconcile_scheduler_cli.py::test_parse_scheduler_timestamp_utc_rejected[nan] PASSED [ 54%]
    tests/test_reconcile_scheduler_cli.py::test_parse_scheduler_timestamp_utc_rejected[inf] PASSED [ 54%]
    tests/test_reconcile_scheduler_cli.py::test_parse_scheduler_timestamp_utc_rejected[-inf] PASSED [ 55%]
    tests/test_reconcile_scheduler_cli.py::test_parse_scheduler_timestamp_utc_rejected[overflow_int] PASSED [ 56%]
    tests/test_reconcile_scheduler_cli.py::test_parse_scheduler_timestamp_utc_rejected[raw34] PASSED [ 56%]
    tests/test_reconcile_scheduler_cli.py::test_parse_scheduler_timestamp_utc_rejected[raw35] PASSED [ 57%]
    tests/test_reconcile_scheduler_cli.py::test_parse_duration_seconds_valid[01:02:03-3723.0] PASSED [ 58%]
    tests/test_reconcile_scheduler_cli.py::test_parse_duration_seconds_valid[100:00:00-360000.0] PASSED [ 58%]
    tests/test_reconcile_scheduler_cli.py::test_parse_duration_seconds_valid[0:00:00-0.0] PASSED [ 59%]
    tests/test_reconcile_scheduler_cli.py::test_parse_duration_seconds_valid[3600 second(s)-3600.0] PASSED [ 60%]
    tests/test_reconcile_scheduler_cli.py::test_parse_duration_seconds_valid[3600SECOND(S)-3600.0] PASSED [ 60%]
    tests/test_reconcile_scheduler_cli.py::test_parse_duration_seconds_valid[3600s-3600.0] PASSED [ 61%]
    tests/test_reconcile_scheduler_cli.py::test_parse_duration_seconds_valid[3600 S-3600.0] PASSED [ 62%]
    tests/test_reconcile_scheduler_cli.py::test_parse_duration_seconds_valid[300-300.0] PASSED [ 62%]
    tests/test_reconcile_scheduler_cli.py::test_parse_duration_seconds_valid[300.5-300.5] PASSED [ 63%]
    tests/test_reconcile_scheduler_cli.py::test_parse_duration_seconds_valid[0-0.0] PASSED [ 64%]
    tests/test_reconcile_scheduler_cli.py::test_parse_duration_seconds_valid[  12.25 s  -12.25] PASSED [ 64%]
    tests/test_reconcile_scheduler_cli.py::test_parse_duration_seconds_rejected[None] PASSED [ 65%]
    tests/test_reconcile_scheduler_cli.py::test_parse_duration_seconds_rejected[300] PASSED [ 66%]
    tests/test_reconcile_scheduler_cli.py::test_parse_duration_seconds_rejected[300.5] PASSED [ 66%]
    tests/test_reconcile_scheduler_cli.py::test_parse_duration_seconds_rejected[True] PASSED [ 67%]
    tests/test_reconcile_scheduler_cli.py::test_parse_duration_seconds_rejected[] PASSED [ 68%]
    tests/test_reconcile_scheduler_cli.py::test_parse_duration_seconds_rejected[   ] PASSED [ 68%]
    tests/test_reconcile_scheduler_cli.py::test_parse_duration_seconds_rejected[-5] PASSED [ 69%]
    tests/test_reconcile_scheduler_cli.py::test_parse_duration_seconds_rejected[-01:00:00] PASSED [ 70%]
    tests/test_reconcile_scheduler_cli.py::test_parse_duration_seconds_rejected[01:99:00] PASSED [ 70%]
    tests/test_reconcile_scheduler_cli.py::test_parse_duration_seconds_rejected[01:00:60] PASSED [ 71%]
    tests/test_reconcile_scheduler_cli.py::test_parse_duration_seconds_rejected[+300] PASSED [ 72%]
    tests/test_reconcile_scheduler_cli.py::test_parse_duration_seconds_rejected[1_000] PASSED [ 72%]
    tests/test_reconcile_scheduler_cli.py::test_parse_duration_seconds_rejected[1e5] PASSED [ 73%]
    tests/test_reconcile_scheduler_cli.py::test_parse_duration_seconds_rejected[nan] PASSED [ 74%]
    tests/test_reconcile_scheduler_cli.py::test_parse_duration_seconds_rejected[inf] PASSED [ 74%]
    tests/test_reconcile_scheduler_cli.py::test_parse_duration_seconds_rejected[300 seconds] PASSED [ 75%]
    tests/test_reconcile_scheduler_cli.py::test_parse_duration_seconds_rejected[300m] PASSED [ 76%]
    tests/test_reconcile_scheduler_cli.py::test_parse_duration_seconds_rejected[overflow_str] PASSED [ 76%]
    tests/test_reconcile_scheduler_cli.py::test_parse_memory_bytes_valid[1048576kb-1073741824] PASSED [ 77%]
    tests/test_reconcile_scheduler_cli.py::test_parse_memory_bytes_valid[123 Mbytes-128974848] PASSED [ 78%]
    tests/test_reconcile_scheduler_cli.py::test_parse_memory_bytes_valid[1.5G-1610612736] PASSED [ 78%]
    tests/test_reconcile_scheduler_cli.py::test_parse_memory_bytes_valid[0.000B-0] PASSED [ 79%]
    tests/test_reconcile_scheduler_cli.py::test_parse_memory_bytes_valid[4096-4096] PASSED [ 80%]
    tests/test_reconcile_scheduler_cli.py::test_parse_memory_bytes_valid[2b-2] PASSED [ 80%]
    tests/test_reconcile_scheduler_cli.py::test_parse_memory_bytes_valid[2K-2048] PASSED [ 81%]
    tests/test_reconcile_scheduler_cli.py::test_parse_memory_bytes_valid[2KiB-2048] PASSED [ 82%]
    tests/test_reconcile_scheduler_cli.py::test_parse_memory_bytes_valid[2 kbytes-2048] PASSED [ 82%]
    tests/test_reconcile_scheduler_cli.py::test_parse_memory_bytes_valid[3m-3145728] PASSED [ 83%]
    tests/test_reconcile_scheduler_cli.py::test_parse_memory_bytes_valid[3MB-3145728] PASSED [ 84%]
    tests/test_reconcile_scheduler_cli.py::test_parse_memory_bytes_valid[3MiB-3145728] PASSED [ 84%]
    tests/test_reconcile_scheduler_cli.py::test_parse_memory_bytes_valid[4gb-4294967296] PASSED [ 85%]
    tests/test_reconcile_scheduler_cli.py::test_parse_memory_bytes_valid[4GiB-4294967296] PASSED [ 86%]
    tests/test_reconcile_scheduler_cli.py::test_parse_memory_bytes_valid[4 Gbytes-4294967296] PASSED [ 86%]
    tests/test_reconcile_scheduler_cli.py::test_parse_memory_bytes_valid[1T-1099511627776] PASSED [ 87%]
    tests/test_reconcile_scheduler_cli.py::test_parse_memory_bytes_valid[1TB-1099511627776] PASSED [ 88%]
    tests/test_reconcile_scheduler_cli.py::test_parse_memory_bytes_valid[1TiB-1099511627776] PASSED [ 88%]
    tests/test_reconcile_scheduler_cli.py::test_parse_memory_bytes_valid[1 tbytes-1099511627776] PASSED [ 89%]
    tests/test_reconcile_scheduler_cli.py::test_parse_memory_bytes_rejected[None] PASSED [ 90%]
    tests/test_reconcile_scheduler_cli.py::test_parse_memory_bytes_rejected[1024] PASSED [ 90%]
    tests/test_reconcile_scheduler_cli.py::test_parse_memory_bytes_rejected[True] PASSED [ 91%]
    tests/test_reconcile_scheduler_cli.py::test_parse_memory_bytes_rejected[] PASSED [ 92%]
    tests/test_reconcile_scheduler_cli.py::test_parse_memory_bytes_rejected[   ] PASSED [ 92%]
    tests/test_reconcile_scheduler_cli.py::test_parse_memory_bytes_rejected[-10M] PASSED [ 93%]
    tests/test_reconcile_scheduler_cli.py::test_parse_memory_bytes_rejected[+10M] PASSED [ 94%]
    tests/test_reconcile_scheduler_cli.py::test_parse_memory_bytes_rejected[NaN] PASSED [ 94%]
    tests/test_reconcile_scheduler_cli.py::test_parse_memory_bytes_rejected[inf] PASSED [ 95%]
    tests/test_reconcile_scheduler_cli.py::test_parse_memory_bytes_rejected[10PB] PASSED [ 96%]
    tests/test_reconcile_scheduler_cli.py::test_parse_memory_bytes_rejected[10foo] PASSED [ 96%]
    tests/test_reconcile_scheduler_cli.py::test_parse_memory_bytes_rejected[1e5K] PASSED [ 97%]
    tests/test_reconcile_scheduler_cli.py::test_parse_memory_bytes_rejected[overflow_mem] PASSED [ 98%]
    tests/test_reconcile_scheduler_cli.py::test_resolve_signal_name_and_signal_exit_fields PASSED [ 98%]
    tests/test_reconcile_scheduler_cli.py::test_start_time_matches_window_unknowns_and_validation PASSED [ 99%]
    tests/test_reconcile_scheduler_cli.py::test_scheduler_ids_extraction PASSED [100%]
    ```
    `mypy` output (Python 3.10 and `linux`, `win32`, `darwin`):
    ```text
    Success: no issues found in 1 source file
    platform=linux
    Success: no issues found in 1 source file
    platform=win32
    Success: no issues found in 1 source file
    platform=darwin
    Success: no issues found in 1 source file
    ```
  - Result: pass

- [x] V-03 validates E-03
  - Required evidence: Paste the final summary line of `python3 -m pytest tests/test_reconcile_scheduler_cli.py -v` showing zero failed and zero skipped, and the final summary line of `python3 -m pytest tests/test_report_subpackage_integrity.py -v` showing zero failed.
  - Observed evidence:
    ```text
    ============================= 151 passed in 0.46s ==============================
    ============================== 14 passed in 3.52s ==============================
    ```
  - Result: pass

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

Execution contract (applies once a human approves this plan):
1. **Open questions gate:** This plan has no open questions.
2. **Scope fence:** Edit only `src/pubrun/reconcile/_scheduler_cli.py` and `tests/test_reconcile_scheduler_cli.py`. Do not edit `src/pubrun/reconcile/slurm.py`. If another path must change, justify it with `--scope-reason` at finalization; stop only for a genuinely unsafe condition, such as an unresolvable concurrent edit.
3. **Honesty rule:** Paste actual command output in every `V-*` `Observed evidence:` field. Never claim that tests or type checks passed without running them.
4. **Path-scoped commits:** Commit only this plan's files with `aw commit nayeq7 -- <paths>`. Never use `git add -A`, and never push.
5. **Lifecycle transition:** After every `E-*` item is `performed`, every `V-*` item is `pass`, and `aw ipd lint --phase pre-transition` conforms, report the result in a managed lane so the runner finalizes. Outside a managed lane, run `aw ipd finalize nayeq7 --actor '<agent/model>' --message '<summary>' --apply`. Never hand-roll `git mv` to `executed/`.
