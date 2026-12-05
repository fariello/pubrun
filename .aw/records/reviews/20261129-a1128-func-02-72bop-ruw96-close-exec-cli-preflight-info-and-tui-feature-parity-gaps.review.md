---
subject: 72bop-ruw96
subject_type: ipd
---
<!-- aw-managed: review metadata lives in .aw/records/meta/72bop-ruw96.jsonl; use aw show 72bop-ruw96; agents read .aw/AGENT_QUICKSTART.md -->
# Review findings: plan 72bop-ruw96

## Round 1

### Proofreading

#### Changes
| Location | Old text summary | New text summary | Reason |
|---|---|---|---|
| `## Deferred / out of scope (with reason)` | Deferred rows lacked explicit `Carrier:` / `Carrier-Declined:` lines | Added `Carrier: 96dof-muv52` for doc updates and `Carrier-Declined:` for TUI `pubrun bundle` replacement | Satisfies `check.ipd-uncarried-obligation` |
| `## Approval and execution gate` | Brief gate without resolved-OQ prerequisite, scope-fence justification, never-push rule, or conditional runner/executor `aw ipd finalize` ownership | Full execution contract with resolved-OQ prerequisite, scope-fence justification (`--scope-reason`/`--scope-ack`), hard-MUST paste actual runner outputs, path-scoped `aw commit`, never-push, and conditional `aw ipd finalize` ownership | Satisfies plan-review S7 execution contract |

#### Issues
| ID | Location | Ambiguity | Information needed | Recommended answer | Recommendation strength |
|---|---|---|---|---|---|

### Step T

- Checked: `.aw/records/plans/pending/20261128-a1128-func-02-72bop-ruw96-close-exec-cli-preflight-info-and-tui-feature-parity-gaps.ipd.md` front matter, `E-01`..`E-05`, and `- Scope-Paths:`.
1. Yes — adds `"sample_hash"` to `pubrun exec --file-level` CLI choices, adds `force_console` to `pubrun --info`, and adds `entrypoint_executable` / `entrypoint_container_image` preflight check outcomes.
2. No — does not touch code guarding private data, commits, worktree isolation, merges to main, or the sandbox.
3. No — five cohesive execution items in four task groups across CLI, reproducibility, and TUI widgets.
4. Yes — `- Scope-Paths:` lists `src/pubrun/__main__.py, src/pubrun/report/reproducibility.py, src/pubrun/tui/widgets/actions.py, src/pubrun/tui/widgets/details.py, src/pubrun/tui/widgets/diff.py, tests/test_exec_consumers.py, tests/test_tui.py`.
5. No — additive CLI/preflight/TUI parity changes; no destructive file operations or migrations.

Tier: `standard`

### Step R1

- Checked: `src/pubrun/__main__.py` (`exec_parser`, `_show_info`), `src/pubrun/report/reproducibility.py` (`_preflight_source`), `src/pubrun/analysis/regression.py` (`build_regression_deltas`), `src/pubrun/tui/widgets/actions.py` (`_build_rerun_command`), `src/pubrun/tui/widgets/details.py` (`RunDetailsView`), and `src/pubrun/tui/widgets/diff.py` (`DiffView`).
- Verified: every cited symbol and parity gap (`FUNC-02`, `FUNC-03`, `FUNC-04`, `FUNC-08`) matches the repository source.

### Step R2

- Checked: `E-01`..`E-05` and `V-01`..`V-05` 1:1 bijection, dependency chain (`E-05` depends on `E-01..E-04`; plan depends on `executed:53yep-dov19`), `- Scope-Paths:`, and concrete pasted evidence requirements. Fixed missing carrier declarations on deferred items (`PR-002`) and incomplete execution contract in `## Approval and execution gate` (`PR-001`).

### Step R3

- Checked: offline, read-only, `max_hash_bytes`-bounded preflight verification in `_preflight_source`; `_escape_markup` escaping for all external strings rendered in `RunDetailsView` and `DiffView`. No security or privacy regressions introduced.

### Step R4

- Checked: right-sizing (5 focused E-items, 7 Scope-Paths), pure TUI formatting helpers testable without optional `textual`, behavioral regression tests (no code-pinning), and doc sync tracked in sibling child IPD `96dof-muv52`.

### Step S5

- Checked: `## Open questions` (none), `## Deferred / out of scope (with reason)` (both rows now carry explicit `Carrier:` / `Carrier-Declined:`), and findings `PR-001`..`PR-002` (both fixed in place, Low Remediation Risk). Zero blocking open questions remain.

### Findings

| ID | Severity | Scope | Area | Evidence | Finding | Remediation Risk | Decision | Resolution |
|---|---|---|---|---|---|---|---|---|
| PR-001 | LOW | UNDER-SCOPE | Plan Review S7 execution contract | `.aw/records/plans/pending/20261128-a1128-func-02-72bop-ruw96-close-exec-cli-preflight-info-and-tui-feature-parity-gaps.ipd.md:152` (`## Approval and execution gate`) | Execution gate omitted resolved-open-questions prerequisite, scope-fence justification (`--scope-reason`/`--scope-ack`), explicit never-push rule, and conditional runner/executor ownership of `aw ipd finalize`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Expanded `## Approval and execution gate` with the full execution contract (recommendation strength: `very strong`). |
| PR-002 | MEDIUM | UNDER-SCOPE | `check.ipd-uncarried-obligation` | `.aw/records/plans/pending/20261128-a1128-func-02-72bop-ruw96-close-exec-cli-preflight-info-and-tui-feature-parity-gaps.ipd.md:102-103` (`## Deferred / out of scope (with reason)`) | Deferred rows lacked explicit `Carrier:` / `Carrier-Declined:` declarations, which fails `aw ipd lint --phase review-finalize` with `check.ipd-uncarried-obligation`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Added `Carrier: 96dof-muv52` for doc updates and `Carrier-Declined:` for TUI `pubrun bundle` replacement (recommendation strength: `very strong`). |


## Round 2

### Proofreading

#### Changes
| Location | Old text summary | New text summary | Reason |
|---|---|---|---|
| `## Goal` / `### Parity scope diagram` | Cited non-existent `imports.IMPORT_MODES` and omitted `rerun --preflight` / `entrypoint_executable` + `entrypoint_container_image` | Replaced with real symbols (`_modes.MODES`, `entrypoint_executable`, `entrypoint_container_image`) and accurate CLI triggers | Check P Section 11.1 and `PR-003` |
| `## Detailed Implementation Checklist (TODO)` (`E-01`..`E-05`) | Informal symbol citations, wrong `_run_rerun` reference, missing `force_console` default, missing preflight finding/edge cases, missing TUI empty-token / `no-tui` / `run_info.reconciliation` / empty-diff rules, missing cross-Set overlap rule | Full `path::Symbol` citations, explicit cross-Set overlap rule, accurate contracts and test coverage for `E-01`..`E-05` | `PR-003`..`PR-008` |
| `## Findings` & `## Proposed changes (ordered, validatable)` | Informal references and `preflight_executable_changed` | Section 11.1 `path::Symbol` citations synchronized with revised `E-01`..`E-05` and canonical finding codes | Check P Section 11.1 and `_findings.md` sweep-and-reconcile rule |
| `## Required tests / validation` & `## Validation and cross-check` (`V-01`..`V-05`) | Referenced non-existent `tests/test_reproducibility.py`, omitted `mypy`, contained two em dashes (`IPD-C802`), and omitted expanded verification cases | Replaced with real test files (`tests/test_reproducibility_assessment.py`, `tests/test_reproducibility_preflight.py`, `tests/test_reproducibility_e2e.py`, `tests/test_tui_bugs.py`, `tests/test_tui_widgets.py`), added `mypy`, removed em dashes, synchronized `V-01`..`V-05` | `PR-003`, `PR-008`, and `_findings.md` sweep-and-reconcile rule |

#### Issues
| ID | Location | Ambiguity | Information needed | Recommended answer | Recommendation strength |
|---|---|---|---|---|---|

### Step T

- Checked: `.aw/records/plans/pending/20261128-a1128-func-02-72bop-ruw96-close-exec-cli-preflight-info-and-tui-feature-parity-gaps.ipd.md` front matter, `E-01`..`E-05`, `- Scope-Paths:`, and referenced contracts.
1. Yes — adds `"sample_hash"` to `pubrun exec --file-level` CLI choices, adds `force_console` to `pubrun --info` output, defines `entrypoint_executable` / `entrypoint_container_image` preflight check names and finding codes in `assess_run(..., preflight=True)` (shared with sibling plans `68wih-fot15` and `96dof-muv52`), and updates TUI rerun/details/diff behavior.
2. No — does not touch code guarding private data redaction, commits, worktree isolation, merges to main, or the sandbox.
3. Yes — spans five execution items across four task groups covering three distinct subsystems (`__main__.py`, `report/reproducibility.py`, and three TUI widget modules) plus cross-Set overlap with four pending plans (`68wih-fot15`, `85bad-mux86`, `58pox-xop41`, `48cuf-zix64`).
4. Yes — `- Scope-Paths:` lists all seven modified files (`src/pubrun/__main__.py`, `src/pubrun/report/reproducibility.py`, `src/pubrun/tui/widgets/actions.py`, `src/pubrun/tui/widgets/details.py`, `src/pubrun/tui/widgets/diff.py`, `tests/test_exec_consumers.py`, `tests/test_tui.py`).
5. Yes — inconsistent preflight finding codes break `--fail-on mismatch` / `--strict` / `68wih-fot15` interoperability; missing `force_console` defaults print `None`; unguarded `textual` imports break CI's `no-tui` job; and empty-token `exec_wrapper` locks emit malformed shell commands.

Tier: `complex`

### Step R1

- Checked: `src/pubrun/__main__.py` (`_run_rerun`, `_show_info`, `_run_exec`, `exec_parser`), `src/pubrun/_modes.py` (`MODES`), `src/pubrun/capture/file_io.py` (`FILE_IO_LEVELS`, `SAMPLE_THRESHOLD_BYTES`), `src/pubrun/exec_wrapper/identity.py` (`inspect_executable`, `_parse_container_invocation`, `build_exec_invocation`), `src/pubrun/exec_wrapper/runner.py` (`_write_exec_lock_file`), `src/pubrun/report/reproducibility.py` (`_preflight_source`, `compare_with_current_environment`), `src/pubrun/status.py` (`RunInfo`), `src/pubrun/analysis/regression.py` (`build_regression_deltas`), `src/pubrun/analysis/render.py`, `src/pubrun/tui/widgets/actions.py`, `src/pubrun/tui/widgets/details.py`, `src/pubrun/tui/widgets/diff.py`, `schemas/manifest.schema.json`, `tests/test_exec_consumers.py`, `tests/test_tui.py`, and `tests/` filenames.
- Findings: Caught non-existent `tests/test_reproducibility.py`, non-existent `imports.IMPORT_MODES`, wrong `_run_rerun` citation for lock-only `exec_wrapper`, absent `"force_console"` key on non-`full` modes in `_modes.py::MODES`, `RunInfo` reconciliation dict vs attribute structure, and unconditional `textual` imports in `actions.py` and `diff.py` -> filed `PR-003`..`PR-006` and fixed in place.

### Step R2

- Checked: `E-01`..`E-05` and `V-01`..`V-05` 1:1 bijection, internal dependency ordering (`E-01`..`E-04` -> `E-05`), `- Item-Dependencies: executed:53yep-dov19`, `- Scope-Paths:` completeness, non-tautological pasted evidence in `V-01`..`V-05` (with corrected real test paths and `mypy`), runtime-demonstration reachability (all `V-*` items map to named code paths in `E-01`..`E-04`), and full S7 execution contract in `## Approval and execution gate`.
- Verified: Fixed two `IPD-C802` em-dash advisories on line 129; `aw ipd lint --phase review-finalize --agent` will be verified after edits.

### Step R3

- Checked: Offline, read-only, `max_hash_bytes`-bounded preflight verification in `_preflight_source` (never executing wrapped binaries or running `--version` probes), ANSI/control-character sanitization and markup escaping (`_escape_markup` / `rich.text.Text`) for all untrusted strings rendered in `RunDetailsView` and `DiffView`, and `include_git_diff=False` in `DiffView.run_difference` (avoiding unexpected `git` spawns in TUI diff).

### Step R4

- Checked: Correctness (`force_console` boolean default `False`, `size_bytes`/`image_size_bytes` manifest keys, empty-token `"-"` sentinel in `_build_rerun_command`, suppressing `"No differences detected..."` when regression deltas are present, optional `regression_deltas` parameter in `render_diff_report` for caller compatibility), `no-tui` CI job safety (`try/except ImportError` guards in `actions.py` and `diff.py` matching `details.py`), anti-regression (`tests/test_exec_consumers.py::test_exec_preflight_records_python_version_not_checked` verified unaffected because `entrypoint_executable` is in category `source`, not `runtime`), behavioral testing (including `> 3 MiB` file for `sampled_3x1mib_v1`), and doc-sync handoff (`Carrier: 96dof-muv52`).

### Step R5

- Checked: Evaluated against all eight reviewer personas by reference to `.aw/system/workflows/release-review/00-run-protocol.md#Review mindset: the eight reviewer personas`:
  1. **QA / QC:** Caught non-existent `tests/test_reproducibility.py` (`PR-003`), `force_console: None` on non-`full` modes (`PR-004`), `size_bytes`/`image_size_bytes` vs `size` mismatch (`PR-005`), `"cd <cwd> && "` on empty `exec_wrapper` tokens (`PR-006`), and `"No differences detected..."` contradicting phase-only regression deltas (`PR-006`).
  2. **Testing & regression:** Caught `<= 3 MiB` single-window sampling caveat (`PR-004`), CI `no-tui` import break on bare `textual` imports in `actions.py`/`diff.py` (`PR-006`), and missing `mypy` check in `V-05` (`PR-008`).
  3. **UI / UX:** Ensured `RunDetailsView` and `DiffView` degrade cleanly on malformed sections and sanitize ANSI/control characters plus Rich/Textual markup (`PR-006`).
  4. **Architect:** Aligned preflight finding codes with `reproducibility.py` script conventions and sibling plan `68wih-fot15` (`PR-005`), and preserved `render_diff_report` backward compatibility (`PR-006`).
  5. **Software engineer:** Caught `RunInfo.reconciliation` dict lookup vs nonexistent top-level attributes (`PR-006`) and defensive `try/except` around `build_regression_deltas` (`PR-006`).
  6. **Power user:** Ensured `--fail-on mismatch` and `--strict` trigger consistently on executable/container preflight mismatches and POSIX non-executable binaries (`PR-005`).
  7. **Complete novice:** Fixed fabricated symbol names in the diagram and expanded acronyms (`PR-003`, `PR-008`).
  8. **Stakeholder:** Closed all four functionality parity gaps without scope creep or cross-Set conflicts (`PR-007`).

### Step R6

- Checked: Evaluated decomposition of `72bop-ruw96` against `steps/r6-decomposition.md` and `steps/r4-engineering.md`.
- Assessment: `72bop-ruw96` is already a bounded child plan (`Order: 2`) in the three-child Set `a1128-func` (`48fup-sot58`), with five `E-*` items and seven `Scope-Paths` (within the Set's five-item / eight-path budget). Each E-item is small and self-contained (`E-01` ~10 LOC, `E-02` ~90 LOC, `E-03` ~15 LOC, `E-04` pure formatters + render hooks, `E-05` behavioral tests). Splitting would force `no-go` and disrupt `48fup-sot58`'s `53yep-dov19 -> 72bop-ruw96 -> 96dof-muv52` sequence for no practical benefit. No split recommended.

### Step R7

- Checked: Cross-plan consistency within Set `a1128-func` (`48fup-sot58`, `53yep-dov19`, `96dof-muv52`) and across overlapping pending plans in other Sets (`68wih-fot15`, `85bad-mux86`, `58pox-xop41`, `48cuf-zix64`).
- Verified:
  - Within Set `a1128-func`: `- Item-Dependencies: executed:53yep-dov19` matches `48fup-sot58` Order 02 and `96dof-muv52` Order 03 (`executed:53yep-dov19, executed:72bop-ruw96`). Shared files with `53yep-dov19` (`src/pubrun/__main__.py`, `src/pubrun/report/reproducibility.py`) edit disjoint functions and are serialized by `executed:53yep-dov19`. Deferred doc sync correctly names `Carrier: 96dof-muv52`.
  - Across Sets: Added explicit cross-Set sibling overlap rule for `68wih-fot15`, `85bad-mux86`, `58pox-xop41`, and `48cuf-zix64` (`PR-007`) and aligned `E-02`'s check and finding names directly with reviewed sibling `68wih-fot15` (`PR-005`).

### Step S5

- Checked: `## Open questions` (none), `## Deferred / out of scope (with reason)` (both rows carry valid `Carrier: 96dof-muv52` / `Carrier-Declined:`), and all findings `PR-003`..`PR-008` (all Low Remediation Risk and fixed in place). Zero blocking or non-blocking open questions remain; three reversible design alignments are recorded in `### Decisions` below.

### Decisions

| ID | Question | Chosen | Alternatives considered | Basis | Reversible |
|---|---|---|---|---|---|
| D-1 | Which preflight finding codes should `E-02` emit for `entrypoint_executable` and `entrypoint_container_image` mismatches? | Use `preflight_executable_missing`, `preflight_executable_not_executable`, `preflight_executable_hash_mismatch`, `preflight_executable_size_mismatch`, and parallel `preflight_container_image_*` codes (and omit `entrypoint_script` on `exec` runs). | Keep the original `preflight_executable_changed` code from Round 1. | Matches existing `src/pubrun/report/reproducibility.py::_preflight_source` (`preflight_script_hash_mismatch`, `preflight_script_size_mismatch`) and reviewed sibling plan `68wih-fot15` E-02. | yes |
| D-2 | How should `src/pubrun/tui/widgets/actions.py` and `diff.py` satisfy the `no-tui` importability convention? | Wrap optional `textual`/`rich` imports in `try/except ImportError` with fallback stubs (matching `src/pubrun/tui/widgets/details.py:10-26`). | Leave unconditional top-level `textual` imports and force all helper tests to `pytest.importorskip("textual")`. | `src/pubrun/tui/widgets/details.py:10-26`, `.github/workflows/ci.yml` `no-tui` job, and `72bop-ruw96` `Project conventions`. | yes |
| D-3 | What should `_build_rerun_command` return when `exec_wrapper` is truthy and no command tokens exist? | Return `"-"` (matching `ActionsPanel.display_run:337-340`). | Return `"cd <cwd> && "` or an empty string `""`. | `src/pubrun/tui/widgets/actions.py::ActionsPanel.display_run:331-340` treats `"-"` as the no-command sentinel so `self.rerun_command` becomes `None`. | yes |

### Findings

| ID | Severity | Scope | Area | Evidence | Finding | Remediation Risk | Decision | Resolution |
|---|---|---|---|---|---|---|---|---|
| PR-003 | BLOCKER | IN-SCOPE | R1 References & R2 Executability | `.aw/records/plans/pending/20261128-a1128-func-02-72bop-ruw96-close-exec-cli-preflight-info-and-tui-feature-parity-gaps.ipd.md:35,64,117,148`, `src/pubrun/__main__.py::_run_rerun:627-680`, `src/pubrun/exec_wrapper/identity.py::build_exec_invocation:751-768`, `src/pubrun/_modes.py::MODES:19-66` | `## Required tests / validation` and `V-05` named a non-existent file `tests/test_reproducibility.py` (making `V-05` fail unconditionally); diagram cited non-existent `imports.IMPORT_MODES`; and `E-03` cited `_run_rerun` instead of `build_exec_invocation` for non-Python rerun formatting. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Replaced `tests/test_reproducibility.py` with `tests/test_reproducibility_assessment.py`, `tests/test_reproducibility_preflight.py`, and `tests/test_reproducibility_e2e.py` (plus `tests/test_tui_bugs.py`, `tests/test_tui_widgets.py`), fixed diagram to `_modes.MODES`, and cited `src/pubrun/exec_wrapper/identity.py::build_exec_invocation` in `E-03` (recommendation strength: `very strong`). |
| PR-004 | HIGH | IN-SCOPE | R4 Correctness & R2 Executability | `src/pubrun/_modes.py::MODES:19-66`, `src/pubrun/__main__.py::_show_info:4528-4548`, `src/pubrun/capture/file_io.py::SAMPLE_THRESHOLD_BYTES:68-70` | `MODES` defines `"force_console"` only on `"full"` and `_show_info`'s fallback dict omits it, so `behavior.get("force_console")` would print `None` for every non-`full` mode; also, files `<= 3 MiB` do not exercise multi-window `sampled_3x1mib_v1` sampling. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Specified `"force_console": False` in `_show_info`'s fallback dict, `bool(behavior.get("force_console", False))` output (`False` default, `True` under `PUBRUN_IMPORT_MODE=full`), and a `> 3 MiB` regular file in `E-01`/`E-05`/`V-01` (recommendation strength: `very strong`). |
| PR-005 | HIGH | IN-SCOPE | R2 Executability, R4/D Anti-Regression & R7 Cross-Plan | `src/pubrun/report/reproducibility.py::_preflight_source:3712-3959`, `src/pubrun/exec_wrapper/identity.py::_parse_container_invocation:427-465`, `src/pubrun/exec_wrapper/identity.py::inspect_executable:572-640`, `.aw/records/plans/pending/20261128-a1128-usecase-02-68wih-fot15-add-exec-preflight-sample-hash-and-pbs-lsf-sge-scheduler-cap.ipd.md:79-87` | `E-02` used non-canonical finding code `preflight_executable_changed` (conflicting with script conventions and reviewed sibling `68wih-fot15`), omitted the real manifest size keys (`size_bytes`/`image_size_bytes`), and left missing identity, POSIX `os.X_OK`, `max_hash_bytes`, `OSError`, remote `image_path: None`, and `entrypoint_script` omission unspecified. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Aligned `E-02`, `Proposed changes #2`, `E-05`, and `V-02` to canonical finding codes (`preflight_executable_missing`, `preflight_executable_not_executable`, `preflight_executable_hash_mismatch`, `preflight_executable_size_mismatch`, and `preflight_container_image_*`), exact `size_bytes`/`image_size_bytes` keys, and all edge cases (recommendation strength: `very strong`). |
| PR-006 | HIGH | IN-SCOPE | R2 Executability & R4 Correctness | `src/pubrun/tui/widgets/actions.py:17-22,63-99,337-340`, `src/pubrun/tui/widgets/details.py:10-26,309-470`, `src/pubrun/tui/widgets/diff.py:10-13,93-240`, `src/pubrun/status.py::RunInfo:498-502` | Five TUI hazards: empty `exec_wrapper` tokens emit broken `"cd <cwd> && "`; `actions.py` and `diff.py` have unguarded top-level `textual` imports breaking `no-tui` pure-helper tests; `RunInfo` stores `confidence`/`detail` in `run_info.reconciliation` dict rather than direct attributes; `DiffView.render_diff_report` prints `"No differences detected..."` even when regression deltas exist; and untrusted strings need ANSI/control-char sanitization plus `include_git_diff=False` in `build_regression_deltas`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Updated `E-03`, `E-04`, `Proposed changes #3-#4`, `E-05`, `V-03`, and `V-04` to return `"-"` on empty `exec_wrapper` tokens, guard optional `textual`/`rich` imports with `try/except ImportError`, read `run_info.reconciliation` dict safely, pass optional `regression_deltas` and suppress `"No differences detected..."` when regression deltas exist, pass `include_git_diff=False` inside `try/except`, and sanitize control/ANSI/markup (recommendation strength: `very strong`). |
| PR-007 | MEDIUM | UNDER-SCOPE | R7 Cross-Plan Consistency | Pending plans `68wih-fot15`, `85bad-mux86`, `58pox-xop41`, and `48cuf-zix64` overlapping `72bop-ruw96` files and behaviors | Plan lacked a cross-Set sibling overlap rule, risking duplicate code or renamed shipped check/finding codes if any overlapping pending plan lands first. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Added an explicit Cross-Set sibling overlap rule above Task group 1 naming `68wih-fot15`, `85bad-mux86`, `58pox-xop41`, and `48cuf-zix64` (recommendation strength: `very strong`). |
| PR-008 | LOW | IN-SCOPE | Check P Technical Writing Standard & `IPD-C802` | `.aw/records/plans/pending/20261128-a1128-func-02-72bop-ruw96-close-exec-cli-preflight-info-and-tui-feature-parity-gaps.ipd.md:90-101,129` | Line 129 contained two em dashes (`IPD-C802`), `## Findings` and `## Proposed changes` used informal citations instead of Section 11.1 `path::Symbol`, and `V-05` omitted `mypy` verification. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Removed em dashes from line 129, converted citations to `path::Symbol`, and added `mypy` to `E-05`, `## Required tests / validation`, and `V-05` (recommendation strength: `strong`). |
