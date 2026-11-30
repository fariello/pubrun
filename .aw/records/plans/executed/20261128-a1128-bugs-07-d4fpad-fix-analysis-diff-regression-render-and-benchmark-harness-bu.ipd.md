# IPD: Fix analysis diff, regression, render, and benchmark harness bugs

- Date: 2026-11-28
- Kind: child
- Concern: bugs
- Scope: whole project (pubrun)
- Scope-Paths: src/pubrun/analysis/diff.py, src/pubrun/analysis/regression.py, src/pubrun/analysis/render.py, src/pubrun/_bench/harness.py, tests/test_cli_diff_bugs.py, tests/test_cli_negative_paths.py, tests/test_bench_command.py
- Item-Dependencies: none
- Status: executed
- Readiness: go-pending-approval
- Review-Depth: standard
- Work-Kind: bug
- Priority: medium
- Set: a1128-bugs
- Order: 7
- Highest E allocated: 05
- Author: Antigravity
- Id: d4fpad

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md`, including requirement 12 (diagrams).

## Workflow history

- 2026-11-30 executed (aw agy run model=Gemini-4-Neon-High): aw agy run self-finalize: d4fpad verified (set a1128-bugs, attempt 1).
- 2026-11-30 approved (aw set): status set to approved
- 2026-11-29 /plan-review (Antigravity / Gemini 4 Neon (High)): APPROVE WITH REVISIONS APPLIED; PR-201, PR-202, PR-203, PR-204, PR-205
- 2026-11-29 to-review (aw set): demoted reviewed -> to-review: gemini-4-neon-low was not good enough gemini-4-neon-high said so.
- 2026-11-29 /plan-review (Claude Opus 5.5): APPROVE WITH REVISIONS APPLIED; PR-001, PR-002, PR-003, PR-004, PR-005, PR-006, PR-007, PR-008, PR-009, PR-010, PR-011
- 2026-11-28 /assess bugs (Antigravity): assessed; proposed 5 changes.

## Goal

Fix six verified correctness defects, recorded as `BUG-42` through `BUG-46b`, in `pubrun diff` (the command that compares two recorded runs) and in `pubrun bench` (the overhead benchmark):

1. `BUG-42`: the benchmark's uncaptured baseline sweep ("Pass 0", meant to run every workload without `pubrun`) runs the five `pubrun`-active `file_read.py` scenarios with `pubrun` imported and tracking, so the baseline is not a `pubrun`-free cost floor.
2. `BUG-43`: when the home directory is `/` (common in containers, CI, and High-Performance Computing (HPC) jobs), benchmark result redaction replaces every `/` in the shared result with `<redacted>`.
3. `BUG-44`: `compare_manifests` splits a hashed or redacted `*_PATH` environment value (for example `[HASHED:sha256:aaa]`) on `:` as if it were a search path.
4. `BUG-45`: `diff_data_files` compares the inode size of a recorded directory (for example 4096 versus 64 bytes on two filesystems) and reports a false content change.
5. `BUG-46a`: the `--table` view of `pubrun diff` truncates values even with `wrap=True`, and a negative `max_length` slices from the end of the value.
6. `BUG-46b`: `_stream_git_patch` gives `git diff` a standard-error pipe that nothing reads, so more than about 64 KiB of `git` warnings blocks `git` and ends in a false "git diff timed out".

```mermaid
flowchart LR
    E1["E-01 _bench/harness.py"] --> F1["_run_baseline_pass (BUG-42), redact_result (BUG-43)"]
    E2["E-02 analysis/diff.py"] --> F2["compare_manifests (BUG-44)"]
    E3["E-03 analysis/regression.py"] --> F3["diff_data_files (BUG-45), _stream_git_patch (BUG-46b)"]
    E4["E-04 analysis/render.py"] --> F4["_render_table, _summarize_change (BUG-46a)"]
    F1 --> T1["tests/test_bench_command.py"]
    F2 --> T2["tests/test_cli_diff_bugs.py"]
    F3 --> T2
    F4 --> T2
    F4 --> T3["tests/test_cli_negative_paths.py"]
    T1 --> E5["E-05 targeted pytest + 3-platform mypy"]
    T2 --> E5
    T3 --> E5
```

## Detailed Implementation Checklist (TODO)

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: write for a modest executor that cannot hold much in its head. Each E-item is one step (one concern, about one file, executable in one focused pass) and its V-item names each unit it covers with its own check; a plan stays at about 5 E-items and 8 work Scope-Paths, else split it into more child plans (guidance, `IPD-Z603`). Accepted execution states: blocked, failed, pending, performed; terminal gate demands 'performed'.

### Task group 1: Benchmark Pass 0 baseline isolation and `HOME="/"` redaction guard

- [x] E-01 Fix `_run_baseline_pass` and `redact_result` in `src/pubrun/_bench/harness.py` (`BUG-42`, `BUG-43`), and add regression tests in `tests/test_bench_command.py`.
  - Depends on: none
  - Expected outcome:
    - `_run_baseline_pass` (`harness.py`:381): after the loop that copies `scn.env` into `env` (line 401), if `"PUBRUN_BENCH_FILE_MODE"` is in `env`, set it to `"baseline"`. `file_read.py` imports `pubrun` in every other mode (`workloads/file_read.py` `_read_once`), and it is the only workload that does. Leave every other `scn.env` key unchanged, so `PUBRUN_BENCH_IO_TARGET` stays as the existing `benchmarks/test_benchmarks.py` env-isolation test expects.
    - `redact_result` (`harness.py`:715): filter every home-path candidate (including `os.path.realpath(home)` and any Windows slash variant if sibling plan `386ej4` E-01 has already landed) by stripping trailing `/` and `\` and accepting the result as a needle only if it is not empty, not `~`, `/`, or `\`, not a bare drive such as `C:`, and at least 3 characters long. This is the same rule as `_clean_home_dir_candidates` in `src/pubrun/bundle/share_safety.py`:713; copy the rule into the harness rather than importing a private helper from another subsystem. The username and hostname needles are unchanged.
    - New test, Pass 0 environment: monkeypatch `pubrun._bench.harness._time_once` with a function that records `(cwd.name, dict(env))` and returns `0.001`, then call `h._run_baseline_pass(iterations=1, warmup=0, workdir=tmp_path)`. For each of the six `file_read.py` scenarios (`hotpath-open-baseline`, `hotpath-open-stat`, `hotpath-open-hash-stream`, `hotpath-open-hash-fallback`, `hotpath-register-stat`, `hotpath-register-hash`), the recorded `PUBRUN_BENCH_FILE_MODE` is `"baseline"`.
    - New test, Pass 0 behavior: run `src/pubrun/_bench/workloads/file_read.py` with `sys.executable` in a fresh `tmp_path` directory, using the environment recorded for `hotpath-open-stat` plus `PUBRUN_BENCH_FILE_BYTES=1024`. It exits `0`, and `tmp_path` contains no `runs/pubrun-*` directory. A review probe showed that the same command with `PUBRUN_BENCH_FILE_MODE=open-stat` creates `runs/pubrun-file_read-*`.
    - New test, redaction: monkeypatch `os.path.expanduser` to return `"/"`, `getpass.getuser` to return `"benchuser"`, and `platform.node` to return `"localhost"`. Patching `expanduser` instead of setting `HOME` keeps the test valid on Windows, where `expanduser` reads `USERPROFILE`. `redact_result({"machine": {"os_version": "Linux 6.1 x86_64/GNU", "slurm": {"partition": "gpu/a100"}}, "skipped": {"x": "needs /dev/shm"}})` keeps all three strings unchanged. A review probe at HEAD showed `x86_64<redacted>GNU`, `gpu<redacted>a100`, and `needs <redacted>dev<redacted>shm`. Repeat with `expanduser` returning `"C:\\"` and then `"C:"`, adding the value `"C:\\tmp\\x"`, which also stays unchanged (a review probe at HEAD gave `"<redacted>tmp\\x"` and `"<redacted>\\tmp\\x"`).
    - New test, redaction still works: with `expanduser` returning `"/opt/benchhome/"`, a value `"/opt/benchhome/project"` becomes `"<redacted>/project"`. The needle is `/opt/benchhome` after the trailing `/` is stripped; at HEAD, with the slash kept in the needle, the probe gave `"<redacted>project"`.
  - Execution state: performed

### Task group 2: Guard hashed and redacted `*_PATH` sentinels in `compare_manifests`

- [x] E-02 Fix `compare_manifests` in `src/pubrun/analysis/diff.py` (`BUG-44`) so a hashed or redacted value is never split as a path list, and add regression tests in `tests/test_cli_diff_bugs.py`.
  - Depends on: none
  - Expected outcome:
    - `_normalize_manifest` (`diff.py`:164) turns a hashed environment value into `[HASHED:<algorithm>:<value>]`, `[HASHED:<value>]`, or `[HASHED]`, and a redacted one into `[REDACTED]` (lines 195-201). Add a small helper that returns `True` for exactly these forms, and take the `path_split` branch (line 465) only when neither `val_a` nor `val_b` is one of them. Otherwise the change falls through to the `"standard"` branch.
    - New tests in `TestDiffEngine`, using the file's `_env_manifest` helper, with `"host": {"os_name": "Linux"}` on both manifests so the separator is `:` on every platform:
      - Hashed `SSL_KEY_PATH` `aaa` versus `bbb`: `{"type": "standard", "old": "[HASHED:sha256:aaa]", "new": "[HASHED:sha256:bbb]"}`. At HEAD this is a `path_split` with `added == ["bbb]"]`.
      - Plain `"/a:/b"` versus redacted: `{"type": "standard", "old": "/a:/b", "new": "[REDACTED]"}`.
      - Plain `"/a:/b"` versus hashed `ccc`: type `"standard"`. At HEAD `added` is `["[HASHED", "ccc]", "sha256"]`.
      - Plain `PATH` `"/x:/y"` versus `"/x:/new:/y"` is still a `path_split` with `added == ["/new"]`.
  - Execution state: performed

### Task group 3: Directory sizes in `diff_data_files` and the unread `stderr` pipe in `_stream_git_patch`

- [x] E-03 Fix `diff_data_files` and `_stream_git_patch` in `src/pubrun/analysis/regression.py` (`BUG-45`, `BUG-46b`), and add regression tests in `tests/test_cli_diff_bugs.py`.
  - Depends on: none
  - Expected outcome:
    - Add `_extract_effective_size_bytes(rec)`. For a directory record (`rec.get("entry_type") == "directory"`, `rec.get("is_dir") is True`, or `rec["directory_fingerprint"]` is a dict) it returns `_nonneg_finite_size(directory_fingerprint["total_size_bytes"])`, or `None` when there is no fingerprint. For any other record it returns `_nonneg_finite_size(rec.get("size_bytes"))`. Use it in all four places `diff_data_files` reads `size_bytes` (lines 500, 515, 528, 529), so added, removed, and changed directory rows show the dataset size and not the inode size. A directory recorded without a fingerprint (for example at `stat` level) then has no displayed size and no size-based content change.
    - `_stream_git_patch` (line 1107): pass `stderr=subprocess.DEVNULL` to `subprocess.Popen` (line 1157). Nothing reads this pipe. The `--numstat` call (line 1387) uses `subprocess.run`, which drains both pipes and reads `res.stderr` for its error message, so leave it unchanged.
    - New tests for `diff_data_files`. Each directory record has `entry_type: "directory"` and no digest, because the size comparison is only used when the two records lack a digest of the same algorithm (lines 531-538):
      - `size_bytes` 4096 versus 64 and `directory_fingerprint.total_size_bytes` 100 on both: `content_changed == []`. At HEAD it lists the directory with sizes 4096 and 64.
      - `total_size_bytes` 100 versus 200: one `content_changed` entry with `old_size_bytes == 100` and `new_size_bytes == 200`.
      - `size_bytes` 4096 versus 64 and no `directory_fingerprint`: `content_changed == []`.
      - A directory only in the second manifest with `size_bytes` 4096 and `total_size_bytes` 5000: its `added` entry has `size_bytes == 5000`.
      - A regular file with `size_bytes` 10 versus 20 and no digest is still in `content_changed`.
    - New test for `_stream_git_patch`: monkeypatch `subprocess.Popen` with a wrapper that ignores the `git` command and starts `[sys.executable, "-c", <code>]` with the same keyword arguments, where `<code>` writes 200,000 bytes to standard error, flushes, then writes `b"diff --git a/x b/x\n+line\n"` with `sys.stdout.buffer.write` (binary, so Windows adds no `\r`). Call `regression._stream_git_patch(".", "a", "b", None, time.monotonic() + 10, 100, 10000)`. It returns `("diff --git a/x b/x\n+line\n", False, None)` in under 5 seconds. A review probe returned `('', False, 'git diff timed out')` after the full 3-second deadline at HEAD, and the expected tuple in 0.03 seconds with `stderr=subprocess.DEVNULL`.
  - Execution state: performed

### Task group 4: Honor `wrap=True` and clamp a negative `max_length` in the table view

- [x] E-04 Fix `_summarize_change` and `_render_table` in `src/pubrun/analysis/render.py` (`BUG-46a`), update the CLI table truncation test in `tests/test_cli_negative_paths.py`, and add regression tests in `tests/test_cli_diff_bugs.py`.
  - Depends on: none
  - Expected outcome:
    - `_summarize_change` (`render.py`:728) adds an optional `wrap: bool = False` parameter so existing two-argument callers (such as `tests/test_render.py::test_summarize_change_truncation_and_empty_list_diff`) continue to work unchanged. `_render_table` (line 769) passes `wrap=wrap` to it and uses `wrap` in its inner `_cell` (line 777). With `wrap=True`, no cell is truncated, including the `PATH` and `list` summary cells. With `wrap=False`, the limit is `max(0, max_length)`, and the result keeps the existing `" ..."` suffix.
    - The default configuration sets `[diff].wrap = true` (`src/pubrun/resources/default.toml`:645), and `pubrun diff` passes it to `print_diff` (`src/pubrun/__main__.py`:1163). So after this fix `pubrun diff --table` stops truncating long values unless `--no-wrap` is given. This matches `print_diff`'s docstring ("ignored when wrap=True") and `docs/cli.md`'s `--wrap` / `--no-wrap` row, so no documentation changes.
    - Update `tests/test_cli_negative_paths.py::test_diff_table_and_max_length` (lines 231-237): that test previously ran `pubrun diff ... --table --max-length 5` without `--no-wrap` and relied on `BUG-46a` (`_render_table` ignoring default `wrap=True`). Pass `--no-wrap` for the truncation assertions (`["~", "python.version", "3.11.", "..."]` and `["~", "invocation.argv", "list", "..."]`), matching `test_diff_max_length_wrap_and_no_wrap` directly below it, and also assert that `--table --max-length 5` without `--no-wrap` keeps the untruncated rows (`["~", "python.version", "3.11.1", "->", "3.12.0"]`).
    - New tests in `TestRender` (`tests/test_cli_diff_bugs.py`), using a report with `added {"k_add": "v" * 50}` and a standard modification `m` from `"o" * 30` to `"n" * 30`:
      - `print_diff(rep, no_color=True, table=True, wrap=True, max_length=10)`: the output contains `"v" * 50` and `"o" * 30 + "  ->  " + "n" * 30`, and no `" ..."`. At HEAD both are cut to 10 characters.
      - `print_diff(rep, no_color=True, table=True, max_length=-3)`: the output does not contain `"v" * 47` (at HEAD it does, because `s[:-3]` keeps all but three characters), and each detail cell is `" ..."` after the column padding.
      - A `path_split` modification with `wrap=True, max_length=3` shows the full `PATH +1` cell.
    - The existing `test_table_truncates_added_removed_same` (which leaves `wrap` at its default `False`) and `tests/test_render.py::test_summarize_change_truncation_and_empty_list_diff` still pass.
  - Execution state: performed

### Task group 5: Subsystem validation

- [x] E-05 Run the targeted test files and three-platform `mypy` for the changed modules.
  - Depends on: E-01, E-02, E-03, E-04
  - Expected outcome: All commands exit `0`:
    - `python -m pytest tests/test_cli_diff_bugs.py tests/test_cli_negative_paths.py tests/test_diff_regression.py tests/test_diff_usability.py tests/test_render.py tests/test_bench_command.py tests/test_benchmark_intake_bugs.py tests/test_sample_hash_and_dir_consumers.py benchmarks/test_benchmarks.py -m "not slow" -p randomly -o cache_dir=/tmp/pytest_cache_d4fpad`. `tests/test_benchmark_intake_bugs.py` calls `redact_result`, `benchmarks/test_benchmarks.py` checks the Pass 0 environment, and `tests/test_cli_negative_paths.py` exercises `pubrun diff --table`, so all three run here.
    - `mypy`, `mypy --platform win32`, and `mypy --platform darwin` (each with no path arguments, checking `src/pubrun` as set in `pyproject.toml` `[tool.mypy].files`, matching `.github/workflows/ci.yml`). All three platforms passed on `src/pubrun/analysis/` and `src/pubrun/_bench/` at review time.
  - Execution state: performed

## Project conventions discovered (Step 0)

- `src/pubrun/_bench/harness.py` is tested by `tests/test_bench_command.py`, `tests/test_benchmark_intake_bugs.py`, and `benchmarks/test_benchmarks.py` (the last through the `benchmarks/harness.py` shim, with a `slow` marker on runs of the full harness). The CI `extra-suites` job runs `benchmarks/test_*.py`.
- `src/pubrun/bundle/share_safety.py` `_clean_home_dir_candidates` (line 713) defines the degenerate home values to reject: empty, `~`, `/`, `\`, a redaction marker, a bare drive root, and anything shorter than 3 characters.
- `pyproject.toml` sets `addopts = "-p no:randomly"`. CI adds `-p randomly`, so new tests must not depend on order.
- `AGENTS.md` forbids tests that read production source. Every new test above calls the code and asserts on its return value, its output, its files, or its exit code.
- The main CI test job runs on Ubuntu, Windows, and macOS. The tests above are made platform-independent: E-01 patches `os.path.expanduser`, E-02 sets `host.os_name`, and E-03 starts its child with `sys.executable`.
- Plan `av9iix` (Set `a1128-edge`, `to-review`) also proposes `stderr=subprocess.DEVNULL` in `_stream_git_patch` (its E-02) and the same `wrap` and `max_length` fix in `_render_table` and `_summarize_change` (its E-03). It also maps the `"suppressed"` and `"unavailable"` environment representations to new markers in `_normalize_manifest` (its E-01). If `av9iix` has executed first, do not apply its fix a second time: confirm the behavior with the tests above, add only the tests that are missing, and record that in the V-item evidence. If `av9iix` added new bracketed markers, add them to the E-02 sentinel helper.
- Plan `386ej4` (Set `a1128-edge`, Order 9, `to-review`, E-01) also edits `src/pubrun/_bench/harness.py::redact_result` to add `os.path.realpath(home)` (and its POSIX-slash Windows variant) to `needles`. If `386ej4` has executed first, keep its `realpath` needles intact and apply the E-01 degenerate-home filter to every home candidate so `realpath("/")` or a symlink resolving to `/` cannot reintroduce `BUG-43`.

## Findings

| ID | Severity | Remediation Risk (Axis) | Persona | Symbol & Summary |
|---|---|---|---|---|
| BUG-42 | High | Low (Functionality) | QA / Performance | `src/pubrun/_bench/harness.py` (`_run_baseline_pass`): copies `scn.env` unchanged, including a `PUBRUN_BENCH_FILE_MODE` other than `"baseline"`, so the five `pubrun`-active `file_read.py` scenarios import `pubrun` and track a run during Pass 0 (`"uncaptured": True`). |
| BUG-43 | High | Low (Functionality) | QA Engineer | `src/pubrun/_bench/harness.py` (`redact_result`): accepts `HOME="/"` as a path needle and replaces every `/` in the benchmark JSON with `<redacted>`. |
| BUG-44 | High | Low (Functionality) | QA Engineer | `src/pubrun/analysis/diff.py` (`compare_manifests`): takes the `path_split` branch for a `*_PATH` environment variable whose normalized value is `[HASHED:sha256:...]` or `[REDACTED]`, splitting the marker on `:` into false path entries. |
| BUG-45 | High | Low (Functionality) | Data Integrity | `src/pubrun/analysis/regression.py` (`diff_data_files`): reads a directory's `size_bytes` (its inode size, for example 4096 versus 64) instead of `directory_fingerprint.total_size_bytes`, producing false content changes between filesystems and wrong displayed dataset sizes. |
| BUG-46a | Medium | Low (Functionality) | Software Engineer | `src/pubrun/analysis/render.py` (`_render_table`, `_summarize_change`): ignores `wrap=True`, and a negative `max_length` slices from the end of the value. |
| BUG-46b | Medium | Low (Functionality) | Software Engineer | `src/pubrun/analysis/regression.py` (`_stream_git_patch`): opens `stderr=subprocess.PIPE` and never reads it, so more than about 64 KiB of `git` standard error blocks `git diff` until the deadline. |

## Proposed changes (ordered, validatable)

1. **`src/pubrun/_bench/harness.py` (Remediation Risk: Low, Functionality):** E-01 forces `PUBRUN_BENCH_FILE_MODE="baseline"` in Pass 0 and rejects degenerate home needles in `redact_result`.
2. **`src/pubrun/analysis/diff.py` (Remediation Risk: Low, Functionality):** E-02 keeps hashed and redacted markers out of the `path_split` branch.
3. **`src/pubrun/analysis/regression.py` (Remediation Risk: Low, Functionality):** E-03 adds `_extract_effective_size_bytes` for directory records and sends `git diff` standard error to `subprocess.DEVNULL`.
4. **`src/pubrun/analysis/render.py` (Remediation Risk: Low, Functionality):** E-04 passes `wrap` through the table view and clamps `max_length` at `0`.

## Deferred / out of scope (with reason)

- `CHANGELOG.md` is not edited here.
  - Carrier-Declined: the release-notes workflow drafts changelog entries from the executed changes at release time.
- Escape-sequence sanitizing of table cells, `None` buckets in `_render_inline`, and the other `diff.py` and `regression.py` edge cases belong to `av9iix`, not this plan.
  - Carrier: av9iix

## Scope check

- Over-scope: none.
- Under-scope: none. `tests/test_benchmark_intake_bugs.py` and `benchmarks/test_benchmarks.py` exercise changed functions, so E-05 runs them; they are not edited.

## Required tests / validation

- The new tests are listed in E-01 through E-04. Each one fails at HEAD and passes after its fix, as shown by the review probes quoted there.
- E-05 runs the targeted test command and the three `mypy` platform checks that close the plan.
- CI matrix: `AGENTS.md` requires the full CI matrix for behavior that varies by OS. `redact_result` handles Windows drive roots, so this plan qualifies. The executor must not push without an explicit human request. If the human has directed a push, push and wait for green CI before finalizing. Otherwise record in V-05 that the CI matrix has not run.

## Spec / documentation sync

No documentation changes. The fixes restore documented behavior: `print_diff`'s docstring and `docs/cli.md` (`--wrap` / `--no-wrap`, `--max-length N`) for the table view, and `docs/performance.md` and `benchmarks/README.md` ("one uncaptured baseline pass (pubrun absent)") for Pass 0. No CLI flag, configuration key, or manifest schema changes.

## Open questions

None.

## Validation and cross-check (verify before reporting done)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'. Runtime-demonstration reachability rule: for each `V-*` item demanding the software be observed acting (such as a run, a dispatch, or a transition), as distinct from items demanding a diff, a file's content, or a test result, which are reachable by construction, name the code path that produces the observation or the sibling `E-*` that creates it, else the demand is UNDER-SCOPE.

- [x] V-01 validates E-01
  - Required evidence: Paste the `git diff src/pubrun/_bench/harness.py` hunks for `_run_baseline_pass` and `redact_result`. Paste `python -m pytest tests/test_bench_command.py -v -p randomly -o cache_dir=/tmp/pytest_cache_d4fpad` output with exit code `0`, showing each new test passing: the Pass 0 environment for all six `file_read.py` scenarios, the real `file_read.py` child leaving no `runs/pubrun-*` directory, the `"/"`, `"C:\\"`, and `"C:"` home cases, and the `/opt/benchhome/` case still redacted.
  - Observed evidence:
    - Sibling plan `386ej4` has not executed yet (still in `pending/`).
    - `git diff src/pubrun/_bench/harness.py`:
      ```diff
      @@ -400,6 +400,9 @@ def _run_baseline_pass(iterations: int, warmup: int, workdir: Path) -> Dict[str,
               env = _child_env_with_checkout_src()
               for k, v in getattr(scn, "env", {}).items():
                   env[k] = v
      +        # Force file_read.py into its pubrun-free baseline mode during Pass 0.
      +        if "PUBRUN_BENCH_FILE_MODE" in env:
      +            env["PUBRUN_BENCH_FILE_MODE"] = "baseline"
               argv = [sys.executable, str(workload_path)]
      @@ -712,6 +715,22 @@ def _scrub_pii_substrings(obj: Any, needles: Sequence[str]) -> Any:
           return _walk(obj)


      +def _clean_home_needle(raw: str) -> Optional[str]:
      +    """Normalize a home path into a safe redaction needle, rejecting degenerate roots."""
      +    if not isinstance(raw, str):
      +        return None
      +    cleaned = raw.rstrip("/\\")
      +    if (
      +        not cleaned
      +        or cleaned in ("~", "/", "\\", _REDACTED)
      +        or len(cleaned) < 3
      +    ):
      +        return None
      +    if len(cleaned) == 2 and cleaned[1] == ":" and cleaned[0].isalpha():
      +        return None
      +    return cleaned
      +
      +
       def redact_result(result: Dict[str, Any]) -> Dict[str, Any]:
      @@ -731,8 +750,8 @@ def redact_result(result: Dict[str, Any]) -> Dict[str, Any]:
                       slurm[key] = _REDACTED
           needles: List[str] = []
           try:
      -        home = os.path.expanduser("~")
      -        if home and home != "~":
      +        home = _clean_home_needle(os.path.expanduser("~"))
      +        if home:
                   needles.append(home)
           except Exception:
               pass
      ```
    - `python -m pytest tests/test_bench_command.py -v -p randomly -o cache_dir=/tmp/pytest_cache_d4fpad` (exit code `0`, `--randomly-seed=1814564740`):
      ```text
      collected 103 items
      ...
      tests/test_bench_command.py::TestRedaction::test_redaction_preserves_analysis_fields PASSED [ 52%]
      tests/test_bench_command.py::TestRedaction::test_redaction_ignores_degenerate_home_roots[/] PASSED [ 53%]
      tests/test_bench_command.py::TestRedaction::test_redaction_ignores_degenerate_home_roots[C:] PASSED [ 54%]
      tests/test_bench_command.py::TestRedaction::test_redaction_ignores_degenerate_home_roots[C:\\] PASSED [ 55%]
      tests/test_bench_command.py::TestRedaction::test_redaction_does_not_mutate_input PASSED [ 56%]
      tests/test_bench_command.py::TestRedaction::test_redaction_of_schema5_shape_removes_all_pii PASSED [ 57%]
      tests/test_bench_command.py::TestRedaction::test_redaction_removes_all_pii PASSED [ 58%]
      tests/test_bench_command.py::TestRedaction::test_redaction_strips_trailing_slash_from_home_needle PASSED [ 59%]
      ...
      tests/test_bench_command.py::TestBaselinePassIsolation::test_baseline_pass_forces_file_read_mode_to_baseline PASSED [ 93%]
      tests/test_bench_command.py::TestBaselinePassIsolation::test_baseline_pass_file_read_child_creates_no_pubrun_run_dir PASSED [ 94%]
      ...
      ======================= 103 passed in 151.66s (0:02:31) ========================
      EXIT_V01=0
      ```
  - Result: pass

- [x] V-02 validates E-02
  - Required evidence: Paste the `git diff src/pubrun/analysis/diff.py` hunk. Paste `python -m pytest tests/test_cli_diff_bugs.py -v -p randomly -k TestDiffEngine -o cache_dir=/tmp/pytest_cache_d4fpad` output with exit code `0`, showing the hashed-versus-hashed, plain-versus-redacted, and plain-versus-hashed `SSL_KEY_PATH` cases and the plain `PATH` case passing.
  - Observed evidence:
    - Sibling plan `av9iix` has not executed yet (still in `pending/`).
    - `git diff src/pubrun/analysis/diff.py`:
      ```diff
      @@ -149,6 +149,15 @@ def _is_path_var(key_path: str) -> bool:
           return "PATH" in key_path[len(prefix):].upper()


      +def _is_protected_env_marker(val: Any) -> bool:
      +    """Return True for hashed or redacted sentinel strings produced by ``_normalize_manifest``."""
      +    if not isinstance(val, str):
      +        return False
      +    if val in ("[REDACTED]", "[HASHED]"):
      +        return True
      +    return val.startswith("[HASHED:") and val.endswith("]") and len(val) > len("[HASHED:]")
      +
      +
       def _format_epoch(ts: float, include_float: bool) -> str:
      @@ -461,8 +470,15 @@ def compare_manifests(raw_a: Dict[str, Any], raw_b: Dict[str, Any], ignores: Opt
                           "old": val_a,
                           "new": val_b
                       }
      -            # PATH-style variable: split on each manifest's inferred OS path separator
      -            elif _is_path_var(k) and isinstance(val_a, str) and isinstance(val_b, str):
      +            # PATH-style variable: split on each manifest's inferred OS path separator,
      +            # unless either side is a hashed or redacted sentinel marker.
      +            elif (
      +                _is_path_var(k)
      +                and isinstance(val_a, str)
      +                and isinstance(val_b, str)
      +                and not _is_protected_env_marker(val_a)
      +                and not _is_protected_env_marker(val_b)
      +            ):
      ```
    - `python -m pytest tests/test_cli_diff_bugs.py -v -p randomly -k TestDiffEngine -o cache_dir=/tmp/pytest_cache_d4fpad` (exit code `0`, `--randomly-seed=3735433734`):
      ```text
      collected 70 items / 54 deselected / 16 selected

      tests/test_cli_diff_bugs.py::TestDiffEngine::test_ignore_with_trailing_dot_and_wildcard PASSED [  6%]
      tests/test_cli_diff_bugs.py::TestDiffEngine::test_hashed_and_redacted_path_env_vars_are_standard_diffs PASSED [ 12%]
      tests/test_cli_diff_bugs.py::TestDiffEngine::test_reordered_path_records_order_changed PASSED [ 18%]
      tests/test_cli_diff_bugs.py::TestDiffEngine::test_env_path_vars_split[environment.LD_LIBRARY_PATH] PASSED [ 25%]
      tests/test_cli_diff_bugs.py::TestDiffEngine::test_non_env_path_fields_are_scalar[invocation.script.real_path] PASSED [ 31%]
      tests/test_cli_diff_bugs.py::TestDiffEngine::test_env_path_vars_split[environment.PythonPath] PASSED [ 37%]
      tests/test_cli_diff_bugs.py::TestDiffEngine::test_changed_hash_value_is_modified PASSED [ 43%]
      tests/test_cli_diff_bugs.py::TestDiffEngine::test_script_path_change_is_standard_diff PASSED [ 50%]
      tests/test_cli_diff_bugs.py::TestDiffEngine::test_ignore_respects_dot_boundary PASSED [ 56%]
      tests/test_cli_diff_bugs.py::TestDiffEngine::test_non_env_path_fields_are_scalar[invocation.script.path] PASSED [ 62%]
      tests/test_cli_diff_bugs.py::TestDiffEngine::test_path_add_without_reorder PASSED [ 68%]
      tests/test_cli_diff_bugs.py::TestDiffEngine::test_non_env_path_fields_are_scalar[filesystem.run_dir.path] PASSED [ 75%]
      tests/test_cli_diff_bugs.py::TestDiffEngine::test_identical_hashes_are_same PASSED [ 81%]
      tests/test_cli_diff_bugs.py::TestDiffEngine::test_non_env_path_fields_are_scalar[data_files.inputs.0.path] PASSED [ 87%]
      tests/test_cli_diff_bugs.py::TestDiffEngine::test_hashed_and_redacted_differ_from_empty_plain PASSED [ 93%]
      tests/test_cli_diff_bugs.py::TestDiffEngine::test_env_path_vars_split[environment.PATH] PASSED [100%]

      ====================== 16 passed, 54 deselected in 0.22s =======================
      EXIT_V02=0
      ```
  - Result: pass

- [x] V-03 validates E-03
  - Required evidence: Paste the `git diff src/pubrun/analysis/regression.py` hunks, including the `Popen` call with `stderr=subprocess.DEVNULL`. Paste `python -m pytest tests/test_cli_diff_bugs.py tests/test_diff_regression.py -v -p randomly -o cache_dir=/tmp/pytest_cache_d4fpad` output with exit code `0`, showing the five `diff_data_files` cases and the 200,000-byte standard-error `_stream_git_patch` case passing, with the reported duration of that case.
  - Observed evidence:
    - `git diff src/pubrun/analysis/regression.py`:
      ```diff
      @@ -430,6 +430,26 @@ def _extract_canonical_digest(rec: Dict[str, Any]) -> Optional[Tuple[str, str]]:
           return None


      +def _extract_effective_size_bytes(rec: Dict[str, Any]) -> Optional[Union[int, float]]:
      +    """Return the effective byte size of a ``data_files`` record.
      +
      +    For directory records, use ``directory_fingerprint.total_size_bytes`` rather
      +    than the filesystem-dependent inode ``size_bytes``, returning ``None`` when
      +    no fingerprint is present.
      +    """
      +    fp = rec.get("directory_fingerprint")
      +    is_dir_rec = (
      +        rec.get("entry_type") == "directory"
      +        or rec.get("is_dir") is True
      +        or isinstance(fp, dict)
      +    )
      +    if is_dir_rec:
      +        if isinstance(fp, dict):
      +            return _nonneg_finite_size(fp.get("total_size_bytes"))
      +        return None
      +    return _nonneg_finite_size(rec.get("size_bytes"))
      +
      +
       def _format_digest_prefix(digest_pair: Optional[Tuple[str, str]]) -> Optional[str]:
      @@ -497,7 +517,7 @@ def diff_data_files(
                           "role": role,
                           "path": path,
                           "badge": _classify_file_record(rec_b),
      -                    "size_bytes": _nonneg_finite_size(rec_b.get("size_bytes")),
      +                    "size_bytes": _extract_effective_size_bytes(rec_b),
                           "digest_prefix": _format_digest_prefix(dig_b),
                           "label": label_b,
                       }
      @@ -512,7 +532,7 @@ def diff_data_files(
                           "role": role,
                           "path": path,
                           "badge": _classify_file_record(rec_a),
      -                    "size_bytes": _nonneg_finite_size(rec_a.get("size_bytes")),
      +                    "size_bytes": _extract_effective_size_bytes(rec_a),
                           "digest_prefix": _format_digest_prefix(dig_a),
                           "label": label_a,
                       }
      @@ -525,8 +545,8 @@ def diff_data_files(
               alg_a = dig_a[0] if dig_a is not None else None
               alg_b = dig_b[0] if dig_b is not None else None

      -        size_a = _nonneg_finite_size(rec_a.get("size_bytes"))
      -        size_b = _nonneg_finite_size(rec_b.get("size_bytes"))
      +        size_a = _extract_effective_size_bytes(rec_a)
      +        size_b = _extract_effective_size_bytes(rec_b)
      @@ -1154,7 +1174,7 @@ def _stream_git_patch(
                       shell=False,
                       stdin=subprocess.DEVNULL,
                       stdout=subprocess.PIPE,
      -                stderr=subprocess.PIPE,
      +                stderr=subprocess.DEVNULL,
                       env=env,
                   )
      ```
    - `python -m pytest tests/test_cli_diff_bugs.py tests/test_diff_regression.py -v -p randomly --durations=0 -o cache_dir=/tmp/pytest_cache_d4fpad` (exit code `0`, `--randomly-seed=513460980`):
      ```text
      collected 92 items
      ...
      tests/test_cli_diff_bugs.py::TestRegressionDataFilesAndGitPatch::test_stream_git_patch_does_not_deadlock_on_large_stderr PASSED [ 73%]
      tests/test_cli_diff_bugs.py::TestRegressionDataFilesAndGitPatch::test_diff_data_files_uses_directory_fingerprint_total_size PASSED [ 75%]
      ...
      ============================== slowest durations ===============================
      ...
      0.02s call     tests/test_cli_diff_bugs.py::TestRegressionDataFilesAndGitPatch::test_stream_git_patch_does_not_deadlock_on_large_stderr
      ...
      ============================== 92 passed in 4.23s ==============================
      EXIT_V03=0
      ```
  - Result: pass

- [x] V-04 validates E-04
  - Required evidence: Paste the `git diff src/pubrun/analysis/render.py tests/test_cli_negative_paths.py` hunks showing `wrap: bool = False` on `_summarize_change`, `wrap` handling and `max(0, max_length)` clamping in `_render_table`, and `--no-wrap` plus the untruncated default check in `test_diff_table_and_max_length`. Paste `python -m pytest tests/test_cli_diff_bugs.py tests/test_cli_negative_paths.py tests/test_render.py -v -p randomly -o cache_dir=/tmp/pytest_cache_d4fpad` output with exit code `0`, showing the `wrap=True`, negative `max_length`, and `PATH` cell cases passing, `test_diff_table_and_max_length` passing, and `test_table_truncates_added_removed_same` plus `test_summarize_change_truncation_and_empty_list_diff` still passing.
  - Observed evidence:
    - `git diff src/pubrun/analysis/render.py tests/test_cli_negative_paths.py`:
      ```diff
      --- a/src/pubrun/analysis/render.py
      +++ b/src/pubrun/analysis/render.py
      @@ -725,7 +725,17 @@ def _render_inline(diff_report: Dict[str, Any], use_color: bool, max_length: int
                   print(f"= {k}: {_fmt(v, max_length, wrap)}")


      -def _summarize_change(mod: Dict[str, Any], max_length: int) -> str:
      +def _truncate_table_cell(text: str, max_length: int, wrap: bool) -> str:
      +    """Truncate a table cell unless ``wrap=True``, clamping negative limits at zero."""
      +    if wrap:
      +        return text
      +    limit = max(0, max_length)
      +    if len(text) > limit:
      +        return text[:limit] + " ..."
      +    return text
      +
      +
      +def _summarize_change(mod: Dict[str, Any], max_length: int, wrap: bool = False) -> str:
      @@ -741,9 +751,7 @@ def _summarize_change(mod: Dict[str, Any], max_length: int) -> str:
               cell = (f"PATH {' '.join(bits)}" if bits else "PATH changed") + note_suffix
      -        if len(cell) > max_length:
      -            cell = cell[:max_length] + " ..."
      -        return cell
      +        return _truncate_table_cell(cell, max_length, wrap)
      @@ -755,15 +763,11 @@ def _summarize_change(mod: Dict[str, Any], max_length: int) -> str:
               cell = (f"list [{', '.join(parts)}]" if parts else "list changed") + note_suffix
      -        if len(cell) > max_length:
      -            cell = cell[:max_length] + " ..."
      -        return cell
      +        return _truncate_table_cell(cell, max_length, wrap)
           old = str(mod.get("old", ""))
           new = str(mod.get("new", ""))
           cell = f"{old}  ->  {new}{note_suffix}"
      -    if len(cell) > max_length:
      -        cell = cell[:max_length] + " ..."
      -    return cell
      +    return _truncate_table_cell(cell, max_length, wrap)
      @@ -775,10 +779,7 @@ def _render_table(diff_report: Dict[str, Any], use_color: bool, max_length: int
           def _cell(v: Any) -> str:
      -        s = str(v)
      -        if len(s) > max_length:
      -            s = s[:max_length] + " ..."
      -        return s
      +        return _truncate_table_cell(str(v), max_length, wrap)
      @@ -786,7 +787,7 @@ def _render_table(diff_report: Dict[str, Any], use_color: bool, max_length: int
           for k, mod in sorted(diff_report.get("modified", {}).items()):
      -        rows.append(("~", yel, k, _summarize_change(mod, max_length)))
      +        rows.append(("~", yel, k, _summarize_change(mod, max_length, wrap=wrap)))
      --- a/tests/test_cli_negative_paths.py
      +++ b/tests/test_cli_negative_paths.py
      @@ -229,13 +229,36 @@ class TestDiffFlags:
               res_trunc = run_pubrun(
      -            "diff", dir_a, dir_b, "--table", "--max-length", "5", cwd=str(tmp_path), env=_CLI_ENV
      +            "diff", dir_a, dir_b, "--table", "--max-length", "5", "--no-wrap", cwd=str(tmp_path), env=_CLI_ENV,
               )
               assert res_trunc.returncode == 0
               rows_trunc = [line.split() for line in res_trunc.stdout.splitlines()]
               assert ["~", "python.version", "3.11.", "..."] in rows_trunc
               assert ["~", "invocation.argv", "list", "..."] in rows_trunc
      +
      +        res_wrap = run_pubrun(
      +            "diff", dir_a, dir_b, "--table", "--max-length", "5", cwd=str(tmp_path), env=_CLI_ENV,
      +        )
      +        assert res_wrap.returncode == 0
      +        rows_wrap = [line.split() for line in res_wrap.stdout.splitlines()]
      +        assert ["~", "python.version", "3.11.1", "->", "3.12.0"] in rows_wrap
      +        assert ["~", "invocation.argv", "list", "[+1,", "-1]"] in rows_wrap
      ```
    - `python -m pytest tests/test_cli_diff_bugs.py tests/test_cli_negative_paths.py tests/test_render.py -v -p randomly -o cache_dir=/tmp/pytest_cache_d4fpad` (exit code `0`, `--randomly-seed=3455485680`):
      ```text
      collected 147 items
      ...
      tests/test_cli_diff_bugs.py::TestRender::test_table_negative_max_length_clamps_to_zero PASSED [ 22%]
      tests/test_cli_diff_bugs.py::TestRender::test_table_truncates_added_removed_same PASSED [ 25%]
      tests/test_cli_diff_bugs.py::TestRender::test_table_wrap_true_preserves_full_cells_and_path_summary PASSED [ 27%]
      ...
      tests/test_render.py::TestRenderTableAndSummarize::test_summarize_change_truncation_and_empty_list_diff PASSED [ 51%]
      ...
      tests/test_cli_negative_paths.py::TestDiffFlags::test_diff_table_and_max_length PASSED [ 74%]
      ...
      ============================= 147 passed in 13.74s =============================
      EXIT_V04=0
      ```
  - Result: pass

- [x] V-05 validates E-05
  - Required evidence: Paste the full output and exit code of the E-05 `pytest` command and all three `mypy` commands (`mypy`, `mypy --platform win32`, `mypy --platform darwin`), each with exit code `0`. Report any skipped or deselected tests with their reason. State whether the CI matrix ran and, if it did, paste its result.
  - Observed evidence:
    - Targeted pytest command (`python -m pytest tests/test_cli_diff_bugs.py tests/test_cli_negative_paths.py tests/test_diff_regression.py tests/test_diff_usability.py tests/test_render.py tests/test_bench_command.py tests/test_benchmark_intake_bugs.py tests/test_sample_hash_and_dir_consumers.py benchmarks/test_benchmarks.py -m "not slow" -p randomly -o cache_dir=/tmp/pytest_cache_d4fpad`, exit code `0`):
      ```text
      ============================= test session starts ==============================
      platform linux -- Python 3.14.6, pytest-8.2.2, pluggy-1.6.0
      cachedir: /tmp/pytest_cache_d4fpad
      Using --randomly-seed=4227672109
      configfile: pyproject.toml
      plugins: randomly-4.1.0, anyio-4.14.1, cov-7.1.0, xdist-3.8.0
      collecting ... collected 410 items / 11 deselected / 399 selected

      benchmarks/test_benchmarks.py sss......                                  [  2%]
      tests/test_diff_regression.py ......................                     [  7%]
      tests/test_cli_negative_paths.py ....................................... [ 17%]
      .........                                                                [ 19%]
      tests/test_diff_usability.py ............                                [ 22%]
      tests/test_bench_command.py ............................................ [ 33%]
      ..........................................................               [ 48%]
      tests/test_cli_diff_bugs.py ............................................ [ 59%]
      ..........................                                               [ 65%]
      tests/test_benchmark_intake_bugs.py .................................... [ 74%]
      ........................................                                 [ 84%]
      tests/test_sample_hash_and_dir_consumers.py ............................ [ 91%]
      ...                                                                      [ 92%]
      tests/test_render.py .............................                       [100%]

      ========== 396 passed, 3 skipped, 11 deselected in 147.62s (0:02:27) ===========
      EXIT_E05_PYTEST=0
      ```
    - Skipped tests (3): `benchmarks/test_benchmarks.py` lines 374, 381, and 395 — each skipped with `requires the optional [bench] extra (pytest-benchmark)`.
    - Deselected tests (11): deselected by `-m "not slow"` — 10 `@pytest.mark.slow` tests in `benchmarks/test_benchmarks.py` (`TestSchema5Shape::*`, `TestSchema5Conformance::*`) plus 1 `@pytest.mark.slow` test in `tests/test_bench_command.py` (`TestWheelNonCheckoutBench::test_wheel_install_runs_pubrun_bench_outside_checkout`, which ran and passed in V-01).
    - Three-platform `mypy` (`mypy`, `mypy --platform win32`, `mypy --platform darwin`, each exit code `0`):
      ```text
      Success: no issues found in 92 source files
      EXIT_MYPY_LINUX=0
      Success: no issues found in 92 source files
      EXIT_MYPY_WIN32=0
      Success: no issues found in 92 source files
      EXIT_MYPY_DARWIN=0
      ```
    - CI matrix: has not run (no push was requested; pushing is forbidden in this non-interactive driver run).
  - Result: pass

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

Execution contract (applies once a human approves):
1. **Open questions gate:** All open questions are resolved (zero open questions). This plan has no prerequisite plans. Read the `av9iix` and `386ej4` notes under Project conventions before editing.
2. **Scope fence:** Declared scope is the seven paths in `- Scope-Paths:`. If another path must be edited to complete the task correctly, make the edit and justify it with `--scope-reason` at finalization, and acknowledge any declared but unmodified path with `--scope-ack`. If a planned assertion fails because the code behaves differently than this plan states, record the observed behavior in the V-item and report it rather than weakening the test.
3. **Honesty rule:** Paste the actual command output in every `V-*` `Observed evidence:` field. Never claim that tests passed without running them, and report skipped tests as skipped.
4. **Path-scoped commits:** Commit only this plan's changed files with `aw commit d4fpad -- <paths>`. Never use `git add -A`, never commit unrelated files, and never push without an explicit human request.
5. **Lifecycle transition:** After every `E-*` item is `performed`, every `V-*` item is `pass`, and `aw ipd lint --phase pre-transition` passes: in a managed lane, report the completed work and evidence so the runner finalizes the transition; in a direct execution outside a managed lane, run `aw ipd finalize d4fpad`.
