# IPD: Fix example expected outputs and benchmark intake docstring

- Date: 2026-11-30
- Kind: child
- Concern: The minimal research workflow example shows a methods paragraph and a manifest excerpt that a real run of `analysis.py` does not produce: the methods sample says "Standard library dependencies were utilized." and gives an outdated reference line, and the excerpt shows a redacted Git remote, two host fields fewer than a real run, and relative capture paths. `examples/07_file_capture.py` says inputs are recorded with a hash, which the default configuration does not compute, and the `benchmarks/pull_submissions.py` module docstring names the stored file `<sha256>.json` when the code writes `<sha256>.redacted.json`.
- Scope: `examples/minimal-research-workflow/expected_methods.md`, `examples/minimal-research-workflow/manifest_excerpt.json`, the module docstring of `examples/07_file_capture.py`, and the module docstring of `benchmarks/pull_submissions.py`.
- Scope-Paths: examples/minimal-research-workflow/expected_methods.md, examples/minimal-research-workflow/manifest_excerpt.json, examples/07_file_capture.py, benchmarks/pull_submissions.py
- Item-Dependencies: none
- Status: executed
- Readiness: go-pending-approval
- Review-Depth: standard
- Work-Kind: chore
- Priority: medium
- Set: a1130-docs
- Order: 8
- Highest E allocated: 04
- Author: OpenCode Claude Opus 5.5
- Id: ykopkz

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md`, including requirement 12 (diagrams).

## Workflow history

- 2026-12-01 executed (aw agy run model=Gemini-4-Neon-High): aw agy run self-finalize: ykopkz verified (set a1130-docs, attempt 1).
- 2026-12-01 approved (aw set): status set to approved
- 2026-12-01 /plan-review (Antigravity / Gemini 4 Neon (High)): APPROVE WITH REVISIONS APPLIED; PR-001..PR-002
- 2026-12-01 to-review (aw set): Authored from /assess documentation
- 2026-11-30 /assess documentation (OpenCode Claude Opus 5.5): assessed; proposed 4 documentation fixes for 4 verified findings in the examples and benchmark intake tool.
- 2026-11-30 draft (OpenCode Claude Opus 5.5): created.

## Goal

Make the example's representative outputs match what a reader gets when they run it, so a researcher comparing their output with the sample does not suspect a broken install, and make the intake tool's docstring name the files it writes.

## Detailed Implementation Checklist (TODO)

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: write for a modest executor that cannot hold much in its head. Each E-item is one step (one concern, about one file, executable in one focused pass) and its V-item names each unit it covers with its own check; a plan stays at about 5 E-items and 8 work Scope-Paths, else split it into more child plans (guidance, `IPD-Z603`). Accepted execution states: blocked, failed, pending, performed; terminal gate demands 'performed'.

Background, verified at assessment and review time: running `python3 analysis.py --seed 42 --n 1000` in a copy of `examples/minimal-research-workflow/` and then `pubrun methods runs/* --format markdown` printed `"Recorded third-party dependencies include pubrun (v1.4.0), setuptools (v80.10.2)."` and the reference line `"[1] Fariello, G. (2026). pubrun: Low-friction execution provenance for Python research [Computer software]. https://github.com/fariello/pubrun. https://doi.org/10.5281/zenodo.20801582"`. The manifest's `git.remote_url` was `{"representation": "plain", "value": ...}`, `host` held `hostname`, `os_name`, `os_release`, and `os_version`, and `capture.output_base_dir` and `capture.run_dir` were absolute paths.

Invariant for every E-item in this plan: add no em dash (U+2014) or en dash (U+2013) to any added or edited line; `AGENTS.md` forbids them in user-facing prose. Do not change any heading line in `examples/minimal-research-workflow/expected_methods.md`.

### Task group 1: Minimal research workflow example

- [x] E-01 Fix `examples/minimal-research-workflow/expected_methods.md`:
  - **In the fenced `markdown` sample**: replace `"Standard library dependencies were utilized."` with `"Recorded third-party dependencies include <package> (v<version>), ..."` (`src/pubrun/report/methods.py::generate_report`, the `Recorded third-party dependencies include` branch taken when packages are recorded but none is highlighted). Replace the `[1]` line with the exact line `src/pubrun/report/templates.py::MARKDOWN_TEMPLATE` produces (copied from the Background above: `[1] Fariello, G. (2026). pubrun: Low-friction execution provenance for Python research [Computer software]. https://github.com/fariello/pubrun. https://doi.org/10.5281/zenodo.20801582`).
  - **`Notes on template variations:` first bullet**: replace the claim that `analysis.py` prints the standard-library sentence with: `pubrun` records the installed distributions it can see (at least `pubrun` itself), so the paragraph lists them; it prints `Standard library dependencies were utilized.` only when no third-party package is recorded, and highlighted libraries such as `numpy` or `pandas` are listed as `"Key dependencies tracked include ..."` instead.
  - Depends on: none
  - Expected outcome: The sample and its notes match the `src/pubrun/report/methods.py::generate_report` branch a real run takes and the `src/pubrun/report/templates.py::MARKDOWN_TEMPLATE` reference line.
  - Execution state: performed

- [x] E-02 Fix `examples/minimal-research-workflow/manifest_excerpt.json`:
  - Change `git.remote_url` to `{"representation": "plain", "value": "REDACTED"}`; the default `[redaction]` settings record a credential-free remote as plain (`src/pubrun/capture/git.py::get_git`).
  - Add `"os_release": "REDACTED"` and `"os_version": "REDACTED"` to `host` (`src/pubrun/capture/host.py::get_host`).
  - Change `capture.output_base_dir` to `"/REDACTED/examples/minimal-research-workflow/runs"` and `capture.run_dir` to `"/REDACTED/examples/minimal-research-workflow/runs/pubrun-analysis-REDACTED"`, matching the absolute paths a default script run records (`src/pubrun/tracker.py::Run.__init__`) and the `/REDACTED/...` form the file already uses for `invocation` paths.
  - Keep the file valid JSON with two-space indentation, and change no `timing` value: `README.md#What timing metrics measure` and `examples/minimal-research-workflow/README.md` describe those numbers as synthetic but internally consistent.
  - Depends on: E-01
  - Expected outcome: Every field shown in `examples/minimal-research-workflow/manifest_excerpt.json` has the shape a real run records, with valid JSON and unchanged `timing` values.
  - Execution state: performed

### Task group 2: Docstrings

- [x] E-03 Fix the module docstring of `examples/07_file_capture.py`:
  - Replace `"with metadata (path, size, hash)"` with `"with metadata (path, size, and timestamps; an MD5 hash only when \`[capture.inputs].compute_md5 = true\`)"` (`src/pubrun/resources/default.toml` `"compute_md5 = false"`; `src/pubrun/capture/invocation.py::get_invocation` computes an MD5 digest only when `compute_md5` is `true`, within `max_md5_bytes`). Change only docstring text inside lines 1-6 (before `import os`).
  - Depends on: E-02
  - Expected outcome: The docstring matches what the default configuration records, with zero code changes.
  - Execution state: performed

- [x] E-04 Fix the module docstring of `benchmarks/pull_submissions.py`:
  - In step 4, replace `"benchmarks/data/accepted/<sha256>.json"` with `"benchmarks/data/accepted/<sha256>.redacted.json"` (`benchmarks/pull_submissions.py::store_accepted` writes `f"{sha}.redacted.json"`; `benchmarks/data/README.md` already uses the `.redacted.json` name). Change only docstring text inside lines 1-27 (before `from __future__ import annotations`).
  - Depends on: E-03
  - Expected outcome: The docstring names the `.redacted.json` file `benchmarks/pull_submissions.py::store_accepted` writes, with zero code changes.
  - Execution state: performed

## Project conventions discovered (Step 0)

- `AGENTS.md` forbids em and en dashes (U+2014, U+2013) in user-facing prose. `benchmarks/pull_submissions.py` is maintainer-facing; the rule is still applied to keep one standard.
- `examples/minimal-research-workflow/README.md` states `expected_methods.md` is representative, not a byte-for-byte fixture, and that `manifest_excerpt.json` is redacted and shortened; keep placeholders and omitted sections.
- `tests/test_example_minimal_research_workflow.py` runs `analysis.py` and does not read `expected_methods.md` or `manifest_excerpt.json`. `tests/test_examples_smoke.py` runs `examples/[0-9]*.py`, including `07_file_capture.py`. `tests/test_benchmark_intake_bugs.py` loads `benchmarks/pull_submissions.py` as a module.
- Cite code and documentation using canonical forms: `path::Symbol` (for example `src/pubrun/report/methods.py::generate_report`), `path#Heading text`, or `` `path` "quoted text" `` (spec Section 11.1; a line number may follow as a hint, never alone).

## Findings

| ID | Severity | Remediation Risk | Persona | Evidence | Finding |
|---|---|---|---|---|---|
| EX-01 | Medium | Low | Researcher | `examples/minimal-research-workflow/expected_methods.md` vs `src/pubrun/report/methods.py::generate_report`, `src/pubrun/report/templates.py::MARKDOWN_TEMPLATE` | The sample's dependency sentence and `[1]` reference line differ from real output, and a note explains the wrong sentence. |
| EX-02 | Low | Low | Researcher | `examples/minimal-research-workflow/manifest_excerpt.json` vs `src/pubrun/capture/git.py::get_git`, `src/pubrun/capture/host.py::get_host`, `src/pubrun/tracker.py::Run.__init__` | `remote_url` shape, two `host` fields, and `capture` paths differ from a real run. |
| EX-03 | Low | Low | Researcher | `examples/07_file_capture.py` docstring vs `src/pubrun/resources/default.toml` `"compute_md5 = false"`, `src/pubrun/capture/invocation.py::get_invocation` | Says a hash is recorded; it is not by default. |
| BEN-01 | Low | Low | Maintainer | `benchmarks/pull_submissions.py` docstring vs `benchmarks/pull_submissions.py::store_accepted` | Names `<sha256>.json`; the code writes `<sha256>.redacted.json`. |

## Proposed changes (ordered, validatable)

1. Fix the methods sample and its note in `examples/minimal-research-workflow/expected_methods.md` (E-01; Remediation Risk: Low).
2. Fix the manifest excerpt shapes in `examples/minimal-research-workflow/manifest_excerpt.json` (E-02; Remediation Risk: Low).
3. Fix the `examples/07_file_capture.py` module docstring (E-03; Remediation Risk: Low).
4. Fix the `benchmarks/pull_submissions.py` module docstring (E-04; Remediation Risk: Low).

## Deferred / out of scope (with reason)

- Excluding `pubrun` and build tools such as `setuptools` from the methods dependency sentence, so a stdlib-only script again prints the stdlib sentence: Remediation Risk Medium on Functionality, because it changes generated publication text. Recorded in orchestrator `236ru9`.
  - Carrier-Declined: Methods-generation behavior change outside this documentation-only Set.

## Scope check

- Over-scope: none. The two `.py` files change in their module docstrings only.
- Under-scope: none. `examples/minimal-research-workflow/README.md` needs no change: it already calls both files representative and redacted.
- No other plan in Set `a1130-docs` declares these paths.
- Diagram (technical-writing requirement 12): not added. The edits are text, JSON value, and docstring changes with no entity relationships, branches, loops, or lifecycle to depict.

## Required tests / validation

- Diff inspection of all four files.
- Methods probe (code paths `examples/minimal-research-workflow/analysis.py`, `src/pubrun/report/methods.py::generate_report`, `src/pubrun/report/templates.py::MARKDOWN_TEMPLATE`). Paste the dependency and `[1]` lines it prints and compare them with the edited sample:

  ```sh
  REPO="$PWD"; D="$(mktemp -d)"; cp examples/minimal-research-workflow/analysis.py "$D/"
  (cd "$D" && PUBRUN_NO_CONFIG_WALK=1 PYTHONPATH="$REPO/src" python3 analysis.py --seed 42 --n 1000 >/dev/null 2>&1 && PUBRUN_NO_CONFIG_WALK=1 PYTHONPATH="$REPO/src" python3 -m pubrun methods runs/* --format markdown) | grep -E 'dependencies|^\[1\]'
  rm -rf "$D"
  ```

- JSON check: `python3 -m json.tool examples/minimal-research-workflow/manifest_excerpt.json >/dev/null; echo "exit=$?"` reports `exit=0`.
- Heading check on `expected_methods.md`: `git diff -U0 -- examples/minimal-research-workflow/expected_methods.md | grep -E '^[-+]#{1,6} '; echo "exit=$?"` prints nothing and reports `exit=1`.
- Docstring-only check: `git diff -U0 -- examples/07_file_capture.py benchmarks/pull_submissions.py` shows changed lines only inside the module docstrings (lines 1-6 of `examples/07_file_capture.py`, lines 1-27 of `benchmarks/pull_submissions.py`).
- Dash check across all four edited files. The command must print nothing and report `exit=1`:

  ```sh
  git diff -U0 -- examples/minimal-research-workflow/expected_methods.md examples/minimal-research-workflow/manifest_excerpt.json examples/07_file_capture.py benchmarks/pull_submissions.py | grep '^+' | grep -v '^+++' | grep -nP '[\x{2013}\x{2014}]'; echo "exit=$?"
  ```

- Focused test suites: `python3 -m pytest tests/test_example_minimal_research_workflow.py tests/test_examples_smoke.py tests/test_benchmark_intake_bugs.py -q` passes (pinning minimal research workflow execution and local `outputs/` placement, `07_file_capture.py` `invocation.inputs` capture, and `benchmarks/pull_submissions.py` validation/isolation; re-derive at execution time).
- Example verifier: `python3 examples/verify_all.py; echo "exit=$?"` exits 0.
- Path-leak check: `python3 scripts/sanitize_paths.py --check --all; echo "exit=$?"` reports `exit=0` (and `python3 scripts/sanitize_paths.py --check examples/minimal-research-workflow/expected_methods.md examples/minimal-research-workflow/manifest_excerpt.json examples/07_file_capture.py benchmarks/pull_submissions.py; echo "exit=$?"` reports `exit=0`).

## Spec / documentation sync

- Pure documentation synchronization with shipped code; no runtime behavior changes.

## Open questions

None.

## Validation and cross-check (verify before reporting done)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'. Runtime-demonstration reachability rule: for each `V-*` item demanding the software be observed acting (such as a run, a dispatch, or a transition), as distinct from items demanding a diff, a file's content, or a test result, which are reachable by construction, name the code path that produces the observation or the sibling `E-*` that creates it, else the demand is UNDER-SCOPE.

- [x] V-01 validates E-01
  - Required evidence: Pasted `git diff -- examples/minimal-research-workflow/expected_methods.md`, pasted heading check `exit=1`, and pasted methods-probe output (code paths `examples/minimal-research-workflow/analysis.py`, `src/pubrun/report/methods.py::generate_report`, and `src/pubrun/report/templates.py::MARKDOWN_TEMPLATE`) whose dependency sentence form and `[1]` line match the edited sample.
  - Observed evidence:
    `git diff -- examples/minimal-research-workflow/expected_methods.md`:
    ~~~diff
    diff --git a/examples/minimal-research-workflow/expected_methods.md b/examples/minimal-research-workflow/expected_methods.md
    index 1e5d1b2..dfbb23f 100644
    --- a/examples/minimal-research-workflow/expected_methods.md
    +++ b/examples/minimal-research-workflow/expected_methods.md
    @@ -7,17 +7,17 @@ The exact text generated by `pubrun methods --format markdown` depends on the lo

     Computational experiments were executed on a machine running <OS> equipped with an <CPU model> and <RAM> GB of RAM. The execution environment relied on Python <version> (Cpython).

    -Standard library dependencies were utilized.
    +Recorded third-party dependencies include <package> (v<version>), ...

     To facilitate computational reproducibility, the exact state of the source code was archived at Git commit `<8-char-sha>` (origin: <remote-url>). Environment and execution provenance were captured with pubrun v<version> [1].

     **References:**
    -[1] Fariello, G. (2026). pubrun: Low-friction execution provenance for Python research [Computer software]. https://doi.org/10.5281/zenodo.20801582 (https://github.com/fariello/pubrun)
    +[1] Fariello, G. (2026). pubrun: Low-friction execution provenance for Python research [Computer software]. https://github.com/fariello/pubrun. https://doi.org/10.5281/zenodo.20801582
     ```

     Notes on template variations:

    -- `analysis.py` uses only the Python standard library, so the sample prints `Standard library dependencies were utilized.` When a tracked script imports highlighted libraries such as `numpy` or `pandas`, `pubrun methods` lists their names and versions in that paragraph instead.
    +- `pubrun` records the installed distributions it can see (at least `pubrun` itself), so the paragraph lists them; it prints `Standard library dependencies were utilized.` only when no third-party package is recorded, and highlighted libraries such as `numpy` or `pandas` are listed as `"Key dependencies tracked include ..."` instead.
     - `(origin: <remote-url>)` appears only when a Git remote URL is available and not redacted, and `pubrun v<version>` may include `(commit <8-char-sha>)` when `pubrun` records its own library commit.

     To generate current methods text from the latest local run:
    ~~~
    Heading check (`git diff -U0 -- examples/minimal-research-workflow/expected_methods.md | grep -E '^[-+]#{1,6} '; echo "exit=$?"`):
    ```text
    exit=1
    ```
    Methods probe (`examples/minimal-research-workflow/analysis.py`, `src/pubrun/report/methods.py::generate_report`, `src/pubrun/report/templates.py::MARKDOWN_TEMPLATE`):
    ```text
    --- Generated Computational Methods Section ---
    -----------------------------------------------

    Recorded third-party dependencies include pubrun (v1.4.0), setuptools (v80.10.2).
    [1] Fariello, G. (2026). pubrun: Low-friction execution provenance for Python research [Computer software]. https://github.com/fariello/pubrun. https://doi.org/10.5281/zenodo.20801582
    ```
    Markdown link check on `examples/minimal-research-workflow/expected_methods.md`: `links=0 broken=0`.
  - Result: pass

- [x] V-02 validates E-02
  - Required evidence: Pasted `git diff -- examples/minimal-research-workflow/manifest_excerpt.json` showing the `remote_url`, `host`, and `capture` changes with no `timing` line changed, and pasted JSON check `exit=0`.
  - Observed evidence:
    `git diff -- examples/minimal-research-workflow/manifest_excerpt.json`:
    ```diff
    diff --git a/examples/minimal-research-workflow/manifest_excerpt.json b/examples/minimal-research-workflow/manifest_excerpt.json
    index 517178b..2f2e12e 100644
    --- a/examples/minimal-research-workflow/manifest_excerpt.json
    +++ b/examples/minimal-research-workflow/manifest_excerpt.json
    @@ -55,11 +55,14 @@
         "branch": "main",
         "dirty": false,
         "remote_url": {
    -      "representation": "redacted"
    +      "representation": "plain",
    +      "value": "REDACTED"
         }
       },
       "host": {
         "os_name": "REDACTED",
    +    "os_version": "REDACTED",
    +    "os_release": "REDACTED",
         "hostname": "REDACTED"
       },
       "signals": {
    @@ -71,7 +74,7 @@
         "outcome": "completed"
       },
       "capture": {
    -    "output_base_dir": "./runs",
    -    "run_dir": "./runs/pubrun-analysis-REDACTED"
    +    "output_base_dir": "/REDACTED/examples/minimal-research-workflow/runs",
    +    "run_dir": "/REDACTED/examples/minimal-research-workflow/runs/pubrun-analysis-REDACTED"
       }
     }
    ```
    JSON check (`python3 -m json.tool examples/minimal-research-workflow/manifest_excerpt.json >/dev/null; echo "exit=$?"`):
    ```text
    exit=0
    ```
  - Result: pass

- [x] V-03 validates E-03
  - Required evidence: Pasted `git diff -U0 -- examples/07_file_capture.py` showing only docstring lines (lines 1-6, before `import os`) changed, and pasted `pytest` output confirming `07_file_capture.py` executes and captures `invocation.inputs` (re-derived at execution time).
  - Observed evidence:
    `git diff -U0 -- examples/07_file_capture.py`:
    ```diff
    diff --git a/examples/07_file_capture.py b/examples/07_file_capture.py
    index 4479205..ec71b3a 100755
    --- a/examples/07_file_capture.py
    +++ b/examples/07_file_capture.py
    @@ -5 +5 @@ Verifies that pubrun detects file arguments in sys.argv and records them
    -with metadata (path, size, hash) in the manifest's invocation.inputs list.
    +with metadata (path, size, and timestamps; an MD5 hash only when `[capture.inputs].compute_md5 = true`) in the manifest's invocation.inputs list.
    ```
    Focused `pytest` run (`python3 -m pytest tests/test_examples_smoke.py -k 07_file_capture -v --no-header`; `examples/07_file_capture.py` asserts `dummy_input_dataset.csv` is present in `manifest["invocation"]["inputs"]`):
    ```text
    ============================= test session starts ==============================
    collecting ... collected 16 items / 15 deselected / 1 selected

    tests/test_examples_smoke.py::test_example_runs_and_creates_manifest[07_file_capture.py] PASSED [100%]

    ======================= 1 passed, 15 deselected in 0.32s =======================
    ```
  - Result: pass

- [x] V-04 validates E-04
  - Required evidence: Pasted `git diff -U0 -- benchmarks/pull_submissions.py` showing only docstring lines (lines 1-27, before `from __future__ import annotations`) changed. Pasted `pytest` output confirming minimal research workflow, example smoke, and benchmark intake suites pass (re-derived at execution time), `python3 examples/verify_all.py; echo "exit=$?"` showing `exit=0`, dash check `exit=1`, and `python3 scripts/sanitize_paths.py --check --all; echo "exit=$?"` showing `exit=0`.
  - Observed evidence:
    `git diff -U0 -- benchmarks/pull_submissions.py`:
    ```diff
    diff --git a/benchmarks/pull_submissions.py b/benchmarks/pull_submissions.py
    index d5fd87e..2614acd 100644
    --- a/benchmarks/pull_submissions.py
    +++ b/benchmarks/pull_submissions.py
    @@ -15 +15 @@ authenticated as the maintainer via `gh`. It:
    -     benchmarks/data/accepted/<sha256>.json with a <sha256>.meta.json sidecar (dedupe by hash;
    +     benchmarks/data/accepted/<sha256>.redacted.json with a <sha256>.meta.json sidecar (dedupe by hash;
    ```
    Focused test suites (`python3 -m pytest tests/test_example_minimal_research_workflow.py tests/test_examples_smoke.py tests/test_benchmark_intake_bugs.py -q`):
    ```text
    ........................................................................ [ 75%]
    ........................                                                 [100%]
    96 passed in 7.66s
    ```
    Example verifier (`python3 examples/verify_all.py; echo "exit=$?"`):
    ```text
    Starting pubrun examples verification...
    ============================================================
    Executing 00_auto_start.py...
    Testing 00_auto_start...
    [PASS] PASS: 00_auto_start.py
    ------------------------------------------------------------
    Executing 01_minimal_start_stop.py...
    Testing 01_minimal_start_stop...
    [PASS] PASS: 01_minimal_start_stop.py
    ------------------------------------------------------------
    Executing 02_context_manager.py...
    Testing 02_context_manager...
    [PASS] PASS: 02_context_manager.py
    ------------------------------------------------------------
    Executing 03_audit_decorator.py...
    Testing 03_audit_decorator...
    [PASS] PASS: 03_audit_decorator.py
    ------------------------------------------------------------
    Executing 04_annotate_events.py...
    Testing 04_annotate_events...
    [PASS] PASS: 04_annotate_events.py
    ------------------------------------------------------------
    Executing 05_execution_phases.py...
    Testing 05_execution_phases...
    [PASS] PASS: 05_execution_phases.py
    ------------------------------------------------------------
    Executing 06_subprocess_spy.py...
    Testing 06_subprocess_spy...
    [PASS] PASS: 06_subprocess_spy.py
    ------------------------------------------------------------
    Executing 07_file_capture.py...
    Testing 07_file_capture...
    [PASS] PASS: 07_file_capture.py
    ------------------------------------------------------------
    Executing 08_diff_engine.py...
    Testing 08_diff_engine...
    [PASS] PASS: 08_diff_engine.py
    ------------------------------------------------------------
    Executing 09_cli_methods.py...
    Testing 09_cli_methods...
    [PASS] PASS: 09_cli_methods.py
    ------------------------------------------------------------
    Executing 10_hardware_probe.py...
    Testing 10_hardware_probe...
    [PASS] PASS: 10_hardware_probe.py
    ------------------------------------------------------------
    Executing 11_cli_report.py...
    Testing 11_cli_report...
    [PASS] PASS: 11_cli_report.py
    ------------------------------------------------------------
    Executing 12_external_file_provenance.py...
    Testing 12_external_file_provenance...
    [PASS] PASS: 12_external_file_provenance.py
    ------------------------------------------------------------
    Executing 13_hpc_array_meta_ref.py...
    Testing 13_hpc_array_meta_ref...
    [PASS] PASS: 13_hpc_array_meta_ref.py
    ------------------------------------------------------------
    Executing 14_ml_train_eval.py...
    Testing 14_ml_train_eval...
    [PASS] PASS: 14_ml_train_eval.py
    ------------------------------------------------------------
    Executing 15_exec_and_bundle.py...
    Testing 15_exec_and_bundle...
    [PASS] PASS: 15_exec_and_bundle.py
    ------------------------------------------------------------
    Executing minimal-research-workflow/analysis.py...
    ------------------------------------------------------------
    [SUCCESS] All examples passed.
    exit=0
    ```
    Dash check (`git diff -U0 -- examples/minimal-research-workflow/expected_methods.md examples/minimal-research-workflow/manifest_excerpt.json examples/07_file_capture.py benchmarks/pull_submissions.py | grep '^+' | grep -v '^+++' | grep -nP '[\x{2013}\x{2014}]'; echo "exit=$?"`):
    ```text
    exit=1
    ```
    Path-leak checks:
    ```text
    # python3 scripts/sanitize_paths.py --check --all; echo "exit=$?"
    exit=0
    # python3 scripts/sanitize_paths.py --check examples/minimal-research-workflow/expected_methods.md examples/minimal-research-workflow/manifest_excerpt.json examples/07_file_capture.py benchmarks/pull_submissions.py; echo "exit=$?"
    exit=0
    ```
  - Result: pass

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

Execution begins only after a human approves this plan (`- Status: approved`). This assessment workflow does not execute the plan.

Execution contract:
1. Precondition: wait for human approval (`- Status: approved`). No blocking open questions exist.
2. Scope declaration: `- Scope-Paths:` declares the four paths this plan changes. If an out-of-scope edit proves necessary, make it and justify it at finalize (`--scope-reason <path>=<why>`); acknowledge any declared path left unmodified (`--scope-ack`).
3. Validation honesty: run every command in `## Required tests / validation` after the final edit and paste the actual output into each `V-*` item. Never claim a check passed without pasting its output.
4. Commit discipline: commit through `aw commit ykopkz -- examples/minimal-research-workflow/expected_methods.md examples/minimal-research-workflow/manifest_excerpt.json examples/07_file_capture.py benchmarks/pull_submissions.py`. Never use `git add -A` or raw `git commit`, and never push without explicit human instruction.
5. Lifecycle transition: the plan reaches `executed/` through `aw ipd finalize ykopkz`, never a hand-run `git mv`. When a runner (`aw oc run` or `aw agy run`) drives execution, the runner finalizes; otherwise the executor runs it. Finalize only once every `E-*` is `performed`, every `V-*` is `pass`, and `aw ipd lint --phase pre-transition` reports `conforming`.
