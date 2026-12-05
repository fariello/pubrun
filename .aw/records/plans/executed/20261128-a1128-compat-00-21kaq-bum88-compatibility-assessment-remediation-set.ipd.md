---
id: 21kaq-bum88
status: executed
---
<!-- aw-managed: metadata lives in .aw/records/meta/21kaq-bum88.jsonl; use `aw show 21kaq-bum88`; agents read .aw/AGENT_QUICKSTART.md -->
# IPD: Compatibility assessment remediation set

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md`, including requirement 12 (diagrams).

## Concern

compatibility

## Scope

Coordination of three ordered, file-disjoint child plans for Set `a1128-compat`: `23pez-nug19` (Order 01: bundle schema alignment and host-path redaction), `20sik-maj10` (Order 02: Windows and macOS capture, liveness, filesystem `WinDLL`, and `pubrun exec` resolution seams), and `69puy-fex94` (Order 03: Windows case-insensitive path keys, `pubrun report` alias parity and doc sync, Python 3.10 `mypy` compatibility and CI gate, and whole-Set validation). This orchestrator modifies no product code, tests, or documentation.

## Goal

Remediate all nine verified compatibility findings (`COMPAT-01` through `COMPAT-09`) from the `compatibility` assessment of `pubrun` across three file-disjoint child Implementation Plan Documents (IPDs). Child `23pez-nug19` aligns bundle redaction and share-safety with `schemas/manifest.schema.json`. Child `20sik-maj10` fixes five Windows and macOS capture, liveness, filesystem, and `pubrun exec` resolution seams. Child `69puy-fex94` fixes Windows case-insensitive path keys, restores Command-Line Interface (CLI) `pubrun report` alias parity with its documentation, fixes Python 3.10 `mypy` type checking locally and in Continuous Integration (CI), and runs whole-Set validation after `23pez-nug19` and `20sik-maj10` execute.

The diagram below shows how the three child plans sequence their dependencies (`23pez-nug19` and `20sik-maj10` can run in parallel before `69puy-fex94`) and feed into Order 00 orchestrator retirement (`21kaq-bum88`):

```mermaid
flowchart LR
    C1["Order 01 (23pez-nug19): Bundle schema alignment"] --> C3["Order 03 (69puy-fex94): Path keys, CLI alias, Python 3.10 mypy, and Set validation"]
    C2["Order 02 (20sik-maj10): Windows and macOS capture and exec seams"] --> C3
    C1 --> ORCH["Order 00 (21kaq-bum88): Orchestrator retirement"]
    C2 --> ORCH
    C3 --> ORCH
```

## Detailed Implementation Checklist (TODO)


> Its own E-*/V-* items were NOT performed; the runner superseded them by enforcing the ordering, the isolation and the per-child merge gate.

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Accepted execution states: blocked, failed, pending, performed; terminal gate demands 'performed'.

### Task group 1: Confirm child IPD execution

- [ ] E-01 CONFIRM 23pez-nug19 REACHED executed
  - Depends on: none
  - Expected outcome: Child plan `23pez-nug19` (Order 01) reaches `executed` in `.aw/records/plans/executed/` with all `E-*` items `performed` and all `V-*` items `pass`, confirming bundle schema-key and enum-value preservation, `invocation.executable` host-path redaction and gate enforcement, and `jsonschema` validation against `schemas/manifest.schema.json`.
  - Execution state: pending
- [ ] E-02 CONFIRM 20sik-maj10 REACHED executed
  - Depends on: none
  - Expected outcome: Child plan `20sik-maj10` (Order 02) reaches `executed` in `.aw/records/plans/executed/` with all `E-*` items `performed` and all `V-*` items `pass`, confirming Windows foreign Process Identifier (PID) CPU polling, explicit `PATHEXT` and drive-relative `pubrun exec` resolution across Python 3.8 through 3.14, confirm-only native `QueryFullProcessImageNameW` liveness checking before `wmic`, fake-honoring private cached `WinDLL` in `filesystem.py`, and `LC_ALL=C` in macOS `ResourceWatcher`.
  - Execution state: pending
- [ ] E-03 CONFIRM 69puy-fex94 REACHED executed
  - Depends on: E-01, E-02
  - Expected outcome: Child plan `69puy-fex94` (Order 03) reaches `executed` in `.aw/records/plans/executed/` with all `E-*` items `performed` and all `V-*` items `pass`, confirming Windows case-insensitive path-key lookup and deduplication (excluding remote Uniform Resource Identifiers (URIs)), `pubrun report` alias parity and documentation sync in `docs/cli.md` and `docs/functional_spec.md`, Python 3.10 `mypy` compatibility and CI gate, and whole-Set `pytest` and four-way `mypy` validation.
  - Execution state: pending

## Child IPDs, sequence, and dependencies

| Order | Id | File | What it does | Depends on |
|---|---|---|---|---|
| 01 | `23pez-nug19` | `20261128-a1128-compat-01-23pez-nug19-align-bundle-redaction-and-share-safety-with-manifest-schema.ipd.md` | Fixes `COMPAT-01`: adds the 33 missing property keys to `_SCHEMA_STRUCTURAL_KEYS` and `dataset_format`/`on_over_budget` to `_SCRUB_SKIP_KEYS`, extends `IdentityContext` and `_REQUIRED_REDACTED_MANIFEST_FIELDS` for `invocation.executable` host paths, updates `redact_manifest_for_bundle` (structural replacement of resolved paths, absolute-local-path rule for `invoked`/`container.image`, scrub-only `shebang`), and adds behavioral and `jsonschema` validation tests. | none |
| 02 | `20sik-maj10` | `20261128-a1128-compat-02-20sik-maj10-fix-windows-and-macos-capture-liveness-and-exec-resolution.ipd.md` | Fixes `COMPAT-02` through `COMPAT-06`: adds Windows foreign-PID `GetProcessTimes` CPU delta polling via `liveness._get_win_kernel32()`, explicit `PATHEXT` and `ntpath.splitdrive` `pubrun exec` resolution across Python 3.8 through 3.14, confirm-only `QueryFullProcessImageNameW` liveness matching before `wmic` plus docstring fix, fake-honoring private cached `WinDLL` in `filesystem.py`, `LC_ALL=C` in macOS `ResourceWatcher`, and behavioral seam tests. | none |
| 03 | `69puy-fex94` | `20261128-a1128-compat-03-69puy-fex94-fix-windows-path-key-casing-report-alias-parity-and-py310-my.ipd.md` | Fixes `COMPAT-07` through `COMPAT-09` and executes whole-Set verification: applies `os.path.normcase` on Windows to run-directory keys and all `file_io.py` path-keyed indexes (excluding remote URIs and preserving display casing), restores `config_extra` and `--all` on `pubrun report` and updates `docs/cli.md` and `docs/functional_spec.md`, fixes `toml_mod` redefinition under `mypy --python-version 3.10`, adds the Python 3.10 `mypy` step to CI, adds regression tests, and runs whole-Set `pytest` and four-way `mypy` validation. | `executed:23pez-nug19`, `executed:20sik-maj10` |

## Completion criteria (the whole Set is done only when)

- Bundle export and redaction preserve all 33 previously missing `schemas/manifest.schema.json` property keys and the `dataset_format`/`on_over_budget` schema-enum values, replace resolved `invocation.executable` host paths (`path`, `real_path`, `container.image_path`) and absolute local `invoked`/`container.image` values with `REDACTED` (`"<redacted>"`) while scrubbing `shebang`, bare names, relative paths, and registry references, enforce the resolved host paths in the share-safety gate, and pass `jsonschema` validation. Owner: 23pez-nug19
- Windows and macOS capture, liveness, filesystem `ctypes`, and `pubrun exec` resolution work consistently without relying solely on `wmic` (which is disabled by default or absent on current Windows releases), unguarded global `ctypes.windll`, Python 3.12-only `shutil.which` `PATHEXT` behavior, or locale-sensitive macOS `ps` parsing, while honoring test fakes and preserving the documented `.cmd`/`.bat` spawn boundary. Owner: 20sik-maj10
- Windows path-key lookup and deduplication apply case normalization across reconciliation, CLI refresh, and all `file_io.py` path-keyed indexes (excluding remote URIs and non-strings, and keeping display casing unchanged), `pubrun report` matches `pubrun show` config arguments with `docs/cli.md` and `docs/functional_spec.md` synchronized, and `mypy --python-version 3.10` passes locally and in CI. Owner: 69puy-fex94
- Full repository test suite (`pytest tests/ -v -p randomly`) and all four `mypy` checks (`mypy`, `mypy --python-version 3.10`, `mypy --platform win32`, `mypy --platform darwin`) pass on the combined tree after all three children land, with Windows-only tests honestly reported as skipped on non-Windows hosts (native Windows confirmation comes from the CI `test` matrix). Owner: 69puy-fex94

## Cross-IPD validation

- Scope-path partition: all 20 files across `23pez-nug19` (4 files), `20sik-maj10` (6 files), and `69puy-fex94` (10 files) are strictly file-disjoint, with `69puy-fex94` explicitly sequenced after `executed:23pez-nug19` and `executed:20sik-maj10`. Owner: 69puy-fex94
- Verify that changes from `23pez-nug19`, `20sik-maj10`, and `69puy-fex94` integrate cleanly with zero regressions across `pytest tests/ -v -p randomly` and all four `mypy` invocations (`mypy`, `mypy --python-version 3.10`, `mypy --platform win32`, and `mypy --platform darwin`), reporting Windows-only tests as skipped on non-Windows hosts. Owner: 69puy-fex94

## Deferred / out of scope (with reason)

- `COMPAT-10` (Low, Remediation Risk: Medium-High / Functionality): `src/pubrun/_bench/scripts/submit_bench_pbs.sh` hardcodes OpenPBS/PBS Pro resource syntax (`-l select=1:ncpus=4:mem=4gb`), which classic Torque rejects in favor of `-l nodes=1:ppn=4,mem=4gb`. Deferred because the script explicitly documents that it is a site-adaptable starting point not validated against a live Portable Batch System (PBS) or Torque cluster in CI, and guessing dialect heuristically without live cluster verification risks breaking valid OpenPBS sites.
  - Carrier-Declined: `src/pubrun/_bench/scripts/submit_bench_pbs.sh` explicitly declares itself a site-adaptable starting point with no live PBS or Torque cluster in CI, so no follow-up work is scheduled without cluster verification access.

## Scope check

- Over-scope: none. Every finding belongs strictly to the `compatibility` lens and current `pubrun` project substance, and this orchestrator modifies no product, test, or documentation files.
- Under-scope: none. All nine proposed findings (`COMPAT-01` through `COMPAT-09`), the `docs/cli.md` and `docs/functional_spec.md` sync for `pubrun report`, and whole-Set validation after the first two children complete are explicitly assigned to `23pez-nug19`, `20sik-maj10`, or `69puy-fex94`.

## Required tests / validation

This orchestrator executes no code or tests directly. Child `23pez-nug19` validates bundle share-safety, redaction, `jsonschema` conformance, and `mypy` on `src/pubrun/bundle/{share_safety,redact}.py`; child `20sik-maj10` validates Windows and macOS capture, liveness, filesystem `WinDLL`, `exec` identity tests, and platform `mypy` checks; child `69puy-fex94` validates reconciliation, file input/output (I/O) provenance, CLI alias parity, and CI-step regression tests and executes the final whole-Set validation (`pytest tests/ -v -p randomly`, `mypy`, `mypy --python-version 3.10`, `mypy --platform win32`, and `mypy --platform darwin`) after `23pez-nug19` and `20sik-maj10` are executed. Windows-only tests are reported as skipped on non-Windows executors; native Windows confirmation comes from the CI `test` matrix.

## Open questions

None. All blocking decisions are settled by existing repository contracts (`schemas/manifest.schema.json`, `pyproject.toml`, `README.md`, `docs/cli.md`, `docs/functional_spec.md`, and existing cross-platform patterns in `src/pubrun/capture/liveness.py` and `src/pubrun/roots.py`).

## Validation and cross-check (verify before reporting the Set complete)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'.

- [ ] V-01 validates E-01
  - Required evidence: Paste `ls .aw/records/plans/executed/*23pez-nug19*`, the `- Status: executed` line from the executed `23pez-nug19` plan confirming all `E-*` items `performed` and all `V-*` items `pass`, and passing `aw ipd lint --phase post-transition` output on that executed plan.
  - Observed evidence:
  - Result: pending
- [ ] V-02 validates E-02
  - Required evidence: Paste `ls .aw/records/plans/executed/*20sik-maj10*`, the `- Status: executed` line from the executed `20sik-maj10` plan confirming all `E-*` items `performed` and all `V-*` items `pass`, and passing `aw ipd lint --phase post-transition` output on that executed plan.
  - Observed evidence:
  - Result: pending
- [ ] V-03 validates E-03
  - Required evidence: Paste `ls .aw/records/plans/executed/*69puy-fex94*`, the `- Status: executed` line from the executed `69puy-fex94` plan confirming all `E-*` items `performed` and all `V-*` items `pass`, passing `aw ipd lint --phase post-transition` output on that executed plan, and the pasted whole-Set `pytest` summary and four `mypy` exit-0 lines recorded in `69puy-fex94`.
  - Observed evidence:
  - Result: pending

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

Execution contract (applies once a human approves this orchestrator and its child plans):
1. **Open questions and approval:** All open questions are resolved (zero open questions). No child plan may execute until explicit human approval is recorded (`aw ipd set approved a1128-compat --by-human`).
2. **Scope fence and execution order:** `- Scope-Paths:` declares only this orchestrator file (`.aw/records/plans/pending/20261128-a1128-compat-00-21kaq-bum88-compatibility-assessment-remediation-set.ipd.md`); this Order-0 orchestrator performs no code, test, or documentation edits. Children execute in dependency order (`23pez-nug19` and `20sik-maj10` in parallel, then `69puy-fex94`), each in an isolated worktree through the merge-and-revalidate gate. Any scope delta at manual finalization requires `--scope-reason` or `--scope-ack`; stop only for a genuinely unsafe condition such as an unresolvable concurrent-edit conflict.
3. **Validation honesty (hard requirement):** When finalized manually outside a runner, every `V-*` `Observed evidence:` field must paste actual verification command output from this workspace confirming each child plan reached `executed` and passed `aw ipd lint --phase post-transition`; never claim checks passed without running them, and report Windows-only tests skipped on another platform as skipped.
4. **Path-scoped commits and push policy:** Any manual lifecycle commit must use `aw commit` scoped strictly to this plan's files (never `git add -A`, bare `git add`, `git commit -a`, or raw `git commit`). Never push, tag, or publish.
5. **Lifecycle transition:** Under `aw oc run` or `aw agy run`, once every child (`23pez-nug19`, `20sik-maj10`, `69puy-fex94`) reaches `executed`, the runner owns retiring `21kaq-bum88` to `.aw/records/plans/executed/`. When finalized manually outside a runner, run `aw ipd lint --phase pre-transition` and then `aw ipd finalize 21kaq-bum88` only after every `E-*` item is `performed` and every `V-*` item is `pass`.
