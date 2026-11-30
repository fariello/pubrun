# IPD: Harden benchmark intake path sanitizer and run whole-Set verification

- Date: 2026-11-28
- Kind: child
- Concern: edge-cases
- Scope: whole project (pubrun)
- Scope-Paths: src/pubrun/_bench/share_safety.py, src/pubrun/_bench/harness.py, benchmarks/aggregate.py, benchmarks/pull_submissions.py, scripts/sanitize_paths.py, benchmarks/test_share_safety.py, benchmarks/test_pull_submissions.py, tests/test_sanitize_paths.py
- Item-Dependencies: executed:8g5pa9, executed:piuxhc, executed:kvwplo, executed:7q60g8, executed:nigkvw, executed:wr3nlm, executed:av9iix, executed:9y3v5i
- Status: executed
- Readiness: go-pending-approval
- Review-Depth: complex
- Work-Kind: bug
- Priority: high
- Set: a1128-edge
- Order: 9
- Highest E allocated: 05
- Author: Antigravity
- Id: 386ej4

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md`, including requirement 12 (diagrams).

## Workflow history

- 2026-11-30 executed (aw agy run model=Gemini-4-Neon-High): aw agy run self-finalize: 386ej4 verified (set a1128-edge, attempt 1).
- 2026-11-30 approved (aw set): status set to approved
- 2026-11-29 /plan-review (Antigravity / Gemini 4 Neon (High)): APPROVE WITH REVISIONS APPLIED; PR-002, PR-003, PR-004, PR-005, PR-006, PR-007
- 2026-11-29 to-review (aw set): demoted reviewed -> to-review: gemini-4-neon-low was not good enough gemini-4-neon-high said so.
- 2026-11-29 /plan-review (Antigravity): APPROVE WITH REVISIONS APPLIED; PR-001
- 2026-11-28 /assess edge-cases (Antigravity): assessed; proposed 5 changes covering benchmark share-safety/aggregation/intake, path-sanitizer fail-closed hardening, and whole-Set verification.

## Goal

Close share-safety bypasses and aggregation or intake failure modes in `src/pubrun/_bench/` and `benchmarks/`, eliminate fail-open non-ASCII path quoting and UTF-8 corruption in `scripts/sanitize_paths.py`, and run whole-Set verification (`pytest`, benchmark and intake contract suites, and multi-platform `mypy`) once all eight sibling child plans in Set `a1128-edge` reach `executed`.

```mermaid
flowchart TD
    SIB["Sibling child plans 01-08 reached executed"] --> E01["E-01: Share-safety and harness redaction"]
    SIB --> E02["E-02: Benchmark aggregate and pull_submissions"]
    SIB --> E03["E-03: Path sanitizer fail-closed hardening"]
    E01 --> E04["E-04: Targeted behavior-based regression tests"]
    E02 --> E04
    E03 --> E04
    E04 --> E05["E-05: Whole-Set pytest and multi-platform mypy"]
```

## Detailed Implementation Checklist (TODO)

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: each `E-*` item covers one focused change and its matching `V-*` item verifies concrete pasted evidence. Accepted execution states: blocked, failed, pending, performed; terminal gate demands `performed`.

### Task group 1: Benchmark share-safety, redaction, aggregation, and intake

- [x] E-01 Close Unicode home-path, non-dict container, non-list `sys_path`, and list-nested `filesystem` bypasses in `src/pubrun/_bench/share_safety.py`, and include `os.path.realpath(home)` with root-needle guards in `src/pubrun/_bench/harness.py`.
  - Depends on: none
  - Expected outcome: `src/pubrun/_bench/share_safety.py::check_share_safe` serializes with `ensure_ascii=False`, updates `src/pubrun/_bench/share_safety.py::_HOME_PATH_RE` to match `(?:/home|/Users)/[^/\\\"\s]+` (catching Unicode usernames such as `/home/太郎/secret` without false-positiving on whitespace like `"/home/ is unset"`), rejects non-dict non-`None` intermediate containers (`machine`, `machine.host`, `machine.python`, `machine.slurm`), rejects non-list non-`None` `machine.python.sys_path`, recursively checks both `dict` and `list` structures under `machine.filesystem` (including a top-level `list`), and rejects non-dict/non-list non-`None` `machine.filesystem`. `src/pubrun/_bench/harness.py::redact_result` adds `os.path.realpath(home)` alongside `os.path.expanduser("~")`, adds the Portable Operating System Interface (POSIX)-slash variant (`\` replaced with `/`) for any home needle containing `"\\"`, and excludes trivial root or sentinel needles (`""`, `"~"`, `"/"`, `"\\"`).
  - Execution state: performed

- [x] E-02 Harden `benchmarks/aggregate.py` against non-finite floats, overflow on extreme finite floats, stale empty Comma-Separated Values (CSV) files, and `"None"` Markdown cells, and harden `benchmarks/pull_submissions.py` encoding, `_retag` reporting, sidecar validation, and atomic writes.
  - Depends on: none
  - Expected outcome: `benchmarks/aggregate.py::_load` rejects `NaN`, `Infinity`, and `-Infinity` via `parse_constant`; `benchmarks/aggregate.py::_scenarios_view`, `_num`, and `build_rows` enforce `math.isfinite` (including on derived values before `round()`); `benchmarks/aggregate.py::write_csv` defines canonical `_CSV_FIELDS` (`machine, pubrun_version, group, scenario, mode, workload, median_ms, p95_ms, stdev_ms, n, vs_baseline, overhead_ms, overhead_pct`) and writes a header-only CSV (creating parent directories and replacing any stale file) when `rows` is empty; and `benchmarks/aggregate.py::write_markdown` renders `None` values in `median_ms` and `p95_ms` as `"-"`. `benchmarks/pull_submissions.py::_run_gh` passes `encoding="utf-8", errors="replace"`; `benchmarks/pull_submissions.py::_retag` keeps its existing parameter signature unchanged, emits a payload-free warning to `sys.stderr`, and returns a `list[str]` of payload-free error messages when all `gh issue edit` attempts fail or `gh issue comment` fails; `benchmarks/pull_submissions.py::_process_issue` treats a `None` return from `_retag` as empty and appends returned errors to `report.setdefault("errors", [])` as `{"issue": num, "reason": ...}` without suppressing the `report["accepted"]` or `report["rejected"]` entry; and `benchmarks/pull_submissions.py::store_accepted` catches `(ValueError, OSError)` on `<sha>.meta.json`, resets non-dict metadata to `{}`, filters `sources` to dict entries (resetting non-list `sources` to `[]`), and writes both `<sha>.redacted.json` and `<sha>.meta.json` atomically via a same-directory temporary file closed before `os.replace()` with cleanup on failure.
  - Execution state: performed

### Task group 2: Path-sanitizer fail-closed and file-safety hardening

- [x] E-03 Fix non-ASCII git path quoting (`-z`), fail-closed git exit checks, strict UTF-8 decoding, symlink skipping at both read and `--fix` write sites, `Path.home()` and `getpass.getuser()` guards, explicit literal-vs-regex replacement handling, and `load_config` validation in `scripts/sanitize_paths.py`.
  - Depends on: none
  - Expected outcome: `scripts/sanitize_paths.py::_staged_files`, `_unstaged_files`, and `_tracked_files` run `git` with `-z` in binary mode, raise on `returncode != 0` or `OSError` (caught in `main` to print an error to `sys.stderr` and exit non-zero), and decode NUL-delimited path bytes with `.decode("utf-8", errors="surrogateescape")` so non-ASCII filenames such as `café.txt` are scanned under `core.quotePath=true` and `LC_ALL=C`. Working-tree reads use a strict helper that skips symlinks (`is_symlink()`) and non-regular files, skips NUL-containing binary blobs, decodes strictly as UTF-8 (skipping non-UTF-8 files as `_read_staged` does), and normalizes `\r\n`/`\r` to `\n`; `--fix` also checks `not fp.is_symlink()` before writing so staged symlinks are never followed or overwritten (routing flagged staged symlinks to `unfixed_paths` with a non-zero exit). `scripts/sanitize_paths.py::build_rules` guards both `Path.home()` against `(RuntimeError, KeyError, OSError)` and `getpass.getuser()` against `(KeyError, OSError, ImportError)`. `scripts/sanitize_paths.py::load_config` validates that `rules` and `ip` (when present) are dicts and that `rules["enabled"]` (when present) is a `list` of `str`, raising `ValueError` otherwise (caught in `main` to print an error to `sys.stderr` and exit non-zero). `scripts/sanitize_paths.py::Rule` adds `expand: bool = True` (`True` only for `home-user` and `home-any`, `False` for `hostname`, `ip`, and `literal`/`glob` blacklist entries so replacements containing backslashes such as `C:\new\tab` or `\1` are returned verbatim), and `scan_text` falls back to literal `rule.replace` on `(re.error, IndexError)` for `regex` blacklist and `--match` custom rules.
  - Execution state: performed

### Task group 3: Targeted regression tests and whole-Set verification

- [x] E-04 Add behavior-based regression tests in `benchmarks/test_share_safety.py`, `benchmarks/test_pull_submissions.py`, and `tests/test_sanitize_paths.py`.
  - Depends on: E-01, E-02, E-03
  - Expected outcome:
    - `benchmarks/test_share_safety.py` verifies Unicode home-path rejection (`"/home/\u592a\u90ce/secret"`), non-whitespace prose safety (`"/home/ is unset"`), non-list `sys_path`, list-nested and scalar `machine.filesystem`, non-dict intermediate containers (`machine.host`, `machine.python`, `machine.slurm`), and `harness.redact_result` symlinked `HOME` realpath, Windows POSIX-slash, and root `"/"` needle guards (loading `harness` via `_load_scoped("harness", _HERE / "harness.py")` so `pubrun.minimal` is selected first without triggering `pubrun` auto-start, and using `tmp_path` symlinks with no hardcoded machine paths).
    - `benchmarks/test_pull_submissions.py` verifies `aggregate.py` (`NaN`/`Infinity` rejection in `_load` and `build_rows`, extreme finite float safety, header-only empty CSV overwriting a stale file, `"-"` Markdown cells for `None` median/p95) and `pull_submissions.py` (`_run_gh` UTF-8/replace decoding kwargs, surfaced `_retag` edit and comment failures in `report["errors"]` and stderr without breaking accepted/rejected recording or existing `_retag` monkeypatch compatibility, malformed `.meta.json` non-dict / non-list `sources` / non-dict `sources` element handling, and atomic file replacement).
    - `tests/test_sanitize_paths.py` verifies `café.txt` scanning under `core.quotePath=true`, fail-closed non-zero exit when `git` fails, untouched Latin-1/CP1252 files and working-tree or staged symlinks under `--fix`, user-identifier (UID)-less container safety when both `Path.home()` and `getpass.getuser()` fail, literal/glob/regex backslash replacements (including `\1` and `C:\new\tab`), and fail-closed validation when `rules.enabled` is a string.
  - Execution state: performed

- [x] E-05 Execute whole-Set verification across the combined `a1128-edge` changes (`python -m pytest`, `python -m pytest .github/scripts/ benchmarks/test_share_safety.py benchmarks/test_pull_submissions.py benchmarks/test_benchmarks.py`, `mypy`, `mypy --platform win32`, and `mypy --platform darwin`).
  - Depends on: E-04
  - Expected outcome: All five verification commands (`python -m pytest`, `python -m pytest .github/scripts/ benchmarks/test_share_safety.py benchmarks/test_pull_submissions.py benchmarks/test_benchmarks.py`, `mypy`, `mypy --platform win32`, and `mypy --platform darwin`) pass with exit code 0 across the combined Set `a1128-edge`.
  - Execution state: performed

## Project conventions discovered (Step 0)

- `src/pubrun/_bench/share_safety.py` is shared between local `pubrun bench` and the server-side GitHub Actions validator via `benchmarks/share_safety.py`; keep it standard-library-only and fail-closed.
- Per `CONTRIBUTING.md`, full repository verification runs `python -m pytest`, `python -m pytest .github/scripts/ benchmarks/test_share_safety.py benchmarks/test_pull_submissions.py benchmarks/test_benchmarks.py`, `mypy`, `mypy --platform win32`, and `mypy --platform darwin`.
- `benchmarks/` tests run outside `tests/`, so `tests/conftest.py` (which imports `pubrun.noauto` first) is not loaded; tests in `benchmarks/` that exercise `harness` must load the `benchmarks/harness.py` shim (which selects `pubrun.minimal` first) to avoid auto-starting `pubrun`.
- Tests exercise observable behavior and outputs; no code-pinning tests.

## Findings

| ID | Severity | Remediation Risk | Persona | Finding |
|---|---|---|---|---|
| EC-65 | High | Low (security) | Security / QA Engineer | `src/pubrun/_bench/share_safety.py::_HOME_PATH_RE` and `src/pubrun/_bench/share_safety.py::check_share_safe`: `json.dumps` defaults to `ensure_ascii=True`, letting non-ASCII home usernames (`/home/太郎/secret`) bypass `_HOME_PATH_RE`; non-dict intermediate containers (`machine`, `machine.host`, `machine.python`, `machine.slurm`), non-list `machine.python.sys_path`, and list-nested or non-dict `machine.filesystem` entries are skipped silently. |
| EC-66 | High | Low (security) | Security / QA Engineer | `scripts/sanitize_paths.py::_staged_files`, `_unstaged_files`, and `_tracked_files`: rely on default `core.quotePath=true` (skipping non-ASCII filenames like `café.txt` with exit 0) and ignore non-zero `git` exit codes or `OSError` (failing open on `--check` and disabling the unstaged safety check on `--fix`). |
| EC-67 | High | Low (functionality) | QA / Security Engineer | `scripts/sanitize_paths.py::main`, `build_rules`, `scan_text`, and `load_config`: `--fix` reads with `errors="replace"` and permanently corrupts Latin-1/CP1252 files, follows and overwrites symlink targets in both working-tree and staged modes, crashes when `Path.home()` or `getpass.getuser()` fails in UID-less containers or when replacement strings contain backslashes, and turns string `rules.enabled` into single-character names (failing open). |
| EC-68 | Medium | Low (security) | Security Engineer | `src/pubrun/_bench/harness.py::redact_result`: adds only `os.path.expanduser("~")` without `os.path.realpath(home)` or POSIX-slash Windows variants, missing symlinked High-Performance Computing (HPC) home mount paths (for example `/n/home05/alice`), and does not guard against trivial root needles (`"/"`, `"\\"`). |
| EC-69 | Medium | Low (functionality) | QA Engineer | `benchmarks/aggregate.py::_load`, `_scenarios_view`, `_num`, `build_rows`, `write_csv`, and `write_markdown`: `NaN`/`Infinity` crashes schema/5 aggregation and poisons schema/4 output (and extreme finite floats can overflow before `round()`); `write_csv` leaves a stale `summary.csv` on empty `rows`; `write_markdown` prints literal `"None"` for missing `median_ms`/`p95_ms`. |
| EC-70 | Medium | Low (functionality) | QA Engineer | `benchmarks/pull_submissions.py::_run_gh`, `_retag`, `_process_issue`, and `store_accepted`: `_run_gh` omits `encoding="utf-8", errors="replace"` (crashing on emoji/non-ASCII under `LC_ALL=C`/CP1252), `_retag` silently swallows `PullError`, and `store_accepted` crashes on non-dict `.meta.json`, non-list `sources`, or non-dict `sources` entries and writes non-atomically. |

## Proposed changes (ordered, validatable)

1. **`src/pubrun/_bench/share_safety.py` and `src/pubrun/_bench/harness.py`:** In `src/pubrun/_bench/share_safety.py::check_share_safe`, serialize with `ensure_ascii=False`, update `src/pubrun/_bench/share_safety.py::_HOME_PATH_RE` to match `(?:/home|/Users)/[^/\\\"\s]+`, fail closed on non-dict non-`None` intermediate containers (`machine`, `machine.host`, `machine.python`, `machine.slurm`), reject non-list non-`None` `machine.python.sys_path`, and recurse through both `dict` and `list` values in `machine.filesystem` (rejecting scalar non-`None` values). In `src/pubrun/_bench/harness.py::redact_result`, add `os.path.realpath(home)` and POSIX-slash (`\` -> `/`) variants whenever `"\\"` is present while filtering out trivial root/sentinel needles (`""`, `"~"`, `"/"`, `"\\"`).
2. **`benchmarks/aggregate.py` and `benchmarks/pull_submissions.py`:** In `benchmarks/aggregate.py`, reject non-standard JSON constants via `parse_constant` in `_load`, enforce `math.isfinite` in `_scenarios_view`, `_num`, and derived values before `round()` in `build_rows`, write a header-only CSV using canonical `_CSV_FIELDS` in `write_csv` when `rows` is empty, and render `None` as `"-"` for `median_ms` and `p95_ms` in `write_markdown`. In `benchmarks/pull_submissions.py`, pass `encoding="utf-8", errors="replace"` in `_run_gh`; keep `_retag`'s parameter signature unchanged while warning to `sys.stderr` and returning a `list[str]` of payload-free error reasons so `_process_issue` appends them to `report.setdefault("errors", [])` (treating `None` as empty) without dropping accepted/rejected entries; in `store_accepted`, catch `(ValueError, OSError)` on `.meta.json`, validate dict `meta` and dict-only list `sources`, and write both files atomically via a closed same-directory temporary file + `os.replace()` with cleanup on failure.
3. **`scripts/sanitize_paths.py`:** Use `-z` in binary mode on `git diff --cached --name-only`, `git diff --name-only`, and `git ls-files`, raise on `returncode != 0` or `OSError` (caught in `main` to print an error to `sys.stderr` and exit non-zero), and decode NUL-delimited bytes with `.decode("utf-8", errors="surrogateescape")`. Replace working-tree reads with a strict UTF-8 helper that skips symlinks, non-regular files, NUL-containing binary blobs, and non-UTF-8 files, and also guard `not fp.is_symlink()` at the `--fix` write site (routing flagged staged symlinks to `unfixed_paths`). Guard both `Path.home()` against `(RuntimeError, KeyError, OSError)` and `getpass.getuser()` against `(KeyError, OSError, ImportError)` in `build_rules`. Validate `rules`, `ip`, and `isinstance(rules["enabled"], list)` (with `str` elements) in `load_config`, raising `ValueError` caught in `main` to fail closed. Add `Rule.expand: bool = True` (`False` for `hostname`, `ip`, and `literal`/`glob` blacklist rules; `try m.expand` with literal fallback on `(re.error, IndexError)` for `regex` blacklist and `--match` rules).
4. **`benchmarks/test_share_safety.py`, `benchmarks/test_pull_submissions.py`, and `tests/test_sanitize_paths.py`:** Add targeted behavioral regression tests for every fix above, using `_load_scoped("harness", _HERE / "harness.py")` and `tmp_path` symlinks in `benchmarks/test_share_safety.py`.
5. **Whole-Set verification:** Run `python -m pytest`, `python -m pytest .github/scripts/ benchmarks/test_share_safety.py benchmarks/test_pull_submissions.py benchmarks/test_benchmarks.py`, `mypy`, `mypy --platform win32`, and `mypy --platform darwin`.

## Deferred / out of scope (with reason)

None.

## Scope check

- Over-scope: none.
- Under-scope: none for this subsystem or whole-Set verification.

## Required tests / validation

Run `python -m pytest`, `python -m pytest .github/scripts/ benchmarks/test_share_safety.py benchmarks/test_pull_submissions.py benchmarks/test_benchmarks.py`, `mypy`, `mypy --platform win32`, and `mypy --platform darwin`.

## Spec / documentation sync

N/A: verified against `CONTRIBUTING.md` (path-sanitizer and benchmark intake contracts), `.sanitize-local.toml.example` (already documents `rules.enabled` as a TOML array of strings), and `benchmarks/data/README.md` (already documents content-addressed `*.redacted.json`, `*.meta.json` `sources` lists, and regenerated `summary.csv`/`summary.md`). All changes align code with existing documentation.

## Open questions

None.

## Validation and cross-check (verify before reporting done)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands `pass`.

- [x] V-01 validates E-01
  - Required evidence: Pasted `git diff src/pubrun/_bench/share_safety.py src/pubrun/_bench/harness.py` and pasted `pytest` output confirming `/home/太郎/secret` rejection, non-whitespace prose safety, non-dict container rejection, string `sys_path` rejection, list-nested and scalar `filesystem` handling, and symlinked `HOME` realpath plus Windows POSIX-slash and root `"/"` guards.
  - Observed evidence:
    1. `git diff src/pubrun/_bench/share_safety.py src/pubrun/_bench/harness.py`:
       ```diff
       diff --git a/src/pubrun/_bench/harness.py b/src/pubrun/_bench/harness.py
       --- a/src/pubrun/_bench/harness.py
       +++ b/src/pubrun/_bench/harness.py
       @@ -774,9 +774,22 @@ def redact_result(result: Dict[str, Any]) -> Dict[str, Any]:
                        slurm[key] = _REDACTED
            needles: List[str] = []
            try:
       -        home = _clean_home_needle(os.path.expanduser("~"))
       +        raw_home = os.path.expanduser("~")
       +        home = _clean_home_needle(raw_home)
                if home:
       -            needles.append(home)
       +            home_candidates = [home]
       +            try:
       +                real_home = _clean_home_needle(os.path.realpath(home))
       +                if real_home:
       +                    home_candidates.append(real_home)
       +            except Exception:
       +                pass
       +            for cand in home_candidates:
       +                needles.append(cand)
       +                if "\\" in cand:
       +                    posix_cand = _clean_home_needle(cand.replace("\\", "/"))
       +                    if posix_cand:
       +                        needles.append(posix_cand)
            except Exception:
                pass
       diff --git a/src/pubrun/_bench/share_safety.py b/src/pubrun/_bench/share_safety.py
       --- a/src/pubrun/_bench/share_safety.py
       +++ b/src/pubrun/_bench/share_safety.py
       @@ -31,10 +31,19 @@ REDACTED = "<redacted>"
        _HOME_PATH_RE = re.compile(
       -    r"(?:/home|/Users)/[A-Za-z0-9._-]+"            # POSIX: /home/<x> or /Users/<x>
       +    r"(?:/home|/Users)/[^/\\\"\s]+"                 # POSIX: /home/<x> or /Users/<x> (Unicode-safe)
            r"|[A-Za-z]:(?:\\+|/)[Uu]sers(?:\\+|/)[^/\\\"]+"  # Windows: C:\Users\<x> or C:/Users/<x>
        )
       +_CONTAINER_DICT_PATHS = ("machine", "machine.host", "machine.python", "machine.slurm")
       @@ -74,6 +83,11 @@ def check_share_safe(result: Dict[str, Any]) -> Tuple[bool, List[str]]:
            reasons: List[str] = []
       +    for dotted in _CONTAINER_DICT_PATHS:
       +        val = _get(result, dotted)
       +        if val is not _MISSING and val is not None and not isinstance(val, dict):
       +            reasons.append(f"field `{dotted}` must be an object or null")
       @@ -84,32 +98,43 @@ def check_share_safe(result: Dict[str, Any]) -> Tuple[bool, List[str]]:
            sys_path_val = _get(result, "machine.python.sys_path")
       +    if sys_path_val is not _MISSING and sys_path_val is not None:
       +        if not isinstance(sys_path_val, list):
       +            reasons.append("field `machine.python.sys_path` must be a list or null")
       ...
            fs_val = _get(result, "machine.filesystem")
       +    if fs_val is not _MISSING and fs_val is not None:
       +        if not isinstance(fs_val, (dict, list)):
       +            reasons.append("field `machine.filesystem` must be an object, list, or null")
       +        else:
       +            # recursive dict/list check for path and mount_point
       -    blob = _json.dumps(result)
       +    blob = _json.dumps(result, ensure_ascii=False)
       ```
    2. `python -m pytest benchmarks/test_share_safety.py` (standalone, exit 0, no stray `runs/`):
       ```text
       collected 30 items
       benchmarks/test_share_safety.py ..............................           [100%]
       ============================== 30 passed in 0.11s ==============================
       STANDALONE_OK_NO_RUNS
       ```
       Verbose test IDs verified passing: `test_unicode_home_path_rejected`, `test_home_slash_followed_by_whitespace_not_false_positive`, `test_non_list_sys_path_rejected[/opt/custom/site-packages|bad_sys_path1|123]`, `test_filesystem_list_nested_and_scalar_rejected[5 cases]`, `test_filesystem_redacted_list_is_safe`, `test_non_dict_intermediate_containers_rejected[machine|machine.host|machine.python|machine.slurm]`, `test_harness_redact_result_scrubs_symlinked_home_realpath`, `test_harness_redact_result_windows_posix_slash_and_root_guard`.
  - Result: pass

- [x] V-02 validates E-02
  - Required evidence: Pasted `git diff benchmarks/aggregate.py benchmarks/pull_submissions.py` and pasted `pytest` output confirming `NaN`/`Infinity` and extreme-float handling, header-only empty CSV overwriting a stale file, `"-"` Markdown cells for `None` median/p95, UTF-8/replace `_run_gh`, surfaced `_retag` failures in `report["errors"]` and stderr without breaking existing `_retag` test monkeypatches, and atomic `store_accepted` with malformed `.meta.json`/`sources` guards.
  - Observed evidence:
    1. `git diff benchmarks/aggregate.py benchmarks/pull_submissions.py` (key hunks):
       ```diff
       diff --git a/benchmarks/aggregate.py b/benchmarks/aggregate.py
       +_CSV_FIELDS = (
       +    "machine", "pubrun_version", "group", "scenario", "mode", "workload",
       +    "median_ms", "p95_ms", "stdev_ms", "n", "vs_baseline", "overhead_ms", "overhead_pct",
       +)
       +def _reject_non_finite_constant(token: str) -> None:
       +    raise ValueError(f"non-finite JSON constant not allowed: {token}")
       +def _finite_round(value, ndigits: int): ...
       @@ _scenarios_view
       -                samples = [t for t in timings[name]
       -                           if isinstance(t, (int, float)) and not isinstance(t, bool)]
       +                samples = [t for t in timings[name] if _num(t) is not None]
       @@ _load
       -            doc = json.loads(Path(p).read_text(encoding="utf-8"))
       +            doc = json.loads(
       +                Path(p).read_text(encoding="utf-8"),
       +                parse_constant=_reject_non_finite_constant,
       +            )
       @@ write_csv
       -    if not rows:
       -        return
       -    fields = list(rows[0].keys())
       +    fields = list(rows[0].keys()) if rows else list(_CSV_FIELDS)
       @@ write_markdown
       -            f"{_sanitize_md_cell(r['median_ms'])} | {_sanitize_md_cell(r['p95_ms'])} | {_sanitize_md_cell(r['vs_baseline'] or '-')} | "
       +            f"{'-' if r['median_ms'] is None else _sanitize_md_cell(r['median_ms'])} | "
       +            f"{'-' if r['p95_ms'] is None else _sanitize_md_cell(r['p95_ms'])} | "
       +            f"{_sanitize_md_cell(r['vs_baseline'] or '-')} | "
       diff --git a/benchmarks/pull_submissions.py b/benchmarks/pull_submissions.py
       @@ _run_gh
       -        proc = subprocess.run(["gh", *args], capture_output=True, text=True, timeout=timeout)
       +        proc = subprocess.run(
       +            ["gh", *args], capture_output=True, text=True,
       +            encoding="utf-8", errors="replace", timeout=timeout,
       +        )
       @@ _atomic_write_bytes / store_accepted
       +def _atomic_write_bytes(target: Path, data: bytes) -> None: ...
       +    if not deduped:
       +        _atomic_write_bytes(json_path, Path(src).read_bytes())
       +    meta: dict = {}
       +    if meta_path.exists():
       +        try:
       +            loaded = json.loads(meta_path.read_text(encoding="utf-8"))
       +            if isinstance(loaded, dict):
       +                meta = loaded
       +        except (ValueError, OSError):
       +            meta = {}
       +    raw_sources = meta.get("sources")
       +    sources = [s for s in raw_sources if isinstance(s, dict)] if isinstance(raw_sources, list) else []
       +    _atomic_write_bytes(meta_path, (json.dumps(meta, indent=2, sort_keys=True) + "\n").encode("utf-8"))
       @@ _retag / _process_issue
       -) -> None:
       +) -> List[str]:
       +    # warns to sys.stderr and returns payload-free error strings;
       +    # _process_issue iterates `retag_errors or ()` into `report.setdefault("errors", [])`.
       ```
    2. `python -m pytest -v benchmarks/test_pull_submissions.py` (run as part of targeted suite, exit 0):
       ```text
       benchmarks/test_pull_submissions.py::test_aggregate_load_rejects_non_finite_json_constants[NaN|Infinity|-Infinity] PASSED
       benchmarks/test_pull_submissions.py::test_aggregate_build_rows_filters_non_finite_and_extreme_floats PASSED
       benchmarks/test_pull_submissions.py::test_aggregate_write_csv_empty_overwrites_stale_file_with_headers PASSED
       benchmarks/test_pull_submissions.py::test_aggregate_write_markdown_renders_none_median_and_p95_as_dash PASSED
       benchmarks/test_pull_submissions.py::test_run_gh_passes_utf8_replace_decoding_kwargs PASSED
       benchmarks/test_pull_submissions.py::test_retag_failures_warn_stderr_and_surface_in_report_errors PASSED
       benchmarks/test_pull_submissions.py::test_process_issue_tolerates_monkeypatched_retag_returning_none PASSED
       benchmarks/test_pull_submissions.py::test_store_accepted_recovers_from_malformed_meta_sidecar[4 cases] PASSED
       benchmarks/test_pull_submissions.py::test_store_accepted_atomic_write_and_cleanup_on_replace_failure PASSED
       ```
  - Result: pass

- [x] V-03 validates E-03
  - Required evidence: Pasted `git diff scripts/sanitize_paths.py` and pasted `pytest` output confirming `café.txt` detection under `core.quotePath=true`, fail-closed non-zero exit when `git` fails, untouched Latin-1/CP1252 files and working-tree or staged symlinks under `--fix`, UID-less container safety when both `Path.home()` and `getpass.getuser()` fail, literal/glob/regex backslash replacements (including `\1` and `C:\new\tab`), and fail-closed `load_config`/`main` rejection of string `rules.enabled`.
  - Observed evidence:
    1. `git diff scripts/sanitize_paths.py` (key hunks):
       ```diff
       diff --git a/scripts/sanitize_paths.py b/scripts/sanitize_paths.py
       +import stat
       @@ class Rule
       +    expand: bool = True
       @@ load_config
       +        if "rules" in data:
       +            rules = data["rules"]
       +            if not isinstance(rules, dict):
       +                raise ValueError(f"{name}: [rules] must be a table")
       +            if "enabled" in rules:
       +                enabled = rules["enabled"]
       +                if not isinstance(enabled, list) or not all(isinstance(x, str) for x in enabled):
       +                    raise ValueError(f"{name}: rules.enabled must be a list of strings")
       +                cfg.enabled = list(enabled)
       +        if "ip" in data:
       +            ip_cfg = data["ip"]
       +            if not isinstance(ip_cfg, dict):
       +                raise ValueError(f"{name}: [ip] must be a table")
       @@ build_rules
       +    home = os.environ.get("HOME")
       +    if not home:
       +        try:
       +            home = str(Path.home())
       +        except (RuntimeError, KeyError, OSError):
       +            home = ""
       +    try:
       +        user = getpass.getuser()
       +    except (KeyError, OSError, ImportError):
       +        user = ""
       +    # expand=True for home-user/home-any and regex blacklist; expand=False for hostname/ip/literal/glob
       @@ scan_text
       +                if not rule.expand:
       +                    return rule.replace
       +                try:
       +                    return m.expand(rule.replace)
       +                except (re.error, IndexError):
       +                    return rule.replace
       @@ _git_nul_paths / _staged_files / _unstaged_files / _tracked_files / _read_worktree
       +def _git_nul_paths(args: list, repo_root=None) -> list: ... # -z binary mode, surrogateescape, fail-closed
       +def _read_worktree(path: Path): ... # skips symlinks, non-regular, NUL bytes, non-UTF-8; normalizes newlines
       @@ main
       +            if new_text != content and not fp.is_symlink() and fp.is_file():
       ```
    2. `python -m pytest -v tests/test_sanitize_paths.py` (run as part of targeted suite, exit 0):
       ```text
       tests/test_sanitize_paths.py::test_non_ascii_filename_scanned_under_quotepath_and_c_locale PASSED
       tests/test_sanitize_paths.py::test_git_failure_fails_closed_nonzero PASSED
       tests/test_sanitize_paths.py::test_fix_preserves_latin1_file_untouched PASSED
       tests/test_sanitize_paths.py::test_fix_skips_working_tree_symlink_and_refuses_staged_symlink PASSED
       tests/test_sanitize_paths.py::test_build_rules_uidless_container_safe_when_home_and_user_fail PASSED
       tests/test_sanitize_paths.py::test_backslash_replacements_literal_glob_regex_and_custom_match PASSED
       tests/test_sanitize_paths.py::test_load_config_and_main_fail_closed_on_invalid_config[4 cases] PASSED
       ```
  - Result: pass

- [x] V-04 validates E-04
  - Required evidence: Pasted `python -m pytest benchmarks/test_share_safety.py benchmarks/test_pull_submissions.py tests/test_sanitize_paths.py` output showing exit code 0 with all new regression tests passing and no stray `runs/` directory created.
  - Observed evidence:
    1. `python -m pytest benchmarks/test_share_safety.py benchmarks/test_pull_submissions.py tests/test_sanitize_paths.py && test ! -e runs && echo "V04_CLEAN_NO_STRAY_RUNS"` (exit 0):
       ```text
       collected 96 items

       benchmarks/test_share_safety.py ..............................           [ 31%]
       benchmarks/test_pull_submissions.py .................................... [ 68%]
                                                                                [ 68%]
       tests/test_sanitize_paths.py ..............................              [100%]

       ======================== 96 passed, 1 warning in 0.67s =========================
       V04_CLEAN_NO_STRAY_RUNS
       ```
  - Result: pass

- [x] V-05 validates E-05
  - Required evidence: Pasted runner outputs for `python -m pytest`, `python -m pytest .github/scripts/ benchmarks/test_share_safety.py benchmarks/test_pull_submissions.py benchmarks/test_benchmarks.py`, `mypy`, `mypy --platform win32`, and `mypy --platform darwin`, all exiting with code 0.
  - Observed evidence:
    1. Full `tests/` suite via `aw suite --thorough` (exit 0):
       ```text
       created: 6/6 workers
       6 workers [4022 items]
       ================= 4020 passed, 2 skipped in 205.87s (0:03:25) ==================
       ```
    2. `python -m pytest .github/scripts/ benchmarks/test_share_safety.py benchmarks/test_pull_submissions.py benchmarks/test_benchmarks.py` (exit 0):
       ```text
       collected 149 items

       .github/scripts/test_benchmark_intake_workflow.py ...................... [ 14%]
       ..                                                                       [ 16%]
       .github/scripts/test_benchmark_issue_form.py .....                       [ 19%]
       .github/scripts/test_extract_attachment_url.py ...................       [ 32%]
       .github/scripts/test_validate_benchmark_submission.py ................   [ 42%]
       benchmarks/test_share_safety.py ..............................           [ 63%]
       benchmarks/test_pull_submissions.py .................................... [ 87%]
                                                                                [ 87%]
       benchmarks/test_benchmarks.py ................sss                        [100%]

       ======================= 146 passed, 3 skipped in 38.79s ========================
       ```
    3. Three-platform `mypy` (`mypy && mypy --platform win32 && mypy --platform darwin`, exit 0):
       ```text
       Success: no issues found in 92 source files
       Success: no issues found in 92 source files
       Success: no issues found in 92 source files
       ```
  - Result: pass

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

Human approval (`- Status: approved`) and resolution of all blocking open questions are required before executing this plan. Scope fence: edits are declared by `- Scope-Paths:`; any out-of-scope edit or unmodified declared path must be justified at finalize time (`--scope-reason` / `--scope-ack`). You MUST paste the actual runner output for every `V-*` item (never claim un-run success), commit only changed paths through `aw commit <plan> -- <paths>`, and never push without explicit human instruction. Lifecycle transition: once every `E-*` is `performed` and every `V-*` is `pass`, finalize via `aw ipd finalize` (owned by the runner when run by a runner, or by the executor when run standalone; never hand-roll `git mv` to `executed/`).
