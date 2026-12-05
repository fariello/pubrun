---
subject: 32weg-ved34
subject_type: ipd
---
<!-- aw-managed: review metadata lives in .aw/records/meta/32weg-ved34.jsonl; use aw show 32weg-ved34; agents read .aw/AGENT_QUICKSTART.md -->
# Review findings: ipd 32weg-ved34

## Round 1

### Step P

- Checked: `.aw/records/plans/pending/20261130-win-tree-01-32weg-ved34-toolhelp32-process-tree-walker-and-per-tree-sampler-for-wind.ipd.md` against `.aw/system/workflows/technical-writing/technical-writing.md` requirements 1 through 12 and `.aw/system/workflows/plan-review/steps/p-proofread.md`.
- Found: line 19 carried legacy `.agents/workflows/` fallback boilerplate; `CPU`, `API`, and `CI` were unexpanded on first prose use, and `## Spec / documentation sync` used `N/A` instead of `Not applicable`; several code citations in `## Goal`, `## Project conventions discovered (Step 0)`, `OQ-01`, and `OQ-02` omitted full `path::Symbol` anchors; and gate clause 5 did not explicitly forbid hand-rolled `git mv` to `executed/` (`PR-005`). The Mermaid `flowchart TD` accurately matches the normative tree-walk logic in `E-04`.

### Proofreading

#### Changes
| Location | Old text summary | New text summary | Reason |
|---|---|---|---|
| Line 19, `## Goal`, `## Project conventions`, `## Spec / documentation sync`, `OQ-01`, `OQ-02`, gate clause 5 | Legacy `.agents/workflows/` parenthetical; unexpanded `CPU`, `API`, `CI`; `N/A`; pathless/shorthand symbol citations; gate clause 5 omitted explicit hand-rolled `git mv` ban | Clean technical-writing standard pointer; expanded `CPU`, `API`, `CI`; replaced `N/A` with `Not applicable`; standardized code citations to `path::Symbol`; added `Never hand-roll git mv to executed/.` | `p-proofread.md` Section 11.1, technical writing Reqs 1 and 11, and S7 execution contract (`PR-005`) |
| `E-02`, `E-05`, `V-02` | `E-05` and `V-02` required `CloseHandle` called once on `INVALID_HANDLE_VALUE` and `0` snapshot failures (contradicting `E-02` and Win32 handle rules); `E-02` omitted signed `-1` and did not state whether raising `Process32NextW` returns `None` or propagates | Specified `CloseHandle` called zero times on `None`/`0`/`-1`/`INVALID_HANDLE_VALUE` snapshot failure, one close in `finally` on any opened handle, and catching `Exception` (logging at `debug` and returning `None`) across `E-02`, `E-05`, and `V-02` | Prevents `CloseHandle(INVALID_HANDLE_VALUE)` Win32 bugs and resolves `E-02`/`V-02` contradiction and exception ambiguity (`PR-001`) |
| `E-03`, `E-05`, `V-01`, `V-03` | `E-05` skipped `_PROCESSENTRY32W` size check only when `c_ulong == 8` and asserted `568` whenever `c_void_p == 8` and `c_ulong == 4` (mishandling 32-bit Windows `556` and 32-bit POSIX `c_wchar == 4`); `E-03`/`E-05`/`V-03` did not explicitly require zero closes on failed opens/invalid PIDs | Changed size test to skip on `sys.platform != "win32"` and assert `568 if ctypes.sizeof(ctypes.c_void_p) == 8 else 556` on Windows; specified zero `CloseHandle` calls on invalid PIDs and two failed opens across `E-03`, `E-05`, and `V-03` | Correct cross-platform struct size testing and exact handle-cleanup assertions (`PR-002`) |
| `## Project conventions`, `## Required tests / validation` command 3, `V-05` | Checked `mypy --platform linux/win32/darwin` only | Added `mypy --python-version 3.10` to conventions, command 3, and `V-05` | Matches `.github/workflows/ci.yml` `typecheck` job Python 3.10 floor (`PR-003`) |
| `OQ-01`, `OQ-02` | Recorded `- Owner: maintainer` on author-resolved questions | Changed `- Owner:` to `plan author` and recorded both reversible decisions in `### Decisions` | `s5-questions.md` item 5 owner attestation rule (`PR-004`) |

#### Issues
| ID | Location | Ambiguity | Information needed | Recommended answer | Recommendation strength |
|---|---|---|---|---|---|

### Step T

- Checked: `.aw/records/plans/pending/20261130-win-tree-01-32weg-ved34-toolhelp32-process-tree-walker-and-per-tree-sampler-for-wind.ipd.md` front matter, `E-01`..`E-05`, `- Scope-Paths:` (2 paths), Set `win-tree` orchestrator `92kot-zeq60`, sibling children `21civ-ton46` and `69tuy-don51`, and backlog item `36sek-roj63`.
1. Yes. Defines the `_WinTreeSample` and `_sample_tree_windows(pid=None)` contract in `src/pubrun/capture/resources.py` that sibling child `21civ-ton46` (Order 2) directly calls (and whose scope fence stops if the shape differs).
2. No. Adds private Win32 resource-sampling helpers and unit tests; does not touch redaction, leak sanitization, commits, worktree isolation, merges, or sandbox guards.
3. No. Contains 5 E-items across 4 task groups and 2 `Scope-Paths` (`src/pubrun/capture/resources.py`, `tests/test_resources_windows_tree.py`; `- Size assessment: standard`).
4. Yes. `- Scope-Paths:` explicitly lists both files.
5. No. Adds only currently uncalled module-level helpers and a new test file without modifying `ResourceWatcher` or existing recorded outputs.

AW-TIER: standard

### Step R1

- Checked: `src/pubrun/capture/resources.py` (`_PROCESS_MEMORY_COUNTERS`, `_WIN_RSS_LOCK`, `_WIN_RSS_API`, `_WIN_FOREIGN_RSS_API`, `_is_valid_pid`, `_get_win32_rss_api`, `_get_win32_foreign_rss_api`, `_get_rss_windows`, `_collect_linux_tree_pids`, `_get_tree_cpu_jiffies_linux`, `ResourceWatcher._poll_cpu`, `ResourceWatcher._poll_tree_rss`, `ResourceWatcher._poll_tree_cpu`), `tests/test_platform_capture_seams.py` (`test_get_rss_windows_ctypes_and_wmic_fallback`, `test_windows_foreign_pid_cpu_delta_and_handle_cleanup`), `tests/test_resources.py`, `tests/test_exec_foundation.py`, `.github/workflows/ci.yml` (`typecheck` job), `docs/architecture.md#22. Guiding Principles and Design Decisions`, backlog item `36sek-roj63`, and Set `win-tree` siblings `92kot-zeq60`, `21civ-ton46`, and `69tuy-don51`.
- Verified: every cited file, symbol, and cross-plan interface matches (`21civ-ton46` calls `_sample_tree_windows(self._root_pid)` and reads `_WinTreeSample.rss_bytes` and `cpu_100ns`, matching `E-04`). Verified Win32 `PROCESSENTRY32W` C ABI field order, alignment, and byte sizes (`568` on 64-bit Windows LLP64, `556` on 32-bit Windows ILP32).

### Step R2

- Checked: `aw ipd lint --phase author --agent` (clean, exit 0, 0 findings), 1:1 E/V bijection (`E-01`..`E-05` <-> `V-01`..`V-05`, `Highest E allocated: 05`), `- Scope-Paths:` (2 paths), `- Item-Dependencies: none`, evidence feasibility in `V-01`..`V-05`, CI `typecheck` commands, and S7 execution contract.
- Found: `V-02` contradicted `E-02` by requiring `CloseHandle` once on `INVALID_HANDLE_VALUE`/`0` snapshot failures (`PR-001`), `V-01`/`E-05` size-skip condition mishandled 32-bit Windows and 32-bit POSIX (`PR-002`), `## Required tests / validation` command 3 and `V-05` omitted `mypy --python-version 3.10` (`PR-003`), and gate clause 5 did not explicitly forbid hand-rolled `git mv` (`PR-005`). All fixed in place.

### Step R3

- Checked: security, memory/handle safety, and privacy across `E-01`..`E-05` (full form), including least-privilege `OpenProcess` rights (`PROCESS_QUERY_LIMITED_INFORMATION`), PID validation (`_is_valid_pid(pid, max_pid=0xFFFFFFFF)`), handle leak prevention (`finally: CloseHandle`), creation-time guard against PID reuse, zero subprocess spawning, and fail-open `None` degradation on any exception.
- Found: `E-05`/`V-02` demanded calling `CloseHandle` on `INVALID_HANDLE_VALUE` and `0`, which violates Win32 handle safety (`PR-001`), and `E-03`/`E-05`/`V-03` did not explicitly assert zero `CloseHandle` calls on failed opens or invalid PIDs (`PR-002`). All fixed in place.

### Step R4

- Checked: Engineering Rubric (A correctness/data integrity, C architecture/operability, D anti-regression/domain invariants, E testing/verification, F KISS/UX, right-sizing/conceptual density, and spec/documentation sync) plus alignment with Set `win-tree` (`92kot-zeq60`, `21civ-ton46`, `69tuy-don51`).
- Verified: `_PROCESSENTRY32W` field types and alignment yield 568 bytes on x64/ARM64 Windows and 556 bytes on x86 Windows; `_WIN_RSS_LOCK` reuse introduces no POSIX fork-deadlock risk because WinDLL loading raises `AttributeError` immediately on POSIX; 5 E-items across 4 task groups and 2 `Scope-Paths` are well right-sized (`IPD-Z603`); and `69tuy-don51` carries all documentation updates for the Set. Fixed `PR-001`..`PR-005` in place.

### Step S5

- Checked: `## Open questions` (`OQ-01`, `OQ-02`), `## Deferred / out of scope (with reason)` (`Carrier: 21civ-ton46` and `Carrier-Declined` for Job Object accounting), and findings `PR-001`..`PR-005` (all Low Remediation Risk and fixed in place). Corrected `- Owner: maintainer` to `- Owner: plan author` on `OQ-01` and `OQ-02` (`PR-004`) and recorded both reversible choices in `### Decisions` below. Zero blocking open questions remain.

### Decisions

| ID | Question | Chosen | Alternatives considered | Basis | Reversible |
|---|---|---|---|---|---|
| D-1 | Should Windows tree RSS sum `WorkingSetSize` across tree members (`OQ-01`)? | Sum `WorkingSetSize` from `K32GetProcessMemoryInfo` / `GetProcessMemoryInfo` | Private working set (`PrivateUsage`) or Job Object peak memory | `src/pubrun/capture/resources.py::_get_rss_windows` already reports `WorkingSetSize` as process RSS, matching Linux `/proc/<pid>/statm` and macOS `ps` RSS summation semantics | yes |
| D-2 | Should Windows tree walking use read-only Toolhelp32 (leaving orphaned descendants uncounted, matching Linux) rather than Job Objects (`OQ-02`)? | Read-only Toolhelp32 snapshot with creation-time guard | Win32 Job Object (`AssignProcessToJobObject` / `QueryInformationJobObject`) | `docs/architecture.md#22. Guiding Principles and Design Decisions` principle 1 (never alter/interfere with monitored user processes) and parity with `src/pubrun/capture/resources.py::_collect_linux_tree_pids` | yes |

### Findings

| ID | Severity | Scope | Area | Evidence | Finding | Remediation Risk | Decision | Resolution |
|---|---|---|---|---|---|---|---|---|
| PR-001 | HIGH | IN-SCOPE | `r4-engineering.md` A Correctness & E Testing / `r2-executability.md` | `.aw/records/plans/pending/20261130-win-tree-01-32weg-ved34-toolhelp32-process-tree-walker-and-per-tree-sampler-for-wind.ipd.md:76-81,112,193` (`E-02`, `E-05`, `V-02`) | `E-02` returned `None` when `CreateToolhelp32Snapshot` failed (`None`, `0`, or `INVALID_HANDLE_VALUE`), yet `E-05` and `V-02` demanded that every `_win32_snapshot_children` test (including `INVALID_HANDLE_VALUE` and `0`) assert `CloseHandle` was called once — contradicting `E-02` and violating Win32 handle safety (`CloseHandle(INVALID_HANDLE_VALUE)` raises `STATUS_INVALID_HANDLE` under a debugger). `E-02` also omitted signed `-1` and left whether a raising `Process32NextW` returns `None` or propagates unspecified. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Updated `E-02`, `E-05`, and `V-02` to treat `None`, `0`, `-1`, and `ctypes.c_void_p(-1).value` as failure with zero `CloseHandle` calls, close any valid snapshot handle exactly once in `finally`, and catch `Exception` (logging at `debug` and returning `None`) during snapshot creation or iteration (recommendation strength: `very strong`). |
| PR-002 | MEDIUM | IN-SCOPE | `r4-engineering.md` A Correctness & E Testing | `.aw/records/plans/pending/20261130-win-tree-01-32weg-ved34-toolhelp32-process-tree-walker-and-per-tree-sampler-for-wind.ipd.md:65,70,110,113,188,198` (`E-01`, `E-03`, `E-05`, `V-01`, `V-03`) | `E-05` skipped the `_PROCESSENTRY32W` size check only when `ctypes.sizeof(ctypes.c_ulong) == 8` and asserted `568` when `c_void_p == 8` and `c_ulong == 4`, mishandling 32-bit Windows (`556`, `c_void_p == 4`) and 32-bit POSIX (`c_ulong == 4`, `c_wchar == 4`, 1076 bytes); and `E-03`/`E-05`/`V-03` did not explicitly specify zero `CloseHandle` calls on invalid PIDs and two failed opens. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Updated `E-05` and `V-01` to skip the size check on `sys.platform != "win32"` and assert `568 if ctypes.sizeof(ctypes.c_void_p) == 8 else 556` on Windows, and clarified zero `CloseHandle` calls on invalid PIDs and two failed opens in `E-03`, `E-05`, and `V-03` (recommendation strength: `strong`). |
| PR-003 | MEDIUM | UNDER-SCOPE | `r2-executability.md` / `r4-engineering.md` E Testing | `.aw/records/plans/pending/20261130-win-tree-01-32weg-ved34-toolhelp32-process-tree-walker-and-per-tree-sampler-for-wind.ipd.md:127,161,208` (`## Project conventions`, `## Required tests / validation`, `V-05`) vs `.github/workflows/ci.yml:257-264` | `## Required tests / validation` command 3 and `V-05` checked `mypy --platform linux/win32/darwin` but omitted `mypy --python-version 3.10`, which `.github/workflows/ci.yml` (`typecheck` job) enforces as the Python 3.10 typing floor. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Added `mypy --python-version 3.10` to `## Project conventions discovered (Step 0)`, `## Required tests / validation` command 3, and `V-05` (recommendation strength: `very strong`). |
| PR-004 | LOW | IN-SCOPE | `s5-questions.md` owner attestation rule | `.aw/records/plans/pending/20261130-win-tree-01-32weg-ved34-toolhelp32-process-tree-walker-and-per-tree-sampler-for-wind.ipd.md:169-182` (`OQ-01`, `OQ-02`) vs `.aw/system/workflows/plan-review/steps/s5-questions.md:21` | `OQ-01` and `OQ-02` recorded `- Owner: maintainer` even though they were resolved by the plan author from repository evidence in an unattended graduation run rather than answered by a human maintainer. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Changed `- Owner: maintainer` to `- Owner: plan author` on `OQ-01` and `OQ-02` and recorded both reversible decisions in `### Decisions` above (recommendation strength: `strong`). |
| PR-005 | LOW | IN-SCOPE | `p-proofread.md` / `technical-writing.md` Reqs 1, 11 / `s7-finalize.md` | `.aw/records/plans/pending/20261130-win-tree-01-32weg-ved34-toolhelp32-process-tree-walker-and-per-tree-sampler-for-wind.ipd.md:19,27-33,121,124,127,165,174,181,222` | Line 19 carried legacy `.agents/workflows/` fallback boilerplate; `CPU`, `API`, and `CI` were unexpanded at first prose use and line 165 used `N/A`; several code citations lacked full `path::Symbol` anchors; and gate clause 5 did not explicitly forbid hand-rolled `git mv` to `executed/`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Cleaned line 19, expanded `CPU`, `API`, and `CI` on first prose use, replaced `N/A` with `Not applicable`, standardized code citations to `path::Symbol`, and added explicit `Never hand-roll git mv to executed/.` to gate clause 5 (recommendation strength: `strong`). |

### Step S6

- Checked: Round 1 made no additions or removals of `E-*`/`V-*` items and no changes to `- Scope-Paths:` or `- Item-Dependencies:`. Re-read the complete revised plan and confirmed zero stale wording (no `CloseHandle` on failed snapshot handles, no POSIX 32-bit size bug, no `Owner: maintainer` on author-resolved questions, no legacy `.agents/workflows/` boilerplate, no unexpanded acronyms, no missing `mypy --python-version 3.10`) and zero new questions or ambiguities. Ready to finalize (`Step S7`).

AW-REVIEW: DONE
