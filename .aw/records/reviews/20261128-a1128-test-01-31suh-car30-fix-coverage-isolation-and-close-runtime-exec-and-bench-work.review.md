---
subject: 31suh-car30
subject_type: ipd
---
<!-- aw-managed: review metadata lives in .aw/records/meta/31suh-car30.jsonl; use aw show 31suh-car30; agents read .aw/AGENT_QUICKSTART.md -->
# Review findings: ipd 31suh-car30

## Round 1

### Step P

- Checked: the complete text of `.aw/records/plans/pending/20261128-a1128-test-01-31suh-car30-fix-coverage-isolation-and-close-runtime-exec-and-bench-work.ipd.md` against `.aw/system/workflows/technical-writing/technical-writing.md` requirements 1 through 12. The plan was tracked and unchanged at HEAD `7c3629f` (last commit `9fc35c6`), so no pre-review snapshot commit was needed. `aw ipd lint --phase author --agent` before the review: outcome clean, 0 errors, 0 warnings, 2 `IPD-C802` info findings.

### Proofreading

#### Changes
| Location | Old text summary | New text summary | Reason |
|---|---|---|---|
| Goal | One sentence naming four modules; `COVERAGE_FILE`, the Slurm wait helpers, and `file_read` unexplained | Numbered list of six gaps; each says what the code does and what is untested; TEST-01 states the measured damage and what was not measured | PR-001, requirements 2 and 4 |
| Goal diagram | `erDiagram` of test file to module "exercises" edges | Flowchart from each E-item to the code it reaches, joined by the combined E-07 run | PR-001, requirement 12 |
| Checklist | Five one-paragraph E-items; E-03 covered two modules | Seven E-items; numbered Changes for E-01; one bullet per test with inputs and the value measured at HEAD; E-06 (signals) split from E-03; E-07 combined run | PR-002, PR-005, PR-006, PR-007, PR-008 |
| E-03 (old) | "`os.killpg` error fallback to `proc.send_signal`" | Asserts only that the signal reached the child; `36gib-den99` changes the mechanism | PR-003 |
| Project conventions | No tool versions; no pending-plan note; baseline stated as fact | Installed `pytest`/`pytest-cov`/`coverage` versions; rule for tests that meet `36gib-den99`, `35jin-qah63`, `23yug-gek29`, `76joj-xun68`; baseline marked author-reported | PR-003, PR-009 |
| Findings TEST-01, TEST-04 | "does not strip `COV_CORE_*`"; "across all 116 test files" | Startup-hook variables named and reproduction cited; "No file in `tests/` refers to" (109 files at HEAD) | PR-002, PR-009 |
| Deferred | Four rows, no carriers | Carriers `75coc-tow30`, `85kem-dut16`, `62xim-yax54`, `54dob-fan30`; new row for the spawn-failure run directory, carrier `36gib-den99` | PR-004, lint `check.ipd-uncarried-obligation` |
| V-01 to V-07 | "showing all tests passing"; V-04 without isolation; 4-file coverage compared with full-suite percentages | Each V-item names its class and tests, uses `-o cache_dir=/tmp/pytest_cache_nnx2ae`, and states line-range conditions instead of percentage comparisons | PR-010 |
| Approval and execution gate | `standard`; one sentence | `exception` with cohesion rationale; five-point execution contract | PR-008, PR-011 |

#### Issues
| ID | Location | Ambiguity | Information needed | Recommended answer | Recommendation strength |
|---|---|---|---|---|---|

### Step T

- Checked: front matter (`- Kind: child`, `- Set: a1128-test`, `- Order: 1`, `- Item-Dependencies: none`), `- Scope-Paths:` (four test files), the five original E-items, and the row for `31suh-car30` in orchestrator `54dob-fan30` (Order 01; its E-01 confirms `31suh-car30` executed).

1. No: no spec, CLI option, output format, schema, or `src/` change.
2. No: none of the guarded areas. Test files only.
3. Moderate: four test files reaching five production modules.
4. No: Scope-Paths covers every file to change.
5. Low: a wrong test fails or passes falsely; nothing ships. The one exception, a test that reaches real GitHub contribution code, is closed by PR-005.

AW-TIER: standard

### Step R1

- Checked: `tests/test_import_modes.py` (`TestSpecProbeAndBackgroundImportLockSafety`:1606, `_clean_env`:1610, ten call sites, `test_pytest_randomly_cov_submodule_collect_clean`:1843); `src/pubrun/capture/invocation.py` (`_get_orig_argv`:18-78, `_extract_inline_code`:81-140); `tests/test_invocation.py`:304-340 (existing `-uc`, truncation, redaction, and `argv_enabled` tests); `src/pubrun/exec_wrapper/runner.py` (`_passthrough_exec`:526-545, console open :865-914, spawn errors :945-953, `errors.records` :488); `src/pubrun/exec_wrapper/signals.py` (`_forward_signal_to_child`:129-175, `wait_child`:264-341, `_translate_status`:343, `to_signals_section`); `src/pubrun/__main__.py` (`_slurm_job_state`:2876, `_slurm_wait_and_contribute`:2914, `_print_slurm_finish_later`:2957, local `shutil`/`subprocess`/`time` imports); `src/pubrun/_bench/workloads/file_read.py` (`MODES`, `_mode`, `_size`, `level_for`, `measure_detail`, `main`); `tests/conftest.py`; `pyproject.toml` (`addopts = "-p no:randomly"`); `.github/workflows/ci.yml`:48.
- Verified by probe (`TEST-01`): a child `pytest -p randomly --cov=pubrun.config --collect-only tests/test_api.py` with `_clean_env()` and the parent's `COVERAGE_FILE` pointing at a sentinel overwrote the sentinel with `SQLite format 3` data and created a repository-root `.pytest_cache`. With the planned environment (drop `COVERAGE_*` and `COV_CORE_*`, set `COVERAGE_FILE` under the work directory, `-o cache_dir=...`), exit code `0`, the sentinel stayed `b"SENTINEL"`, and the work directory held `.coverage.subproc` and `.pytest_cache`.
- Verified by probe (`TEST-03`): `ExecSignalForwarder.spawn` patched to raise `PermissionError`, `OSError`, `FileNotFoundError` gave `126`, `126`, `127` from both `run_exec` and `_passthrough_exec`, with the three stated messages. A real child gave `0` and `5`. With `open` shadowed in `runner` to fail on `stdout.log`, `run_exec` returned `4`, wrote `manifest.json` and no `stdout.log`, and recorded `console.capture_state.status == "failed"` and an `errors.records` entry with `section: console`, `stage: startup`, `type: OSError`.
- Verified by probe (`TEST-06`): at 4096 bytes, the six modes gave the values in the E-05 table, twice in one process, with no leftover temporary file and no active run. A throwaway parametrized test of the E-05 design passed 6 of 6 under `-p randomly -p no:cacheprovider --no-cov`; the file was deleted afterwards.
- Verified: `ctypes.byref(c_int)._obj.value = 3` sets the `c_int` (Python 3.14). `from ctypes import wintypes` imports on non-Windows from Python 3.8.7 and 3.9.1 (bpo-16396).
- Baseline coverage percentages in the plan (`3404 passed`, 83%, 73%, 76%, 78%) were reported by the author and were not re-measured; the rules forbid a full-suite or coverage run here.

### Step R2

- Checked: E/V bijection (E-01 to E-07, V-01 to V-07), dependencies (E-07 on E-01 to E-06; all others independent), Scope-Paths against every file to change, and whether each V-item can be checked from pasted output.
- Found: the original V-items accepted "all tests passing" and percentage increases without naming tests (PR-010). V-02, V-03, and V-05 compared single-file coverage percentages with full-suite baselines, which are not comparable. V-04 did not isolate `COVERAGE_FILE` or `cache_dir`, which is the defect E-01 fixes.
- Reachability: every V-item demands a diff or test output, so all are reachable by construction.
- `aw ipd lint --phase review-finalize --agent` after revision: outcome clean, 0 errors, 0 warnings, 1 info (`IPD-Z603`, the size advisory the gate's exception addresses).

### Step R3

- Checked: whether any new test can touch state outside `tmp_path`, call a real tool or network service, or leak global state.
- The completed-and-file-present path of `_slurm_wait_and_contribute` calls the real `_contribute`, which drives the GitHub contribution flow. The original E-04 did not stub it (PR-005). E-04 now replaces `_contribute` and `_print_safe_file_block` with recorders.
- `measure_detail` calls `os.environ.setdefault("PUBRUN_AUTO_START", "false")`, which persists across tests. E-05 now sets the variable through `monkeypatch` first, so the change is undone, and points `tempfile.tempdir` at `tmp_path` so the cleanup assertion has a directory to check (PR-006).
- E-02 and E-06 patch `sys.platform`, `ctypes.windll`, `os.killpg`, and `os.wait4` through `monkeypatch`; E-07 runs all four files under random order to catch a leak.
- No secret, home path, or real Slurm command appears in any test input.

### Step R4

- Checked: A, C, D, E, F, right-sizing, and spec/documentation sync.
- A: no data migration.
- C: the expected values come from probes at HEAD; the E-03 console test matches the manifest shape at `runner.py`:488 and :909-914.
- D: `36gib-den99` E-01 replaces `proc.send_signal` with `os.kill` and the `poll()` guard with a `returncode` guard; `36gib-den99` E-03 removes the run directory after a spawn failure. The original E-03 would have pinned both pre-fix behaviors (PR-003, PR-004).
- E: the original E-01 dropped only `COV_CORE_*`, which `pytest-cov` 7.1.0 does not set; the `coverage` startup hook reads `COVERAGE_PROCESS_START` and `COVERAGE_PROCESS_CONFIG`, which it kept (PR-002). Its mtime check could pass falsely on a coarse-mtime filesystem; E-01 compares bytes instead.
- F: the Win32 fake must accept `restype`/`argtypes` assignment and must be injected with `raising=False`, because `ctypes.windll` exists only on Windows and a real one exists on Windows CI (PR-007).
- Right-sizing: seven E-items trip `IPD-Z603`; see R6.
- Spec/doc sync: N/A; no user-facing behavior changes.

### Step R5

- Checked: the plan through the eight viewpoints in `.aw/system/workflows/release-review/00-run-protocol.md` (Review mindset: the eight reviewer personas).
- QA / QC: each test states its input and the value measured at HEAD.
- Testing and regression: tests assert outcomes that stay true after the pending signal and runner plans land.
- UI / UX: no change.
- Architect: no production change; tests use the existing `monkeypatch`/`tmp_path` fixtures.
- Software engineer: module-level patching of `shutil`, `subprocess`, and `time` matches the local imports in `__main__.py`.
- Power user: a developer running `pytest --cov` with `COVERAGE_FILE` set no longer loses coverage data to the child process.
- Novice: the Goal explains `COVERAGE_FILE`, the Slurm wait helpers, and the `file_read` workload before naming them (PR-001).
- Stakeholder: `TEST-01` damages developer data today; it is the first change.

### Step R6

- Checked: whether the plan should become its own Set. The original E-03 covered two modules (`runner.py` and `signals.py`), so it was split into E-03 and E-06; E-07 runs the combined check. Seven E-items over four test files exceed the guidance. Decision: no further split. The `54dob-fan30` child table assigns all five findings to one row, which this plan cannot change. An isolation-and-invocation plan (E-01, E-02) and an exec-and-bench plan (E-03 to E-06) remain a valid split; the gate names it.

### Step R7

- Checked: pending plans naming these functions. `36gib-den99` (Set `a1128-bugs`, Order 5, `reviewed`) changes `_forward_signal_to_child` and spawn-failure cleanup in `run_exec`. `35jin-qah63` (Set `a1128-memres`, `to-review`) and `23yug-gek29` (Set `a1128-edge`, `reviewed`) change `run_exec` cleanup and the run-directory fallback. `76joj-xun68` (Set `a1128-bugs`, Order 3, `reviewed`) adds value redaction to `_extract_inline_code`. `69qas-zes57` edits `tests/test_import_modes.py`, and `28pox-fod77` adds `file_read` tests to `tests/test_bench_command.py`.
- Behavior conflict, not file overlap, is the concern. Tests now assert only outcomes that survive those plans, and Project conventions plus the execution contract tell the executor to record and report a mismatch rather than weaken a test (PR-003, PR-004). File overlap is handled by the runner's isolated worktrees and merge gate.

### Step S5

- Checked: whether any finding needs the human's decision. None does. Every change makes a test assert measured behavior or isolates it from the developer's environment. The size exception is reversible, and the gate names the alternative split.

### Step S6

- Checked: E-06, E-07, V-06, and V-07 were added, so a second pass was run over the revised plan: dependencies, the E/V bijection, each test against the code it targets (line numbers, signatures, and fake shapes re-read), and lint at `review-finalize`. That pass corrected the `_clean_env` call-site count, the `time.monotonic` fake (an exhaustible list could raise `StopIteration` if other code calls it), the `errors.records` assertion (contains, not exactly one), and the E-07 coverage criteria (line ranges, not 4-file percentages compared with a full-suite baseline). It added carriers to the four deferred rows. No new finding.

### Findings

| ID | Severity | Scope | Area | Evidence | Finding | Remediation Risk | Decision | Resolution |
|---|---|---|---|---|---|---|---|---|
| PR-001 | LOW | IN-SCOPE | Writing (req. 2, 12) | Original Goal: one sentence; `erDiagram` of "exercises" edges | A reader new to the project could not tell what each gap is or what `COVERAGE_FILE`, the Slurm wait helpers, or `file_read` do; the diagram carried no information beyond the file list. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Goal lists six gaps with plain explanations; flowchart from each E-item to its code. |
| PR-002 | HIGH | IN-SCOPE | R4 E correctness | Probe at HEAD: sentinel overwritten with `SQLite format 3`; repo-root `.pytest_cache` created; `pytest-cov` 7.1.0 sets no `COV_CORE_*` | Dropping only `COV_CORE_*` would not stop the child on this toolchain; an mtime check can pass falsely. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | E-01 drops `COVERAGE_*` and `COV_CORE_*`, sets `COVERAGE_FILE` and `cache_dir` under `tmp_path`, compares sentinel bytes; probed fixed. |
| PR-003 | HIGH | IN-SCOPE | R7 behavior conflict | `36gib-den99` E-01: `os.kill` replaces `proc.send_signal`; `returncode` replaces `poll()` | The `killpg` fallback test would have pinned `send_signal`, so it would fail or be weakened when `36gib-den99` lands. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | E-06 asserts the child received `SIGTERM`; fakes carry both `poll()` and `returncode`; pending-plan rule in Project conventions. |
| PR-004 | MEDIUM | IN-SCOPE | R7 behavior conflict | `36gib-den99` E-03 (`BUG-34`) removes the run directory after a spawn failure | A spawn-failure test asserting the leftover run directory would pin a bug. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | E-03 asserts exit codes and messages only; Deferred row with carrier `36gib-den99`. |
| PR-005 | HIGH | UNDER-SCOPE | R3 test isolation | `__main__.py`:2952-2954 calls real `_contribute` | The completed-and-file-present test would reach the GitHub contribution flow. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | E-04 stubs `_contribute` and `_print_safe_file_block`; flag cases assert the recorded `consented`/`no_submit`. |
| PR-006 | MEDIUM | UNDER-SCOPE | R3 test isolation | `file_read.py` `os.environ.setdefault("PUBRUN_AUTO_START", "false")`; `tempfile.mkdtemp` in the system temp directory | The workload tests would leak an environment variable and could not check cleanup. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | E-05 sets the variable through `monkeypatch`, points `tempfile.tempdir` at `tmp_path`, and asserts it is empty; expected values per mode measured. |
| PR-007 | MEDIUM | IN-SCOPE | R4 F portability | `ctypes.windll` exists only on Windows; code assigns `restype`/`argtypes`; bpo-16396 | A naive Win32 fake fails on Linux or replaces a real `windll` on Windows CI without restoring it. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | E-02 injects with `raising=False`, describes each fake part, and states the `LocalFree` assertions for success, raise, and empty command line. |
| PR-008 | MEDIUM | IN-SCOPE | R6 right-sizing | Original E-03: `runner.py` and `signals.py` | One E-item covered two modules and about 13 tests. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | E-06 for `signals.py`; E-07 combined random-order run; `Size assessment: exception` with rationale and the alternative split. |
| PR-009 | LOW | IN-SCOPE | Writing (req. 4) | `ls tests/test_*.py` gives 109 files; baseline HEADs `6da3dff`/`43ca5b7` vs current `7c3629f` | The plan stated "116 test files" and presented unmeasured baselines as fact. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Count removed; baseline marked author-reported and not re-measured; reproduction HEAD cited. |
| PR-010 | MEDIUM | IN-SCOPE | R2 evidence | Original V-01 to V-05 | V-items did not name tests, V-04 lacked isolation, and single-file coverage was compared with full-suite percentages. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Each V-item names its class and tests with `-o cache_dir=/tmp/pytest_cache_nnx2ae`; E-07 and V-07 use line-range conditions. |
| PR-011 | MEDIUM | UNDER-SCOPE | S7 execution contract | Original gate: one sentence | The gate lacked the scope fence, the no-`src/` rule, the rule against weakening a failing test, never-push, and lifecycle ownership. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Five-point execution contract with conditional runner or `aw ipd finalize 31suh-car30` ownership. |

### Decisions

| ID | Question | Chosen | Alternatives considered | Basis | Reversible |
|---|---|---|---|---|---|
| D-1 | Review tier for `31suh-car30` | `standard` | `simple` | Test files only, but five production modules and cross-plan behavior conflicts | yes |
| D-2 | Split into more child plans? | No; seven E-items with a size exception | Isolation-and-invocation plan plus exec-and-bench plan | `54dob-fan30` child table assigns all findings to one row; each E-item is one module | yes |
| D-3 | How to isolate the child coverage process | Drop `COVERAGE_*` and `COV_CORE_*`, set `COVERAGE_FILE` and `cache_dir` under `tmp_path` | `-p no:cacheprovider`; drop only `COV_CORE_*` | Probe shows the fix; keeps the child's cache inside the test directory | yes |
| D-4 | Handling tests that meet pending signal and runner plans | Assert outcomes that survive both versions; defer run-directory cleanup tests to `36gib-den99` | Pin HEAD behavior; wait for `36gib-den99` | No test fails or is weakened whichever plan lands first | yes |

## Round 2

### Step P

- Checked: the complete text of `.aw/records/plans/pending/20261128-a1128-test-01-31suh-car30-fix-coverage-isolation-and-close-runtime-exec-and-bench-work.ipd.md` against `.aw/system/workflows/technical-writing/technical-writing.md` requirements 1 through 12 (including the Mermaid `flowchart LR` in Goal). The plan was tracked and unchanged at HEAD `aab6994` (`git status --short` empty), so no pre-review snapshot commit was needed. `aw ipd lint --phase author --agent` exited `0` (`outcome: clean`, 0 errors, 0 warnings, 1 info `IPD-Z603`).

### Proofreading

#### Changes
| Location | Old text summary | New text summary | Reason |
|---|---|---|---|
| E-01 | `parent` and `cwd=tmp_path / "work"` without directory creation; mixed `tmp_path` and "under its own directory" | Creates `parent_dir` and `work` with `mkdir()`; passes `work` consistently to `_cov_child_env`, `cache_dir`, `cwd`, and the `.pytest_cache` check | PR-014, requirements 5 and 6 |
| E-02 | Line hint `18 to 77`; macOS `_NSGetArgc`/`_NSGetArgv` callables without `.restype` attribute-assignment note | Line hint `18 to 78`; specifies plain functions or callable instances (not bound methods) so `.restype` assignment succeeds | PR-012, requirement 5 |
| E-03 | Console-open line hint `865 to 914`; `runner.open` fake "for a path named `stdout.log`" | Line hint `865 to 915`; specifies `Path(file).name == "stdout.log"` for Windows/POSIX portability | PR-015, requirement 5 |
| E-05 | Stated `PUBRUN_AUTO_START` "would otherwise leak into later tests" | States `monkeypatch.setenv` keeps the test self-contained even without relying on `tests/conftest.py::pubrun_state_isolation` | PR-015, requirement 11 |
| E-07, Proposed changes, V-04 | E-07 said "six target modules" and omitted a `__main__.py` coverage criterion; Proposed changes said "four `_extract_inline_code` edge cases"; V-04 omitted `_print_slurm_finish_later` | Five target modules; adds `__main__.py` line-range condition in E-07; five `_extract_inline_code` edge cases; adds `_print_slurm_finish_later` to V-04 | PR-013, requirements 4 and 6 |

#### Issues
| ID | Location | Ambiguity | Information needed | Recommended answer | Recommendation strength |
|---|---|---|---|---|---|

### Step T

- Checked: front matter (`- Kind: child`, `- Set: a1128-test`, `- Order: 1`, `- Scope-Paths:` four test files, `- Item-Dependencies: none`), all seven E-items, and orchestrator `54dob-fan30`.

1. No: test files only; changes no spec, CLI option, schema, or public contract.
2. No: does not touch code guarding private data, commits, worktree isolation, merges to main, or the sandbox.
3. Yes: 7 E-items across 7 task groups touching 4 test files covering 5 unrelated production modules.
4. Yes: `- Scope-Paths:` declares all 4 test files to modify.
5. No: test-only edits are easily reversible and E-01 fixes an active coverage-file overwrite bug.

AW-TIER: standard

### Step R1

- Checked: every code citation and symbol claim against the checkout at HEAD `aab6994`:
  - `tests/test_import_modes.py::TestSpecProbeAndBackgroundImportLockSafety:1606`, `_clean_env:1610` (confirmed 10 total call sites in the class: 9 other sites plus `test_pytest_randomly_cov_submodule_collect_clean:1843`), `test_coverage_sys_modules_saved_repeated_probe_stress:1875` (does not invoke `pytest --cov` or touch `COVERAGE_FILE`).
  - `src/pubrun/capture/invocation.py::_get_orig_argv:18-78` (line 78 is `return []`; lines 66-67 assign `.restype` on `lib._NSGetArgc` and `lib._NSGetArgv`), `_extract_inline_code:81-136`; `tests/test_invocation.py:304-340`.
  - `src/pubrun/exec_wrapper/runner.py::_passthrough_exec:526-545`, `run_exec` console-open block `:865-915` (and `if capture_console:` rebuild at `:1081`, skipped when `capture_console` is `False`), spawn-failure blocks `:945-953`; `src/pubrun/report/output.py::error:295` and `emit:274-284` (confirmed stderr output).
  - `src/pubrun/exec_wrapper/signals.py::ExecSignalForwarder._forward_signal_to_child:129-175`, `wait_child:264-341`, `_translate_status:343-365`, `to_signals_section:367-377`.
  - `src/pubrun/__main__.py::_print_error:23`, `_slurm_job_state:2876-2911`, `_slurm_wait_and_contribute:2914-2955`, `_print_slurm_finish_later:2957-2960`.
  - `src/pubrun/_bench/workloads/file_read.py` (`MODES`, `_mode`, `_size`, `level_for`, `measure_detail`, `main`).
  - `tests/conftest.py::isolated_cwd:76-87`, `pubrun_state_isolation:115-251` (snapshots and restores `os.environ` around every test); `pyproject.toml:99-123`; `.github/workflows/ci.yml:16-88`.
  - Confirmed no class-name collisions in `tests/test_invocation.py`, `tests/test_exec_runner.py`, or `tests/test_bench_command.py`.
  - Checked overlapping pending plans: `36gib-den99` (E-01, E-03), `76joj-xun68` (E-02), `35jin-qah63` (E-01, E-02), `23yug-gek29`, `28pox-fod77` (E-01), and Set orchestrator `54dob-fan30`.

### Step R2

- Checked: E/V bijection (`E-01`..`E-07` <-> `V-01`..`V-07`), `- Scope-Paths:`, `- Item-Dependencies: none`, concrete non-tautological evidence in each `V-*`, execution contract in the gate, and reachability (every V-item demands a diff, test output, or coverage report, all reachable by construction).
- Found and fixed: E-07 ran `--cov=pubrun.__main__` without a `__main__.py` pass criterion, V-04 omitted `_print_slurm_finish_later`, and two internal counts ("six target modules", "four `_extract_inline_code` edge cases") disagreed with the plan's own lists (PR-013).
- `aw ipd lint --phase review-finalize --agent` verified after edits.

### Step R3

- Checked: full security and privacy rubric. All tests use `monkeypatch` and `tmp_path`, stub `_contribute` and `_print_safe_file_block` so no network/GitHub flow runs, never call real `squeue`/`sacct`/`time.sleep`, contain no secrets or machine-local paths, and avoid dirtying repo-root `.pytest_cache` or overwriting a parent's `COVERAGE_FILE`.

### Step R4

- Checked: A, C, D, E, F, right-sizing, and `Spec / documentation sync`.
- Found and fixed: macOS `_NSGetArgc`/`_NSGetArgv` fake `.restype` attribute-assignment trap (PR-012), E-01 `parent_dir`/`work` `mkdir()` and consistent `work` path usage (PR-014), E-05 `conftest.py` isolation accuracy and E-03 `Path(file).name == "stdout.log"` portability check (PR-015).
- Cross-plan invariants verified: E-02 inline snippets contain no secrets (`76joj-xun68` E-02 safe); E-03 does not assert spawn-failure orphan run dir (`36gib-den99` E-03 safe); E-06 fakes expose both `poll()` and `returncode` and assert child signal delivery rather than `send_signal` (`36gib-den99` E-01 / `35jin-qah63` E-02 safe); E-05 does not conflict with `28pox-fod77` E-01 (which edits `harness.py`).
- Right-sizing: 7 E-items across 4 test files are bounded (each of E-01..E-06 targets one module, E-07 runs combined checks), and the gate documents `Size assessment: exception` with cohesion rationale matching orchestrator `54dob-fan30` Order 01.
- Spec/documentation sync: N/A verified; test-only plan with zero production or user-facing behavior changes.

### Step S5

- Checked: pre-existing open questions (none), all Round 2 findings (`PR-012` through `PR-015`), and carriers on all Deferred items (`75coc-tow30`, `85kem-dut16`, `62xim-yax54`, `54dob-fan30`, `36gib-den99`). All four Round 2 findings had Low remediation risk and were fixed in place. Zero open or blocking questions remain for the human.

### Findings

| ID | Severity | Scope | Area | Evidence | Finding | Remediation Risk | Decision | Resolution |
|---|---|---|---|---|---|---|---|---|
| PR-012 | MEDIUM | IN-SCOPE | R4/R2 E-02 macOS fake `.restype` trap | `src/pubrun/capture/invocation.py::_get_orig_argv:66-67`; `31suh-car30:72,85` | E-02 warned that Windows fakes must accept `.restype`/`.argtypes` assignment, but omitted that requirement for macOS `_NSGetArgc` and `_NSGetArgv` callables. Assigning `.restype` to a bound method raises `AttributeError`, which `_get_orig_argv`'s `except Exception: pass` silently turns into `[]`. Also, line hint `18 to 77` stopped one line short of `return []` at line 78. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Added explicit requirement in E-02's macOS bullet that `_NSGetArgc` and `_NSGetArgv` must accept `.restype` assignment (plain functions or callable instances, not bound methods), and updated the line hint to `18 to 78`. Recommendation strength: strong. |
| PR-013 | MEDIUM | UNDER-SCOPE | R2 E-07/V-07 coverage bar, V-04 completeness, and count consistency | `src/pubrun/__main__.py::_slurm_job_state:2876`, `_slurm_wait_and_contribute:2914`, `_print_slurm_finish_later:2957`; `31suh-car30:87-91,142,197-205,237,301,316` | E-07 ran `--cov=pubrun.__main__` and V-07 pasted its `term-missing` row, yet E-07 listed no line-range pass criterion for `__main__.py`. V-04 omitted the `_print_slurm_finish_later` test specified in E-04. E-07 said "six target modules" while its command and V-07 named five, and Proposed changes item 2 said "four `_extract_inline_code` edge cases" while E-02 listed five. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Added `__main__.py` line-range criteria (`_slurm_wait_and_contribute`, `_print_slurm_finish_later`, and `_slurm_job_state` `squeue`/non-exception `sacct` branches) to E-07, added `_print_slurm_finish_later` to V-04, and aligned both counts (`five target modules`, `five _extract_inline_code edge cases`). Recommendation strength: strong. |
| PR-014 | LOW | IN-SCOPE | R4 E-01 test directory setup and path consistency | `31suh-car30:66` | E-01's new regression test referenced `tmp_path / "parent" / ".coverage.parent"` and `cwd=tmp_path / "work"` without noting `mkdir()` for either directory, and asserted `tmp_path / ".pytest_cache"` while describing `.coverage.child` and `.pytest_cache` as written "under its own directory". | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Updated E-01 to create `parent_dir` and `work` with `mkdir()`, pass `work` consistently to `_cov_child_env(work)`, `cache_dir={work / '.pytest_cache'}`, and `cwd=str(work)`, and assert `(work / ".pytest_cache").exists()`. Recommendation strength: medium. |
| PR-015 | LOW | IN-SCOPE | R1/Writing E-05 isolation claim and E-03 portable path check | `tests/conftest.py::pubrun_state_isolation:184,244-250`; `src/pubrun/exec_wrapper/runner.py:865-915`; `31suh-car30:97,107,150` | E-05 claimed `PUBRUN_AUTO_START` "would otherwise leak into later tests", overlooking `conftest.py::pubrun_state_isolation` which restores `os.environ` after every test. E-03 cited lines `865 to 914` (the dict closes at 915) and did not specify checking `Path(file).name == "stdout.log"` for cross-platform path safety. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Corrected E-05 to note `monkeypatch.setenv` keeps the test self-contained independent of `pubrun_state_isolation`, corrected E-03's line hint to `865 to 915`, and specified `Path(file).name == "stdout.log"` in E-03's `runner.open` fake. Recommendation strength: medium. |

### Decisions

| ID | Question | Chosen | Alternatives considered | Basis | Reversible |
|---|---|---|---|---|---|
| D-5 | Scope of `__main__.py` line-range pass criterion in E-07 | Require zero missing lines in `_slurm_wait_and_contribute`, `_print_slurm_finish_later`, and `_slurm_job_state`'s `squeue` and non-exception `sacct` branches | Require every line of `_slurm_job_state` including the `sacct` `except Exception` branch, or omit `__main__.py` from E-07 criteria | Matches the exact cases specified in E-04 without requiring an extra untested `sacct`-raises case (`src/pubrun/__main__.py:2876-2960`) | yes |
| D-6 | Child coverage/cache directory in E-01's new regression test | Use `work = tmp_path / "work"` consistently for `_cov_child_env(work)`, `cache_dir`, `cwd`, and the existence assertion | Keep `tmp_path` for `_cov_child_env`/`cache_dir` and `tmp_path / "work"` for `cwd` | Separates parent sentinel directory from child output directory and matches the item's prose ("under its own directory") | yes |

### Step S6

- Checked: Whether Round 2 edits require another pass. No `E-*` or `V-*` items were added or removed, `- Scope-Paths:` and `- Item-Dependencies:` did not change, all four Round 2 findings (`PR-012` through `PR-015`) are `FIXED` and swept across the plan (E-01, E-02, E-03, E-05, E-07, Proposed changes, V-04), and `aw ipd lint --phase review-finalize --agent` will be verified before committing.

AW-REVIEW: DONE
