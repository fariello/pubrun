# Review findings: ipd 8g5pa9

- Subject-Id: 8g5pa9
- Subject-Type: ipd
- Reviewed-At: 2026-11-29
- Reviewer: OpenCode (Claude Opus 5.5)
- Verdict: APPROVE WITH REVISIONS APPLIED

## Round 1

### Step P

- Checked: the complete text of `.aw/records/plans/pending/20261128-a1128-edge-01-8g5pa9-harden-runtime-lifecycle-signals-events-and-exec-wrapper-edg.ipd.md` against `.aw/system/workflows/technical-writing/technical-writing.md` requirements 1 through 12. The plan was tracked and unchanged at HEAD `edcd02e`, so no pre-review snapshot commit was needed. Preflight `aw ipd lint --phase author --agent` exited `0` (`outcome: clean`). `aw ipd lint --phase review-finalize --agent` on the unrevised plan exited `1` with `check.ipd-uncarried-obligation` (the `EC-49` deferral had no carrier; `PR-012`). Writing defects: the Goal was one 40-word sentence; the right-sizing sentence differed from `.aw/system/workflows/assess/templates/ipd.md:30`; the only diagram covered one of five changes; E-02 and E-04 each packed three or four obligations into one sentence; several Findings rows stated mechanisms the code does not have (`PR-006`, `PR-008`, `PR-014`).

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

- Checked: front matter (`- Kind: child`, `- Set: a1128-edge`, `- Order: 1`, `- Item-Dependencies: none`), 8 `- Scope-Paths:`, 5 E-items in 3 task groups before review, orchestrator `q0ncqb`.

1. Yes: it changes the documented `pubrun.stop()` outcome rule (`docs/api.md:114`, `docs/functional_spec.md:1028`), the reserved run-file list (`docs/api.md:324`), and the manifest outcome of signal-terminated runs.
2. No: it touches no commit, merge, worktree, or sandbox code. It does touch the reconciliation sidecar that `src/pubrun/status.py` trusts.
3. Yes: three task groups across six unrelated modules (`capture/signals.py`, `tracker.py`, `events.py`, `core.py`, `exec_wrapper/runner.py`, `exec_wrapper/signals.py`).
4. Yes: `- Scope-Paths:` lists the six modules and two test files, but omits `config.py`, the documentation, and the extra test suites the change needs.
5. Yes: a signal-handler mistake loses the final manifest of a killed process, and a `Run.stop` mistake records wrong outcomes for every nested run.

AW-TIER: complex

### Step R1

- Checked: every symbol, path, and behavior the plan cites, by reading the code and, where cheap, by a probe script in the gitignored `.aw/state/probe-8g5pa9/` directory (removed afterwards; no tracked file changed).
  - `src/pubrun/capture/signals.py`: `_LETHAL_SIGNALS` (lines 42-46) holds `SIGTERM`, `SIGHUP`, `SIGUSR1`, `SIGUSR2` only; `_make_handler` `SIG_DFL` branch (lines 422-433) always runs `signal.signal(sig, SIG_DFL); signal.raise_signal(sig)` after `_finalize_active_run()` (lines 121-147), which returns early on its latch. Probe: a `SIGHUP` sent during `SIGTERM` finalization killed the process with exit `129` and left `status.outcome == "running"`. With the E-01 change the same probe exited `143` with outcome `"interrupted"` and both signals recorded.
  - Probe: adding `SIGPIPE` to `_LETHAL_SIGNALS` as the original plan proposed produced `status.outcome == "interrupted"`, contradicting `docs/manifest.md:630` (`SIGPIPE` runs stay `"completed"`, shown as `broken pipe`). Leaving `_fatal_signal` unset for `SIGPIPE` produced `"completed"`, and `RunInfo.status` displayed `broken pipe`. That probe also recorded `signals.exit_code == 0` for a process the signal killed; suppressing `record_exit_code` while a terminating signal is recorded gave `null`, which `docs/manifest.md:351` allows ("Null if unknown") (`PR-001`, `PR-002`). `tests/test_signals.py` passed (`42 passed`) against the probed copy.
  - `src/pubrun/tracker.py` `Run.stop` (lines 2273-2277) assigns `_outcome` before decrementing `ref_count`. Probe: outer `pubrun.start()`, completed inner `tracked_run()`, then an outer `RuntimeError` recorded `"completed"`; the E-02 change recorded `"failed"` (`PR-004`).
  - Whitespace `output_dir`: `src/pubrun/config.py::_expand_output_dir` (line 455) keeps `"   "`; readers at `tracker.py:751`, `tracker.py:1595`, `exec_wrapper/runner.py:749`, `status.py:1465`, `__main__.py:37`, and `report/checks.py:56` use truthiness checks. Probe: `pubrun.start(output_dir="   ")` created a directory named `"   "`; normalizing in `_expand_output_dir` made `resolve_config` return `""` and the run used `<cwd>/runs/` (`PR-005`).
  - `src/pubrun/events.py:121` catches `(TypeError, ValueError, OverflowError)`. Probe: a 5,000-level payload raised `RecursionError` from `emit`; adding `RecursionError` dropped it with the existing warning and the next event was written.
  - `src/pubrun/core.py:1065` `_RESERVED_RUN_FILES` lacks `reconciliation.json`. `report` and `artifact` catch the `ValueError` from `_resolve_within_run_dir` and log `pubrun: failed to write report|artifact ...` (`core.py:1160`, `core.py:1200`). They do not raise, contradicting the original E-03 and V-03 (`PR-006`).
  - `src/pubrun/exec_wrapper/runner.py:766` catches only `OSError`. Probe: `output_dir=5` raised `TypeError` and `"a\x00b"` raised `ValueError` before the child started; with `(OSError, TypeError, ValueError)` both returned the child's exit code `7` in Ghost Mode.
  - `src/pubrun/exec_wrapper/signals.py`: `proc.poll()` at lines 131 and 165, `proc.send_signal` at 151, 167, 173 (CPython's `Popen.send_signal` itself calls `poll()`, bpo-38630); `_translate_status` builds `received_sigs` from the capped list (line 345). Probe: 1,005 `SIGUSR1` records then `SIGTERM` gave `_translate_status(143) == (143, "failed", None)`; tracking seen numbers gave `"interrupted"`. The "`_waitpid_lock` re-entrancy deadlock" claim is false: `Popen._internal_poll` acquires the lock non-blocking (`PR-008`).
  - `EC-05` probe with `console_mode="basic"`: a grandchild holding stdout made `run_exec` block past 15 seconds; skipping `pipe.close()` while the tee thread is alive returned in about 10 seconds. That is the approach `4bmoz0` E-02 already specifies.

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
  - Maintainer: `in_signal_finalization()` keeps E-01 valid after `ohej4n` E-02 replaces the latch variable (`PR-003`).
  - User and documentation reader: three documents change with the behavior (`PR-009`); the `SIGPIPE` contract in `docs/manifest.md:630` is preserved (`PR-001`).
  - Security: covered in R3.
  - Operations and HPC user: a killed run now leaves a finalized manifest instead of a `"running"` one that later reads as crashed.
  - Release manager: `CHANGELOG.md` has a declined carrier; whole-Set verification stays with `386ej4`.
  - Accessibility: not applicable (no output formatting change).

### Step R6

- Checked: whether to split the plan into a Set. Revision raised the plan to 9 E-items and 12 Scope-Paths, and `IPD-Z603` advises splitting (advisory only). Not recommended: the plan is already one child of the `a1128-edge` Set, its seven fixes share one theme (runtime lifecycle and exec boundaries), each E-item now changes one file or one document set, two of the twelve paths are test files and three are documentation, and no E-item depends on another except E-09 and E-05. Further child plans would add coordination without lowering risk. Recorded as Decision D-4.

### Step R7

- Checked: every pending `a1128` plan whose `- Scope-Paths:` overlaps this plan, for duplicate or conflicting fixes (file overlap alone is handled by the runner and is not a finding).
  - `4bmoz0` E-02 already fixes the `EC-05` pipe-close hang, and `4bmoz0` E-01 and `561xy8` E-02 already remove `proc.poll()` from `_forward_signal_to_child`. The original plan fixed both again and offered two unchosen mechanisms for `EC-05`. Removed from this plan, deferred with `- Carrier: 4bmoz0` (`PR-007`).
  - `4bmoz0` E-01 also edits `_translate_status`; E-08 now states that both changes must survive.
  - `ohej4n` E-02 replaces `_finalizing_active_run`; E-01 uses `in_signal_finalization()` (`PR-003`).
  - `t2hiym` E-02 handles signal re-entry inside `_finalize_state` and E-04 changes `_merge_and_migrate` on refused migrations. Neither conflicts: E-01 changes the handler, not `_finalize_state`, and E-06 changes the resolver, not `_merge_and_migrate`.
  - Orchestrator `q0ncqb` row 01 still describes this plan's scope at summary level ("pipe-close deadlock" remains in its summary text). That text is the orchestrator's, outside this review's edit scope; its completion criterion "All runtime lifecycle, signal, event, and `exec_wrapper` edge cases are fixed" stays true across the Set because `4bmoz0` carries `EC-05`.

### Step S5

- Checked: `## Open questions` is `None.`. Every finding had overall Remediation Risk below Medium-High and was fixed in place from repository evidence and probes. The two design choices (the `SIGPIPE` outcome and the `stop()` ranking) follow documented contracts (`docs/manifest.md:630`, `docs/api.md:114-117`) and are recorded as reversible Decisions D-5 and D-6. No human decision remains, so the lane outcome JSON carries `"questions": []`.

### Findings

| ID | Severity | Scope | Area | Evidence | Finding | Remediation Risk | Decision | Resolution |
|---|---|---|---|---|---|---|---|---|
| PR-001 | HIGH | IN-SCOPE | R1 / EC-01 | `src/pubrun/tracker.py:2017-2033`; `docs/manifest.md:630`; review probe | Adding `SIGPIPE` to the finalize-before-re-delivery set, as proposed, makes a `SIGPIPE` run `"interrupted"`, breaking the documented `"completed"` plus `broken pipe` contract. The plan also never stated the outcome of a fatal `SIGINT`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | E-01 items 2 and 4: `SIGPIPE` never sets `_fatal_signal`; `SIGINT` does; V-01 asserts both outcomes (recommendation strength: `strong`). |
| PR-002 | MEDIUM | IN-SCOPE | R1 / EC-01 | `src/pubrun/capture/signals.py:427`, `:290-298`; review probe | A nested signal overwrote `_fatal_signal`, and a signal-killed run recorded `signals.exit_code == 0`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | E-01 items 3 and 5: first terminating signal wins; `exit_code` stays `null` while a terminating signal is recorded (recommendation strength: `medium`). |
| PR-003 | MEDIUM | IN-SCOPE | R7 | `ohej4n` E-02 and Proposed change 2 | E-01 would key on `_finalizing_active_run`, which sibling `ohej4n` replaces with `_finalizing_thread_ident`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | E-01 item 1 requires the `in_signal_finalization()` function (recommendation strength: `strong`). |
| PR-004 | HIGH | IN-SCOPE | R1 / EC-02 | `src/pubrun/tracker.py:2273-2277`; review probe | The proposed `stop()` rule was ambiguous (a "terminal" outcome while references remain could still overwrite another, and a sticky `"interrupted"` would block a later `"failed"`). | C:Low; U:Low; S:Low; F:Low-Medium; Overall:Low | FIXED | E-02 defines an escalation order (`completed` < `interrupted` < `failed`, `ghost` never replaced) with four asserted cases and keeps the existing nested-run test (recommendation strength: `strong`). |
| PR-005 | HIGH | UNDER-SCOPE | R1 / EC-08 | `src/pubrun/config.py:455-475`; readers at `tracker.py:751`, `:1595`, `runner.py:749`, `status.py:1465`, `__main__.py:37`, `report/checks.py:56`; review probe | Fixing whitespace `output_dir` only in `tracker.py` and `runner.py` would leave `status`, `report`, `__main__`, and `_merge_and_migrate` reading a different directory than the writer. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | New E-06 normalizes in `_expand_output_dir`; added `src/pubrun/config.py` and `docs/configuration.md` to Scope-Paths (recommendation strength: `strong`). |
| PR-006 | MEDIUM | IN-SCOPE | R1 / R2 | `src/pubrun/core.py:1160`, `:1200`; plan lines 61, 136 (before revision) | E-03 and V-03 said `report` and `artifact` "raise `ValueError`"; both log a warning and write nothing, so V-03 demanded impossible evidence. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | E-07 and V-07 assert the warning text and the absent file (recommendation strength: `very strong`). |
| PR-007 | HIGH | IN-SCOPE | R7 | `4bmoz0` E-01, E-02; `561xy8` E-02; plan line 67 (before revision) | `EC-05` (pipe close) and `EC-06` part a (`proc.poll()`) duplicated fixes already owned by sibling plans, and `EC-05` offered two mechanisms without choosing. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Removed both from this plan; deferred with `- Carrier: 4bmoz0` and the probe result (recommendation strength: `strong`). |
| PR-008 | MEDIUM | IN-SCOPE | R1 / EC-06 | `src/pubrun/exec_wrapper/signals.py:131`, `:151`, `:165`; CPython `Popen.send_signal` | The `_waitpid_lock` deadlock claim is false, the second `poll()` at line 165 was missed, and `send_signal` polls internally. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Corrected the EC-06 row; the deferral note passes the `send_signal` fact to the carrier plans (recommendation strength: `medium`). |
| PR-009 | MEDIUM | UNDER-SCOPE | Doc sync | `docs/api.md:114`, `:324`, `:337`; `docs/functional_spec.md:1028`; `docs/configuration.md:55` | Doc sync said "N/A", but E-02, E-06, and E-07 change three documented contracts. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | New E-09 and V-09; docs added to Scope-Paths (recommendation strength: `very strong`). |
| PR-010 | MEDIUM | IN-SCOPE | R6 / R2 | plan lines 54-69, 122-145 (before revision) | E-02, E-03, and E-04 each bundled two to four unrelated concerns, and their V-items checked them in one pass. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Restructured to one file or one document set per E-item with per-unit V-items (recommendation strength: `strong`). |
| PR-011 | MEDIUM | UNDER-SCOPE | R4 | plan line 108 (before revision); `.github/workflows/ci.yml:257-262`; `AGENTS.md` Matrix-validation discipline | Validation ran plain `mypy` on six files, omitted suites guarding the changed contracts, and had no CI-matrix note for signal behavior. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | E-05 runs nine suites and three `mypy` platforms; Required tests adds skip reporting and the matrix rule (recommendation strength: `strong`). |
| PR-012 | MEDIUM | UNDER-SCOPE | S5 / `check.ipd-uncarried-obligation` | plan line 99 (before revision); `q0ncqb` Deferred `EC-49` | The `EC-49` deferral had no carrier, failing `aw ipd lint --phase review-finalize`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Added `- Carrier: q0ncqb`, plus carriers for the new deferrals and a declined carrier for `CHANGELOG.md` (recommendation strength: `very strong`). |
| PR-013 | MEDIUM | UNDER-SCOPE | S7 gate | plan line 152 (before revision); `s7-finalize.md` | The gate lacked the open-questions gate, scope fence, paste-actual-output rule, never-push, and conditional finalize ownership, and told the executor to move the plan by hand. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Replaced with the five-clause execution contract (recommendation strength: `very strong`). |
| PR-014 | LOW | IN-SCOPE | Step P | plan lines 26-38 (before revision) | Long Goal sentence, non-template right-sizing sentence, diagram covering one change only. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Rewrote the Goal, used the template sentence, added a `Run.stop` diagram, and aligned diagram labels with the text (recommendation strength: `medium`). |

### Decisions

| ID | Question | Chosen | Alternatives considered | Basis | Reversible |
|---|---|---|---|---|---|
| D-1 | Review depth | `complex` | `standard` | Step T answers 1, 3, and 5 are yes; signal handling regresses easily. | yes |
| D-2 | Where to normalize whitespace `output_dir` (`PR-005`) | `config.py::_expand_output_dir` | Patch each of the six readers | Both `resolve_config` and `resolve_config_with_provenance` call it, so every reader agrees; probe confirmed. | yes |
| D-3 | What to do with the `EC-05` and `EC-06` part a duplicates (`PR-007`) | Remove and carry to `4bmoz0` | Keep both fixes here | Two plans rewriting the same `finally` block and handler differently is a merge conflict; `4bmoz0` already specifies the probed approach. | yes |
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

- Checked: carriers `4bmoz0` and `q0ncqb` exist in `.aw/records/plans/pending/`; E-08 notes the shared `_translate_status` edit with `4bmoz0`; no new duplicate fix introduced.

### Step S5

- Checked: `## Open questions` remains `None.`; no new finding and no human decision.

### Findings

| ID | Severity | Scope | Area | Evidence | Finding | Remediation Risk | Decision | Resolution |
|---|---|---|---|---|---|---|---|---|

### Step S6

- Checked: Round 2 changed wording only (one diagram label, one V-09 command). No E-item, V-item, Scope-Path, or dependency changed. Ready to finalize.

AW-REVIEW: DONE
