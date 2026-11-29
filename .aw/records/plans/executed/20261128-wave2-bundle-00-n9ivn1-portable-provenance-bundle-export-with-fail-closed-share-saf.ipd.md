# IPD: Portable provenance bundle export with fail-closed share-safety gate and optional RO-Crate

- Date: 2026-11-28
- Kind: orchestrator
- Concern: Backlog item `777g1f` requires adding `pubrun bundle` to export self-contained `.zip` and `.tar.gz` provenance bundles reusing `src/pubrun/capture/redaction.py`, guarded by a generalized structural share-safety gate modeled on `src/pubrun/_bench/share_safety.py` (fail-closed on any leaked home path, username, hostname, or token), with optional Research Object Crate (RO-Crate) JavaScript Object Notation for Linking Data (JSON-LD) metadata.
- Scope: Coordination of three right-sized child plans for Set `wave2-bundle`: `tni9ek` (Order 01: generalized structural share-safety gate and schema-preserving run-artifact redaction engine under `src/pubrun/bundle/`), `e2nz8u` (Order 02: portable `.zip` and `.tar.gz` bundle exporter with policy-checked `meta_ref` hydration, scrubbed tar headers, archive verifier, and optional RO-Crate 1.1 JSON-LD metadata builder), and `9po32s` (Order 03: `pubrun bundle` Command-Line Interface (CLI) subcommand in `src/pubrun/__main__.py`, documentation updates across `docs/` and `README.md`, end-to-end CLI tests, and whole-Set verification). This orchestrator modifies no product code, tests, or documentation.
- Scope-Paths: .aw/records/plans/pending/20261128-wave2-bundle-00-n9ivn1-portable-provenance-bundle-export-with-fail-closed-share-saf.ipd.md
- Item-Dependencies: executed:tni9ek, executed:e2nz8u, executed:9po32s
- Status: executed
- Readiness: go-pending-approval
- Review-Depth: orchestrator
- Coverage: pass
- Coverage-Fingerprint: d1d2c711564954c8aaa710f5acd1fd2f6277b13b3fca6430a9a778f2f1c6ad70
- Coverage-Checked: 2026-11-28 by host-default
- Short-Description: Orchestrate Set wave2-bundle delivering pubrun bundle portable provenance export with fail-closed share-safety gate and optional RO-Crate
- Work-Kind: feature
- Priority: high
- From-Backlog: 777g1f
- Set: wave2-bundle
- Order: 0
- Highest E allocated: 03
- Author: Antigravity
- Id: n9ivn1

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md` (`.agents/workflows/technical-writing/technical-writing.md` in a legacy-layout install), including requirement 12 (diagrams).

## Workflow history

- 2026-11-29 executed (aw agy run model=Gemini-4-Neon-High): RETIRED as the orchestrator rollup step of a runner Set completion, not executed by an agent: every child of Set wave2-bundle reached executed, so the runner (run run-20261128T230834Z-4181817) retired this Order-0 plan as bookkeeping. Its own E-*/V-* items were NOT performed; the runner superseded them by enforcing the ordering, the isolation and the per-child merge gate. Justifying children: tni9ek, e2nz8u, 9po32s.
- 2026-11-28 approved (aw set): status set to approved
- 2026-11-28 /plan-review (Antigravity): APPROVE WITH REVISIONS APPLIED; PR-001, PR-002, PR-003
- 2026-11-28 coverage pass (aw agy run): fingerprint d1d2c7115649, model by host-default
- 2026-11-28 to-review (aw set): Authored review-ready orchestrator plan for Set wave2-bundle from backlog item 777g1f
- 2026-11-28 coverage pass (aw agy run): fingerprint f6460e00b3aa, model by host-default
- 2026-11-28 draft (Antigravity): created.

## Goal

Deliver all requirements of backlog item `777g1f` through three ordered, right-sized child plans so users can export and verify self-contained, fail-closed share-safe `.zip` and `.tar.gz` provenance bundles with optional RO-Crate 1.1 JSON-LD metadata using `pubrun bundle`.

### Set dependency architecture

The flowchart below shows the execution order and dependency relationships across the three child plans (`tni9ek`, `e2nz8u`, `9po32s`) feeding into Order 00 orchestrator retirement (`n9ivn1`).

```mermaid
flowchart TD
    C1["01 tni9ek: Share-safety gate and bundle redaction engine"]
    C2["02 e2nz8u: Portable zip/tar.gz exporter, verifier, and RO-Crate 1.1"]
    C3["03 9po32s: pubrun bundle CLI, docs sync, and whole-Set verification"]
    ORCH["00 n9ivn1: Orchestrator retirement"]

    C1 --> C2
    C1 --> C3
    C2 --> C3
    C1 --> ORCH
    C2 --> ORCH
    C3 --> ORCH
```

## Detailed Implementation Checklist (TODO)


> Its own E-*/V-* items were NOT performed; the runner superseded them by enforcing the ordering, the isolation and the per-child merge gate.

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: write for a modest executor that cannot hold much in its head. Each E-item is one step (one concern, about one file, executable in one focused pass) and its V-item names each unit it covers with its own check; a plan stays at about 5 E-items and 8 work Scope-Paths, else split it into more child plans (guidance, `IPD-Z603`). Accepted execution states: blocked, failed, pending, performed; terminal gate demands 'performed'.

### Task group 1: Child plan execution confirmation

- [ ] E-01 CONFIRM tni9ek REACHED executed
  - Depends on: none
  - Expected outcome: `.aw/records/plans/executed/20261128-wave2-bundle-01-tni9ek-generalized-structural-share-safety-gate-and-bundle-redactio.ipd.md` exists with `- Status: executed`, all `E-*` items `performed`, and all `V-*` items `pass`.
  - Execution state: pending

- [ ] E-02 CONFIRM e2nz8u REACHED executed
  - Depends on: E-01
  - Expected outcome: `.aw/records/plans/executed/20261128-wave2-bundle-02-e2nz8u-portable-zip-tar-gz-bundle-exporter-verifier-and-optional-ro.ipd.md` exists with `- Status: executed`, all `E-*` items `performed`, and all `V-*` items `pass`.
  - Execution state: pending

- [ ] E-03 CONFIRM 9po32s REACHED executed
  - Depends on: E-01, E-02
  - Expected outcome: `.aw/records/plans/executed/20261128-wave2-bundle-03-9po32s-pubrun-bundle-cli-subcommand-documentation-sync-and-whole-se.ipd.md` exists with `- Status: executed`, all `E-*` items `performed`, and all `V-*` items `pass`.
  - Execution state: pending

## Child IPDs, sequence, and dependencies

| Order | Id | File | What it does | Depends on |
|---|---|---|---|---|
| 01 | `tni9ek` | `20261128-wave2-bundle-01-tni9ek-generalized-structural-share-safety-gate-and-bundle-redactio.ipd.md` | Build the standard-library-only `src/pubrun/bundle/share_safety.py` fail-closed structural, home-path, identity, and token validator (modeled on `src/pubrun/_bench/share_safety.py`) and `src/pubrun/bundle/redact.py` schema-preserving run-artifact redaction engine (reusing `src/pubrun/capture/redaction.py`), plus unit tests in `tests/test_bundle_share_safety.py` and `tests/test_bundle_redact.py`. | none |
| 02 | `e2nz8u` | `20261128-wave2-bundle-02-e2nz8u-portable-zip-tar-gz-bundle-exporter-verifier-and-optional-ro.ipd.md` | Build `src/pubrun/bundle/rocrate.py` (RO-Crate 1.1 JSON-LD builder and graph validator) and `src/pubrun/bundle/export.py` (self-contained `.zip`/`.tar.gz` exporter with policy-checked `meta_ref` hydration, fail-closed share-safety gate, atomic writes, scrubbed tar/gzip headers, and in-memory archive verifier), plus unit tests in `tests/test_bundle_rocrate.py` and `tests/test_bundle_export.py`. | 01 |
| 03 | `9po32s` | `20261128-wave2-bundle-03-9po32s-pubrun-bundle-cli-subcommand-documentation-sync-and-whole-se.ipd.md` | Wire `pubrun bundle` (export and `--verify`) into `src/pubrun/__main__.py`, add end-to-end CLI tests in `tests/test_bundle_cli.py`, synchronize `docs/cli.md`, `docs/architecture.md`, `docs/functional_spec.md`, and `README.md`, and execute the whole-Set test, coverage, three-platform `mypy`, packaging, and leak-sanitization suite. | 01, 02 |

## Completion criteria (the whole Set is done only when)

- `src/pubrun/bundle/share_safety.py` and `src/pubrun/bundle/redact.py` exist using Python standard-library modules, `src/pubrun/capture/redaction.py`, and lazy `src/pubrun/writer.py::_sanitize_json_value` only (zero new third-party dependencies); enforce union-normalized secret config (never narrowing defaults), fail closed on any unredacted manifest or config identity field, home/user-profile path, observed/runtime username or hostname, secret/token, half-redacted URI, unsafe dict key (using `<redacted-key>` in locations), empty-matching regex, or strict parse error without echoing raw leaked values; provide `redact_json_document_for_bundle` and `check_config_share_safe`; produce redacted manifests valid against `schemas/manifest.schema.json`; and leave `src/pubrun/_bench/share_safety.py` untouched. Owner: `tni9ek`.
- `src/pubrun/bundle/export.py` and `src/pubrun/bundle/rocrate.py` export self-contained `.zip` and `.tar.gz` provenance bundles with policy-checked `meta_ref` hydration (stripping transient `"is_hydrated"` keys, scrubbing hydration warnings, and collecting `IdentityContext` from both raw and hydrated manifests), allowlisted regular-file collection, scrubbed tar/gzip identity headers (`gzip.GzipFile(filename="", ...)` + `tarfile.open(..., mode="w", format=PAX_FORMAT)` with `uid=0`, `gid=0`, `uname=""`, `gname=""`) and deterministic `0o100644` zip modes, Secure Hash Algorithm 256 (SHA-256) `bundle_manifest.json` integrity inventory, optional conforming RO-Crate 1.1 `ro-crate-metadata.json` (covering `bundle_manifest.json` in `hasPart` plus URL and SPDX `license_id` forms), atomic output writes that leave zero files on share-safety refusal, and safe in-memory `verify_bundle` verification (rejecting traversal, symlinks, encryption, duplicate members, decompression bombs, gzip FNAME, and header/share-safety leaks). Owner: `e2nz8u`.
- `pubrun bundle` and `pubrun bundle --verify` work end-to-end in `src/pubrun/__main__.py` (updating top-level `Command groups:` under `Publish & UI:`) with single-run, multi-run, `--all` + standard filter selection, `--dir`, `-o/--output`, `--format {zip,tar.gz}`, `--ro-crate`, `--license`, `--include-logs`, `--no-events`, `--redact-literal`, `--redact-pattern` (rejecting empty-matching patterns), `--force`, strict Request for Comments (RFC) 8259 JavaScript Object Notation (JSON) `--json` output (`schema_version`, `pubrun_version`, `mode`), and `0`/`1`/`2` exit codes; `docs/cli.md`, `docs/architecture.md`, `docs/functional_spec.md`, and `README.md` document the feature with zero added Unicode em or en dashes; and all targeted tests, full `pytest` (`--cov=src --cov-fail-under=78`, plus `-p randomly` when installed), three-platform `mypy` (`linux`, `win32`, `darwin`), `scripts/sanitize_paths.py --check --all`, `tests/test_report_subpackage_integrity.py`, `benchmarks/test_share_safety.py`, untouched `src/pubrun/_bench/share_safety.py`, and wheel-packaging inclusion checks pass. Owner: `9po32s`.

## Cross-IPD validation

- Scope-path serialization: `tni9ek` (Order 01) creates `src/pubrun/bundle/__init__.py` and `e2nz8u` (Order 02, depending on `executed:tni9ek`) extends its exports; all other Scope-Paths across `tni9ek`, `e2nz8u`, and `9po32s` are strictly disjoint, verified by `9po32s` running the full combined test suite after both dependencies execute.
- `e2nz8u` verifies that `export_bundle` composes cleanly with `tni9ek` (`redact_*` + `check_bundle_members_share_safe`), produces `schemas/manifest.schema.json`-valid bundled manifests even after parent `meta_ref` hydration (with `"is_hydrated"` stripped), and fails closed with zero archive bytes written when a leak is injected.
- `9po32s` verifies end-to-end integration across `tni9ek`, `e2nz8u`, and `src/pubrun/__main__.py` via fresh-subprocess `pubrun bundle` export + `--verify` tests, `tests/test_report_subpackage_integrity.py` (all six import modes cleanly import `pubrun.bundle`), untouched `src/pubrun/_bench/share_safety.py` + `benchmarks/test_share_safety.py`, full `pytest` with coverage `>= 78%` (plus `-p randomly` when installed), three-platform `mypy` (`linux`, `win32`, `darwin`), wheel-inclusion check for `pubrun/bundle/`, modified-line doc dash check, and `scripts/sanitize_paths.py --check --all`.

## Deferred / out of scope (with reason)

- Modifying `src/pubrun/_bench/share_safety.py` is excluded because Continuous Integration (CI) benchmark intake imports it standalone by file path via `benchmarks/share_safety.py` without importing `pubrun`.
  - Carrier-Declined: Benchmark intake requires standalone file-path import of `src/pubrun/_bench/share_safety.py`.
- Archiving raw external datasets or large model artifacts referenced in `manifest.data_files` or `manifest.artifacts` is excluded; provenance bundles record metadata, cryptographic digests, and optional redacted console logs.
  - Carrier-Declined: Backlog item `777g1f` specifies portable provenance bundles, not bulk dataset archival.
- Interactive Textual User Interface (TUI) bundle export actions inside `pubrun ui` are excluded from this feature Set.
  - Carrier-Declined: Not requested by backlog item `777g1f`.
- Uniform `--json`/`--jsonl` envelope standardization across pre-existing read commands (`status`, `show`, `inspect`, `diff`, `methods`, `roots`, `res`) is handled separately.
  - Carrier: w5gpy9

## Scope check

- Over-scope: none. Every child plan maps directly to portable `.zip`/`.tar.gz` provenance bundle export, `capture/redaction.py` reuse, generalized fail-closed structural share-safety gating, and optional RO-Crate JSON-LD metadata required by backlog item `777g1f`, plus required CLI, test, and documentation integration.
- Under-scope: none. Every requirement of backlog item `777g1f` and every cross-cutting quality gate is assigned to an explicit child plan (`tni9ek`, `e2nz8u`, `9po32s`) in `## Child IPDs, sequence, and dependencies`.

## Required tests / validation

This orchestrator runs no commands directly. Each child runs its own targeted unit and 3-platform `mypy` checks during execution (`tni9ek` covering `tests/test_bundle_share_safety.py`, `tests/test_bundle_redact.py`, `tests/test_redaction.py`, `tests/test_report_subpackage_integrity.py`, `benchmarks/test_share_safety.py`; `e2nz8u` covering `tests/test_bundle_share_safety.py`, `tests/test_bundle_redact.py`, `tests/test_bundle_rocrate.py`, `tests/test_bundle_export.py`, `tests/test_hpc_hydration_e2e.py`, `tests/test_report_subpackage_integrity.py`), and child `9po32s` executes the whole-Set acceptance, packaging, and regression suite: `tests/test_bundle_*.py`, `tests/test_redaction.py`, `tests/test_hpc_hydration_e2e.py`, `tests/test_cli.py`, `tests/test_cli_negative_paths.py`, `tests/test_report_subpackage_integrity.py`, `benchmarks/test_share_safety.py`, full `pytest tests/ -m "not slow" --cov=src --cov-fail-under=78` (plus `-p randomly` when installed), three-platform `mypy` (`linux`, `win32`, `darwin`), `scripts/sanitize_paths.py --check --all`, modified-line documentation em/en dash check, untouched `src/pubrun/_bench/share_safety.py` check, and wheel-inclusion check for `pubrun/bundle/`.

## Open questions

None. All archive layout, redaction, share-safety gate, RO-Crate 1.1, CLI flag, and verification decisions are grounded in `schemas/manifest.schema.json`, `src/pubrun/capture/redaction.py`, `src/pubrun/_bench/share_safety.py`, and `src/pubrun/__main__.py`.

## Validation and cross-check (verify before reporting the Set complete)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'. Runtime-demonstration reachability rule: for each `V-*` item demanding the software be observed acting (such as a run, a dispatch, or a transition), as distinct from items demanding a diff, a file's content, or a test result (which are reachable by construction), name the code path that produces the observation or the sibling `E-*` that creates it, else the demand is UNDER-SCOPE.

- [ ] V-01 validates E-01
  - Required evidence: Pasted confirmation that `.aw/records/plans/executed/20261128-wave2-bundle-01-tni9ek-generalized-structural-share-safety-gate-and-bundle-redactio.ipd.md` exists, carries `- Status: executed`, has all `E-*` performed and all `V-*` passed, and passes `aw ipd lint --phase post-transition`.
  - Observed evidence:
  - Result: pending

- [ ] V-02 validates E-02
  - Required evidence: Pasted confirmation that `.aw/records/plans/executed/20261128-wave2-bundle-02-e2nz8u-portable-zip-tar-gz-bundle-exporter-verifier-and-optional-ro.ipd.md` exists, carries `- Status: executed`, has all `E-*` performed and all `V-*` passed, and passes `aw ipd lint --phase post-transition`.
  - Observed evidence:
  - Result: pending

- [ ] V-03 validates E-03
  - Required evidence: Pasted confirmation that `.aw/records/plans/executed/20261128-wave2-bundle-03-9po32s-pubrun-bundle-cli-subcommand-documentation-sync-and-whole-se.ipd.md` exists, carries `- Status: executed`, has all `E-*` performed and all `V-*` passed, and passes `aw ipd lint --phase post-transition`.
  - Observed evidence:
  - Result: pending

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

Execution contract (applies once approved by a human):
1. **Open questions and approval:** All open questions are resolved (zero open questions). No child plan may execute until explicit human approval is recorded (`aw ipd set approved wave2-bundle --by-human`).
2. **Scope declaration and execution order:** `- Scope-Paths:` declares only this orchestrator file (`.aw/records/plans/pending/20261128-wave2-bundle-00-n9ivn1-portable-provenance-bundle-export-with-fail-closed-share-saf.ipd.md`); this Order-0 orchestrator performs no code, test, or documentation edits. Children execute strictly in dependency order (`tni9ek` -> `e2nz8u` -> `9po32s`), each in an isolated worktree through the merge-and-revalidate gate. Any scope delta at manual finalization requires `--scope-reason` or `--scope-ack`.
3. **Validation honesty (hard requirement):** When finalized manually outside a runner, every `V-*` `Observed evidence:` field must paste actual verification command output from this workspace confirming each child plan reached `executed` and passed `aw ipd lint --phase post-transition`; never claim checks passed without running them.
4. **Commits and push policy:** Any manual lifecycle commit must use `aw commit` scoped strictly to this plan's files (never `git add -A`, bare `git add`, `git commit -a`, or raw `git commit`). Never push, tag, or publish.
5. **Lifecycle finalization:** Under `aw oc run` or `aw agy run`, once every child (`tni9ek`, `e2nz8u`, `9po32s`) reaches `executed`, the runner owns retiring `n9ivn1` to `.aw/records/plans/executed/`. When finalized manually outside a runner, run `aw ipd lint --phase pre-transition` and then `aw ipd finalize n9ivn1` only after every `E-*` item is `performed` and every `V-*` item is `pass`.
