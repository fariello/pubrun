# IPD: Fix example expected outputs and benchmark intake docstring

- Date: 2026-11-30
- Kind: child
- Concern: The minimal research workflow example shows a methods paragraph and a manifest excerpt that a real run of `analysis.py` does not produce: the methods sample says "Standard library dependencies were utilized." and gives an outdated reference line, and the excerpt shows a redacted Git remote, two host fields fewer than a real run, and relative capture paths. `examples/07_file_capture.py` says inputs are recorded with a hash, which the default configuration does not compute, and the `benchmarks/pull_submissions.py` module docstring names the stored file `<sha256>.json` when the code writes `<sha256>.redacted.json`.
- Scope: `examples/minimal-research-workflow/expected_methods.md`, `examples/minimal-research-workflow/manifest_excerpt.json`, the module docstring of `examples/07_file_capture.py`, and the module docstring of `benchmarks/pull_submissions.py`.
- Scope-Paths: examples/minimal-research-workflow/expected_methods.md, examples/minimal-research-workflow/manifest_excerpt.json, examples/07_file_capture.py, benchmarks/pull_submissions.py
- Item-Dependencies: none
- Status: approved
- Readiness: go-pending-approval
- Review-Depth: standard
- Work-Kind: chore
- Priority: medium
- Set: a1130-docs
- Order: 8
- Highest E allocated: 04
- Author: OpenCode Claude Opus 5.5
- Id: ykopkz
- Approval: 2026-12-01, recorded via aw ipd set: status set to approved

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md`, including requirement 12 (diagrams).

## Workflow history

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

- [ ] E-01 Fix `examples/minimal-research-workflow/expected_methods.md`:
  - **In the fenced `markdown` sample**: replace `"Standard library dependencies were utilized."` with `"Recorded third-party dependencies include <package> (v<version>), ..."` (`src/pubrun/report/methods.py::generate_report`, the `Recorded third-party dependencies include` branch taken when packages are recorded but none is highlighted). Replace the `[1]` line with the exact line `src/pubrun/report/templates.py::MARKDOWN_TEMPLATE` produces (copied from the Background above: `[1] Fariello, G. (2026). pubrun: Low-friction execution provenance for Python research [Computer software]. https://github.com/fariello/pubrun. https://doi.org/10.5281/zenodo.20801582`).
  - **`Notes on template variations:` first bullet**: replace the claim that `analysis.py` prints the standard-library sentence with: `pubrun` records the installed distributions it can see (at least `pubrun` itself), so the paragraph lists them; it prints `Standard library dependencies were utilized.` only when no third-party package is recorded, and highlighted libraries such as `numpy` or `pandas` are listed as `"Key dependencies tracked include ..."` instead.
  - Depends on: none
  - Expected outcome: The sample and its notes match the `src/pubrun/report/methods.py::generate_report` branch a real run takes and the `src/pubrun/report/templates.py::MARKDOWN_TEMPLATE` reference line.
  - Execution state: pending

- [ ] E-02 Fix `examples/minimal-research-workflow/manifest_excerpt.json`:
  - Change `git.remote_url` to `{"representation": "plain", "value": "REDACTED"}`; the default `[redaction]` settings record a credential-free remote as plain (`src/pubrun/capture/git.py::get_git`).
  - Add `"os_release": "REDACTED"` and `"os_version": "REDACTED"` to `host` (`src/pubrun/capture/host.py::get_host`).
  - Change `capture.output_base_dir` to `"/REDACTED/examples/minimal-research-workflow/runs"` and `capture.run_dir` to `"/REDACTED/examples/minimal-research-workflow/runs/pubrun-analysis-REDACTED"`, matching the absolute paths a default script run records (`src/pubrun/tracker.py::Run.__init__`) and the `/REDACTED/...` form the file already uses for `invocation` paths.
  - Keep the file valid JSON with two-space indentation, and change no `timing` value: `README.md#What timing metrics measure` and `examples/minimal-research-workflow/README.md` describe those numbers as synthetic but internally consistent.
  - Depends on: E-01
  - Expected outcome: Every field shown in `examples/minimal-research-workflow/manifest_excerpt.json` has the shape a real run records, with valid JSON and unchanged `timing` values.
  - Execution state: pending

### Task group 2: Docstrings

- [ ] E-03 Fix the module docstring of `examples/07_file_capture.py`:
  - Replace `"with metadata (path, size, hash)"` with `"with metadata (path, size, and timestamps; an MD5 hash only when \`[capture.inputs].compute_md5 = true\`)"` (`src/pubrun/resources/default.toml` `"compute_md5 = false"`; `src/pubrun/capture/invocation.py::get_invocation` computes an MD5 digest only when `compute_md5` is `true`, within `max_md5_bytes`). Change only docstring text inside lines 1-6 (before `import os`).
  - Depends on: E-02
  - Expected outcome: The docstring matches what the default configuration records, with zero code changes.
  - Execution state: pending

- [ ] E-04 Fix the module docstring of `benchmarks/pull_submissions.py`:
  - In step 4, replace `"benchmarks/data/accepted/<sha256>.json"` with `"benchmarks/data/accepted/<sha256>.redacted.json"` (`benchmarks/pull_submissions.py::store_accepted` writes `f"{sha}.redacted.json"`; `benchmarks/data/README.md` already uses the `.redacted.json` name). Change only docstring text inside lines 1-27 (before `from __future__ import annotations`).
  - Depends on: E-03
  - Expected outcome: The docstring names the `.redacted.json` file `benchmarks/pull_submissions.py::store_accepted` writes, with zero code changes.
  - Execution state: pending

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

- [ ] V-01 validates E-01
  - Required evidence: Pasted `git diff -- examples/minimal-research-workflow/expected_methods.md`, pasted heading check `exit=1`, and pasted methods-probe output (code paths `examples/minimal-research-workflow/analysis.py`, `src/pubrun/report/methods.py::generate_report`, and `src/pubrun/report/templates.py::MARKDOWN_TEMPLATE`) whose dependency sentence form and `[1]` line match the edited sample.
  - Observed evidence:
  - Result: pending

- [ ] V-02 validates E-02
  - Required evidence: Pasted `git diff -- examples/minimal-research-workflow/manifest_excerpt.json` showing the `remote_url`, `host`, and `capture` changes with no `timing` line changed, and pasted JSON check `exit=0`.
  - Observed evidence:
  - Result: pending

- [ ] V-03 validates E-03
  - Required evidence: Pasted `git diff -U0 -- examples/07_file_capture.py` showing only docstring lines (lines 1-6, before `import os`) changed, and pasted `pytest` output confirming `07_file_capture.py` executes and captures `invocation.inputs` (re-derived at execution time).
  - Observed evidence:
  - Result: pending

- [ ] V-04 validates E-04
  - Required evidence: Pasted `git diff -U0 -- benchmarks/pull_submissions.py` showing only docstring lines (lines 1-27, before `from __future__ import annotations`) changed. Pasted `pytest` output confirming minimal research workflow, example smoke, and benchmark intake suites pass (re-derived at execution time), `python3 examples/verify_all.py; echo "exit=$?"` showing `exit=0`, dash check `exit=1`, and `python3 scripts/sanitize_paths.py --check --all; echo "exit=$?"` showing `exit=0`.
  - Observed evidence:
  - Result: pending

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
