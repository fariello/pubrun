---
subject: 58dix-fam85
subject_type: ipd
---
<!-- aw-managed: review metadata lives in .aw/records/meta/58dix-fam85.jsonl; use aw show 58dix-fam85; agents read .aw/AGENT_QUICKSTART.md -->
# Review findings: ipd 58dix-fam85

## Round 1

### Step P

- Checked: `.aw/records/plans/pending/20261130-reg-meta-02-58dix-fam85-export-register-metadata-and-register-seed-from-every-import.ipd.md` against `.aw/system/workflows/technical-writing/technical-writing.md` requirements 1 through 12 and `.aw/system/workflows/plan-review/steps/p-proofread.md`.
- Found: line 19 carried legacy `.agents/workflows/` fallback boilerplate; `API`, `PEP`, and `CI` were unexpanded on first prose use; bare symbol citations (`_CORE_EXPORT_NAMES`, `_load_core_exports`, `_is_mode_import`, `_is_spec_probe`) omitted `path::Symbol` anchors; `## Project conventions` omitted cross-Set overlap with `a1130-bugs` (`69wuq-teb39`); and gate clause 5 did not explicitly forbid hand-rolled `git mv` to `executed/` (`PR-002`). Diagram not required per Req 12(c) (linear export rollout with no branches/loops).

### Proofreading

#### Changes
| Location | Old text summary | New text summary | Reason |
|---|---|---|---|
| Line 19 (now line 21), `## Goal`, `E-01`, `## Project conventions`, `## Required tests`, gate clause 5 | Legacy `.agents/workflows/` parenthetical; unexpanded `API`, `PEP`, `CI`; bare symbol names; omitted `a1130-bugs` (`69wuq-teb39`) overlap; gate clause 5 omitted hand-rolled `git mv` ban | Clean technical-writing standard pointer; expanded acronyms on first prose use; standardized symbol citations to `path::Symbol`; noted `a1130-bugs` (`69wuq-teb39`) overlap on `src/pubrun/__init__.py`; added `Never hand-roll git mv to executed/.` | `p-proofread.md` Section 11.1, technical writing Reqs 1 and 11, and S7 execution contract (`PR-002`) |
| `E-01`, `E-03`, `E-04`, `## Required tests / validation`, `V-01`..`V-04` | Bare `python3 -c "import pubrun..."` would auto-start a stray `runs/` directory in repo root and could import from an outside editable install; omitted lazy PEP 562 `__getattr__` test; used `-p no:randomly`; omitted `mypy --python-version 3.10` and CI PEP 561 `--strict --no-implicit-reexport` mode-submodule check; `V-02` used brittle `grep -c == 6` bar; `V-04` omitted `<N>` re-derivation | Prefixed smoke probe with `PYTHONPATH=src PUBRUN_IMPORT_MODE=noauto`; added lazy `__getattr__` subprocess test to `E-03`; switched pytest runs to `--no-cov -p randomly`; added `mypy --python-version 3.10` and PEP 561 `--strict --no-implicit-reexport` mode-submodule check; replaced `grep -c` bar in `V-02` with `git diff` + behavioral tests; added execution-time count re-derivation in `V-04` | Prevents dirty worktree / wrong-checkout probe, exercises lazy `__getattr__`, and matches `.github/workflows/ci.yml:45-48,257-268` (`PR-001`) |

#### Issues
| ID | Location | Ambiguity | Information needed | Recommended answer | Recommendation strength |
|---|---|---|---|---|---|

### Step T

- Checked: `.aw/records/plans/pending/20261130-reg-meta-02-58dix-fam85-export-register-metadata-and-register-seed-from-every-import.ipd.md` front matter, `E-01`..`E-04`, `- Scope-Paths:` (8 paths), backlog `36joq-vun20`, and Set `reg-meta` orchestrator `29fiy-wut15` plus siblings `77xan-pok23`, `93wog-yof21`, `22giq-pif52`, `46sax-nus49`.
1. Yes. Extends the public package export surface (`__all__` from 20 to 22) across `src/pubrun/__init__.py` and all six import-mode modules (`auto`, `full`, `noauto`, `nopatch`, `noconsole`, `minimal`), relied on by downstream children `22giq-pif52`/`46sax-nus49` and PEP 561 typed consumers.
2. No. Does not touch leak-sanitizing, redaction, commit, worktree-isolation, or sandbox code.
3. No. Declares 8 `Scope-Paths` (7 uniform export lists + 1 test file), 4 E-items, and 3 task groups (`Size assessment: standard`).
4. Yes. `- Scope-Paths:` lists all 8 files (`src/pubrun/__init__.py`, `src/pubrun/auto.py`, `src/pubrun/full.py`, `src/pubrun/noauto.py`, `src/pubrun/nopatch.py`, `src/pubrun/noconsole.py`, `src/pubrun/minimal.py`, `tests/test_import_modes.py`).
5. Yes. A mistake in `src/pubrun/__init__.py` or the six mode modules can break `import pubrun`, lazy PEP 562 attribute resolution, or cold-start import isolation across every caller.

AW-TIER: complex

### Step R1

- Checked: `src/pubrun/__init__.py` (full file, lines 1-581), `src/pubrun/auto.py`, `src/pubrun/full.py`, `src/pubrun/noauto.py`, `src/pubrun/nopatch.py`, `src/pubrun/noconsole.py`, `src/pubrun/minimal.py`, `tests/test_import_modes.py` (`TestModeAliasApiParity`, `TestModePep561AndColdStart`), `tests/test_api.py` (`TestModuleExports`, `TestPublicApiRuntimeHelp`), `.github/workflows/ci.yml#typecheck`, and grep across `tests/` for `__all__` and `== 20` assertions.
- Verified: every cited file, symbol, `__all__` length (`20`), docstring header (`Public API (``__all__``, 20 symbols)`), and test class/method exists. Confirmed `tests/test_import_modes.py:1443-1444` are the only tests in `tests/` asserting `len(__all__) == 20`.

### Step R2

- Checked: `aw ipd lint --phase author --agent` (clean, exit 0, 0 findings), 1:1 E/V bijection (`E-01`..`E-04` <-> `V-01`..`V-04`, `Highest E allocated: 04`), `- Scope-Paths:` (8 paths), `- Item-Dependencies: executed:77xan-pok23`, `- From-Backlog: 36joq-vun20`, runtime-demonstration reachability (subprocess end-to-end run in E-03 creates its own run), live-artifact/count convention, CI `typecheck` parity, and S7 execution contract.
- Found: bare `python3 -c "import pubrun..."` would auto-start a stray `runs/` directory in the worktree root and could resolve an outside editable install; `E-03` lacked a lazy `__getattr__` test; `## Required tests` used `-p no:randomly` and omitted `mypy --python-version 3.10` and the CI PEP 561 `--strict --no-implicit-reexport` mode-submodule check; `V-02` used a brittle `grep -c == 6` bar (`PR-001`); and gate clause 5 omitted an explicit prohibition on hand-rolled `git mv` (`PR-002`).

### Step R3

- Checked: security and privacy across `E-01`..`E-04` (full form). Export additions introduce no trust-boundary, secret, or privilege changes; adding `PYTHONPATH=src PUBRUN_IMPORT_MODE=noauto` to the verification probe prevents writing unintended local `runs/` artifacts into the repository checkout (`PR-001`).

### Step R4

- Checked: Engineering Rubric (A correctness/data integrity, C architecture/operability, D anti-regression/domain invariants, E testing/verification, F KISS/UX, right-sizing/conceptual density, and spec/documentation sync).
- Found: missing `PYTHONPATH=src PUBRUN_IMPORT_MODE=noauto` on the root import probe, missing lazy PEP 562 `__getattr__` test, missing `-p randomly`, missing `mypy --python-version 3.10` and CI PEP 561 `--strict --no-implicit-reexport` check, and brittle `grep -c` bar in `V-02` (`PR-001`). Confirmed all six mode modules follow the identical three-place export pattern (`__all__`, `from pubrun.core import (...)`, `_pkg.*` bindings) and leave `pubrun.report` untouched as a `CallableModule`. Confirmed `## Spec / documentation sync` is truthful.

### Step R5

- Checked: all eight reviewer personas (`QA/QC`, `Testing and regression`, `UI/UX`, `Architect`, `Software engineer`, `Power user`, `Novice`, `Stakeholder`) per `.aw/system/workflows/release-review/00-run-protocol.md#Review mindset: the eight reviewer personas`.
- Findings surfaced across personas: Software Engineer caught the stray `runs/` auto-start and editable-install hazard in the bare `python3 -c "import pubrun..."` probe (`PR-001`); Testing and Regression and QA/QC caught the untested lazy `__getattr__` path, `-p no:randomly`, missing `mypy --python-version 3.10` and PEP 561 `--strict --no-implicit-reexport` check, and brittle `grep -c == 6` bar (`PR-001`); Novice caught unexpanded acronyms and bare symbol citations (`PR-002`).

### Step R6

- Checked: decomposition and splitting against `IPD-Z603` (4 E-items, 8 `Scope-Paths`, 3 task groups, `- Size assessment: standard`).
- Assessed: `58dix-fam85` is already Order 02 of Set `reg-meta` (orchestrator `29fiy-wut15`) and stays within standard size limits (the six mode modules are uniform 6-line edits). No split is needed or recommended.

### Step R7

- Checked: Set `reg-meta` orchestrator `29fiy-wut15`, reviewed prerequisite `77xan-pok23`, and downstream children `93wog-yof21`, `22giq-pif52`, `46sax-nus49`, plus cross-Set overlap with `a1130-bugs` (`69wuq-teb39`).
- Verified: `- Scope-Paths:` (8 files) are strictly disjoint from `77xan-pok23`, `93wog-yof21`, `22giq-pif52`, and `46sax-nus49` and match `29fiy-wut15`'s union; `- Item-Dependencies: executed:77xan-pok23` matches `29fiy-wut15` row 02; `E-03`'s `pubrun.noauto` end-to-end assertions match `77xan-pok23`'s manifest contract; and `E-04`'s runtime-help check validates `77xan-pok23` `E-03`'s docstrings. Cross-Set overlap with `a1130-bugs` `69wuq-teb39` on `src/pubrun/__init__.py` is in disjoint code regions.

### Step S5

- Checked: `## Open questions` (`- none.`), `## Deferred / out of scope` (`- none.`), and findings `PR-001`..`PR-002` (both Low Remediation Risk and fixed in place). Zero open questions or human decisions remain.

### Findings

| ID | Severity | Scope | Area | Evidence | Finding | Remediation Risk | Decision | Resolution |
|---|---|---|---|---|---|---|---|---|
| PR-001 | MEDIUM | UNDER-SCOPE | `r2-executability.md` / `r4-engineering.md` E Testing / `r5-personas.md` | `.aw/records/plans/pending/20261130-reg-meta-02-58dix-fam85-export-register-metadata-and-register-seed-from-every-import.ipd.md:45,58-64,103-107,127,137` (`E-01`, `E-03`, `## Required tests`, `V-02`, `V-04`) vs `tests/conftest.py:10-12`, `.github/workflows/ci.yml:45-48,257-268` | Five verification defects: (1) bare `python3 -c "import pubrun..."` in `E-01` and required test 2 auto-starts a stray `runs/` directory in the repository root and can import from an outside editable install; (2) `E-03` added no test exercising the lazy PEP 562 `__getattr__` path (`_CORE_EXPORT_NAMES` / `_load_core_exports`); (3) required tests 1 and 3 used `-p no:randomly` instead of CI's `-p randomly`; (4) required test 4 omitted `mypy --python-version 3.10` and the CI PEP 561 `--strict --no-implicit-reexport` mode-submodule check; (5) `V-02` used a brittle `grep -c == 6` bar and `V-04` lacked execution-time count re-derivation. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Prefixed the root-import probe with `PYTHONPATH=src PUBRUN_IMPORT_MODE=noauto`, added a lazy `__getattr__` subprocess test to `E-03`, switched pytest commands to `--no-cov -p randomly`, added `mypy --python-version 3.10` and the PEP 561 `--strict --no-implicit-reexport` check to required test 4, replaced `V-02`'s `grep -c` bar with `git diff` + behavioral tests, and required execution-time count re-derivation in `V-04` (recommendation strength: `very strong`). |
| PR-002 | LOW | IN-SCOPE | `p-proofread.md` / `technical-writing.md` Reqs 1, 11 / `s7-finalize.md` / `r7-cross-plan.md` | `.aw/records/plans/pending/20261130-reg-meta-02-58dix-fam85-export-register-metadata-and-register-seed-from-every-import.ipd.md:19,27-30,42,74,107,151` | Line 19 carried legacy `.agents/workflows/` boilerplate; `API`, `PEP`, and `CI` were unexpanded on first prose use; bare symbol citations omitted `path::Symbol` anchors; `## Project conventions` omitted cross-Set overlap with `a1130-bugs` (`69wuq-teb39`); and gate clause 5 did not explicitly forbid hand-rolled `git mv` to `executed/`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Cleaned line 19, expanded acronyms on first prose use, standardized symbol citations to `path::Symbol`, noted `a1130-bugs` (`69wuq-teb39`) overlap, and added `Never hand-roll git mv to executed/.` to gate clause 5 (recommendation strength: `strong`). |

### Step S6

- Checked: Round 1 made no additions or removals of `E-*`/`V-*` items and no changes to `- Scope-Paths:` or `- Item-Dependencies:`. Re-read the complete revised plan and confirmed zero stale wording (`-p no:randomly`, bare `import pubrun` probe, `grep -c == 6` bar, missing PEP 561 / Python 3.10 `mypy` checks, legacy `.agents/workflows/` boilerplate) and zero new questions or ambiguities. Ready to finalize (`Step S7`).

AW-REVIEW: DONE
