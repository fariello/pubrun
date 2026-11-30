# IPD: Compatibility assessment remediation set

- Date: 2026-11-28
- Kind: orchestrator
- Concern: compatibility
- Scope: Coordination of three ordered, file-disjoint child plans for Set `a1128-compat`: `lmu6rh` (Order 01: bundle schema alignment and host-path redaction), `mcm1er` (Order 02: Windows and macOS capture, liveness, filesystem `WinDLL`, and `pubrun exec` resolution seams), and `hs7ist` (Order 03: Windows case-insensitive path keys, `pubrun report` alias parity and doc sync, Python 3.10 `mypy` compatibility and CI gate, and whole-Set validation). This orchestrator modifies no product code, tests, or documentation.
- Scope-Paths: .aw/records/plans/pending/20261128-a1128-compat-00-d6gyw9-compatibility-assessment-remediation-set.ipd.md
- Item-Dependencies: executed:lmu6rh, executed:mcm1er, executed:hs7ist
- Status: executed
- Readiness: go-pending-approval
- Review-Depth: orchestrator
- Coverage: pass
- Coverage-Fingerprint: ceb952e66246fa6f6cff2458b9609202e47f406e0d97e7d309bc976cfab0cd93
- Coverage-Checked: 2026-11-29 by host-default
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

- 2026-11-30 executed (aw agy run model=Gemini-4-Neon-High): RETIRED as the orchestrator rollup step of a runner Set completion, not executed by an agent: every child of Set a1128-compat reached executed, so the runner (run run-20261130T045423Z-3023925) retired this Order-0 plan as bookkeeping. Its own E-*/V-* items were NOT performed; the runner superseded them by enforcing the ordering, the isolation and the per-child merge gate. Justifying children: lmu6rh, mcm1er, hs7ist.
- 2026-11-30 approved (aw set): status set to approved
- 2026-11-29 /plan-review (Antigravity (Gemini 4 Neon)): APPROVE; no findings
- 2026-11-29 to-review (aw set): demoted reviewed -> to-review: gemini-4-neon-low was not good enough gemini-4-neon-high said so.
- 2026-11-29 /plan-review (Antigravity / Gemini 4 Neon): APPROVE WITH REVISIONS APPLIED; PR-001, PR-002, PR-003, PR-004, PR-005
- 2026-11-29 coverage pass (aw agy run): fingerprint ceb952e66246, model by host-default
- 2026-11-29 coverage pass (aw agy run): fingerprint 2d9bdda9f24d, model by host-default
- 2026-11-28 /assess compatibility (Antigravity): assessed; proposed 9 changes across 3 child IPDs (`lmu6rh`, `mcm1er`, `hs7ist`)

## Goal

Remediate all nine verified compatibility findings (`COMPAT-01` through `COMPAT-09`) from the `compatibility` assessment of `pubrun` across three file-disjoint child Implementation Plan Documents (IPDs). Child `lmu6rh` aligns bundle redaction and share-safety with `schemas/manifest.schema.json`. Child `mcm1er` fixes five Windows and macOS capture, liveness, filesystem, and `pubrun exec` resolution seams. Child `hs7ist` fixes Windows case-insensitive path keys, restores Command-Line Interface (CLI) `pubrun report` alias parity with its documentation, fixes Python 3.10 `mypy` type checking locally and in Continuous Integration (CI), and runs whole-Set validation after `lmu6rh` and `mcm1er` execute.

The diagram below shows how the three child plans sequence their dependencies (`lmu6rh` and `mcm1er` can run in parallel before `hs7ist`) and feed into Order 00 orchestrator retirement (`d6gyw9`):

```mermaid
flowchart LR
    C1["Order 01 (lmu6rh): Bundle schema alignment"] --> C3["Order 03 (hs7ist): Path keys, CLI alias, Python 3.10 mypy, and Set validation"]
    C2["Order 02 (mcm1er): Windows and macOS capture and exec seams"] --> C3
    C1 --> ORCH["Order 00 (d6gyw9): Orchestrator retirement"]
    C2 --> ORCH
    C3 --> ORCH
```

## Detailed Implementation Checklist (TODO)


> Its own E-*/V-* items were NOT performed; the runner superseded them by enforcing the ordering, the isolation and the per-child merge gate.

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Accepted execution states: blocked, failed, pending, performed; terminal gate demands 'performed'.

### Task group 1: Confirm child IPD execution

- [ ] E-01 CONFIRM lmu6rh REACHED executed
  - Depends on: none
  - Expected outcome: Child plan `lmu6rh` (Order 01) reaches `executed` in `.aw/records/plans/executed/` with all `E-*` items `performed` and all `V-*` items `pass`, confirming bundle schema-key and enum-value preservation, `invocation.executable` host-path redaction and gate enforcement, and `jsonschema` validation against `schemas/manifest.schema.json`.
  - Execution state: pending
- [ ] E-02 CONFIRM mcm1er REACHED executed
  - Depends on: none
  - Expected outcome: Child plan `mcm1er` (Order 02) reaches `executed` in `.aw/records/plans/executed/` with all `E-*` items `performed` and all `V-*` items `pass`, confirming Windows foreign Process Identifier (PID) CPU polling, explicit `PATHEXT` and drive-relative `pubrun exec` resolution across Python 3.8 through 3.14, confirm-only native `QueryFullProcessImageNameW` liveness checking before `wmic`, fake-honoring private cached `WinDLL` in `filesystem.py`, and `LC_ALL=C` in macOS `ResourceWatcher`.
  - Execution state: pending
- [ ] E-03 CONFIRM hs7ist REACHED executed
  - Depends on: E-01, E-02
  - Expected outcome: Child plan `hs7ist` (Order 03) reaches `executed` in `.aw/records/plans/executed/` with all `E-*` items `performed` and all `V-*` items `pass`, confirming Windows case-insensitive path-key lookup and deduplication (excluding remote Uniform Resource Identifiers (URIs)), `pubrun report` alias parity and documentation sync in `docs/cli.md` and `docs/functional_spec.md`, Python 3.10 `mypy` compatibility and CI gate, and whole-Set `pytest` and four-way `mypy` validation.
  - Execution state: pending

## Child IPDs, sequence, and dependencies

| Order | Id | File | What it does | Depends on |
|---|---|---|---|---|
| 01 | `lmu6rh` | `20261128-a1128-compat-01-lmu6rh-align-bundle-redaction-and-share-safety-with-manifest-schema.ipd.md` | Fixes `COMPAT-01`: adds the 33 missing property keys to `_SCHEMA_STRUCTURAL_KEYS` and `dataset_format`/`on_over_budget` to `_SCRUB_SKIP_KEYS`, extends `IdentityContext` and `_REQUIRED_REDACTED_MANIFEST_FIELDS` for `invocation.executable` host paths, updates `redact_manifest_for_bundle` (structural replacement of resolved paths, absolute-local-path rule for `invoked`/`container.image`, scrub-only `shebang`), and adds behavioral and `jsonschema` validation tests. | none |
| 02 | `mcm1er` | `20261128-a1128-compat-02-mcm1er-fix-windows-and-macos-capture-liveness-and-exec-resolution.ipd.md` | Fixes `COMPAT-02` through `COMPAT-06`: adds Windows foreign-PID `GetProcessTimes` CPU delta polling via `liveness._get_win_kernel32()`, explicit `PATHEXT` and `ntpath.splitdrive` `pubrun exec` resolution across Python 3.8 through 3.14, confirm-only `QueryFullProcessImageNameW` liveness matching before `wmic` plus docstring fix, fake-honoring private cached `WinDLL` in `filesystem.py`, `LC_ALL=C` in macOS `ResourceWatcher`, and behavioral seam tests. | none |
| 03 | `hs7ist` | `20261128-a1128-compat-03-hs7ist-fix-windows-path-key-casing-report-alias-parity-and-py310-my.ipd.md` | Fixes `COMPAT-07` through `COMPAT-09` and executes whole-Set verification: applies `os.path.normcase` on Windows to run-directory keys and all `file_io.py` path-keyed indexes (excluding remote URIs and preserving display casing), restores `config_extra` and `--all` on `pubrun report` and updates `docs/cli.md` and `docs/functional_spec.md`, fixes `toml_mod` redefinition under `mypy --python-version 3.10`, adds the Python 3.10 `mypy` step to CI, adds regression tests, and runs whole-Set `pytest` and four-way `mypy` validation. | `executed:lmu6rh`, `executed:mcm1er` |

## Completion criteria (the whole Set is done only when)

- Bundle export and redaction preserve all 33 previously missing `schemas/manifest.schema.json` property keys and the `dataset_format`/`on_over_budget` schema-enum values, replace resolved `invocation.executable` host paths (`path`, `real_path`, `container.image_path`) and absolute local `invoked`/`container.image` values with `REDACTED` (`"<redacted>"`) while scrubbing `shebang`, bare names, relative paths, and registry references, enforce the resolved host paths in the share-safety gate, and pass `jsonschema` validation. Owner: lmu6rh
- Windows and macOS capture, liveness, filesystem `ctypes`, and `pubrun exec` resolution work consistently without relying solely on `wmic` (which is disabled by default or absent on current Windows releases), unguarded global `ctypes.windll`, Python 3.12-only `shutil.which` `PATHEXT` behavior, or locale-sensitive macOS `ps` parsing, while honoring test fakes and preserving the documented `.cmd`/`.bat` spawn boundary. Owner: mcm1er
- Windows path-key lookup and deduplication apply case normalization across reconciliation, CLI refresh, and all `file_io.py` path-keyed indexes (excluding remote URIs and non-strings, and keeping display casing unchanged), `pubrun report` matches `pubrun show` config arguments with `docs/cli.md` and `docs/functional_spec.md` synchronized, and `mypy --python-version 3.10` passes locally and in CI. Owner: hs7ist
- Full repository test suite (`pytest tests/ -v -p randomly`) and all four `mypy` checks (`mypy`, `mypy --python-version 3.10`, `mypy --platform win32`, `mypy --platform darwin`) pass on the combined tree after all three children land, with Windows-only tests honestly reported as skipped on non-Windows hosts (native Windows confirmation comes from the CI `test` matrix). Owner: hs7ist

## Cross-IPD validation

- Scope-path partition: all 20 files across `lmu6rh` (4 files), `mcm1er` (6 files), and `hs7ist` (10 files) are strictly file-disjoint, with `hs7ist` explicitly sequenced after `executed:lmu6rh` and `executed:mcm1er`. Owner: hs7ist
- Verify that changes from `lmu6rh`, `mcm1er`, and `hs7ist` integrate cleanly with zero regressions across `pytest tests/ -v -p randomly` and all four `mypy` invocations (`mypy`, `mypy --python-version 3.10`, `mypy --platform win32`, and `mypy --platform darwin`), reporting Windows-only tests as skipped on non-Windows hosts. Owner: hs7ist

## Deferred / out of scope (with reason)

- `COMPAT-10` (Low, Remediation Risk: Medium-High / Functionality): `src/pubrun/_bench/scripts/submit_bench_pbs.sh` hardcodes OpenPBS/PBS Pro resource syntax (`-l select=1:ncpus=4:mem=4gb`), which classic Torque rejects in favor of `-l nodes=1:ppn=4,mem=4gb`. Deferred because the script explicitly documents that it is a site-adaptable starting point not validated against a live Portable Batch System (PBS) or Torque cluster in CI, and guessing dialect heuristically without live cluster verification risks breaking valid OpenPBS sites.
  - Carrier-Declined: `src/pubrun/_bench/scripts/submit_bench_pbs.sh` explicitly declares itself a site-adaptable starting point with no live PBS or Torque cluster in CI, so no follow-up work is scheduled without cluster verification access.

## Scope check

- Over-scope: none. Every finding belongs strictly to the `compatibility` lens and current `pubrun` project substance, and this orchestrator modifies no product, test, or documentation files.
- Under-scope: none. All nine proposed findings (`COMPAT-01` through `COMPAT-09`), the `docs/cli.md` and `docs/functional_spec.md` sync for `pubrun report`, and whole-Set validation after the first two children complete are explicitly assigned to `lmu6rh`, `mcm1er`, or `hs7ist`.

## Required tests / validation

This orchestrator executes no code or tests directly. Child `lmu6rh` validates bundle share-safety, redaction, `jsonschema` conformance, and `mypy` on `src/pubrun/bundle/{share_safety,redact}.py`; child `mcm1er` validates Windows and macOS capture, liveness, filesystem `WinDLL`, `exec` identity tests, and platform `mypy` checks; child `hs7ist` validates reconciliation, file input/output (I/O) provenance, CLI alias parity, and CI-step regression tests and executes the final whole-Set validation (`pytest tests/ -v -p randomly`, `mypy`, `mypy --python-version 3.10`, `mypy --platform win32`, and `mypy --platform darwin`) after `lmu6rh` and `mcm1er` are executed. Windows-only tests are reported as skipped on non-Windows executors; native Windows confirmation comes from the CI `test` matrix.

## Open questions

None. All blocking decisions are settled by existing repository contracts (`schemas/manifest.schema.json`, `pyproject.toml`, `README.md`, `docs/cli.md`, `docs/functional_spec.md`, and existing cross-platform patterns in `src/pubrun/capture/liveness.py` and `src/pubrun/roots.py`).

## Validation and cross-check (verify before reporting the Set complete)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'.

- [ ] V-01 validates E-01
  - Required evidence: Paste `ls .aw/records/plans/executed/*lmu6rh*`, the `- Status: executed` line from the executed `lmu6rh` plan confirming all `E-*` items `performed` and all `V-*` items `pass`, and passing `aw ipd lint --phase post-transition` output on that executed plan.
  - Observed evidence:
  - Result: pending
- [ ] V-02 validates E-02
  - Required evidence: Paste `ls .aw/records/plans/executed/*mcm1er*`, the `- Status: executed` line from the executed `mcm1er` plan confirming all `E-*` items `performed` and all `V-*` items `pass`, and passing `aw ipd lint --phase post-transition` output on that executed plan.
  - Observed evidence:
  - Result: pending
- [ ] V-03 validates E-03
  - Required evidence: Paste `ls .aw/records/plans/executed/*hs7ist*`, the `- Status: executed` line from the executed `hs7ist` plan confirming all `E-*` items `performed` and all `V-*` items `pass`, passing `aw ipd lint --phase post-transition` output on that executed plan, and the pasted whole-Set `pytest` summary and four `mypy` exit-0 lines recorded in `hs7ist`.
  - Observed evidence:
  - Result: pending

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

Execution contract (applies once a human approves this orchestrator and its child plans):
1. **Open questions and approval:** All open questions are resolved (zero open questions). No child plan may execute until explicit human approval is recorded (`aw ipd set approved a1128-compat --by-human`).
2. **Scope fence and execution order:** `- Scope-Paths:` declares only this orchestrator file (`.aw/records/plans/pending/20261128-a1128-compat-00-d6gyw9-compatibility-assessment-remediation-set.ipd.md`); this Order-0 orchestrator performs no code, test, or documentation edits. Children execute in dependency order (`lmu6rh` and `mcm1er` in parallel, then `hs7ist`), each in an isolated worktree through the merge-and-revalidate gate. Any scope delta at manual finalization requires `--scope-reason` or `--scope-ack`; stop only for a genuinely unsafe condition such as an unresolvable concurrent-edit conflict.
3. **Validation honesty (hard requirement):** When finalized manually outside a runner, every `V-*` `Observed evidence:` field must paste actual verification command output from this workspace confirming each child plan reached `executed` and passed `aw ipd lint --phase post-transition`; never claim checks passed without running them, and report Windows-only tests skipped on another platform as skipped.
4. **Path-scoped commits and push policy:** Any manual lifecycle commit must use `aw commit` scoped strictly to this plan's files (never `git add -A`, bare `git add`, `git commit -a`, or raw `git commit`). Never push, tag, or publish.
5. **Lifecycle transition:** Under `aw oc run` or `aw agy run`, once every child (`lmu6rh`, `mcm1er`, `hs7ist`) reaches `executed`, the runner owns retiring `d6gyw9` to `.aw/records/plans/executed/`. When finalized manually outside a runner, run `aw ipd lint --phase pre-transition` and then `aw ipd finalize d6gyw9` only after every `E-*` item is `performed` and every `V-*` item is `pass`.
