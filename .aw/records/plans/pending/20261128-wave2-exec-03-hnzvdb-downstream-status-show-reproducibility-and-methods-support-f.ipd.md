# IPD: Downstream status, show, reproducibility, and methods support for exec-wrapped manifests

- Date: 2026-11-28
- Kind: child
- Concern: Manifests written by `pubrun exec` carry `invocation.entrypoint_type == "exec"`, `invocation.executable`, optional `run.parent_run_id`, and suppressed `python` and `packages` sections (defined by Order 01 `ue4o74`). Without downstream updates, `src/pubrun/report/diagnostics.py::print_report` displays `<interactive or module>` and `Python : None (vunknown)`, `src/pubrun/report/methods.py::generate_report` writes `Python unknown (unknown)`, `src/pubrun/report/reproducibility.py::assess_run` emits false `python_runtime_missing` and disabled-package findings, and `src/pubrun/status.py::RunInfo` ignores `invocation.executable` and `run.parent_run_id`.
- Scope: Update `src/pubrun/status.py`, `src/pubrun/report/diagnostics.py`, `src/pubrun/report/reproducibility.py`, and `src/pubrun/report/methods.py` to recognize and render `entrypoint_type == "exec"` manifests accurately while preserving exact existing behavior for Python runs, and add comprehensive unit tests in `tests/test_exec_consumers.py`.
- Scope-Paths: src/pubrun/status.py, src/pubrun/report/diagnostics.py, src/pubrun/report/reproducibility.py, src/pubrun/report/methods.py, tests/test_exec_consumers.py
- Item-Dependencies: executed:ue4o74
- Status: to-review
- Short-Description: Update status, show, inspect/reproducibility, and methods consumers to render and assess entrypoint_type=exec manifests accurately
- Work-Kind: feature
- Priority: high
- From-Backlog: knwww5
- Set: wave2-exec
- Order: 3
- Highest E allocated: 04
- Author: Antigravity
- Id: hnzvdb

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md` (`.agents/workflows/technical-writing/technical-writing.md` in a legacy-layout install), including requirement 12 (diagrams).

## Workflow history

- 2026-11-28 to-review (aw set): Authored review-ready child plan for Set wave2-exec from backlog item knwww5
- 2026-11-28 draft (Antigravity): created.

## Goal

Ensure every existing read-side consumer (`status`, `show`, `inspect`, and `methods`) understands `entrypoint_type == "exec"` manifests, `invocation.executable`, `run.parent_run_id`, and suppressed `python`/`packages` sections without misleading Python-centric output.

### Downstream manifest consumer map

```mermaid
erDiagram
    EXEC_MANIFEST ||--|| STATUS_RUNINFO : "extracts executable basename, liveness target, parent_run_id"
    EXEC_MANIFEST ||--|| DIAGNOSTICS_SHOW : "renders Executable details and suppressed Python/Packages"
    EXEC_MANIFEST ||--|| REPRODUCIBILITY_ASSESS : "evaluates binary SHA-256 and skips Python-only gaps"
    EXEC_MANIFEST ||--|| METHODS_REPORT : "generates non-Python executable methods prose"
```

## Detailed Implementation Checklist (TODO)

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: write for a modest executor that cannot hold much in its head. Each E-item is one step (one concern, about one file, executable in one focused pass) and its V-item names each unit it covers with its own check; a plan stays at about 5 E-items and 8 work Scope-Paths, else split it into more child plans (guidance, `IPD-Z603`). Accepted execution states: blocked, failed, pending, performed; terminal gate demands 'performed'.

### Task group 1: Status and diagnostic report consumers

- [ ] E-01 Update `src/pubrun/status.py` to support `entrypoint_type == "exec"` manifests and `run.parent_run_id`:
  - In `_display_script_name`: add optional keyword parameter `executable_data: Optional[Dict[str, Any]] = None`; when `entrypoint_type == "exec"`, return `executable_data.get("basename")` if non-empty, else fall back to `Path(argv[0]).name`.
  - In `RunInfo._load_from_manifest`:
    - Read `executable_data = _section(invocation, "executable")` and pass it to `_display_script_name`.
    - When `script_data.get("basename")` is absent and `executable_data.get("basename")` is present, use `executable_data["basename"]` for `raw_script_for_liveness` so live PID liveness verification (`is_same_process`) matches the wrapped executable.
    - Store `self.parent_run_id: Optional[str]` from `run_sec.get("parent_run_id")` when it is a non-empty string, and store `self.entrypoint_type: Optional[str]` from `entrypoint_type`.
  - In `RunInfo._load_from_lock`: read optional `parent_run_id` from `.pubrun.lock` when present.
  - In detailed single-run status rendering (`format_run_detail`), display `Parent Run` when `run_info.parent_run_id` is set.
  - Preserve exact existing output for all non-`exec` runs.
  - Depends on: none
  - Expected outcome: `pubrun status` displays the wrapped executable's basename, verifies live PID liveness accurately, and shows `parent_run_id` in detailed views when set.
  - Execution state: pending

- [ ] E-02 Update `src/pubrun/report/diagnostics.py` so `pubrun show` renders `exec` runs cleanly without Python-only placeholders:
  - In `print_report`:
    - Inspect `entrypoint_type = inv.get("entrypoint_type")` and `exec_info = _as_dict(inv.get("executable"))`.
    - In Basic Information: when `entrypoint_type == "exec"`, display `Executable` (showing `exec_info.get("basename")` or `argv[0]`) instead of `Script : <interactive or module>`; display `Parent Run` when `run.get("parent_run_id")` is set; display `Label` when `run.get("run_label")` is set.
    - In Standard Information:
      - When `entrypoint_type == "exec"` and `exec_info` is present, display executable path (`real_path` or `path`), binary `format`, truncated Secure Hash Algorithm 256-bit (SHA-256) prefix (`sha256[:12]`) or `sha256_skipped`, optional `version`, and optional `container` (`runtime` + `image`).
      - When `python_status == "suppressed"`, print `Python : suppressed` (with bounded `detail`, e.g., `suppressed (non-Python exec wrapper)`) instead of `None (vunknown)`.
      - When `pkg_status == "suppressed"`, print `Packages : suppressed` (with bounded `detail` when present) instead of `0 recorded`.
    - In `section == "packages"`: when `pkg_status == "suppressed"`, emit a clear message explaining package capture was suppressed (including `detail` when present).
  - Preserve exact existing formatting for Python runs (`entrypoint_type != "exec"`).
  - Depends on: none
  - Expected outcome: `pubrun show` displays executable identity, container metadata, parent run linkage, and suppressed Python/packages clearly across `--basic`, `--standard`, `--deep`, and `packages` views.
  - Execution state: pending

### Task group 2: Reproducibility assessment and computational methods consumers

- [ ] E-03 Update `src/pubrun/report/reproducibility.py` and `src/pubrun/report/methods.py` for honest assessment and prose on `entrypoint_type == "exec"` runs:
  - In `src/pubrun/report/reproducibility.py`:
    - In `_assess_source`: when `entrypoint_type == "exec"`, extract `exec_info = _dict_field(inv_dict, "executable")` and treat `exec_info.get("sha256")` (or `exec_info.get("container", {}).get("image_sha256")`) as recorded executable identity alongside Git commit; emit an informational `executable_unhashed` finding only when neither a Git commit nor an executable/container SHA-256 was recorded.
    - In `_assess_runtime`: when `entrypoint_type == "exec"` and `py_status == "suppressed"`, do **not** emit `python_runtime_missing`; evaluate runtime provenance using `host.os_name` and `invocation.executable` (`path`, `version`, `container`), treating the category as `observed` when executable and host metadata are present.
    - In `_assess_packages`: when `entrypoint_type == "exec"` and `pkg_status == "suppressed"`, do **not** emit Python-specific package capture warnings; record the `packages` category cleanly as `not_checked` with summary noting non-Python `exec` runs do not capture Python packages.
    - Keep `pubrun.report.reproducibility` unimported on the `import pubrun` host path (verify via `tests/test_report_subpackage_integrity.py`).
  - In `src/pubrun/report/methods.py`:
    - In `generate_report` (both `markdown` and `latex` formats) and `generate_report_multi`: when `entrypoint_type == "exec"`, generate accurate prose describing the executed command/executable (`executable.basename`, optional `executable.version`, optional `executable.container` runtime + image, host Operating System (OS), hardware, Git commit, and `pubrun` version) instead of claiming `Python unknown (unknown)` or `Standard library dependencies were utilized`.
  - Preserve exact existing behavior for Python runs (`entrypoint_type != "exec"`).
  - Depends on: none
  - Expected outcome: `pubrun inspect` and `pubrun methods` assess and describe `exec` runs accurately without false Python warnings or `Python unknown` text.
  - Execution state: pending

### Task group 3: Consumer unit and regression tests

- [ ] E-04 Create `tests/test_exec_consumers.py` covering all four downstream consumers on schema-valid `entrypoint_type == "exec"` manifests:
  - Validate test fixture manifests against `schemas/manifest.schema.json` (native ELF binary, R/DuckDB runtime with `version`, container invocation with `docker` + `image`, nested run with `parent_run_id` and `run_label`, and live `.pubrun.lock` with `exec_wrapper: True`).
  - Test `src/pubrun/status.py`: `RunInfo` extracts `script == executable.basename`, `parent_run_id`, and `format_run_detail` includes parent linkage; live `status` uses executable basename for PID liveness.
  - Test `src/pubrun/report/diagnostics.py::print_report`: `--basic`, `--standard`, `--deep`, and `section="packages"` display `Executable`, path, format, SHA-256 prefix, version, container image, `Parent Run`, and `suppressed` Python/packages without `None (vunknown)` or `<interactive or module>`.
  - Test `src/pubrun/report/reproducibility.py::assess_run`: asserts zero `python_runtime_missing` findings on an `exec` run with suppressed `python`/`packages`, recognizes `executable.sha256` as adequate source/binary provenance, and emits `executable_unhashed` when unhashed and outside Git.
  - Test `src/pubrun/report/methods.py::generate_report` (`markdown` and `latex`) and `generate_report_multi`: asserts output names the executable/runtime/container and contains zero `"Python unknown"` strings.
  - Depends on: E-01, E-02, E-03
  - Expected outcome: All tests in `tests/test_exec_consumers.py` and existing consumer regression suites pass with exit `0`.
  - Execution state: pending

## Project conventions discovered (Step 0)

- `src/pubrun/status.py::_display_script_name` derives display labels from `invocation.script` and `invocation.argv`, and `RunInfo._load_from_manifest` selects `raw_script_for_liveness` for `pubrun.capture.liveness.is_same_process`.
- `src/pubrun/report/diagnostics.py::print_report` uses `_section_status(manifest, section)` and `_section_detail(manifest, section)` to check section capture states (`complete`, `partial`, `failed`, `suppressed`).
- `src/pubrun/report/reproducibility.py` evaluates `source`, `runtime`, `packages`, `invocation`, `environment`, `capture_completeness`, and `file_provenance` categories, and must stay unimported on the `import pubrun` host path (guarded by `tests/test_report_subpackage_integrity.py`).
- `src/pubrun/report/methods.py::generate_report` supports both `"markdown"` and `"latex"` output formats, with `generate_report_multi` aggregating across multiple manifests.

## Findings

| ID | Concerns | Severity | Remediation Risk | Persona | Summary |
|---|---|---|---|---|---|
| `EX-07` | ux-clarity; diagnostics | Medium | Low (`branch-on-entrypoint`) | Researcher | Existing `show` and `methods` renderers assume every manifest ran a Python script, printing `<interactive or module>` and `Python unknown (unknown)` for `exec` runs; branching on `entrypoint_type == "exec"` keeps output truthful for Rust, C++, R, DuckDB, and container workloads. |
| `EX-08` | reproducibility-accuracy | Medium | Low (`branch-on-entrypoint`) | Quality Engineer | Existing `reproducibility.py::assess_run` flags suppressed `python` and `packages` as missing Python provenance; honoring `entrypoint_type == "exec"` prevents false-positive findings while still flagging unhashed binaries outside Git. |

## Proposed changes (ordered, validatable)

1. `E-01` (`src/pubrun/status.py`): Recognize `invocation.executable` and `run.parent_run_id` in `_display_script_name`, `RunInfo`, and detailed status output.
2. `E-02` (`src/pubrun/report/diagnostics.py`): Render `Executable` identity, container metadata, `Parent Run`, and suppressed `python`/`packages` cleanly in `print_report`.
3. `E-03` (`src/pubrun/report/reproducibility.py`, `src/pubrun/report/methods.py`): Assess executable identity honestly without false Python-runtime/package findings, and render accurate Markdown/LaTeX methods prose for `exec` runs.
4. `E-04` (`tests/test_exec_consumers.py`): Add unit tests exercising all four consumers on schema-valid `exec` manifests.

## Deferred / out of scope (with reason)

- `pubrun exec` runtime wrapper implementation is owned by Order 02 (`0838pf`).
  - Carrier: 0838pf
- `pubrun exec` CLI subcommand wiring, `pubrun rerun` lock-file non-Python command reconstruction, documentation updates, and whole-Set verification are owned by Order 04 (`bfzzgp`).
  - Carrier: bfzzgp
- Interactive Textual User Interface (TUI) widgets dedicated to `exec` metadata inside `src/pubrun/tui/app.py` are out of scope for backlog item `knwww5`; existing TUI list/detail views automatically pick up `RunInfo.script` from `status.py`.
  - Carrier-Declined: Not requested by backlog item `knwww5`; `RunInfo` integration provides baseline TUI compatibility.

## Scope check

- Over-scope: none. Every modified file is a direct downstream reader of the manifest produced by `pubrun exec`.
- Under-scope: none. All four downstream read surfaces (`status`, `show`, `inspect`/reproducibility, `methods`) are updated and tested.

## Required tests / validation

1. `python3 -m pytest tests/test_exec_consumers.py tests/test_status.py tests/test_show_sections.py tests/test_reports.py tests/test_methods_multi.py tests/test_reproducibility_assessment.py tests/test_report_subpackage_integrity.py -v`
2. `python3 -m mypy src/pubrun && python3 -m mypy --platform win32 src/pubrun && python3 -m mypy --platform darwin src/pubrun`
3. `python3 scripts/sanitize_paths.py --check --all`

## Spec / documentation sync

- Downstream consumer behavior is documented together with the `pubrun exec` CLI in Order 04 (`bfzzgp`).

## Open questions

None. All consumer signatures, section status helpers, and schema fields (`invocation.executable`, `entrypoint_type="exec"`, `run.parent_run_id`) are verified in the repository and Order 01 (`ue4o74`).

## Validation and cross-check (verify before reporting done)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'. Runtime-demonstration reachability rule: for each `V-*` item demanding the software be observed acting (such as a run, a dispatch, or a transition)—as distinct from items demanding a diff, a file's content, or a test result, which are reachable by construction—name the code path that produces the observation or the sibling `E-*` that creates it, else the demand is UNDER-SCOPE.

- [ ] V-01 validates E-01
  - Required evidence: Pasted runner output of `python3 -m pytest tests/test_exec_consumers.py tests/test_status.py -k "status or runinfo or parent or liveness" -v` exiting `0`, demonstrating `src/pubrun/status.py::RunInfo` (`E-01`) extracts `executable.basename`, live liveness name, and `parent_run_id`.
  - Observed evidence:
  - Result: pending

- [ ] V-02 validates E-02
  - Required evidence: Pasted runner output of `python3 -m pytest tests/test_exec_consumers.py tests/test_show_sections.py tests/test_reports.py -v` exiting `0`, demonstrating `src/pubrun/report/diagnostics.py::print_report` (`E-02`) renders `Executable`, container details, `Parent Run`, and suppressed Python/packages without `None (vunknown)` or `<interactive or module>`.
  - Observed evidence:
  - Result: pending

- [ ] V-03 validates E-03
  - Required evidence: Pasted runner output of `python3 -m pytest tests/test_exec_consumers.py tests/test_reproducibility_assessment.py tests/test_methods_multi.py tests/test_report_subpackage_integrity.py -v` exiting `0`, demonstrating `src/pubrun/report/reproducibility.py::assess_run` and `src/pubrun/report/methods.py::generate_report` (`E-03`) handle `exec` manifests honestly and preserve host import isolation.
  - Observed evidence:
  - Result: pending

- [ ] V-04 validates E-04
  - Required evidence: Pasted runner output of Commands 1, 2, and 3 from `## Required tests / validation` confirming `tests/test_exec_consumers.py`, all consumer regression suites, three-platform `mypy`, and `scripts/sanitize_paths.py --check --all` all exit `0`.
  - Observed evidence:
  - Result: pending

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

Execution contract (applies once approved by a human):
1. **Open questions and approval:** This plan is a proposal and must not be executed until `ue4o74` is executed and explicit human approval is recorded (`aw ipd set approved hnzvdb --by-human`).
2. **Scope declaration:** `- Scope-Paths:` declares the expected files this plan creates or modifies (`src/pubrun/status.py`, `src/pubrun/report/diagnostics.py`, `src/pubrun/report/reproducibility.py`, `src/pubrun/report/methods.py`, `tests/test_exec_consumers.py`). Keep changes within this scope; justify any delta at finalization with `--scope-reason` or `--scope-ack`.
3. **Validation honesty (hard requirement):** Every `V-*` item must paste actual runner output from this workspace confirming exit `0` and the required behavior; never claim passing tests or type checks that were not actually run.
4. **Commits and push policy:** Commit only files changed for this plan using `aw commit hnzvdb -- <paths>` (never `git add -A`, bare `git add`, `git commit -a`, or raw `git commit`). Never push, tag, or publish.
5. **Lifecycle finalization:** Finalize this plan to `.aw/records/plans/executed/` only after every `E-*` item is `performed` and every `V-*` item is `pass`. When run under `aw oc run` or `aw agy run`, the runner owns `aw ipd finalize hnzvdb`; when executed manually outside a runner, run `aw ipd finalize hnzvdb`.
