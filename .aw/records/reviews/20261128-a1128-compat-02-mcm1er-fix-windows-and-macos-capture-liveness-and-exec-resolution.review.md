# Review findings: ipd mcm1er

- Subject-Id: mcm1er
- Subject-Type: ipd
- Reviewed-At: 2026-11-28
- Reviewer: Antigravity (Claude Opus 5.5)
- Verdict: APPROVE WITH REVISIONS APPLIED

## Round 1

### Step P

- Checked: the complete text of `.aw/records/plans/pending/20261128-a1128-compat-02-mcm1er-fix-windows-and-macos-capture-liveness-and-exec-resolution.ipd.md` against `.aw/system/workflows/technical-writing/technical-writing.md` requirements 1 through 12 and the Section 11.1 citation forms. The plan was tracked and unchanged (`git status --short` empty at HEAD `208e402`), so no pre-review snapshot commit was needed. `aw ipd lint --phase author --agent` exited `0` (`outcome: clean`) before revision. Writing defects found: `wmic` described as "removed" everywhere (PR-009), and an E-02 outcome claiming `.cmd`/`.bat` tokens stop returning exit 127 end to end (PR-010). Requirement 12: the fan-out flowchart now names the owning E-items and the two test items. A second flowchart covers the E-03 decision, which has branches (requirement 12(b)). Both use the text's terms.

### Proofreading

#### Changes
| Location | Old text summary | New text summary | Reason |
|---|---|---|---|
| Goal | "modern Windows (including Windows 11 24H2 and Server 2025 without `wmic`)" | `wmic` "disabled by default or absent"; adds the Python 3.8 through 3.14 requirement | Accuracy (PR-009); makes the version requirement behind PR-001 explicit |
| Goal | One fan-out diagram | Fan-out diagram with E-items, plus an E-03 decision flowchart | Requirement 12(b), 12(e) |
| Findings `COMPAT-04` | "relies exclusively on removed `wmic` (gone in Windows 11 24H2 / Server 2025)" | "relies only on `wmic`, which is disabled by default or absent on current Windows releases" | PR-009 |
| Project conventions | Two bullets | Added the fake-honoring rule, `is_same_process` `False` consequences, raw-token spawn, and the CI matrix | Context the executor needs for E-01 through E-04 |
| Scope check | Over/under only | Added the `.cmd`/`.bat` spawn boundary | PR-010 |
| Spec / documentation sync | Cited only `README.md` | Quotes `README.md` and `docs/cli.md` | PR-011 |
| Approval and execution gate | One sentence | Five-point execution contract | PR-008 |

#### Issues
| ID | Location | Ambiguity | Information needed | Recommended answer | Recommendation strength |
|---|---|---|---|---|---|

### Step T

- Checked: front matter (`- Kind: child`, `- Set: a1128-compat`, `- Order: 2`, `- Item-Dependencies: none`), `- Scope-Paths:` (6 files), 5 E-items in 3 task groups before review, and orchestrator `d6gyw9`.

1. Yes: changes `pubrun exec` exit codes for path-qualified Windows tokens, the `resources.peak_cpu_percent` values in manifests of Windows and macOS exec runs, and liveness verdicts.
2. Yes, by consequence: `liveness.is_same_process` verdicts drive `pubrun status` crash classification and the `pubrun clean` `stale_local` classification ahead of `safe_delete_run_dir`.
3. Yes: four unrelated modules (`capture/resources.py`, `capture/liveness.py`, `capture/filesystem.py`, `exec_wrapper/identity.py`).
4. Yes: `- Scope-Paths:` lists all six files.
5. Yes: a wrong liveness `False` can make a live run look crashed or deletable, and a resolution change alters exec exit codes.

AW-TIER: complex

### Step R1

- Checked: `src/pubrun/capture/resources.py` (`_get_win32_rss_api`:80, `_get_win32_foreign_rss_api`:112, `_get_rss_windows`:181, `_get_cpu_percent_darwin`:326, `ResourceWatcher.__init__`:524, `ResourceWatcher._poll_cpu`:671); `src/pubrun/capture/liveness.py` (`_check_command_windows`:200, `is_same_process`:220, `get_cpu_percent`:298, `_get_cpu_macos`:466, `_get_win_kernel32`:523, `_get_cpu_windows`:729); `src/pubrun/capture/filesystem.py` (`_classify_windows_path`:205, `_statvfs_metrics`:326); `src/pubrun/exec_wrapper/identity.py` (`_has_path_separator`:260, `resolve_executable`:269); `src/pubrun/exec_wrapper/runner.py` (`resolve_executable` call:674, `forwarder.spawn(cmd_list`:938); `src/pubrun/tracker.py` (`self.pid = os.getpid()`:620, `_lock_script_name`:669, lock `"script"`:1043); `src/pubrun/status.py` (`is_same_process` callers:956, 1213, 3030 `"stale_local"`); `tests/test_platform_capture_seams.py`, `tests/test_capture_engine_bugs.py` (fake `ctypes.windll` tests:715-760, 825-850), `tests/test_liveness.py` (`test_windows_wmic_helpers`:384), `tests/test_resources.py`, `tests/test_exec_identity.py`; `.github/workflows/ci.yml` matrix; `pyproject.toml` `requires-python`; `README.md`; `docs/cli.md`; `docs/functional_spec.md` Section 16.3; orchestrator `d6gyw9` and sibling `hs7ist`.
- Verified: all five `COMPAT` defects exist as stated (the `0.0` return at `_poll_cpu`:714, no `env` in `_get_cpu_percent_darwin`, `wmic`-only `_check_command_windows`, the "uses wmic" docstring, and bare `ctypes.windll.kernel32` in `filesystem.py`).
- Verified by reading `shutil.which` source on the installed interpreters. Python 3.9 and 3.11: `if os.path.dirname(cmd): if _access_check(cmd, mode): return cmd; return None`, so `PATHEXT` is never tried for a path-qualified token. Python 3.12: `dirname, cmd = os.path.split(cmd)` followed by the `PATHEXT` loop. The plan's "delegate to `shutil.which(cmd0)`" therefore fixes only Python 3.12 and later, while CI runs `windows-latest` on 3.8 through 3.11 too (PR-001).
- Not-found or contradicted: "removed `wmic`" overstates current Windows status (PR-009).

### Step R2

- Checked: E/V bijection (now E-01..E-07 to V-01..V-07), `- Scope-Paths:` against every modified file (all six declared; the four extra test files in the validation command are run, not modified), `- Item-Dependencies: none` (no prerequisite; sibling `hs7ist` touches disjoint paths and depends on this plan), and evidence demands.
- Found: E-04 as written (switch to `ctypes.WinDLL`) would break `tests/test_platform_capture_seams.py::TestWindowsFilesystemClassification` and `tests/test_capture_engine_bugs.py`, which install plain fakes through `ctypes.windll`, and neither the second file nor `test_env_capture.py` was in the validation command (PR-003). E-02 used `os.path.splitdrive`, which is `posixpath` on Linux, so a mocked-`win32` test cannot exercise drive-relative tokens (PR-006). V-05 demanded only the full test output, with no per-behavior evidence and no rule for Windows-only tests skipped on Linux (PR-007).
- Reachability: no V-item demands an observed runtime behavior beyond test output, diffs, and `mypy`, so all are reachable by construction.

### Step R3

- Checked: B. Security and privacy, full form.
- PR-002: the original E-03 rule "return `False` if it clearly names an unrelated non-interpreter executable" lets an image-name heuristic produce positive dead-process evidence. The lock PID is always the tracker's Python host, so embedded hosts (any application that embeds Python) and unlisted interpreters would produce `False`. `pubrun status` would then mark a live run crashed, and `pubrun clean` would classify it `stale_local`, the input to `safe_delete_run_dir`. Fixed: the image query can only confirm.
- E-02 adds no shell use and does not change what is spawned. The batch-file argument-quoting risk is explicitly left untouched (Scope check boundary).
- E-01 and E-03 open handles with `PROCESS_QUERY_LIMITED_INFORMATION` only and must close them in `finally`.

### Step R4

- Checked: A, C, D, E, F, right-sizing, and spec/documentation sync.
- A: no persistent data, no migration. `peak_cpu_percent` keeps its schema type.
- C: PR-004. The original E-01 proposed a third private kernel32 cache and per-PID state. The watcher tracks exactly one `_root_pid`, and `liveness._get_win_kernel32` already configures `GetProcessTimes` and honors test fakes. Fixed by reuse and instance fields.
- D: invariants and their tests: the first sample is `0.0` with no sleep (E-05 (1)); failures return `0.0` (E-05 (1)); the image query never yields `False` (E-05 (3)); existing `wmic` semantics are unchanged (`test_windows_wmic_helpers` in V-03); existing filesystem results are unchanged through plain fakes (E-05 (4), V-04); non-Windows resolution is unchanged (existing `tests/test_exec_identity.py` cases in V-07).
- E: E-07 adds a real-Windows test so the CI matrix exercises Python 3.8 through 3.11 natively.
- Right-sizing: PR-005. E-01 held two concerns and E-05 held five behaviors across two files. Split into E-01 and E-06, and E-05 and E-07.
- Spec/doc sync: PR-011.

### Step R5

- Checked: the eight viewpoints in `.aw/system/workflows/release-review/00-run-protocol.md#Review mindset: the eight reviewer personas`.
- QA/QC and testing: now covered by per-behavior V-items, with regression suites added to the command (PR-003, PR-007).
- UI/UX and novice: `pubrun exec .\tool` gives the same success path as `pubrun exec tool`; the error message for a true miss is unchanged.
- Architect and software engineer: one kernel32 configuration point in `liveness.py`, reused by `resources.py`; `filesystem.py` mirrors the documented rule (PR-004).
- Power user and operator: Windows exec runs get real `peak_cpu_percent`; comma-locale macOS exec runs no longer read `0.0`.
- Stakeholder: the stated outcome is now honest about the `.cmd`/`.bat` spawn limit (PR-010) and about E-03's limited reach for ordinary Python runs.

### Step R6

- Checked: whether the plan should become a Set of its own. It spans four modules, but each E-item is one file and one concern, the five fixes share one theme (platform seams) and one test file, and no item depends on another except the test items. Splitting into further child plans would add coordination without reducing risk. `aw ipd lint` reports advisory `IPD-Z603` (7 E-items against a guidance of 5) at `info` severity; the extra two items come from the PR-005 split, which this review prefers over denser items. No split recommended.

### Step R7

- Checked: orchestrator `.aw/records/plans/pending/20261128-a1128-compat-00-d6gyw9-compatibility-assessment-remediation-set.ipd.md` (child table row Order 02, success criteria, E-02) and sibling `.aw/records/plans/pending/20261128-a1128-compat-03-hs7ist-fix-windows-path-key-casing-report-alias-parity-and-py310-my.ipd.md` (`- Scope-Paths:`).
- Scope partitions are disjoint: `hs7ist` touches `reconcile/engine.py`, `__main__.py`, `capture/file_io.py`, `__init__.py`, `ci.yml`, and its own tests; `lmu6rh` touches `bundle/`. Ordering is consistent: `hs7ist` depends on `executed:mcm1er`, and this plan depends on nothing. The orchestrator's row and success criterion still describe `wmic` as "removed". That wording belongs to the orchestrator, which was not in this review's scope, so it is left unchanged. The behavior it describes (native check before `wmic`) still matches this plan.

### Step S5

- Checked: open questions (none in the plan), questions created by findings, and instruction conflicts. Every question was answerable from repository evidence and is recorded below. No decision is irreversible. No finding is left `OPEN` or `DEFERRED`, so nothing needs escalation. No human question was raised.
- HOW demonstrations: PR-001's mechanism (explicit `PATHEXT` loop) replaces a mechanism shown not to work on Python 3.8 through 3.11 by the `shutil.which` sources read above. E-07 includes a real-Windows test so CI demonstrates the replacement across that range.

### Findings

| ID | Severity | Scope | Area | Evidence | Finding | Remediation Risk | Decision | Resolution |
|---|---|---|---|---|---|---|---|---|
| PR-001 | HIGH | IN-SCOPE | R1 / R2 executability | Python 3.9 and 3.11 `shutil.which` source `if os.path.dirname(cmd): if _access_check(cmd, mode): return cmd`; `pyproject.toml` `requires-python = ">=3.8"`; `.github/workflows/ci.yml` matrix `windows-latest` x 3.8 to 3.14 | E-02 delegated path-qualified tokens to `shutil.which`, which applies `PATHEXT` to them only on Python 3.12 and later, so the fix fails on four supported versions. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | E-02 now tries each `PATHEXT` extension explicitly; E-07 adds a real-Windows test. Recommendation strength: very strong. |
| PR-002 | HIGH | IN-SCOPE | R3 / R4 D domain invariant | `src/pubrun/tracker.py` `self.pid = os.getpid()`:620; `src/pubrun/status.py` `return "stale_local", None`:3036 | The original E-03 returned `False` when the image named an "unrelated non-interpreter executable". The lock PID is the Python host, so embedded hosts would read as dead, and live runs could be marked crashed or classified for deletion. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | The image query only returns `True` on an exact match and otherwise falls through to `wmic` and then the start-time check. E-05 (3) pins the `None` case. Recommendation strength: very strong. |
| PR-003 | HIGH | UNDER-SCOPE | R2 / R4 D anti-regression | `tests/test_platform_capture_seams.py::TestWindowsFilesystemClassification`:39 and `tests/test_capture_engine_bugs.py`:844 install fakes via `ctypes.windll` | A `WinDLL`-only E-04 would ignore those fakes and break existing tests, and the validation command omitted `test_capture_engine_bugs.py` and `test_env_capture.py`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | E-04 mirrors the fake-honoring rule of `liveness._get_win_kernel32`; regression suites added to the command and V-04. Recommendation strength: strong. |
| PR-004 | MEDIUM | IN-SCOPE | R4 C / F KISS | `src/pubrun/capture/liveness.py::_get_win_kernel32`:523 already configures `GetProcessTimes`; `ResourceWatcher` tracks a single `_root_pid` | E-01 proposed a third private kernel32 cache and per-PID delta state. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Reuse `liveness._get_win_kernel32()` and instance fields; seeding, clamp, rounding, and failure behavior specified. Recommendation strength: medium. |
| PR-005 | MEDIUM | IN-SCOPE | R4 right-sizing | Original E-01 (Windows CPU plus macOS locale); original E-05 (five behaviors, two files) | Two E-items each held several independent concerns or test surfaces. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Split into E-01 and E-06, and E-05 and E-07, with V-06 and V-07. Recommendation strength: medium. |
| PR-006 | MEDIUM | IN-SCOPE | R2 testability | `os.path` is `posixpath` on Linux CI | `os.path.splitdrive("C:tool")` returns no drive on Linux, so a mocked-`win32` test could not exercise drive-relative classification. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | E-02 uses `ntpath.splitdrive` gated on `sys.platform == "win32"`; E-07 tests it. Recommendation strength: strong. |
| PR-007 | MEDIUM | IN-SCOPE | R2 evidence | Original V-05 | V-05 demanded only the full test output; no V-item tied a named test to each behavior or said how to report Windows-only tests skipped on Linux. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Per-behavior evidence in V-01, V-03 to V-07, with a skip-honesty rule in validation and gate. Recommendation strength: medium. |
| PR-008 | MEDIUM | UNDER-SCOPE | S7 execution contract | Original gate | The gate lacked never-push, the `--scope-reason`/`--scope-ack` fence wording, and runner-versus-executor lifecycle ownership, and read as a hand move. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Five-point execution contract. Recommendation strength: strong. |
| PR-009 | LOW | IN-SCOPE | R1 / prose accuracy | Plan Goal and `COMPAT-04` "removed `wmic`" | `wmic` is disabled by default or absent on current Windows releases rather than uniformly removed. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Reworded in Goal and Findings. Recommendation strength: medium. |
| PR-010 | LOW | IN-SCOPE | Honest documentation | `src/pubrun/exec_wrapper/runner.py` `forwarder.spawn(`:938 spawns `cmd_list` | The original E-02 implied `.cmd`/`.bat` matches stop returning exit 127, but the runner spawns the raw token and `CreateProcess` appends only `.exe`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Scope check boundary records the exact end-to-end behavior. Recommendation strength: strong. |
| PR-011 | LOW | IN-SCOPE | R4 spec/doc sync | `README.md`:445; `docs/cli.md`:676 | The N/A claim cited only `README.md`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Quotes both documents. Recommendation strength: medium. |

### Decisions

| ID | Question | Chosen | Alternatives considered | Basis | Reversible |
|---|---|---|---|---|---|
| D-1 | Review tier for `mcm1er` | `complex` | `standard` | Tier Q1, Q2, Q3, Q5 yes (four unrelated modules; liveness verdicts feed crash and clean decisions) | yes |
| D-2 | How should E-02 apply `PATHEXT` to path-qualified tokens? | Explicit loop over `PATHEXT` extensions | `shutil.which` (works only on Python 3.12 and later); version-gated `shutil.which` | `shutil.which` sources for 3.9, 3.11, and 3.12 read in this review | yes |
| D-3 | May the E-03 image query conclude a PID is not the run? | No; it may only confirm (`True`), otherwise fall through | Interpreter allowlist with `False` on mismatch (original); drop E-03 to a docstring fix | `tracker.py`:620 lock PID is the Python host; `status.py`:3030-3036 maps `False` to `stale_local` | yes |
| D-4 | Where should E-01 get its kernel32 handle? | `liveness._get_win_kernel32()` | New private cache in `resources.py` mirroring `_get_win32_foreign_rss_api`; new public helper in `liveness.py` | `liveness.py`:554-561 already configures `GetProcessTimes` and honors fakes; single-file E-item | yes |
| D-5 | How should `filesystem.py` treat patched `ctypes.windll`? | Mirror the liveness rule: patched object wins, real handle gets a private configured `WinDLL` | `WinDLL` only (breaks existing tests) | `tests/test_capture_engine_bugs.py`:715-760 pins this rule for liveness | yes |
| D-6 | Should the plan be split further, given lint advisory `IPD-Z603` (7 items)? | No | Move E-02 and E-07 into a separate child plan | Each item is single-file and single-concern; split adds orchestration without reducing risk | yes |
| D-7 | Should E-02 also spawn the resolved path so `.cmd`/`.bat` matches launch? | No; record the boundary | Spawn the resolved path; route batch files through `cmd.exe` | Changes child `argv[0]` and batch quoting exposure; same limit already applies to bare names | yes |

### Step S6

- Checked: whether the review's edits need another pass. E-06 and E-07 were added, so rule 1 required one. I re-read the full revised plan against R1 through R7 and swept for stale wording (`removed`, `shutil.which(cmd0)`, `os.path.splitdrive`, `per PID`, every `E-0n` in dependencies, diagrams, Proposed changes, and V-items). The sweep found one more defect: E-04 cited a test class that does not exist (`TestFilesystemPlatformSeams`). I corrected it to `TestWindowsFilesystemClassification` in the same pass. No further findings. `aw ipd lint --phase review-finalize --agent` exits `0` (`outcome: clean`, one `info` advisory `IPD-Z603`, addressed in D-6).

AW-REVIEW: DONE
