# IPD: Fix changelog link targets and stale release entries

- Date: 2026-11-30
- Kind: child
- Concern: `CHANGELOG.md` writes every release heading as a Keep a Changelog link (`## [1.4.0] - 2026-11-26`) but defines no link targets, so 16 headings render as literal bracketed text. The `[Unreleased]` section does not say that its wheel-packaged `pubrun bench` entry lifts the 1.4.0 "Requires a source checkout" limitation, omits CI changes made since `v1.4.0`, and the file uses section names Keep a Changelog does not define without saying so.
- Scope: `CHANGELOG.md`.
- Scope-Paths: CHANGELOG.md
- Item-Dependencies: none
- Status: executed
- Readiness: go-pending-approval
- Review-Depth: simple
- Work-Kind: chore
- Priority: low
- Set: a1130-docs
- Order: 7
- Highest E allocated: 04
- Author: OpenCode Claude Opus 5.5
- Id: n853vh

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md`, including requirement 12 (diagrams).

## Workflow history

- 2026-12-01 executed (aw agy run model=Gemini-4-Neon-High): aw agy run self-finalize: n853vh verified (set a1130-docs, attempt 1).
- 2026-12-01 approved (aw set): status set to approved
- 2026-12-01 /plan-review (Antigravity / Gemini 4 Neon (High)): APPROVE WITH REVISIONS APPLIED; PR-001..PR-002
- 2026-12-01 to-review (aw set): Authored from /assess documentation
- 2026-11-30 /assess documentation (OpenCode Claude Opus 5.5): assessed; proposed 4 documentation fixes for 4 verified findings in `CHANGELOG.md`.
- 2026-11-30 draft (OpenCode Claude Opus 5.5): created.

## Goal

Make `CHANGELOG.md` render its release headings as working links and make the `[Unreleased]` section a complete, accurate draft of the next release notes.

## Detailed Implementation Checklist (TODO)

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: write for a modest executor that cannot hold much in its head. Each E-item is one step (one concern, about one file, executable in one focused pass) and its V-item names each unit it covers with its own check; a plan stays at about 5 E-items and 8 work Scope-Paths, else split it into more child plans (guidance, `IPD-Z603`). Accepted execution states: blocked, failed, pending, performed; terminal gate demands 'performed'.

### Task group 1: Fix `CHANGELOG.md`

Invariant for every E-item in this plan: do not add, remove, or change any Markdown heading line (`#` to `######`) in `CHANGELOG.md`, and do not edit any released section (`## [1.4.0]` and older): a released entry records what that release said. Add no em dash (U+2014) or en dash (U+2013) to any added or edited line; `AGENTS.md` forbids them in user-facing prose.

- [x] E-01 Add link reference definitions to `CHANGELOG.md`:
  - Insert one definition per linkable heading directly above the closing `---` line that precedes the navigation footer. Use the repository Uniform Resource Locator (URL) the file's footer already uses (`https://github.com/fariello/pubrun`):
    - `[Unreleased]: https://github.com/fariello/pubrun/compare/v1.4.0...HEAD`
    - for each tagged release from `1.4.0` down to `0.3.0`: `[<ver>]: https://github.com/fariello/pubrun/compare/v<previous>...v<ver>`, where `<previous>` is the next older tagged release in `git tag --sort=-v:refname`;
    - `[0.2.0]: https://github.com/fariello/pubrun/releases/tag/v0.2.0`.
  - Add no definition for `[0.1.1]` or `[0.1.0]`: neither has a git tag (`git tag` lists `v0.2.0` through `v1.4.0` only).
  - Depends on: none
  - Expected outcome: 14 link reference definitions (one per tagged heading plus `[Unreleased]`), each naming an existing git tag.
  - Execution state: performed

- [x] E-02 Note the lifted 1.4.0 limitation in `CHANGELOG.md#[Unreleased]` (`### Added`):
  - At the end of the **Wheel-packaged `pubrun bench` runtime (`src/pubrun/_bench/`).** bullet, add: `"This lifts the 1.4.0 requirement that \`pubrun bench\` run from a source checkout."` The 1.4.0 entry (`**\`pubrun bench\` command and one-command GitHub contribution**`) says `"Requires a source checkout (benchmark tooling is not shipped in the wheel)"`, and `src/pubrun/_bench/` is absent from tag `v1.4.0` (`git ls-tree --name-only v1.4.0 src/pubrun/` lists no `_bench`).
  - Depends on: E-01
  - Expected outcome: A reader of both sections knows the newer entry supersedes the older limitation.
  - Execution state: performed

- [x] E-03 Add the missing Continuous Integration (CI) changes to `CHANGELOG.md#[Unreleased]` (`### Changed`):
  - Append to the **Packaging and test-suite hygiene.** bullet, or add one bullet after it, covering the `.github/workflows/ci.yml` and `pyproject.toml` CI gate changes made after tag `v1.4.0` that the section does not mention. Confirm each against `git diff v1.4.0 -- .github/workflows/ci.yml pyproject.toml` before writing it:
    - the coverage floor rose from 78% to 82% (`--cov-fail-under=82`; commit `d35a364`);
    - the `extra-suites` job installs `.[dev,bench]` and runs `python examples/verify_all.py`, `tests/test_compatibility.py`, and a headless `benchmarks/plot.py` smoke test;
    - the `no-tui` job runs on a Python 3.10 and 3.12 matrix and verifies the conditional `tomli` dependency on Python 3.10;
    - the `packaging` job expands to `[ubuntu-latest, windows-latest]` and verifies wheel-packaged `pubrun bench` outside a source checkout (`TestWheelNonCheckoutBench` and packaged `pubrun/_bench/` contents);
    - the `typecheck` job adds `mypy --python-version 3.10`, type-checks `hatch_build.py` (`pyproject.toml` `[tool.mypy]` `files`), and checks the six Python Enhancement Proposal 561 (PEP 561) import-mode submodules downstream with `--strict --no-implicit-reexport`.
  - Depends on: E-02
  - Expected outcome: Every CI gate added since `v1.4.0` appears in `CHANGELOG.md#[Unreleased]`.
  - Execution state: performed

- [x] E-04 State the extra section names in the `CHANGELOG.md` preamble:
  - After `"The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/)."`, add one sentence: besides the Keep a Changelog types (Added, Changed, Deprecated, Removed, Fixed, Security), some releases use Documentation, Improved, Tests, Design Decisions, and Notes sections. Do not rename any existing section heading.
  - Depends on: E-03
  - Expected outcome: The preamble accounts for every `###` section name the file uses.
  - Execution state: performed

## Project conventions discovered (Step 0)

- `AGENTS.md` forbids em and en dashes (U+2014, U+2013) in user-facing prose, which includes `CHANGELOG.md`.
- `AGENTS.md` reserves tagging and releasing to release-review Section 9; this plan creates no tag and only references existing ones.
- The `release-notes` workflow owns version bumps; this plan adds no version heading.
- No test or script under `tests/`, `scripts/`, or `.github/scripts/` reads `CHANGELOG.md` (verified statically with `grep`).
- Cite code and documentation using canonical forms: `path::Symbol`, `path#Heading text`, or `` `path` "quoted text" `` (spec Section 11.1; a line number may follow as a hint, never alone).

## Findings

| ID | Severity | Remediation Risk | Persona | Evidence | Finding |
|---|---|---|---|---|---|
| CHG-01 | Low | Low | User | `CHANGELOG.md` `"Wheel-packaged \`pubrun bench\`"` vs `CHANGELOG.md` `"Requires a source checkout"` | The newer `[Unreleased]` entry does not say it lifts the older 1.4.0 limitation. |
| CHG-02 | Low | Low | User | `CHANGELOG.md` (16 `## [...]` headings vs zero `[x]: url` definitions) | Headings render as literal brackets; tags `v0.2.0` to `v1.4.0` exist to link. |
| CHG-03 | Low | Low | Maintainer | `CHANGELOG.md` `###` headings vs Keep a Changelog 1.1.0 | Five non-standard section names (`Documentation`, `Improved`, `Tests`, `Design Decisions`, `Notes`) are used without a preamble note. |
| CHG-04 | Low | Low | Maintainer | `git diff v1.4.0 -- .github/workflows/ci.yml pyproject.toml` vs `CHANGELOG.md#[Unreleased]` | The 82% coverage floor, new `extra-suites` checks, `no-tui` matrix, `packaging` Windows/wheel-bench checks, and `typecheck` additions are missing. |

## Proposed changes (ordered, validatable)

1. Add 14 link reference definitions (E-01; Remediation Risk: Low).
2. Note the lifted source-checkout limitation (E-02; Remediation Risk: Low).
3. Add the missing CI gate changes (E-03; Remediation Risk: Low).
4. Note the five extra section names in the preamble (E-04; Remediation Risk: Low).

## Deferred / out of scope (with reason)

- Renaming non-standard section headings in released entries: Remediation Risk Low, but it rewrites released notes and changes heading anchors. Not carried; E-04 documents the names instead.
  - Carrier-Declined: Rewriting released changelog sections is a maintainer decision, not drift.

## Scope check

- Over-scope: none. Only `CHANGELOG.md` changes, and only its preamble, `[Unreleased]`, and the area above the closing `---`.
- Under-scope: none after review. Review added the `packaging` job Windows/wheel-bench CI gate to `E-03` and expanded `V-03` verification to cover all five CI additions.
- No other plan in Set `a1130-docs` declares `CHANGELOG.md`.
- Diagram (technical-writing requirement 12): not added. The edits are lines of text in one changelog file with no entity relationships, branches, loops, or lifecycle to depict.

## Required tests / validation

- Diff inspection of `CHANGELOG.md`.
- Link-definition check. It must print `missing=[] bad=[]`:

  ```sh
  python3 - <<'PY'
  import re, subprocess
  t = open("CHANGELOG.md", encoding="utf-8").read()
  heads = re.findall(r'^## \[([^\]]+)\]', t, re.M)
  defs = dict(re.findall(r'^\[([^\]]+)\]: (\S+)$', t, re.M))
  tags = set(subprocess.run(["git", "tag"], capture_output=True, text=True, check=True).stdout.split())
  missing = [h for h in heads if h not in defs and (h == "Unreleased" or "v" + h in tags)]
  bad = [h for h, u in defs.items() if not all(x in tags for x in re.findall(r'(v\d+\.\d+\.\d+)', u))]
  print(f"missing={missing} bad={bad}")
  PY
  ```

- Released-section check (run in `bash`). The command compares everything from `## [1.4.0]` to the end of the file against `HEAD`, ignoring the added `[x]: url` definitions and blank lines. It must print nothing and report `exit=0`:

  ```bash
  diff -B <(git show HEAD:CHANGELOG.md | sed -n '/^## \[1.4.0\]/,$p') <(sed -n '/^## \[1.4.0\]/,$p' CHANGELOG.md | grep -vE '^\[[^]]+\]: https://'); echo "exit=$?"
  ```

- Dash check. The command must print nothing and report `exit=1`:

  ```sh
  git diff -U0 -- CHANGELOG.md | grep '^+' | grep -v '^+++' | grep -nP '[\x{2013}\x{2014}]'; echo "exit=$?"
  ```

- Heading check. The command must print nothing and report `exit=1`:

  ```sh
  git diff -U0 -- CHANGELOG.md | grep -E '^[-+]#{1,6} '; echo "exit=$?"
  ```

- Path-leak check: `python3 scripts/sanitize_paths.py --check --all; echo "exit=$?"` reports `exit=0` (and `python3 scripts/sanitize_paths.py --check CHANGELOG.md; echo "exit=$?"` reports `exit=0`).

## Spec / documentation sync

- Pure documentation synchronization with the repository history; no runtime behavior changes.

## Open questions

None.

## Validation and cross-check (verify before reporting done)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'. Runtime-demonstration reachability rule: for each `V-*` item demanding the software be observed acting (such as a run, a dispatch, or a transition), as distinct from items demanding a diff, a file's content, or a test result, which are reachable by construction, name the code path that produces the observation or the sibling `E-*` that creates it, else the demand is UNDER-SCOPE.

- [x] V-01 validates E-01
  - Required evidence: Pasted `git diff -- CHANGELOG.md` hunk showing the 14 link reference definitions (`[Unreleased]` and `[1.4.0]` down to `[0.2.0]`, none for `0.1.1`/`0.1.0`), and pasted link-definition check output `missing=[] bad=[]`.
  - Observed evidence:
    ```diff
    @@ -489,6 +490,21 @@ The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).
     - Tests require `pytest >= 7.0` for `pythonpath` support in `pyproject.toml`.
     - `tox.ini` targets Python 3.10 and 3.11.

    +[Unreleased]: https://github.com/fariello/pubrun/compare/v1.4.0...HEAD
    +[1.4.0]: https://github.com/fariello/pubrun/compare/v1.3.1...v1.4.0
    +[1.3.1]: https://github.com/fariello/pubrun/compare/v1.3.0...v1.3.1
    +[1.3.0]: https://github.com/fariello/pubrun/compare/v1.2.0...v1.3.0
    +[1.2.0]: https://github.com/fariello/pubrun/compare/v1.1.2...v1.2.0
    +[1.1.2]: https://github.com/fariello/pubrun/compare/v1.1.1...v1.1.2
    +[1.1.1]: https://github.com/fariello/pubrun/compare/v1.1.0...v1.1.1
    +[1.1.0]: https://github.com/fariello/pubrun/compare/v1.0.3...v1.1.0
    +[1.0.3]: https://github.com/fariello/pubrun/compare/v1.0.2...v1.0.3
    +[1.0.2]: https://github.com/fariello/pubrun/compare/v1.0.1...v1.0.2
    +[1.0.1]: https://github.com/fariello/pubrun/compare/v1.0.0...v1.0.1
    +[1.0.0]: https://github.com/fariello/pubrun/compare/v0.3.0...v1.0.0
    +[0.3.0]: https://github.com/fariello/pubrun/compare/v0.2.0...v0.3.0
    +[0.2.0]: https://github.com/fariello/pubrun/releases/tag/v0.2.0
    +
     ---
    ```
    Link-definition check output:
    ```text
    missing=[] bad=[]
    ```
  - Result: pass

- [x] V-02 validates E-02
  - Required evidence: Pasted `git diff -- CHANGELOG.md` hunk for the wheel-packaged bench bullet, and pasted output of `git ls-tree --name-only v1.4.0 src/pubrun/ | grep -c _bench` showing `0`.
  - Observed evidence:
    ```diff
     ### Added
    -- **Wheel-packaged `pubrun bench` runtime (`src/pubrun/_bench/`).** The stdlib-only benchmark harness, scenarios, micro-workloads, structural share-safety validator, and HPC scheduler submit scripts (`Slurm`, `PBS`, `LSF`, `SGE`) now ship inside the wheel so `pubrun bench` works directly from a `pip install pubrun` installation in any working directory with no source checkout or extra dependencies. Default output resolves to `PUBRUN_RESULTS_DIR`, `benchmarks/results/` inside a source checkout, or `./pubrun-bench-results/` outside one.
    +- **Wheel-packaged `pubrun bench` runtime (`src/pubrun/_bench/`).** The stdlib-only benchmark harness, scenarios, micro-workloads, structural share-safety validator, and HPC scheduler submit scripts (`Slurm`, `PBS`, `LSF`, `SGE`) now ship inside the wheel so `pubrun bench` works directly from a `pip install pubrun` installation in any working directory with no source checkout or extra dependencies. Default output resolves to `PUBRUN_RESULTS_DIR`, `benchmarks/results/` inside a source checkout, or `./pubrun-bench-results/` outside one. This lifts the 1.4.0 requirement that `pubrun bench` run from a source checkout.
    ```
    `git ls-tree --name-only v1.4.0 src/pubrun/ | grep -c _bench`:
    ```text
    0
    ```
  - Result: pass

- [x] V-03 validates E-03
  - Required evidence: Pasted `git diff -- CHANGELOG.md` hunk naming `82%`, `examples/verify_all.py`, `test_compatibility.py`, headless `benchmarks/plot.py`, the `no-tui` Python 3.10/3.12 matrix with `tomli`, the `packaging` Windows and wheel `pubrun bench` checks, and the `typecheck` additions (`--python-version 3.10`, `hatch_build.py`, `--strict --no-implicit-reexport`). Pasted output of `git diff v1.4.0 -- .github/workflows/ci.yml | grep -E '^\+.*(cov-fail-under|verify_all|test_compatibility|plot\.py|python-version 3\.10|tomli|windows-latest|TestWheelNonCheckoutBench|no-implicit-reexport)'` and `git diff v1.4.0 -- pyproject.toml | grep hatch_build` supporting each.
  - Observed evidence:
    ```diff
    @@ -21,6 +21,7 @@ The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).
     - **Downstream `reconciliation.json` support across `inspect`, `show`, `clean`, and `ui`.** `pubrun inspect` (including `--last-failed`), `pubrun show` (text and `--json`, adding `effective_status` and a 7-key `reconciliation` summary), `pubrun clean`, and `pubrun ui` (adding a `RECONCILIATION` block in the General Info pane and aligning bulk prune and delete with `pubrun clean`) now read valid `reconciliation.json` sidecars read-only without mutating `manifest.json` or `.pubrun.lock` or importing `pubrun.reconcile`. Remote-locked runs may be deleted without `--force-remote-locks` only when a valid `high`-confidence sidecar has a `run_id` matching `.pubrun.lock` (or `manifest.json` when the lock omits `run_id`); `medium`-confidence and `low`-confidence sidecars, mismatched or missing `run_id` values, and unreconciled remote locks still require `--force-remote-locks`.
     - **Fail-closed run filters, remote-lock cleanup safety, and `diff` argument validation.** Invalid run filters now fail closed rather than silently matching all runs; `pubrun clean` skips runs locked by remote hostnames unless `--force-remote-locks` is explicitly passed or a valid `high`-confidence `reconciliation.json` sidecar with a matching `run_id` confirms the job ended; `pubrun diff` exits with status `2` when more than two positional run selectors are supplied; `pubrun methods` respects `[methods].format` when `--format` is omitted.
     - **Packaging and test-suite hygiene.** Included `.zenodo.json` in the source distribution, guarded checkout-only tests so `pytest tests/` runs cleanly from an unpacked sdist, removed stale root `release-notes-v1.2.0.md`, aligned `tox.ini` `[testenv:extra]` with CI `extra-suites`, and added concurrency groups to GitHub Actions workflows plus a weekly `dependency-audit` schedule.
    +- **Expanded Continuous Integration (CI) gates (`.github/workflows/ci.yml` and `pyproject.toml`).** Raised the `ubuntu-latest` Python 3.12 coverage floor from 78% to 82% (`--cov-fail-under=82`). The `extra-suites` job now installs `.[dev,bench]` and runs `tests/test_compatibility.py`, a headless `benchmarks/plot.py` smoke test, and `python examples/verify_all.py`. The `no-tui` job now runs on a Python 3.10 and 3.12 matrix and verifies the conditional `tomli` dependency on Python 3.10. The `packaging` job now runs on Linux and Windows (`ubuntu-latest` and `windows-latest`), verifies packaged `pubrun/_bench/` contents and wheel-installed `pubrun bench` execution outside a source checkout, and runs `TestWheelNonCheckoutBench`. The `typecheck` job now runs `mypy --python-version 3.10`, includes `hatch_build.py` in `pyproject.toml` `[tool.mypy]` `files`, and checks the six Python Enhancement Proposal 561 (PEP 561) import-mode submodules downstream with `--strict --no-implicit-reexport`.
    ```
    Supporting CI diff output (`git diff v1.4.0 -- .github/workflows/ci.yml | grep -E ...`):
    ```text
    +        run: pytest tests/ -v -p randomly --cov=src --cov-report=term-missing --cov-fail-under=82
    +        run: pytest .github/scripts/ benchmarks/test_*.py tests/test_compatibility.py -v -p randomly
    +      - name: Smoke test benchmarks/plot.py with headless matplotlib
    +          python benchmarks/plot.py --help
    +        run: python examples/verify_all.py
    +      - name: Verify conditional tomli dependency on Python <3.11
    +        run: python -c "import tomli"
    +        os: [ubuntu-latest, windows-latest]
    +              "plot.py" \
    +        run: python -m pytest tests/test_bench_command.py -k TestWheelNonCheckoutBench -v -rs
    +        run: mypy --python-version 3.10
    +      - name: Type-check downstream PEP 561 mode submodules (--strict --no-implicit-reexport)
    +          MYPYPATH=src python -m mypy --config-file /dev/null --strict --no-implicit-reexport --follow-imports=silent -c
    ```
    Supporting `pyproject.toml` diff output (`git diff v1.4.0 -- pyproject.toml | grep hatch_build`):
    ```text
    +files = ["src/pubrun", "hatch_build.py"]
    ```
  - Result: pass

- [x] V-04 validates E-04
  - Required evidence: Pasted `git diff -- CHANGELOG.md` hunk for the preamble sentence naming `Documentation`, `Improved`, `Tests`, `Design Decisions`, and `Notes`. Pasted released-section check `exit=0`, dash check `exit=1`, heading check `exit=1`, and `python3 scripts/sanitize_paths.py --check --all; echo "exit=$?"` showing `exit=0`.
  - Observed evidence:
    ```diff
    @@ -4,12 +4,12 @@

     All notable changes to this project will be documented in this file.

    -The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).
    +The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/). In addition to the Keep a Changelog change types (Added, Changed, Deprecated, Removed, Fixed, and Security), some releases include Documentation, Improved, Tests, Design Decisions, and Notes sections.
    ```
    Checks run after final edit:
    ```text
    # Released-section check
    exit=0
    # Dash check
    exit=1
    # Heading check
    exit=1
    # Path-leak checks
    # python3 scripts/sanitize_paths.py --check --all; echo "exit=$?"
    exit=0
    # python3 scripts/sanitize_paths.py --check CHANGELOG.md; echo "exit=$?"
    exit=0
    # Markdown link check (CHANGELOG.md)
    broken=0
    # aw sanitize --agent
    {"schema":"aw.agent/v1","kind":"result","cmd":"check-local-leaks","outcome":"clean","exit":0,"verified":true,"complete":true,"checked":1412,"findings":0,"evidence":["leak-scan"],"next":null}
    ```
  - Result: pass

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

Execution begins only after a human approves this plan (`- Status: approved`). This assessment workflow does not execute the plan.

Execution contract:
1. Precondition: wait for human approval (`- Status: approved`). No blocking open questions exist.
2. Scope declaration: `- Scope-Paths:` declares the one path this plan changes. If an out-of-scope edit proves necessary, make it and justify it at finalize (`--scope-reason <path>=<why>`); acknowledge any declared path left unmodified (`--scope-ack`).
3. Validation honesty: run every command in `## Required tests / validation` after the final edit and paste the actual output into each `V-*` item. Never claim a check passed without pasting its output.
4. Commit discipline: commit through `aw commit n853vh -- CHANGELOG.md`. Never use `git add -A` or raw `git commit`, and never push without explicit human instruction. Create no git tag.
5. Lifecycle transition: the plan reaches `executed/` through `aw ipd finalize n853vh`, never a hand-run `git mv`. When a runner (`aw oc run` or `aw agy run`) drives execution, the runner finalizes; otherwise the executor runs it. Finalize only once every `E-*` is `performed`, every `V-*` is `pass`, and `aw ipd lint --phase pre-transition` reports `conforming`.
