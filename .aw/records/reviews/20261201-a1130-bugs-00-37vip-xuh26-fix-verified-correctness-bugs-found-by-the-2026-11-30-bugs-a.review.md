---
subject: 37vip-xuh26
subject_type: ipd
---
<!-- aw-managed: review metadata lives in .aw/records/meta/37vip-xuh26.jsonl; use aw show 37vip-xuh26; agents read .aw/AGENT_QUICKSTART.md -->
# Review findings: ipd 37vip-xuh26

## Round 1

### Step P

- Checked: `.aw/records/plans/pending/20261130-a1130-bugs-00-37vip-xuh26-fix-verified-correctness-bugs-found-by-the-2026-11-30-bugs-a.ipd.md` against `.aw/system/workflows/technical-writing/technical-writing.md` requirements 1 through 12 and `.aw/system/workflows/plan-review/steps/p-proofread.md`.
- Found: line 21 carried legacy `.agents/workflows/` fallback boilerplate; acronyms `I/O`, `CPU`, `PEP`, `URI`, `PID`, `CRLF`, `CLI`, `TUI`, `URL`, and `API` were unexpanded at first prose use; code citations in `## Cross-IPD validation` and `## Deferred / out of scope` used bare symbol names instead of `path::Symbol`; and gate clause 5 did not explicitly forbid hand-rolled `git mv` to `executed/` (`PR-003`). The Mermaid flowchart accurately matches the child dependency graph and orchestrator retirement flow.

### Proofreading

#### Changes
| Location | Old text summary | New text summary | Reason |
|---|---|---|---|
| Line 21, `## Child IPDs`, `## Completion criteria`, `## Cross-IPD validation`, `## Deferred / out of scope`, gate clause 5 | Legacy `.agents/workflows/` parenthetical; unexpanded `I/O`, `CPU`, `PEP`, `URI`, `PID`, `CRLF`, `CLI`, `TUI`, `URL`, `API`; bare symbol names without `path::Symbol`; gate clause 5 omitted hand-rolled `git mv` ban | Clean technical-writing standard pointer; expanded acronyms on first prose use; standardized citations to `path::Symbol`; added `Never hand-roll git mv to executed/.` | `p-proofread.md` Section 11.1, technical writing Reqs 1 and 11, and S7 execution contract (`PR-003`) |
| `## Cross-IPD validation` | Omitted `tests/test_crash_diag.py` (shared by `88pod-xeb14` and `86nih-woc60`) from the shared-files list; described `61gob-gez53`'s `tracker.py` edit as "the teardown step" instead of `Run._rollback_owned_hooks` step 4; omitted cross-Set merge note for `56wiw-saj81` and `a1130-docs` | Added `tests/test_crash_diag.py`, cited `src/pubrun/tracker.py::Run._rollback_owned_hooks` step 4 calling `src/pubrun/capture/file_io.py::finalize_pending_registrations`, and noted cross-Set merges validated by `43qis-fus22` | Accurate Set-wide shared-file inventory and alignment with reviewed children `61gob-gez53`, `88pod-xeb14`, and `86nih-woc60` (`PR-001`) |
| `## Deferred / out of scope` (`BUG-22`) | Used `- Carrier-Evidence:` pointing to pending (`reviewed`) plan `56wiw-saj81` alongside `- Carrier: 56wiw-saj81` | Kept `- Carrier: 56wiw-saj81` and cited `56wiw-saj81`'s path in the bullet prose (removing misused `- Carrier-Evidence:`) | `s5-questions.md` restricts `- Carrier-Evidence:` to already-executed plans or implemented specs (`PR-002`) |

#### Issues
| ID | Location | Ambiguity | Information needed | Recommended answer | Recommendation strength |
|---|---|---|---|---|---|

### Step R1

- Checked: `.aw/records/plans/pending/20261130-a1130-bugs-00-37vip-xuh26-fix-verified-correctness-bugs-found-by-the-2026-11-30-bugs-a.ipd.md`, all eight child IPDs in Set `a1130-bugs` (`69wuq-teb39`, `61gob-gez53`, `20neg-kod87`, `69reg-tof18`, `88pod-xeb14`, `35ges-qow43`, `86nih-woc60`, `43qis-fus22`), all seven child review records (`69wuq-teb39`..`86nih-woc60`), pending carrier plan `56wiw-saj81` (`.aw/records/plans/pending/20261130-pubrunlabelc-01-56wiw-saj81-honor-pubrun-label-and-core-label-in-pubrun-exec-and-write-r.ipd.md`), all 56 unique `- Scope-Paths:` on disk, git commits `2d7c8c3` and `ee7b8c8`, and all cited production symbols (`src/pubrun/tracker.py::Run._finalize_state`, `src/pubrun/capture/file_io.py::finalize_pending_registrations`, `src/pubrun/capture/signals.py::clear_stale_sys_exit`, `src/pubrun/capture/git.py::get_git`, `src/pubrun/report/crash_diag.py::_check_local_process_alive`, `_eval_signal_abort`, `_eval_timeout`, `src/pubrun/capture/redaction.py::_DIAG_URI_USERPASS_RE`, `_DIAG_URI_TOKEN_RE`, `src/pubrun/exec_wrapper/runner.py::_write_exec_lock_file`).
- Verified: every cited git commit, file path (56/56 present on disk), child filename, carrier plan, and production symbol resolves accurately. Found `tests/test_crash_diag.py` omitted from the shared-files list and `61gob-gez53`'s `tracker.py` location imprecise (`PR-001`), and `- Carrier-Evidence:` misused for pending plan `56wiw-saj81` (`PR-002`).

### Step R2

- Checked: `aw ipd lint --phase author --agent` (clean, exit 0, 0 findings), `E-01`..`E-08` <-> `V-01`..`V-08` bijection (`Highest E allocated: 08`), typed child-tracking row conformance (`IPD-S407`: all eight `CONFIRM <id6> REACHED executed` rows intact, rows 8 -> 8), exact child filenames in `## Child IPDs` and `V-01`..`V-08`, exact 56-path `- Scope-Paths:` union across all eight children (zero missing, zero extra), five-point orchestrator execution contract, and orchestrator coverage (`IPD-S408`).
- Coverage check (`IPD-S408`):
  - Pre-pass: `aw ipd coverage 37vip-xuh26` exited `0` (`Orchestrator 37vip-xuh26 is ready for review.`).
  - Attempt 1 (after Round 1 edits): `aw ipd coverage --no-commit 37vip-xuh26` exited `0` (`Orchestrator 37vip-xuh26 is ready for review.`, fingerprint `900df5405905`, `- Coverage: pass`). Rows: 8 -> 8.

### Step R7

- Checked: Set-wide consistency across `37vip-xuh26` and all eight child plans (`69wuq-teb39`, `61gob-gez53`, `20neg-kod87`, `69reg-tof18`, `88pod-xeb14`, `35ges-qow43`, `86nih-woc60`, all `- Status: reviewed`, `- Readiness: go-pending-approval`; and `43qis-fus22`, `- Status: to-review`). Verified exact 56-path `- Scope-Paths:` union, exact dependency DAG (`69wuq-teb39`..`86nih-woc60` have `Item-Dependencies: none`; `43qis-fus22` depends on `executed:` of all seven preceding children), exact bug partitioning (`BUG-01`..`BUG-03` in `69wuq-teb39`, `BUG-04`..`BUG-08` in `61gob-gez53`, `BUG-09`..`BUG-13` in `20neg-kod87`, `BUG-14`..`BUG-17` in `69reg-tof18`, `BUG-18`..`BUG-21` in `88pod-xeb14`, `BUG-22` carried by `56wiw-saj81`, `BUG-23`..`BUG-26` in `35ges-qow43`, `BUG-27`..`BUG-30` in `86nih-woc60`, `BUG-31`..`BUG-33` in `43qis-fus22`, `BUG-34` deferred), zero open questions across all eight children, and all seven shared files (`src/pubrun/tracker.py`, `src/pubrun/capture/git.py`, `src/pubrun/report/crash_diag.py`, `tests/test_crash_diag.py`, `docs/manifest.md`, `docs/configuration.md`, `tests/test_config_capture_modes.py`). Fixed `PR-001`..`PR-003` in place.

### Step S5

- Checked: `## Open questions` in `37vip-xuh26` (`None.`) and across all eight children (`None.` in every child), `## Deferred / out of scope (with reason)` (`BUG-34` and `CHANGELOG.md` carry `- Carrier-Declined:`; `BUG-22` carries `- Carrier: 56wiw-saj81`), and findings `PR-001`..`PR-003` (all Low Remediation Risk and fixed in place). Zero blocking open questions or human decisions remain.

### Findings

| ID | Severity | Scope | Area | Evidence | Finding | Remediation Risk | Decision | Resolution |
|---|---|---|---|---|---|---|---|---|
| PR-001 | MEDIUM | IN-SCOPE | `r7-cross-plan.md` / `r1-references.md` Shared files & alignment | `.aw/records/plans/pending/20261130-a1130-bugs-00-37vip-xuh26-fix-verified-correctness-bugs-found-by-the-2026-11-30-bugs-a.ipd.md:123` (`## Cross-IPD validation`) vs `88pod-xeb14:7`, `86nih-woc60:7`, `61gob-gez53` | `## Cross-IPD validation` omitted `tests/test_crash_diag.py` (declared in `- Scope-Paths:` by both `88pod-xeb14` and `86nih-woc60`) from its shared-files list, described `61gob-gez53`'s `tracker.py` edit generically as "the teardown step" instead of `Run._rollback_owned_hooks` step 4, and omitted a note covering cross-Set merges (`56wiw-saj81`, Set `a1130-docs`) validated by `43qis-fus22`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Added `tests/test_crash_diag.py` to the shared-files list, updated `61gob-gez53`'s `tracker.py` anchor to `src/pubrun/tracker.py::Run._rollback_owned_hooks` step 4 calling `src/pubrun/capture/file_io.py::finalize_pending_registrations`, and noted cross-Set merges validated by `43qis-fus22` (recommendation strength: `very strong`). |
| PR-002 | MEDIUM | IN-SCOPE | `s5-questions.md` carrier semantics / `r2-executability.md` | `.aw/records/plans/pending/20261130-a1130-bugs-00-37vip-xuh26-fix-verified-correctness-bugs-found-by-the-2026-11-30-bugs-a.ipd.md:130-132` vs `.aw/system/workflows/plan-review/steps/s5-questions.md:84-86` and `56wiw-saj81:9` | The `BUG-22` deferred entry carried `- Carrier-Evidence: .aw/records/plans/pending/20261130-38haw-sed13-01-56wiw-saj81-...ipd.md` alongside `- Carrier: 56wiw-saj81`, although `56wiw-saj81` is a pending (`- Status: reviewed`) plan and `s5-questions.md` restricts `- Carrier-Evidence:` to already-executed plans or implemented specs. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Retained `- Carrier: 56wiw-saj81` and moved `56wiw-saj81`'s file path into the bullet prose instead of misusing `- Carrier-Evidence:` (recommendation strength: `very strong`). |
| PR-003 | LOW | IN-SCOPE | `p-proofread.md` / `technical-writing.md` Reqs 1, 11 / `s7-finalize.md` | `.aw/records/plans/pending/20261130-a1130-bugs-00-37vip-xuh26-fix-verified-correctness-bugs-found-by-the-2026-11-30-bugs-a.ipd.md:21,101-107,118,123-124,128,130,203` | Line 21 carried legacy `.agents/workflows/` fallback boilerplate; `I/O`, `CPU`, `PEP`, `URI`, `PID`, `CRLF`, `CLI`, `TUI`, `URL`, and `API` were unexpanded on first prose use; code citations in `## Cross-IPD validation` and `## Deferred / out of scope` used bare symbol names without `path::Symbol` anchors; and gate clause 5 did not explicitly forbid hand-rolled `git mv` to `executed/`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Cleaned line 21, expanded acronyms on first prose use, standardized symbol citations to `path::Symbol`, and added `Never hand-roll git mv to executed/.` to gate clause 5 (recommendation strength: `strong`). |

### Step S6

- Checked: Round 1 made no additions or removals of `E-*`/`V-*` items (rows 8 -> 8) and no changes to `- Scope-Paths:` or `- Item-Dependencies:`. Re-ran `aw ipd coverage --no-commit 37vip-xuh26` after edits (passed, fingerprint `900df5405905`), re-read the revised plan, and confirmed zero stale wording and zero new open questions or ambiguities. Ready to finalize (`Step S7`).

AW-REVIEW: DONE
