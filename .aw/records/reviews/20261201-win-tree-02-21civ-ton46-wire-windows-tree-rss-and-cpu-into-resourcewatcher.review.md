---
subject: 21civ-ton46
subject_type: ipd
---
<!-- aw-managed: review metadata lives in .aw/records/meta/21civ-ton46.jsonl; use aw show 21civ-ton46; agents read .aw/AGENT_QUICKSTART.md -->
# Review findings: ipd 21civ-ton46

## Round 1

### Step P

- Checked: `.aw/records/plans/pending/20261130-win-tree-02-21civ-ton46-wire-windows-tree-rss-and-cpu-into-resourcewatcher.ipd.md` against `.aw/system/workflows/technical-writing/technical-writing.md` requirements 1 through 12 and `.aw/system/workflows/plan-review/steps/p-proofread.md`.
- Found: line 19 carried legacy `.agents/workflows/` fallback boilerplate; `RSS`, `CPU`, `CI`, and `PID` were unexpanded at first prose use and `## Spec / documentation sync` used `N/A` instead of `Not applicable`; several code citations in `## Concern` and `E-02` omitted `path::Symbol` anchors and backlog `36sek-roj63` lacked its file path; and gate clause 5 did not explicitly forbid hand-rolled `git mv` to `executed/` (`PR-005`). The Mermaid flowchart accurately matches the normative flow in `E-01` and `E-02`.

### Proofreading

#### Changes
| Location | Old text summary | New text summary | Reason |
|---|---|---|---|
| Line 19 (now line 21), `## Concern`, `E-02`, `E-04`, `## Project conventions`, `## Spec / documentation sync`, gate clause 5 | Legacy `.agents/workflows/` fallback parenthetical; unexpanded `RSS`, `CPU`, `CI`, `PID`; `N/A`; shorthand citations without `path::Symbol` and unlinked `36sek-roj63`; gate clause 5 omitted hand-rolled `git mv` ban | Clean technical-writing standard pointer; expanded `RSS`, `CPU`, `CI`, `PID`; replaced `N/A` with `Not applicable`; standardized citations to `path::Symbol` and cited `36sek-roj63` path; added `Never hand-roll git mv to executed/.` | `p-proofread.md` Section 11.1, technical writing Reqs 1 and 11, and S7 execution contract (`PR-005`) |
| `E-03` | Faked only `_sample_tree_windows` and a fixed `perf_counter` sequence with `watcher._sys_plat = "win32"` on Linux without stubbing `_get_rss_windows`, causing `_poll_rss()` to return `-1` (`updated = False`, suppressing `resource_sample` emission, spawning `wmic` fallback, and risking `_aborted_due_to_failures` skipping `stop()`'s final `end_tree_rss_bytes`) and risking clock/sample exhaustion in `start()`/`stop()` | Specified stubbing `resources._get_rss_windows` to return a positive RSS (e.g. `1024`) and using an unbounded monotonic `perf_counter` and non-exhausting `_sample_tree_windows` in the threaded `start()`/`stop()` schema test | Prevents deterministic test failures and flakiness on Linux (`PR-001`) |
| `E-01`, `E-02` | `_poll_tree_rss` lacked `try`/`except Exception` on `win32` (risking dropping `end_rss_bytes`/`peak_rss_bytes` in `stop()`); `E-02` did not require `_MISSING` sentinel check when passing `win_sample` (risking triple `_sample_tree_windows` calls on `None`/error); `_poll_tree_cpu` read `perf_counter()` before checking `None` and did not guard negative `cpu_100ns` | Wrapped `_poll_tree_rss` `win32` branch in `try`/`except Exception` (debug log, return `0`), used `win_sample: Any = _MISSING` and passed `win_sample=win_sample` whenever `win_sample is not _MISSING`, checked `win_sample is None` before `perf_counter()`, and guarded `cpu_100ns < 0` in `_poll_tree_cpu` | Preserves `stop()` final RSS capture, guarantees single snapshot on failure, and matches Linux `jiffies >= 0` guard (`PR-002`) |
| `## Required tests / validation`, `E-03`, `V-01`, `V-02`, `V-04` | Omitted `mypy --python-version 3.10`; `E-03`/`V-01`/`V-02` omitted raising `_sample_tree_windows` in `_poll_tree_rss`, single-call assertions on `None`/raising in `_update_metrics`, and replaced `_poll_tree_cpu` lambda test | Added `mypy --python-version 3.10` and added the targeted assertions to `E-03`, `V-01`, `V-02`, and `V-04` | Matches `.github/workflows/ci.yml` `typecheck` floor and ensures complete E/V coverage (`PR-003`) |
| `OQ-01` | Recorded `- Owner: maintainer` on author-resolved question | Changed `- Owner:` to `plan author` and recorded reversible decision `D-1` in `### Decisions` | `s5-questions.md` item 5 owner attestation rule (`PR-004`) |

#### Issues
| ID | Location | Ambiguity | Information needed | Recommended answer | Recommendation strength |
|---|---|---|---|---|---|

### Step T

- Checked: `.aw/records/plans/pending/20261130-win-tree-02-21civ-ton46-wire-windows-tree-rss-and-cpu-into-resourcewatcher.ipd.md` front matter, `E-01`..`E-04`, `- Scope-Paths:` (3 paths), Set `win-tree` orchestrator `92kot-zeq60`, dependency `32weg-ved34`, sibling `69tuy-don51`, and backlog item `36sek-roj63`.
1. Yes. Changes Windows runtime manifest output (`resources.peak_tree_rss_bytes`, `end_tree_rss_bytes`, `peak_tree_cpu_percent`) and `resource_sample` event payloads (`tree_rss_bytes`, `tree_cpu_percent`) under `scope = "tree"` (within existing `schemas/manifest.schema.json`), and downstream documentation child `69tuy-don51` depends on these `win32` branches.
2. No. Modifies `src/pubrun/capture/resources.py` and two test files; does not touch redaction, leak sanitization, commits, worktree isolation, merges, or sandbox guards.
3. No. Contains 4 E-items across 3 task groups and 3 `Scope-Paths` (`src/pubrun/capture/resources.py`, `tests/test_resources_windows_tree.py`, `tests/test_exec_foundation.py`; `- Size assessment: standard`).
4. Yes. `- Scope-Paths:` lists all 3 files.
5. Yes (bounded). An unhandled exception in `_poll_tree_rss` during `stop()` can drop final `end_rss_bytes`/`peak_rss_bytes`, or a broken poller signature can break existing tests or Linux/macOS capture; all edits are local and reversible.

AW-TIER: standard

### Step R1

- Checked: hardened dependency plan `.aw/records/plans/pending/20261130-win-tree-01-32weg-ved34-toolhelp32-process-tree-walker-and-per-tree-sampler-for-wind.ipd.md`, Set `win-tree` orchestrator `92kot-zeq60`, sibling `69tuy-don51`, backlog item `36sek-roj63`, `src/pubrun/capture/resources.py` (`_MISSING`, `ResourceWatcher.__init__`, `_poll_rss`, `_poll_cpu`, `_poll_tree_rss`, `_poll_tree_cpu`, `_update_metrics`, `stop`, `to_manifest_dict`, `_ORIG_POLL_TREE_RSS`, `_ORIG_POLL_TREE_CPU`), `src/pubrun/exec_wrapper/runner.py` (`ResourceWatcher` construction with `scope=eff_scope`, `root_pid=run_rec.child_pid`), `tests/test_exec_foundation.py` (`_resources_subschema`, `_FakeTracker`, `TestResourceWatcherTargetPid`), and `.github/workflows/ci.yml` (`typecheck` job).
- Verified: `_MISSING` already exists at `src/pubrun/capture/resources.py:46`, `_ORIG_POLL_TREE_RSS`/`_ORIG_POLL_TREE_CPU` exist at lines 1226-1227, exact comments in `_poll_tree_rss:846`, `_poll_tree_cpu:850-858`, and `to_manifest_dict:1179` match, `tests/test_exec_foundation.py:110,116,188` carry the exact `win32` guard/skipif/linux-only lines `E-04` edits, `runner.py:1105-1116` already defaults `scope` to `"tree"`, and `32weg-ved34` exports `_WinTreeSample(pids, rss_bytes, cpu_100ns)` and `_sample_tree_windows(pid=None)`.

### Step R2

- Checked: `aw ipd lint --phase author --agent` (clean, exit 0, 0 findings), 1:1 E/V bijection (`E-01`..`E-04` <-> `V-01`..`V-04`, `Highest E allocated: 04`), `- Scope-Paths:` (3 paths), `- Item-Dependencies: executed:32weg-ved34`, evidence feasibility and runtime-demonstration reachability (all V-items verify pytest/mypy output on Linux and explicitly mark Windows CI confirmation outstanding), CI `typecheck` parity, and S7 execution contract.
- Found: `E-03` tests on Linux would fail or flake because `_get_rss_windows` was unstubbed and `perf_counter` was finite (`PR-001`), `## Required tests / validation` command 4 and `V-04` omitted `mypy --python-version 3.10` (`PR-003`), `V-01`/`V-02` missed key exception/sentinel/poller cases (`PR-003`), and gate clause 5 omitted `Never hand-roll git mv to executed/.` (`PR-005`). All fixed in place.

### Step R3

- Checked: security, reliability, and privacy across `E-01`..`E-04` (full form): exception isolation (`try`/`except Exception` with debug logging and safe fallback `0`/`0.0` so capture failures never affect the user's program per `docs/architecture.md#22. Guiding Principles and Design Decisions` principle 1), zero new subprocesses or external dependencies, no sensitive data added to manifest or events (only numeric `rss_bytes` and `cpu_percent`), and no weakening of Linux/macOS behavior.
- Found: `_poll_tree_rss` lacked `try`/`except Exception` on `win32` (risking aborting `stop()`'s final measurement block) and `E-02` risked triple snapshot calls on snapshot failure (`PR-002`). Fixed in place.

### Step R4

- Checked: Engineering Rubric (A correctness/data integrity, C architecture/operability, D anti-regression/domain invariants, E testing/verification, F KISS/UX, right-sizing/conceptual density, and spec/documentation sync) plus alignment with Set `win-tree` (`92kot-zeq60`, `32weg-ved34`, `69tuy-don51`).
- Found: `E-03` Linux test harness defects (`PR-001`), `_poll_tree_rss` exception safety and `_MISSING` sentinel propagation in `_update_metrics` (`PR-002`), and `mypy --python-version 3.10` / test gaps (`PR-003`). All fixed in place. Confirmed 4 cohesive E-items across 3 files are well right-sized (`IPD-Z603`) and `69tuy-don51` carries all documentation sync for the Set.

### Step S5

- Checked: `## Open questions` (`OQ-01`), `## Deferred / out of scope (with reason)` (all three entries carry explicit `- Carrier:` or `- Carrier-Declined:` declarations), and findings `PR-001`..`PR-005` (all Low Remediation Risk and fixed in place). Changed `OQ-01` `- Owner: maintainer` to `- Owner: plan author` (`PR-004`) and recorded reversible decision `D-1` in `### Decisions` below. Zero blocking open questions remain.

### Decisions

| ID | Question | Chosen | Alternatives considered | Basis | Reversible |
|---|---|---|---|---|---|
| D-1 | Can `21civ-ton46` finalize locally on Linux with fake-based tests while recording real-Windows Toolhelp32 CI verification as outstanding (`OQ-01`)? | Execute and validate locally with fake Win32 tests on Linux, enable both real-process tree tests on Windows in `tests/test_exec_foundation.py`, and record Windows CI matrix confirmation as outstanding until the maintainer pushes | Block execution until a local Windows host is available | `AGENTS.md#Matrix-validation discipline` (executor never pushes; maintainer confirms 3-OS CI matrix after push) and Set `win-tree` orchestrator `92kot-zeq60` `OQ-01` | yes |

### Findings

| ID | Severity | Scope | Area | Evidence | Finding | Remediation Risk | Decision | Resolution |
|---|---|---|---|---|---|---|---|---|
| PR-001 | HIGH | IN-SCOPE | `r4-engineering.md` A Correctness & E Testing / `r2-executability.md` | `.aw/records/plans/pending/20261130-win-tree-02-21civ-ton46-wire-windows-tree-rss-and-cpu-into-resourcewatcher.ipd.md:75-81` (`E-03`) vs `src/pubrun/capture/resources.py::ResourceWatcher._poll_rss:661-670`, `ResourceWatcher._update_metrics:1031-1064`, `ResourceWatcher.stop:1097-1112` | `E-03` tests `ResourceWatcher` on Linux with `watcher._sys_plat = "win32"` while stubbing only `_sample_tree_windows` and `time.perf_counter`, leaving `_get_rss_windows` unstubbed. On Linux with `_sys_plat == "win32"`, `_poll_rss()` calls `_get_rss_windows()`, which fails and returns `-1`, leaving `updated = False` (suppressing `resource_sample` event emission whenever `cpu_pct == 0.0`), attempting `wmic` fallback subprocesses, and triggering `_aborted_due_to_failures` after `max_failures` polls (causing `stop()` to skip final `end_tree_rss_bytes`). In addition, a finite `perf_counter` or sample sequence in the threaded `start()`/`stop()` test can be exhausted by `_poll_cpu()` or background ticks. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Updated `E-03` to stub `resources._get_rss_windows` with a positive RSS (for example `1024`) and to use an unbounded monotonic fake `perf_counter` and non-exhausting fake `_sample_tree_windows` in the threaded `start()`/`stop()` schema test (recommendation strength: `very strong`). |
| PR-002 | HIGH | IN-SCOPE | `r4-engineering.md` A Correctness & C Operability | `.aw/records/plans/pending/20261130-win-tree-02-21civ-ton46-wire-windows-tree-rss-and-cpu-into-resourcewatcher.ipd.md:56-57,66-67` (`E-01`, `E-02`) vs `src/pubrun/capture/resources.py::ResourceWatcher.stop:1101-1113` | `_poll_tree_rss`'s `win32` branch lacked `try`/`except Exception` (so an exception during `stop()` at `resources.py:1102` jumps to the outer handler and drops `end_rss_bytes`/`peak_rss_bytes`); `E-02` did not require checking `win_sample is not _MISSING` (so a naive `win_sample is not None` check would redundantly call `_sample_tree_windows` two extra times whenever a snapshot returned `None` or raised); and `_poll_tree_cpu` read `time.perf_counter()` before checking `win_sample is None` and lacked a `cpu_100ns < 0` guard. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Wrapped `_poll_tree_rss`'s `win32` branch in `try`/`except Exception` (debug log, return `0`), typed `win_sample: Any = _MISSING` and specified passing `win_sample=win_sample` whenever `win_sample is not _MISSING`, checked `win_sample is None` before `time.perf_counter()`, and guarded `cpu_100ns < 0` in `_poll_tree_cpu` (recommendation strength: `very strong`). |
| PR-003 | MEDIUM | UNDER-SCOPE | `r2-executability.md` / `r4-engineering.md` E Testing | `.aw/records/plans/pending/20261130-win-tree-02-21civ-ton46-wire-windows-tree-rss-and-cpu-into-resourcewatcher.ipd.md:76-82,136,157,162,172` (`E-03`, `## Required tests / validation`, `V-01`, `V-02`, `V-04`) vs `.github/workflows/ci.yml:257-264` | `## Required tests / validation` command 4 and `V-04` omitted `mypy --python-version 3.10` (enforced by CI's `typecheck` job and aligned with `32weg-ved34`), and `E-03`/`V-01`/`V-02` omitted assertions for a raising `_sample_tree_windows` in `_poll_tree_rss`, single-call behavior in `_update_metrics` when `_sample_tree_windows` returns `None` or raises, and a replaced `_poll_tree_cpu` lambda. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Added `mypy --python-version 3.10` to `## Required tests / validation` command 4 and `V-04`, and added the targeted assertions to `E-03`, `V-01`, and `V-02` (recommendation strength: `strong`). |
| PR-004 | LOW | IN-SCOPE | `s5-questions.md` owner attestation rule | `.aw/records/plans/pending/20261130-win-tree-02-21civ-ton46-wire-windows-tree-rss-and-cpu-into-resourcewatcher.ipd.md:145-150` (`OQ-01`) vs `.aw/system/workflows/plan-review/steps/s5-questions.md:21` | `OQ-01` recorded `- Owner: maintainer` even though it was resolved by the plan author during unattended graduation rather than answered by a human maintainer. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Changed `- Owner: maintainer` to `- Owner: plan author` on `OQ-01` and recorded reversible decision `D-1` in `### Decisions` above (recommendation strength: `strong`). |
| PR-005 | LOW | IN-SCOPE | `p-proofread.md` / `technical-writing.md` Reqs 1, 11 / `s7-finalize.md` | `.aw/records/plans/pending/20261130-win-tree-02-21civ-ton46-wire-windows-tree-rss-and-cpu-into-resourcewatcher.ipd.md:5,19,90,95,141,186` | Line 19 carried legacy `.agents/workflows/` fallback boilerplate; `RSS`, `CPU`, `CI`, and `PID` were unexpanded at first prose use and line 141 used `N/A`; several code citations omitted `path::Symbol` anchors and `36sek-roj63` lacked its file path; and gate clause 5 did not explicitly forbid hand-rolled `git mv` to `executed/`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Cleaned line 19, expanded `RSS`, `CPU`, `CI`, and `PID` on first prose use, replaced `N/A` with `Not applicable`, standardized code citations to `path::Symbol` and cited `36sek-roj63`'s path, and added `Never hand-roll git mv to executed/.` to gate clause 5 (recommendation strength: `strong`). |

### Step S6

- Checked: Round 1 made no additions or removals of `E-*`/`V-*` items and no changes to `- Scope-Paths:` or `- Item-Dependencies:`. Re-read the complete revised plan (lines 1-189) and confirmed zero stale wording (unstubbed `_get_rss_windows` fixed, `_poll_tree_rss` exception-safe, `_MISSING` sentinel explicit, `mypy --python-version 3.10` added, `OQ-01` owner corrected, acronyms expanded, boilerplate removed) and zero new open questions or ambiguities. Ready to finalize (`Step S7`).

AW-REVIEW: DONE
