# IPD: Tighten CI coverage and mypy gates and run whole-Set validation

- Date: 2026-11-28
- Kind: child
- Concern: testing
- Scope: whole project (pubrun)
- Scope-Paths: .github/workflows/ci.yml, pyproject.toml, CONTRIBUTING.md
- Item-Dependencies: executed:nnx2ae, executed:8h0pq4, executed:z1mzab
- Status: approved
- Readiness: go-pending-approval
- Review-Depth: standard
- Work-Kind: chore
- Priority: medium
- Set: a1128-test
- Order: 4
- Highest E allocated: 04
- Author: Antigravity
- Id: vslh3s
- Approval: 2026-11-30, recorded via aw ipd set: status set to approved

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md`, including requirement 12 (diagrams).

## Workflow history

- 2026-11-30 approved (aw set): status set to approved
- 2026-11-30 /plan-review (Antigravity / Gemini 4 Neon (High)): APPROVE WITH REVISIONS APPLIED; PR-004..PR-006
- 2026-11-29 to-review (aw set): demoted reviewed -> to-review: gemini-4-neon-low was not good enough gemini-4-neon-high said so.
- 2026-11-29 /plan-review (Antigravity): APPROVE WITH REVISIONS APPLIED; PR-001, PR-002, PR-003
- 2026-11-28 /assess testing (Antigravity): assessed; proposed 4 changes covering TEST-07 and whole-Set validation

## Goal

Tighten the GitHub Actions Continuous Integration (CI) coverage gate from 78% to 82% to lock in the current 83%+ coverage baseline, add `hatch_build.py` to `[tool.mypy].files` in `pyproject.toml`, synchronize `CONTRIBUTING.md`, and run whole-Set validation across all test, coverage, example, compatibility, path-sanitization, and type-checking gates for Set `a1128-test`.

```mermaid
flowchart TD
    E1["E-01: Raise CI --cov-fail-under to 82"] --> E4["E-04: Whole-Set pytest, coverage, extra-suites, examples, mypy"]
    E2["E-02: Add hatch_build.py to pyproject.toml mypy files"] --> E4
    E3["E-03: Sync CONTRIBUTING.md coverage gate, extra-suites, and mypy scope"] --> E4
```

## Detailed Implementation Checklist (TODO)

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: write for a modest executor that cannot hold much in its head. Each E-item is one step (one concern, about one file, executable in one focused pass) and its V-item names each unit it covers with its own check; a plan stays at about 5 E-items and 8 work Scope-Paths, else split it into more child plans (guidance, `IPD-Z603`). Accepted execution states: blocked, failed, pending, performed; terminal gate demands 'performed'.

Sibling overlap rule (applies to E-01 and E-04): pending plan `hs7ist` (Set `a1128-compat`) also edits `.github/workflows/ci.yml` (`typecheck` job, adding a `mypy --python-version 3.10` step). Read `.github/workflows/ci.yml` before editing; modify only `--cov-fail-under=78` -> `--cov-fail-under=82` in the `test` job while preserving any already-landed `typecheck` steps, and include `mypy --python-version 3.10` in E-04/V-04 if present.

### Task group 1: CI gates, contributor documentation sync, and whole-Set validation

- [ ] E-01 Raise `--cov-fail-under=78` to `--cov-fail-under=82` in `.github/workflows/ci.yml` (`test` job, `Run tests with coverage gate` step).
  - Depends on: none
  - Expected outcome: `.github/workflows/ci.yml` fails CI if total `src/` statement coverage drops below 82%, preserving compatibility with `tests/test_compatibility.py` and any sibling steps in `.github/workflows/ci.yml`.
  - Execution state: pending

- [ ] E-02 Add `"hatch_build.py"` to `[tool.mypy].files` in `pyproject.toml` (`files = ["src/pubrun", "hatch_build.py"]`).
  - Depends on: none
  - Expected outcome: Running `mypy`, `mypy --platform win32`, and `mypy --platform darwin` (and `mypy --python-version 3.10` if configured) automatically type-checks `hatch_build.py` alongside `src/pubrun` with zero errors.
  - Execution state: pending

- [ ] E-03 Update `CONTRIBUTING.md` to document the 82% CI coverage gate, align the extra-suites `pytest` command, and note `hatch_build.py` in the type-check scope.
  - Depends on: E-01, E-02
  - Expected outcome: In `CONTRIBUTING.md`: (1) replace `78%` with `82%` in the `Development setup` coverage paragraph; (2) replace the explicit three-file benchmark list (`benchmarks/test_share_safety.py benchmarks/test_pull_submissions.py benchmarks/test_benchmarks.py`) with `benchmarks/test_*.py` (matching `.github/workflows/ci.yml` and `tox.ini` so `benchmarks/test_plot.py` is included; if `tests/test_compatibility.py` is also added to that command, update the introductory sentence above it so it does not claim every listed suite lives outside `tests/`); and (3) note that the `typecheck` job checks `src/pubrun` and `hatch_build.py`. No em or en dashes (`U+2013`, `U+2014`) are introduced in user-facing prose.
  - Execution state: pending

- [ ] E-04 Execute whole-Set validation for `a1128-test` across `tests/` (with `-p randomly --cov=src --cov-fail-under=82`), extra suites (`.github/scripts/`, `benchmarks/test_*.py` including `benchmarks/test_plot.py`, `tests/test_compatibility.py`), `examples/verify_all.py`, `scripts/sanitize_paths.py --check --all`, and cross-platform `mypy` (Linux, `win32`, `darwin`, `mypy --python-version 3.10` if present in `.github/workflows/ci.yml`, and the downstream Python Enhancement Proposal (PEP) 561 `--strict --no-implicit-reexport` check).
  - Depends on: E-01, E-02, E-03
  - Expected outcome: After confirming `nnx2ae`, `8h0pq4`, and `z1mzab` reside in `.aw/records/plans/executed/`, every test suite, coverage gate (`>= 82%`), example script, path sanitizer, and type check passes with exit code 0 (skips reported honestly as skips). Record explicitly that the post-push 3-OS by Python 3.8 to 3.14 CI matrix (including the live `ubuntu-latest` Python 3.12 coverage gate) remains outstanding until a maintainer pushes.
  - Execution state: pending

## Project conventions discovered (Step 0)

- `.github/workflows/ci.yml` is structurally verified by `tests/test_compatibility.py` (both stdlib structural checks and PyYAML cross-check).
- `hatch_build.py` already passes `mypy hatch_build.py`, `mypy --platform win32 hatch_build.py`, `mypy --platform darwin hatch_build.py`, and `mypy --python-version 3.10 hatch_build.py` cleanly (`Success: no issues found in 1 source file`).
- Full-suite baseline before Set `a1128-test` (authoring context, not a V-item bar): `3404 passed` in `tests/` at **83%** coverage (`27,043 / 32,402` statements), `120 passed, 3 skipped` in extra suites, `examples/verify_all.py` exit 0, `mypy` (Linux/`win32`/`darwin` + PEP 561 strict) exit 0.
- `CONTRIBUTING.md` is user-facing documentation and must contain no em or en dashes (`AGENTS.md`).

## Findings

| ID | Severity | Remediation Risk | Persona | Evidence |
|---|---|---|---|---|
| TEST-07 | Medium | Low (Complexity) | Testing / DevOps | `.github/workflows/ci.yml` enforces `--cov-fail-under=78` despite actual coverage being 83% (~1,620 statements of unguarded regression slack), and `pyproject.toml` `[tool.mypy].files` omits `hatch_build.py`. |

## Proposed changes (ordered, validatable)

1. **`.github/workflows/ci.yml`** (`TEST-07`, Remediation Risk: Low): Change `--cov-fail-under=78` to `--cov-fail-under=82` in the `test` job's `Run tests with coverage gate` step.
2. **`pyproject.toml`** (`TEST-07`, Remediation Risk: Low): Change `[tool.mypy].files` from `["src/pubrun"]` to `["src/pubrun", "hatch_build.py"]`.
3. **`CONTRIBUTING.md`** (`TEST-07`, Remediation Risk: Low): Update the documented CI coverage floor from `78%` to `82%`, align the local extra-suites `pytest` command with `.github/workflows/ci.yml` and `tox.ini` via `benchmarks/test_*.py` (keeping the intro prose truthful if `tests/test_compatibility.py` is included), and mention `hatch_build.py` in the `typecheck` description.
4. **Whole-Set validation** (owns cross-IPD verification for orchestrator `q2nrrq`): Confirm prerequisite siblings executed, run the full validation matrix, paste actual outputs into `V-04`, and note the outstanding post-push CI matrix check.

## Deferred / out of scope (with reason)

- Raising `--cov-fail-under` above `82` before observing a live Python 3.12 CI run is intentionally left out to avoid brittle Python-version statement-counting noise; maintainers may raise it further after CI confirms the post-Set Python 3.12 percentage.
  - Carrier-Declined: intentionally deferred until a live Python 3.12 CI run confirms the post-Set coverage floor.
- `TEST-10` (subprocess `.pth` coverage injection and `pytest-xdist`) is deferred at the Set level (`q2nrrq`).
  - Carrier: q2nrrq

## Scope check

- Over-scope: none. Only CI/mypy config and contributor documentation are updated.
- Under-scope: none. Covers `TEST-07`, `CONTRIBUTING.md` sync for `benchmarks/test_plot.py` and `hatch_build.py`, and whole-Set verification for `q2nrrq`.

## Required tests / validation

Run the full validation commands in `V-01` through `V-04`, including `tests/test_compatibility.py`, full `tests/` with `-p randomly --cov=src --cov-report=term-missing --cov-fail-under=82`, `extra-suites` (confirming `benchmarks/test_plot.py` runs), `examples/verify_all.py`, `scripts/sanitize_paths.py --check --all`, and all `mypy` commands from `.github/workflows/ci.yml`. Record that the 3-OS by Python 3.8 to 3.14 CI matrix (including the live Python 3.12 coverage gate) runs only after a maintainer pushes.

## Spec / documentation sync

`CONTRIBUTING.md` is updated in `E-03` to reflect the 82% CI coverage floor, `benchmarks/test_*.py` extra-suites command, and `hatch_build.py` type-check scope. No public API or schema documentation changes.

## Open questions

None.

## Validation and cross-check (verify before reporting done)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'. Runtime-demonstration reachability rule: for each `V-*` item demanding the software be observed acting (such as a run, a dispatch, or a transition), as distinct from items demanding a diff, a file's content, or a test result, which are reachable by construction, name the code path that produces the observation or the sibling `E-*` that creates it, else the demand is UNDER-SCOPE.

- [ ] V-01 validates E-01
  - Required evidence: Paste `git diff -- .github/workflows/ci.yml` confirming `--cov-fail-under=82`, plus output of `pytest tests/test_compatibility.py -v -p randomly` showing exit code 0.
  - Observed evidence:
  - Result: pending

- [ ] V-02 validates E-02
  - Required evidence: Paste `git diff -- pyproject.toml` confirming `"hatch_build.py"` in `[tool.mypy].files`, plus pasted outputs of `mypy`, `mypy --platform win32`, and `mypy --platform darwin` (and `mypy --python-version 3.10` if present in `.github/workflows/ci.yml`) showing exit code 0 and `Success: no issues found in <N> source files` (with `<N>` re-derived at execution time, 1 more than before adding `hatch_build.py`).
  - Observed evidence:
  - Result: pending

- [ ] V-03 validates E-03
  - Required evidence: Paste `git diff -- CONTRIBUTING.md` confirming `82%`, `benchmarks/test_*.py`, and `hatch_build.py` type-check scope are documented accurately, plus a portable Python check over added lines of `git diff -- CONTRIBUTING.md` confirming zero `U+2013` or `U+2014` characters.
  - Observed evidence:
  - Result: pending

- [ ] V-04 validates E-04
  - Required evidence: Paste: (1) `ls .aw/records/plans/executed/ | grep -E "nnx2ae|8h0pq4|z1mzab"` confirming all three prerequisite siblings reached `executed`; (2) actual runner outputs (command, exit code, summary counts, skips reported honestly, and coverage percentage `>= 82%`) for `pytest tests/ -v -p randomly --cov=src --cov-report=term-missing --cov-fail-under=82`; (3) `pytest .github/scripts/ benchmarks/test_*.py tests/test_compatibility.py -v -p randomly` confirming `benchmarks/test_plot.py` ran and passed; (4) `python3 examples/verify_all.py`; (5) `python3 scripts/sanitize_paths.py --check --all`; (6) the downstream PEP 561 strict `mypy` check (`MYPYPATH=src python -m mypy --config-file /dev/null --strict --no-implicit-reexport --follow-imports=silent -c ...` from `.github/workflows/ci.yml`, plus `mypy --python-version 3.10` if present in `.github/workflows/ci.yml`); and (7) an explicit statement that the post-push 3-OS by Python 3.8 to 3.14 CI matrix check (including the live `ubuntu-latest` Python 3.12 coverage gate) remains outstanding until a maintainer pushes.
  - Observed evidence:
  - Result: pending

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

Execution contract (applies once a human approves `- Status: approved`):

1. **Open questions gate:** All open questions are resolved (there are none). Do not start until `nnx2ae`, `8h0pq4`, and `z1mzab` reach `executed` (`- Item-Dependencies:`). Apply the sibling overlap rule for `hs7ist` in `.github/workflows/ci.yml`.
2. **Scope fence:** Declared scope is the three paths in `- Scope-Paths:` (`.github/workflows/ci.yml`, `pyproject.toml`, `CONTRIBUTING.md`). If another path must be edited to complete the task correctly, make the edit and justify it with `--scope-reason` at finalization, and acknowledge any declared but unmodified path with `--scope-ack`. Stop only for a genuinely unsafe condition, such as an unresolvable concurrent-edit conflict.
3. **Honesty rule:** Paste actual runner outputs in every `V-01` through `V-04` `Observed evidence:` field; never claim tests, coverage, or type checks passed without running them, and report skipped tests as skipped.
4. **Path-scoped commits:** Commit only the paths modified by this plan via `aw commit vslh3s -- <paths>`. Never use `git add -A`, never commit unrelated files, and never push or tag without an explicit human request.
5. **Lifecycle transition:** After every `E-*` item is `performed`, every `V-*` item is `pass`, and `aw ipd lint --phase pre-transition` passes: leave terminal finalization (`aw ipd finalize`) to the runner when executing in a managed lane, or run `aw ipd finalize vslh3s` as a post-gate step when executing standalone.
