# IPD: Fix crash diagnosis, git dirty preflight, input dedupe, and PATH diff bugs

- Date: 2026-11-30
- Kind: child
- Concern: bugs
- Scope: whole project (pubrun)
- Scope-Paths: src/pubrun/report/crash_diag.py, src/pubrun/capture/git.py, src/pubrun/report/reproducibility.py, src/pubrun/analysis/diff.py, docs/manifest.md, docs/configuration.md, tests/test_crash_diag.py, tests/test_config_capture_modes.py, tests/test_reproducibility_preflight.py, tests/test_diff_regression.py
- Item-Dependencies: none
- Status: executed
- Readiness: go-pending-approval
- Review-Depth: complex
- Work-Kind: bug
- Priority: high
- Set: a1130-bugs
- Order: 7
- Highest E allocated: 05
- Author: OpenCode Claude Opus 5.5
- Id: d8nsud

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md`, including requirement 12 (diagrams).

## Workflow history

- 2026-12-01 executed (aw agy run model=Gemini-4-Neon-High): aw agy run self-finalize: d8nsud verified (set a1130-bugs, attempt 1).
- 2026-12-01 approved (aw set): status set to approved
- 2026-12-01 /plan-review (Antigravity / Gemini 4 Neon (High)): APPROVE WITH REVISIONS APPLIED; PR-001..PR-004
- 2026-12-01 to-review (aw set): status set to to-review
- 2026-11-30 /assess bugs (OpenCode Claude Opus 5.5): assessed; proposed 4 changes

## Goal

Three report paths read a finished run's `manifest.json`. Crash diagnosis (`src/pubrun/report/crash_diag.py`, shown by `pubrun show` and `pubrun inspect`) ranks likely causes of a failed run. Reproducibility preflight (`src/pubrun/report/reproducibility.py`, `pubrun inspect --preflight`) compares the recorded Git state and input files with the current machine. `pubrun diff` (`src/pubrun/analysis/diff.py`) compares two manifests, splitting `PATH`-style variables into segments. Git capture (`src/pubrun/capture/git.py`) records `git.dirty` when a run starts. This plan fixes four defects, each reproduced at HEAD `2d7c8c3`:

1. `BUG-27` (Medium): a script that calls `sys.exit(-1)` is diagnosed as killed by `SIGHUP`. Measured with `src/pubrun/report/crash_diag.py::diagnose_run`: top-level exit code `-1` gives `signal_abort`, confidence `high`, "Process terminated after receiving SIGHUP (exit code -1)"; `-11` gives "fatal native crash (SIGSEGV)"; `-15` gives `SIGTERM`; `-24` gives the `timeout` rule; and `-9` sets `is_abrupt_death = True` in `diagnose_run`, which can trigger a false `host_oom` diagnosis. `src/pubrun/report/crash_diag.py::_eval_signal_abort` and `_eval_timeout` look the top-level exit code up in `_EXIT_CODE_TO_SIGNAL`, which also maps negative codes, and `diagnose_run` checks `exit_code in (137, -9)`. Nothing records a signal death as a negative top-level code: the Python tracker records the signal in `signals_received`, and `pubrun exec`, `pubrun run`, and the Slurm reconciler translate a signal to `128 + N`. The only source of a negative top-level code is `sys.exit(<negative int>)`. The negative keys are correct only for subprocess return codes, which Tier 3 of `_eval_signal_abort` reads.
2. `BUG-28` (Medium): pubrun's own output counts as an uncommitted change. Measured in a clean repository with no `.gitignore` entry for `runs/`: the first run records `git.dirty: False`; `git status --porcelain` then prints `?? runs/`; `pubrun inspect --preflight --fail-on mismatch <manifest>` reports `git_source` `mismatch` ("the current working tree ... has uncommitted changes") and exits `1`; and a second run in the same repository records `git.dirty: True`. Both `src/pubrun/capture/git.py::get_git` and `src/pubrun/report/reproducibility.py::_preflight_source` run a bare `git status --porcelain`, which lists the untracked output directory.
3. `BUG-29` (Medium): input preflight discards a recorded content digest. Measured: a file recorded both in `data_files.inputs` (stat-only, `hash_status: "disabled"`, the default `[capture.file_io].level`) and in `invocation.inputs` (with an MD5 Message-Digest Algorithm (`md5`) hash of different same-size bytes) yields one `input:` check with `comparison: "unknown"` ("stat-only; no content digest was recorded"); with only the `invocation.inputs` record it is `mismatch`. `src/pubrun/report/reproducibility.py::_preflight_inputs` deduplicates with `rank = (src_rank, digest_rank)`, so any `data_files` record beats an `invocation.inputs` record that has a digest.
4. `BUG-30` (Low): `pubrun diff` reports `[ORDER CHANGED]` when `PATH` only gained or lost a duplicate segment. Measured: `a:b:a` against `a:b` gives `{"type": "path_split", "added": [], "removed": [], "order_changed": true}`, rendered as `~ [ORDER CHANGED]`. The `path_split` branch of `src/pubrun/analysis/diff.py::compare_manifests` uses sets, while the `list_diff` branch beside it already matches elements as a multiset.

```mermaid
flowchart LR
    S["git status --porcelain"] -->|"E-02: -- :(top) :(top,exclude,literal)output-dir"| G["git.dirty at capture"]
    S -->|"same pathspec"| P["preflight current dirty"]
    G --> C{"recorded == current?"}
    P --> C
    E["top-level exit_code"] -->|"E-01: only 128+N maps to a signal"| D["crash diagnosis"]
```

## Detailed Implementation Checklist (TODO)

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: write for a modest executor that cannot hold much in its head. Each E-item is one step (one concern, about one file, executable in one focused pass) and its V-item names each unit it covers with its own check; a plan stays at about 5 E-items and 8 work Scope-Paths, else split it into more child plans (guidance, `IPD-Z603`). Accepted execution states: blocked, failed, pending, performed; terminal gate demands 'performed'.

Test rule for every E-item: tests build manifests and run directories on disk, or real Git repositories in `tmp_path` (with `GIT_DIR`, `GIT_WORK_TREE`, `GIT_COMMON_DIR`, and `GIT_INDEX_FILE` removed from the environment, as `_init_git_repo` in `tests/test_reproducibility_preflight.py` does), and call `diagnose_run`, `get_git`, `assess_run`, `compare_with_current_environment`, `compare_manifests`, or `print_diff`, asserting on their return values and printed output. No test may read production source. Each test below states the value HEAD produces, so it must fail before the fix.

### Task group 1: Crash diagnosis (`BUG-27`)

- [x] E-01 Map only a positive top-level exit code to a signal in `src/pubrun/report/crash_diag.py::_eval_signal_abort`, `_eval_timeout`, and `diagnose_run` (`BUG-27`), with tests in `tests/test_crash_diag.py`.
  - Depends on: none
  - Change:
    1. In `_eval_signal_abort` and `_eval_timeout`, replace the condition `if exit_code in _EXIT_CODE_TO_SIGNAL:` with one that also requires `exit_code is not None and exit_code > 0`, so only the `128 + N` keys apply to the top-level code. Leave `_EXIT_CODE_TO_SIGNAL` and the Tier 3 subprocess lookup (`_EXIT_CODE_TO_SIGNAL.get(sub_ec, ...)`) unchanged, because a subprocess return code of `-N` does mean signal `N`.
    2. In `diagnose_run`, change `or exit_code in (137, -9)` in the `is_abrupt_death` calculation to `or exit_code == 137`, so `sys.exit(-9)` does not set `is_abrupt_death = True` and trigger a false `host_oom` diagnosis. Sibling `pug9c6` edits `src/pubrun/report/crash_diag.py` only in `_evaluate_applicability`.
  - Tests to add (`tests/test_crash_diag.py`, using `_base_manifest` and `_write_run`):
    - Parametrized over `-1`, `-11`, `-15`, and `-24`: `m = _base_manifest(outcome="failed", exit_code=code)`; `diagnose_run(_write_run(tmp_path, m, name=...), m)["top_cause"]["rule_id"] not in {"signal_abort", "timeout"}`, and no evidence `signal` value in any candidate names `sighup`, `sigsegv`, `sigterm`, or `sigxcpu`. HEAD (measured): `signal_abort` for `-1`, `-11`, `-15`, and `timeout` for `-24`.
    - Negative `-9` with high Resident Set Size (RSS) memory usage (a manifest with `outcome="failed"`, `exit_code=-9`, and high memory/RSS telemetry that triggers `host_oom` when `exit_code=137`): `diagnose_run(...)["top_cause"]["rule_id"] not in {"signal_abort", "timeout", "host_oom"}`, and no evidence `signal` value names `sigkill`. HEAD (measured): `is_abrupt_death` is `True` for `-9`, allowing `host_oom` and `signal_abort`.
    - Guard: `exit_code=143` still gives `signal_abort` naming `SIGTERM`, and `exit_code=139` still gives `signal_abort` naming `SIGSEGV`. Must keep passing.
  - Expected outcome: the new tests pass, and existing subprocess negative-return-code signal diagnosis (`exit_code: -11` -> `signal_abort` at `medium` confidence) and positive timeout cases (`124`, `152`/`SIGXCPU`, `142`/`SIGALRM`) still pass.
  - Execution state: performed

### Task group 2: Reproducibility (`BUG-28`, `BUG-29`)

- [x] E-02 Exclude pubrun's own output directory from the Git dirty probe at capture and in preflight, in `src/pubrun/capture/git.py` and `src/pubrun/report/reproducibility.py`, and update `docs/manifest.md` and `docs/configuration.md` (`BUG-28`), with tests in `tests/test_config_capture_modes.py` and `tests/test_reproducibility_preflight.py`.
  - Depends on: E-01
  - Change 1 (`src/pubrun/capture/git.py::dirty_status_args`): add a public helper `dirty_status_args(repo_root, exclude_dirs) -> List[str]` that returns `["status", "--porcelain"]` followed, when at least one exclusion applies, by `"--"`, `":(top)"`, and one `":(top,exclude,literal)<rel>"` per unique normalized relative directory (deduplicated in input order). Compute `<rel>` as `os.path.relpath(os.path.realpath(d), os.path.realpath(repo_root))` with `os.sep` and `"\\"` replaced by `/`; skip a directory when `relpath` raises `ValueError` (Windows, other drive) or `OSError`, or when `<rel>` equals `"."`, equals `".."`, or starts with `"../"` (do NOT use `rel.startswith("..")`, which wrongly skips a valid directory named `..runs`). Verified with Git 2.43: run from a subdirectory, `git status --porcelain -- ':(top)' ':(top,exclude,literal)sub/runs'` lists `?? a.txt` and `?? runs/` but not `sub/runs`; an exclusion naming a missing path is accepted.
  - Change 2 (`src/pubrun/capture/git.py::get_git`): import `_section` locally (`from pubrun.config import _section`, since `src/pubrun/capture/git.py` does not currently import it and this plan has no dependency on `ny80gv`), read `raw_out = _section(config, "core").get("output_dir")`, and compute the output base directory as `Run.__init__` and `run_exec` do: when `isinstance(raw_out, str) and raw_out.strip()`, apply `os.path.expanduser(os.path.expandvars(raw_out.strip()))` (resolving a relative path against `Path.cwd()` inside `try/except OSError`); otherwise fall back to `Path.cwd() / "runs"` (when `Path.cwd()` succeeds). Pass that directory (when resolved) to `dirty_status_args(repo_root, exclude_dirs)` instead of bare `["status", "--porcelain"]`. Sibling `ny80gv` edits only the `cfg = ...` line at the top of `get_git`.
  - Change 3 (`src/pubrun/report/reproducibility.py::_preflight_source`, `compare_with_current_environment`): pass `manifest_path` from `compare_with_current_environment` into `_preflight_source` (replacing the `_ = manifest_path` line). In `_preflight_source`, collect exclusion candidates from: (a) recorded `filesystem.output_dir.path`, (b) recorded `capture.output_base_dir` (present even when filesystem capture is disabled or `manifest_path` is omitted), and (c) `Path(manifest_path).parent.parent` when `manifest_path` is given. Ignore non-strings, blank strings, and redaction markers (`"<redacted>"`, `"[REDACTED]"`). For each string candidate, apply `os.path.expanduser(os.path.expandvars(val))` and, when relative, resolve it against `probed_dir` (not `os.getcwd()`). When the candidate list is non-empty, read the current repository root with `_run_readonly_git(probed_dir, ["rev-parse", "--show-toplevel"])`; on success run `_run_readonly_git(probed_dir, dirty_status_args(root, candidates))`, otherwise keep the bare `["status", "--porcelain"]` call.
  - Change 4 (docs): in `docs/manifest.md`, the `git` table `dirty` row, and in `docs/configuration.md`, the `[capture.git]` `check_dirty` row, add that pubrun's own output directory is not counted as a change. Write no em or en dashes in added doc lines.
  - Tests to add:
    - `tests/test_config_capture_modes.py`: a real repository with one committed file and an untracked `runs/r1/manifest.json`, with `monkeypatch.chdir(repo)` and the `Path.cwd` patch the file's other cwd tests use. `get_git({"core": {"output_dir": str(repo / "runs")}})["dirty"] is False`, and `get_git({})["dirty"] is False` (default `./runs`). Adding an untracked `notes.txt` makes both `True`. Also verify `dirty_status_args` deduplicates repeated paths and keeps a valid directory named `..runs` while skipping `..` and `../outside`. HEAD: `True` in the first two `get_git` cases.
    - `tests/test_reproducibility_preflight.py`:
      - With `_init_git_repo(repo, {"train.py": ...})` and an untracked `repo/runs/r1/manifest.json`, a manifest with `git.commit` equal to HEAD, `git.dirty: False`, `git.repo_root: str(repo)`, and `filesystem.output_dir.path: str(repo / "runs")`: `checks.assess_run(manifest, manifest_path=str(repo / "runs/r1/manifest.json"), preflight=True, cwd=repo)` has a `git_source` check with `comparison == "match"`, and `checks.should_fail_strict(..., fail_on="mismatch") is False`. Control: after editing `train.py`, `git_source` is `mismatch`. HEAD (measured): `mismatch` and `True` before any edit.
      - With the same repository and untracked `repo/runs/r1/manifest.json`, a manifest carrying only relative `capture.output_base_dir: "runs"` (no `filesystem` section and `manifest_path=None`) probed from a different process working directory (`monkeypatch.chdir(tmp_path)` while passing `cwd=repo`): `git_source` is still `match` (verifying `capture.output_base_dir` is collected and resolved relative to `probed_dir`).
  - Expected outcome: the new tests pass, and existing Git capture, timeout/unavailable/git-dir isolation, mocked `subprocess.run` (matching `"status" in cmd`), and `depth="off"` zero-subprocess tests still pass.
  - Execution state: performed

- [x] E-03 Rank a recorded digest above the record source in `src/pubrun/report/reproducibility.py::_preflight_inputs` (`BUG-29`), with tests in `tests/test_reproducibility_preflight.py`.
  - Depends on: E-02
  - Change: replace `rank = (src_rank, digest_rank)` with `rank = (digest_rank, src_rank)`, and update the comment above the dedupe loop to say a record with a content digest wins, then a `data_files` record. The winning record's own `basis` (`"inferred"` for an `invocation.inputs` record) is kept, so `evidence_status` stays accurate.
  - Tests to add (`tests/test_reproducibility_preflight.py`): write `data.csv` containing `a,b\n1,2\n`; build a manifest with a stat-only `data_files.inputs` record (`hash_status: "disabled"`, `digest: None`, `sha256: None`) and an `invocation.inputs` record for the same path whose `md5` is `hashlib.md5(b"a,b\n9,9\n").hexdigest()` (same size, different bytes). `compare_with_current_environment(manifest, cwd=tmp_path)` has exactly one check named `input:<path>` with `comparison == "mismatch"`. With the `md5` of the real bytes it is `match`. HEAD (measured): `unknown` in both cases.
  - Expected outcome: the new tests pass, and existing input hash mismatch, missing/dir/FIFO/stat-only/cap/asserted, and `should_fail_strict` stat-only tests still pass.
  - Execution state: performed

### Task group 3: PATH diff (`BUG-30`)

- [x] E-04 Match `PATH` segments as a multiset in the `path_split` branch of `src/pubrun/analysis/diff.py::compare_manifests` (`BUG-30`), with tests in `tests/test_diff_regression.py`.
  - Depends on: none
  - Change: compute `added`, `removed`, and the two common sequences with the same `collections.Counter` matching the `list_diff` branch uses (plain strings need no `_tag`). Report `added` and `removed` as `sorted(...)` lists of the unmatched segments, which may now repeat a segment, and `order_changed` as `common_a != common_b`. The output keys and the `old`/`new` values are unchanged, and `src/pubrun/analysis/render.py` needs no change.
  - Tests to add (`tests/test_diff_regression.py`):
    - With `sep = os.pathsep`, `PATH` `a<sep>b<sep>a` against `a<sep>b`: `removed == ["a"]`, `added == []`, `order_changed is False`; `print_diff(report, no_color=True)` output captured by `capsys` does not contain `[ORDER CHANGED]`. HEAD (measured): `removed == []` and `order_changed is True`.
    - The reverse direction gives `added == ["a"]` and `order_changed is False`.
  - Expected outcome: the new tests pass, and existing `PATH` reorder, add-without-reorder, addition, and removal tests in `tests/test_cli_diff_bugs.py` and `tests/test_quality.py` still pass.
  - Execution state: performed

### Task group 4: Child validation

- [x] E-05 Run the affected test files, four-target `mypy`, and user-facing documentation dash check.
  - Depends on: E-01, E-02, E-03, E-04
  - Commands:
    1. `python -m pytest tests/test_crash_diag.py tests/test_config_capture_modes.py tests/test_capture_engines.py tests/test_reproducibility_preflight.py tests/test_diff_regression.py tests/test_cli_diff_bugs.py tests/test_quality.py tests/test_json_output.py -v --no-cov -p randomly`
    2. `mypy`, `mypy --python-version 3.10`, `mypy --platform win32`, and `mypy --platform darwin` (matching `.github/workflows/ci.yml` `typecheck`)
    3. Portable Python dash check on added lines of `docs/manifest.md` and `docs/configuration.md`: `python -c "import subprocess, sys; diff = subprocess.check_output(['git', 'diff', '-U0', '--', 'docs/manifest.md', 'docs/configuration.md'], text=True, encoding='utf-8'); bad = [ln for ln in diff.splitlines() if ln.startswith('+') and not ln.startswith('+++') and ('\u2014' in ln or '\u2013' in ln)]; print('BAD:', bad); sys.exit(1 if bad else 0)"`
  - Expected outcome: every command exits `0`; `mypy` reports zero issues across all four invocations (re-derive the checked source file count at execution time); the doc dash check prints `BAD: []`.
  - Execution state: performed

## Project conventions discovered (Step 0)

- `pyproject.toml` sets `addopts = "-p no:randomly"`; Continuous Integration (CI) runs `pytest tests/ -v -p randomly --cov=src --cov-report=term-missing --cov-fail-under=82` on Python 3.8 to 3.14 and three operating systems, and `typecheck` runs `mypy`, `mypy --python-version 3.10`, `mypy --platform win32`, and `mypy --platform darwin`. Targeted commands here add `--no-cov -p randomly`.
- Matrix validation note: local validation covers the host operating system and Python version plus the four `mypy` targets; full 3-OS x Python 3.8 to 3.14 matrix validation occurs in GitHub Actions CI after an explicit human-approved push (`AGENTS.md`).
- Git capture and preflight run with `LC_ALL=C` and `GIT_OPTIONAL_LOCKS=0`, inside a total time budget; E-02 adds at most one `rev-parse` call to preflight and none to capture, which already knows `repo_root`.
- A pathspec naming a path outside the repository makes `git status` exit `128` (`fatal: ... is outside repository`), which is why E-02 computes a repository-relative path and skips any directory outside the root.
- Shared files: `src/pubrun/report/crash_diag.py` and `tests/test_crash_diag.py` with `pug9c6`; `src/pubrun/capture/git.py`, `tests/test_config_capture_modes.py`, and `docs/configuration.md` with `ny80gv`; `docs/manifest.md` with `92iawz`, `c63js0`, and `pug9c6`. Each edits different functions or rows.
- Cite code by `path::Symbol` (or by a quoted content string), with a line number only appended to one of those and never alone: an offset expires before this plan executes (advisory `IPD-C801`).

## Findings

| ID | Severity | Remediation Risk (Axis) | Persona | Symbol & Summary |
|---|---|---|---|---|
| BUG-27 | Medium | Low (Functionality) | Quality Assurance (QA) Engineer | `src/pubrun/report/crash_diag.py` (`_eval_signal_abort`, `_eval_timeout`, `diagnose_run`): `sys.exit(-1)` is diagnosed as `SIGHUP` with high confidence and `sys.exit(-9)` sets `is_abrupt_death`. Reproduced at HEAD. |
| BUG-28 | Medium | Low (Functionality) | Data Integrity | `src/pubrun/capture/git.py::get_git` and `src/pubrun/report/reproducibility.py::_preflight_source`: pubrun's untracked `runs/` makes the tree dirty, so preflight reports a material mismatch. Reproduced at HEAD. |
| BUG-29 | Medium | Low (Functionality) | Data Integrity | `src/pubrun/report/reproducibility.py::_preflight_inputs`: dedupe keeps a stat-only record over one with an `md5`, so a changed input reads `unknown`. Reproduced at HEAD. |
| BUG-30 | Low | Low (Functionality) | QA Engineer | `src/pubrun/analysis/diff.py::compare_manifests` (`path_split`): a duplicate `PATH` segment reads as `[ORDER CHANGED]`. Reproduced at HEAD. |

## Proposed changes (ordered, validatable)

1. **`src/pubrun/report/crash_diag.py` (E-01, Remediation Risk: Low, Functionality):** a negative top-level exit code is not a signal and does not set `is_abrupt_death`.
2. **`src/pubrun/capture/git.py`, `src/pubrun/report/reproducibility.py`, docs (E-02, Remediation Risk: Low, Functionality):** both dirty probes exclude pubrun's output directory (including relative `capture.output_base_dir`) with one shared pathspec helper.
3. **`src/pubrun/report/reproducibility.py` (E-03, Remediation Risk: Low, Functionality):** a recorded digest wins input dedupe.
4. **`src/pubrun/analysis/diff.py` (E-04, Remediation Risk: Low, Functionality):** `PATH` segments match as a multiset.

## Deferred / out of scope (with reason)

- `CHANGELOG.md` is not edited here.
  - Carrier-Declined: the release-notes workflow drafts changelog entries from the executed changes at release time.
- Runs recorded before this fix keep `git.dirty: True` when an earlier run's output was the only change.
  - Carrier-Declined: recorded manifests are history and are not rewritten; preflight now compares a correct current value, so such a run reads as recorded-dirty, which is what it captured.

## Scope check

- Over-scope: none.
- Under-scope: none. `src/pubrun/analysis/render.py`, `tests/test_capture_engines.py`, `tests/test_cli_diff_bugs.py`, `tests/test_quality.py`, and `tests/test_json_output.py` are read or run by E-05 but not edited.

## Required tests / validation

- `tests/test_crash_diag.py`: the E-01 negative-code (`-1`, `-11`, `-15`, `-24`, and `-9` with high RSS) and positive-code (`143`, `139`) tests.
- `tests/test_config_capture_modes.py` and `tests/test_reproducibility_preflight.py`: the E-02 Git capture, `dirty_status_args`, and preflight tests (including relative `capture.output_base_dir` from a different `os.getcwd()`), and the E-03 dedupe tests.
- `tests/test_diff_regression.py`: the E-04 `PATH` multiset tests.
- E-05: the eight-file `pytest` run, `mypy`, `mypy --python-version 3.10`, `mypy --platform win32`, `mypy --platform darwin`, and the portable Python dash check on added lines of `docs/manifest.md` and `docs/configuration.md`. Full 3-OS x Python 3.8 to 3.14 matrix validation runs in CI after an explicit human-approved push.

## Spec / documentation sync

- `docs/manifest.md` (`git.dirty` row) and `docs/configuration.md` (`check_dirty` row): E-02 states that the output directory is excluded.
- No `.spec.md`, schema, Command-Line Interface (CLI) option, or config key changes.

## Open questions

None.

## Validation and cross-check (verify before reporting done)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'. Runtime-demonstration reachability rule: for each `V-*` item demanding the software be observed acting (such as a run, a dispatch, or a transition), as distinct from items demanding a diff, a file's content, or a test result, which are reachable by construction, name the code path that produces the observation or the sibling `E-*` that creates it, else the demand is UNDER-SCOPE.

- [x] V-01 validates E-01
  - Required evidence: Paste the `git diff` hunks for `_eval_signal_abort`, `_eval_timeout`, and `diagnose_run` (`is_abrupt_death`). Paste `pytest` output with exit code `0`, showing the negative-code cases (`-1`, `-11`, `-15`, `-24`, and `-9` with high RSS), the `143` and `139` guards, and the existing subprocess negative-exit-code and timeout regression behaviors in `tests/test_crash_diag.py` (re-derived at execution time; currently covering subprocess `-11` `signal_abort` and `124`/`SIGXCPU`/`SIGALRM` timeout cases) passing.
  - Observed evidence:
    Diff hunks (`src/pubrun/report/crash_diag.py`):
    ```diff
    @@ -1191,7 +1191,7 @@ def _eval_timeout(
         )

         sig_names = [name for _num, name in signal_events]
    -    if exit_code in _EXIT_CODE_TO_SIGNAL:
    +    if exit_code is not None and exit_code > 0 and exit_code in _EXIT_CODE_TO_SIGNAL:
             ec_sig = _EXIT_CODE_TO_SIGNAL[exit_code]
             if ec_sig not in sig_names:
                 sig_names.append(ec_sig)
    @@ -1301,7 +1301,7 @@ def _eval_signal_abort(
         signal_events: Sequence[Tuple[Optional[int], str]],
     ) -> Optional[Tuple[int, Dict[str, Any]]]:
         sig_names = [name for _num, name in signal_events]
    -    if exit_code in _EXIT_CODE_TO_SIGNAL:
    +    if exit_code is not None and exit_code > 0 and exit_code in _EXIT_CODE_TO_SIGNAL:
             ec_sig = _EXIT_CODE_TO_SIGNAL[exit_code]
             if ec_sig not in sig_names:
                 sig_names.append(ec_sig)
    @@ -1983,7 +1983,7 @@ def diagnose_run(
             outcome == "crashed"
             or norm_run_status == "crashed"
             or is_dead_pid_running
    -        or exit_code in (137, -9)
    +        or exit_code == 137
             or "SIGKILL" in sig_names_set
             or (safe_manifest is None and safe_lock is not None)
         )
    ```
    Pytest output (`python -m pytest tests/test_crash_diag.py -v --no-cov -p randomly -k "Bug27 or test_signal_abort_tiers_fallbacks_and_child_subprocess or test_timeout_variants_and_precedence_over_sigterm"`, exit code `0`, `--randomly-seed=2484031467`):
    ```text
    tests/test_crash_diag.py::TestDiskSpaceTimeoutSignalNetworkRules::test_timeout_variants_and_precedence_over_sigterm PASSED [ 12%]
    tests/test_crash_diag.py::TestDiskSpaceTimeoutSignalNetworkRules::test_signal_abort_tiers_fallbacks_and_child_subprocess PASSED [ 25%]
    tests/test_crash_diag.py::TestNegativeTopLevelExitCodeBug27::test_negative_9_with_high_rss_does_not_trigger_host_oom_or_sigkill PASSED [ 37%]
    tests/test_crash_diag.py::TestNegativeTopLevelExitCodeBug27::test_positive_128_plus_n_signal_codes_still_diagnosed PASSED [ 50%]
    tests/test_crash_diag.py::TestNegativeTopLevelExitCodeBug27::test_negative_top_level_exit_codes_not_diagnosed_as_signals[-11] PASSED [ 62%]
    tests/test_crash_diag.py::TestNegativeTopLevelExitCodeBug27::test_negative_top_level_exit_codes_not_diagnosed_as_signals[-1] PASSED [ 75%]
    tests/test_crash_diag.py::TestNegativeTopLevelExitCodeBug27::test_negative_top_level_exit_codes_not_diagnosed_as_signals[-15] PASSED [ 87%]
    tests/test_crash_diag.py::TestNegativeTopLevelExitCodeBug27::test_negative_top_level_exit_codes_not_diagnosed_as_signals[-24] PASSED [100%]
    ======================= 8 passed, 24 deselected in 0.11s =======================
    ```
  - Result: pass

- [x] V-02 validates E-02
  - Required evidence: Paste the `git diff` hunks for `dirty_status_args`, `get_git`, `_preflight_source`, `compare_with_current_environment`, and the two documentation rows (`docs/manifest.md` and `docs/configuration.md`). Paste `pytest` output with exit code `0`, showing the Git capture test, `dirty_status_args` dedupe/`..runs` test, the preflight test with its control, the relative `capture.output_base_dir` (different `os.getcwd()`) preflight test, and the existing Git timeout/unavailable/git-dir isolation, mocked `subprocess.run`, and `depth="off"` regression behaviors (re-derived at execution time; non-binding pointers at authoring time: `test_git_commit_dirty_timeout_unavailable_and_git_dir_isolation`, `tests/test_capture_engines.py` Git mocks, and `test_git_depth_off_runs_no_subprocess`) passing.
  - Observed evidence:
    Diff hunks (`src/pubrun/capture/git.py`, `src/pubrun/report/reproducibility.py`, `docs/manifest.md`, `docs/configuration.md`):
    ```diff
    diff --git a/src/pubrun/capture/git.py b/src/pubrun/capture/git.py
    @@ -4,13 +4,73 @@ import os
    -from typing import Any, Dict, Optional, Tuple
    +from pathlib import Path
    +from typing import Any, Dict, Iterable, List, Optional, Set, Tuple, Union
    +
    +def dirty_status_args(
    +    repo_root: Union[str, os.PathLike],
    +    exclude_dirs: Iterable[Union[str, os.PathLike]],
    +) -> List[str]:
    +    base = ["status", "--porcelain"]
    +    if not repo_root:
    +        return base
    +    try:
    +        real_root = os.path.realpath(os.fspath(repo_root))
    +    except (OSError, TypeError, ValueError):
    +        return base
    +
    +    exclusions: List[str] = []
    +    seen: Set[str] = set()
    +    for d in exclude_dirs:
    +        if d is None:
    +            continue
    +        if isinstance(d, str) and not d.strip():
    +            continue
    +        try:
    +            real_dir = os.path.realpath(os.fspath(d))
    +            rel = os.path.relpath(real_dir, real_root)
    +        except (OSError, TypeError, ValueError):
    +            continue
    +        rel = rel.replace(os.sep, "/").replace("\\", "/")
    +        if not rel or rel == "." or rel == ".." or rel.startswith("../"):
    +            continue
    +        if rel not in seen:
    +            seen.add(rel)
    +            exclusions.append(f":(top,exclude,literal){rel}")
    +
    +    if not exclusions:
    +        return base
    +    return base + ["--", ":(top)"] + exclusions
    +
    +def _resolve_output_base_dir(config: Dict[str, Any]) -> Optional[Path]:
    +    raw_out = _section(config, "core").get("output_dir")
    +    if isinstance(raw_out, str) and raw_out.strip():
    +        expanded = os.path.expanduser(os.path.expandvars(raw_out.strip()))
    +        out_path = Path(expanded)
    +        if out_path.is_absolute():
    +            return out_path
    +        try:
    +            return Path.cwd() / out_path
    +        except OSError:
    +            return None
    +    try:
    +        return Path.cwd() / "runs"
    +    except OSError:
    +        return None
    @@ -186,7 +246,9 @@ def get_git(config: Dict[str, Any]) -> Dict[str, Any]:
         if check_dirty:
    -        dirty_str = _run_git(["status", "--porcelain"])
    +        out_dir = _resolve_output_base_dir(config)
    +        exclude_dirs: List[Path] = [out_dir] if out_dir is not None else []
    +        dirty_str = _run_git(dirty_status_args(repo_root, exclude_dirs))
             dirty = bool(dirty_str) if dirty_str is not None else None
    diff --git a/src/pubrun/report/reproducibility.py b/src/pubrun/report/reproducibility.py
    @@ -3981,6 +3981,7 @@ def _preflight_source(
         manifest_dict: Dict[str, Any],
         *,
    +    manifest_path: Optional[Union[str, os.PathLike]] = None,
         cwd: Optional[Union[str, os.PathLike]],
    @@ -4188,9 +4189,60 @@ def _preflight_source(
                 else:
    -                st_status, st_out = _run_readonly_git(
    -                    probed_dir, ["status", "--porcelain"]
    -                )
    +                redacted_markers = frozenset(("<redacted>", "[REDACTED]"))
    +                exclude_candidates: List[Path] = []
    +
    +                def _add_exclude_candidate(raw_val: Any) -> None:
    +                    if not isinstance(raw_val, str):
    +                        return
    +                    stripped = raw_val.strip()
    +                    if not stripped or stripped in redacted_markers:
    +                        return
    +                    expanded = os.path.expanduser(os.path.expandvars(stripped))
    +                    cand = Path(expanded)
    +                    if not cand.is_absolute():
    +                        cand = probed_dir / cand
    +                    exclude_candidates.append(cand)
    +
    +                fs_sec = _dict_field(manifest_dict, "filesystem")
    +                fs_out_dir = _dict_field(fs_sec, "output_dir")
    +                _add_exclude_candidate(fs_out_dir.get("path"))
    +
    +                cap_sec = _dict_field(manifest_dict, "capture")
    +                _add_exclude_candidate(cap_sec.get("output_base_dir"))
    +
    +                if isinstance(manifest_path, str):
    +                    stripped_mp = manifest_path.strip()
    +                    if stripped_mp and stripped_mp not in redacted_markers:
    +                        mp = Path(os.path.expanduser(os.path.expandvars(stripped_mp)))
    +                        if mp.is_absolute():
    +                            exclude_candidates.append(mp.parent.parent)
    +                        else:
    +                            parent2 = mp.parent.parent
    +                            if parent2 != Path("."):
    +                                exclude_candidates.append(probed_dir / parent2)
    +                elif isinstance(manifest_path, os.PathLike):
    +                    mp = Path(manifest_path)
    +                    if mp.is_absolute():
    +                        exclude_candidates.append(mp.parent.parent)
    +                    else:
    +                        parent2 = mp.parent.parent
    +                        if parent2 != Path("."):
    +                            exclude_candidates.append(probed_dir / parent2)
    +
    +                status_args = ["status", "--porcelain"]
    +                if exclude_candidates:
    +                    root_status, root_out = _run_readonly_git(
    +                        probed_dir, ["rev-parse", "--show-toplevel"]
    +                    )
    +                    if root_status == "ok" and root_out and root_out.strip():
    +                        from pubrun.capture.git import dirty_status_args
    +
    +                        status_args = dirty_status_args(
    +                            root_out.strip(), exclude_candidates
    +                        )
    +
    +                st_status, st_out = _run_readonly_git(probed_dir, status_args)
    @@ -5506,7 +5559,6 @@ def compare_with_current_environment(
    -    _ = manifest_path
    @@ -5525,6 +5577,7 @@ def compare_with_current_environment(
                 "source",
                 lambda: _preflight_source(
                     manifest_dict,
    +                manifest_path=manifest_path,
    diff --git a/docs/manifest.md b/docs/manifest.md
    @@ -314,7 +314,7 @@ Git repository state.
    -| `dirty` | bool \| null | Whether there are uncommitted changes, or `null` when unavailable or skipped. |
    +| `dirty` | bool \| null | Whether there are uncommitted changes (excluding pubrun's own output directory), or `null` when unavailable or skipped. |
    diff --git a/docs/configuration.md b/docs/configuration.md
    @@ -190,7 +190,7 @@
    -| `check_dirty` | bool | `true` | Whether to run `git status --porcelain` to detect uncommitted changes. Set to `false` for faster startup on large or network-mounted repos. |
    +| `check_dirty` | bool | `true` | Whether to run `git status --porcelain` to detect uncommitted changes (pubrun's own output directory is not counted as a change). Set to `false` for faster startup on large or network-mounted repos. |
    ```
    Pytest output (`python -m pytest tests/test_config_capture_modes.py tests/test_capture_engines.py tests/test_reproducibility_preflight.py -v --no-cov -p randomly -k "Bug28 or test_git_commit_dirty_timeout_unavailable_and_git_dir_isolation or TestGit or test_git_depth_off_runs_no_subprocess"`, exit code `0`, `--randomly-seed=2403811396`):
    ```text
    tests/test_capture_engines.py::TestGit::test_disable_spy_if_loaded_falls_back_when_sys_lacks_modules PASSED [  4%]
    tests/test_capture_engines.py::TestGit::test_git_total_timeout_zero_skips_spawns_and_reports_timeout PASSED [  9%]
    tests/test_capture_engines.py::TestGit::test_get_git_direct_does_not_load_subprocesses_module PASSED [ 14%]
    tests/test_capture_engines.py::TestGit::test_has_branch PASSED           [ 19%]
    tests/test_capture_engines.py::TestGit::test_git_invalid_timeout_values_fall_back_safely PASSED [ 23%]
    tests/test_capture_engines.py::TestGit::test_unborn_head_empty_repo_handled_cleanly PASSED [ 28%]
    tests/test_capture_engines.py::TestGit::test_git_capture_redaction_password PASSED [ 33%]
    tests/test_capture_engines.py::TestGit::test_git_post_root_timeout_reports_partial_and_skips_remaining PASSED [ 38%]
    tests/test_capture_engines.py::TestGit::test_git_passes_utf8_and_lc_all_c_and_handles_non_ascii PASSED [ 42%]
    tests/test_capture_engines.py::TestGit::test_get_git_bypasses_active_subprocess_spy PASSED [ 47%]
    tests/test_capture_engines.py::TestGit::test_no_crash_outside_git_repo PASSED [ 52%]
    tests/test_capture_engines.py::TestGit::test_has_commit_when_in_repo PASSED [ 57%]
    tests/test_capture_engines.py::TestGit::test_combined_rev_parse_reduces_spawns_on_real_repo PASSED [ 61%]
    tests/test_capture_engines.py::TestGit::test_has_dirty PASSED            [ 66%]
    tests/test_capture_engines.py::TestGit::test_returns_correct_structure PASSED [ 71%]
    tests/test_capture_engines.py::TestGit::test_git_capture_redaction_token PASSED [ 76%]
    tests/test_reproducibility_preflight.py::TestPreflightComparisonDimensions::test_git_commit_dirty_timeout_unavailable_and_git_dir_isolation PASSED [ 80%]
    tests/test_reproducibility_preflight.py::TestPreflightOutputDirAndInputDedupeBugs::test_preflight_excludes_output_dir_from_git_dirty_check_bug28 PASSED [ 85%]
    tests/test_config_capture_modes.py::TestCollectorDepthOff::test_git_depth_off_runs_no_subprocess PASSED [ 90%]
    tests/test_config_capture_modes.py::TestGitDirtyExcludesOutputDirBug28::test_get_git_excludes_configured_and_default_output_dir PASSED [ 95%]
    tests/test_config_capture_modes.py::TestGitDirtyExcludesOutputDirBug28::test_dirty_status_args_dedupes_and_handles_dotdot_names PASSED [100%]
    ====================== 21 passed, 132 deselected in 1.82s ======================
    ```
  - Result: pass

- [x] V-03 validates E-03
  - Required evidence: Paste the `git diff` hunk for the dedupe rank in `_preflight_inputs`. Paste `pytest` output with exit code `0`, showing the `mismatch` and `match` dedupe cases and the existing input hash/stat-only/`should_fail_strict` regression behaviors in `tests/test_reproducibility_preflight.py` (re-derived at execution time; non-binding pointer at authoring time: `test_inputs_hash_mismatch_missing_dir_fifo_stat_only_cap_and_asserted`) passing.
  - Observed evidence:
    Diff hunk (`src/pubrun/report/reproducibility.py`):
    ```diff
    @@ -4856,8 +4908,9 @@ def _preflight_inputs(

         base_dir = Path(cwd) if cwd is not None else Path.cwd()

    -    # Collect and deduplicate by normalized path, preferring richer observed
    -    # data_files records with digests over argv-inferred invocation.inputs records.
    +    # Collect and deduplicate by normalized path, preferring a record with a
    +    # content digest over one without, then a data_files record over an
    +    # argv-inferred invocation.inputs record.
    @@ -4885,7 +4938,7 @@ def _preflight_inputs(
                 digest_rank = (
                     2 if (digest_val and not is_asserted) else (1 if digest_val else 0)
                 )
    -            rank = (src_rank, digest_rank)
    +            rank = (digest_rank, src_rank)
    ```
    Pytest output (`python -m pytest tests/test_reproducibility_preflight.py -v --no-cov -p randomly -k "Bug29 or test_inputs_hash_mismatch_missing_dir_fifo_stat_only_cap_and_asserted or should_fail_strict"`, exit code `0`, `--randomly-seed=823355846`):
    ```text
    tests/test_reproducibility_preflight.py::TestPreflightOutputDirAndInputDedupeBugs::test_preflight_input_dedupe_prefers_recorded_digest_over_stat_only_bug29 PASSED [ 33%]
    tests/test_reproducibility_preflight.py::TestAssessRunAndStrictPolicy::test_should_fail_strict_modes_and_invalid_fail_on PASSED [ 66%]
    tests/test_reproducibility_preflight.py::TestPreflightComparisonDimensions::test_inputs_hash_mismatch_missing_dir_fifo_stat_only_cap_and_asserted PASSED [100%]
    ======================= 3 passed, 12 deselected in 0.20s =======================
    ```
  - Result: pass

- [x] V-04 validates E-04
  - Required evidence: Paste the `git diff` hunk for the `path_split` branch in `src/pubrun/analysis/diff.py::compare_manifests`. Paste `pytest` output with exit code `0`, showing both duplicate-segment tests and the existing `PATH` reorder, add-without-reorder, addition, and removal regression behaviors in `tests/test_cli_diff_bugs.py` and `tests/test_quality.py` (re-derived at execution time; non-binding pointers at authoring time: `test_reordered_path_records_order_changed`, `test_path_add_without_reorder`, `test_path_split_detects_additions`, and `test_path_split_detects_removals`) passing.
  - Observed evidence:
    Diff hunk (`src/pubrun/analysis/diff.py`):
    ```diff
    @@ -505,15 +505,31 @@ def compare_manifests(raw_a: Dict[str, Any], raw_b: Dict[str, Any], ignores: Opt
                 ):
                     seq_a = val_a.split(sep_a) if val_a else []
                     seq_b = val_b.split(sep_b) if val_b else []
    -                parts_a = set(seq_a)
    -                parts_b = set(seq_b)
    -                common_seq_a = [p for p in seq_a if p in parts_b]
    -                common_seq_b = [p for p in seq_b if p in parts_a]
    +                rem_a = collections.Counter(seq_a)
    +                rem_b = collections.Counter(seq_b)
    +
    +                added_parts: List[str] = []
    +                common_seq_b: List[str] = []
    +                for p in seq_b:
    +                    if rem_a[p] > 0:
    +                        rem_a[p] -= 1
    +                        common_seq_b.append(p)
    +                    else:
    +                        added_parts.append(p)
    +
    +                removed_parts: List[str] = []
    +                common_seq_a: List[str] = []
    +                for p in seq_a:
    +                    if rem_b[p] > 0:
    +                        rem_b[p] -= 1
    +                        common_seq_a.append(p)
    +                    else:
    +                        removed_parts.append(p)

                     diff_report["modified"][k] = {
                         "type": "path_split",
    -                    "added": sorted(list(parts_b - parts_a)),
    -                    "removed": sorted(list(parts_a - parts_b)),
    +                    "added": sorted(added_parts),
    +                    "removed": sorted(removed_parts),
                         "order_changed": common_seq_a != common_seq_b,
                         "old": val_a,
                         "new": val_b,
    ```
    Pytest output (`python -m pytest tests/test_diff_regression.py tests/test_cli_diff_bugs.py tests/test_quality.py -v --no-cov -p randomly -k "Bug30 or test_reordered_path_records_order_changed or test_path_add_without_reorder or test_path_split_detects_additions or test_path_split_detects_removals"`, exit code `0`, `--randomly-seed=944796656`):
    ```text
    tests/test_cli_diff_bugs.py::TestDiffEngine::test_reordered_path_records_order_changed PASSED [ 20%]
    tests/test_cli_diff_bugs.py::TestDiffEngine::test_path_add_without_reorder PASSED [ 40%]
    tests/test_diff_regression.py::TestPathSplitDuplicateSegmentsBug30::test_duplicate_path_segment_removed_and_added_without_order_changed PASSED [ 60%]
    tests/test_quality.py::TestPathSplitDiff::test_path_split_detects_additions PASSED [ 80%]
    tests/test_quality.py::TestPathSplitDiff::test_path_split_detects_removals PASSED [100%]
    ====================== 5 passed, 136 deselected in 0.16s =======================
    ```
  - Result: pass

- [x] V-05 validates E-05
  - Required evidence: Paste the output and exit code of every E-05 command: the eight-file `pytest` run (exit `0`), all four `mypy` runs (`mypy`, `mypy --python-version 3.10`, `mypy --platform win32`, `mypy --platform darwin`; each exiting `0` with `Success: no issues found` over the live source file count re-derived at execution time), and the portable Python dash check on added lines of `docs/manifest.md` and `docs/configuration.md` (`BAD: []`, exit `0`).
  - Observed evidence:
    Eight-file `pytest` run (`python -m pytest tests/test_crash_diag.py tests/test_config_capture_modes.py tests/test_capture_engines.py tests/test_reproducibility_preflight.py tests/test_diff_regression.py tests/test_cli_diff_bugs.py tests/test_quality.py tests/test_json_output.py -v --no-cov -p randomly`, exit code `0`):
    ```text
    Using --randomly-seed=2174884786
    collected 380 items
    ============================= 380 passed in 10.61s =============================
    ```
    Four `mypy` runs (each exit code `0`):
    ```text
    mypy -> Success: no issues found in 94 source files (rc=0)
    mypy --python-version 3.10 -> Success: no issues found in 94 source files (rc=0)
    mypy --platform win32 -> Success: no issues found in 94 source files (rc=0)
    mypy --platform darwin -> Success: no issues found in 94 source files (rc=0)
    ```
    Portable Python dash check on added lines of `docs/manifest.md` and `docs/configuration.md` (exit code `0`):
    ```text
    BAD: []
    ```
  - Result: pass

## Approval and execution gate

- Size assessment: exception
- Cohesion rationale: the plan has 5 E-items but declares 10 Scope-Paths against the 8-path guidance (`IPD-Z603` advisory). `BUG-28` must change the capture side (`src/pubrun/capture/git.py`) and the comparison side (`src/pubrun/report/reproducibility.py`) together, or recorded and current dirtiness use different definitions and preflight still reports a false mismatch; its two documentation rows describe that one definition. The remaining paths are the four source files' existing test files.

Execution contract (applies once a human approves):
1. **Open questions gate:** All open questions are resolved (zero open questions). This plan has no prerequisite plans.
2. **Scope fence:** Declared scope is the ten paths in `- Scope-Paths:`. If another path must be edited to complete the task correctly, make the edit and justify it with `--scope-reason` at finalization, and acknowledge any declared but unmodified path with `--scope-ack`. If a planned assertion fails because the code behaves differently than this plan states, record the observed behavior in the V-item and report it rather than weakening the test.
3. **Honesty rule:** Paste the actual command output in every `V-*` `Observed evidence:` field. Never claim that tests passed without running them, and report skipped tests as skipped.
4. **Path-scoped commits:** Commit only this plan's changed files with `aw commit d8nsud -- <paths>`. Never use `git add -A`, never commit unrelated files, and never push without an explicit human request.
5. **Lifecycle transition:** After every `E-*` item is `performed`, every `V-*` item is `pass`, and `aw ipd lint --phase pre-transition` passes: in a managed lane, report the completed work and evidence so the runner finalizes the transition; in a direct execution outside a managed lane, run `aw ipd finalize d8nsud`. Never hand-roll `git mv` to `executed/`.
