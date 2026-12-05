---
id: 37vip-xuh26
status: executed
---
<!-- aw-managed: metadata lives in .aw/records/meta/37vip-xuh26.jsonl; use `aw show 37vip-xuh26`; agents read .aw/AGENT_QUICKSTART.md -->
# IPD: Fix verified correctness bugs found by the 2026-11-30 bugs assessment

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md`, including requirement 12 (diagrams).

## Concern

bugs

## Scope

whole project (pubrun)

## Goal

The 2026-11-30 bugs assessment of `src/`, `scripts/`, and `hatch_build.py` found 34 distinct correctness defects, each reproduced at HEAD `2d7c8c3` (the `src/` tree is unchanged at `ee7b8c8`). This orchestrator coordinates eight child Implementation Plan Documents (IPDs) that fix 32 of them (`BUG-01` through `BUG-33` except `BUG-22`, which pending plan `56wiw-saj81` already fixes), each with a behavioral regression test, and one child that runs the whole-Set test suite and three-platform type check. `BUG-34` is deferred (see Deferred).

The defects that matter most: a script that ends with `raise SystemExit(3)` or `exit(4)` is recorded as a clean exit with code 0 (`BUG-01`); a database password containing `@` survives redaction and passes the bundle share-safety gate (`BUG-14`); a home directory whose name contains a space ships the rest of the name in a bundle (`BUG-15`); and `pubrun clean` deletes the logs of a live `pubrun exec` run whose command `exec`s into another program (`BUG-18`).

This orchestrator performs no implementation work itself. The runner retires it once all eight child IPDs reach `executed`.

```mermaid
flowchart TD
    C1["01 69wuq-teb39: exit-code capture, reserved methods files, spec-probe boot"] --> C8
    C2["02 61gob-gez53: file I/O provenance, filesystem symlinks, subprocess records"] --> C8
    C3["03 20neg-kod87: invocation, scalar config, packages mode, iowait, markers"] --> C8
    C4["04 69reg-tof18: URI, home-path, header, skip-key redaction and gate"] --> C8
    C5["05 88pod-xeb14: exec liveness, remote lock, close-out elapsed, exec logs"] --> C8
    C6["06 35ges-qow43: CLI broken pipe, choice errors, show args, self-check config"] --> C8
    C7["07 86nih-woc60: crash diagnosis, git dirty, input dedupe, PATH diff"] --> C8
    C8["08 43qis-fus22: TUI config save, path sanitizer, whole-Set pytest and mypy"] --> O["00 37vip-xuh26: retired once all eight children are executed"]
```

## Detailed Implementation Checklist (TODO)


> Its own E-*/V-* items were NOT performed; the runner superseded them by enforcing the ordering, the isolation and the per-child merge gate.

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: write for a modest executor that cannot hold much in its head. Each E-item is one step (one concern, about one file, executable in one focused pass) and its V-item names each unit it covers with its own check; a plan stays at about 5 E-items and 8 work Scope-Paths, else split it into more child plans (guidance, `IPD-Z603`). Accepted execution states: blocked, failed, pending, performed; terminal gate demands 'performed'.

### Task group 1: Confirm all eight child IPDs reach `executed`

- [ ] E-01 CONFIRM 69wuq-teb39 REACHED executed
  - Depends on: none
  - Expected outcome: child plan `69wuq-teb39` (Order 01) is in `.aw/records/plans/executed/` with `- Status: executed` and verified tests for `BUG-01` through `BUG-03`.
  - Execution state: pending

- [ ] E-02 CONFIRM 61gob-gez53 REACHED executed
  - Depends on: none
  - Expected outcome: child plan `61gob-gez53` (Order 02) is in `.aw/records/plans/executed/` with `- Status: executed` and verified tests for `BUG-04` through `BUG-08`.
  - Execution state: pending

- [ ] E-03 CONFIRM 20neg-kod87 REACHED executed
  - Depends on: none
  - Expected outcome: child plan `20neg-kod87` (Order 03) is in `.aw/records/plans/executed/` with `- Status: executed` and verified tests for `BUG-09` through `BUG-13`.
  - Execution state: pending

- [ ] E-04 CONFIRM 69reg-tof18 REACHED executed
  - Depends on: none
  - Expected outcome: child plan `69reg-tof18` (Order 04) is in `.aw/records/plans/executed/` with `- Status: executed` and verified tests for `BUG-14` through `BUG-17`.
  - Execution state: pending

- [ ] E-05 CONFIRM 88pod-xeb14 REACHED executed
  - Depends on: none
  - Expected outcome: child plan `88pod-xeb14` (Order 05) is in `.aw/records/plans/executed/` with `- Status: executed` and verified tests for `BUG-18` through `BUG-21`.
  - Execution state: pending

- [ ] E-06 CONFIRM 35ges-qow43 REACHED executed
  - Depends on: none
  - Expected outcome: child plan `35ges-qow43` (Order 06) is in `.aw/records/plans/executed/` with `- Status: executed` and verified tests for `BUG-23` through `BUG-26`.
  - Execution state: pending

- [ ] E-07 CONFIRM 86nih-woc60 REACHED executed
  - Depends on: none
  - Expected outcome: child plan `86nih-woc60` (Order 07) is in `.aw/records/plans/executed/` with `- Status: executed` and verified tests for `BUG-27` through `BUG-30`.
  - Execution state: pending

- [ ] E-08 CONFIRM 43qis-fus22 REACHED executed
  - Depends on: E-01, E-02, E-03, E-04, E-05, E-06, E-07
  - Expected outcome: child plan `43qis-fus22` (Order 08) is in `.aw/records/plans/executed/` with `- Status: executed`, verified tests for `BUG-31` through `BUG-33`, and passing whole-Set `python -m pytest` plus `mypy` on three platforms.
  - Execution state: pending

## Child IPDs, sequence, and dependencies

| Order | Id | File | What it does | Depends on |
|---|---|---|---|---|
| 01 | `69wuq-teb39` | `.aw/records/plans/pending/20261130-a1130-bugs-01-69wuq-teb39-fix-systemexit-exit-code-capture-and-reserved-methods-filena.ipd.md` | Records the real exit code for `exit()`/`quit()` and direct `raise SystemExit(N)` instead of a fabricated 0, reserves `methods.md`/`methods.tex` so `pubrun.artifact()` cannot be overwritten by the generated report, and boots auto mode on the first real `import pubrun` after an `importlib.util.find_spec` probe (`BUG-01` to `BUG-03`). | none |
| 02 | `61gob-gez53` | `.aw/records/plans/pending/20261130-a1130-bugs-02-61gob-gez53-fix-file-i-o-provenance-filesystem-symlink-and-subprocess-re.ipd.md` | Registers provenance for `pubrun.open()` files that are never closed, fixes text-mode and `writelines()` input/output (I/O) access counters, times streamed hashes without caps, classifies a symlinked run dir by its target filesystem, and snapshots subprocess records for the serializer (`BUG-04` to `BUG-08`). | none |
| 03 | `20neg-kod87` | `.aw/records/plans/pending/20261130-a1130-bugs-03-20neg-kod87-fix-static-capture-invocation-config-packages-iowait-and-mar.ipd.md` | Recovers the module name for `python -m pkg` when pubrun is imported from the package `__init__`, accepts scalar `[capture] git`/`inputs` values, normalizes an unknown packages mode with a warning, excludes guest Central Processing Unit (CPU) time from iowait, and applies Python Enhancement Proposal (PEP) 440 exclusive ordering in markers (`BUG-09` to `BUG-13`). | none |
| 04 | `69reg-tof18` | `.aw/records/plans/pending/20261130-a1130-bugs-04-69reg-tof18-fix-uri-home-path-header-and-skip-key-redaction-and-share-sa.ipd.md` | Splits Uniform Resource Identifier (URI) userinfo at the last `@` and fails the share-safety gate closed on leftovers, matches whole home-directory segments, redacts `Authorization:` header credentials, and limits the bare-identity skip list to schema-defined objects (`BUG-14` to `BUG-17`). | none |
| 05 | `88pod-xeb14` | `.aw/records/plans/pending/20261130-a1130-bugs-05-88pod-xeb14-fix-exec-liveness-stale-remote-lock-close-out-elapsed-and-ex.ipd.md` | Anchors `pubrun exec` liveness on the wrapper Process ID (PID), trusts a finalized manifest over a remote lock, estimates crashed-run end time from artifact mtimes, and carries a split Carriage Return Line Feed (CRLF) across reads (`BUG-18` to `BUG-21`; `BUG-22` is carried by `56wiw-saj81`). | none |
| 06 | `35ges-qow43` | `.aw/records/plans/pending/20261130-a1130-bugs-06-35ges-qow43-fix-cli-broken-pipe-exit-choice-errors-show-arguments-and-se.ipd.md` | Flushes stdout inside the broken-pipe guard for Command-Line Interface (CLI) output, reports nested choice errors with their real choices, rejects an extra `show` positional with exit 2, and makes `self-check` inspect only config files the loader reads (`BUG-23` to `BUG-26`). | none |
| 07 | `86nih-woc60` | `.aw/records/plans/pending/20261130-a1130-bugs-07-86nih-woc60-fix-crash-diagnosis-git-dirty-preflight-input-dedupe-and-pat.ipd.md` | Stops treating a negative top-level exit code as a signal, excludes pubrun's own output dir from the git dirty probes, prefers a recorded digest in input preflight dedupe, and matches PATH segments as a multiset (`BUG-27` to `BUG-30`). | none |
| 08 | `43qis-fus22` | `.aw/records/plans/pending/20261130-a1130-bugs-08-43qis-fus22-fix-tui-config-save-path-sanitizer-and-run-whole-set-verific.ipd.md` | Stops the Terminal User Interface (TUI) config Save from copying `.config/pubrun/config.toml` into a shadowing `.pubrun.toml`, keeps CRLF in `scripts/sanitize_paths.py --fix`, anchors its home and hostname rules (`BUG-31` to `BUG-33`), then runs whole-Set `python -m pytest` and three-platform `mypy`. | `executed:69wuq-teb39`, `executed:61gob-gez53`, `executed:20neg-kod87`, `executed:69reg-tof18`, `executed:88pod-xeb14`, `executed:35ges-qow43`, `executed:86nih-woc60` |

## Completion criteria (the whole Set is done only when)

- Interpreter-exit finalization records the code of `exit(N)`/`quit(N)` on every supported Python, records the code of a module-level `raise SystemExit(N)` on Python 3.12+, and records `exit_code: null` (never 0) when it cannot prove a normal end; `methods.md`/`methods.tex` are reserved names; and `import pubrun` after a `find_spec` probe auto-starts a run. Owner: `69wuq-teb39`
- File I/O provenance records unclosed files, honest text-mode counters, and stream hash timing; filesystem classification follows symlinks; subprocess records are serialized from a snapshot. Owner: `61gob-gez53`
- Static capture handles `python -m pkg` with an importing `__init__`, scalar section values, unknown packages modes, guest CPU time, and pre/post-release marker ordering. Owner: `20neg-kod87`
- No password fragment, home-directory tail, `Authorization` credential, or free-form username/hostname survives bundle export, and the share-safety gate refuses each leftover form. Owner: `69reg-tof18`
- `pubrun status`, `clean`, and reconciliation treat a live `exec` run as running after its command `exec`s; a remote stale lock no longer hides a finalized manifest; crashed close-out elapsed time is not near zero; and exec logs have no stray `\r`. Owner: `88pod-xeb14`
- Text CLI commands exit 0 silently on a closed stdout pipe, nested choice errors name the real choices, `show` rejects extra positionals with exit 2, and `self-check` warns only about files the loader reads. Owner: `35ges-qow43`
- Crash diagnosis ignores negative top-level codes as signals, git dirty detection ignores pubrun's own output dir, input preflight compares a recorded digest, and PATH diff reports duplicate changes without `[ORDER CHANGED]`. Owner: `86nih-woc60`
- TUI config Save writes only panel-managed keys, `scripts/sanitize_paths.py --fix` keeps line endings, its rules no longer match inside Uniform Resource Locators (URLs), deeper paths, or words, and the full `python -m pytest` suite plus `mypy`, `mypy --platform win32`, and `mypy --platform darwin` pass. Owner: `43qis-fus22`

## Cross-IPD validation

- Exit-code consumers: `69wuq-teb39` can now record `exit_code: null` at interpreter-exit finalization, and `86nih-woc60` changes how `src/pubrun/report/crash_diag.py` reads the top-level exit code. `86nih-woc60`'s crash-diagnosis tests build their own manifests, and the whole-Set `python -m pytest` run in `43qis-fus22` exercises both together. Owner: `43qis-fus22`.
- Shared files within Set `a1130-bugs`: `src/pubrun/tracker.py` is edited by `69wuq-teb39` (`src/pubrun/tracker.py::Run._finalize_state` exit-code step) and `61gob-gez53` (`src/pubrun/tracker.py::Run._rollback_owned_hooks` step 4 calling `src/pubrun/capture/file_io.py::finalize_pending_registrations`); `src/pubrun/capture/git.py` by `20neg-kod87` (`src/pubrun/capture/git.py::get_git` config read) and `86nih-woc60` (the `git status --porcelain` call); `src/pubrun/report/crash_diag.py` by `88pod-xeb14` (`src/pubrun/report/crash_diag.py::_check_local_process_alive` callers) and `86nih-woc60` (`src/pubrun/report/crash_diag.py::_eval_signal_abort` and `::_eval_timeout`); `tests/test_crash_diag.py` by `88pod-xeb14` and `86nih-woc60`; `docs/manifest.md` by `69wuq-teb39`, `61gob-gez53`, `88pod-xeb14`, and `86nih-woc60`; `docs/configuration.md` by `20neg-kod87` and `86nih-woc60`; and `tests/test_config_capture_modes.py` by `20neg-kod87` and `86nih-woc60`. Each pair edits different functions or lines, and each child runs in its own worktree through the merge-and-revalidate gate. The merged result (including any cross-Set merges with pending plans such as `56wiw-saj81` or Set `a1130-docs`) is validated by the whole-Set run. Owner: `43qis-fus22`.
- Redaction consumers: `69reg-tof18` changes `src/pubrun/capture/redaction.py::_DIAG_URI_USERPASS_RE` and `::_DIAG_URI_TOKEN_RE`, which `src/pubrun/bundle/redact.py` and `src/pubrun/bundle/share_safety.py` also use. `69reg-tof18` tests all three paths; the whole-Set run covers every other caller. Owner: `43qis-fus22`.

## Deferred / out of scope (with reason)

- `BUG-34` (Medium severity): a `sys.exit(N)` call that the host program catches (for example an `argparse` error handled in `try`/`except SystemExit`) leaves the run recorded as `failed` with that stale code when the script then ends normally without calling another pubrun Application Programming Interface (API). The fix needs proof that the `SystemExit` was handled: a `sys.monitoring` `EXCEPTION_HANDLED` callback on Python 3.12+ and a different provisional-code rule on 3.8 to 3.11, which interacts with the `sys.exit` owner-slot shim and `src/pubrun/capture/signals.py::clear_stale_sys_exit`. Remediation Risk **Medium-High** on **Complexity**.
  - Carrier-Declined: deferred from Set `a1130-bugs` because of Medium-High Complexity Remediation Risk; `69wuq-teb39` changes the same finalization step, so this is best designed after it lands.
- `BUG-22` (Low): the `pubrun exec` lock omits `run_label`. Pending plan `56wiw-saj81` (`.aw/records/plans/pending/20261130-pubrunlabelc-01-56wiw-saj81-honor-pubrun-label-and-core-label-in-pubrun-exec-and-write-r.ipd.md`, Set `38haw-sed13`, E-03) adds the same `src/pubrun/exec_wrapper/runner.py::_write_exec_lock_file` line and its tests, so no child here repeats it.
  - Carrier: 56wiw-saj81
  - Carrier-Evidence: .aw/records/plans/executed/20261130-pubrunlabelc-01-56wiw-saj81-honor-pubrun-label-and-core-label-in-pubrun-exec-and-write-r.ipd.md
- `CHANGELOG.md` is not edited by any child.
  - Carrier-Declined: the release-notes workflow drafts changelog entries from the executed changes at release time.

## Scope check

- Over-scope: none. Every child fix addresses a defect reproduced at HEAD; the docs edits describe behavior the same child changes.
- Under-scope: none. All 32 in-scope defects are assigned to exactly one child, each with a behavioral regression test; `BUG-34` is deferred with a reason; `43qis-fus22` performs the whole-Set measurement.

## Required tests / validation

This orchestrator runs no tests. Each child runs targeted `pytest` for the tests it adds, and child `43qis-fus22` (Order 08) runs the whole-Set `python -m pytest`, `mypy`, `mypy --platform win32`, and `mypy --platform darwin` after children `69wuq-teb39`, `61gob-gez53`, `20neg-kod87`, `69reg-tof18`, `88pod-xeb14`, `35ges-qow43`, and `86nih-woc60` reach `executed`.

## Open questions

None.

## Validation and cross-check (verify before reporting the Set complete)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'. Runtime-demonstration reachability rule: for each `V-*` item demanding the software be observed acting (such as a run, a dispatch, or a transition), as distinct from items demanding a diff, a file's content, or a test result, which are reachable by construction, name the code path that produces the observation or the sibling `E-*` that creates it, else the demand is UNDER-SCOPE.

- [ ] V-01 validates E-01
  - Required evidence: Paste the output of `ls .aw/records/plans/executed/ | grep 69wuq-teb39` and `grep -E "^- Status:" <that file>`, showing `20261130-a1130-bugs-01-69wuq-teb39-fix-systemexit-exit-code-capture-and-reserved-methods-filena.ipd.md` in `.aw/records/plans/executed/` with `- Status: executed`.
  - Observed evidence:
  - Result: pending

- [ ] V-02 validates E-02
  - Required evidence: Paste the output of `ls .aw/records/plans/executed/ | grep 61gob-gez53` and `grep -E "^- Status:" <that file>`, showing `20261130-a1130-bugs-02-61gob-gez53-fix-file-i-o-provenance-filesystem-symlink-and-subprocess-re.ipd.md` in `.aw/records/plans/executed/` with `- Status: executed`.
  - Observed evidence:
  - Result: pending

- [ ] V-03 validates E-03
  - Required evidence: Paste the output of `ls .aw/records/plans/executed/ | grep 20neg-kod87` and `grep -E "^- Status:" <that file>`, showing `20261130-a1130-bugs-03-20neg-kod87-fix-static-capture-invocation-config-packages-iowait-and-mar.ipd.md` in `.aw/records/plans/executed/` with `- Status: executed`.
  - Observed evidence:
  - Result: pending

- [ ] V-04 validates E-04
  - Required evidence: Paste the output of `ls .aw/records/plans/executed/ | grep 69reg-tof18` and `grep -E "^- Status:" <that file>`, showing `20261130-a1130-bugs-04-69reg-tof18-fix-uri-home-path-header-and-skip-key-redaction-and-share-sa.ipd.md` in `.aw/records/plans/executed/` with `- Status: executed`.
  - Observed evidence:
  - Result: pending

- [ ] V-05 validates E-05
  - Required evidence: Paste the output of `ls .aw/records/plans/executed/ | grep 88pod-xeb14` and `grep -E "^- Status:" <that file>`, showing `20261130-a1130-bugs-05-88pod-xeb14-fix-exec-liveness-stale-remote-lock-close-out-elapsed-and-ex.ipd.md` in `.aw/records/plans/executed/` with `- Status: executed`.
  - Observed evidence:
  - Result: pending

- [ ] V-06 validates E-06
  - Required evidence: Paste the output of `ls .aw/records/plans/executed/ | grep 35ges-qow43` and `grep -E "^- Status:" <that file>`, showing `20261130-a1130-bugs-06-35ges-qow43-fix-cli-broken-pipe-exit-choice-errors-show-arguments-and-se.ipd.md` in `.aw/records/plans/executed/` with `- Status: executed`.
  - Observed evidence:
  - Result: pending

- [ ] V-07 validates E-07
  - Required evidence: Paste the output of `ls .aw/records/plans/executed/ | grep 86nih-woc60` and `grep -E "^- Status:" <that file>`, showing `20261130-a1130-bugs-07-86nih-woc60-fix-crash-diagnosis-git-dirty-preflight-input-dedupe-and-pat.ipd.md` in `.aw/records/plans/executed/` with `- Status: executed`.
  - Observed evidence:
  - Result: pending

- [ ] V-08 validates E-08
  - Required evidence: Paste the output of `ls .aw/records/plans/executed/ | grep 43qis-fus22` and `grep -E "^- Status:" <that file>`, showing `20261130-a1130-bugs-08-43qis-fus22-fix-tui-config-save-path-sanitizer-and-run-whole-set-verific.ipd.md` in `.aw/records/plans/executed/` with `- Status: executed`.
  - Observed evidence:
  - Result: pending

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

Execution contract (applies once a human approves this orchestrator and each child, `- Status: approved`):
1. **Open questions gate:** Neither this orchestrator nor its eight children have open blocking questions. Child dependencies are enforced: `43qis-fus22` waits for `executed:69wuq-teb39`, `executed:61gob-gez53`, `executed:20neg-kod87`, `executed:69reg-tof18`, `executed:88pod-xeb14`, `executed:35ges-qow43`, and `executed:86nih-woc60`. Children 01 to 07 have no prerequisites.
2. **Scope fence:** This orchestrator edits no files. Each child declares its own `- Scope-Paths:`; the list above is their union for reference. If a child must edit an undeclared file or leaves a declared path untouched, it justifies or acknowledges that at finalization with `--scope-reason` or `--scope-ack`.
3. **Honesty rule:** Each child pastes the actual runner output in its `V-*` `Observed evidence:` fields and never claims un-run success. The `V-*` items above paste the actual directory listing and status lines.
4. **Path-scoped commits:** Each child commits only its own changed files with `aw commit <child-id6> -- <paths>`. Never use `git add -A`, never commit unrelated files, and never push without an explicit human request.
5. **Lifecycle transition:** This orchestrator is not agent-executed. Once all eight child IPDs reach `executed` on disk, in a managed lane the runner retires `37vip-xuh26` to `executed` automatically; if finalizing by hand outside a managed lane, a maintainer runs `aw ipd finalize 37vip-xuh26`. Never hand-roll `git mv` to `executed/`.
