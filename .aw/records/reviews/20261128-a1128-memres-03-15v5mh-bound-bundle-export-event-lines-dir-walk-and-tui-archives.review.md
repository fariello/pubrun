# Review findings: plan 15v5mh

- Subject-Id: 15v5mh
- Subject-Type: plan
- Reviewed-At: 2026-11-29
- Reviewer: Antigravity
- Verdict: APPROVE WITH REVISIONS APPLIED

## Round 1

### Step P

- Checked: `.aw/records/plans/pending/20261128-a1128-memres-03-15v5mh-bound-bundle-export-event-lines-dir-walk-and-tui-archives.ipd.md` against `.aw/system/workflows/technical-writing/technical-writing.md` (including requirement 12 diagrams) and Check P structural preservation constraints.
- Verified: active voice, consistent terminology, valid Mermaid `flowchart LR` matching the four bounded-memory/atomic-archive items, and no unresolved ambiguities.

### Proofreading

#### Changes
| Location | Old text summary | New text summary | Reason |
|---|---|---|---|
| (none) | — | — | No proofreading-only prose rewrites required; substantive fixes recorded in Findings. |

#### Issues
| ID | Location | Ambiguity | Information needed | Recommended answer | Recommendation strength |
|---|---|---|---|---|---|

### Step T

1. No: `BundleExportOptions` gains optional backwards-compatible keyword parameters; `pubrun.report()` preserves normal-sized dict summaries and bounds oversized (> 8 KiB) payloads; no CLI flag, config key, or manifest schema changes.
2. No: does not touch private-data guards, commit helpers, worktree isolation, merges to main, or the sandbox.
3. Moderate: 5 execution items across 2 task groups touching 5 production modules and 3 test modules.
4. Yes: `- Scope-Paths:` explicitly lists all 8 target files.
5. Yes: a mistake in bundle export size caps, directory fingerprint ordering/truncation, or atomic zip replacement could corrupt bundles, alter deterministic fingerprints, or leave partial archives.

### Step R1

- Checked: `src/pubrun/bundle/export.py` (`_DEFAULT_MAX_LOG_BYTES`, `_DEFAULT_MAX_UNCOMPRESSED_BYTES`, `BundleExportOptions`, `_read_allowlisted_regular_file`, `export_bundle`), `src/pubrun/core.py` (`report`), `src/pubrun/report/diagnostics.py` (`read_resource_series`, `_scan_events_summary`), `src/pubrun/capture/dir_fingerprint.py` (`_walk_directory_bounded`, `_sort_key_surrogate`, `list(it)`), and `src/pubrun/tui/widgets/actions.py` (`ActionsPanel.archive_selected_run`).
- Verified: every cited file, symbol, and unbounded-allocation/non-atomic-write defect exists as described in the plan.

### Step R2

- Checked: structural preflight (`aw ipd lint --phase author --agent` exited 0), `E-*`/`V-*` 1:1 bijection, `- Scope-Paths:`, `- Item-Dependencies:`, `## Deferred / out of scope (with reason)` carriers, `## Approval and execution gate` execution contract, and post-revision `aw ipd lint --phase review-finalize --agent` (exited 0 after fixing PR-002).

### Step R3

- Checked: security and privacy lens across `export.py`, `core.py`, `diagnostics.py`, `dir_fingerprint.py`, and `actions.py`. Bounding uncompressed bundle sizes, event line reads, and directory scans directly hardens against memory-exhaustion DoS; atomic zip replacement prevents partial/corrupt archive artifacts.

### Step R4

- Checked: correctness, deterministic ordering preservation in `_walk_directory_bounded`, atomic write semantics, anti-regression invariants, behavioral test requirements (no code-pinning), right-sizing (each `E-*` item is cohesive and focused), and `## Spec / documentation sync` (N/A substantiated).

### Step S5

- Checked: open questions (`None.`), escalation rules, and carrier rules. Both findings were Low-risk and fixed in place; zero open questions remain.

### Findings

| ID | Severity | Scope | Area | Evidence | Finding | Remediation Risk | Decision | Resolution |
|---|---|---|---|---|---|---|---|---|
| PR-001 | MEDIUM | UNDER-SCOPE | R2 / Plan Executability (G) | `.aw/records/plans/pending/20261128-a1128-memres-03-15v5mh-bound-bundle-export-event-lines-dir-walk-and-tui-archives.ipd.md:157` (`## Approval and execution gate`) | Execution gate instructed a hand-rolled move to `.aw/records/plans/executed/` instead of conditional runner/executor `aw ipd finalize` ownership, and omitted the hard-MUST honesty rule (paste actual runner output), never-push rule, resolved blocking open questions precondition, and `--scope-reason`/`--scope-ack` fence wording. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Replaced the gate paragraph with the full conforming execution contract (recommendation strength: `very strong`). |
| PR-002 | HIGH | IN-SCOPE | R2 / Structural Lint (`check.ipd-uncarried-obligation`) | `.aw/records/plans/pending/20261128-a1128-memres-03-15v5mh-bound-bundle-export-event-lines-dir-walk-and-tui-archives.ipd.md:100-102` (`## Deferred / out of scope (with reason)`) | The three deferred rows named sibling plans/orchestrator in prose without structured `- Carrier: <id6>` sub-bullets, failing `check.ipd-uncarried-obligation` at `review-finalize`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Added `- Carrier: 561xy8`, `- Carrier: 7et7z8`, and `- Carrier: skc8er` sub-bullets; `aw ipd lint --phase review-finalize --agent` exits 0 (`clean`) (recommendation strength: `very strong`). |
