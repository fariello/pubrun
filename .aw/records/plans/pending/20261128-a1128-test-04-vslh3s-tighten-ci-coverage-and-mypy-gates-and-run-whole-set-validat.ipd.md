# IPD: Tighten CI coverage and mypy gates and run whole-Set validation

- Date: 2026-11-28
- Kind: child
- Concern: testing
- Scope: whole project (pubrun)
- Scope-Paths: .github/workflows/ci.yml, pyproject.toml, CONTRIBUTING.md
- Item-Dependencies: executed:nnx2ae, executed:8h0pq4, executed:z1mzab
- Status: to-review
- Review-Depth: simple
- Work-Kind: chore
- Priority: medium
- Set: a1128-test
- Order: 4
- Highest E allocated: 04
- Author: Antigravity
- Id: vslh3s

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md` (`.agents/workflows/technical-writing/technical-writing.md` in a legacy-layout install), including requirement 12 (diagrams).

## Workflow history

- 2026-11-29 to-review (aw set): demoted reviewed -> to-review: gemini-4-neon-low was not good enough gemini-4-neon-high said so.
- 2026-11-29 /plan-review (Antigravity): APPROVE WITH REVISIONS APPLIED; PR-001, PR-002, PR-003
- 2026-11-28 /assess testing (Antigravity): assessed; proposed 4 changes covering TEST-07 and whole-Set validation

## Goal

Tighten the GitHub Actions CI coverage gate from 78% to 82% to lock in the current 83%+ coverage baseline, add `hatch_build.py` to `[tool.mypy].files`, synchronize `CONTRIBUTING.md`, and run whole-Set validation across all test, coverage, example, compatibility, and type-checking gates for Set `a1128-test`.

```mermaid
flowchart TD
    E1["E-01: Raise CI --cov-fail-under to 82"] --> E4["E-04: Whole-Set pytest, cov, extra-suites, examples, mypy"]
    E2["E-02: Add hatch_build.py to pyproject.toml mypy files"] --> E4
    E3["E-03: Sync CONTRIBUTING.md coverage gate and benchmark test command"] --> E4
```

## Detailed Implementation Checklist (TODO)

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: write for a modest executor that cannot hold much in its head. Each E-item is one step (one concern, about one file, executable in one focused pass) and its V-item names each unit it covers with its own check; a plan stays at about 5 E-items and 8 work Scope-Paths, else split it into more child plans (guidance, `IPD-Z603`). Accepted execution states: blocked, failed, pending, performed; terminal gate demands 'performed'.

### Task group 1: CI gates, contributor documentation sync, and whole-Set validation

- [ ] E-01 Raise `--cov-fail-under=78` to `--cov-fail-under=82` in `.github/workflows/ci.yml` (`test` job, `Run tests with coverage gate` step).
  - Depends on: none
  - Expected outcome: `.github/workflows/ci.yml` fails CI if total `src/` statement coverage drops below 82%, preserving compatibility with `tests/test_compatibility.py`.
  - Execution state: pending

- [ ] E-02 Add `"hatch_build.py"` to `[tool.mypy].files` in `pyproject.toml` (i.e. `files = ["src/pubrun", "hatch_build.py"]`).
  - Depends on: none
  - Expected outcome: Running `mypy`, `mypy --platform win32`, and `mypy --platform darwin` automatically type-checks `hatch_build.py` alongside `src/pubrun` with zero errors.
  - Execution state: pending

- [ ] E-03 Update `CONTRIBUTING.md` to document the 82% CI coverage gate (replacing `78%`) and include `benchmarks/test_plot.py` (or `benchmarks/test_*.py`) in the local extra-suites test command.
  - Depends on: E-01
  - Expected outcome: `CONTRIBUTING.md` matches `.github/workflows/ci.yml` and `tox.ini` accurately with no em or en dashes in user-facing prose.
  - Execution state: pending

- [ ] E-04 Execute whole-Set validation for `a1128-test` across `tests/` (with `-p randomly --cov=src --cov-fail-under=82`), extra suites (`.github/scripts/`, `benchmarks/test_*.py`, `tests/test_compatibility.py`), `examples/verify_all.py`, `scripts/sanitize_paths.py --check --all`, and cross-platform `mypy` (Linux, `win32`, `darwin`, and downstream PEP 561 `--strict --no-implicit-reexport`).
  - Depends on: E-01, E-02, E-03
  - Expected outcome: Every test suite, coverage gate, example script, path sanitizer, and type check passes with exit code 0 after combining Orders 01, 02, 03, and 04.
  - Execution state: pending

## Project conventions discovered (Step 0)

- `.github/workflows/ci.yml` is structurally verified by `tests/test_compatibility.py` (both stdlib structural checks and PyYAML cross-check).
- `hatch_build.py` already passes `mypy hatch_build.py` cleanly (`Success: no issues found in 1 source file`) at HEAD `6da3dff`.
- Full-suite baseline before Set `a1128-test`: `3404 passed` in `tests/` at **83%** coverage (`27,043 / 32,402` statements), `120 passed, 3 skipped` in extra suites, `examples/verify_all.py` exit 0, `mypy` (Linux/`win32`/`darwin` + PEP 561 strict) exit 0.
- `CONTRIBUTING.md` is user-facing documentation and must contain no em or en dashes (`AGENTS.md`).

## Findings

| ID | Severity | Remediation Risk | Persona | Evidence |
|---|---|---|---|---|
| TEST-07 | Medium | Low (Complexity) | Testing / DevOps | `.github/workflows/ci.yml` enforces `--cov-fail-under=78` despite actual coverage being 83% (~1,620 statements of unguarded regression slack), and `pyproject.toml` `[tool.mypy].files` omits `hatch_build.py`. |

## Proposed changes (ordered, validatable)

1. **`.github/workflows/ci.yml`** (`TEST-07`, Remediation Risk: Low): Change `--cov-fail-under=78` to `--cov-fail-under=82` in the `test` job's `Run tests with coverage gate` step.
2. **`pyproject.toml`** (`TEST-07`, Remediation Risk: Low): Change `[tool.mypy].files` from `["src/pubrun"]` to `["src/pubrun", "hatch_build.py"]`.
3. **`CONTRIBUTING.md`** (`TEST-07`, Remediation Risk: Low): Update the documented CI coverage floor from `78%` to `82%` and align the local extra-suites `pytest` command with `.github/workflows/ci.yml` and `tox.ini` so it includes `benchmarks/test_plot.py` (via `benchmarks/test_*.py`).
4. **Whole-Set validation** (owns cross-IPD verification for orchestrator `q2nrrq`): Run the full validation matrix and paste actual outputs into `V-04`.

## Deferred / out of scope (with reason)

- Raising `--cov-fail-under` above `82` before observing a live Python 3.12 CI run is intentionally left out to avoid brittle Python-version statement-counting noise; maintainers may raise it further after CI confirms the post-Set Python 3.12 percentage.
  - Carrier-Declined: intentionally deferred until a live Python 3.12 CI run confirms the post-Set coverage floor.
- `TEST-10` (subprocess `.pth` coverage injection and `pytest-xdist`) is deferred at the Set level (`q2nrrq`).
  - Carrier: q2nrrq

## Scope check

- Over-scope: none. Only CI/mypy config and contributor documentation are updated.
- Under-scope: none. Covers `TEST-07`, `CONTRIBUTING.md` sync for `benchmarks/test_plot.py`, and whole-Set verification for `q2nrrq`.

## Required tests / validation

Run the full validation commands in `V-01` through `V-04`, including `tests/test_compatibility.py`, full `tests/` with `--cov-fail-under=82`, `extra-suites`, `examples/verify_all.py`, `scripts/sanitize_paths.py --check --all`, and all four `mypy` commands from `.github/workflows/ci.yml`.

## Spec / documentation sync

`CONTRIBUTING.md` is updated in `E-03` to reflect the 82% CI coverage floor and `benchmarks/test_*.py` command. No public API or schema documentation changes.

## Open questions

None.

## Validation and cross-check (verify before reporting done)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'. Runtime-demonstration reachability rule: for each `V-*` item demanding the software be observed acting (such as a run, a dispatch, or a transition)—as distinct from items demanding a diff, a file's content, or a test result, which are reachable by construction—name the code path that produces the observation or the sibling `E-*` that creates it, else the demand is UNDER-SCOPE.

- [ ] V-01 validates E-01
  - Required evidence: Paste `git diff -- .github/workflows/ci.yml` confirming `--cov-fail-under=82`, plus output of `pytest tests/test_compatibility.py -v -p randomly` showing exit code 0.
  - Observed evidence:
  - Result: pending

- [ ] V-02 validates E-02
  - Required evidence: Paste `git diff -- pyproject.toml` confirming `"hatch_build.py"` in `[tool.mypy].files`, plus pasted outputs of `mypy`, `mypy --platform win32`, and `mypy --platform darwin` showing exit code 0 and `Success: no issues found in <N> source files` (with `<N>` re-derived at execution time, 1 more than before adding `hatch_build.py`).
  - Observed evidence:
  - Result: pending

- [ ] V-03 validates E-03
  - Required evidence: Paste `git diff -- CONTRIBUTING.md` confirming `82%` and `benchmarks/test_*.py` (or `benchmarks/test_plot.py`) are documented with no em or en dashes introduced.
  - Observed evidence:
  - Result: pending

- [ ] V-04 validates E-04
  - Required evidence: Paste actual runner outputs (command, exit code, summary counts, and coverage percentage) for: (1) `pytest tests/ -v -p randomly --cov=src --cov-report=term-missing --cov-fail-under=82`, (2) `pytest .github/scripts/ benchmarks/test_*.py tests/test_compatibility.py -v -p randomly`, (3) `python3 examples/verify_all.py`, (4) `python3 scripts/sanitize_paths.py --check --all`, and (5) the downstream PEP 561 strict `mypy` check from `.github/workflows/ci.yml`.
  - Observed evidence:
  - Result: pending

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

This plan requires explicit human approval (`Status: approved`) and zero open blocking questions before execution. Commit only the paths listed in `Scope-Paths` via `aw commit` (justifying any deviation with `--scope-reason` or `--scope-ack`), never push, paste actual runner outputs into `V-01` through `V-04`, and complete the terminal lifecycle transition into `.aw/records/plans/executed/` through `aw ipd finalize` (owned by the runner when executed in a runner lane, or by the executor when run interactively).
