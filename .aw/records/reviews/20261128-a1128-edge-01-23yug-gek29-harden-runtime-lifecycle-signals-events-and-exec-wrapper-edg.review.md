---
subject: 23yug-gek29
subject_type: ipd
---
<!-- aw-managed: review metadata lives in .aw/records/meta/23yug-gek29.jsonl; use aw show 23yug-gek29; agents read .aw/AGENT_QUICKSTART.md -->
# Review findings: ipd 23yug-gek29

## Round 1

### Step P

- Checked: the complete text of `.aw/records/plans/pending/20261128-a1128-edge-01-23yug-gek29-harden-runtime-lifecycle-signals-events-and-exec-wrapper-edg.ipd.md` against `.aw/system/workflows/technical-writing/technical-writing.md` requirements 1 through 12. The plan was tracked and unchanged at HEAD `edcd02e`, so no pre-review snapshot commit was needed. Preflight `aw ipd lint --phase author --agent` exited `0` (`outcome: clean`). `aw ipd lint --phase review-finalize --agent` on the unrevised plan exited `1` with `check.ipd-uncarried-obligation` (the `EC-49` deferral had no carrier; `PR-012`). Writing defects: the Goal was one 40-word sentence; the right-sizing sentence differed from `.aw/system/workflows/assess/templates/ipd.md:30`; the only diagram covered one of five changes; E-02 and E-04 each packed three or four obligations into one sentence; several Findings rows stated mechanisms the code does not have (`PR-006`, `PR-008`, `PR-014`).

### Proofreading

#### Changes
| Location | Old text summary | New text summary | Reason |
|---|---|---|---|
| `## Goal` | One long sentence; one diagram for nested signals only | Short sentences that state the outcome contract and the sibling ownership; two diagrams (signal handler, `Run.stop`) whose labels match E-01 and E-02 | Requirements 2, 5, 12 (`PR-014`) |
| Checklist preamble | Non-template right-sizing sentence | Template sentence from `assess/templates/ipd.md:30` | `IPD-Z603` guidance wording (`PR-014`) |
| `E-01`..`E-09` | Five E-items, two of them spanning two to four files and concerns | Nine E-items, each one file or one document set, with numbered expected outcomes | Requirements 2, 6; R6 followability (`PR-010`) |
| `## Findings` EC-01, EC-02, EC-05, EC-06, EC-08 | Mechanism claims not matching the code (pipe lock, `_waitpid_lock` deadlock, single `poll()` call) | Corrected mechanisms, each marked "reproduced in review" where a probe confirmed it | Requirement 11 (`PR-006`, `PR-008`) |
| `## Approval and execution gate` | One paragraph with a hand move to `executed/` | Five-clause execution contract | `s7-finalize.md` gate rule (`PR-013`) |

#### Issues
| ID | Location | Ambiguity | Information needed | Recommended answer | Recommendation strength |
|---|---|---|---|---|---|

### Step T

- Checked: front matter (`- Kind: child`, `- Set: a1128-edge`, `- Order: 1`, `- Item-Dependencies: none`), 8 `- Scope-Paths:`, 5 E-items in 3 task groups before review, orchestrator `16mer-gug58`.

1. Yes: it changes the documented `pubrun.stop()` outcome rule (`docs/api.md:114`, `docs/functional_spec.md:1028`), the reserved run-file list (`docs/api.md:324`), and the manifest outcome of signal-terminated runs.
2. No: it touches no commit, merge, worktree, or sandbox code. It does touch the reconciliation sidecar that `src/pubrun/status.py` trusts.
3. Yes: three task groups across six unrelated modules (`capture/signals.py`, `tracker.py`, `events.py`, `core.py`, `exec_wrapper/runner.py`, `exec_wrapper/signals.py`).
4. Yes: `- Scope-Paths:` lists the six modules and two test files, but omits `config.py`, the documentation, and the extra test suites the change needs.
5. Yes: a signal-handler mistake loses the final manifest of a killed process, and a `Run.stop` mistake records wrong outcomes for every nested run.

AW-TIER: complex

### Step R1

- Checked: every symbol, path, and behavior the plan cites, by reading the code and, where cheap, by a probe script in the gitignored `.aw/state/probe-23yug-gek29/` directory (removed afterwards; no tracked file changed).
  - `src/pubrun/capture/signals.py`: `_LETHAL_SIGNALS` (lines 42-46) holds `SIGTERM`, `SIGHUP`, `SIGUSR1`, `SIGUSR2` only; `_make_handler` `SIG_DFL` branch (lines 422-433) always runs `signal.signal(sig, SIG_DFL); signal.raise_signal(sig)` after `_finalize_active_run()` (lines 121-147), which returns early on its latch. Probe: a `SIGHUP` sent during `SIGTERM` finalization killed the process with exit `129` and left `status.outcome == "running"`. With the E-01 change the same probe exited `143` with outcome `"interrupted"` and both signals recorded.
  - Probe: adding `SIGPIPE` to `_LETHAL_SIGNALS` as the original plan proposed produced `status.outcome == "interrupted"`, contradicting `docs/manifest.md:630` (`SIGPIPE` runs stay `"completed"`, shown as `broken pipe`). Leaving `_fatal_signal` unset for `SIGPIPE` produced `"completed"`, and `RunInfo.status` displayed `broken pipe`. That probe also recorded `signals.exit_code == 0` for a process the signal killed; suppressing `record_exit_code` while a terminating signal is recorded gave `null`, which `docs/manifest.md:351` allows ("Null if unknown") (`PR-001`, `PR-002`). `tests/test_signals.py` passed (`42 passed`) against the probed copy.
  - `src/pubrun/tracker.py` `Run.stop` (lines 2273-2277) assigns `_outcome` before decrementing `ref_count`. Probe: outer `pubrun.start()`, completed inner `tracked_run()`, then an outer `RuntimeError` recorded `"completed"`; the E-02 change recorded `"failed"` (`PR-004`).
  - Whitespace `output_dir`: `src/pubrun/config.py::_expand_output_dir` (line 455) keeps `"   "`; readers at `tracker.py:751`, `tracker.py:1595`, `exec_wrapper/runner.py:749`, `status.py:1465`, `__main__.py:37`, and `report/checks.py:56` use truthiness checks. Probe: `pubrun.start(output_dir="   ")` created a directory named `"   "`; normalizing in `_expand_output_dir` made `resolve_config` return `""` and the run used `<cwd>/runs/` (`PR-005`).
  - `src/pubrun/events.py:121` catches `(TypeError, ValueError, OverflowError)`. Probe: a 5,000-level payload raised `RecursionError` from `emit`; adding `RecursionError` dropped it with the existing warning and the next event was written.
  - `src/pubrun/core.py:1065` `_RESERVED_RUN_FILES` lacks `reconciliation.json`. `report` and `artifact` catch the `ValueError` from `_resolve_within_run_dir` and log `pubrun: failed to write report|artifact ...` (`core.py:1160`, `core.py:1200`). They do not raise, contradicting the original E-03 and V-03 (`PR-006`).
  - `src/pubrun/exec_wrapper/runner.py:766` catches only `OSError`. Probe: `output_dir=5` raised `TypeError` and `"a\x00b"` raised `ValueError` before the child started; with `(OSError, TypeError, ValueError)` both returned the child's exit code `7` in Ghost Mode.
  - `src/pubrun/exec_wrapper/signals.py`: `proc.poll()` at lines 131 and 165, `proc.send_signal` at 151, 167, 173 (CPython's `Popen.send_signal` itself calls `poll()`, bpo-38630); `_translate_status` builds `received_sigs` from the capped list (line 345). Probe: 1,005 `SIGUSR1` records then `SIGTERM` gave `_translate_status(143) == (143, "failed", None)`; tracking seen numbers gave `"interrupted"`. The "`_waitpid_lock` re-entrancy deadlock" claim is false: `Popen._internal_poll` acquires the lock non-blocking (`PR-008`).
  - `EC-05` probe with `console_mode="basic"`: a grandchild holding stdout made `run_exec` block past 15 seconds; skipping `pipe.close()` while the tee thread is alive returned in about 10 seconds. That is the approach `36gib-den99` E-02 already specifies.

### Step R2

- Checked: E/V bijection after revision (`E-01`..`E-09` with `V-01`..`V-09`, `Highest E allocated: 09`); every E-item has `Depends on` and `Execution state`; every V-item names each unit and demands pasted diffs and test output with test names, not a suite-level pass; E-05 depends on every work item and E-09 on the four items that change documented behavior. The original V-03 demanded evidence that cannot exist (a `ValueError` from `report`), and the original V-04 checked four concerns in one item (`PR-006`, `PR-010`). `aw ipd lint --phase review-finalize --agent` on the revised plan: `outcome: clean`, `exit: 0`, two `info` advisories `IPD-Z603` (9 E-items; 12 work Scope-Paths). `python -m pytest --collect-only -q` on the nine suites in E-05: `404 tests collected`.

### Step R3

- Checked: security and privacy effects. `EC-10` closes a path for user code to forge the reconciliation sidecar that `pubrun status` applies to unfinalized runs (`status.py:682`). No change reads secrets, adds egress, or alters redaction. The Ghost Mode warning in E-04 reuses `format_safe_error_detail`, so no raw path leaks beyond today's behavior. No finding.

### Step R4

- Checked: Python 3.8 compatibility (E-08 now names `typing.Set`; `getattr(signal, name, None)` for `SIGBREAK` and `SIGPIPE`), standard-library-only core, `exec_wrapper` stays CLI-only, behavior-based tests only, failure isolation (every new path degrades with an existing warning), three-platform `mypy` per `.github/workflows/ci.yml:257-262`, and the `AGENTS.md` matrix-validation rule for operating-system-dependent signal behavior. The original validation ran plain `mypy` on six files only, omitted the suites that guard the changed contracts (`test_config.py`, `test_explicit_api.py`, `test_capture_isolation.py`, `test_cli.py`), and had no matrix note (`PR-011`).

### Step R5

- Checked: the eight personas against the revised plan.
  - QA: each case now has a named assertion on `manifest.json`, exit status, log text, or files on disk.
  - Software engineer: the whitespace fix sits in the single resolver both config paths call, not in six readers (`PR-005`).
  - Maintainer: `in_signal_finalization()` keeps E-01 valid after `67bev-pux26` E-02 replaces the latch variable (`PR-003`).
  - User and documentation reader: three documents change with the behavior (`PR-009`); the `SIGPIPE` contract in `docs/manifest.md:630` is preserved (`PR-001`).
  - Security: covered in R3.
  - Operations and HPC user: a killed run now leaves a finalized manifest instead of a `"running"` one that later reads as crashed.
  - Release manager: `CHANGELOG.md` has a declined carrier; whole-Set verification stays with `56yej-vod44`.
  - Accessibility: not applicable (no output formatting change).

### Step R6

- Checked: whether to split the plan into a Set. Revision raised the plan to 9 E-items and 12 Scope-Paths, and `IPD-Z603` advises splitting (advisory only). Not recommended: the plan is already one child of the `a1128-edge` Set, its seven fixes share one theme (runtime lifecycle and exec boundaries), each E-item now changes one file or one document set, two of the twelve paths are test files and three are documentation, and no E-item depends on another except E-09 and E-05. Further child plans would add coordination without lowering risk. Recorded as Decision D-4.

### Step R7

- Checked: every pending `a1128` plan whose `- Scope-Paths:` overlaps this plan, for duplicate or conflicting fixes (file overlap alone is handled by the runner and is not a finding).
  - `36gib-den99` E-02 already fixes the `EC-05` pipe-close hang, and `36gib-den99` E-01 and `35jin-qah63` E-02 already remove `proc.poll()` from `_forward_signal_to_child`. The original plan fixed both again and offered two unchosen mechanisms for `EC-05`. Removed from this plan, deferred with `- Carrier: 36gib-den99` (`PR-007`).
  - `36gib-den99` E-01 also edits `_translate_status`; E-08 now states that both changes must survive.
  - `67bev-pux26` E-02 replaces `_finalizing_active_run`; E-01 uses `in_signal_finalization()` (`PR-003`).
  - `69qas-zes57` E-02 handles signal re-entry inside `_finalize_state` and E-04 changes `_merge_and_migrate` on refused migrations. Neither conflicts: E-01 changes the handler, not `_finalize_state`, and E-06 changes the resolver, not `_merge_and_migrate`.
  - Orchestrator `16mer-gug58` row 01 still describes this plan's scope at summary level ("pipe-close deadlock" remains in its summary text). That text is the orchestrator's, outside this review's edit scope; its completion criterion "All runtime lifecycle, signal, event, and `exec_wrapper` edge cases are fixed" stays true across the Set because `36gib-den99` carries `EC-05`.

### Step S5

- Checked: `## Open questions` is `None.`. Every finding had overall Remediation Risk below Medium-High and was fixed in place from repository evidence and probes. The two design choices (the `SIGPIPE` outcome and the `stop()` ranking) follow documented contracts (`docs/manifest.md:630`, `docs/api.md:114-117`) and are recorded as reversible Decisions D-5 and D-6. No human decision remains, so the lane outcome JSON carries `"questions": []`.

### Findings

| ID | Severity | Scope | Area | Evidence | Finding | Remediation Risk | Decision | Resolution |
|---|---|---|---|---|---|---|---|---|
| PR-001 | HIGH | IN-SCOPE | R1 / EC-01 | `src/pubrun/tracker.py:2017-2033`; `docs/manifest.md:630`; review probe | Adding `SIGPIPE` to the finalize-before-re-delivery set, as proposed, makes a `SIGPIPE` run `"interrupted"`, breaking the documented `"completed"` plus `broken pipe` contract. The plan also never stated the outcome of a fatal `SIGINT`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | E-01 items 2 and 4: `SIGPIPE` never sets `_fatal_signal`; `SIGINT` does; V-01 asserts both outcomes (recommendation strength: `strong`). |
| PR-002 | MEDIUM | IN-SCOPE | R1 / EC-01 | `src/pubrun/capture/signals.py:427`, `:290-298`; review probe | A nested signal overwrote `_fatal_signal`, and a signal-killed run recorded `signals.exit_code == 0`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | E-01 items 3 and 5: first terminating signal wins; `exit_code` stays `null` while a terminating signal is recorded (recommendation strength: `medium`). |
| PR-003 | MEDIUM | IN-SCOPE | R7 | `67bev-pux26` E-02 and Proposed change 2 | E-01 would key on `_finalizing_active_run`, which sibling `67bev-pux26` replaces with `_finalizing_thread_ident`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | E-01 item 1 requires the `in_signal_finalization()` function (recommendation strength: `strong`). |
| PR-004 | HIGH | IN-SCOPE | R1 / EC-02 | `src/pubrun/tracker.py:2273-2277`; review probe | The proposed `stop()` rule was ambiguous (a "terminal" outcome while references remain could still overwrite another, and a sticky `"interrupted"` would block a later `"failed"`). | C:Low; U:Low; S:Low; F:Low-Medium; Overall:Low | FIXED | E-02 defines an escalation order (`completed` < `interrupted` < `failed`, `ghost` never replaced) with four asserted cases and keeps the existing nested-run test (recommendation strength: `strong`). |
| PR-005 | HIGH | UNDER-SCOPE | R1 / EC-08 | `src/pubrun/config.py:455-475`; readers at `tracker.py:751`, `:1595`, `runner.py:749`, `status.py:1465`, `__main__.py:37`, `report/checks.py:56`; review probe | Fixing whitespace `output_dir` only in `tracker.py` and `runner.py` would leave `status`, `report`, `__main__`, and `_merge_and_migrate` reading a different directory than the writer. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | New E-06 normalizes in `_expand_output_dir`; added `src/pubrun/config.py` and `docs/configuration.md` to Scope-Paths (recommendation strength: `strong`). |
| PR-006 | MEDIUM | IN-SCOPE | R1 / R2 | `src/pubrun/core.py:1160`, `:1200`; plan lines 61, 136 (before revision) | E-03 and V-03 said `report` and `artifact` "raise `ValueError`"; both log a warning and write nothing, so V-03 demanded impossible evidence. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | E-07 and V-07 assert the warning text and the absent file (recommendation strength: `very strong`). |
| PR-007 | HIGH | IN-SCOPE | R7 | `36gib-den99` E-01, E-02; `35jin-qah63` E-02; plan line 67 (before revision) | `EC-05` (pipe close) and `EC-06` part a (`proc.poll()`) duplicated fixes already owned by sibling plans, and `EC-05` offered two mechanisms without choosing. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Removed both from this plan; deferred with `- Carrier: 36gib-den99` and the probe result (recommendation strength: `strong`). |
| PR-008 | MEDIUM | IN-SCOPE | R1 / EC-06 | `src/pubrun/exec_wrapper/signals.py:131`, `:151`, `:165`; CPython `Popen.send_signal` | The `_waitpid_lock` deadlock claim is false, the second `poll()` at line 165 was missed, and `send_signal` polls internally. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Corrected the EC-06 row; the deferral note passes the `send_signal` fact to the carrier plans (recommendation strength: `medium`). |
| PR-009 | MEDIUM | UNDER-SCOPE | Doc sync | `docs/api.md:114`, `:324`, `:337`; `docs/functional_spec.md:1028`; `docs/configuration.md:55` | Doc sync said "N/A", but E-02, E-06, and E-07 change three documented contracts. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | New E-09 and V-09; docs added to Scope-Paths (recommendation strength: `very strong`). |
| PR-010 | MEDIUM | IN-SCOPE | R6 / R2 | plan lines 54-69, 122-145 (before revision) | E-02, E-03, and E-04 each bundled two to four unrelated concerns, and their V-items checked them in one pass. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Restructured to one file or one document set per E-item with per-unit V-items (recommendation strength: `strong`). |
| PR-011 | MEDIUM | UNDER-SCOPE | R4 | plan line 108 (before revision); `.github/workflows/ci.yml:257-262`; `AGENTS.md` Matrix-validation discipline | Validation ran plain `mypy` on six files, omitted suites guarding the changed contracts, and had no CI-matrix note for signal behavior. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | E-05 runs nine suites and three `mypy` platforms; Required tests adds skip reporting and the matrix rule (recommendation strength: `strong`). |
| PR-012 | MEDIUM | UNDER-SCOPE | S5 / `check.ipd-uncarried-obligation` | plan line 99 (before revision); `16mer-gug58` Deferred `EC-49` | The `EC-49` deferral had no carrier, failing `aw ipd lint --phase review-finalize`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Added `- Carrier: 16mer-gug58`, plus carriers for the new deferrals and a declined carrier for `CHANGELOG.md` (recommendation strength: `very strong`). |
| PR-013 | MEDIUM | UNDER-SCOPE | S7 gate | plan line 152 (before revision); `s7-finalize.md` | The gate lacked the open-questions gate, scope fence, paste-actual-output rule, never-push, and conditional finalize ownership, and told the executor to move the plan by hand. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Replaced with the five-clause execution contract (recommendation strength: `very strong`). |
| PR-014 | LOW | IN-SCOPE | Step P | plan lines 26-38 (before revision) | Long Goal sentence, non-template right-sizing sentence, diagram covering one change only. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Rewrote the Goal, used the template sentence, added a `Run.stop` diagram, and aligned diagram labels with the text (recommendation strength: `medium`). |

### Decisions

| ID | Question | Chosen | Alternatives considered | Basis | Reversible |
|---|---|---|---|---|---|
| D-1 | Review depth | `complex` | `standard` | Step T answers 1, 3, and 5 are yes; signal handling regresses easily. | yes |
| D-2 | Where to normalize whitespace `output_dir` (`PR-005`) | `config.py::_expand_output_dir` | Patch each of the six readers | Both `resolve_config` and `resolve_config_with_provenance` call it, so every reader agrees; probe confirmed. | yes |
| D-3 | What to do with the `EC-05` and `EC-06` part a duplicates (`PR-007`) | Remove and carry to `36gib-den99` | Keep both fixes here | Two plans rewriting the same `finally` block and handler differently is a merge conflict; `36gib-den99` already specifies the probed approach. | yes |
| D-4 | Split the plan (R6) | No split | Split into lifecycle and exec child plans | Already one child of a Set; each item is one file; `IPD-Z603` is advisory. | yes |
| D-5 | Outcome of a default-action `SIGPIPE` or `SIGINT` (`PR-001`, `PR-002`) | `SIGPIPE` stays `"completed"`, `SIGINT` becomes `"interrupted"`, `exit_code` `null` | Mark `SIGPIPE` `"interrupted"` | `docs/manifest.md:630` and `docs/api.md:117`; `docs/manifest.md:351` allows `null`. | yes |
| D-6 | `stop()` outcome rule (`PR-004`) | Escalation order `completed` < `interrupted` < `failed`; inner `"completed"` ignored while references remain | Make `"interrupted"` fully sticky | A fully sticky `"interrupted"` would hide a later real failure; `"failed"` is already documented as sticky. | yes |

### Step S6

- Checked: E-06 through E-09 and V-06 through V-09 were added, and `- Scope-Paths:` changed. Per `steps/s6-rereview.md` rule 1, a second pass is required.

AW-REVIEW: AGAIN

## Round 2

### Step P

- Checked: re-read the full revised plan against requirements 1 through 12. Swept for stale wording (`raise ValueError`, `_waitpid_lock`, `BufferedReader`, `move this plan`, `N/A`, `whitespace directory`): none remain in normative text. Corrected one diagram node ("outcome is ghost" to "current outcome is ghost", "running" to "running or unknown") so it matches E-02 items 2 and 4, and made the V-09 dash check a runnable command.

### Step R1

- Checked: re-verified every line reference added in Round 1 (`docs/api.md:114`, `:324`, `:337`; `docs/functional_spec.md:1028`; `docs/configuration.md:55`; `.github/workflows/ci.yml:257-262`; the three existing test names cited by V-02, V-07, V-08, which resolve to `tests/test_capture_isolation.py:763`, `tests/test_explicit_api.py:592`, `tests/test_exec_runner.py:719`).

### Step R2

- Checked: `aw ipd lint --phase review-finalize --agent` exits `0` (`outcome: clean`, errors `0`, warnings `0`, two `IPD-Z603` advisories). Bijection `E-01`..`E-09` with `V-01`..`V-09` holds; `Highest E allocated: 09`.

### Step R7

- Checked: carriers `36gib-den99` and `16mer-gug58` exist in `.aw/records/plans/pending/`; E-08 notes the shared `_translate_status` edit with `36gib-den99`; no new duplicate fix introduced.

### Step S5

- Checked: `## Open questions` remains `None.`; no new finding and no human decision.

### Findings

| ID | Severity | Scope | Area | Evidence | Finding | Remediation Risk | Decision | Resolution |
|---|---|---|---|---|---|---|---|---|

### Step S6

- Checked: Round 2 changed wording only (one diagram label, one V-09 command). No E-item, V-item, Scope-Path, or dependency changed. Ready to finalize.

AW-REVIEW: DONE

## Round 3

### Step P

- Checked: the complete revised text of `.aw/records/plans/pending/20261128-a1128-edge-01-23yug-gek29-harden-runtime-lifecycle-signals-events-and-exec-wrapper-edg.ipd.md` against `.aw/system/workflows/technical-writing/technical-writing.md` requirements 1 through 12, spec Section 11.1 code/doc citation conventions, and structural preservation constraints. Working tree was clean at start (`git status --short` empty), so pre-review snapshot commit was skipped unchanged. Preflight `aw ipd lint --phase author --agent` exited `0` (`outcome: clean`, 2 `IPD-Z603` info advisories). Found bare line-number citations (`docs/manifest.md:630`, `.github/workflows/ci.yml:257-262`), unquoted Mermaid labels containing semicolons, non-pointer test-function-name phrasing in V-02/V-07/V-08, missing `grep` exit-code note in V-09, and `- Size assessment: standard` despite two `IPD-Z603` advisories (`PR-022`). Aligned both Goal Mermaid diagrams with revised E-01 (active + passive-passthrough `in_signal_finalization()`, deferred handler restore, `_terminating_signal`) and E-02 (`_finalization_started` guard) per requirement 12(d)-(e).

### Proofreading

#### Changes
| Location | Old text summary | New text summary | Reason |
|---|---|---|---|
| `## Goal` & `## Spec / documentation sync` | Bare `docs/manifest.md:630`; Diagram 1 omitted passive-passthrough branch and deferred handler restore; Diagram 2 checked only finalized; unquoted Mermaid semicolon labels | Anchored `docs/manifest.md#status`; updated and quoted Diagram 1 and Diagram 2 nodes to match E-01 and E-02 | Spec Section 11.1; Technical writing reqs 12(d), 12(e) (`PR-015`, `PR-017`, `PR-022`) |
| `E-01`, `V-01`, `## Findings` `EC-01` | Omitted post-`uninstall()` disk-write signal window, unnamed terminating-signal attribute, stale `67bev-pux26` E-02 ref, and shell `128+N` exit codes instead of POSIX `-signum` | Named `_terminating_signal`, deferred `_restore_signal_handlers()` until `_finalize_active_run`'s `finally:`, guarded passive-passthrough branch, cited `67bev-pux26` E-04, required POSIX `-signum` and both early/late `SIGHUP` tests | R1/R4 correctness & R2 executability (`PR-015`, `PR-016`, `PR-020`) |
| `E-02`, `V-02` | Checked only `_finalized` in `Run.stop`; omitted `_finalize_state` `"interrupted"` -> `"failed"` escalation on `atexit` crashes; test name phrased as binding bar | Added `_finalization_started` guard (`69qas-zes57` E-03 compatibility), `_finalize_state` escalation, 5th test case, and non-binding pointer phrasing | R7 cross-plan safety & R1/R2 (`PR-017`, `PR-022`) |
| `E-06`, `V-06` | Normalized whitespace only before expansion; omitted `resolve_config_with_provenance` truthiness bug | Normalized before and after `_expand_env_with_defaults`, updated `resolve_config_with_provenance` provenance sync, added both assertions | R1 completeness (`PR-018`) |
| `E-08`, `V-08`, `## Deferred` | Bare `SIGUSR1` (fails on Windows); stale `36gib-den99` E-01 ref for `_translate_status`; stale `36gib-den99` E-01 `send_signal` note | Cross-platform `int(getattr(signal, "SIGUSR1", 99))`; updated sibling refs to `36gib-den99` E-07 and `36gib-den99` E-01 `os.kill` vs `35jin-qah63` E-02 | R4 Windows CI portability & R7 (`PR-019`, `PR-020`) |
| `E-05`, `E-09`, `V-05`, `V-07`, `V-09`, `## Project conventions`, `## Approval and execution gate` | Omitted `tests/test_tracker.py` and `--no-cov -p randomly`; bare line refs; `- Size assessment: standard` despite `IPD-Z603` | Added `tests/test_tracker.py` and `--no-cov -p randomly`, anchored doc/CI headings, clarified V-09 `grep` exit `1`, set `- Size assessment: exception` with rationale | R4 CI parity, Section 11.1, R2/R6 (`PR-021`, `PR-022`) |

#### Issues
| ID | Location | Ambiguity | Information needed | Recommended answer | Recommendation strength |
|---|---|---|---|---|---|

### Step T

- Checked: front matter (`- Kind: child`, `- Set: a1128-edge`, `- Order: 1`, `- Item-Dependencies: none`), 12 `- Scope-Paths:`, 9 E-items in 4 task groups, orchestrator `16mer-gug58`.

1. Yes: changes documented `pubrun.stop()` outcome escalation (`docs/api.md#pubrun.stop()`, `docs/functional_spec.md#19.2 Finalization Lifecycle`), reserved run-file protection (`reconciliation.json` in `docs/api.md`), whitespace-only `output_dir` normalization (`docs/configuration.md#[core]`), and lethal-signal manifest semantics.
2. No: touches no commit, merge, worktree, leak-sanitizer, or sandbox code (does harden `_RESERVED_RUN_FILES` against forging `reconciliation.json`).
3. Yes: 9 E-items across 4 task groups spanning 7 production modules (`capture/signals.py`, `tracker.py`, `config.py`, `events.py`, `core.py`, `exec_wrapper/runner.py`, `exec_wrapper/signals.py`), 3 doc files, and 2 test files.
4. Yes: `- Scope-Paths:` lists all 12 modified files accurately.
5. Yes: signal-handler or `Run.stop`/`_finalize_state` defects can lose finalized manifests on killed processes or misclassify nested-run failures.

AW-TIER: complex

### Step R1

- Checked: every file, symbol, test, doc, schema, and cross-referenced sibling plan directly in the workspace:
  - `src/pubrun/capture/signals.py`: `_TARGET_SIGNALS:30-38`, `_LETHAL_SIGNALS:42-46`, `_finalizing_active_run:52`, `in_signal_finalization:58-60`, `_finalize_active_run:121-148`, `SignalExitCapture.__init__:162-184`, `uninstall:225-242`, `record_exit_code:290-298`, `_restore_signal_handlers:375-385`, `_make_handler:387-446`.
  - `src/pubrun/writer.py`: `ArtifactWriter.write_artifacts:333-437` (confirms `self.run._finalize_state()` at line 352 runs BEFORE `_write_config_if_needed`, `to_manifest_dict`, and `_invoke_atomic_json_write(manifest_path)` at lines 373-391).
  - `src/pubrun/tracker.py`: `Run.__init__:748-767`, `Run._merge_and_migrate:1581-1640`, `Run._rollback_owned_hooks:1907-1923` (confirms `sig_cap.uninstall()` runs inside `_finalize_state()` BEFORE `manifest.json` is written!), `Run._finalize_state:1949-2068` (confirms line 2000 checks only `("unknown", "running")`, skipping `"interrupted"` -> `"failed"` escalation on `atexit`), `Run.stop:2250-2305`.
  - `src/pubrun/config.py`: `PUBRUN_OUTPUT_DIR:358-360`, `_expand_output_dir:455-476`, `resolve_config:486-509`, `resolve_config_with_provenance:512-564` (confirms line 551 `and expanded_output_dir` skips syncing `provenance["core.output_dir"]["value"]` when normalized to `""`).
  - `src/pubrun/events.py`: `EventStream.emit:90-170` (line 121 catches `(TypeError, ValueError, OverflowError)`).
  - `src/pubrun/core.py`: `start:281-352`, `stop:355-367`, `_classify_exit_outcome:439-455`, `_RESERVED_RUN_FILES:1065-1074`, `_resolve_within_run_dir:1077-1100`, `report:1103-1160`, `artifact:1163-1200`.
  - `src/pubrun/exec_wrapper/runner.py`: `run_exec:650-773` (line 766 catches only `OSError`; lines 721 and 750-765 confirm `output_dir=5` raises `TypeError` and `output_dir="a\x00b"` raises `ValueError` at line 751/753).
  - `src/pubrun/exec_wrapper/signals.py`: `_signal_name:67-72`, `_interrupt_signal_numbers:75-82`, `ExecSignalForwarder.__init__:94-108`, `_record_signal:116-127`, `_forward_signal_to_child:129-175`, `_translate_status:343-366`.
  - `src/pubrun/status.py`: `_apply_reconciliation_sidecar:681-710`, `_resolve_output_dir:1459-1468`; `src/pubrun/__main__.py:_resolve_output_base_dir:31-40`; `src/pubrun/report/checks.py:_live_paths:42-60`.
  - `docs/api.md:107-125,319-344`, `docs/functional_spec.md:1026-1037`, `docs/configuration.md:48-59`, `docs/manifest.md:343-368,620-632`, `schemas/manifest.schema.json:2424-2430`, `.github/workflows/ci.yml:245-266`, `pyproject.toml:99-132`.
  - Tests: `tests/test_core_lifecycle_bugs.py`, `tests/test_signals.py`, `tests/test_capture_isolation.py:763`, `tests/test_explicit_api.py:592`, `tests/test_exec_runner.py:680-726`, `tests/test_cli.py:2081-2113`, `tests/test_config.py:317-463`, and `tests/test_tracker.py` presence.
- Found: `PR-015`, `PR-016`, `PR-017`, `PR-018`, `PR-020`, `PR-022`.

### Step R2

- Checked: E/V bijection (`E-01`..`E-09` mapped 1:1 to `V-01`..`V-09`, `Highest E allocated: 09`), `- Scope-Paths:` completeness (all 12 paths match edited targets), `- Item-Dependencies: none`, five-clause execution contract in `## Approval and execution gate` (open-questions gate, scope-fence declaration with `--scope-reason`/`--scope-ack`, hard-MUST honesty rule, path-scoped `aw commit` / never-push, conditional managed-lane vs direct `aw ipd finalize`), runtime-demonstration reachability (all V-items demand diffs, pytest outputs, mypy outputs, or grep checks reachable through E-01..E-09), and non-binding test-name pointer convention.
- Found: `PR-016` (unsatisfiable POSIX `returncode == 130/141/143` expectation for `subprocess.run`), `PR-021` (missing `tests/test_tracker.py` and `--no-cov -p randomly`), `PR-022` (V-02/V-07/V-08 pointer phrasing and V-09 `grep` exit-1 note).
- Verified finalize lint after revisions: `aw ipd lint --phase review-finalize --agent` exits `0` (`outcome: clean`, 0 errors, 0 warnings, 2 `IPD-Z603` info advisories).

### Step R3

- Checked: security and privacy across all seven fixes. `EC-10` (E-07) blocks case-insensitive forging/overwriting of `reconciliation.json` read as trusted metadata by `src/pubrun/status.py::_apply_reconciliation_sidecar`. E-04 reuses `format_safe_error_detail` for Ghost Mode warnings without leaking raw paths or secrets. E-03 logs `RecursionError` message only (no payload dump). E-01/E-02/E-06/E-08 introduce no new egress, privilege bypass, or secret exposure. No security findings.

### Step R4

- Checked: A (correctness/data integrity: atomic writes preserved, post-`uninstall()` lethal-signal race closed in `PR-015`, `_finalize_state` escalation closed in `PR-017`, `resolve_config_with_provenance` mismatch closed in `PR-018`), C (architecture/reuse of `_expand_output_dir`, `in_signal_finalization`, `_RESERVED_RUN_FILES`, `format_safe_error_detail`), D (anti-regression invariants mapped to tests), E (testing/CI parity: Windows `SIGUSR1` `AttributeError` fixed in `PR-019`, `tests/test_tracker.py` and `--no-cov -p randomly` added in `PR-021`, 3-platform `mypy` and CI matrix rule intact), F (KISS, Python 3.8 stdlib-only, CLI-only `exec_wrapper`), right-sizing (each E-item is one focused file or doc/validation pass; `- Size assessment: exception` documented in `PR-022`), and spec/doc sync (`docs/api.md`, `docs/functional_spec.md`, `docs/configuration.md` updated in E-09; `docs/manifest.md#status` verified already accurate).

### Step R5

- Checked: all eight reviewer personas against the revised plan:
  - QA / QC: caught post-`uninstall()` nested-signal race (`PR-015`), POSIX `-signum` mismatch (`PR-016`), `atexit` `"interrupted"` -> `"failed"` gap (`PR-017`), and whitespace env-expansion + provenance sync (`PR-018`).
  - Testing & regression: fixed Windows `SIGUSR1` test failure (`PR-019`) and added `tests/test_tracker.py` + `--no-cov -p randomly` (`PR-021`).
  - UI / UX: `docs/api.md`, `docs/functional_spec.md`, and `docs/configuration.md` stay synchronized without em/en dashes; `resolve_config_with_provenance` (`pubrun config`) agrees with runtime fallback (`PR-018`).
  - Architect: clean separation of `_terminating_signal` vs `_fatal_signal`, single-point config normalization, and cross-plan compatibility with `67bev-pux26`, `69qas-zes57`, and `36gib-den99`.
  - Software engineer: Python 3.8 `typing.Set` import explicit, cross-platform `getattr(signal, ...)` guards consistent, no leaked shims on unit-test `_finalize_active_run()` calls.
  - Power user / HPC operator: killed runs now finish writing `manifest.json` even when a second signal (e.g. Slurm `SIGTERM` + `SIGHUP`) arrives during package refresh or disk `fsync`.
  - Novice: clear diagrams and plain-language expected outcomes; whitespace `output_dir` no longer silently creates a `"   "` directory.
  - Stakeholder: `CHANGELOG.md` carrier declined per release-notes policy; whole-Set verification stays owned by `56yej-vod44`.

### Step R6

- Checked: decomposition and splitting (`IPD-Z603` info advisories: 9 E-items vs guidance 5; 12 work Scope-Paths vs guidance 8). Splitting is NOT recommended: `23yug-gek29` is already Order 01 of Set `a1128-edge` (whose orchestrator `16mer-gug58` and Order 09 `56yej-vod44` depend on `executed:23yug-gek29`); 5 of the 12 paths are test and doc files; 5 of the 7 code fixes are 1-to-6-line edits; and every E-item targets one file or one validation/doc pass. Updated `- Size assessment: exception` with `- Cohesion rationale:` (`PR-022`, Decision `D-5`).

### Step R7

- Checked: Set `a1128-edge` orchestrator `16mer-gug58` and child `56yej-vod44` (`- Item-Dependencies: executed:23yug-gek29, ...`), plus cross-Set overlapping plans `67bev-pux26` (`a1128-bugs` Order 02), `69qas-zes57` (`a1128-bugs` Order 01), `36gib-den99` (`a1128-bugs` Order 05), `35jin-qah63` (`a1128-memres` Order 01), and `69puy-fex94` (`a1128-compat` Order 03).
- Found and fixed: `69qas-zes57` E-03 edits `Run.stop()` to guard on `_finalization_started` (`PR-017`, now preserved in `23yug-gek29` E-02); `67bev-pux26` E-04 (not E-02) scopes `in_signal_finalization()` and resets thread/PID variables in `_finalize_active_run()`'s `finally:` (`PR-015`, `PR-020`); `36gib-den99` E-07 (not E-01) edits `_translate_status` and `36gib-den99` E-01 already replaced `proc.send_signal` with `os.kill` on POSIX (`PR-020`). Note: `16mer-gug58` row 01 summary still mentions "pipe-close deadlock" (outside this lane's edit scope; `EC-05` is carried by `36gib-den99`).

### Step S5

- Checked: `## Open questions` is `None.`. Every Round 3 finding (`PR-015`..`PR-022`) had Low overall Remediation Risk and was fixed in place from repository evidence. All 5 Round 3 decisions are reversible (`Reversible: yes`). Zero blocking or human-only questions remain; required lane outcome JSON carries `"questions": []`.

### Findings

| ID | Severity | Scope | Area | Evidence | Finding | Remediation Risk | Decision | Resolution |
|---|---|---|---|---|---|---|---|---|
| PR-015 | HIGH | IN-SCOPE | R1 / R4 / EC-01 | `src/pubrun/capture/signals.py::SignalExitCapture.uninstall:225-242`, `_make_handler:391-401`, `_finalize_active_run:121-148`; `src/pubrun/writer.py::ArtifactWriter.write_artifacts:352-391`; `src/pubrun/tracker.py::Run._rollback_owned_hooks:1908-1923` | `write_artifacts()` calls `_finalize_state()` (which runs `sig_cap.uninstall()` and restores `SIG_DFL`) BEFORE `_refresh_packages_at_finalization()` and `_atomic_json_write(manifest.json)`, and `_make_handler`'s `not self._active` branch also lacks an `in_signal_finalization()` check, leaving the entire disk-write window vulnerable to a second lethal signal. E-01 also omitted naming `_terminating_signal` separately from `_fatal_signal`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Updated E-01, Goal Diagram 1, EC-01, and V-01: named `_terminating_signal`, deferred `_restore_signal_handlers()` during `in_signal_finalization()` until `_finalize_active_run`'s `finally:` (composing with `67bev-pux26` E-04), guarded passive-passthrough `SIG_DFL` on `in_signal_finalization()`, and added a late post-`uninstall()` `SIGHUP` test inside `_atomic_json_write` (recommendation strength: `very strong`). |
| PR-016 | HIGH | IN-SCOPE | R1 / R2 / EC-01 | `tests/test_core_lifecycle_bugs.py::_run_script:42-52`, `:257`; `tests/test_signals.py:794`, `:870`; plan E-01 item 6, V-01 | E-01 and V-01 demanded POSIX `returncode` values `128 + signum` (`130`, `141`, `143`), whereas Python `subprocess.run` invoking `[sys.executable, ...]` directly returns `-signum` (`-signal.SIGINT`, `-signal.SIGPIPE`, `-signal.SIGTERM`). | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Updated E-01 item 6 and V-01 to assert POSIX `returncode == -signum` (`-signal.SIGINT`, `-signal.SIGPIPE`, `-signal.SIGTERM`, equivalent to shell `128 + signum`) (recommendation strength: `very strong`). |
| PR-017 | HIGH | IN-SCOPE | R7 / R1 / EC-02 | `.aw/records/plans/pending/20261128-a1128-bugs-01-69qas-zes57-fix-core-bootstrap-finalization-config-and-writer-bugs.ipd.md` E-03 item 6; `src/pubrun/tracker.py::Run.stop:2273-2278`, `Run._finalize_state:2000-2016` | (a) E-02 checked only `_finalized` in `Run.stop()`, which would overwrite sibling `69qas-zes57` E-03's `_finalization_started` guard if `23yug-gek29` lands second; (b) `Run._finalize_state` checks only `self._outcome in ("unknown", "running")`, so a caught inner `KeyboardInterrupt` (`"interrupted"`) followed by an unhandled outer crash via `atexit` fails to escalate to `"failed"`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Updated E-02, Goal Diagram 2, and V-02 to guard `Run.stop` on both `_finalization_started` and `_finalized`, escalate `"interrupted"` to `"failed"` in `Run._finalize_state` on unhandled outer crashes, and test both outer `tracked_run()` failure and outer `atexit` failure (recommendation strength: `very strong`). |
| PR-018 | HIGH | UNDER-SCOPE | R1 / EC-08 | `src/pubrun/config.py::_expand_output_dir:455-476`, `resolve_config_with_provenance:548-555` | (a) `resolve_config_with_provenance` updates `provenance["core.output_dir"]["value"]` only when `expanded_output_dir` is truthy, leaving stale `"   "` in provenance after `_expand_output_dir` normalizes `config["core"]["output_dir"]` to `""`; (b) checking `.strip()` only before env expansion misses env vars that expand to whitespace (e.g. `"${SPACE_VAR}"`). | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Updated E-06 and V-06 to normalize whitespace both before and after `_expand_env_with_defaults`, drop `and expanded_output_dir` in `resolve_config_with_provenance`, and assert both cases in the E-06 test (recommendation strength: `very strong`). |
| PR-019 | HIGH | IN-SCOPE | R4 / EC-06 | `src/pubrun/exec_wrapper/signals.py::ExecSignalForwarder._record_signal:116-127`, `_signal_name:67-72`; plan E-08 item 3, V-08 | E-08's test specified recording `MAX_SIGNALS_RECORDED + 5` `SIGUSR1` signals with no Windows fallback or skip, which raises `AttributeError` on `windows-latest` in CI because `signal.SIGUSR1` does not exist on Windows. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Updated E-08 item 3 and V-08 to use `int(getattr(signal, "SIGUSR1", 99))` (accepted by `_record_signal` and `_signal_name` on all OSes) followed by `int(signal.SIGTERM)` (recommendation strength: `very strong`). |
| PR-020 | MEDIUM | IN-SCOPE | R1 / R7 | `67bev-pux26` E-04; `36gib-den99` E-01, E-07; `35jin-qah63` E-02; plan E-01 item 1, E-08 item 4, Deferred | Three sibling references drifted after `67bev-pux26` and `36gib-den99` were revised: `67bev-pux26` E-02 -> E-04 (keeps `_finalizing_active_run` and scopes `in_signal_finalization()` by thread/PID); `36gib-den99` E-01 -> E-07 for `_translate_status`; and `36gib-den99` E-01 now replaces `proc.send_signal` with `os.kill` on POSIX (only `35jin-qah63` E-02 still retains `proc.send_signal`). | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Updated all three cross-plan references in E-01, E-08, and Deferred (recommendation strength: `very strong`). |
| PR-021 | MEDIUM | UNDER-SCOPE | R4 / R2 | `tests/test_tracker.py`; `pyproject.toml:[tool.pytest.ini_options]`; `.github/workflows/ci.yml`; plan E-05, V-05 | E-05 omitted `tests/test_tracker.py` despite E-02 modifying `src/pubrun/tracker.py`, and omitted CI's `--no-cov -p randomly` randomization flags. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Added `tests/test_tracker.py` and `--no-cov -p randomly` to E-05, Required tests, and V-05 (recommendation strength: `strong`). |
| PR-022 | LOW | IN-SCOPE | Step P / R1 / R2 / R6 | `steps/p-proofread.md#Code Citations (Section 11.1)`; `steps/r2-executability.md`; `aw ipd lint --phase review-finalize` (`IPD-Z603`) | Bare line-number citations (`docs/manifest.md:630`, `.github/workflows/ci.yml:257-262`), unquoted Mermaid semicolon labels, test names in V-02/V-07/V-08 not framed as non-binding pointers, V-09 `grep` exit-1 pass condition unstated, and `- Size assessment: standard` despite two `IPD-Z603` advisories. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Anchored citations to headings/symbols, quoted Mermaid labels, framed existing test names as non-binding pointers, clarified V-09 `grep` exit `1`, and set `- Size assessment: exception` with `- Cohesion rationale:` (recommendation strength: `strong`). |

### Decisions

| ID | Question | Chosen | Alternatives considered | Basis | Reversible |
|---|---|---|---|---|---|
| D-1 | How to protect the post-`uninstall()` manifest-write window against a second lethal signal (`PR-015`) | Defer `_restore_signal_handlers()` in `uninstall()` when `in_signal_finalization()` is `True`, guard passive-passthrough `SIG_DFL` on `in_signal_finalization()`, and restore deferred handlers in `_finalize_active_run()`'s `finally:` | Reorder `_rollback_owned_hooks` after `manifest.json` write in `writer.py` / `tracker.py` | Keeping the fix inside `src/pubrun/capture/signals.py` avoids widening scope to `writer.py` and preserves `Run._rollback_owned_hooks` ordering (`tracker.py:1908-1923`, `writer.py:352-391`). | yes |
| D-2 | Whether `Run._finalize_state` should also escalate `"interrupted"` to `"failed"` on unhandled outer crashes (`PR-017`) | Escalate `"interrupted"` -> `"failed"` in `_finalize_state` alongside `Run.stop` | Leave `"interrupted"` sticky on `atexit` crashes | Matches documented escalation order `completed < interrupted < failed` and avoids `outcome == "interrupted"` paired with `exit_code == 1, exit_exception == "RuntimeError"` (`tracker.py:2000-2016`). | yes |
| D-3 | How to keep `resolve_config_with_provenance` aligned after whitespace `output_dir` normalization (`PR-018`) | Drop `and expanded_output_dir` in `config.py:551` and normalize both before and after env expansion in `_expand_output_dir` | Leave provenance showing raw `"   "` | Docstring of `resolve_config_with_provenance` (`config.py:515-518`) and existing tests (`test_config.py:336`, `test_cli.py:2094`) require `prov["core.output_dir"]["value"] == cfg["core"]["output_dir"]`. | yes |
| D-4 | How to make the E-08 signal-cap test cross-platform on Windows (`PR-019`) | Use `int(getattr(signal, "SIGUSR1", 99))` for non-interrupt filler signals | Skip the entire test on `win32` | `_record_signal` and `_signal_name` (`exec_wrapper/signals.py:67-72,116-127`) handle arbitrary integer signal numbers cleanly, keeping Windows CI coverage active. | yes |
| D-5 | Keep `23yug-gek29` as one child plan in Set `a1128-edge` vs split (`PR-022` / R6) | No split; record `- Size assessment: exception` with cohesion rationale | Split into lifecycle and exec child plans | Already Order 01 of Set `a1128-edge`; 5 of 7 code edits are 1-to-6 lines; 5 of 12 paths are tests/docs; splitting requires editing orchestrator `16mer-gug58` and `56yej-vod44`. | yes |

### Step S6

- Checked: whether Round 3 edits require another full pass. No `E-*` or `V-*` items were added or removed, and neither `- Scope-Paths:` nor `- Item-Dependencies:` changed. Re-read the complete revised plan (front matter, Workflow history, Goal and both Mermaid diagrams, E-01..E-09, Findings, Proposed changes, Deferred, Scope check, Required tests, Spec / documentation sync, V-01..V-09, and Approval and execution gate) and ran `aw ipd lint --phase review-finalize --agent` (`outcome: clean`, exit `0`). No stale tokens or contradictions remain.

AW-REVIEW: DONE
