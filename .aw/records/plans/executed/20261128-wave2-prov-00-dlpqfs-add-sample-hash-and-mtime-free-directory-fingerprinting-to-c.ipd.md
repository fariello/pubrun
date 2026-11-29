# IPD: Add sample_hash and mtime-free directory fingerprinting to capture.file_io

- Date: 2026-11-28
- Kind: orchestrator
- Concern: Backlog item `r5ywsa` requires `[capture.file_io]` to support `level = "sample_hash"` and `on_over_budget = "sample_hash"` using a deterministic 3x1 mebibytes (MiB) sampled digest (`sampled_3x1mib_v1`, never stored in the full-file `sha256` field), plus bounded modification-time (`mtime`)-free directory and dataset fingerprinting (Hive Parquet, Zarr, Apache Arrow, and general directories) excluding `mtime_ns` from the content digest so cross-machine matching survives file copies.
- Scope: Coordination of four ordered, right-sized child plans for Set `wave2-prov`: `b1wbi4` (Order 01: manifest schema additions, `[capture.file_io]` config defaults, `sampled_3x1mib_v1` deterministic file hashing, and `on_over_budget = "sample_hash"` downgrade), `x7p3mx` (Order 02: Python standard-library-only bounded `mtime`-free `dir_fingerprint_v1` engine in `src/pubrun/capture/dir_fingerprint.py` and `file_io.py` directory integration), `i31cy8` (Order 03: downstream `file_evidence.py`, `diagnostics.py`, `methods.py`, and `reproducibility.py` including `inspect --preflight` and `rerun --preflight` verification plus `tests/test_reports.py`), and `c80qz6` (Order 04: documentation synchronization across `docs/configuration.md`, `docs/api.md`, `docs/cli.md`, `docs/manifest.md`, `docs/architecture.md`, and `docs/functional_spec.md` and whole-Set verification). This orchestrator modifies no product code, tests, or documentation.
- Scope-Paths: .aw/records/plans/pending/20261128-wave2-prov-00-dlpqfs-add-sample-hash-and-mtime-free-directory-fingerprinting-to-c.ipd.md
- Item-Dependencies: executed:b1wbi4, executed:x7p3mx, executed:i31cy8, executed:c80qz6
- Status: executed
- Readiness: go-pending-approval
- Review-Depth: orchestrator
- Coverage: pass
- Coverage-Fingerprint: d8d140aa02e65f1157d8cb8c2f3b3d7e93e9b3342f7c750e7f25f2d4d1df7534
- Coverage-Checked: 2026-11-28 by host-default
- Short-Description: Orchestrate Set wave2-prov delivering sampled_3x1mib_v1 hashing, on_over_budget downgrade, and mtime-free directory fingerprinting
- Work-Kind: feature
- Priority: high
- From-Backlog: r5ywsa
- Set: wave2-prov
- Order: 0
- Highest E allocated: 04
- Author: Antigravity
- Id: dlpqfs

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md` (`.agents/workflows/technical-writing/technical-writing.md` in a legacy-layout install), including requirement 12 (diagrams).

## Workflow history

- 2026-11-29 executed (aw agy run model=Gemini-4-Neon-High): RETIRED as the orchestrator rollup step of a runner Set completion, not executed by an agent: every child of Set wave2-prov reached executed, so the runner (run run-20261128T230821Z-4181400) retired this Order-0 plan as bookkeeping. Its own E-*/V-* items were NOT performed; the runner superseded them by enforcing the ordering, the isolation and the per-child merge gate. Justifying children: b1wbi4, x7p3mx, i31cy8, c80qz6.
- 2026-11-28 approved (aw set): status set to approved
- 2026-11-28 /plan-review (Antigravity): APPROVE WITH REVISIONS APPLIED; PR-001, PR-002, PR-003
- 2026-11-28 coverage pass (aw agy run): fingerprint d8d140aa02e6, model by host-default
- 2026-11-28 to-review (aw set): Authored review-ready orchestrator plan for Set wave2-prov from backlog item r5ywsa
- 2026-11-28 coverage pass (aw agy run): fingerprint 84be56f02089, model by host-default
- 2026-11-28 draft (Antigravity): created.

## Goal

Deliver all requirements of backlog item `r5ywsa` through four ordered, right-sized child plans so `[capture.file_io]` supports deterministic `sampled_3x1mib_v1` file hashing (`level = "sample_hash"` and `on_over_budget = "sample_hash"`), bounded mtime-free `dir_fingerprint_v1` dataset fingerprinting (Hive Parquet, Zarr, Arrow, and general directories), full downstream report and preflight verification, and synchronized documentation.

### Set dependency architecture

The diagram below shows how the four child plans (`b1wbi4`, `x7p3mx`, `i31cy8`, `c80qz6`) sequence their dependencies and feed into Order 00 orchestrator retirement (`dlpqfs`).

```mermaid
flowchart TD
    C1["01 b1wbi4: Schema, config, sampled_3x1mib_v1, and on_over_budget downgrade"]
    C2["02 x7p3mx: Bounded mtime-free dir_fingerprint_v1 and file_io dispatch"]
    C3["03 i31cy8: Downstream show, inspect, methods, and rerun preflight support"]
    C4["04 c80qz6: Documentation sync and whole-Set verification"]
    ORCH["00 dlpqfs: Orchestrator retirement"]

    C1 --> C2
    C1 --> C3
    C2 --> C3
    C1 --> C4
    C2 --> C4
    C3 --> C4
    C1 --> ORCH
    C2 --> ORCH
    C3 --> ORCH
    C4 --> ORCH
```

## Detailed Implementation Checklist (TODO)


> Its own E-*/V-* items were NOT performed; the runner superseded them by enforcing the ordering, the isolation and the per-child merge gate.

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: write for a modest executor that cannot hold much in its head. Each E-item is one step (one concern, about one file, executable in one focused pass) and its V-item names each unit it covers with its own check; a plan stays at about 5 E-items and 8 work Scope-Paths, else split it into more child plans (guidance, `IPD-Z603`). Accepted execution states: blocked, failed, pending, performed; terminal gate demands 'performed'.

### Task group 1: Child plan execution confirmation

- [ ] E-01 CONFIRM b1wbi4 REACHED executed
  - Depends on: none
  - Expected outcome: `.aw/records/plans/executed/20261128-wave2-prov-01-b1wbi4-schema-configuration-and-sampled-3x1mib-v1-file-hashing-with.ipd.md` exists with `- Status: executed`, all `E-*` items `performed`, and all `V-*` items `pass`.
  - Execution state: pending

- [ ] E-02 CONFIRM x7p3mx REACHED executed
  - Depends on: E-01
  - Expected outcome: `.aw/records/plans/executed/20261128-wave2-prov-02-x7p3mx-bounded-mtime-free-directory-and-dataset-fingerprinting-for.ipd.md` exists with `- Status: executed`, all `E-*` items `performed`, and all `V-*` items `pass`.
  - Execution state: pending

- [ ] E-03 CONFIRM i31cy8 REACHED executed
  - Depends on: E-01, E-02
  - Expected outcome: `.aw/records/plans/executed/20261128-wave2-prov-03-i31cy8-downstream-show-inspect-methods-and-rerun-preflight-support.ipd.md` exists with `- Status: executed`, all `E-*` items `performed`, and all `V-*` items `pass`.
  - Execution state: pending

- [ ] E-04 CONFIRM c80qz6 REACHED executed
  - Depends on: E-01, E-02, E-03
  - Expected outcome: `.aw/records/plans/executed/20261128-wave2-prov-04-c80qz6-documentation-synchronization-and-whole-set-verification-for.ipd.md` exists with `- Status: executed`, all `E-*` items `performed`, and all `V-*` items `pass`.
  - Execution state: pending

## Child IPDs, sequence, and dependencies

| Order | Id | File | What it does | Depends on |
|---|---|---|---|---|
| 01 | `b1wbi4` | `20261128-wave2-prov-01-b1wbi4-schema-configuration-and-sampled-3x1mib-v1-file-hashing-with.ipd.md` | Extend `schemas/manifest.schema.json`, `src/pubrun/resources/default.toml`, `src/pubrun/core.py`, and `src/pubrun/capture/file_io.py` with `level = "sample_hash"`, `on_over_budget = "sample_hash"`, and deterministic `sampled_3x1mib_v1` file hashing (never stored in `sha256`), plus behavioral and schema tests in `tests/test_sample_hash.py` and `tests/test_manifest_schema.py`. | none |
| 02 | `x7p3mx` | `20261128-wave2-prov-02-x7p3mx-bounded-mtime-free-directory-and-dataset-fingerprinting-for.ipd.md` | Build the Python standard-library-only `src/pubrun/capture/dir_fingerprint.py` engine for bounded `mtime`-free `dir_fingerprint_v1` fingerprinting across Hive Parquet, Parquet, Zarr (v2/v3), Arrow, and general directories, wire lazy dispatch and `verify_digest=True` in `src/pubrun/capture/file_io.py`, add tests in `tests/test_dir_fingerprint.py`, and update `tests/test_file_registration.py`. | 01 |
| 03 | `i31cy8` | `20261128-wave2-prov-03-i31cy8-downstream-show-inspect-methods-and-rerun-preflight-support.ipd.md` | Support `"sampled"` / `"sampled_content"` classification, badges, dataset-format annotations, honest Markdown/LaTeX single-run and multi-run methods notes, `file_provenance_sampled_only` assessment findings, and `inspect --preflight` / `rerun --preflight` verification for `sampled_3x1mib_v1` and `dir_fingerprint_v1` across `src/pubrun/report/{file_evidence,diagnostics,methods,reproducibility}.py`, `tests/test_sample_hash_and_dir_consumers.py`, and `tests/test_reports.py`. | 01, 02 |
| 04 | `c80qz6` | `20261128-wave2-prov-04-c80qz6-documentation-synchronization-and-whole-set-verification-for.ipd.md` | Synchronize `docs/configuration.md`, `docs/api.md`, `docs/cli.md`, `docs/manifest.md`, `docs/architecture.md`, and `docs/functional_spec.md` with zero added Unicode em or en dashes, verify `scripts/sanitize_paths.py --check --all`, and run the whole-Set `pytest` (`--cov=src --cov-fail-under=78`, plus `-p randomly`), three-platform `mypy`, isolated lazy-import, and wheel-packaging gates. | 01, 02, 03 |

## Completion criteria (the whole Set is done only when)

- `schemas/manifest.schema.json`, `src/pubrun/resources/default.toml`, `src/pubrun/core.py`, and `src/pubrun/capture/file_io.py` support `level = "sample_hash"`, `on_over_budget = "sample_hash"` (without double-counting `files_skipped_over_budget`), `verify_digest=True` for `sampled_3x1mib_v1`, and regular-file-only sampled deduplication (excluding directory records) with deterministic 3x1 MiB `sampled_3x1mib_v1` digests that never populate the full-file `sha256` field, keep `on_over_budget = "skip"` as the backward-compatible default, keep `pubrun.capture.file_io` lazily imported, and pass `tests/test_sample_hash.py`, `tests/test_manifest_schema.py`, existing file-provenance/import-mode suites, and three-platform `mypy`. Owner: `b1wbi4`.
- `src/pubrun/capture/dir_fingerprint.py` and `src/pubrun/capture/file_io.py` provide bounded, deterministic, `mtime`-free `dir_fingerprint_v1` directory and dataset fingerprinting (with injective length-prefixed framing, `DirectoryFingerprintConfig.from_bounds()`, and `verify_digest=True` at any level) for Hive Parquet, Parquet, Zarr (v2 and v3), Apache Arrow, and general directories (excluding `mtime_ns`, inode, device, and absolute root paths so cross-machine file copies produce identical digests, never populating `sha256`, and safely handling symlink loops, unreadable subdirectories, and First-In, First-Out named pipes (FIFOs)), passing `tests/test_dir_fingerprint.py`, updated `tests/test_file_registration.py`, fresh-subprocess lazy-import isolation, and three-platform `mypy`. Owner: `x7p3mx`.
- `src/pubrun/report/file_evidence.py`, `src/pubrun/report/diagnostics.py`, `src/pubrun/report/methods.py`, and `src/pubrun/report/reproducibility.py` classify, display (without `Colors.DIM`, with inline sanitization), summarize (including `generate_report_multi`), assess (`file_provenance_sampled_only` with accurate category summaries), and locally preflight-verify (`inspect --preflight` and `rerun --preflight`) both `sampled_3x1mib_v1` files (even above `max_hash_bytes`) and `dir_fingerprint_v1` directory copies (even after `mtime` shifts and with `None`-safe bounds fallback), passing `tests/test_sample_hash_and_dir_consumers.py`, updated `tests/test_reports.py`, existing report/reproducibility suites, and three-platform `mypy`. Owner: `i31cy8`.
- `docs/configuration.md`, `docs/api.md`, `docs/cli.md`, `docs/manifest.md`, `docs/architecture.md`, and `docs/functional_spec.md` accurately document all new `[capture.file_io]` settings, algorithms, manifest fields, `file_provenance_sampled_only`, and preflight verification with zero added Unicode em or en dashes; `scripts/sanitize_paths.py --check --all`, all 14 targeted Set/regression suites, full `pytest` (`--cov=src --cov-fail-under=78`, plus `-p randomly` when installed), three-platform `mypy` (`linux`, `win32`, `darwin`), isolated fresh-subprocess lazy-import checks, and wheel-inclusion checks (`pyproject.toml` wheel paths plus live temporary-directory wheel build when `hatchling`/network is available) all pass. Owner: `c80qz6`.

## Cross-IPD validation

- Scope-path serialization: `b1wbi4` (Order 01) adds schema, config defaults, and `sampled_3x1mib_v1` in `src/pubrun/capture/file_io.py`, and `x7p3mx` (Order 02, depending on `executed:b1wbi4`) wires lazy directory dispatch into `src/pubrun/capture/file_io.py`; all other `Scope-Paths` across `b1wbi4`, `x7p3mx`, `i31cy8` (including `tests/test_reports.py`), and `c80qz6` (six documentation files including `docs/cli.md`) are strictly disjoint, verified by `c80qz6` running the combined full repository test suite after all code children execute.
- `x7p3mx` verifies that `fingerprint_directory()` composes cleanly with `b1wbi4`'s `sample_hash_file_checked(..., record_budget_outcome=False)`, `FileIoBudgetTracker` (`directories_fingerprinted` vs `files_sampled`), and `schemas/manifest.schema.json` (`$defs.directory_fingerprint_summary`), producing schema-valid manifests and bit-for-bit identical digests across `mtime`-shifted copies.
- `i31cy8` verifies end-to-end consumer integration over real manifests produced by `b1wbi4` and `x7p3mx`, including `pubrun show`, `pubrun methods` (single-run and multi-run), `pubrun inspect`, `pubrun inspect --preflight`, and `pubrun rerun --preflight` match/mismatch/abort behavior on both `sampled_3x1mib_v1` files and copied `dir_fingerprint_v1` directories.
- `c80qz6` verifies whole-Set cross-cutting gates after `b1wbi4`, `x7p3mx`, and `i31cy8` complete: all 14 targeted Set and downstream regression suites, full `pytest tests/ -m "not slow" --cov=src --cov-report=term-missing --cov-fail-under=78` (plus `-p randomly` when installed), three-platform `mypy` (`linux`, `win32`, `darwin`), isolated fresh-subprocess lazy-import checks (`pubrun.capture.file_io` and `pubrun.capture.dir_fingerprint`), `scripts/sanitize_paths.py --check --all`, concrete added-line em/en dash check across all six documentation files, and wheel packaging verification for `pubrun/capture/dir_fingerprint.py`, `pubrun/capture/file_io.py`, and `pubrun/resources/default.toml`.

## Deferred / out of scope (with reason)

- Remote object-store directory listing or remote byte sampling (`s3://`, `gs://`, `https://`) is excluded because `pubrun` file provenance is strictly local and offline.
  - Carrier-Declined: Remote Uniform Resource Identifiers (URIs) remain recorded honestly as `unsupported_remote_uri` without network access.
- Global `builtins.open` monkeypatching or `sys.addaudithook` automatic capture is excluded per `docs/design/file-io-provenance-evaluation.md`.
  - Carrier-Declined: Not requested by backlog item `r5ywsa`.
- Interactive Textual User Interface (TUI) `pubrun ui` display changes and `CHANGELOG.md` / version-bump edits are excluded from this feature Set.
  - Carrier-Declined: Not requested by backlog item `r5ywsa`; release notes belong to `/release-notes`.

## Scope check

- Over-scope: none. Every child plan maps directly to `level = "sample_hash"`, `on_over_budget = "sample_hash"` (`sampled_3x1mib_v1`, never in `sha256`), and bounded `mtime`-free directory/dataset fingerprinting (Hive Parquet, Zarr, Arrow) required by backlog item `r5ywsa`, plus required downstream consumer integration, documentation sync, and whole-Set verification.
- Under-scope: none. Every requirement of backlog item `r5ywsa` and every cross-cutting repository quality gate is assigned to an explicit child plan (`b1wbi4`, `x7p3mx`, `i31cy8`, `c80qz6`) in `## Child IPDs, sequence, and dependencies`.

## Required tests / validation

This orchestrator runs no commands directly. Children `b1wbi4`, `x7p3mx`, and `i31cy8` run their targeted behavioral test suites and three-platform `mypy` checks during execution, and child `c80qz6` executes the whole-Set acceptance, hygiene, and packaging suite: all 14 targeted `wave2-prov` and downstream regression suites (`tests/test_sample_hash.py`, `tests/test_dir_fingerprint.py`, `tests/test_sample_hash_and_dir_consumers.py`, `tests/test_file_io_provenance.py`, `tests/test_file_registration.py`, `tests/test_manifest_schema.py`, `tests/test_reproducibility_assessment.py`, `tests/test_reproducibility_preflight.py`, `tests/test_checks_commands.py`, `tests/test_diagnostics_seams.py`, `tests/test_methods_multi.py`, `tests/test_reports.py`, `tests/test_import_modes.py`, `tests/test_report_subpackage_integrity.py`), full `pytest tests/ -m "not slow" --cov=src --cov-report=term-missing --cov-fail-under=78` (plus `-p randomly` when installed), three-platform `mypy` (`linux`, `win32`, `darwin`), `python3 scripts/sanitize_paths.py --check --all`, concrete added-line em/en dash check across all six documentation files, isolated fresh-subprocess host-path lazy-import check, and wheel-inclusion verification (`pyproject.toml` wheel paths plus live wheel build when `hatchling`/network is available).

## Open questions

None. All `sampled_3x1mib_v1` window semantics, `on_over_budget` fallback rules, `dir_fingerprint_v1` `mtime`-free canonical framing and bounds, schema additions, and downstream consumer contracts are grounded in backlog item `r5ywsa`, `src/pubrun/capture/file_io.py`, `schemas/manifest.schema.json`, and `src/pubrun/report/`.

## Validation and cross-check (verify before reporting the Set complete)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'. Runtime-demonstration reachability rule: for each `V-*` item demanding the software be observed acting (such as a run, a dispatch, or a transition), as distinct from items demanding a diff, a file's content, or a test result (which are reachable by construction), name the code path that produces the observation or the sibling `E-*` that creates it, else the demand is UNDER-SCOPE.

- [ ] V-01 validates E-01
  - Required evidence: Pasted confirmation that `.aw/records/plans/executed/20261128-wave2-prov-01-b1wbi4-schema-configuration-and-sampled-3x1mib-v1-file-hashing-with.ipd.md` exists, carries `- Status: executed`, has all `E-*` performed and all `V-*` passed, and passes `aw ipd lint --phase post-transition`.
  - Observed evidence:
  - Result: pending

- [ ] V-02 validates E-02
  - Required evidence: Pasted confirmation that `.aw/records/plans/executed/20261128-wave2-prov-02-x7p3mx-bounded-mtime-free-directory-and-dataset-fingerprinting-for.ipd.md` exists, carries `- Status: executed`, has all `E-*` performed and all `V-*` passed, and passes `aw ipd lint --phase post-transition`.
  - Observed evidence:
  - Result: pending

- [ ] V-03 validates E-03
  - Required evidence: Pasted confirmation that `.aw/records/plans/executed/20261128-wave2-prov-03-i31cy8-downstream-show-inspect-methods-and-rerun-preflight-support.ipd.md` exists, carries `- Status: executed`, has all `E-*` performed and all `V-*` passed, and passes `aw ipd lint --phase post-transition`.
  - Observed evidence:
  - Result: pending

- [ ] V-04 validates E-04
  - Required evidence: Pasted confirmation that `.aw/records/plans/executed/20261128-wave2-prov-04-c80qz6-documentation-synchronization-and-whole-set-verification-for.ipd.md` exists, carries `- Status: executed`, has all `E-*` performed and all `V-*` passed, and passes `aw ipd lint --phase post-transition`.
  - Observed evidence:
  - Result: pending

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

Execution contract (applies once approved by a human):
1. **Open questions and approval:** All open questions are resolved (zero open questions). No child plan may execute until explicit human approval is recorded (`aw ipd set approved wave2-prov --by-human`).
2. **Scope declaration and execution order:** `- Scope-Paths:` declares only this orchestrator file (`.aw/records/plans/pending/20261128-wave2-prov-00-dlpqfs-add-sample-hash-and-mtime-free-directory-fingerprinting-to-c.ipd.md`); this Order-0 orchestrator performs no code, test, or documentation edits. Children execute strictly in dependency order (`b1wbi4` -> `x7p3mx` -> `i31cy8` -> `c80qz6`), each in an isolated worktree through the merge-and-revalidate gate. Any scope delta at manual finalization requires `--scope-reason` or `--scope-ack`.
3. **Validation honesty (hard requirement):** When finalized manually outside a runner, every `V-*` `Observed evidence:` field must paste actual verification command output from this workspace confirming each child plan reached `executed` and passed `aw ipd lint --phase post-transition`; never claim checks passed without running them.
4. **Commits and push policy:** Any manual lifecycle commit must use `aw commit` scoped strictly to this plan's files (never `git add -A`, bare `git add`, `git commit -a`, or raw `git commit`). Never push, tag, or publish.
5. **Lifecycle finalization:** Under `aw oc run` or `aw agy run`, once every child (`b1wbi4`, `x7p3mx`, `i31cy8`, `c80qz6`) reaches `executed`, the runner owns retiring `dlpqfs` to `.aw/records/plans/executed/`. When finalized manually outside a runner, run `aw ipd lint --phase pre-transition` and then `aw ipd finalize dlpqfs` only after every `E-*` item is `performed` and every `V-*` item is `pass`.
