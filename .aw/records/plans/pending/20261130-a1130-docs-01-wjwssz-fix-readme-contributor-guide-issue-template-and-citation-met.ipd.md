# IPD: Fix README, contributor guide, issue template, and citation metadata drift

- Date: 2026-11-30
- Kind: child
- Concern: `README.md` recommends a `pubrun.start(console=...)` call that has no effect under the default auto import mode, misstates what `pubrun clean --older-than 7d --yes` deletes, omits the run-directory-name substring selector, quotes a Methods reference line that `pubrun methods` no longer prints, and misstates how the `meta_ref` policy, `PUBRUN_AUTO_START`, `[core].auto_start`, and argv redaction behave; `CONTRIBUTING.md` says benchmark submission targets Slurm only; the bug-report issue form shows a stale example version; `CITATION.cff` carries a short title that disagrees with `.zenodo.json`.
- Scope: `README.md`, `CONTRIBUTING.md`, `.github/ISSUE_TEMPLATE/bug.yml`, and `CITATION.cff`.
- Scope-Paths: README.md, CONTRIBUTING.md, .github/ISSUE_TEMPLATE/bug.yml, CITATION.cff
- Item-Dependencies: none
- Status: to-review
- Work-Kind: chore
- Priority: high
- Set: a1130-docs
- Order: 1
- Highest E allocated: 05
- Author: OpenCode Claude Opus 5.5
- Id: wjwssz

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md` (`.agents/workflows/technical-writing/technical-writing.md` in a legacy-layout install), including requirement 12 (diagrams).

## Workflow history

- 2026-12-01 to-review (aw set): Authored from /assess documentation
- 2026-11-30 /assess documentation (OpenCode Claude Opus 5.5): assessed; proposed 5 documentation fixes for 11 verified findings across `README.md`, `CONTRIBUTING.md`, `.github/ISSUE_TEMPLATE/bug.yml`, and `CITATION.cff`.
- 2026-11-30 draft (OpenCode Claude Opus 5.5): created.

## Goal

Make the project's front-door documents (`README.md`, `CONTRIBUTING.md`, the bug-report issue form, and `CITATION.cff`) state exactly what the shipped code does, so a first-time user who copies a command or a citation from them gets the documented result.

## Detailed Implementation Checklist (TODO)

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: write for a modest executor that cannot hold much in its head. Each E-item is one step (one concern, about one file, executable in one focused pass) and its V-item names each unit it covers with its own check; a plan stays at about 5 E-items and 8 work Scope-Paths, else split it into more child plans (guidance, `IPD-Z603`). Accepted execution states: blocked, failed, pending, performed; terminal gate demands 'performed'.

### Task group 1: `README.md`

Invariant for every E-item in this plan: do not add, remove, or change any Markdown heading line (`#` to `######`), and add no em dash (U+2014) or en dash (U+2013) to any added or edited line. `AGENTS.md` forbids those dashes in user-facing prose.

- [ ] E-01 Fix the CLI statements in `README.md`:
  - **`### \`pubrun clean\`` example block**: change the comment on `pubrun clean --older-than 7d --yes` from "delete all completed runs older than 7 days" to "delete every non-running run older than 7 days". Without `--status`, `clean` selects completed, failed, interrupted, broken pipe, crashed, and ghost runs (`src/pubrun/status.py::clean_runs`; `docs/cli.md` `### \`clean\`: Run Cleanup` already says this).
  - **`**Selecting a run.**` paragraph under `## CLI Reference`**: add the fourth selector form, a unique substring of the run directory name (for example `pubrun show train-20260509`), and state that `status` and `combined` accept the index, run-id prefix, and name substring but not a directory path (`src/pubrun/status.py::find_run`; `docs/cli.md` `### Selecting a run` is the authoritative table, so link to it).
  - Depends on: none
  - Expected outcome: The `clean` example comment and the run-selector paragraph in `README.md` match `clean_runs`, `find_run`, and `docs/cli.md`.
  - Execution state: pending

- [ ] E-02 Fix the configuration, HPC, and redaction statements in `README.md`:
  - **"Legacy approaches still work" line (after the `pubrun run --mode minimal` example)**: state that `[core].auto_start = false` takes effect only in a config file that does not also set `[imports].mode`, because `[imports].mode` wins within one file (`src/pubrun/_config_boot.py::resolve_import_mode`), and that a file written by `pubrun --create-config` sets `[imports].mode = "auto"` (it copies `src/pubrun/resources/default.toml`, whose `[imports]` table contains `mode = "auto"`), so in such a file set `[imports].mode = "noauto"` instead.
  - **`## Configuration` precedence list, item 2**: keep `PUBRUN_OUTPUT_DIR` as the example and either remove `PUBRUN_AUTO_START=false` or add that it is read only once at import time to pick the import mode and is not a configuration-layer override (`src/pubrun/_config_boot.py::resolve_import_mode` is its only reader; `src/pubrun/config.py::resolve_config` never reads it).
  - **`meta_ref` policy paragraph (begins "Use an absolute path in `PUBRUN_META_REF`")**: replace "from the `.pubrun.toml` in the current working directory or the user config `~/.config/pubrun/config.toml`" with: the policy comes from the fully resolved configuration (`src/pubrun/report/utils.py::_is_meta_ref_allowed` calls `pubrun.config.resolve_config()`), which includes the nearest `.pubrun.toml` or `.config/pubrun/config.toml` found by walking up from the current working directory (unless `PUBRUN_NO_CONFIG_WALK` is set), the user config, and environment variables.
  - **`## Security & Redaction` first paragraph**: state that the `{"representation": "redacted"}` object (or the hashed form) applies to environment-variable values, while a sensitive command-line value is always replaced by the literal string `"[REDACTED]"` regardless of `[redaction].representation` (`src/pubrun/capture/redaction.py::redact_argv`).
  - **`> [!NOTE]` `**Console capture**` note (after "When the script exits")**: replace "or via `pubrun.start(console={\"capture_mode\": \"standard\"})`" with a form that works: under the default auto import mode `import pubrun` has already started the run, so a later `pubrun.start(console=...)` joins it and leaves capture off (observed: the manifest records `console.capture_mode = "off"`). Say to set `capture_mode` in `.pubrun.toml`, or to use `import pubrun.noauto as pubrun` followed by `pubrun.start(console={"capture_mode": "standard"})` (observed: records `"standard"`). Use the wording sibling `p577gc` writes in `docs/api.md`.
  - Depends on: E-01
  - Expected outcome: The five README statements match `resolve_import_mode`, `resolve_config`, `_is_meta_ref_allowed`, `redact_argv`, and the observed console-capture behavior.
  - Execution state: pending

- [ ] E-03 Replace the stale Methods reference line in the `README.md` sample Methods output (the block quote beginning `> ### Computational Methods`):
  - Change the `[1]` line to the exact `[1]` line of `src/pubrun/report/templates.py::MARKDOWN_TEMPLATE` (the template `pubrun methods --format markdown` fills for script runs; `src/pubrun/report/methods.py::_render_exec_methods_body` emits the same line for `pubrun exec` runs): `[1] Fariello, G. (2026). pubrun: Low-friction execution provenance for Python research [Computer software]. https://github.com/fariello/pubrun. https://doi.org/10.5281/zenodo.20801582`. The current line puts the DOI first and the repository URL in parentheses, which no current release prints.
  - Leave the `Key dependencies tracked include torch (v2.0.1), numpy (v1.24.3).` sentence unchanged: it is the real highlighted-package branch of `methods.py`.
  - Depends on: E-02
  - Expected outcome: The README sample reference line is byte-identical to the line `pubrun methods --format markdown` prints.
  - Execution state: pending

### Task group 2: Contributor guide, issue form, and citation metadata

- [ ] E-04 Fix `CONTRIBUTING.md` and `.github/ISSUE_TEMPLATE/bug.yml`:
  - **`CONTRIBUTING.md` benchmark-contribution step 4** ("On an HPC login node, pubrun offers to submit the job to Slurm"): say it detects the batch scheduler (Slurm, PBS, LSF, or SGE) and offers to submit the job to it (`src/pubrun/__main__.py::_detect_schedulers`; `pubrun bench --scheduler {auto,slurm,pbs,lsf,sge,local}`).
  - **`.github/ISSUE_TEMPLATE/bug.yml` `Environment Info` placeholder**: change `pubrun version: e.g., 1.1.2` to `e.g., 1.4.0`, and add to that field's `description` a sentence saying `pubrun report-bug --no-browser` prints these diagnostics ready to paste. Keep the file valid YAML and keep every `id`.
  - Depends on: none
  - Expected outcome: `CONTRIBUTING.md` names all four schedulers, and the issue form shows the current version and the diagnostics command.
  - Execution state: pending

- [ ] E-05 Align the `CITATION.cff` `title` with `.zenodo.json`:
  - Change `title: "pubrun"` to `title: "pubrun: Low-friction execution provenance for Python research"`, the `.zenodo.json` `"title"` and the title `pubrun cite` prints. Change no other field, so `tests/test_cli.py::TestCitationConsistency` (which reads `version`, `given-names`, `family-names`, `license`, `orcid`, and the DOI `value`) still passes.
  - Depends on: none
  - Expected outcome: `CITATION.cff` and `.zenodo.json` carry the same title, and the citation tests pass.
  - Execution state: pending

## Project conventions discovered (Step 0)

- `AGENTS.md` forbids em and en dashes (U+2014, U+2013) in user-facing prose (`README.md`, `CONTRIBUTING.md`).
- `README.md` links to other docs by absolute `https://github.com/fariello/pubrun/blob/main/...` URLs, so the link check below finds nothing to break in it; keep that style for any new link.
- `tests/test_cli.py::TestCitationConsistency` parses `CITATION.cff` with a line reader and asserts the DOI appears in `README.md`; it does not read `title`.
- `docs/cli.md` already documents the `clean` default selection, the four selector forms, and the `status`/`combined` path restriction (executed plan `pqcx6o`); this plan brings `README.md` into line with it.
- Executed plan `pqcx6o` is the model for the dash, heading, and sanitizer checks used here.
- Cite code by SYMBOL (`module.function`) or by a quoted content string, with a line number only appended to one of those and never alone: an offset expires before this plan executes (advisory `IPD-C801`).

## Findings

| ID | Severity | Remediation Risk | Persona | Evidence | Finding |
|---|---|---|---|---|---|
| CLI-01 | High | Low | Operator | `README.md` `pubrun clean --older-than 7d --yes` comment vs `src/pubrun/status.py::clean_runs` | The comment says "completed runs"; the command deletes every non-running run older than 7 days, including failed and crashed runs a user may want to keep. |
| CLI-13 | Low | Low | Novice | `README.md` `**Selecting a run.**` vs `src/pubrun/status.py::find_run` | Omits the directory-name substring form and the `status`/`combined` path restriction. |
| EX-01 (README part) | Medium | Low | Researcher | `README.md` sample `[1]` line vs `src/pubrun/report/templates.py::MARKDOWN_TEMPLATE` | The sample reference line orders the DOI and URL differently from what `pubrun methods` prints, so a researcher comparing the two sees a mismatch. |
| CFG-01 (README part) | Medium | Low | Operator | `README.md` "Legacy approaches still work" vs `src/pubrun/_config_boot.py::resolve_import_mode` | `[core].auto_start = false` is silently overridden by `[imports].mode` in the same file, which every `--create-config` file sets to `"auto"`. |
| CFG-06 | Low | Low | Operator | `README.md` `## Configuration` item 2 vs `resolve_import_mode`, `src/pubrun/config.py::resolve_config` | Lists `PUBRUN_AUTO_START` as a configuration-layer override; it is read only at import time to choose the import mode. |
| CFG-10 | Low | Low | HPC operator | `README.md` `meta_ref` policy paragraph vs `src/pubrun/report/utils.py::_is_meta_ref_allowed` | Says the policy is read from the CWD `.pubrun.toml` or user config only; it is read from the full resolved configuration, which walks up ancestor directories. |
| API-01 (README part) | High | Low | Researcher | `README.md` `**Console capture**` note vs observed manifest `console.capture_mode` | Recommends `pubrun.start(console={"capture_mode": "standard"})`; after a plain `import pubrun` that call leaves capture off, so the user silently gets no logs. |
| CFG-02 (README part) | Medium | Low | Security reviewer | `README.md` `## Security & Redaction` vs `src/pubrun/capture/redaction.py::redact_argv` | Implies argv values become `{"representation": "redacted"}`; they always become the string `"[REDACTED]"`. |
| CON-01 | Low | Low | Contributor | `CONTRIBUTING.md` step 4 vs `src/pubrun/__main__.py::_detect_schedulers` | Says Slurm only; `pubrun bench` detects and submits to Slurm, PBS, LSF, and SGE. |
| GH-01 | Low | Low | Bug reporter | `.github/ISSUE_TEMPLATE/bug.yml` `Environment Info` | Example version `1.1.2` is three minor releases old, and the form does not mention `pubrun report-bug --no-browser`. |
| CIT-01 | Low | Low | Researcher | `CITATION.cff` `title` vs `.zenodo.json` `"title"` and `pubrun cite` | GitHub's "Cite this repository" shows the title `pubrun`, while Zenodo and `pubrun cite` show the full title. |

## Proposed changes (ordered, validatable)

1. Fix the `clean` example comment and the run-selector paragraph in `README.md` (E-01; Remediation Risk: Low).
2. Fix the auto-start, configuration-precedence, `meta_ref` policy, argv-redaction, and console-capture statements in `README.md` (E-02; Remediation Risk: Low).
3. Replace the README sample Methods reference line with the real output (E-03; Remediation Risk: Low).
4. Fix the scheduler list in `CONTRIBUTING.md` and the issue form's example version and diagnostics hint (E-04; Remediation Risk: Low).
5. Align the `CITATION.cff` title with `.zenodo.json` (E-05; Remediation Risk: Low).

## Deferred / out of scope (with reason)

- Changing the import-mode resolver so `[core].auto_start = false` wins over a default `[imports].mode = "auto"`, or changing `--create-config` to omit `mode`: Remediation Risk Medium-High on Functionality, because it changes which mode existing config files select at import time. Recorded in orchestrator `236ru9`.
  - Carrier-Declined: Runtime import-mode behavior change outside this documentation-only Set.
- Making argv redaction honor `[redaction].representation = "hashed"`: Remediation Risk Medium-High on Security, because emitting hashes of command-line secrets widens what a manifest reveals. Recorded in orchestrator `236ru9`.
  - Carrier-Declined: Redaction behavior change outside this documentation-only Set.

## Scope check

- Over-scope: none. Only the four declared files change.
- Under-scope: none. The same Methods reference line in `examples/minimal-research-workflow/expected_methods.md` is owned by sibling `ykopkz`; the `[imports].mode` and argv-redaction rows in `docs/configuration.md` are owned by sibling `mwjvg3`.
- No other plan in Set `a1130-docs` or Set `a1130-bugs` declares these four paths.
- Diagram (technical-writing requirement 12): not added. The steps are independent sentence-level edits with no flow, state, or relationship to depict.

## Required tests / validation

- Diff inspection of every changed file.
- Dash check. For each edited file `<f>`, the command must print nothing and report `exit=1`:

  ```sh
  git diff -U0 -- <f> | grep '^+' | grep -v '^+++' | grep -nP '[\x{2013}\x{2014}]'; echo "exit=$?"
  ```

- Heading check. The command must print nothing and report `exit=1`:

  ```sh
  git diff -U0 -- README.md CONTRIBUTING.md | grep -E '^[-+]#{1,6} '; echo "exit=$?"
  ```

- Methods line check (run with `PYTHONPATH=src`). The command must print `match`:

  ```sh
  python3 - <<'PY'
  import pathlib
  from pubrun.report.templates import MARKDOWN_TEMPLATE
  line = next(l for l in MARKDOWN_TEMPLATE.splitlines() if l.startswith("[1] Fariello"))
  print("match" if line in pathlib.Path("README.md").read_text(encoding="utf-8") else "MISMATCH: " + line)
  PY
  ```

- YAML and title check. The command must print `ok`:

  ```sh
  python3 -c "import yaml,json; yaml.safe_load(open('.github/ISSUE_TEMPLATE/bug.yml')); c=yaml.safe_load(open('CITATION.cff')); z=json.load(open('.zenodo.json')); assert c['title']==z['title'], (c['title'], z['title']); print('ok')"
  ```

- `python3 -m pytest tests/test_cli.py -k "Citation" -q` passes.
- `python3 scripts/sanitize_paths.py --check --all` exits 0.

## Spec / documentation sync

- Pure documentation synchronization with shipped code; no runtime behavior changes and no spec governs these files. Sibling plans own the same facts in other files: `0q73e8` (`docs/cli.md`), `mwjvg3` (`docs/configuration.md`), `ykopkz` (`examples/minimal-research-workflow/expected_methods.md`). Use the same wording for the shared facts so the documents agree.

## Open questions

None.

## Validation and cross-check (verify before reporting done)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'. Runtime-demonstration reachability rule: for each `V-*` item demanding the software be observed acting (such as a run, a dispatch, or a transition)—as distinct from items demanding a diff, a file's content, or a test result, which are reachable by construction—name the code path that produces the observation or the sibling `E-*` that creates it, else the demand is UNDER-SCOPE.

- [ ] V-01 validates E-01
  - Required evidence: Pasted `git diff -- README.md` hunks showing (1) the `clean --older-than 7d --yes` comment reading "every non-running run older than 7 days" and (2) the `**Selecting a run.**` paragraph naming the directory-name substring form and the `status`/`combined` restriction. Pasted output of `grep -n "all completed runs older" README.md; echo "exit=$?"` showing `exit=1`.
  - Observed evidence:
  - Result: pending

- [ ] V-02 validates E-02
  - Required evidence: Pasted `git diff -- README.md` hunks for each of the five statements: the auto-start line naming `[imports].mode` and `--create-config`; the precedence item 2 without an unqualified `PUBRUN_AUTO_START`; the `meta_ref` paragraph naming the resolved configuration and the upward walk; the redaction paragraph naming the `"[REDACTED]"` argv string; the console-capture note naming `.pubrun.toml` and `import pubrun.noauto as pubrun`. Pasted output of `grep -n "from the \`.pubrun.toml\` in the current working directory" README.md; echo "exit=$?"` showing `exit=1`.
  - Observed evidence:
  - Result: pending

- [ ] V-03 validates E-03
  - Required evidence: Pasted output `match` from the Methods line check in `## Required tests / validation`, and pasted output of `grep -c "zenodo.20801582 (https://github.com/fariello/pubrun)" README.md` showing `0`.
  - Observed evidence:
  - Result: pending

- [ ] V-04 validates E-04
  - Required evidence: Pasted `git diff -- CONTRIBUTING.md .github/ISSUE_TEMPLATE/bug.yml` showing step 4 naming Slurm, PBS, LSF, and SGE, the placeholder `1.4.0`, and the `pubrun report-bug --no-browser` sentence. Pasted `ok` from the YAML and title check.
  - Observed evidence:
  - Result: pending

- [ ] V-05 validates E-05
  - Required evidence: Pasted `git diff -- CITATION.cff` showing only the `title` line changed, the `ok` line from the YAML and title check, and the pasted tail of `python3 -m pytest tests/test_cli.py -k "Citation" -q` showing all selected tests passed. Pasted dash-check `exit=1` for every edited file, heading-check `exit=1`, and the `python3 scripts/sanitize_paths.py --check --all; echo "exit=$?"` output showing `exit=0`.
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
4. Commit discipline: commit through `aw commit wjwssz -- README.md CONTRIBUTING.md .github/ISSUE_TEMPLATE/bug.yml CITATION.cff`. Never use `git add -A` or raw `git commit`, and never push without explicit human instruction.
5. Lifecycle transition: the plan reaches `executed/` through `aw ipd finalize wjwssz`, never a hand-run `git mv`. When a runner (`aw oc run` or `aw agy run`) drives execution, the runner finalizes; otherwise the executor runs it. Finalize only once every `E-*` is `performed`, every `V-*` is `pass`, and `aw ipd lint --phase pre-transition` reports `conforming`.
