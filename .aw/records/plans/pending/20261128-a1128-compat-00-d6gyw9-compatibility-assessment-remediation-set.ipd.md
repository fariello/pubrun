# IPD: Compatibility assessment remediation set

- Date: 2026-11-28
- Kind: orchestrator
- Concern: compatibility
- Scope: whole project (pubrun)
- Scope-Paths: src/pubrun/bundle/share_safety.py, src/pubrun/bundle/redact.py, src/pubrun/capture/resources.py, src/pubrun/capture/liveness.py, src/pubrun/capture/filesystem.py, src/pubrun/exec_wrapper/identity.py, src/pubrun/reconcile/engine.py, src/pubrun/__main__.py, src/pubrun/capture/file_io.py, src/pubrun/__init__.py, .github/workflows/ci.yml
- Item-Dependencies: executed:lmu6rh, executed:mcm1er, executed:hs7ist
- Status: to-review
- Short-Description: Coordinate compatibility fixes for bundle schema alignment, Windows/macOS capture seams, case-insensitive path keys, CLI alias parity, and Python 3.10 typecheck coverage.
- Work-Kind: bug
- Priority: high
- Set: a1128-compat
- Order: 0
- Highest E allocated: 03
- Author: Antigravity
- Id: d6gyw9

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md`, including requirement 12 (diagrams).

## Workflow history

- 2026-11-28 /assess compatibility (Antigravity): assessed; proposed 9 changes across 3 child IPDs (`lmu6rh`, `mcm1er`, `hs7ist`)

## Goal

Remediate all nine verified compatibility findings from the `compatibility` assessment of `pubrun` across three right-sized, non-overlapping child plans covering bundle schema alignment (`lmu6rh`), Windows and macOS capture and execution seams (`mcm1er`), and Windows path-key casing, CLI alias parity, and Python 3.10 static typecheck coverage (`hs7ist`).

```mermaid
flowchart LR
    C1["Order 01 (lmu6rh): Bundle schema alignment"] --> C3["Order 03 (hs7ist): Path keys, CLI alias, py310 mypy + Set validation"]
    C2["Order 02 (mcm1er): Windows/macOS capture and exec seams"] --> C3
    C3 --> ORCH["Order 00 (d6gyw9): Orchestrator retirement"]
```

## Detailed Implementation Checklist (TODO)

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Accepted execution states: blocked, failed, pending, performed; terminal gate demands 'performed'.

### Task group 1: Confirm child IPD execution

- [ ] E-01 CONFIRM lmu6rh REACHED executed
  - Depends on: none
  - Expected outcome: Child plan `lmu6rh` (Order 01) reaches `executed` in `.aw/records/plans/executed/` with passing bundle redaction, share-safety, and manifest schema conformance validation.
  - Execution state: pending
- [ ] E-02 CONFIRM mcm1er REACHED executed
  - Depends on: none
  - Expected outcome: Child plan `mcm1er` (Order 02) reaches `executed` in `.aw/records/plans/executed/` with passing Windows and macOS capture, liveness, filesystem `WinDLL`, and executable-resolution validation.
  - Execution state: pending
- [ ] E-03 CONFIRM hs7ist REACHED executed
  - Depends on: E-01, E-02
  - Expected outcome: Child plan `hs7ist` (Order 03) reaches `executed` in `.aw/records/plans/executed/` with passing Windows path-key normalization, `pubrun report` alias parity, Python 3.10 `mypy`, and whole-Set test suite validation.
  - Execution state: pending

## Child IPDs, sequence, and dependencies

| Order | Id | File | What it does | Depends on |
|---|---|---|---|---|
| 01 | `lmu6rh` | `20261128-a1128-compat-01-lmu6rh-align-bundle-redaction-and-share-safety-with-manifest-schema.ipd.md` | Fixes `COMPAT-01`: aligns `_SCHEMA_STRUCTURAL_KEYS`, `IdentityContext`, `_REQUIRED_REDACTED_MANIFEST_FIELDS`, and `redact_manifest_for_bundle` with `invocation.executable` and `directory_fingerprint` in `schemas/manifest.schema.json`. | none |
| 02 | `mcm1er` | `20261128-a1128-compat-02-mcm1er-fix-windows-and-macos-capture-liveness-and-exec-resolution.ipd.md` | Fixes `COMPAT-02` through `COMPAT-06`: adds Windows foreign-PID CPU polling, Windows `PATHEXT`/drive-relative exec resolution, native `QueryFullProcessImageNameW` liveness check before `wmic`, private cached `WinDLL` in `filesystem.py`, and `LC_ALL=C` in macOS `ResourceWatcher`. | none |
| 03 | `hs7ist` | `20261128-a1128-compat-03-hs7ist-fix-windows-path-key-casing-report-alias-parity-and-py310-my.ipd.md` | Fixes `COMPAT-07` through `COMPAT-09` and executes whole-Set verification: applies `os.path.normcase` to Windows lookup/dedup keys, restores `pubrun report` alias options, resolves `toml_mod` redefinition under `mypy --python-version 3.10`, adds the Python 3.10 `mypy` step to CI, and runs the whole-Set `pytest` and cross-platform `mypy` validation. | `executed:lmu6rh`, `executed:mcm1er` |

## Completion criteria (the whole Set is done only when)

- Bundle export and redaction preserve all `schemas/manifest.schema.json` keys for `invocation.executable` and `directory_fingerprint` and redact `invocation.executable` host paths cleanly. Owner: lmu6rh
- Windows and macOS capture, liveness, filesystem `ctypes`, and `pubrun exec` resolution behave consistently without relying solely on removed `wmic`, unguarded global `ctypes.windll`, or locale-sensitive `ps` parsing. Owner: mcm1er
- Windows path-key lookup and deduplication apply case normalization, `pubrun report` matches `pubrun show` config arguments, and `mypy --python-version 3.10` passes locally and in CI. Owner: hs7ist
- Full repository test suite (`pytest tests/ -v -p randomly`) and cross-platform `mypy` checks pass on the combined tree after all three children land. Owner: hs7ist

## Cross-IPD validation

- Verify that changes from `lmu6rh`, `mcm1er`, and `hs7ist` integrate cleanly with zero regressions across `pytest tests/ -v -p randomly`, `mypy --python-version 3.10`, `mypy --platform win32`, and `mypy --platform darwin`. Owner: hs7ist

## Deferred / out of scope (with reason)

- `COMPAT-10` (Low, Remediation Risk: Medium-High / Functionality): `src/pubrun/_bench/scripts/submit_bench_pbs.sh` hardcodes OpenPBS/PBS Pro resource syntax (`-l select=1:ncpus=4:mem=4gb`), which classic Torque rejects in favor of `-l nodes=1:ppn=4,mem=4gb`. Deferred because the script explicitly documents that it is a site-adaptable starting point not validated against a live PBS or Torque cluster in CI, and guessing dialect heuristically without live cluster verification risks breaking valid OpenPBS sites.

## Scope check

- Over-scope: none. Every finding belongs strictly to the `compatibility` lens and current `pubrun` project substance at HEAD.
- Under-scope: none. All nine proposed findings (`COMPAT-01` through `COMPAT-09`) are explicitly assigned to `lmu6rh`, `mcm1er`, or `hs7ist`, and `hs7ist` owns the whole-Set validation pass after the first two children complete.

## Required tests / validation

This orchestrator executes no code or tests directly. Child `lmu6rh` validates bundle schema conformance and redaction tests; child `mcm1er` validates Windows and macOS capture and `exec` identity tests; child `hs7ist` executes the final whole-Set validation (`pytest tests/ -v -p randomly`, `mypy`, `mypy --python-version 3.10`, `mypy --platform win32`, and `mypy --platform darwin`) after `lmu6rh` and `mcm1er` are executed.

## Open questions

None. All blocking decisions are settled by existing repository contracts (`schemas/manifest.schema.json`, `pyproject.toml`, and existing cross-platform patterns in `src/pubrun/capture/liveness.py` and `src/pubrun/roots.py`).

## Validation and cross-check (verify before reporting the Set complete)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'.

- [ ] V-01 validates E-01
  - Required evidence: Paste `ls .aw/records/plans/executed/*lmu6rh*` and the `Status: executed` line from the executed `lmu6rh` plan.
  - Observed evidence:
  - Result: pending
- [ ] V-02 validates E-02
  - Required evidence: Paste `ls .aw/records/plans/executed/*mcm1er*` and the `Status: executed` line from the executed `mcm1er` plan.
  - Observed evidence:
  - Result: pending
- [ ] V-03 validates E-03
  - Required evidence: Paste `ls .aw/records/plans/executed/*hs7ist*`, the `Status: executed` line from the executed `hs7ist` plan, and the pasted whole-Set `pytest` and `mypy` summary lines recorded in `hs7ist`.
  - Observed evidence:
  - Result: pending

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

Execution of this Set requires human approval of this orchestrator and its child plans. Each child plan executes under the repository agent execution contract (commit only changed paths through `aw commit`, paste actual test runner output, never push or tag). This orchestrator performs no code edits of its own and retires to `.aw/records/plans/executed/` once `lmu6rh`, `mcm1er`, and `hs7ist` have all reached `executed` on disk.
