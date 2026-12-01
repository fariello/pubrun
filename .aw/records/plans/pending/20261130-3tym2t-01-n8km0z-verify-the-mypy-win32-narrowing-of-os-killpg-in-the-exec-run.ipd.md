# IPD: Verify the mypy win32 narrowing of os.killpg in the exec runner cleanup helper

- Date: 2026-11-30
- Kind: child
- Concern: Static type checking. `mypy --platform win32` must accept the two `os.killpg` calls in the exec runner cleanup helper, because `os.killpg` does not exist on Windows.
- Scope: Confirm that the inline `sys.platform != "win32"` guards on both `os.killpg` calls in `pubrun.exec_wrapper.runner._terminate_and_reap_unawaited_child` are present. Run `mypy` for the host platform, `win32`, and `darwin`, and run `tests/test_exec_runner.py`. Edit the helper only if one of these checks fails.
- Scope-Paths: src/pubrun/exec_wrapper/runner.py
- Item-Dependencies: none
- Status: to-review
- Work-Kind: bug
- Priority: high
- From-Backlog: 3tym2t
- Blocks-Release: next
- Set: 3tym2t
- Order: 1
- Highest E allocated: 04
- Author: opencode
- Id: n8km0z

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md` (`.agents/workflows/technical-writing/technical-writing.md` in a legacy-layout install), including requirement 12 (diagrams).

## Workflow history

- 2026-12-01 draft (opencode): created.
- 2026-12-01 to-review (opencode): authored from backlog item 3tym2t. Authoring found that the fix already landed in commit `5c52a2f` (IPD `jgjmr4`), so this plan verifies the fix and records evidence for the backlog acceptance criteria.

## Goal

Backlog item `3tym2t` reports that `mypy --platform win32` rejects both `os.killpg` calls in `_terminate_and_reap_unawaited_child` with `attr-defined` errors. Commit `5c52a2f` (IPD `jgjmr4`) has already added the inline guards that fix this. This plan proves, with pasted command output, that every acceptance criterion of `3tym2t` holds on the current tree. If a criterion does not hold, the executor applies the minimum guard change.

## Detailed Implementation Checklist (TODO)

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: write for a modest executor that cannot hold much in its head. Each E-item is one step (one concern, about one file, executable in one focused pass) and its V-item names each unit it covers with its own check; a plan stays at about 5 E-items and 8 work Scope-Paths, else split it into more child plans (guidance, `IPD-Z603`). Accepted execution states: blocked, failed, pending, performed; terminal gate demands 'performed'.

### Task group 1: Confirm the guards and the type checks

- [ ] E-01 Inspect both `os.killpg` call sites in `pubrun.exec_wrapper.runner._terminate_and_reap_unawaited_child`. Run `grep -n -B2 "os.killpg" src/pubrun/exec_wrapper/runner.py`. Confirm that each call sits directly inside an `if` statement whose condition begins with `sys.platform != "win32"`, one for `sigterm` and one for `sigkill`.
  - Depends on: none
  - Expected outcome: The grep output shows exactly two `os.killpg` calls. The `if` line above the `os.killpg(pgid, sigterm)` call reads `if sys.platform != "win32" and use_pg and pgid is not None and sigterm is not None:`. The `if` line above the `os.killpg(pgid, sigkill)` call reads `if sys.platform != "win32" and use_pg and pgid is not None and sigkill is not None:`.
  - Execution state: pending
- [ ] E-02 Run `mypy`, `mypy --platform win32`, and `mypy --platform darwin` from the repository root. Each command uses the `[tool.mypy]` configuration in `pyproject.toml`, which checks `src/pubrun` and `hatch_build.py`. Record each exit code.
  - Depends on: E-01
  - Expected outcome: All three commands exit 0 and print `Success: no issues found in <N> source files`. The win32 run prints no `Module has no attribute "killpg"` error.
  - Execution state: pending
- [ ] E-03 Run `python -m pytest tests/test_exec_runner.py -v`.
  - Depends on: E-02
  - Expected outcome: The run exits 0 with no failures and no errors. The test `test_terminate_and_reap_escalates_to_sigkill_when_child_ignores_sigterm` passes on a POSIX host. That test drives the `sigkill` process-group branch of the helper, so it shows that POSIX runtime behavior is unchanged.
  - Execution state: pending

### Task group 2: Conditional repair

- [ ] E-04 Repair the guards only if E-01, E-02, or E-03 failed. If all three met their expected outcomes, write "no change required" in the execution notes, leave `src/pubrun/exec_wrapper/runner.py` unmodified, and mark this item performed. If a check failed, add an inline `sys.platform != "win32"` condition, or replace the call with a `getattr(os, "killpg", None)` lookup, at each failing `os.killpg` call site. The change must not alter runtime behavior on POSIX or Windows. Then re-run E-02 and E-03 and commit through `aw commit <this-plan> -- src/pubrun/exec_wrapper/runner.py`.
  - Depends on: E-03
  - Expected outcome: Either the note "no change required" and an unmodified `src/pubrun/exec_wrapper/runner.py`, or a diff limited to the guard conditions on the `os.killpg` call sites, followed by a passing re-run of E-02 and E-03.
  - Execution state: pending

The following diagram shows the order of the steps and the repair branch.

```mermaid
flowchart TD
    A[E-01 Inspect os.killpg guards] --> B[E-02 Run mypy for host, win32, darwin]
    B --> C[E-03 Run tests/test_exec_runner.py]
    C --> D{E-04 Did E-01, E-02, or E-03 fail?}
    D -->|No| E[Record no change required]
    D -->|Yes| F[Add inline guard at failing os.killpg call site]
    F --> B
```

## Project conventions discovered (Step 0)

- `pyproject.toml` `[tool.mypy]` sets `files = ["src/pubrun", "hatch_build.py"]`, so a bare `mypy` command checks the whole package.
- The CI workflow `.github/workflows/ci.yml` runs `mypy`, `mypy --python-version 3.10`, `mypy --platform win32`, and `mypy --platform darwin` on Python 3.12. A regression in the win32 check fails CI.
- mypy narrows a platform-specific attribute only through an inline `sys.platform` comparison in the condition of the enclosing `if`. A comparison stored in a local boolean (here `use_pg`) is not narrowed. This is why the original code failed.
- `AGENTS.md` "Matrix-validation discipline" says that cross-platform behavior must be confirmed on the full CI matrix. A maintainer push is required for that confirmation, and this plan does not push.

## Findings

| ID | Finding | Evidence |
| --- | --- | --- |
| F-01 | Commit `2eae772` (IPD `561xy8`) introduced both `os.killpg` calls, guarded only by the stored boolean `use_pg`. | `git show 2eae772:src/pubrun/exec_wrapper/runner.py` shows `if use_pg and pgid is not None and sigterm is not None:` and the matching `sigkill` condition. |
| F-02 | Commit `5c52a2f` (IPD `jgjmr4`) prefixed both conditions with `sys.platform != "win32"`. | `git show 5c52a2f -- src/pubrun/exec_wrapper/runner.py`. The `jgjmr4` plan in `.aw/records/plans/executed/` records this as a `Scope-Exceeded` change for backlog `3tym2t`. |
| F-03 | On the current tree, at authoring time (2026-12-01), `mypy`, `mypy --platform win32`, and `mypy --platform darwin` each printed `Success: no issues found in 93 source files` with mypy 2.3.1. | Authoring-time run. The executor re-runs these checks in E-02. |
| F-04 | At authoring time, `python -m pytest tests/test_exec_runner.py -q` printed `52 passed in 6.46s`. | Authoring-time run. The executor re-runs this check in E-03. |

## Proposed changes (ordered, validatable)

1. Verify the existing guards (E-01).
2. Run the three mypy checks (E-02).
3. Run the exec runner tests (E-03).
4. Change `src/pubrun/exec_wrapper/runner.py` only if steps 1 to 3 show a failure (E-04).

No source change is expected, because findings F-02 to F-04 show the fix in place.

## Deferred / out of scope (with reason)

- None.

## Scope check

- Over-scope: none. Refactoring `use_pg` or other code in `_terminate_and_reap_unawaited_child` is not part of this plan, because the backlog item asks only for static narrowing without runtime change.
- CI matrix: no source change is expected, so the plan creates no new cross-platform behavior to confirm. The existing CI job in `.github/workflows/ci.yml` already runs `mypy --platform win32` and `mypy --platform darwin` on every push. If E-04 does change `src/pubrun/exec_wrapper/runner.py`, the executor must state in the execution notes that full CI matrix confirmation is outstanding until a maintainer pushes.
- Under-scope: none. The three mypy checks and the test file named in the backlog acceptance criteria are each covered by an E-item and a V-item.

## Required tests / validation

- `grep -n -B2 "os.killpg" src/pubrun/exec_wrapper/runner.py` shows both inline guards (V-01).
- `mypy`, `mypy --platform win32`, and `mypy --platform darwin` each exit 0 with zero errors (V-02).
- `python -m pytest tests/test_exec_runner.py -v` exits 0 (V-03).
- `git diff` for `src/pubrun/exec_wrapper/runner.py` is empty, or it is limited to the guard conditions (V-04).

## Spec / documentation sync

N/A. The change affects only static type checking of an internal helper. It changes no user-visible behavior, configuration key, default, CLI command, or public API, and no spec describes this helper.

## Open questions

### OQ-01: Does the backlog item still need code work?

- Blocking: no
- Status: resolved
- Owner: none
- Resolution or deferral rationale: No. Commit `5c52a2f` (IPD `jgjmr4`) already added the inline guards (finding F-02), and the three mypy checks pass (finding F-03). This plan verifies that result. E-04 covers the case where the tree has regressed before execution.

## Validation and cross-check (verify before reporting done)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'. Runtime-demonstration reachability rule: for each `V-*` item demanding the software be observed acting (such as a run, a dispatch, or a transition)—as distinct from items demanding a diff, a file's content, or a test result, which are reachable by construction—name the code path that produces the observation or the sibling `E-*` that creates it, else the demand is UNDER-SCOPE.

- [ ] V-01 validates E-01
  - Required evidence: Paste the full output of `grep -n -B2 "os.killpg" src/pubrun/exec_wrapper/runner.py`. It must show exactly two `os.killpg` calls, and each must sit under an `if` line that begins with `if sys.platform != "win32" and`.
  - Observed evidence:
  - Result: pending
- [ ] V-02 validates E-02
  - Required evidence: Paste the output and exit code of each of `mypy`, `mypy --platform win32`, and `mypy --platform darwin`. Each must exit 0 and print `Success: no issues found in <N> source files`. The win32 output must contain no `killpg` error.
  - Observed evidence:
  - Result: pending
- [ ] V-03 validates E-03
  - Required evidence: Paste the summary line of `python -m pytest tests/test_exec_runner.py -v`, which must show zero failures and zero errors, and the exit code 0. Paste the result line for `test_terminate_and_reap_escalates_to_sigkill_when_child_ignores_sigterm`, which must show `PASSED`.
  - Observed evidence:
  - Result: pending
- [ ] V-04 validates E-04
  - Required evidence: Paste the output of `git diff -- src/pubrun/exec_wrapper/runner.py` against the commit at which execution began. It must be empty when E-04 recorded "no change required". Otherwise it must change only the conditions guarding the `os.killpg` calls, and the re-run V-02 and V-03 evidence must also be pasted.
  - Observed evidence:
  - Result: pending

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

A human must approve this plan before execution. The executor performs E-01 to E-04 in order and commits only paths it changed, through `aw commit <this-plan> -- <paths>`. The executor does not push. After every V-item shows `Result: pass` with pasted evidence and `aw ipd lint --phase pre-transition` conforms, the executor moves the plan to `.aw/records/plans/executed/` through the `ipd-lifecycle` terminal transaction.
