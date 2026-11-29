# IPD: Harden benchmark intake path sanitizer and run whole-Set verification

- Date: 2026-11-28
- Kind: child
- Concern: edge-cases
- Scope: whole project (pubrun)
- Scope-Paths: src/pubrun/_bench/share_safety.py, src/pubrun/_bench/harness.py, benchmarks/aggregate.py, benchmarks/pull_submissions.py, scripts/sanitize_paths.py, benchmarks/test_share_safety.py, benchmarks/test_pull_submissions.py, tests/test_sanitize_paths.py
- Item-Dependencies: executed:8g5pa9, executed:piuxhc, executed:kvwplo, executed:7q60g8, executed:nigkvw, executed:wr3nlm, executed:av9iix, executed:9y3v5i
- Status: to-review
- Review-Depth: standard
- Work-Kind: bug
- Priority: high
- Set: a1128-edge
- Order: 9
- Highest E allocated: 05
- Author: Antigravity
- Id: 386ej4

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md`, including requirement 12 (diagrams).

## Workflow history

- 2026-11-29 to-review (aw set): demoted reviewed -> to-review: gemini-4-neon-low was not good enough gemini-4-neon-high said so.
- 2026-11-29 /plan-review (Antigravity): APPROVE WITH REVISIONS APPLIED; PR-001
- 2026-11-28 /assess edge-cases (Antigravity): assessed; proposed 5 changes covering benchmark share-safety/aggregation/intake, path-sanitizer fail-closed hardening, and whole-Set verification.

## Goal

Close share-safety bypasses and aggregation/intake failure modes in `src/pubrun/_bench/` and `benchmarks/`, eliminate fail-open non-ASCII path quoting and UTF-8 corruption in `scripts/sanitize_paths.py`, and run whole-Set verification (`pytest`, benchmark/intake suites, and multi-platform `mypy`) once all eight sibling child plans in Set `a1128-edge` reach `executed`.

## Detailed Implementation Checklist (TODO)

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: each `E-*` item covers one focused change and its matching `V-*` item verifies concrete pasted evidence. Accepted execution states: blocked, failed, pending, performed; terminal gate demands `performed`.

### Task group 1: Benchmark share-safety, redaction, aggregation, and intake

- [ ] E-01 Close Unicode home-path, non-list `sys_path`, and list-nested `filesystem` bypasses in `src/pubrun/_bench/share_safety.py`, and include `os.path.realpath(home)` in `src/pubrun/_bench/harness.py`.
  - Depends on: none
  - Expected outcome: `check_share_safe` serializes with `ensure_ascii=False` and matches non-separator/non-quote characters after `/home/` and `/Users/` (catching `/home/太郎/secret`), rejects non-list non-`None` `machine.python.sys_path`, and traverses lists under `machine.filesystem`; `redact_result` includes `os.path.realpath(home)` (and POSIX-slash Windows form) in its scrubbing needles.
  - Execution state: pending

- [ ] E-02 Harden `benchmarks/aggregate.py` against non-finite floats, stale empty CSVs, and `"None"` Markdown cells, and harden `benchmarks/pull_submissions.py` encoding, `_retag` reporting, sidecar validation, and atomic writes.
  - Depends on: none
  - Expected outcome: `aggregate.py` rejects `NaN`/`Infinity` via `parse_constant` and `math.isfinite`, writes a header-only CSV when `rows` is empty, and renders `None` median/p95 values as `"-"`; `pull_submissions.py` passes `encoding="utf-8", errors="replace"` in `_run_gh`, surfaces `_retag` failures in `report["errors"]`/stderr, validates `<sha>.meta.json` dict/`sources` shapes, and writes accepted JSON and sidecar atomically via temp file + `os.replace`.
  - Execution state: pending

### Task group 2: Path-sanitizer fail-closed and file-safety hardening

- [ ] E-03 Fix non-ASCII git path quoting (`-z`), fail-closed git exit checks, strict UTF-8 decoding, symlink skipping, `getpass.getuser()` guard, literal blacklist replacement, and `rules.enabled` list validation in `scripts/sanitize_paths.py`.
  - Depends on: none
  - Expected outcome: `_staged_files`, `_unstaged_files`, and `_tracked_files` invoke `git` with `-z`, check `returncode != 0` (failing closed with a non-zero exit), and decode unquoted UTF-8 paths so non-ASCII filenames like `café.txt` are scanned; `--fix` skips non-UTF-8 files and symlinks without corrupting or following targets; `build_rules` guards `getpass.getuser()` and validates `isinstance(rules["enabled"], list)`; and literal replacements containing backslashes do not raise `re.error`/`IndexError`.
  - Execution state: pending

### Task group 3: Targeted regression tests and whole-Set verification

- [ ] E-04 Add behavior-based regression tests in `benchmarks/test_share_safety.py`, `benchmarks/test_pull_submissions.py`, and `tests/test_sanitize_paths.py`.
  - Depends on: E-01, E-02, E-03
  - Expected outcome: Regression tests verify every benchmark share-safety, aggregation, intake, and path-sanitizer edge case.
  - Execution state: pending

- [ ] E-05 Execute whole-Set verification across the combined `a1128-edge` changes (`python -m pytest`, benchmark and intake contract suites, `mypy`, `mypy --platform win32`, and `mypy --platform darwin`).
  - Depends on: E-04
  - Expected outcome: All unit tests, benchmark/intake suites, and multi-platform `mypy` checks pass with exit code 0 across the combined Set `a1128-edge`.
  - Execution state: pending

## Project conventions discovered (Step 0)

- `src/pubrun/_bench/share_safety.py` is shared between local `pubrun bench` and the server-side GitHub Actions validator via `benchmarks/share_safety.py`; keep it standard-library-only and fail-closed.
- Per `CONTRIBUTING.md`, full repository verification runs `python -m pytest`, `python -m pytest .github/scripts/ benchmarks/test_share_safety.py benchmarks/test_pull_submissions.py benchmarks/test_benchmarks.py`, and `mypy`, `mypy --platform win32`, `mypy --platform darwin`.
- Tests exercise observable behavior and outputs; no code-pinning tests.

## Findings

| ID | Severity | Remediation Risk | Persona | Finding |
|---|---|---|---|---|
| EC-65 | High | Low (security) | Security / QA Engineer | `src/pubrun/_bench/share_safety.py` (`_HOME_PATH_RE`, `check_share_safe`): `json.dumps` defaults to `ensure_ascii=True`, letting non-ASCII home usernames (`/home/太郎/secret`) bypass `_HOME_PATH_RE`; non-list `machine.python.sys_path` and list-nested `machine.filesystem` entries are skipped silently. |
| EC-66 | High | Low (security) | Security / QA Engineer | `scripts/sanitize_paths.py` (`_staged_files`, `_unstaged_files`, `_tracked_files`): relies on default `core.quotePath=true` (skipping non-ASCII filenames like `café.txt` with exit 0) and ignores non-zero `git` exit codes (failing open on `--check` and disabling the unstaged safety check on `--fix`). |
| EC-67 | High | Low (functionality) | QA / Security Engineer | `scripts/sanitize_paths.py` (`main`, `build_rules`, `scan_text`, `load_config`): `--fix` reads with `errors="replace"` and permanently corrupts Latin-1/CP1252 files, overwrites symlink targets, crashes when `getpass.getuser()` fails in UID-less containers or when replacement strings contain backslashes, and turns string `rules.enabled` into single-character names (failing open). |
| EC-68 | Medium | Low (security) | Security Engineer | `src/pubrun/_bench/harness.py` (`redact_result`): adds only `os.path.expanduser("~")` and not `os.path.realpath(home)`, missing symlinked HPC home mount paths (e.g. `/n/home05/alice`). |
| EC-69 | Medium | Low (functionality) | QA Engineer | `benchmarks/aggregate.py` (`_load`, `_scenarios_view`, `_num`, `write_csv`, `write_markdown`): `NaN`/`Infinity` crashes schema/5 aggregation and poisons schema/4 output; `write_csv` leaves a stale `summary.csv` on empty `rows`; `write_markdown` prints literal `"None"` for missing `median_ms`/`p95_ms`. |
| EC-70 | Medium | Low (functionality) | QA Engineer | `benchmarks/pull_submissions.py` (`_run_gh`, `_retag`, `store_accepted`): `_run_gh` omits `encoding="utf-8", errors="replace"` (crashing on emoji/non-ASCII under `LC_ALL=C`/CP1252), `_retag` silently swallows `PullError`, and `store_accepted` crashes on non-dict `.meta.json` and writes non-atomically. |

## Proposed changes (ordered, validatable)

1. **`src/pubrun/_bench/share_safety.py` & `src/pubrun/_bench/harness.py`:** Serialize with `ensure_ascii=False` and expand `_HOME_PATH_RE` to match non-separator/non-quote username characters after `/home/` and `/Users/`. Reject non-list non-`None` `machine.python.sys_path`. Recurse through `list` values in `_check_fs`. In `harness.redact_result`, add `os.path.realpath(home)` (and POSIX-slash variant on Windows) to `needles`.
2. **`benchmarks/aggregate.py` & `benchmarks/pull_submissions.py`:** Reject non-standard JSON constants via `parse_constant` in `_load` and enforce `math.isfinite` in `_scenarios_view` and `_num`. Write a header-only CSV with canonical column names in `write_csv` when `rows` is empty, and render `None` as `"-"` in `write_markdown`. Pass `encoding="utf-8", errors="replace"` in `_run_gh`, record `_retag` failures in `report["errors"]` and stderr, validate loaded `.meta.json` and `sources` shapes in `store_accepted`, and write files atomically via temp file + `os.replace`.
3. **`scripts/sanitize_paths.py`:** Use `-z` on `git diff --cached --name-only`, `git diff --name-only`, and `git ls-files`, verify `returncode == 0` (exiting non-zero with an error message on git failure), and split binary output on `b"\x00"` decoded as UTF-8. Decode working-tree files strictly as UTF-8 (skipping non-UTF-8 files as `_read_staged` does) and skip `is_symlink()`. Guard `getpass.getuser()` against `(KeyError, OSError)`. Avoid `m.expand` for literal blacklist/custom replacements without group syntax (or catch/escape backslashes safely). Validate `isinstance(raw_enabled, list)` in `load_config`.
4. **`benchmarks/test_share_safety.py`, `benchmarks/test_pull_submissions.py`, `tests/test_sanitize_paths.py`:** Add targeted regression tests for all fixes above.
5. **Whole-Set verification:** Run `python -m pytest`, `python -m pytest .github/scripts/ benchmarks/test_share_safety.py benchmarks/test_pull_submissions.py benchmarks/test_benchmarks.py`, `mypy`, `mypy --platform win32`, and `mypy --platform darwin`.

## Deferred / out of scope (with reason)

None.

## Scope check

- Over-scope: none.
- Under-scope: none for this subsystem or whole-Set verification.

## Required tests / validation

Run `python -m pytest`, `python -m pytest .github/scripts/ benchmarks/test_share_safety.py benchmarks/test_pull_submissions.py benchmarks/test_benchmarks.py`, `mypy`, `mypy --platform win32`, and `mypy --platform darwin`.

## Spec / documentation sync

N/A: changes reinforce documented share-safety, benchmark intake, and path-sanitizer contracts in `CONTRIBUTING.md`.

## Open questions

None.

## Validation and cross-check (verify before reporting done)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands `pass`.

- [ ] V-01 validates E-01
  - Required evidence: Pasted `git diff src/pubrun/_bench/share_safety.py src/pubrun/_bench/harness.py` and pasted `pytest` output confirming `/home/太郎/secret`, string `sys_path`, list-nested `filesystem`, and symlinked `HOME` realpath are caught/scrubbed.
  - Observed evidence:
  - Result: pending

- [ ] V-02 validates E-02
  - Required evidence: Pasted `git diff benchmarks/aggregate.py benchmarks/pull_submissions.py` and pasted `pytest` output confirming `NaN`/`Infinity` rejection, header-only empty CSV, `"-"` Markdown cells, UTF-8 `_run_gh`, surfaced `_retag` failures, and atomic `store_accepted` with malformed sidecar guards.
  - Observed evidence:
  - Result: pending

- [ ] V-03 validates E-03
  - Required evidence: Pasted `git diff scripts/sanitize_paths.py` and pasted `pytest` output confirming `café.txt` detection under `core.quotePath=true`, fail-closed non-zero `git` exit, untouched Latin-1 files and symlinks under `--fix`, UID-less container safety, backslash replacements, and string `rules.enabled` validation.
  - Observed evidence:
  - Result: pending

- [ ] V-04 validates E-04
  - Required evidence: Pasted `python -m pytest benchmarks/test_share_safety.py benchmarks/test_pull_submissions.py tests/test_sanitize_paths.py` output showing exit code 0 with all new regression tests passing.
  - Observed evidence:
  - Result: pending

- [ ] V-05 validates E-05
  - Required evidence: Pasted runner outputs for `python -m pytest`, `python -m pytest .github/scripts/ benchmarks/test_share_safety.py benchmarks/test_pull_submissions.py benchmarks/test_benchmarks.py`, `mypy`, `mypy --platform win32`, and `mypy --platform darwin`, all exiting with code 0.
  - Observed evidence:
  - Result: pending

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

Human approval (`- Status: approved`) and resolution of all blocking open questions are required before executing this plan. Scope fence: edits are declared by `- Scope-Paths:`; any out-of-scope edit or unmodified declared path must be justified at finalize time (`--scope-reason` / `--scope-ack`). You MUST paste the actual runner output for every `V-*` item (never claim un-run success), commit only changed paths through `aw commit <plan> -- <paths>`, and never push without explicit human instruction. Lifecycle transition: once every `E-*` is `performed` and every `V-*` is `pass`, finalize via `aw ipd finalize` (owned by the runner when run by a runner, or by the executor when run standalone; never hand-roll `git mv` to `executed/`).
