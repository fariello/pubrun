# IPD: Fix README, contributor guide, issue template, and citation metadata drift

- Date: 2026-11-30
- Kind: child
- Concern: `README.md` recommends a `pubrun.start(console=...)` call that has no effect under the default auto import mode, misstates what `pubrun clean --older-than 7d --yes` deletes, omits the run-directory-name substring selector, says benchmark submission on a High-Performance Computing (HPC) login node targets Slurm only, quotes a Methods reference line that `pubrun methods` no longer prints, and misstates how the `meta_ref` policy, `PUBRUN_AUTO_START`, `[core].auto_start`, and argv redaction behave; `CONTRIBUTING.md` says benchmark submission targets Slurm only; the bug-report issue form shows a stale example version; `CITATION.cff` carries a short title that disagrees with `.zenodo.json`.
- Scope: `README.md`, `CONTRIBUTING.md`, `.github/ISSUE_TEMPLATE/bug.yml`, and `CITATION.cff`.
- Scope-Paths: README.md, CONTRIBUTING.md, .github/ISSUE_TEMPLATE/bug.yml, CITATION.cff
- Item-Dependencies: none
- Status: executed
- Readiness: go-pending-approval
- Review-Depth: standard
- Work-Kind: chore
- Priority: high
- Set: a1130-docs
- Order: 1
- Highest E allocated: 05
- Author: OpenCode Claude Opus 5.5
- Id: wjwssz

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md`, including requirement 12 (diagrams).

## Workflow history

- 2026-12-01 executed (aw agy run model=Gemini-4-Neon-High): aw agy run self-finalize: wjwssz verified (set a1130-docs, attempt 1).
- 2026-12-01 approved (aw set): status set to approved
- 2026-12-01 /plan-review (Antigravity / Gemini 4 Neon (High)): APPROVE WITH REVISIONS APPLIED; PR-001..PR-005
- 2026-12-01 to-review (aw set): Authored from /assess documentation
- 2026-11-30 /assess documentation (OpenCode Claude Opus 5.5): assessed; proposed 5 documentation fixes for 11 verified findings across `README.md`, `CONTRIBUTING.md`, `.github/ISSUE_TEMPLATE/bug.yml`, and `CITATION.cff`.
- 2026-11-30 draft (OpenCode Claude Opus 5.5): created.

## Goal

Make the project's front-door documents (`README.md`, `CONTRIBUTING.md`, the bug-report issue form, and `CITATION.cff`) state exactly what the shipped code does, so a first-time user who copies a command or a citation from them gets the documented result.

## Detailed Implementation Checklist (TODO)

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: write for a modest executor that cannot hold much in its head. Each E-item is one step (one concern, about one file, executable in one focused pass) and its V-item names each unit it covers with its own check; a plan stays at about 5 E-items and 8 work Scope-Paths, else split it into more child plans (guidance, `IPD-Z603`). Accepted execution states: blocked, failed, pending, performed; terminal gate demands 'performed'.

### Task group 1: `README.md`

Invariant for every E-item in this plan: do not add, remove, or change any Markdown heading line (`#` to `######`), and add no em dash (U+2014) or en dash (U+2013) to any added or edited line. `AGENTS.md` forbids those dashes in user-facing prose.

- [x] E-01 Fix the Command-Line Interface (CLI) statements in `README.md`:
  - **`### \`pubrun clean\`` example block**: change the comment on `pubrun clean --older-than 7d --yes` from "delete all completed runs older than 7 days" to "delete every non-running run older than 7 days". Without `--status`, `clean` selects completed, failed, interrupted, broken pipe, crashed, and ghost runs (`src/pubrun/status.py::clean_runs`; `docs/cli.md#clean: Run Cleanup` already says this).
  - **`**Selecting a run.**` paragraph under `## CLI Reference`**: add the fourth selector form, a unique substring of the run directory name (for example `pubrun show train-20260509`), alongside recency index, run-id prefix, and direct run directory or `manifest.json` path. Confirm that every command that takes a run, including `status` and `combined`, accepts all four forms (`src/pubrun/status.py::find_run`, `src/pubrun/__main__.py::_resolve_run_selector_or_path`, and `docs/cli.md#Selecting a run`), and link to the authoritative table at `https://github.com/fariello/pubrun/blob/main/docs/cli.md#selecting-a-run`.
  - **`**Contribute a benchmark result.**` paragraph under `### \`pubrun bench\``**: replace "On an HPC login node it offers to submit the job to Slurm and, if you accept, waits for the job and then contributes from the login node." so it matches `src/pubrun/__main__.py::_detect_schedulers` and `src/pubrun/__main__.py::_run_bench`: on a High-Performance Computing (HPC) login node, `pubrun` detects the batch scheduler (Slurm, PBS, LSF, or SGE; overridable with `--scheduler`) and offers to submit the job to it; for Slurm, accepting also waits for the job and contributes from the login node, whereas for PBS, LSF, and SGE (or if a Slurm wait is interrupted) it submits and exits so you contribute the written `*.redacted.json` later with `pubrun bench --submit-file <path>`.
  - Depends on: none
  - Expected outcome: The `clean` example comment, the run-selector paragraph, and the benchmark-contribution HPC sentence in `README.md` match `clean_runs`, `find_run`, `_resolve_run_selector_or_path`, `_detect_schedulers`, and `docs/cli.md`.
  - Execution state: performed

- [x] E-02 Fix the configuration, HPC hydration, redaction, and console-capture statements in `README.md`:
  - **"Legacy approaches still work" line (after the `pubrun run --mode minimal` example)**: state that `[core].auto_start = false` takes effect only in a config file that does not also set `[imports].mode`, because `[imports].mode` wins within one file (`src/pubrun/_config_boot.py::resolve_import_mode`), and that a file written by `pubrun init` or `pubrun --create-config` sets `[imports].mode = "auto"` (both call `src/pubrun/__main__.py::_create_config`, which copies `src/pubrun/resources/default.toml`, whose `[imports]` table contains `mode = "auto"`), so in such a file set `[imports].mode = "noauto"` instead.
  - **`## Configuration` precedence list, item 2**: keep `PUBRUN_OUTPUT_DIR` as the example and remove `PUBRUN_AUTO_START=false` from the configuration-layer list (preferred), or explicitly qualify it as an import-time-only selector that is read once at import time (`src/pubrun/_config_boot.py::resolve_import_mode` is its only reader; `src/pubrun/config.py::resolve_config` never reads it).
  - **`meta_ref` policy paragraph (begins "Use an absolute path in `PUBRUN_META_REF`")**: replace "from the `.pubrun.toml` in the current working directory or the user config `~/.config/pubrun/config.toml`" with: the policy comes from the resolved configuration (`src/pubrun/report/utils.py::_is_meta_ref_allowed` calls `src/pubrun/config.py::resolve_config`), which checks the nearest `.pubrun.toml` or `.config/pubrun/config.toml` found by walking up from the current working directory (stopping at `$HOME` or `.git`, unless `PUBRUN_NO_CONFIG_WALK` is set) and the user config (`~/.config/pubrun/config.toml`), with no environment-variable override for `[report]` keys.
  - **`## Security & Redaction` first paragraph**: state that the `{"representation": "redacted"}` object (or the hashed form) applies to environment-variable values, while a sensitive command-line value is always replaced by the literal string `"[REDACTED]"` regardless of `[redaction].representation` (`src/pubrun/capture/redaction.py::redact_argv`).
  - **`> [!NOTE]` `**Console capture**` note (after "When the script exits")**: replace "or via `pubrun.start(console={\"capture_mode\": \"standard\"})`" with a form that works: under the default auto import mode, `import pubrun` has already started the run, so a later `pubrun.start(console=...)` joins it and leaves capture off (observed: the manifest records `console.capture_mode = "off"`). State to set `capture_mode = "standard"` in `.pubrun.toml`, or use `import pubrun.noauto as pubrun` followed by `pubrun.start(console={"capture_mode": "standard"})` (observed: records `"standard"`), and add one sentence stating that `console=` passed after a plain `import pubrun` leaves console capture off. Keep this advice aligned with sibling `p577gc` E-01 (do not assume `p577gc` has already modified `docs/api.md` on disk, because the two plans have no dependency edge).
  - Depends on: E-01
  - Expected outcome: The five `README.md` statements match `resolve_import_mode`, `resolve_config`, `_is_meta_ref_allowed`, `redact_argv`, and the observed console-capture behavior.
  - Execution state: performed

- [x] E-03 Replace the stale Methods reference line in the `README.md` sample Methods output (the block quote beginning `> ### Computational Methods`):
  - Change the `[1]` line to the exact `[1]` line of `src/pubrun/report/templates.py::MARKDOWN_TEMPLATE` (the template `pubrun methods --format markdown` fills for script runs; `src/pubrun/report/methods.py::_render_exec_methods_body` emits the same line for `pubrun exec` runs): `[1] Fariello, G. (2026). pubrun: Low-friction execution provenance for Python research [Computer software]. https://github.com/fariello/pubrun. https://doi.org/10.5281/zenodo.20801582`. The current line puts the Digital Object Identifier (DOI) first and the repository URL in parentheses, which no current release prints.
  - Leave the `Key dependencies tracked include torch (v2.0.1), numpy (v1.24.3).` sentence unchanged: it is the real highlighted-package branch of `src/pubrun/report/methods.py::generate_report`.
  - Depends on: E-02
  - Expected outcome: The `README.md` sample reference line is byte-identical to the line `pubrun methods --format markdown` prints.
  - Execution state: performed

### Task group 2: Contributor guide, issue form, and citation metadata

- [x] E-04 Fix `CONTRIBUTING.md` and `.github/ISSUE_TEMPLATE/bug.yml`:
  - **`CONTRIBUTING.md` benchmark-contribution step 4** ("On an HPC login node, pubrun offers to submit the job to Slurm"): state that `pubrun` detects the batch scheduler (Slurm, PBS, LSF, or SGE; overridable via `pubrun bench --scheduler {auto,slurm,pbs,lsf,sge,local}`) and offers to submit the job to it (`src/pubrun/__main__.py::_detect_schedulers`). Distinguish the post-submission behavior per `src/pubrun/__main__.py::_run_bench`: for Slurm, accepting waits for the job to finish and contributes from the login node; for PBS, LSF, and SGE (or if the Slurm wait is interrupted), `pubrun` submits and exits, and you finish later with `pubrun bench --submit-file <path>`.
  - **`.github/ISSUE_TEMPLATE/bug.yml` `Environment Info` placeholder**: change `pubrun version: e.g., 1.1.2` to `pubrun version: e.g., 1.4.0`, and add to that field's `description` a sentence saying `pubrun report-bug --no-browser` prints these diagnostics ready to paste (`src/pubrun/__main__.py::_run_bug_report`). Keep the file valid YAML and keep every `id` (`description`, `reproduction`, `expected`, `environment`, `logs`, `context`).
  - Depends on: none
  - Expected outcome: `CONTRIBUTING.md` names all four schedulers and distinguishes the Slurm wait-and-contribute path from PBS/LSF/SGE manual `--submit-file`, and the issue form shows version `1.4.0` and the diagnostics command while remaining valid YAML with all field IDs intact.
  - Execution state: performed

- [x] E-05 Align the `CITATION.cff` `title` with `.zenodo.json`:
  - Change `title: "pubrun"` to `title: "pubrun: Low-friction execution provenance for Python research"`, the `.zenodo.json` `"title"` and the title `pubrun cite` prints (`src/pubrun/__main__.py::_run_cite`). Change no other field, so `tests/test_cli.py::TestCitationConsistency` (which reads `version`, `given-names`, `family-names`, `license`, `orcid`, and the DOI `value`) still passes.
  - Depends on: none
  - Expected outcome: `CITATION.cff` and `.zenodo.json` carry the same title, and the citation consistency tests pass.
  - Execution state: performed

## Project conventions discovered (Step 0)

- `AGENTS.md` forbids em and en dashes (U+2014, U+2013) in user-facing prose (`README.md`, `CONTRIBUTING.md`).
- `README.md` links to other docs by absolute `https://github.com/fariello/pubrun/blob/main/...` URLs; keep that style for any new link (including `https://github.com/fariello/pubrun/blob/main/docs/cli.md#selecting-a-run`), while `CONTRIBUTING.md` uses relative links (`docs/architecture.md#...`, `CODE_OF_CONDUCT.md`) verified by the link check in `## Required tests / validation`.
- `tests/test_cli.py::TestCitationConsistency` parses `CITATION.cff` with a line reader (`partition(":")`, so a colon inside the quoted `title` parses cleanly) and asserts the DOI appears in `README.md`; it does not assert `title`.
- `docs/cli.md` already documents the `clean` default selection (`docs/cli.md#clean: Run Cleanup`) and all four selector forms across every command, including `status` and `combined` (`docs/cli.md#Selecting a run`, backed by `src/pubrun/__main__.py::_resolve_run_selector_or_path`); this plan brings `README.md` into line with both the code and `docs/cli.md`.
- Executed plan `pqcx6o` is the model for the dash, heading, link, and sanitizer checks used here.
- Cite code by `path::Symbol`, Markdown headings by `path#Heading text`, or quoted text by `` `path` "text" ``, with a line number appended only as a hint and never alone (advisory `IPD-C801`).

## Findings

| ID | Severity | Remediation Risk | Persona | Evidence | Finding |
|---|---|---|---|---|---|
| CLI-01 | High | Low | Operator | `README.md` `pubrun clean --older-than 7d --yes` comment vs `src/pubrun/status.py::clean_runs` | The comment says "completed runs"; the command deletes every non-running run older than 7 days, including failed and crashed runs a user may want to keep. |
| CLI-13 | Low | Low | Novice | `README.md` `**Selecting a run.**` vs `src/pubrun/status.py::find_run`, `src/pubrun/__main__.py::_resolve_run_selector_or_path`, and `docs/cli.md#Selecting a run` | Omits the directory-name substring form and a link to the authoritative selector table in `docs/cli.md`. |
| EX-01 (README part) | Medium | Low | Researcher | `README.md` sample `[1]` line vs `src/pubrun/report/templates.py::MARKDOWN_TEMPLATE` | The sample reference line orders the DOI and URL differently from what `pubrun methods` prints, so a researcher comparing the two sees a mismatch. |
| CFG-01 (README part) | Medium | Low | Operator | `README.md` "Legacy approaches still work" vs `src/pubrun/_config_boot.py::resolve_import_mode` | `[core].auto_start = false` is silently overridden by `[imports].mode` in the same file, which every `pubrun init` or `--create-config` file sets to `"auto"`. |
| CFG-06 | Low | Low | Operator | `README.md` `## Configuration` item 2 vs `src/pubrun/_config_boot.py::resolve_import_mode`, `src/pubrun/config.py::resolve_config` | Lists `PUBRUN_AUTO_START` as a configuration-layer override; it is read only at import time to choose the import mode. |
| CFG-10 | Low | Low | HPC operator | `README.md` `meta_ref` policy paragraph vs `src/pubrun/report/utils.py::_is_meta_ref_allowed` and `src/pubrun/config.py::resolve_config` | Says the policy is read from the current working directory (CWD) `.pubrun.toml` or user config only; it is read from the resolved configuration, which walks up ancestor directories (stopping at `$HOME` or `.git`, unless `PUBRUN_NO_CONFIG_WALK` is set). |
| API-01 (README part) | High | Low | Researcher | `README.md` `**Console capture**` note vs observed manifest `console.capture_mode` | Recommends `pubrun.start(console={"capture_mode": "standard"})`; after a plain `import pubrun` that call leaves capture off, so the user silently gets no logs. |
| CFG-02 (README part) | Medium | Low | Security reviewer | `README.md` `## Security & Redaction` vs `src/pubrun/capture/redaction.py::redact_argv` | Implies argv values become `{"representation": "redacted"}`; they always become the string `"[REDACTED]"`. |
| CON-01 | Low | Low | Contributor | `CONTRIBUTING.md` step 4 and `README.md` `**Contribute a benchmark result.**` vs `src/pubrun/__main__.py::_detect_schedulers`, `src/pubrun/__main__.py::_run_bench` | Both say Slurm only; `pubrun bench` detects and offers to submit to Slurm, PBS, LSF, and SGE, while automatic wait-and-contribute from the login node applies to Slurm only (PBS, LSF, and SGE submit and exit, finishing later via `--submit-file`). |
| GH-01 | Low | Low | Bug reporter | `.github/ISSUE_TEMPLATE/bug.yml` `Environment Info` vs `pyproject.toml` and `src/pubrun/__main__.py::_run_bug_report` | Example version `1.1.2` is three minor releases old, and the form does not mention `pubrun report-bug --no-browser`. |
| CIT-01 | Low | Low | Researcher | `CITATION.cff` `title` vs `.zenodo.json` `"title"` and `pubrun cite` | GitHub's "Cite this repository" shows the title `pubrun`, while Zenodo and `pubrun cite` show the full title. |

## Proposed changes (ordered, validatable)

1. Fix the `clean` example comment, the run-selector paragraph, and the benchmark-contribution HPC scheduler sentence in `README.md` (E-01; Remediation Risk: Low).
2. Fix the auto-start, configuration-precedence, `meta_ref` policy, argv-redaction, and console-capture statements in `README.md` (E-02; Remediation Risk: Low).
3. Replace the `README.md` sample Methods reference line with the real output (E-03; Remediation Risk: Low).
4. Fix the scheduler list and post-submission behavior in `CONTRIBUTING.md`, and update the issue form's example version and diagnostics hint (E-04; Remediation Risk: Low).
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

- Link and anchor check (from executed plan `pqcx6o`). The command must print `broken=0`:

  ```sh
  python3 - README.md CONTRIBUTING.md <<'PY'
  import re, sys, pathlib
  def load(p):
      body = re.sub(r"```.*?```", "", p.read_text(encoding="utf-8"), flags=re.S)
      return body, {re.sub(r"[^\w\- ]", "", h.lower()).replace(" ", "-") for h in re.findall(r"^#{1,6} +(.+?) *$", body, flags=re.M)}
  bad = 0
  for f in sys.argv[1:]:
      p = pathlib.Path(f); body, own = load(p)
      for t in re.findall(r"\]\(([^)\s]+)\)", body):
          if t.startswith(("http://", "https://", "mailto:")):
              continue
          path, _, anchor = t.partition("#")
          target = p.parent / path if path else p
          if path.startswith("file:") or not target.exists():
              bad += 1; print("BROKEN", f, t); continue
          if anchor and target.suffix == ".md" and anchor not in (own if not path else load(target)[1]):
              bad += 1; print("BROKEN", f, t)
  print("broken=%d" % bad)
  PY
  ```

- Methods line check. The command must print `match`:

  ```sh
  PYTHONPATH=src python3 - <<'PY'
  import pathlib
  from pubrun.report.templates import MARKDOWN_TEMPLATE
  line = next(l for l in MARKDOWN_TEMPLATE.splitlines() if l.startswith("[1] Fariello"))
  print("match" if line in pathlib.Path("README.md").read_text(encoding="utf-8") else "MISMATCH: " + line)
  PY
  ```

- Issue-form YAML and field-ID check (for E-04). The command must print `bug.yml ok`:

  ```sh
  python3 -c "import yaml; d=yaml.safe_load(open('.github/ISSUE_TEMPLATE/bug.yml', encoding='utf-8')); ids=[i.get('id') for i in d['body'] if 'id' in i]; assert ids==['description','reproduction','expected','environment','logs','context'], ids; print('bug.yml ok')"
  ```

- Citation YAML and title parity check (for E-05). The command must print `citation ok`:

  ```sh
  python3 -c "import yaml,json; c=yaml.safe_load(open('CITATION.cff', encoding='utf-8')); z=json.load(open('.zenodo.json', encoding='utf-8')); assert c['title']==z['title'], (c['title'], z['title']); print('citation ok')"
  ```

- `python3 -m pytest tests/test_cli.py -k "Citation" -q` passes (validating `.zenodo.json` validity, `CITATION.cff` author/license/version fields, and DOI agreement across `CITATION.cff`, `README.md`, `docs/research-use.md`, and `pubrun cite`).
- `python3 scripts/sanitize_paths.py --check --all` exits 0.

## Spec / documentation sync

- Pure documentation synchronization with shipped code; no runtime behavior changes and no spec governs these files. Sibling plans own the same facts in other files: `0q73e8` (`docs/cli.md`), `mwjvg3` (`docs/configuration.md`), `p577gc` (`docs/api.md`), and `ykopkz` (`examples/minimal-research-workflow/expected_methods.md`). Use consistent wording for the shared facts so the documents agree.

## Open questions

None.

## Validation and cross-check (verify before reporting done)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'. Runtime-demonstration reachability rule: for each `V-*` item demanding the software be observed acting (such as a run, a dispatch, or a transition)—as distinct from items demanding a diff, a file's content, or a test result, which are reachable by construction—name the code path that produces the observation or the sibling `E-*` that creates it, else the demand is UNDER-SCOPE.

- [x] V-01 validates E-01
  - Required evidence: Pasted `git diff -- README.md` hunks showing (1) the `clean --older-than 7d --yes` comment reading "every non-running run older than 7 days", (2) the `**Selecting a run.**` paragraph naming all four selector forms (including directory-name substring), confirming `status` and `combined` accept all four forms, and linking to `https://github.com/fariello/pubrun/blob/main/docs/cli.md#selecting-a-run`, and (3) the `**Contribute a benchmark result.**` paragraph naming Slurm, PBS, LSF, and SGE and distinguishing the Slurm wait-and-contribute path from PBS/LSF/SGE `--submit-file`. Pasted output of `grep -n "all completed runs older" README.md; echo "exit=$?"` showing `exit=1` and `grep -n "offers to submit the job to Slurm" README.md; echo "exit=$?"` showing `exit=1`.
  - Observed evidence:
    ```diff
    @@ -212,3 +212,3 @@ The `pubrun` CLI (and its convenient shorthand alias `pbr`) provides a family of

    -**Selecting a run.** Any command that takes a run accepts a **recency index** (`1` = most recent run, `2` = second most recent, and so on), a run-id prefix, or a directory path, e.g. `pubrun show 1`, `pubrun res 2`, `pubrun diff 1 2`. `pubrun status` prints the index in a leading `#` column.
    +**Selecting a run.** Every command that takes a run (including `status` and `combined`) accepts four selector forms: a **recency index** (`1` = most recent run, `2` = second most recent, and so on), a run-id prefix, a unique substring of the run directory name (for example `pubrun show train-20260509`), or a direct run directory or `manifest.json` path. For example, run `pubrun show 1`, `pubrun res 2`, or `pubrun diff 1 2`; `pubrun status` prints the recency index in a leading `#` column. See [Selecting a run](https://github.com/fariello/pubrun/blob/main/docs/cli.md#selecting-a-run) for the complete selector table.

    @@ -268,4 +268,8 @@ creates an unlisted Gist of the redacted file and opens an issue linking it, or
     when small. If `gh` is not installed or authenticated, pubrun tells you how to set it up or attach the
    -file in a browser instead. On an HPC login node it offers to submit the job to Slurm and, if you accept,
    -waits for the job and then contributes from the login node. A validate-only check on the issue posts a
    +file in a browser instead. On a High-Performance Computing (HPC) login node, `pubrun` detects the batch
    +scheduler (Slurm, PBS, LSF, or SGE; override with `--scheduler`) and offers to submit the job to it.
    +For Slurm, accepting also waits for the job and then contributes from the login node; for PBS, LSF, and
    +SGE (or if a Slurm wait is interrupted), `pubrun` submits the job and exits so you can contribute the
    +written `*.redacted.json` file later with `pubrun bench --submit-file <path>`. A validate-only check on
    +the issue posts a
     pass/fail receipt. Use `--no-contribute` to never offer publishing, or `--prepare-submission` to stage
    @@ -286,3 +290,3 @@ Interactively delete old run directories. Lists candidates with age and size, th
     pubrun clean                        # Interactive: list and confirm
    -pubrun clean --older-than 7d --yes  # Non-interactive: delete all completed runs older than 7 days
    +pubrun clean --older-than 7d --yes  # Non-interactive: delete every non-running run older than 7 days
     pubrun clean --status crashed --yes # Delete all crashed runs
    ```
    ```text
    $ grep -n "all completed runs older" README.md; echo "exit=$?"
    exit=1
    $ grep -n "offers to submit the job to Slurm" README.md; echo "exit=$?"
    exit=1
    ```
  - Result: pass

- [x] V-02 validates E-02
  - Required evidence: Pasted `git diff -- README.md` hunks for each of the five statements: the auto-start line naming `[imports].mode`, `pubrun init`, and `--create-config`; the precedence item 2 without an unqualified `PUBRUN_AUTO_START`; the `meta_ref` paragraph naming the resolved configuration, the upward walk, and no environment-variable override for `[report]` keys; the redaction paragraph naming the `"[REDACTED]"` argv string; the console-capture note naming `.pubrun.toml` and `import pubrun.noauto as pubrun` and stating that `console=` after a plain `import pubrun` leaves capture off. Pasted outputs of `grep -n "from the \`.pubrun.toml\` in the current working directory" README.md; echo "exit=$?"` showing `exit=1` and `grep -n 'or via \`pubrun.start(console=' README.md; echo "exit=$?"` showing `exit=1`.
  - Observed evidence:
    ```diff
    @@ -37,3 +37,3 @@ When the script exits, `pubrun` silently writes a structured, lightweight **mani
     > [!NOTE]
    -> **Console capture**: By default, `pubrun` does NOT wrap stdout/stderr (`capture_mode = "off"`). To enable output logging, set `capture_mode = "standard"` in `.pubrun.toml` or via `pubrun.start(console={"capture_mode": "standard"})`. When enabled, your terminal output is unchanged but a timestamped copy is saved alongside the manifest. See [Configuration](https://github.com/fariello/pubrun/blob/main/docs/configuration.md) for details.
    +> **Console capture**: By default, `pubrun` does NOT wrap stdout/stderr (`capture_mode = "off"`). To enable output logging, set `capture_mode = "standard"` in `.pubrun.toml`, or use `import pubrun.noauto as pubrun` followed by `pubrun.start(console={"capture_mode": "standard"})`. Passing `console=` to `pubrun.start()` after a plain `import pubrun` leaves console capture off because the default auto import mode has already started the run. When enabled, your terminal output is unchanged, and a timestamped copy is saved alongside the manifest. See [Configuration](https://github.com/fariello/pubrun/blob/main/docs/configuration.md) for details.

    @@ -170,3 +170,3 @@ pubrun run --mode minimal -- python script.py

    -Legacy approaches still work: `PUBRUN_AUTO_START=false` and `[core].auto_start = false`.
    +Legacy approaches still work with one caveat: `PUBRUN_AUTO_START=false` disables auto-start at import time, while `[core].auto_start = false` takes effect only in a config file that does not also set `[imports].mode` (because `[imports].mode` wins within one file). Files written by `pubrun init` or `pubrun --create-config` set `[imports].mode = "auto"`, so set `[imports].mode = "noauto"` in those files instead.

    @@ -489,3 +493,3 @@ meta_ref_allowed_dirs = ["/shared/proj"]

    -Use an absolute path in `PUBRUN_META_REF` because a relative path resolves against each child's run directory, not the working directory. A path outside the run directory is refused with status `blocked_by_policy` unless `[report].meta_ref_allowed_dirs` lists its directory or `[report].allow_external_meta_ref = true`. This policy is read when `pubrun show` or `pubrun methods` runs, from the `.pubrun.toml` in the current working directory or the user config `~/.config/pubrun/config.toml`, so the setting must be visible where the report command runs.
    +Use an absolute path in `PUBRUN_META_REF` because a relative path resolves against each child's run directory, not the working directory. A path outside the run directory is refused with status `blocked_by_policy` unless `[report].meta_ref_allowed_dirs` lists its directory or `[report].allow_external_meta_ref = true`. When `pubrun show` or `pubrun methods` runs, this policy comes from the resolved configuration: the nearest `.pubrun.toml` or `.config/pubrun/config.toml` found by walking up from the current working directory (stopping at `$HOME` or `.git`, unless `PUBRUN_NO_CONFIG_WALK` is set) and the user config (`~/.config/pubrun/config.toml`), with no environment-variable override for `[report]` keys. The setting must therefore be visible where the report command runs.

    @@ -512,3 +516,3 @@ alone does **not** suppress capture; use the explicit `capture.*` keys.
     1. **API overrides**: `pubrun.start(output_dir="./runs")`
    -2. **Environment variables**: `PUBRUN_OUTPUT_DIR=/path/to/runs`, `PUBRUN_AUTO_START=false`
    +2. **Environment variables**: `PUBRUN_OUTPUT_DIR=/path/to/runs`
     3. **Local project config**: `.pubrun.toml` or `.config/pubrun/config.toml`
    @@ -528,3 +532,3 @@ See [Configuration Reference](https://github.com/fariello/pubrun/blob/main/docs/

    -`pubrun` automatically detects and redacts sensitive values (passwords, tokens, API keys, credentials) in both environment variables and CLI arguments before writing them to the manifest. Redaction is **destructive by default**: raw values are replaced with `{"representation": "redacted"}`, and no hashes are generated, to prevent brute-force attacks.
    +`pubrun` automatically detects and redacts sensitive values (passwords, tokens, API keys, credentials) in both environment variables and CLI arguments before writing them to the manifest. Redaction is **destructive by default**, with no hashes generated, to prevent brute-force attacks: sensitive environment-variable values are replaced with `{"representation": "redacted"}` (or the hashed form when `[redaction].representation = "hashed"`), whereas a sensitive command-line value is always replaced by the literal string `"[REDACTED]"` regardless of `[redaction].representation`.
    ```
    ```text
    $ grep -n 'from the `.pubrun.toml` in the current working directory' README.md; echo "exit=$?"
    exit=1
    $ grep -n 'or via `pubrun.start(console=' README.md; echo "exit=$?"
    exit=1
    ```
  - Result: pass

- [x] V-03 validates E-03
  - Required evidence: Pasted output `match` from the Methods line check in `## Required tests / validation`, and pasted output of `grep -c "zenodo.20801582 (https://github.com/fariello/pubrun)" README.md` showing `0`.
  - Observed evidence:
    ```text
    match
    $ grep -c "zenodo.20801582 (https://github.com/fariello/pubrun)" README.md; echo "exit=$?"
    0
    exit=1
    ```
  - Result: pass

- [x] V-04 validates E-04
  - Required evidence: Pasted `git diff -- CONTRIBUTING.md .github/ISSUE_TEMPLATE/bug.yml` showing step 4 naming Slurm, PBS, LSF, and SGE and distinguishing the Slurm wait-and-contribute path from PBS/LSF/SGE `--submit-file`, the placeholder `1.4.0`, and the `pubrun report-bug --no-browser` sentence. Pasted `bug.yml ok` from the issue-form YAML and field-ID check.
  - Observed evidence:
    ```diff
    diff --git a/.github/ISSUE_TEMPLATE/bug.yml b/.github/ISSUE_TEMPLATE/bug.yml
    index 4e6b23b..3b5bbd3 100644
    --- a/.github/ISSUE_TEMPLATE/bug.yml
    +++ b/.github/ISSUE_TEMPLATE/bug.yml
    @@ -39,3 +39,3 @@ body:
           label: Environment Info
    -      description: Please share your operating system, Python version, and pubrun version.
    +      description: Please share your operating system, Python version, and pubrun version. Run `pubrun report-bug --no-browser` to print these diagnostics ready to paste.
           placeholder: |
    @@ -43,3 +43,3 @@ body:
             - Python version: e.g., 3.12.3
    -        - pubrun version: e.g., 1.1.2
    +        - pubrun version: e.g., 1.4.0
         validations:
    diff --git a/CONTRIBUTING.md b/CONTRIBUTING.md
    index 6d8a10a..b879028 100644
    --- a/CONTRIBUTING.md
    +++ b/CONTRIBUTING.md
    @@ -101,3 +101,3 @@ Benchmark results help verify pubrun's overhead claims across real hardware, fil
     3. No `gh`, or prefer the browser? Use `pubrun bench --prepare-submission` to copy only the redacted file into a clean `pubrun-share/` folder, then attach that `*.redacted.json` file to the benchmark Issue Form (the command prints the link) and check the privacy box.
    -4. On an HPC login node, pubrun offers to submit the job to Slurm and, if you accept, waits for it to finish and then contributes from the login node. If the wait is interrupted, finish later with `pubrun bench --submit-file <path>`.
    +4. On a High-Performance Computing (HPC) login node, `pubrun` detects the batch scheduler (Slurm, PBS, LSF, or SGE; override with `pubrun bench --scheduler {auto,slurm,pbs,lsf,sge,local}`) and offers to submit the job to it. For Slurm, accepting waits for the job to finish and contributes from the login node. For PBS, LSF, and SGE (or if a Slurm wait is interrupted), `pubrun` submits the job and exits, and you finish later with `pubrun bench --submit-file <path>`.
    ```
    ```text
    bug.yml ok
    ```
  - Result: pass

- [x] V-05 validates E-05
  - Required evidence: Pasted `git diff -- CITATION.cff` showing only the `title` line changed, the `citation ok` line from the citation YAML and title parity check, and the pasted tail of `python3 -m pytest tests/test_cli.py -k "Citation" -q` verifying `.zenodo.json` validity, `CITATION.cff` author/license/version parity, and DOI agreement across surfaces (re-derived at execution time). Pasted dash-check `exit=1` for every edited file, heading-check `exit=1`, link-check `broken=0` on `README.md CONTRIBUTING.md`, and `python3 scripts/sanitize_paths.py --check --all; echo "exit=$?"` showing `exit=0`.
  - Observed evidence:
    ```diff
    diff --git a/CITATION.cff b/CITATION.cff
    index b08d59d..e9b6127 100644
    --- a/CITATION.cff
    +++ b/CITATION.cff
    @@ -2,3 +2,3 @@ cff-version: 1.2.0
     message: "If you use this software, please cite it using the metadata below."
    -title: "pubrun"
    +title: "pubrun: Low-friction execution provenance for Python research"
     abstract: >-
    ```
    ```text
    citation ok
    $ python3 -m pytest tests/test_cli.py -k "Citation" -q
    ....                                                                     [100%]
    4 passed, 120 deselected in 0.52s
    $ dash checks:
    README.md: exit=1
    CONTRIBUTING.md: exit=1
    .github/ISSUE_TEMPLATE/bug.yml: exit=1
    CITATION.cff: exit=1
    $ heading check:
    exit=1
    $ link check (README.md CONTRIBUTING.md):
    broken=0
    $ python3 scripts/sanitize_paths.py --check --all; echo "exit=$?"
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
4. Commit discipline: commit through `aw commit wjwssz -- README.md CONTRIBUTING.md .github/ISSUE_TEMPLATE/bug.yml CITATION.cff`. Never use `git add -A` or raw `git commit`, and never push without explicit human instruction.
5. Lifecycle transition: the plan reaches `executed/` through `aw ipd finalize wjwssz`, never a hand-run `git mv`. When a runner (`aw oc run` or `aw agy run`) drives execution, the runner finalizes; otherwise the executor runs it. Finalize only once every `E-*` is `performed`, every `V-*` is `pass`, and `aw ipd lint --phase pre-transition` reports `conforming`.
