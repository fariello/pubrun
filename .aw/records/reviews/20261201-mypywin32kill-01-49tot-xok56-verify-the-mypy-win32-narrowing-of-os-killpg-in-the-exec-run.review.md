---
subject: 49tot-xok56
subject_type: ipd
---
<!-- aw-managed: review metadata lives in .aw/records/meta/49tot-xok56.jsonl; use aw show 49tot-xok56; agents read .aw/AGENT_QUICKSTART.md -->
# Review findings: ipd 49tot-xok56

## Round 1

### Step P

- Checked: `.aw/records/plans/pending/20261130-mypywin32kill-01-49tot-xok56-verify-the-mypy-win32-narrowing-of-os-killpg-in-the-exec-run.ipd.md` against `.aw/system/workflows/technical-writing/technical-writing.md` requirements 1 through 12 and `.aw/system/workflows/plan-review/steps/p-proofread.md`.
- Found: two em dashes on line 126 triggered `IPD-C802` advisories; line 20 carried legacy `.agents/workflows/` fallback boilerplate; first-use acronyms (`IPD`, `POSIX`, `CI`) were unexpanded; Python symbols used dotted module paths or bare names instead of `path::Symbol`; `OQ-01` had `- Owner: none`; `E-04` used `<this-plan>` instead of `49tot-xok56`; and the Mermaid flowchart disagreed with `E-04` and bypassed `E-01` on the repair loop (`PR-001`, `PR-004`).

### Proofreading

#### Changes
| Location | Old text summary | New text summary | Reason |
|---|---|---|---|
| Line 20 | Included legacy `.agents/workflows/` fallback path parenthetical | Clean technical-writing standard pointer | Remove unnecessary boilerplate (`PR-004`) |
| `Scope`, `## Goal`, `E-01`, `E-03`, `E-04`, `## Project conventions`, `## Scope check`, `## Spec / documentation sync`, `V-03` | Used dotted or bare symbol names (`_terminate_and_reap_unawaited_child`) and unexpanded `IPD`, `POSIX`, `CI` | Standardized to `src/pubrun/exec_wrapper/runner.py::_terminate_and_reap_unawaited_child` and expanded acronyms on first prose use | `p-proofread.md` Section 11.1 and technical writing Req 1 (`PR-004`) |
| `E-01`, `E-04`, Mermaid diagram, `## Proposed changes`, `## Required tests / validation`, `V-01`, `V-04` | `E-04` permitted `getattr(os, "killpg", None)` (conflicting with `V-01` and flowchart), skipped re-running `E-01`, used regex `grep` and bare `git diff --`, and used `<this-plan>` | Recorded `<start-sha>` in `E-01`, used `grep -n -B2 -F`, restricted `E-04` repair to inline `sys.platform != "win32"` guards with re-run of `E-01..E-03` (`F --> A`), and used `git diff <start-sha> --` in `V-04` | Eliminates internal contradictions and aligns diagram with text (`PR-001`) |
| `E-03`, `V-02`, `V-03` | `V-03` used hardcoded test name as binding bar and unconditionally demanded `PASSED` without noting Windows skip | Demanded pinned behavior and mechanism re-derived at execution time (test name as non-binding pointer), stated POSIX `PASSED` vs Windows `SKIPPED`, and noted `<N>` re-derivation in `V-02` | `r2-executability.md` live-artifact/test-name convention (`PR-002`) |
| `OQ-01` | `- Owner: none` | `- Owner: plan author (opencode)` | Accurately attributes evidence-based resolution (`PR-004`) |
| `## Validation and cross-check` (line 126) | Two em dashes in reachability rule (`IPD-C802`) | Replaced with commas | Clears both `IPD-C802` advisories (`PR-004`) |
| `## Approval and execution gate` | Single paragraph omitting resolved-OQ check, `--scope-reason`/`--scope-ack`, hard-MUST honesty rule, and conditional finalize ownership | Numbered five-clause S7 execution contract naming `49tot-xok56` | Satisfies Plan Review S7 execution contract (`PR-003`) |

#### Issues
| ID | Location | Ambiguity | Information needed | Recommended answer | Recommendation strength |
|---|---|---|---|---|---|

### Step T

- Checked: `.aw/records/plans/pending/20261130-mypywin32kill-01-49tot-xok56-verify-the-mypy-win32-narrowing-of-os-killpg-in-the-exec-run.ipd.md` front matter, `E-01..E-04`, `- Scope-Paths:`, `- Item-Dependencies:`, backlog item `12mod-map57`, executed plan `30duh-qaz42`, commit `5c52a2f`, and `src/pubrun/exec_wrapper/runner.py::_terminate_and_reap_unawaited_child`.
1. No. The plan verifies static `mypy` narrowing on two `os.killpg` calls in an internal helper (and conditionally repairs only those guard conditions if a check fails); no spec, public CLI/API interface, file format, or configuration key changes.
2. No. `src/pubrun/exec_wrapper/runner.py::_terminate_and_reap_unawaited_child` handles unawaited child cleanup on pre-wait exception and does not touch private-data guards, commit helpers, worktree isolation, merges to main, or sandbox policy.
3. No. Four small `E-*` items in two task groups targeting one file (`src/pubrun/exec_wrapper/runner.py`), with zero source edits expected because commit `5c52a2f` already landed the fix.
4. Yes. `- Scope-Paths:` lists `src/pubrun/exec_wrapper/runner.py`.
5. No. The expected path makes no code changes; even the conditional repair path alters only the inline `sys.platform != "win32"` guard condition on two `os.killpg` calls, cannot lose data, and is trivially reversible.

AW-TIER: simple

### Step Q

- Checked: `src/pubrun/exec_wrapper/runner.py:659-737` (`_terminate_and_reap_unawaited_child`, guards at lines 685 and 716, `os.killpg` calls at lines 687 and 718), `src/pubrun/exec_wrapper/signals.py:140-165` (already guarded by early `win32` return), `tests/test_exec_runner.py:1114-1144` (`test_terminate_and_reap_escalates_to_sigkill_when_child_ignores_sigterm` with `@pytest.mark.skipif(sys.platform == "win32", ...)`), `pyproject.toml:125-128` (`[tool.mypy]`), `.github/workflows/ci.yml:245-268` (`typecheck` job), `.aw/records/backlog/graduated/20261130-mypywin32kill-01-12mod-map57-fix-mypy-platform-win32-os-killpg-attr-defined-err.backlog.md`, `.aw/records/plans/executed/20261128-a1128-bugs-06-30duh-qaz42-fix-cli-selector-report-diagnostics-hydration-and-methods-bu.ipd.md`, `git show 2eae772` and `git show 5c52a2f`, and ran `mypy --platform win32 src/pubrun/exec_wrapper/runner.py` (exit 0, `Success: no issues found in 1 source file`).
- Verified: Both inline `sys.platform != "win32"` guards from commit `5c52a2f` (`30duh-qaz42`) are present and pass `mypy --platform win32`; no other unguarded `os.killpg` calls exist in `src/pubrun/`. Runtime cleanup behavior on POSIX and Windows is unaffected because `use_pg` already incorporates `sys.platform != "win32"`. Identified four plan-quality and contract defects (`PR-001..PR-004`), all Low Remediation Risk and fixed in place.

### Step S5

- Checked: `## Open questions` (`OQ-01` is `Status: resolved`, `Blocking: no`, substantiated by commit `5c52a2f` and live `mypy --platform win32` verification), `## Deferred / out of scope (with reason)` (`None.`), and findings `PR-001..PR-004` (all fixed in place). Zero blocking open questions or human decisions remain.

### Findings

| ID | Severity | Scope | Area | Evidence | Finding | Remediation Risk | Decision | Resolution |
|---|---|---|---|---|---|---|---|---|
| PR-001 | MEDIUM | IN-SCOPE | `r2-executability.md` / `technical-writing.md` Req 12(d)-(e) | `.aw/records/plans/pending/20261130-mypywin32kill-01-49tot-xok56-verify-the-mypy-win32-narrowing-of-os-killpg-in-the-exec-run.ipd.md:37-40,52-55,59-67,128-131,140-143` (`E-01`, `E-04`, Mermaid flowchart, `V-01`, `V-04`) | `E-04` permitted a `getattr(os, "killpg", None)` rewrite that contradicts `E-01`/`V-01` (which demand two `os.killpg` calls under `if sys.platform != "win32" and`) and the Mermaid flowchart; `E-04` and the flowchart looped back to `E-02` instead of `E-01` after repair; `E-01`/`V-01` used regex `grep` (`"os.killpg"` without `-F`); and `V-04` ran bare `git diff --` without a recorded `<start-sha>`, which would appear empty after an `E-04` commit. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Recorded `<start-sha>` in `E-01`, used `grep -n -B2 -F "os.killpg"`, restricted `E-04` repair to inline `sys.platform != "win32"` guards with re-runs of `E-01..E-03` (`F --> A` in the flowchart), and updated `V-04` to diff against `<start-sha>` and require re-pasted `V-01..V-03` evidence plus a CI-matrix note if modified (recommendation strength: `very strong`). |
| PR-002 | MEDIUM | IN-SCOPE | `r2-executability.md` Live-artifact / test-name convention | `.aw/records/plans/pending/20261130-mypywin32kill-01-49tot-xok56-verify-the-mypy-win32-narrowing-of-os-killpg-in-the-exec-run.ipd.md:45-48,136-139` (`E-03`, `V-03`) vs `tests/test_exec_runner.py:1114-1144` (`test_terminate_and_reap_escalates_to_sigkill_when_child_ignores_sigterm`) | `V-03` treated a hardcoded test function name as a binding bar instead of demanding the pinned behavior and mechanism re-derived at execution time, and unconditionally required `PASSED` even though `tests/test_exec_runner.py:1114` skips the test on `win32`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Rewrote `E-03` and `V-03` to specify the pinned `SIGTERM`-to-`SIGKILL` escalation and reaping behavior with the function name as a non-binding pointer re-derived at execution time, stating POSIX `PASSED` vs Windows `SKIPPED`, and clarified `<N>` re-derivation in `V-02` (recommendation strength: `very strong`). |
| PR-003 | MEDIUM | UNDER-SCOPE | Plan Review S7 execution contract | `.aw/records/plans/pending/20261130-mypywin32kill-01-49tot-xok56-verify-the-mypy-win32-narrowing-of-os-killpg-in-the-exec-run.ipd.md:145-150` (`## Approval and execution gate`) | Execution gate omitted resolved-open-questions confirmation, the `- Scope-Paths:` fence with `--scope-reason`/`--scope-ack` (needed when `runner.py` is unmodified), the explicit hard-MUST runner-output honesty rule, and conditional runner/executor ownership of `aw ipd finalize` (instead unconditionally instructing the executor to move the plan). | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Replaced the gate paragraph with a numbered five-clause S7 execution contract naming `49tot-xok56`, covering approval/open questions, `--scope-reason`/`--scope-ack`, hard-MUST pasted output, path-scoped `aw commit 49tot-xok56` with never-push, and conditional `aw ipd finalize` / automated-lane ownership without hand-rolled `git mv` (recommendation strength: `very strong`). |
| PR-004 | LOW | IN-SCOPE | `IPD-C802` / `p-proofread.md` / `technical-writing.md` Reqs 1, 7, 11 | `.aw/records/plans/pending/20261130-mypywin32kill-01-49tot-xok56-verify-the-mypy-win32-narrowing-of-os-killpg-in-the-exec-run.ipd.md:6,20,29,37,47,72,121,126` | Line 126 had two em dashes (`IPD-C802`), line 20 had legacy `.agents/workflows/` boilerplate, first-use acronyms (`IPD`, `POSIX`, `CI`) were unexpanded, Python citations used dotted or bare names instead of `path::Symbol`, `OQ-01` listed `- Owner: none`, and `E-04` used `<this-plan>` instead of `49tot-xok56`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Replaced em dashes with commas (clearing both `IPD-C802` advisories), cleaned line 20, expanded acronyms at first prose use, standardized Python citations to `path::Symbol`, set `OQ-01` `- Owner: plan author (opencode)`, and replaced `<this-plan>` with `49tot-xok56` (recommendation strength: `strong`). |

### Step S6

- Checked: Round 1 made no additions or removals of `E-*`/`V-*` items and no changes to `- Scope-Paths:` or `- Item-Dependencies:`. Re-read the complete revised plan and confirmed zero stale wording (`getattr(os, "killpg", None)`, `<this-plan>`, bare `git diff --`, unescaped `grep`, em dashes on line 126, legacy boilerplate) and zero new questions or ambiguities. Ready to finalize (`Step S7`).

AW-REVIEW: DONE
