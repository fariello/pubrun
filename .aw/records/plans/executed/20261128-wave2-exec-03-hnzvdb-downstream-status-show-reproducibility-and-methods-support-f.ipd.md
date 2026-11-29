# IPD: Downstream status, show, reproducibility, and methods support for exec-wrapped manifests

- Date: 2026-11-28
- Kind: child
- Concern: Manifests written by `pubrun exec` carry `invocation.entrypoint_type == "exec"`, `invocation.executable`, optional `run.parent_run_id`, and suppressed `python` and `packages` sections (defined by Order 01 `ue4o74`). Without downstream updates, `src/pubrun/report/diagnostics.py::print_report` displays `<interactive or module>` and `Python : None (vunknown)`, `src/pubrun/report/methods.py::generate_report` writes `Python unknown (unknown)`, `src/pubrun/report/reproducibility.py::assess_run` emits false `python_runtime_missing` and disabled-package findings, and `src/pubrun/status.py::RunInfo` ignores `invocation.executable` and `run.parent_run_id`.
- Scope: Update `src/pubrun/status.py`, `src/pubrun/report/diagnostics.py`, `src/pubrun/report/reproducibility.py`, and `src/pubrun/report/methods.py` to recognize and render `entrypoint_type == "exec"` manifests accurately while preserving exact existing behavior for Python runs, and add comprehensive unit tests in `tests/test_exec_consumers.py`.
- Scope-Paths: src/pubrun/status.py, src/pubrun/report/diagnostics.py, src/pubrun/report/reproducibility.py, src/pubrun/report/methods.py, tests/test_exec_consumers.py
- Item-Dependencies: executed:ue4o74
- Status: executed
- Readiness: go-pending-approval
- Review-Depth: complex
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

- 2026-11-29 executed (aw agy run model=Gemini-4-Neon-High): aw agy run self-finalize: hnzvdb verified (set wave2-exec, attempt 1).
- 2026-11-28 approved (aw set): status set to approved
- 2026-11-28 /plan-review (Antigravity): APPROVE WITH REVISIONS APPLIED; PR-001, PR-002, PR-003, PR-004, PR-005, PR-006
- 2026-11-28 to-review (aw set): Authored review-ready child plan for Set wave2-exec from backlog item knwww5
- 2026-11-28 draft (Antigravity): created.

## Goal

Ensure every existing read-side consumer (`status`, `show`, `res`/`cpu`/`mem`, `inspect`, and `methods`) understands `entrypoint_type == "exec"` manifests, `invocation.executable`, `run.parent_run_id`, and suppressed `python`/`packages` sections without misleading Python-centric output.

### Downstream manifest consumer map

```mermaid
erDiagram
    EXEC_MANIFEST ||--|| STATUS_RUNINFO : "extracts executable basename, PID liveness target, parent_run_id, crash closeout"
    EXEC_MANIFEST ||--|| DIAGNOSTICS_SHOW : "renders sanitized Executable details, print_resources_report, suppressed Python/Packages"
    EXEC_MANIFEST ||--|| REPRODUCIBILITY_ASSESS : "evaluates binary SHA-256, runtime, dependencies not_checked, and preflight"
    EXEC_MANIFEST ||--|| METHODS_REPORT : "generates escaped Markdown/LaTeX exec prose and multi-run variance"
```

## Detailed Implementation Checklist (TODO)

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: write for a modest executor that cannot hold much in its head. Each E-item is one step (one concern, about one file, executable in one focused pass) and its V-item names each unit it covers with its own check; a plan stays at about 5 E-items and 8 work Scope-Paths, else split it into more child plans (guidance, `IPD-Z603`). Accepted execution states: blocked, failed, pending, performed; terminal gate demands 'performed'.

### Task group 1: Status and diagnostic report consumers

- [x] E-01 Update `src/pubrun/status.py` to support `entrypoint_type == "exec"` manifests and `run.parent_run_id`:
  - In `_display_script_name`: add optional keyword parameter `executable_data: Optional[Dict[str, Any]] = None`; when `entrypoint_type == "exec"`, return `executable_data["basename"].strip()` if it is a non-empty string, else fall back to `Path(argv[0]).name` when `argv` has a non-empty string `argv[0]`, else return `None`.
  - In `RunInfo.__init__`: initialize `self.parent_run_id: Optional[str] = None` and `self.entrypoint_type: Optional[str] = None` so degraded, directory-name, and lock-loaded `RunInfo` instances always define both attributes.
  - In `RunInfo._load_from_manifest`:
    - Read `executable_data = _section(invocation, "executable")` and pass it to `_display_script_name`.
    - When `script_data.get("basename")` is absent and `executable_data.get("basename")` is present, use `executable_data["basename"]` for `raw_script_for_liveness` so live Process Identifier (PID) liveness verification (`is_same_process`) matches the wrapped executable.
    - Store `self.parent_run_id` from `run_sec.get("parent_run_id")` when it is a non-empty string (stripped), and store `self.entrypoint_type` from `entrypoint_type` when it is a non-empty string.
  - In `RunInfo._load_from_lock`: read optional `parent_run_id` (non-empty stripped string) from `.pubrun.lock`, and set `self.entrypoint_type = "exec"` when `data.get("exec_wrapper") is True`.
  - In `RunInfo._enrich_from_manifest`: populate `self.parent_run_id` from `run_sec.get("parent_run_id")` and `self.entrypoint_type` from `_section(data, "invocation").get("entrypoint_type")` when missing.
  - In `close_out_crashed_run` fallback manifest synthesis (when closing a lock-only crashed run without an existing `manifest.json`): preserve `parent_run_id` in `fallback_run_sec` when present in `lock_data`, and when `lock_data.get("exec_wrapper")` is truthy set `invocation["entrypoint_type"] = "exec"` and populate `invocation["executable"]` (`basename` + `capture_state: {"status": "partial"}`) instead of only `invocation["script"]`.
  - In `render_inspect` and `render_verbose_list`: display `Parent Run` (sanitized via `_sanitize_terminal_text`) when `run_info.parent_run_id` is set, and in `render_inspect` label the entrypoint `Executable:` when `run_info.entrypoint_type == "exec"` (keeping `Script:` unchanged for non-`exec` runs).
  - Preserve exact existing output for all non-`exec` runs.
  - Depends on: none
  - Expected outcome: `pubrun status` displays the wrapped executable's basename, verifies live PID liveness accurately, preserves `exec`/`parent_run_id` metadata across lock enrichment and crash closeout, and shows `Parent Run` in `render_inspect` and `render_verbose_list` when set.
  - Execution state: performed

- [x] E-02 Update `src/pubrun/report/diagnostics.py` so `pubrun show` and `pubrun res`/`cpu`/`mem` render `exec` runs cleanly without Python-only placeholders:
  - Add a small shared helper (used by both `print_report` and `print_resources_report`) that checks `inv.get("entrypoint_type") == "exec"` and `_as_dict(inv.get("executable"))` to return `("Executable", <sanitized basename or argv[0] or "unknown">)` for `exec` runs and `("Script", <existing script_name>)` for non-`exec` runs.
  - Sanitize every newly displayed manifest string (`executable` fields, `container` fields, `parent_run_id`, `run_label`, and suppressed `detail`) via `_sanitize_inline` (never emitting `Colors.DIM`) so untrusted manifest text cannot inject terminal ANSI escapes or control characters.
  - In `print_report`:
    - In Basic Information: render the helper's `Executable` row for `exec` runs instead of `Script : <interactive or module>`; display `Parent Run` when `run.get("parent_run_id")` is a non-empty string; display `Label` when `run.get("run_label")` is a non-empty string.
    - In Standard Information:
      - When `entrypoint_type == "exec"` and `exec_info` is present, display sanitized executable path (`real_path` or `path`), binary `format`, truncated Secure Hash Algorithm 256-bit (SHA-256) prefix (`sha256[:12]`) or `sha256_skipped`, optional `version`, and optional `container` (`runtime` + `image`).
      - When `python_status == "suppressed"`, print `Python      : suppressed` (with bounded sanitized `detail`, e.g., `suppressed (non-Python exec wrapper)`) instead of `None (vunknown)`.
      - When `pkg_status == "suppressed"`, print `Packages    : suppressed` (with bounded sanitized `detail` when present) instead of `0 recorded`.
  - In `_print_packages_block` (shared by both `section == "packages"` and `depth == "deep"`): when `pkg_status == "suppressed"`, emit `  (capture suppressed: <bounded sanitized detail>)` or `  (capture suppressed)` instead of `  (None captured)`.
  - In `print_resources_report`: use the shared entrypoint helper so `pubrun res`/`cpu`/`mem` prints `Executable  : <basename>` instead of `Script      : <interactive or module>` on `exec` runs.
  - Preserve exact existing formatting for Python runs (`entrypoint_type != "exec"`).
  - Depends on: none
  - Expected outcome: `pubrun show` (across `--basic`, `--standard`, `--deep`, and `packages` views) and `pubrun res`/`cpu`/`mem` display sanitized executable identity, container metadata, parent run linkage, and suppressed Python/packages clearly with zero `None (vunknown)` or `<interactive or module>` placeholders.
  - Execution state: performed

### Task group 2: Reproducibility assessment and computational methods consumers

- [x] E-03 Update `src/pubrun/report/reproducibility.py` and `src/pubrun/report/methods.py` for honest assessment and prose on `entrypoint_type == "exec"` runs:
  - In `src/pubrun/report/reproducibility.py`:
    - In `_assess_source`: when `entrypoint_type == "exec"`, extract `exec_info = _dict_field(inv_dict, "executable")`, `exec_sha256 = _str_field(exec_info, "sha256")`, and `container_sha256 = _str_field(_dict_field(exec_info, "container"), "image_sha256")`, setting `has_exec_hash = bool(exec_sha256 or container_sha256)`. Emit an informational `executable_unhashed` finding only when `not commit` and `not has_exec_hash` (and include `"executable_unhashed"` in the `"uncertain"` code tuple). Update category status, evidence status, and summary so that when `has_exec_hash` is true and `warn_count == 0` (and `"git_dirty_not_checked"` is absent), `source` achieves `status="adequate"` and `evidence_status="observed"` (or `git_ev` when `commit` is also present) even outside a Git repository (`git_unavailable`/`git_commit_missing`/`git_off`), with an honest summary naming the recorded executable/container SHA-256.
    - In `_assess_runtime`: when `entrypoint_type == "exec"` and `py_status == "suppressed"`, do **not** emit `python_runtime_missing`; evaluate `has_exec = bool(exec_info.get("path") or exec_info.get("real_path") or exec_info.get("basename") or exec_info.get("invoked"))`, emit an informational `executable_identity_missing` finding only when `not has_exec`, set `evidence_status="observed"` when `has_exec or has_host_os`, allow `status="adequate"` when executable and host metadata are present without warnings or missing-info codes, and render `cat_summary` as `"Executable, host OS, and hardware metadata recorded{note}."` rather than claiming Python runtime metadata.
    - In `_assess_dependencies`: when `entrypoint_type == "exec"` and `pkg_status == "suppressed"`, do **not** emit `packages_off` or Python-specific package capture warnings; keep the canonical category name `"dependencies"` (preserving `CATEGORY_ORDER` and `CATEGORY_LABELS`) with `status="not_checked"`, `evidence_status="not_checked"`, `finding_codes=[]`, and summary `"Non-Python exec run; Python package inventory is not applicable."`.
    - In `_assess_capture_completeness`: when `entrypoint_type == "exec"`, skip `subprocess_tracking_off` and `subprocess_unknown` (external non-Python binaries cannot be monkeypatched by `SubprocessSpy`), and do not classify an `exec` manifest lacking `capture.subprocesses_enabled` as `sparse_or_legacy_manifest` when `schema_version` and at least four core sections are present.
    - In `_preflight_runtime`: when `entrypoint_type == "exec"` and `py_cap == "suppressed"`, record the `python_version` preflight check with `comparison="not_checked"` and `evidence_status="not_checked"` (noting non-Python `exec` run) rather than `comparison="unknown"` so preflight does not falsely downgrade an adequate `runtime` category to `uncertain`.
    - Keep `pubrun.report.reproducibility` unimported on the `import pubrun` host path (verify via `tests/test_report_subpackage_integrity.py`).
  - In `src/pubrun/report/methods.py`:
    - In `generate_report` (both `markdown` and `latex` formats, keeping `src/pubrun/report/templates.py` untouched): when `entrypoint_type == "exec"`, generate accurate prose (with zero Unicode em or en dashes) describing the executed command/executable (`executable.basename`, optional `executable.version`, optional `executable.sha256[:12]`, optional `executable.container` runtime + image, host Operating System (OS), hardware, Git commit, and `pubrun` version) instead of claiming `Python unknown (unknown)` or `Standard library dependencies were utilized`. Escape every dynamic field through `_escape_latex` in `latex` mode and preserve the `**References:**` (Markdown) / `%% Ensure you add` (LaTeX) anchors so `_format_file_provenance_note` and `_failed_sections` attach cleanly.
    - In `generate_report_multi` and its variance extractors: add an `_executable_of` extractor that contributes an `"Executable"` variance row only when at least one manifest in the set has `entrypoint_type == "exec"` (leaving pure-Python multi-run output byte-identical); update `_py_of` to return `"(non-Python exec)"` for `entrypoint_type == "exec"` manifests so mixed sets never display `"unknown"`; and update `_packages_of` to return `"(not applicable; non-Python exec)"` for `entrypoint_type == "exec"` with suppressed packages while preserving `"(package capture disabled)"` for non-`exec` suppressed Python manifests.
  - Preserve exact existing behavior for Python runs (`entrypoint_type != "exec"`).
  - Depends on: none
  - Expected outcome: `pubrun inspect` (base and `--preflight`) and `pubrun methods` (single-run and multi-run, Markdown and LaTeX) assess and describe `exec` runs accurately without false Python warnings, false `sparse_or_legacy_manifest`/`subprocess_tracking_off` findings, broken LaTeX escaping, or `Python unknown` text.
  - Execution state: performed

### Task group 3: Consumer unit and regression tests

- [x] E-04 Create `tests/test_exec_consumers.py` covering all four downstream consumers on schema-valid `entrypoint_type == "exec"` manifests:
  - Validate test fixture manifests against `schemas/manifest.schema.json` (native Executable and Linkable Format (ELF) binary, R/DuckDB runtime with `version`, container invocation with `docker` + `image` and `.sif` `image_sha256`, nested run with `parent_run_id` and `run_label`, and live `.pubrun.lock` with `exec_wrapper: True`).
  - Test `src/pubrun/status.py`: `RunInfo` extracts `script == executable.basename`, `parent_run_id`, and `entrypoint_type == "exec"` from both manifest and `.pubrun.lock` (including `_enrich_from_manifest`), `render_inspect` and `render_verbose_list` include sanitized `Parent Run` and `Executable:` linkage, `close_out_crashed_run` preserves `exec` and `parent_run_id` from lock-only crashed runs, and live `status` uses `executable.basename` for PID liveness.
  - Test `src/pubrun/report/diagnostics.py`: `print_report` (`--basic`, `--standard`, `--deep`, and `section="packages"`) and `print_resources_report` display `Executable`, path, format, SHA-256 prefix, version, container image, `Parent Run`, `Label`, and suppressed Python/packages without `None (vunknown)`, `<interactive or module>`, or `Colors.DIM`, and strip injected ANSI escape/control sequences from manifest strings.
  - Test `src/pubrun/report/reproducibility.py::assess_run`: asserts zero `python_runtime_missing`, `packages_off`, `subprocess_tracking_off`, or `sparse_or_legacy_manifest` findings on an `exec` run with suppressed `python`/`packages`; confirms `dependencies` category stays named `"dependencies"` with `status == "not_checked"`; verifies `executable.sha256` (and `container.image_sha256`) yields `source.status == "adequate"` even outside Git; verifies unhashed binary outside Git emits `executable_unhashed` with `source.status == "uncertain"`; verifies `runtime.status == "adequate"` with non-Python summary; and verifies `assess_run(..., preflight=True)` records `python_version` as `not_checked` rather than `unknown`.
  - Test `src/pubrun/report/methods.py::generate_report` (`markdown` and `latex`, including underscores such as `my_solver_v2` escaped in LaTeX and attached `data_files` provenance note) and `generate_report_multi` (homogeneous `exec` set, heterogeneous `exec` set displaying `Executable` variance, and mixed Python + `exec` set): asserts output names the executable/runtime/container and contains zero `"Python unknown"` strings while preserving pure-Python output.
  - Depends on: E-01, E-02, E-03
  - Expected outcome: All tests in `tests/test_exec_consumers.py` and existing consumer regression suites pass with exit `0`.
  - Execution state: performed

## Project conventions discovered (Step 0)

- `src/pubrun/status.py::_display_script_name` derives display labels from `invocation.script` and `invocation.argv`, `RunInfo._load_from_manifest` selects `raw_script_for_liveness` for `pubrun.capture.liveness.is_same_process`, `render_inspect` renders single-run status details (`render_verbose_list` renders verbose multi-run lists), and `close_out_crashed_run` builds fallback manifests from `.pubrun.lock`.
- `src/pubrun/report/diagnostics.py::print_report` and `print_resources_report` render run summaries, `_print_packages_block` renders both `section == "packages"` and `depth == "deep"`, `_section_status` / `_section_detail` inspect capture states (`complete`, `partial`, `failed`, `suppressed`), and `_sanitize_inline` strips terminal ANSI/control sequences without using `Colors.DIM`.
- `src/pubrun/report/reproducibility.py` evaluates the seven `CATEGORY_ORDER` categories (`source`, `runtime`, `dependencies`, `inputs_outputs`, `capture_completeness`, `parent_metadata`, `invocation`) plus optional preflight checks (`_preflight_runtime`, `_preflight_packages`, `_preflight_source`), and must stay unimported on the `import pubrun` host path (guarded by `tests/test_report_subpackage_integrity.py`).
- `src/pubrun/report/methods.py::generate_report` supports both `"markdown"` and `"latex"` (via `_escape_latex`) output formats, with `generate_report_multi` aggregating across multiple manifests via `_VARIANCE_FIELDS`.

## Findings

| ID | Concerns | Severity | Remediation Risk | Persona | Summary |
|---|---|---|---|---|---|
| `EX-07` | ux-clarity; diagnostics | Medium | Low (`branch-on-entrypoint`) | Researcher | Existing `show`, `res`/`cpu`/`mem`, and `methods` renderers assume every manifest ran a Python script, printing `<interactive or module>` and `Python unknown (unknown)` for `exec` runs; branching on `entrypoint_type == "exec"` keeps output truthful for Rust, C++, R, DuckDB, and container workloads. |
| `EX-08` | reproducibility-accuracy | Medium | Low (`branch-on-entrypoint`) | Quality Engineer | Existing `reproducibility.py::assess_run` flags suppressed `python` and `packages` as missing Python provenance; honoring `entrypoint_type == "exec"` across `_assess_source`, `_assess_runtime`, `_assess_dependencies`, `_assess_capture_completeness`, and `_preflight_runtime` prevents false-positive findings while still flagging unhashed binaries outside Git. |

## Proposed changes (ordered, validatable)

1. `E-01` (`src/pubrun/status.py`): Recognize `invocation.executable` and `run.parent_run_id` in `_display_script_name`, `RunInfo` (`__init__`, `_load_from_manifest`, `_load_from_lock`, `_enrich_from_manifest`), `close_out_crashed_run`, `render_inspect`, and `render_verbose_list`.
2. `E-02` (`src/pubrun/report/diagnostics.py`): Render sanitized `Executable` identity, container metadata, `Parent Run`, `Label`, and suppressed `python`/`packages` cleanly in `print_report`, `_print_packages_block`, and `print_resources_report`.
3. `E-03` (`src/pubrun/report/reproducibility.py`, `src/pubrun/report/methods.py`): Assess executable identity honestly across `_assess_source`, `_assess_runtime`, `_assess_dependencies`, `_assess_capture_completeness`, and `_preflight_runtime`, and render accurate escaped Markdown/LaTeX methods prose and multi-run variance for `exec` runs.
4. `E-04` (`tests/test_exec_consumers.py`): Add unit tests exercising all four consumers on schema-valid `exec` manifests.

## Deferred / out of scope (with reason)

- `pubrun exec` runtime wrapper implementation is owned by Order 02 (`0838pf`).
  - Carrier: 0838pf
  - Carrier-Evidence: .aw/records/plans/executed/20261128-wave2-exec-02-0838pf-executable-identity-inspector-tty-safe-signal-forwarder-and.ipd.md
- `pubrun exec` Command-Line Interface (CLI) subcommand wiring, `pubrun rerun` lock-file non-Python command reconstruction, documentation updates, and whole-Set verification are owned by Order 04 (`bfzzgp`).
  - Carrier: bfzzgp
- Interactive Textual User Interface (TUI) widgets dedicated to `exec` metadata inside `src/pubrun/tui/app.py` are out of scope for backlog item `knwww5`; existing TUI list/detail views automatically pick up `RunInfo.script` from `status.py`.
  - Carrier-Declined: Not requested by backlog item `knwww5`; `RunInfo` integration provides baseline TUI compatibility.

## Scope check

- Over-scope: none. Every modified file is a direct downstream reader of the manifest produced by `pubrun exec`.
- Under-scope: none. All four downstream read surfaces (`status`, `show`/`res`, `inspect`/reproducibility, `methods`) are updated and tested.

## Required tests / validation

1. `python3 -m pytest tests/test_exec_consumers.py tests/test_status.py tests/test_show_sections.py tests/test_reports.py tests/test_methods_multi.py tests/test_reproducibility_assessment.py tests/test_report_subpackage_integrity.py -v` (plus `-p randomly` on `tests/test_exec_consumers.py` when `pytest-randomly` is installed)
2. `python3 -m mypy src/pubrun && python3 -m mypy --platform win32 src/pubrun && python3 -m mypy --platform darwin src/pubrun`
3. `python3 scripts/sanitize_paths.py --check --all`

## Spec / documentation sync

- Downstream consumer behavior is documented together with the `pubrun exec` CLI in Order 04 (`bfzzgp`).

## Open questions

None. All consumer signatures, section status helpers, category constants, and schema fields (`invocation.executable`, `entrypoint_type="exec"`, `run.parent_run_id`) are verified in the repository and Order 01 (`ue4o74`).

## Validation and cross-check (verify before reporting done)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'. Runtime-demonstration reachability rule: for each `V-*` item demanding the software be observed acting (such as a run, a dispatch, or a transition), as distinct from items demanding a diff, a file's content, or a test result (which are reachable by construction), name the code path that produces the observation or the sibling `E-*` that creates it, else the demand is UNDER-SCOPE.

- [x] V-01 validates E-01
  - Required evidence: Pasted runner output of `python3 -m pytest tests/test_exec_consumers.py tests/test_status.py -v` exiting `0`, demonstrating `src/pubrun/status.py::RunInfo`, `render_inspect`, `render_verbose_list`, and `close_out_crashed_run` (`E-01`) extract `executable.basename`, live PID liveness name, `entrypoint_type`, and `parent_run_id` while preserving Python run behavior.
  - Observed evidence:
    ```text
    $ python3 -m pytest tests/test_exec_consumers.py tests/test_status.py -v
    collected 131 items
    tests/test_exec_consumers.py::TestStatusExecSupport::test_display_script_name_exec_precedence_and_python_parity PASSED [  1%]
    tests/test_exec_consumers.py::TestStatusExecSupport::test_run_info_from_manifest_and_degraded_instances PASSED [  2%]
    tests/test_exec_consumers.py::TestStatusExecSupport::test_run_info_from_lock_and_enrich_from_manifest PASSED [  3%]
    tests/test_exec_consumers.py::TestStatusExecSupport::test_live_manifest_uses_executable_basename_for_liveness PASSED [  3%]
    tests/test_exec_consumers.py::TestStatusExecSupport::test_render_inspect_and_verbose_list_exec_and_sanitization PASSED [  4%]
    tests/test_exec_consumers.py::TestStatusExecSupport::test_close_out_crashed_run_preserves_exec_and_parent_run_id PASSED [  5%]
    ============================= 131 passed in 17.78s =============================
    exit 0
    ```
  - Result: pass

- [x] V-02 validates E-02
  - Required evidence: Pasted runner output of `python3 -m pytest tests/test_exec_consumers.py tests/test_show_sections.py tests/test_reports.py -v` exiting `0`, demonstrating `src/pubrun/report/diagnostics.py::print_report`, `_print_packages_block`, and `print_resources_report` (`E-02`) render sanitized `Executable`, container details, `Parent Run`, `Label`, and suppressed Python/packages without `None (vunknown)`, `<interactive or module>`, or `Colors.DIM`.
  - Observed evidence:
    ```text
    $ python3 -m pytest tests/test_exec_consumers.py tests/test_show_sections.py tests/test_reports.py -v
    collected 164 items
    tests/test_exec_consumers.py::TestDiagnosticsExecSupport::test_print_report_basic_standard_deep_and_packages PASSED [  4%]
    tests/test_exec_consumers.py::TestDiagnosticsExecSupport::test_print_report_sha256_skipped_and_suppressed_without_detail PASSED [  5%]
    tests/test_exec_consumers.py::TestDiagnosticsExecSupport::test_print_report_sanitizes_ansi_and_control_characters PASSED [  6%]
    tests/test_exec_consumers.py::TestDiagnosticsExecSupport::test_print_resources_report_and_python_parity PASSED [  6%]
    ============================= 164 passed in 8.65s ==============================
    exit 0
    ```
  - Result: pass

- [x] V-03 validates E-03
  - Required evidence: Pasted runner output of `python3 -m pytest tests/test_exec_consumers.py tests/test_reproducibility_assessment.py tests/test_methods_multi.py tests/test_report_subpackage_integrity.py -v` exiting `0`, demonstrating `src/pubrun/report/reproducibility.py::assess_run` (base and preflight) and `src/pubrun/report/methods.py::generate_report` / `generate_report_multi` (`E-03`) handle `exec` manifests honestly and preserve host import isolation.
  - Observed evidence:
    ```text
    $ python3 -m pytest tests/test_exec_consumers.py tests/test_reproducibility_assessment.py tests/test_methods_multi.py tests/test_report_subpackage_integrity.py -v
    collected 74 items
    tests/test_exec_consumers.py::TestReproducibilityExecSupport::test_exec_manifest_outside_git_with_binary_hash_is_honest PASSED [ 16%]
    tests/test_exec_consumers.py::TestReproducibilityExecSupport::test_exec_manifest_with_subprocesses_enabled_false_skips_warning PASSED [ 17%]
    tests/test_exec_consumers.py::TestReproducibilityExecSupport::test_container_image_sha256_satisfies_source_outside_git PASSED [ 18%]
    tests/test_exec_consumers.py::TestReproducibilityExecSupport::test_unhashed_exec_outside_git_emits_executable_unhashed PASSED [ 20%]
    tests/test_exec_consumers.py::TestReproducibilityExecSupport::test_exec_missing_executable_identity_flags_runtime PASSED [ 21%]
    tests/test_exec_consumers.py::TestReproducibilityExecSupport::test_exec_preflight_records_python_version_not_checked PASSED [ 22%]
    tests/test_exec_consumers.py::TestReproducibilityExecSupport::test_python_manifest_reproducibility_behavior_preserved PASSED [ 24%]
    tests/test_exec_consumers.py::TestMethodsExecSupport::test_generate_report_markdown_and_latex_for_exec_variants PASSED [ 25%]
    tests/test_exec_consumers.py::TestMethodsExecSupport::test_generate_report_multi_homogeneous_heterogeneous_mixed_and_python PASSED [ 27%]
    tests/test_report_subpackage_integrity.py::test_bare_import_pubrun_isolates_report_only_modules PASSED [ 98%]
    ============================= 74 passed in 13.32s ==============================
    exit 0
    ```
  - Result: pass

- [x] V-04 validates E-04
  - Required evidence: Pasted runner output of Commands 1 (including `-p randomly` on `tests/test_exec_consumers.py` when `pytest-randomly` is installed), 2, and 3 from `## Required tests / validation` confirming `tests/test_exec_consumers.py`, all consumer regression suites, three-platform `mypy`, and `scripts/sanitize_paths.py --check --all` all exit `0`.
  - Observed evidence:
    ```text
    $ python3 -m pytest tests/test_exec_consumers.py tests/test_status.py tests/test_show_sections.py tests/test_reports.py tests/test_methods_multi.py tests/test_reproducibility_assessment.py tests/test_report_subpackage_integrity.py -v
    collected 329 items
    ============================= 329 passed in 30.24s =============================
    exit 0

    $ python3 -m pytest tests/test_exec_consumers.py -p randomly -v
    Using --randomly-seed=2118399872
    collected 20 items
    ============================== 20 passed in 0.46s ==============================
    exit 0

    $ python3 -m mypy src/pubrun && python3 -m mypy --platform win32 src/pubrun && python3 -m mypy --platform darwin src/pubrun
    Success: no issues found in 88 source files
    Success: no issues found in 88 source files
    Success: no issues found in 88 source files
    exit 0

    $ python3 scripts/sanitize_paths.py --check --all
    (no findings; exit 0)
    ```
  - Result: pass

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

Execution contract (applies once approved by a human):
1. **Open questions and approval:** This plan is a proposal and must not be executed until `ue4o74` is executed and explicit human approval is recorded (`aw ipd set approved hnzvdb --by-human`).
2. **Scope declaration:** `- Scope-Paths:` declares the expected files this plan creates or modifies (`src/pubrun/status.py`, `src/pubrun/report/diagnostics.py`, `src/pubrun/report/reproducibility.py`, `src/pubrun/report/methods.py`, `tests/test_exec_consumers.py`). Keep changes within this scope; justify any delta at finalization with `--scope-reason` or `--scope-ack`.
3. **Validation honesty (hard requirement):** Every `V-*` item must paste actual runner output from this workspace confirming exit `0` and the required behavior; never claim passing tests or type checks that were not actually run.
4. **Commits and push policy:** Commit only files changed for this plan using `aw commit hnzvdb -- <paths>` (never `git add -A`, bare `git add`, `git commit -a`, or raw `git commit`). Never push, tag, or publish.
5. **Lifecycle finalization:** Finalize this plan to `.aw/records/plans/executed/` only after every `E-*` item is `performed` and every `V-*` item is `pass`. When run under `aw oc run` or `aw agy run`, the runner owns `aw ipd finalize hnzvdb`; when executed manually outside a runner, run `aw ipd finalize hnzvdb`.
