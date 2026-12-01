# IPD: Fix crash diagnosis, git dirty preflight, input dedupe, and PATH diff bugs

- Date: 2026-11-30
- Kind: child
- Concern: bugs
- Scope: whole project (pubrun)
- Scope-Paths: src/pubrun/report/crash_diag.py, src/pubrun/capture/git.py, src/pubrun/report/reproducibility.py, src/pubrun/analysis/diff.py, docs/manifest.md, docs/configuration.md, tests/test_crash_diag.py, tests/test_config_capture_modes.py, tests/test_reproducibility_preflight.py, tests/test_diff_regression.py
- Item-Dependencies: none
- Status: to-review
- Work-Kind: bug
- Priority: high
- Set: a1130-bugs
- Order: 7
- Highest E allocated: 05
- Author: OpenCode Claude Opus 5.5
- Id: d8nsud

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md` (`.agents/workflows/technical-writing/technical-writing.md` in a legacy-layout install), including requirement 12 (diagrams).

## Workflow history

- 2026-12-01 to-review (aw set): status set to to-review
- 2026-11-30 /assess bugs (OpenCode Claude Opus 5.5): assessed; proposed 4 changes

## Goal

Three report paths read a finished run's `manifest.json`. Crash diagnosis (`src/pubrun/report/crash_diag.py`, shown by `pubrun show` and `pubrun inspect`) ranks likely causes of a failed run. Reproducibility preflight (`src/pubrun/report/reproducibility.py`, `pubrun inspect --preflight`) compares the recorded Git state and input files with the current machine. `pubrun diff` (`src/pubrun/analysis/diff.py`) compares two manifests, splitting `PATH`-style variables into segments. Git capture (`src/pubrun/capture/git.py`) records `git.dirty` when a run starts. This plan fixes four defects, each reproduced at HEAD `2d7c8c3`:

1. `BUG-27` (Medium): a script that calls `sys.exit(-1)` is diagnosed as killed by `SIGHUP`. Measured with `diagnose_run`: top-level exit code `-1` gives `signal_abort`, confidence `high`, "Process terminated after receiving SIGHUP (exit code -1)"; `-11` gives "fatal native crash (SIGSEGV)"; `-15` gives `SIGTERM`; `-24` gives the `timeout` rule. `_eval_signal_abort` and `_eval_timeout` look the top-level exit code up in `_EXIT_CODE_TO_SIGNAL`, which also maps negative codes. Nothing records a signal death as a negative top-level code: the Python tracker records the signal in `signals_received`, and `pubrun exec`, `pubrun run`, and the Slurm reconciler translate a signal to `128 + N`. The only source of a negative top-level code is `sys.exit(<negative int>)`. The negative keys are correct only for subprocess return codes, which Tier 3 of `_eval_signal_abort` reads.
2. `BUG-28` (Medium): pubrun's own output counts as an uncommitted change. Measured in a clean repository with no `.gitignore` entry for `runs/`: the first run records `git.dirty: False`; `git status --porcelain` then prints `?? runs/`; `pubrun inspect --preflight --fail-on mismatch <manifest>` reports `git_source` `mismatch` ("the current working tree ... has uncommitted changes") and exits `1`; and a second run in the same repository records `git.dirty: True`. Both `get_git` and `_preflight_source` run a bare `git status --porcelain`, which lists the untracked output directory.
3. `BUG-29` (Medium): input preflight discards a recorded content digest. Measured: a file recorded both in `data_files.inputs` (stat-only, `hash_status: "disabled"`, the default `[capture.file_io].level`) and in `invocation.inputs` (with an `md5` of different same-size bytes) yields one `input:` check with `comparison: "unknown"` ("stat-only; no content digest was recorded"); with only the `invocation.inputs` record it is `mismatch`. `_preflight_inputs` deduplicates with `rank = (src_rank, digest_rank)`, so any `data_files` record beats an `invocation.inputs` record that has a digest.
4. `BUG-30` (Low): `pubrun diff` reports `[ORDER CHANGED]` when `PATH` only gained or lost a duplicate segment. Measured: `a:b:a` against `a:b` gives `{"type": "path_split", "added": [], "removed": [], "order_changed": true}`, rendered as `~ [ORDER CHANGED]`. The `path_split` branch of `compare_manifests` uses sets, while the `list_diff` branch beside it already matches elements as a multiset.

```mermaid
flowchart LR
    S["git status --porcelain"] -->|"E-02: -- :(top) :(top,exclude,literal)&lt;output dir&gt;"| G["git.dirty at capture"]
    S -->|"same pathspec"| P["preflight current dirty"]
    G --> C{"recorded == current?"}
    P --> C
    E["top-level exit_code"] -->|"E-01: only 128+N maps to a signal"| D["crash diagnosis"]
```

## Detailed Implementation Checklist (TODO)

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: write for a modest executor that cannot hold much in its head. Each E-item is one step (one concern, about one file, executable in one focused pass) and its V-item names each unit it covers with its own check; a plan stays at about 5 E-items and 8 work Scope-Paths, else split it into more child plans (guidance, `IPD-Z603`). Accepted execution states: blocked, failed, pending, performed; terminal gate demands 'performed'.

Test rule for every E-item: tests build manifests and run directories on disk, or real Git repositories in `tmp_path` (with `GIT_DIR`, `GIT_WORK_TREE`, `GIT_COMMON_DIR`, and `GIT_INDEX_FILE` removed from the environment, as `_init_git_repo` in `tests/test_reproducibility_preflight.py` does), and call `diagnose_run`, `get_git`, `assess_run`, `compare_with_current_environment`, `compare_manifests`, or `print_diff`, asserting on their return values and printed output. No test may read production source. Each test below states the value HEAD produces, so it must fail before the fix.

### Task group 1: Crash diagnosis (`BUG-27`)

- [ ] E-01 Map only a positive top-level exit code to a signal in `_eval_signal_abort` and `_eval_timeout` in `src/pubrun/report/crash_diag.py` (`BUG-27`), with tests in `tests/test_crash_diag.py`.
  - Depends on: none
  - Change: in both functions, replace the condition `if exit_code in _EXIT_CODE_TO_SIGNAL:` with one that also requires `exit_code is not None and exit_code > 0`, so only the `128 + N` keys apply to the top-level code. Leave `_EXIT_CODE_TO_SIGNAL` and the Tier 3 subprocess lookup (`_EXIT_CODE_TO_SIGNAL.get(sub_ec, ...)`) unchanged, because a subprocess return code of `-N` does mean signal `N`. Sibling `pug9c6` edits this file only in `_evaluate_applicability`.
  - Tests to add (`tests/test_crash_diag.py`, using `_base_manifest` and `_write_run`):
    - Parametrized over `-1`, `-11`, `-15`, and `-24`: `m = _base_manifest(outcome="failed", exit_code=code)`; `diagnose_run(_write_run(tmp_path, m, name=...), m)["top_cause"]["rule_id"] not in {"signal_abort", "timeout"}`, and no evidence `signal` value in any candidate names `sighup`, `sigsegv`, `sigterm`, or `sigxcpu`. HEAD (measured): `signal_abort` for `-1`, `-11`, `-15`, and `timeout` for `-24`.
    - Guard: `exit_code=143` still gives `signal_abort` naming `SIGTERM`, and `exit_code=139` still gives `signal_abort` naming `SIGSEGV`. Must keep passing.
  - Expected outcome: the new tests pass, and the existing test that builds `m_sub` (a subprocess with `exit_code: -11` gives `signal_abort` at `medium` confidence naming `fast_aligner`) and the `m_124`, `m_xcpu`, and `m_alrm` timeout cases still pass.
  - Execution state: pending

### Task group 2: Reproducibility (`BUG-28`, `BUG-29`)

- [ ] E-02 Exclude pubrun's own output directory from the Git dirty probe at capture and in preflight, in `src/pubrun/capture/git.py` and `src/pubrun/report/reproducibility.py`, and update `docs/manifest.md` and `docs/configuration.md` (`BUG-28`), with tests in `tests/test_config_capture_modes.py` and `tests/test_reproducibility_preflight.py`.
  - Depends on: E-01
  - Change 1 (`git.py`): add a public helper `dirty_status_args(repo_root, exclude_dirs) -> List[str]` that returns `["status", "--porcelain"]` followed, when at least one exclusion applies, by `"--"`, `":(top)"`, and one `":(top,exclude,literal)<rel>"` per directory. `<rel>` is `os.path.relpath(os.path.realpath(d), os.path.realpath(repo_root))` with `os.sep` replaced by `/`; a directory is skipped when that raises `ValueError` (Windows, other drive), equals `.`, or starts with `..`. Verified with Git 2.43: run from a subdirectory, `git status --porcelain -- ':(top)' ':(top,exclude,literal)sub/runs'` lists `?? a.txt` and `?? runs/` but not `sub/runs`; an exclusion naming a missing path is accepted.
  - Change 2 (`git.py`, `get_git`): compute the output base directory exactly as `Run.__init__` and `run_exec` do (`_section(config, "core").get("output_dir")`, else `Path.cwd() / "runs"`; a relative value is taken relative to the current directory), and run `dirty_status_args(repo_root, [that dir])` instead of `["status", "--porcelain"]`. Sibling `ny80gv` edits only the `cfg = ...` line at the top of `get_git`.
  - Change 3 (`reproducibility.py`): pass `manifest_path` from `compare_with_current_environment` into `_preflight_source` (replacing the `_ = manifest_path` line). In `_preflight_source`, collect exclusion candidates: the recorded `filesystem.output_dir.path` when it is a non-blank string, and `Path(manifest_path).parent.parent` when `manifest_path` is given. When the list is non-empty, read the current repository root with `_run_readonly_git(probed_dir, ["rev-parse", "--show-toplevel"])`; on success run `_run_readonly_git(probed_dir, dirty_status_args(root, candidates))`, otherwise keep the bare `["status", "--porcelain"]` call.
  - Change 4 (docs): in `docs/manifest.md`, the `git` table `dirty` row, and in `docs/configuration.md`, the `[capture.git]` `check_dirty` row, add that pubrun's own output directory is not counted as a change. No em or en dashes.
  - Tests to add:
    - `tests/test_config_capture_modes.py`: a real repository with one committed file and an untracked `runs/r1/manifest.json`, with `monkeypatch.chdir(repo)` and the `Path.cwd` patch the file's other cwd tests use. `get_git({"core": {"output_dir": str(repo / "runs")}})["dirty"] is False`, and `get_git({})["dirty"] is False` (default `./runs`). Adding an untracked `notes.txt` makes both `True`. HEAD: `True` in the first two cases.
    - `tests/test_reproducibility_preflight.py`: with `_init_git_repo(repo, {"train.py": ...})` and an untracked `repo/runs/r1/manifest.json`, a manifest with `git.commit` equal to HEAD, `git.dirty: False`, `git.repo_root: str(repo)`, and `filesystem.output_dir.path: str(repo / "runs")`; `checks.assess_run(manifest, manifest_path=str(repo / "runs/r1/manifest.json"), preflight=True, cwd=repo)` has a `git_source` check with `comparison == "match"`, and `checks.should_fail_strict(..., fail_on="mismatch") is False`. Control: after editing `train.py`, `git_source` is `mismatch`. HEAD (measured): `mismatch` and `True` before any edit.
  - Expected outcome: the new tests pass, and `test_git_commit_dirty_timeout_unavailable_and_git_dir_isolation`, the `tests/test_capture_engines.py` git tests that fake `subprocess.run` (they match on `"status" in cmd`), and `test_git_depth_off_runs_no_subprocess` still pass.
  - Execution state: pending

- [ ] E-03 Rank a recorded digest above the record source in `_preflight_inputs` in `src/pubrun/report/reproducibility.py` (`BUG-29`), with tests in `tests/test_reproducibility_preflight.py`.
  - Depends on: E-02
  - Change: replace `rank = (src_rank, digest_rank)` with `rank = (digest_rank, src_rank)`, and update the comment above the dedupe loop to say a record with a content digest wins, then a `data_files` record. The winning record's own `basis` (`"inferred"` for an `invocation.inputs` record) is kept, so `evidence_status` stays accurate.
  - Tests to add (`tests/test_reproducibility_preflight.py`): write `data.csv` containing `a,b\n1,2\n`; build a manifest with a stat-only `data_files.inputs` record (`hash_status: "disabled"`, `digest: None`, `sha256: None`) and an `invocation.inputs` record for the same path whose `md5` is `hashlib.md5(b"a,b\n9,9\n").hexdigest()` (same size, different bytes). `compare_with_current_environment(manifest, cwd=tmp_path)` has exactly one check named `input:<path>` with `comparison == "mismatch"`. With the `md5` of the real bytes it is `match`. HEAD (measured): `unknown` in both cases.
  - Expected outcome: the new tests pass, and `test_inputs_hash_mismatch_missing_dir_fifo_stat_only_cap_and_asserted` and the `should_fail_strict` stat-only cases still pass.
  - Execution state: pending

### Task group 3: PATH diff (`BUG-30`)

- [ ] E-04 Match `PATH` segments as a multiset in the `path_split` branch of `compare_manifests` in `src/pubrun/analysis/diff.py` (`BUG-30`), with tests in `tests/test_diff_regression.py`.
  - Depends on: none
  - Change: compute `added`, `removed`, and the two common sequences with the same `collections.Counter` matching the `list_diff` branch uses (plain strings need no `_tag`). Report `added` and `removed` as `sorted(...)` lists of the unmatched segments, which may now repeat a segment, and `order_changed` as `common_a != common_b`. The output keys and the `old`/`new` values are unchanged, and `src/pubrun/analysis/render.py` needs no change.
  - Tests to add (`tests/test_diff_regression.py`):
    - With `sep = os.pathsep`, `PATH` `a<sep>b<sep>a` against `a<sep>b`: `removed == ["a"]`, `added == []`, `order_changed is False`; `print_diff(report, no_color=True)` output captured by `capsys` does not contain `[ORDER CHANGED]`. HEAD (measured): `removed == []` and `order_changed is True`.
    - The reverse direction gives `added == ["a"]` and `order_changed is False`.
  - Expected outcome: the new tests pass, and `tests/test_cli_diff_bugs.py` `test_reordered_path_records_order_changed` and `test_path_add_without_reorder`, and `tests/test_quality.py` `test_path_split_detects_additions` and `test_path_split_detects_removals`, still pass.
  - Execution state: pending

### Task group 4: Child validation

- [ ] E-05 Run the affected test files and three-platform `mypy`.
  - Depends on: E-01, E-02, E-03, E-04
  - Commands: `python -m pytest tests/test_crash_diag.py tests/test_config_capture_modes.py tests/test_capture_engines.py tests/test_reproducibility_preflight.py tests/test_diff_regression.py tests/test_cli_diff_bugs.py tests/test_quality.py tests/test_json_output.py -v --no-cov -p randomly`, then `mypy`, `mypy --platform win32`, and `mypy --platform darwin`.
  - Expected outcome: every command exits `0`.
  - Execution state: pending

## Project conventions discovered (Step 0)

- `pyproject.toml` sets `addopts = "-p no:randomly"`; CI runs `pytest tests/ -v -p randomly --cov=src --cov-report=term-missing --cov-fail-under=82` on Python 3.8 to 3.14 and three operating systems. Targeted commands here add `--no-cov -p randomly`.
- Git capture and preflight run with `LC_ALL=C` and `GIT_OPTIONAL_LOCKS=0`, inside a total time budget; E-02 adds at most one `rev-parse` call to preflight and none to capture, which already knows `repo_root`.
- A pathspec naming a path outside the repository makes `git status` exit `128` (`fatal: ... is outside repository`), which is why E-02 computes a repository-relative path and skips any directory outside the root.
- Shared files: `crash_diag.py` and `tests/test_crash_diag.py` with `pug9c6`; `capture/git.py`, `tests/test_config_capture_modes.py`, and `docs/configuration.md` with `ny80gv`; `docs/manifest.md` with `92iawz`, `c63js0`, and `pug9c6`. Each edits different functions or rows.
- Cite code by SYMBOL (`module.function`) or by a quoted content string, with a line number only appended to one of those and never alone: an offset expires before this plan executes (advisory `IPD-C801`).

## Findings

| ID | Severity | Remediation Risk (Axis) | Persona | Symbol & Summary |
|---|---|---|---|---|
| BUG-27 | Medium | Low (Functionality) | QA Engineer | `src/pubrun/report/crash_diag.py` (`_eval_signal_abort`, `_eval_timeout`): `sys.exit(-1)` is diagnosed as `SIGHUP` with high confidence. Reproduced at HEAD. |
| BUG-28 | Medium | Low (Functionality) | Data Integrity | `src/pubrun/capture/git.py` (`get_git`) and `src/pubrun/report/reproducibility.py` (`_preflight_source`): pubrun's untracked `runs/` makes the tree dirty, so preflight reports a material mismatch. Reproduced at HEAD. |
| BUG-29 | Medium | Low (Functionality) | Data Integrity | `src/pubrun/report/reproducibility.py` (`_preflight_inputs`): dedupe keeps a stat-only record over one with an `md5`, so a changed input reads `unknown`. Reproduced at HEAD. |
| BUG-30 | Low | Low (Functionality) | QA Engineer | `src/pubrun/analysis/diff.py` (`compare_manifests`, `path_split`): a duplicate `PATH` segment reads as `[ORDER CHANGED]`. Reproduced at HEAD. |

## Proposed changes (ordered, validatable)

1. **`src/pubrun/report/crash_diag.py` (E-01, Remediation Risk: Low, Functionality):** a negative top-level exit code is not a signal.
2. **`src/pubrun/capture/git.py`, `src/pubrun/report/reproducibility.py`, docs (E-02, Remediation Risk: Low, Functionality):** both dirty probes exclude pubrun's output directory with one shared pathspec helper.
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

- `tests/test_crash_diag.py`: the E-01 negative-code and positive-code tests.
- `tests/test_config_capture_modes.py` and `tests/test_reproducibility_preflight.py`: the E-02 Git tests and the E-03 dedupe tests.
- `tests/test_diff_regression.py`: the E-04 `PATH` tests.
- E-05: the eight-file `pytest` run, `mypy`, `mypy --platform win32`, and `mypy --platform darwin`.

## Spec / documentation sync

- `docs/manifest.md` (`git.dirty` row) and `docs/configuration.md` (`check_dirty` row): E-02 states that the output directory is excluded.
- No `.spec.md`, schema, CLI option, or config key changes.

## Open questions

None.

## Validation and cross-check (verify before reporting done)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'. Runtime-demonstration reachability rule: for each `V-*` item demanding the software be observed acting (such as a run, a dispatch, or a transition), as distinct from items demanding a diff, a file's content, or a test result, which are reachable by construction, name the code path that produces the observation or the sibling `E-*` that creates it, else the demand is UNDER-SCOPE.

- [ ] V-01 validates E-01
  - Required evidence: Paste the `git diff` hunks for `_eval_signal_abort` and `_eval_timeout`. Paste `pytest` output with exit code `0`, showing the four negative-code cases, the `143` and `139` guards, and the existing subprocess and timeout cases named in E-01 passing.
  - Observed evidence:
  - Result: pending

- [ ] V-02 validates E-02
  - Required evidence: Paste the `git diff` hunks for `dirty_status_args`, `get_git`, `_preflight_source`, `compare_with_current_environment`, and the two documentation rows. Paste `pytest` output with exit code `0`, showing the capture test, the preflight test with its control, and the three existing tests named in E-02 passing.
  - Observed evidence:
  - Result: pending

- [ ] V-03 validates E-03
  - Required evidence: Paste the `git diff` hunk for the dedupe rank in `_preflight_inputs`. Paste `pytest` output with exit code `0`, showing the `mismatch` and `match` dedupe cases and `test_inputs_hash_mismatch_missing_dir_fifo_stat_only_cap_and_asserted` passing.
  - Observed evidence:
  - Result: pending

- [ ] V-04 validates E-04
  - Required evidence: Paste the `git diff` hunk for the `path_split` branch. Paste `pytest` output with exit code `0`, showing both duplicate-segment tests and the four existing `PATH` tests named in E-04 passing.
  - Observed evidence:
  - Result: pending

- [ ] V-05 validates E-05
  - Required evidence: Paste the output and exit code of every E-05 command: the eight-file `pytest` run (exit `0`) and each `mypy` run (`Success: no issues found`).
  - Observed evidence:
  - Result: pending

## Approval and execution gate

- Size assessment: exception
- Cohesion rationale: the plan has 5 E-items but declares 10 Scope-Paths against the 8-path guidance (`IPD-Z603` advisory). `BUG-28` must change the capture side (`capture/git.py`) and the comparison side (`report/reproducibility.py`) together, or recorded and current dirtiness use different definitions and preflight still reports a false mismatch; its two documentation rows describe that one definition. The remaining paths are the four source files' existing test files.

Execution contract (applies once a human approves):
1. **Open questions gate:** All open questions are resolved (zero open questions). This plan has no prerequisite plans.
2. **Scope fence:** Declared scope is the ten paths in `- Scope-Paths:`. If another path must be edited to complete the task correctly, make the edit and justify it with `--scope-reason` at finalization, and acknowledge any declared but unmodified path with `--scope-ack`. If a planned assertion fails because the code behaves differently than this plan states, record the observed behavior in the V-item and report it rather than weakening the test.
3. **Honesty rule:** Paste the actual command output in every `V-*` `Observed evidence:` field. Never claim that tests passed without running them, and report skipped tests as skipped.
4. **Path-scoped commits:** Commit only this plan's changed files with `aw commit d8nsud -- <paths>`. Never use `git add -A`, never commit unrelated files, and never push without an explicit human request.
5. **Lifecycle transition:** After every `E-*` item is `performed`, every `V-*` item is `pass`, and `aw ipd lint --phase pre-transition` passes: in a managed lane, report the completed work and evidence so the runner finalizes the transition; in a direct execution outside a managed lane, run `aw ipd finalize d8nsud`.
