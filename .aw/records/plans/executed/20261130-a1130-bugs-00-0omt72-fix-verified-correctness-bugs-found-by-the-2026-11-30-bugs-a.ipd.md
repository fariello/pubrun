# IPD: Fix verified correctness bugs found by the 2026-11-30 bugs assessment

- Date: 2026-11-30
- Kind: orchestrator
- Concern: bugs
- Scope: whole project (pubrun)
- Scope-Paths: src/pubrun/capture/signals.py, src/pubrun/tracker.py, src/pubrun/core.py, src/pubrun/__init__.py, tests/test_core_lifecycle_bugs.py, tests/test_explicit_api.py, tests/test_import_modes.py, docs/api.md, docs/manifest.md, docs/functional_spec.md, src/pubrun/capture/file_io.py, src/pubrun/capture/filesystem.py, src/pubrun/capture/subprocesses.py, tests/test_file_io_provenance.py, tests/test_capture_engine_bugs.py, src/pubrun/capture/invocation.py, src/pubrun/capture/git.py, src/pubrun/capture/packages.py, src/pubrun/capture/system_metrics.py, src/pubrun/capture/_markers.py, tests/test_invocation.py, tests/test_config_capture_modes.py, tests/test_platform_capture_seams.py, tests/test_package_transitive.py, docs/configuration.md, src/pubrun/capture/redaction.py, src/pubrun/bundle/share_safety.py, src/pubrun/bundle/redact.py, src/pubrun/bundle/export.py, tests/test_redaction.py, tests/test_bundle_share_safety.py, tests/test_bundle_redact.py, tests/test_bundle_export.py, src/pubrun/status.py, src/pubrun/report/crash_diag.py, src/pubrun/reconcile/base.py, src/pubrun/reconcile/engine.py, src/pubrun/reconcile/local.py, src/pubrun/exec_wrapper/runner.py, tests/test_status_bugs.py, tests/test_exec_runner.py, tests/test_reconcile_local.py, tests/test_crash_diag.py, tests/test_timing_consumers.py, src/pubrun/__main__.py, src/pubrun/report/checks.py, tests/test_cli_negative_paths.py, tests/test_checks_commands.py, src/pubrun/report/reproducibility.py, src/pubrun/analysis/diff.py, tests/test_reproducibility_preflight.py, tests/test_diff_regression.py, src/pubrun/tui/widgets/config.py, scripts/sanitize_paths.py, tests/test_tui_bugs.py, tests/test_sanitize_paths.py
- Item-Dependencies: none
- Status: executed
- Readiness: go-pending-approval
- Review-Depth: orchestrator
- Coverage: pass
- Coverage-Fingerprint: 900df540590532f0d4509198330da3b65d6bf638854d8dc1489b75dee84ddf58
- Coverage-Checked: 2026-12-01 by uri/its_direct/pt3-claude-opus-5.5-1m-us
- Work-Kind: bug
- Priority: high
- Set: a1130-bugs
- Order: 0
- Highest E allocated: 08
- Author: OpenCode Claude Opus 5.5
- Id: 0omt72

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md`, including requirement 12 (diagrams).

## Workflow history

- 2026-12-02 executed (aw agy run model=Gemini-4-Neon-High): RETIRED as the orchestrator rollup step of a runner Set completion, not executed by an agent: every child of Set a1130-bugs reached executed, so the runner (run run-20261202T015705Z-1379134) retired this Order-0 plan as bookkeeping. Its own E-*/V-* items were NOT performed; the runner superseded them by enforcing the ordering, the isolation and the per-child merge gate. Justifying children: 92iawz, c63js0, ny80gv, xksu8b, pug9c6, ezehkk, d8nsud, a67a3m.
- 2026-12-01 approved (aw set): status set to approved
- 2026-12-01 /plan-review (Antigravity / Gemini 4 Neon (High)): APPROVE WITH REVISIONS APPLIED; PR-001..PR-003
- 2026-12-01 coverage pass (aw oc run): fingerprint 900df5405905, model uri/its_direct/pt3-claude-opus-5.5-1m-us
- 2026-12-01 coverage pass (aw oc run): fingerprint 2680e20beb39, model uri/its_direct/pt3-claude-opus-5.5-1m-us
- 2026-12-01 to-review (aw set): status set to to-review
- 2026-12-01 coverage pass (aw oc run): fingerprint 2615cf7df73a, model uri/its_direct/pt3-claude-opus-5.5-1m-us
- 2026-11-30 /assess bugs (OpenCode Claude Opus 5.5): assessed; proposed 32 changes

## Goal

The 2026-11-30 bugs assessment of `src/`, `scripts/`, and `hatch_build.py` found 34 distinct correctness defects, each reproduced at HEAD `2d7c8c3` (the `src/` tree is unchanged at `ee7b8c8`). This orchestrator coordinates eight child Implementation Plan Documents (IPDs) that fix 32 of them (`BUG-01` through `BUG-33` except `BUG-22`, which pending plan `ev5v7m` already fixes), each with a behavioral regression test, and one child that runs the whole-Set test suite and three-platform type check. `BUG-34` is deferred (see Deferred).

The defects that matter most: a script that ends with `raise SystemExit(3)` or `exit(4)` is recorded as a clean exit with code 0 (`BUG-01`); a database password containing `@` survives redaction and passes the bundle share-safety gate (`BUG-14`); a home directory whose name contains a space ships the rest of the name in a bundle (`BUG-15`); and `pubrun clean` deletes the logs of a live `pubrun exec` run whose command `exec`s into another program (`BUG-18`).

This orchestrator performs no implementation work itself. The runner retires it once all eight child IPDs reach `executed`.

```mermaid
flowchart TD
    C1["01 92iawz: exit-code capture, reserved methods files, spec-probe boot"] --> C8
    C2["02 c63js0: file I/O provenance, filesystem symlinks, subprocess records"] --> C8
    C3["03 ny80gv: invocation, scalar config, packages mode, iowait, markers"] --> C8
    C4["04 xksu8b: URI, home-path, header, skip-key redaction and gate"] --> C8
    C5["05 pug9c6: exec liveness, remote lock, close-out elapsed, exec logs"] --> C8
    C6["06 ezehkk: CLI broken pipe, choice errors, show args, self-check config"] --> C8
    C7["07 d8nsud: crash diagnosis, git dirty, input dedupe, PATH diff"] --> C8
    C8["08 a67a3m: TUI config save, path sanitizer, whole-Set pytest and mypy"] --> O["00 0omt72: retired once all eight children are executed"]
```

## Detailed Implementation Checklist (TODO)


> Its own E-*/V-* items were NOT performed; the runner superseded them by enforcing the ordering, the isolation and the per-child merge gate.

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: write for a modest executor that cannot hold much in its head. Each E-item is one step (one concern, about one file, executable in one focused pass) and its V-item names each unit it covers with its own check; a plan stays at about 5 E-items and 8 work Scope-Paths, else split it into more child plans (guidance, `IPD-Z603`). Accepted execution states: blocked, failed, pending, performed; terminal gate demands 'performed'.

### Task group 1: Confirm all eight child IPDs reach `executed`

- [ ] E-01 CONFIRM 92iawz REACHED executed
  - Depends on: none
  - Expected outcome: child plan `92iawz` (Order 01) is in `.aw/records/plans/executed/` with `- Status: executed` and verified tests for `BUG-01` through `BUG-03`.
  - Execution state: pending

- [ ] E-02 CONFIRM c63js0 REACHED executed
  - Depends on: none
  - Expected outcome: child plan `c63js0` (Order 02) is in `.aw/records/plans/executed/` with `- Status: executed` and verified tests for `BUG-04` through `BUG-08`.
  - Execution state: pending

- [ ] E-03 CONFIRM ny80gv REACHED executed
  - Depends on: none
  - Expected outcome: child plan `ny80gv` (Order 03) is in `.aw/records/plans/executed/` with `- Status: executed` and verified tests for `BUG-09` through `BUG-13`.
  - Execution state: pending

- [ ] E-04 CONFIRM xksu8b REACHED executed
  - Depends on: none
  - Expected outcome: child plan `xksu8b` (Order 04) is in `.aw/records/plans/executed/` with `- Status: executed` and verified tests for `BUG-14` through `BUG-17`.
  - Execution state: pending

- [ ] E-05 CONFIRM pug9c6 REACHED executed
  - Depends on: none
  - Expected outcome: child plan `pug9c6` (Order 05) is in `.aw/records/plans/executed/` with `- Status: executed` and verified tests for `BUG-18` through `BUG-21`.
  - Execution state: pending

- [ ] E-06 CONFIRM ezehkk REACHED executed
  - Depends on: none
  - Expected outcome: child plan `ezehkk` (Order 06) is in `.aw/records/plans/executed/` with `- Status: executed` and verified tests for `BUG-23` through `BUG-26`.
  - Execution state: pending

- [ ] E-07 CONFIRM d8nsud REACHED executed
  - Depends on: none
  - Expected outcome: child plan `d8nsud` (Order 07) is in `.aw/records/plans/executed/` with `- Status: executed` and verified tests for `BUG-27` through `BUG-30`.
  - Execution state: pending

- [ ] E-08 CONFIRM a67a3m REACHED executed
  - Depends on: E-01, E-02, E-03, E-04, E-05, E-06, E-07
  - Expected outcome: child plan `a67a3m` (Order 08) is in `.aw/records/plans/executed/` with `- Status: executed`, verified tests for `BUG-31` through `BUG-33`, and passing whole-Set `python -m pytest` plus `mypy` on three platforms.
  - Execution state: pending

## Child IPDs, sequence, and dependencies

| Order | Id | File | What it does | Depends on |
|---|---|---|---|---|
| 01 | `92iawz` | `.aw/records/plans/pending/20261130-a1130-bugs-01-92iawz-fix-systemexit-exit-code-capture-and-reserved-methods-filena.ipd.md` | Records the real exit code for `exit()`/`quit()` and direct `raise SystemExit(N)` instead of a fabricated 0, reserves `methods.md`/`methods.tex` so `pubrun.artifact()` cannot be overwritten by the generated report, and boots auto mode on the first real `import pubrun` after an `importlib.util.find_spec` probe (`BUG-01` to `BUG-03`). | none |
| 02 | `c63js0` | `.aw/records/plans/pending/20261130-a1130-bugs-02-c63js0-fix-file-i-o-provenance-filesystem-symlink-and-subprocess-re.ipd.md` | Registers provenance for `pubrun.open()` files that are never closed, fixes text-mode and `writelines()` input/output (I/O) access counters, times streamed hashes without caps, classifies a symlinked run dir by its target filesystem, and snapshots subprocess records for the serializer (`BUG-04` to `BUG-08`). | none |
| 03 | `ny80gv` | `.aw/records/plans/pending/20261130-a1130-bugs-03-ny80gv-fix-static-capture-invocation-config-packages-iowait-and-mar.ipd.md` | Recovers the module name for `python -m pkg` when pubrun is imported from the package `__init__`, accepts scalar `[capture] git`/`inputs` values, normalizes an unknown packages mode with a warning, excludes guest Central Processing Unit (CPU) time from iowait, and applies Python Enhancement Proposal (PEP) 440 exclusive ordering in markers (`BUG-09` to `BUG-13`). | none |
| 04 | `xksu8b` | `.aw/records/plans/pending/20261130-a1130-bugs-04-xksu8b-fix-uri-home-path-header-and-skip-key-redaction-and-share-sa.ipd.md` | Splits Uniform Resource Identifier (URI) userinfo at the last `@` and fails the share-safety gate closed on leftovers, matches whole home-directory segments, redacts `Authorization:` header credentials, and limits the bare-identity skip list to schema-defined objects (`BUG-14` to `BUG-17`). | none |
| 05 | `pug9c6` | `.aw/records/plans/pending/20261130-a1130-bugs-05-pug9c6-fix-exec-liveness-stale-remote-lock-close-out-elapsed-and-ex.ipd.md` | Anchors `pubrun exec` liveness on the wrapper Process ID (PID), trusts a finalized manifest over a remote lock, estimates crashed-run end time from artifact mtimes, and carries a split Carriage Return Line Feed (CRLF) across reads (`BUG-18` to `BUG-21`; `BUG-22` is carried by `ev5v7m`). | none |
| 06 | `ezehkk` | `.aw/records/plans/pending/20261130-a1130-bugs-06-ezehkk-fix-cli-broken-pipe-exit-choice-errors-show-arguments-and-se.ipd.md` | Flushes stdout inside the broken-pipe guard for Command-Line Interface (CLI) output, reports nested choice errors with their real choices, rejects an extra `show` positional with exit 2, and makes `self-check` inspect only config files the loader reads (`BUG-23` to `BUG-26`). | none |
| 07 | `d8nsud` | `.aw/records/plans/pending/20261130-a1130-bugs-07-d8nsud-fix-crash-diagnosis-git-dirty-preflight-input-dedupe-and-pat.ipd.md` | Stops treating a negative top-level exit code as a signal, excludes pubrun's own output dir from the git dirty probes, prefers a recorded digest in input preflight dedupe, and matches PATH segments as a multiset (`BUG-27` to `BUG-30`). | none |
| 08 | `a67a3m` | `.aw/records/plans/pending/20261130-a1130-bugs-08-a67a3m-fix-tui-config-save-path-sanitizer-and-run-whole-set-verific.ipd.md` | Stops the Terminal User Interface (TUI) config Save from copying `.config/pubrun/config.toml` into a shadowing `.pubrun.toml`, keeps CRLF in `scripts/sanitize_paths.py --fix`, anchors its home and hostname rules (`BUG-31` to `BUG-33`), then runs whole-Set `python -m pytest` and three-platform `mypy`. | `executed:92iawz`, `executed:c63js0`, `executed:ny80gv`, `executed:xksu8b`, `executed:pug9c6`, `executed:ezehkk`, `executed:d8nsud` |

## Completion criteria (the whole Set is done only when)

- Interpreter-exit finalization records the code of `exit(N)`/`quit(N)` on every supported Python, records the code of a module-level `raise SystemExit(N)` on Python 3.12+, and records `exit_code: null` (never 0) when it cannot prove a normal end; `methods.md`/`methods.tex` are reserved names; and `import pubrun` after a `find_spec` probe auto-starts a run. Owner: `92iawz`
- File I/O provenance records unclosed files, honest text-mode counters, and stream hash timing; filesystem classification follows symlinks; subprocess records are serialized from a snapshot. Owner: `c63js0`
- Static capture handles `python -m pkg` with an importing `__init__`, scalar section values, unknown packages modes, guest CPU time, and pre/post-release marker ordering. Owner: `ny80gv`
- No password fragment, home-directory tail, `Authorization` credential, or free-form username/hostname survives bundle export, and the share-safety gate refuses each leftover form. Owner: `xksu8b`
- `pubrun status`, `clean`, and reconciliation treat a live `exec` run as running after its command `exec`s; a remote stale lock no longer hides a finalized manifest; crashed close-out elapsed time is not near zero; and exec logs have no stray `\r`. Owner: `pug9c6`
- Text CLI commands exit 0 silently on a closed stdout pipe, nested choice errors name the real choices, `show` rejects extra positionals with exit 2, and `self-check` warns only about files the loader reads. Owner: `ezehkk`
- Crash diagnosis ignores negative top-level codes as signals, git dirty detection ignores pubrun's own output dir, input preflight compares a recorded digest, and PATH diff reports duplicate changes without `[ORDER CHANGED]`. Owner: `d8nsud`
- TUI config Save writes only panel-managed keys, `scripts/sanitize_paths.py --fix` keeps line endings, its rules no longer match inside Uniform Resource Locators (URLs), deeper paths, or words, and the full `python -m pytest` suite plus `mypy`, `mypy --platform win32`, and `mypy --platform darwin` pass. Owner: `a67a3m`

## Cross-IPD validation

- Exit-code consumers: `92iawz` can now record `exit_code: null` at interpreter-exit finalization, and `d8nsud` changes how `src/pubrun/report/crash_diag.py` reads the top-level exit code. `d8nsud`'s crash-diagnosis tests build their own manifests, and the whole-Set `python -m pytest` run in `a67a3m` exercises both together. Owner: `a67a3m`.
- Shared files within Set `a1130-bugs`: `src/pubrun/tracker.py` is edited by `92iawz` (`src/pubrun/tracker.py::Run._finalize_state` exit-code step) and `c63js0` (`src/pubrun/tracker.py::Run._rollback_owned_hooks` step 4 calling `src/pubrun/capture/file_io.py::finalize_pending_registrations`); `src/pubrun/capture/git.py` by `ny80gv` (`src/pubrun/capture/git.py::get_git` config read) and `d8nsud` (the `git status --porcelain` call); `src/pubrun/report/crash_diag.py` by `pug9c6` (`src/pubrun/report/crash_diag.py::_check_local_process_alive` callers) and `d8nsud` (`src/pubrun/report/crash_diag.py::_eval_signal_abort` and `::_eval_timeout`); `tests/test_crash_diag.py` by `pug9c6` and `d8nsud`; `docs/manifest.md` by `92iawz`, `c63js0`, `pug9c6`, and `d8nsud`; `docs/configuration.md` by `ny80gv` and `d8nsud`; and `tests/test_config_capture_modes.py` by `ny80gv` and `d8nsud`. Each pair edits different functions or lines, and each child runs in its own worktree through the merge-and-revalidate gate. The merged result (including any cross-Set merges with pending plans such as `ev5v7m` or Set `a1130-docs`) is validated by the whole-Set run. Owner: `a67a3m`.
- Redaction consumers: `xksu8b` changes `src/pubrun/capture/redaction.py::_DIAG_URI_USERPASS_RE` and `::_DIAG_URI_TOKEN_RE`, which `src/pubrun/bundle/redact.py` and `src/pubrun/bundle/share_safety.py` also use. `xksu8b` tests all three paths; the whole-Set run covers every other caller. Owner: `a67a3m`.

## Deferred / out of scope (with reason)

- `BUG-34` (Medium severity): a `sys.exit(N)` call that the host program catches (for example an `argparse` error handled in `try`/`except SystemExit`) leaves the run recorded as `failed` with that stale code when the script then ends normally without calling another pubrun Application Programming Interface (API). The fix needs proof that the `SystemExit` was handled: a `sys.monitoring` `EXCEPTION_HANDLED` callback on Python 3.12+ and a different provisional-code rule on 3.8 to 3.11, which interacts with the `sys.exit` owner-slot shim and `src/pubrun/capture/signals.py::clear_stale_sys_exit`. Remediation Risk **Medium-High** on **Complexity**.
  - Carrier-Declined: deferred from Set `a1130-bugs` because of Medium-High Complexity Remediation Risk; `92iawz` changes the same finalization step, so this is best designed after it lands.
- `BUG-22` (Low): the `pubrun exec` lock omits `run_label`. Pending plan `ev5v7m` (`.aw/records/plans/pending/20261130-uu8jmp-01-ev5v7m-honor-pubrun-label-and-core-label-in-pubrun-exec-and-write-r.ipd.md`, Set `uu8jmp`, E-03) adds the same `src/pubrun/exec_wrapper/runner.py::_write_exec_lock_file` line and its tests, so no child here repeats it.
  - Carrier: ev5v7m
  - Carrier-Evidence: .aw/records/plans/executed/20261130-uu8jmp-01-ev5v7m-honor-pubrun-label-and-core-label-in-pubrun-exec-and-write-r.ipd.md
- `CHANGELOG.md` is not edited by any child.
  - Carrier-Declined: the release-notes workflow drafts changelog entries from the executed changes at release time.

## Scope check

- Over-scope: none. Every child fix addresses a defect reproduced at HEAD; the docs edits describe behavior the same child changes.
- Under-scope: none. All 32 in-scope defects are assigned to exactly one child, each with a behavioral regression test; `BUG-34` is deferred with a reason; `a67a3m` performs the whole-Set measurement.

## Required tests / validation

This orchestrator runs no tests. Each child runs targeted `pytest` for the tests it adds, and child `a67a3m` (Order 08) runs the whole-Set `python -m pytest`, `mypy`, `mypy --platform win32`, and `mypy --platform darwin` after children `92iawz`, `c63js0`, `ny80gv`, `xksu8b`, `pug9c6`, `ezehkk`, and `d8nsud` reach `executed`.

## Open questions

None.

## Validation and cross-check (verify before reporting the Set complete)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'. Runtime-demonstration reachability rule: for each `V-*` item demanding the software be observed acting (such as a run, a dispatch, or a transition), as distinct from items demanding a diff, a file's content, or a test result, which are reachable by construction, name the code path that produces the observation or the sibling `E-*` that creates it, else the demand is UNDER-SCOPE.

- [ ] V-01 validates E-01
  - Required evidence: Paste the output of `ls .aw/records/plans/executed/ | grep 92iawz` and `grep -E "^- Status:" <that file>`, showing `20261130-a1130-bugs-01-92iawz-fix-systemexit-exit-code-capture-and-reserved-methods-filena.ipd.md` in `.aw/records/plans/executed/` with `- Status: executed`.
  - Observed evidence:
  - Result: pending

- [ ] V-02 validates E-02
  - Required evidence: Paste the output of `ls .aw/records/plans/executed/ | grep c63js0` and `grep -E "^- Status:" <that file>`, showing `20261130-a1130-bugs-02-c63js0-fix-file-i-o-provenance-filesystem-symlink-and-subprocess-re.ipd.md` in `.aw/records/plans/executed/` with `- Status: executed`.
  - Observed evidence:
  - Result: pending

- [ ] V-03 validates E-03
  - Required evidence: Paste the output of `ls .aw/records/plans/executed/ | grep ny80gv` and `grep -E "^- Status:" <that file>`, showing `20261130-a1130-bugs-03-ny80gv-fix-static-capture-invocation-config-packages-iowait-and-mar.ipd.md` in `.aw/records/plans/executed/` with `- Status: executed`.
  - Observed evidence:
  - Result: pending

- [ ] V-04 validates E-04
  - Required evidence: Paste the output of `ls .aw/records/plans/executed/ | grep xksu8b` and `grep -E "^- Status:" <that file>`, showing `20261130-a1130-bugs-04-xksu8b-fix-uri-home-path-header-and-skip-key-redaction-and-share-sa.ipd.md` in `.aw/records/plans/executed/` with `- Status: executed`.
  - Observed evidence:
  - Result: pending

- [ ] V-05 validates E-05
  - Required evidence: Paste the output of `ls .aw/records/plans/executed/ | grep pug9c6` and `grep -E "^- Status:" <that file>`, showing `20261130-a1130-bugs-05-pug9c6-fix-exec-liveness-stale-remote-lock-close-out-elapsed-and-ex.ipd.md` in `.aw/records/plans/executed/` with `- Status: executed`.
  - Observed evidence:
  - Result: pending

- [ ] V-06 validates E-06
  - Required evidence: Paste the output of `ls .aw/records/plans/executed/ | grep ezehkk` and `grep -E "^- Status:" <that file>`, showing `20261130-a1130-bugs-06-ezehkk-fix-cli-broken-pipe-exit-choice-errors-show-arguments-and-se.ipd.md` in `.aw/records/plans/executed/` with `- Status: executed`.
  - Observed evidence:
  - Result: pending

- [ ] V-07 validates E-07
  - Required evidence: Paste the output of `ls .aw/records/plans/executed/ | grep d8nsud` and `grep -E "^- Status:" <that file>`, showing `20261130-a1130-bugs-07-d8nsud-fix-crash-diagnosis-git-dirty-preflight-input-dedupe-and-pat.ipd.md` in `.aw/records/plans/executed/` with `- Status: executed`.
  - Observed evidence:
  - Result: pending

- [ ] V-08 validates E-08
  - Required evidence: Paste the output of `ls .aw/records/plans/executed/ | grep a67a3m` and `grep -E "^- Status:" <that file>`, showing `20261130-a1130-bugs-08-a67a3m-fix-tui-config-save-path-sanitizer-and-run-whole-set-verific.ipd.md` in `.aw/records/plans/executed/` with `- Status: executed`.
  - Observed evidence:
  - Result: pending

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

Execution contract (applies once a human approves this orchestrator and each child, `- Status: approved`):
1. **Open questions gate:** Neither this orchestrator nor its eight children have open blocking questions. Child dependencies are enforced: `a67a3m` waits for `executed:92iawz`, `executed:c63js0`, `executed:ny80gv`, `executed:xksu8b`, `executed:pug9c6`, `executed:ezehkk`, and `executed:d8nsud`. Children 01 to 07 have no prerequisites.
2. **Scope fence:** This orchestrator edits no files. Each child declares its own `- Scope-Paths:`; the list above is their union for reference. If a child must edit an undeclared file or leaves a declared path untouched, it justifies or acknowledges that at finalization with `--scope-reason` or `--scope-ack`.
3. **Honesty rule:** Each child pastes the actual runner output in its `V-*` `Observed evidence:` fields and never claims un-run success. The `V-*` items above paste the actual directory listing and status lines.
4. **Path-scoped commits:** Each child commits only its own changed files with `aw commit <child-id6> -- <paths>`. Never use `git add -A`, never commit unrelated files, and never push without an explicit human request.
5. **Lifecycle transition:** This orchestrator is not agent-executed. Once all eight child IPDs reach `executed` on disk, in a managed lane the runner retires `0omt72` to `executed` automatically; if finalizing by hand outside a managed lane, a maintainer runs `aw ipd finalize 0omt72`. Never hand-roll `git mv` to `executed/`.
