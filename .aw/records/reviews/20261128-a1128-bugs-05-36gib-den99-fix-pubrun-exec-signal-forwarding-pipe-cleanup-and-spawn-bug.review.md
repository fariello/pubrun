---
subject: 36gib-den99
subject_type: ipd
---
<!-- aw-managed: review metadata lives in .aw/records/meta/36gib-den99.jsonl; use aw show 36gib-den99; agents read .aw/AGENT_QUICKSTART.md -->
# Review findings: ipd 36gib-den99

## Round 1

### Step P

- Checked: the complete text of `.aw/records/plans/pending/20261128-a1128-bugs-05-36gib-den99-fix-pubrun-exec-signal-forwarding-pipe-cleanup-and-spawn-bug.ipd.md` against `.aw/system/workflows/technical-writing/technical-writing.md` requirements 1 through 12. The plan was tracked and unchanged (`git status --short` empty at HEAD `edcd02e`), so no pre-review snapshot commit was needed. `aw ipd lint --phase author --agent` exited `0` (`outcome: clean`, six `IPD-C802` dash advisories) before revision. Writing defects: the Goal said "five defects" and then listed six fixes (PR-011); the diagram said "remove empty run_dir" for a directory that is never empty (PR-004); several long sentences carried two or three obligations each. Requirement 12: the flowchart now names the owning E-item on each branch and matches the revised mechanisms.

### Proofreading

#### Changes
| Location | Old text summary | New text summary | Reason |
|---|---|---|---|
| Goal | One sentence listing six fixes as "five defects" | Numbered list of the five defects fixed here; `BUG-35b` stated as moved to `20sik-maj10` | PR-011, PR-007; requirement 2 |
| Goal diagram | "Close logs and remove empty run_dir"; "mark console partial" | Names the cleanup order, the non-recursive `rmdir`, the flush-or-detach rule, and each E-item | PR-004, PR-003; requirement 12 |
| E-01 | One sentence holding three fixes | E-01, E-06, E-07, one fix each, with explicit tests | PR-001, PR-002, PR-009 |
| Project conventions | One bullet | Adds the `docs/cli.md` contract, `_classify` crash rule, console rebuild point, test-fake impact, CI matrix, and cross-plan overlap | Context the executor needs |
| Proposed changes | Paragraph per file | Bullets per E-item | Requirement 2 |
| Spec / documentation sync | "N/A" | Names `docs/manifest.md` (E-08) and confirms `docs/cli.md` already matches | PR-006 |
| Approval and execution gate | One sentence | Five-point execution contract | PR-010 |

#### Issues
| ID | Location | Ambiguity | Information needed | Recommended answer | Recommendation strength |
|---|---|---|---|---|---|

### Step T

- Checked: front matter (`- Kind: child`, `- Set: a1128-bugs`, `- Order: 5`, `- Item-Dependencies: none`), `- Scope-Paths:` (5 files before review), 5 E-items in 5 task groups before review, and orchestrator `20web-xix93`.

1. Yes: changes `pubrun exec` exit-code classification (`129` outcome), the run-directory side effect of a spawn failure, and the manifest `console.capture_state` contract.
2. No: no code guarding private data, commits, worktree isolation, merges, or the sandbox.
3. Moderately: five E-items across three modules (`signals.py`, `runner.py`, `identity.py`) of one subsystem.
4. Yes: `- Scope-Paths:` lists every file. The review removed two and added `docs/manifest.md`.
5. Yes: E-03 deletes files in a directory, and the signal changes alter how a user's Ctrl+C reaches the wrapped program.

AW-TIER: standard

### Step R1

- Checked: `src/pubrun/exec_wrapper/signals.py` (`_interrupt_signal_numbers`:75, `_forward_signal_to_child`:129, `_on_signal`:177, `attach_process`:224, `spawn`:233, `wait_child`:264, `_translate_status`:343); `src/pubrun/exec_wrapper/runner.py` (`_TEE_JOIN_TIMEOUT_SECONDS`:58, `_PipeTeeThread._read_chunk`:150 and `run`:165, `run_dir.mkdir`:754, `EventStream(`:826, log `open`:867-878, `forwarder.spawn(`:938, `finally:`:1032, `console_cs`:1086); `src/pubrun/events.py` (`open(self.stream_path, "a")`:82); `src/pubrun/exec_wrapper/identity.py` (`resolve_executable`:269); `src/pubrun/status.py` (`RunInfo._classify`:640); `tests/test_exec_runner.py` (fake-process tests:363-392 and 652-690, `test_missing_and_non_executable_commands_return_127_and_126_with_zero_runs`:554); `docs/cli.md`:709-710 and 1103; `docs/manifest.md`:164-167; `schemas/manifest.schema.json` `capture_state`:316.
- Verified by probe (Python 3.14.6): after a child exits, `_forward_signal_to_child(proc, SIGTERM)` followed by `wait_child` gives `max_rss_bytes None` in both TTY and new-session mode, confirming `BUG-33`. Replacing only the `poll()` guard with a `returncode` check still gives `None` in TTY mode, because `Popen.send_signal` calls `self.poll()` (source read on 3.9 and 3.14: bpo-38630). Using `os.kill` gives `max_rss 41156608` (PR-001).
- Verified by probe: with `bash -c "echo ok; sleep 4 &"`, `pipe.close()` after a timed-out join blocks 3.5 s (`BUG-31`). Skipping the close and the log close loses `ok` from the log; flushing the handle keeps it (PR-003).
- Verified: `Popen` raises `FileNotFoundError` (errno 2) for a `#!/nonexistent` script and `OSError` errno 8 for an empty executable file, so the E-03 test inputs give `127` and `126`.
- Verified: `run_dir` holds `stdout.log`, `stderr.log`, and `events.jsonl` before `spawn` (PR-004). `_translate_status` lacks `129` while `_interrupt_signal_numbers` includes `SIGHUP` (`BUG-35a` confirmed).
- Verified by reading `shutil.which` on Python 3.9: a token with a directory part is checked verbatim and `PATHEXT` is never tried, so the original E-04 fails on 3.8 through 3.11 (PR-007).

### Step R2

- Checked: E/V bijection (now E-01, E-02, E-03, E-05, E-06, E-07, E-08 to the matching V-items), `- Scope-Paths:` against every modified file, dependencies, and evidence demands.
- Found: the original E-03 said `Depends on: E-02` but needed an explicit cleanup order and file list (PR-004). The existing fake-process tests in `tests/test_exec_runner.py` assert on `send_signal` and would break or signal a real PID `99999` after E-01 (PR-002). V-items demanded only test-run output without naming the behavior each test pins (PR-012). E-05 said "`mypy`" with no command (PR-012).
- Reachability: every V-item demands a diff, a file's content, or test and type-check output, so all are reachable by construction.

### Step R3

- Checked: E-03 deletion, signal delivery targets, and the lingering-thread handle rule.
- E-03 originally used `shutil.rmtree(run_dir)`. The directory name contains a fresh uuid, so it is always new, but a recursive delete is still more than the bug needs. Fixed: unlink the four known files, then a non-recursive `rmdir` that fails safely if anything else is present (PR-004).
- E-01 `os.kill(proc.pid, ...)` is guarded by `proc.returncode is None`. An exited but unreaped child stays a zombie and keeps its PID, so no recycled PID can be signalled before `wait4`. The residual window after `wait4` returns already exists for `os.killpg` and is recorded in the plan.

### Step R4

- Checked: A, C, D, E, F, right-sizing, and spec/documentation sync.
- A: no persistent data migration. The new `capture_state.detail` string is a free string in the schema; `"partial"` is already a valid status.
- C: E-02 reuses `detach_log_file()` when plan `35jin-qah63` has added it, and otherwise flushes; no new class (PR-003).
- D: invariants and their tests: rusage survives forwarding (E-01), first live TTY `SIGINT` is still not forwarded (E-06), `130`/`143` unchanged (E-07), existing `126`/`127` zero-run test still passes (E-03).
- E: PR-002 (buffered TTY `SIGINT` delivery trade-off) recorded with its reasoning in E-06.
- F: the lingering grandchild is not killed; the plan states that boundary.
- Right-sizing: original E-01 held three fixes; split into E-01, E-06, E-07 (PR-009). The plan now has 7 E-items, above the 5-item guidance (`IPD-Z603` info). Each item is one function in one file; see D-5.
- Spec/doc sync: the original N/A missed the new console detail visible in `manifest.json` (PR-006). `docs/cli.md` already claims `SIGHUP` is `interrupted` and that `127` creates no run directory, so the fixes bring code in line with existing docs.

### Step R7

- Checked: all pending plans naming `exec_wrapper`, `PATHEXT`, `BUG-35`, or `36gib-den99`: `20web-xix93` (orchestrator, `to-review`), `20sik-maj10` (`a1128-compat` Order 2, `reviewed`), `35jin-qah63` (`a1128-memres` Order 1, `to-review`), `23yug-gek29` (`a1128-edge` Order 1, `to-review`), and the other `a1128-bugs` children.
- `20sik-maj10` E-02 implements the same `PATHEXT` fix with an explicit extension loop that works on 3.8 through 3.14 (PR-007). `BUG-35b` moved there with `Carrier: 20sik-maj10`.
- `20web-xix93` success criteria and its E-05 outcome still assign `PATHEXT` and `BUG-35` as a whole to `36gib-den99`. The orchestrator is outside this review's edit scope; recorded with `Carrier: 20web-xix93` (PR-013).
- `35jin-qah63` E-02 and `23yug-gek29` E-04 propose the same `returncode` swap but keep `send_signal`, which still reaps on 3.9 and later. `35jin-qah63` E-01 adds `detach_log_file()`. The plan now tells the executor to verify, not duplicate, any change already present (PR-008). File overlap itself is handled by runner isolation and is not raised as a hazard.

### Step S5

- Checked: whether any finding needs the human's decision. None does. The buffered-`SIGINT` duplicate-versus-loss trade-off (PR-002) is decided from the code: native delivery covers only the post-`exec` window, and a lost Ctrl+C is the defect being fixed. Moving `BUG-35b` to `20sik-maj10` (PR-007) follows a reviewed plan that already owns the correct mechanism. No open questions remain.

### Findings

| ID | Severity | Scope | Area | Evidence | Finding | Remediation Risk | Decision | Resolution |
|---|---|---|---|---|---|---|---|---|
| PR-001 | HIGH | IN-SCOPE | R1 / R2 correctness | `src/pubrun/exec_wrapper/signals.py`:151,167,173 `proc.send_signal`; CPython 3.9 and 3.14 `Popen.send_signal` calls `self.poll()` (bpo-38630); probe: `max_rss None` with `returncode` guard plus `send_signal`, `41156608` with `os.kill` | The `BUG-33` fix replaced only the `poll()` guard. `send_signal` still reaps the child on Python 3.9 and later, so `rusage` is still lost. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | E-01 uses `os.kill(proc.pid, signum)` on POSIX and a `returncode` check in the second-`SIGINT` branch; real-child `rusage` test added. Recommendation strength: very strong. |
| PR-002 | MEDIUM | IN-SCOPE | R4 E / D | `src/pubrun/exec_wrapper/signals.py`:229-231 flushes buffered signals; `tests/test_exec_runner.py`:363-392, 652-690 assert on `send_signal`, and the second uses real PID `99999` | The buffered-`SIGINT` fix can duplicate a Ctrl+C that arrived after `exec`, and the plan did not say so. The existing fake-process tests would break or signal a real PID after E-01. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | E-06 states the trade-off and requires a code comment; E-01 updates both tests to an `os.kill` recorder. Recommendation strength: strong. |
| PR-003 | MEDIUM | IN-SCOPE | R2 executability | `src/pubrun/exec_wrapper/runner.py`:1082-1111 rebuild `console_cs` from `log_failed` only; probe: unflushed handle loses `ok` from the log | E-02 gave no write point for the `"partial"` state, so it would be overwritten, and skipping the log close left buffered lines unwritten. | C:Low; U:Low; S:Low; F:Medium; Overall:Medium | FIXED | E-02 sets lingering flags in `finally:`, feeds them into `console_cs`, flushes or detaches the handle, and pins a POSIX-only test with exact detail and timing. Recommendation strength: strong. |
| PR-004 | MEDIUM | IN-SCOPE | R1 / R3 | `src/pubrun/exec_wrapper/runner.py`:826, 867-878 create `events.jsonl`, `stdout.log`, `stderr.log` before `spawn`:938 | E-03 assumed an empty `run_dir`, the diagram contradicted the `rmtree` proposal, and no cleanup order was given. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | E-03 closes handles first, unlinks four named files, then non-recursive `rmdir`; tests use a broken shebang (`127`) and an empty file (`126`). Recommendation strength: strong. |
| PR-005 | LOW | IN-SCOPE | R2 portability | `tests/test_exec_runner.py` CI matrix includes `windows-latest`; original test used `bash -c` | The lingering-grandchild test depended on `bash` and had no platform guard. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Test uses `sys.executable` and `skipif(sys.platform == "win32")`. Recommendation strength: medium. |
| PR-006 | LOW | UNDER-SCOPE | R4 spec/doc sync | `docs/manifest.md`:164-167 lists the `"partial"` detail values | The plan claimed no documentation change, but E-02 adds a new user-visible `capture_state.detail`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Added E-08 and `docs/manifest.md` to `- Scope-Paths:`. Recommendation strength: medium. |
| PR-007 | HIGH | IN-SCOPE | R1 / R7 | Python 3.9 `shutil.which`: `if os.path.dirname(cmd): if _access_check(cmd, mode): return cmd; return None`; `pyproject.toml` `requires-python`; `20sik-maj10` E-02 | The original E-04 `shutil.which(cmd0)` fallback does not apply `PATHEXT` on Python 3.8 through 3.11, and reviewed plan `20sik-maj10` E-02 already fixes `BUG-35b` correctly. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Removed E-04 and V-04, dropped `identity.py` and `tests/test_exec_identity.py` from scope, deferred with `Carrier: 20sik-maj10`. Recommendation strength: very strong. |
| PR-008 | MEDIUM | IN-SCOPE | R7 duplicate work | `35jin-qah63` E-01, E-02; `23yug-gek29` E-04 | Two other Sets propose the same `returncode` swap (still reaping) and a fix for the same `pipe.close()` hang, with no cross-reference. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Project conventions name both plans and tell the executor to verify an existing change against this plan's outcome rather than reapplying it. Recommendation strength: medium. |
| PR-009 | MEDIUM | IN-SCOPE | R4 right-sizing | Original E-01 | One E-item held three independent fixes and its tests. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Split into E-01, E-06, E-07 with V-06 and V-07. Recommendation strength: medium. |
| PR-010 | MEDIUM | UNDER-SCOPE | S7 execution contract | Original gate | The gate lacked the scope-fence declaration, never-push, and runner-versus-executor lifecycle ownership, and told the executor to move the plan itself. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Five-point execution contract. Recommendation strength: strong. |
| PR-011 | LOW | IN-SCOPE | Prose accuracy | Original Goal | "Five defects" introduced a list of six fixes. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Goal is a numbered list of the five defects fixed here. Recommendation strength: medium. |
| PR-012 | LOW | IN-SCOPE | R2 evidence | Original E-05 and V-01 to V-05 | `mypy` had no command, `--platform win32` was absent although `signals.py` has a Windows branch, and V-items did not name the behavior each test pins. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | E-05 names both `mypy` commands (both clean at review) and adds `tests/test_signals.py`; each V-item names its behaviors and diff hunks. Recommendation strength: medium. |
| PR-013 | LOW | OUT-OF-SCOPE | R7 orchestrator record | `.aw/records/plans/pending/20261128-a1128-bugs-00-20web-xix93-fix-verified-correctness-bugs-across-pubrun-subsystems.ipd.md`:68, 94, 105 | The orchestrator still lists `PATHEXT` and all of `BUG-35` under `36gib-den99`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | DEFERRED | Outside this review's edit scope; recorded in Deferred with `Carrier: 20web-xix93` so the orchestrator's review corrects it. Recommendation strength: strong. |
| PR-014 | LOW | IN-SCOPE | AGENTS.md matrix discipline | `AGENTS.md` Matrix-validation discipline; `.github/workflows/ci.yml` | Signal and `rusage` behavior varies by OS, but the plan said nothing about the CI matrix or the never-push rule that limits it. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Required tests section and V-05 require the executor to state whether the matrix ran. Recommendation strength: medium. |

### Decisions

| ID | Question | Chosen | Alternatives considered | Basis | Reversible |
|---|---|---|---|---|---|
| D-1 | Review tier for `36gib-den99` | `standard` | `complex` | Tier Q1 and Q5 yes, Q2 no, one subsystem | yes |
| D-2 | How should forwarding avoid reaping the child? | `os.kill(proc.pid, signum)` guarded by `returncode` | Keep `send_signal` (still reaps on 3.9 and later); `os.waitid(WNOWAIT)` peek in the handler | bpo-38630 source; probes in Step R1 | yes |
| D-3 | Forward a buffered TTY `SIGINT` despite possible duplication? | Yes, with a documented comment | Keep dropping it; forward only if `exec` had not yet run (not observable) | Pre-`exec` signals never reach the child; post-`exec` window is short | yes |
| D-4 | Keep `BUG-35b` here or defer to `20sik-maj10`? | Defer, `Carrier: 20sik-maj10` | Rewrite E-04 as an explicit `PATHEXT` loop (duplicates `20sik-maj10` E-02 on the same lines) | `20sik-maj10` is `reviewed` with the correct mechanism | yes |
| D-5 | Split the plan, given `IPD-Z603` (7 E-items)? | No | Move E-02, E-03, E-08 to a new child | Each item is one function in one file; a split adds orchestration and an orchestrator edit outside scope | yes |
| D-6 | How should E-03 remove the directory? | Unlink four known files, then non-recursive `rmdir` | `shutil.rmtree` (original) | Fails safe if anything unexpected is present | yes |
| D-7 | How should E-02 treat a lingering stream's log handle? | `detach_log_file()` if present, else flush and leave open | Close it (races the tee thread); skip it (loses buffered lines) | Probe in Step R1; `35jin-qah63` E-01 | yes |

### Step S6

- Checked: whether the review's edits need another pass. E-04 and V-04 were removed and E-06, E-07, E-08 were added, so rule 1 required one. I re-read the full revised plan and swept for stale wording: `PATHEXT`, `identity.py`, `E-04`, `shutil.which`, `rmtree`, `send_signal`, `empty run_dir`, `five`, every `Depends on`, the diagram, Proposed changes, and every V-item. The sweep found two more gaps, fixed in the same pass: E-05 `Depends on` omitted E-06 to E-08, and the cross-platform `test_buffered_signals_during_spawn_and_status_translation` needed its Windows `terminate()` assertion kept. No further findings. `aw ipd lint --phase review-finalize --agent` exits `0` (`outcome: clean`, one `info` advisory `IPD-Z603`, addressed in D-5).

AW-REVIEW: DONE


## Round 2

### Step P

- Checked: the complete revised text of `.aw/records/plans/pending/20261128-a1128-bugs-05-36gib-den99-fix-pubrun-exec-signal-forwarding-pipe-cleanup-and-spawn-bug.ipd.md` against `.aw/system/workflows/technical-writing/technical-writing.md` requirements 1 through 12. The plan was tracked and unchanged (`git status --short` empty), so no pre-review snapshot commit was needed. `aw ipd lint --phase author --agent` exited `0` (`outcome: clean`, one `info` `IPD-Z603`). Writing and alignment adjustments: expanded `HPC` on first use in Project conventions, aligned Goal diagram node `C2` with E-02's detach-and-close vs. flush-and-leave-open rule (requirement 12(d)), added the AGENTS.md no-em/en-dash reminder to E-08/V-08, and widened V-01's `-k` filter wording so test function names remain non-binding.

### Proofreading

#### Changes
| Location | Old text summary | New text summary | Reason |
|---|---|---|---|
| Goal diagram (`C2`) | "flush or detach the log handle" | "detach and close, or flush, the log handle" | PR-207; requirement 12(d) alignment with E-02 |
| E-06, V-06 | New buffered-`SIGINT` test had no platform guard | Marked POSIX only (`skipif(sys.platform == "win32")`) with explanation of `win32` early return | PR-201 |
| E-07, Project conventions | Claimed `23yug-gek29` E-04 overlapped `returncode`/`pipe.close()`, omitted `23yug-gek29` E-08 | Updated to reflect `23yug-gek29` deferred `EC-05`/`EC-06a` to `36gib-den99` and added `23yug-gek29` E-08 (`_seen_signal_numbers` in `_translate_status`) overlap guard | PR-202 |
| E-02, V-02 | Direct `detach_log_file()` check; omitted `output_dir`, grandchild cleanup, and schema/`stdout.log` check in V-02 | Specified mypy-safe `getattr(tee_thread, "detach_log_file", None)`, `output_dir=str(tmp_path / "runs")`, `finally:` grandchild cleanup, and full V-02 assertions | PR-203 |
| E-03, Required tests, V-03 | Tested only `FileNotFoundError`/`ENOEXEC`; passed `Path` to `output_dir` | Added cross-platform `PermissionError` (`126`) test case and passed `output_dir=str(tmp_path / "runs")` | PR-204 |
| E-05, V-05 | Checked default and `--platform win32` `mypy` only | Added `python -m mypy --platform darwin src/pubrun/exec_wrapper/` for CI parity | PR-205 |
| Deferred (`20web-xix93`) | Claimed `20web-xix93`'s success criteria still assigned `PATHEXT` to `36gib-den99` | Narrowed to `20web-xix93` E-05 (only remaining stale text) while keeping `Carrier: 20web-xix93` | PR-206 |
| E-08, V-08, Project conventions, V-01 | Missing no-dash reminder on `docs/manifest.md`, unexpanded `HPC`, narrow `-k` filter in V-01 | Added no-dash reminder, expanded `High-Performance Computing (HPC)`, allowed full `test_exec_runner.py` or covering `-k` filter | PR-207 |

#### Issues
| ID | Location | Ambiguity | Information needed | Recommended answer | Recommendation strength |
|---|---|---|---|---|---|

### Step T

- Checked: front matter (`- Kind: child`, `- Set: a1128-bugs`, `- Order: 5`, `- Item-Dependencies: none`), `- Scope-Paths:` (4 files: `src/pubrun/exec_wrapper/signals.py`, `src/pubrun/exec_wrapper/runner.py`, `tests/test_exec_runner.py`, `docs/manifest.md`), 7 E-items across 4 task groups, and sibling plans in Sets `a1128-bugs`, `a1128-compat`, `a1128-memres`, and `a1128-edge`.

1. Yes: changes `pubrun exec` exit-code outcome classification (`129` on `SIGHUP`), spawn-failure run-directory side effects, and the documented `console.capture_state` detail string.
2. No: does not touch code guarding private data, commits, worktree isolation, merges to main, or the sandbox.
3. Moderately: 7 E-items across 4 task groups confined to one subsystem (`src/pubrun/exec_wrapper/`), its test file, and `docs/manifest.md`.
4. Yes: `- Scope-Paths:` lists all four modified files.
5. Yes: E-03 deletes files and removes `run_dir`, E-02 changes pipe and log handle teardown, and E-01/E-06 alter signal delivery to wrapped child processes.

AW-TIER: standard

### Step R1

- Checked: `src/pubrun/exec_wrapper/signals.py` (`_interrupt_signal_numbers`:75, `_forward_signal_to_child`:129-176 including `win32` branch 134-142, `_on_signal`:177, `attach_process`:224, `wait_child`:264-341 including `darwin` branch 306, `_translate_status`:343-366); `src/pubrun/exec_wrapper/runner.py` (`_PipeTeeThread`:79-196, `run_exec`:642-1130 including `output_dir: Optional[str]`:647, `spawn` `except` branches 945-953, `finally:` 1032-1070, `console_cs`:1081-1113); `src/pubrun/events.py` (`EventStream.__init__`:22-89); `src/pubrun/writer.py` (`ArtifactWriter.__init__`:234-246); `src/pubrun/status.py` (`RunInfo._classify`:640-679); `tests/test_exec_runner.py` (362-393, 470-475, 554-585, 652-691); `docs/manifest.md`:152-170; `docs/cli.md`:704-711, 1099-1107; `schemas/manifest.schema.json`:304-337; `.github/workflows/ci.yml`:256-263; `pyproject.toml`.
- Verified with targeted check: `python -m mypy src/pubrun/exec_wrapper/`, `python -m mypy --platform win32 src/pubrun/exec_wrapper/`, and `python -m mypy --platform darwin src/pubrun/exec_wrapper/` all exited `0` (`Success: no issues found in 4 source files`).
- Found: E-06's new test lacked a `win32` skip guard despite `_forward_signal_to_child` taking the `win32` early return at `signals.py:134-142` (PR-201); `23yug-gek29` and `20web-xix93` references drifted after their own reviews (PR-202, PR-206).

### Step R2

- Checked: E/V bijection (E-01, E-02, E-03, E-05, E-06, E-07, E-08 mapped 1:1 to V-01..V-03, V-05..V-08), `- Scope-Paths:` completeness, dependencies (`none`), execution contract (five-point gate with scope-fence declaration, honesty rule, path-scoped `aw commit`, never-push, conditional runner/executor finalize ownership), non-binding test-name rules, and runtime-demonstration reachability (all V-items demand diffs, test runs, or type checks; reachable by construction).
- Found: E-02's `detach_log_file()` check needed dynamic `getattr` for mypy safety before `35jin-qah63` lands, E-02's test omitted `output_dir` and grandchild cleanup, V-02 omitted schema/`stdout.log` checks (PR-203); E-03 passed `Path` to `output_dir: Optional[str]` and omitted a `PermissionError` branch test (PR-204); V-01's `-k` filter was brittle against non-binding new test names (PR-207).

### Step R3

- Checked: E-03 non-recursive cleanup (four known filenames unlinked with `missing_ok=True`, then `run_dir.rmdir()`, no `shutil.rmtree`, `ArtifactWriter.__init__` and `register_file_provenance` create no extra files in `run_dir`), E-01 zombie-PID safety under `proc.returncode is None`, and E-02 pipe/log handle teardown boundary. No new security or privacy defects found.

### Step R4

- Checked: A (correctness/data integrity), C (architecture/reuse of `detach_log_file` when present), D (anti-regression invariants), E (testing/CI matrix parity), F (KISS/honest boundaries), right-sizing (7 focused single-function E-items; Round 1 D-5 rationale still holds), and spec/doc sync (`docs/manifest.md` in E-08 with no-dash rule, `docs/cli.md` already aligned).
- Found: E-05 and V-05 omitted `mypy --platform darwin` despite CI's three-platform typecheck matrix and `signals.py:306` `darwin` branch (PR-205); E-03 left the `PermissionError` branch uncovered by tests (PR-204).

### Step R7

- Checked: Set `a1128-bugs` orchestrator `20web-xix93`, sibling `54ves-jes61` (depends on `executed:36gib-den99`), `20sik-maj10` (`a1128-compat` Order 2, owns `BUG-35b`), `35jin-qah63` (`a1128-memres` Order 1, adds `detach_log_file()` and `returncode` guard), and `23yug-gek29` (`a1128-edge` Order 1).
- Found: `23yug-gek29` deferred `EC-05` and `EC-06a` to `36gib-den99` and added `23yug-gek29` E-08 (`_seen_signal_numbers` in `_translate_status`), making `36gib-den99`'s `23yug-gek29` E-04 overlap note stale and missing the `_seen_signal_numbers` preservation rule (PR-202). `20web-xix93` already updated Goal, Child table, Completion criteria, and Deferred for `BUG-35b` -> `20sik-maj10`, leaving only `20web-xix93` E-05 saying "`BUG-31` through `BUG-35`" (PR-206).

### Step S5

- Checked: all 7 Round 2 findings have Low Remediation Risk and were fixed directly from repository evidence. Zero open questions remain and no human decision is needed.

### Findings

| ID | Severity | Scope | Area | Evidence | Finding | Remediation Risk | Decision | Resolution |
|---|---|---|---|---|---|---|---|---|
| PR-201 | HIGH | IN-SCOPE | R2 / R4 portability | `.aw/records/plans/pending/20261128-a1128-bugs-05-36gib-den99-fix-pubrun-exec-signal-forwarding-pipe-cleanup-and-spawn-bug.ipd.md:81`; `src/pubrun/exec_wrapper/signals.py:134-142` `_forward_signal_to_child` | E-06's new buffered-`SIGINT` test asserted on an `os.kill` recorder without a `skipif(sys.platform == "win32")` guard, which fails on `windows-latest` in CI because `_forward_signal_to_child` returns early on `win32` without calling `os.kill` or forwarding `SIGINT`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Marked E-06's new test POSIX-only (`skipif(sys.platform == "win32")`) and aligned V-06. Recommendation strength: very strong. |
| PR-202 | MEDIUM | IN-SCOPE | R7 / R1 cross-plan consistency | `.aw/records/plans/pending/20261128-a1128-bugs-05-36gib-den99-fix-pubrun-exec-signal-forwarding-pipe-cleanup-and-spawn-bug.ipd.md:148`; `.aw/records/plans/pending/20261128-a1128-edge-01-23yug-gek29-harden-runtime-lifecycle-signals-events-and-exec-wrapper-edg.ipd.md:122,130-136,190-193` | Project conventions cited an obsolete `23yug-gek29` E-04 overlap (`returncode`/`pipe.close()`), missing that `23yug-gek29` deferred `EC-05` and `EC-06a` to `36gib-den99` and added `23yug-gek29` E-08 editing `_translate_status` to use `self._seen_signal_numbers`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Updated Project conventions and E-07 to document `23yug-gek29` E-08 and preserve `self._seen_signal_numbers` when already present. Recommendation strength: strong. |
| PR-203 | MEDIUM | IN-SCOPE | R2 / R4 executability & mypy | `.aw/records/plans/pending/20261128-a1128-bugs-05-36gib-den99-fix-pubrun-exec-signal-forwarding-pipe-cleanup-and-spawn-bug.ipd.md:100,104,218`; `src/pubrun/exec_wrapper/runner.py:79-196` `_PipeTeeThread`; `tests/test_exec_runner.py:470-475` | E-02 called `_PipeTeeThread.detach_log_file()` conditionally without specifying `getattr(..., "detach_log_file", None)` (which fails `mypy` `attr-defined` if `35jin-qah63` has not landed), omitted `output_dir=str(tmp_path / "runs")` and `finally:` grandchild cleanup in its test, and V-02 omitted confirming schema validation and `stdout.log` content. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Specified `getattr` lookup, `output_dir=str(tmp_path / "runs")`, and `finally:` grandchild cleanup in E-02, and aligned V-02 with all E-02 assertions. Recommendation strength: strong. |
| PR-204 | MEDIUM | IN-SCOPE | R4 E testing coverage | `.aw/records/plans/pending/20261128-a1128-bugs-05-36gib-den99-fix-pubrun-exec-signal-forwarding-pipe-cleanup-and-spawn-bug.ipd.md:118,122-125`; `src/pubrun/exec_wrapper/runner.py:647,945-953` `run_exec` | E-03 modifies all three spawn `except` branches (`PermissionError`, `FileNotFoundError`, `OSError`) but only tested `FileNotFoundError` and `ENOEXEC`, leaving `PermissionError` untested, and passed a `Path` to `output_dir: Optional[str]`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Added a cross-platform monkeypatched `PermissionError` (`126`) test case in E-03/Required tests/V-03 and changed `output_dir` to `str(tmp_path / "runs")`. Recommendation strength: strong. |
| PR-205 | LOW | UNDER-SCOPE | R4 E CI parity | `.aw/records/plans/pending/20261128-a1128-bugs-05-36gib-den99-fix-pubrun-exec-signal-forwarding-pipe-cleanup-and-spawn-bug.ipd.md:134,228`; `.github/workflows/ci.yml:257-262`; `src/pubrun/exec_wrapper/signals.py:306` | E-05 and V-05 omitted `python -m mypy --platform darwin src/pubrun/exec_wrapper/`, even though CI runs Linux, `win32`, and `darwin` and `signals.py:306` has a `darwin` branch. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Added `python -m mypy --platform darwin src/pubrun/exec_wrapper/` to E-05 and V-05 (verified clean at review). Recommendation strength: medium. |
| PR-206 | LOW | IN-SCOPE | R1 / R7 stale cross-reference | `.aw/records/plans/pending/20261128-a1128-bugs-05-36gib-den99-fix-pubrun-exec-signal-forwarding-pipe-cleanup-and-spawn-bug.ipd.md:176`; `.aw/records/plans/pending/20261128-a1128-bugs-00-20web-xix93-fix-verified-correctness-bugs-across-pubrun-subsystems.ipd.md:34,76,102,113,126` | Deferred stated `20web-xix93`'s success criteria still named `36gib-den99` for `PATHEXT`, but `20web-xix93` already updated Goal, Child table, Completion criteria, and Deferred to assign `BUG-35b` to `20sik-maj10`, leaving only `20web-xix93` E-05 saying "`BUG-31` through `BUG-35`". | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Narrowed the Deferred bullet to `20web-xix93` E-05 while preserving `Carrier: 20web-xix93`. Recommendation strength: medium. |
| PR-207 | LOW | IN-SCOPE | Step P / R2 clarity & alignment | `.aw/records/plans/pending/20261128-a1128-bugs-05-36gib-den99-fix-pubrun-exec-signal-forwarding-pipe-cleanup-and-spawn-bug.ipd.md:48,109,140,213,243` | Diagram node `C2` said "flush or detach" instead of "detach and close, or flush"; E-08/V-08 lacked the AGENTS.md no-em/en-dash reminder for user-facing `docs/manifest.md`; `HPC` was unexpanded on first use; V-01's `-k` filter could miss a non-bindingly named `rusage` test. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Aligned diagram node `C2`, added the no-dash reminder to E-08/V-08, expanded `HPC`, and broadened V-01's pytest filter wording. Recommendation strength: medium. |

### Decisions

| ID | Question | Chosen | Alternatives considered | Basis | Reversible |
|---|---|---|---|---|---|
| D-1 | Keep review tier `standard` for Round 2? | `standard` (with R7 cross-plan verification) | `complex` | Single subsystem (`exec_wrapper`), 4 Scope-Paths, Q2 no | yes |
| D-2 | How should E-03 test the `PermissionError` spawn branch cross-platform? | Monkeypatch `subprocess.Popen` to raise `PermissionError` for a resolved executable | POSIX-only `noexec` mount / rootless hack (non-portable) | `src/pubrun/exec_wrapper/runner.py:945-947`; `tests/test_exec_runner.py` monkeypatch pattern | yes |

### Step S6

- Checked: whether Round 2 edits need another pass. No `E-*` or `V-*` items were added or removed, and neither `- Scope-Paths:` nor `- Item-Dependencies:` changed. Re-read all edited sections (front matter, Workflow history, Goal diagram, E-02, E-03, E-05, E-06, E-07, E-08, Project conventions, Deferred, Required tests, and V-01 through V-08) to verify consistency across E-items, V-items, and cross-plan references. No new ambiguities or stale tokens remain.

AW-REVIEW: DONE
