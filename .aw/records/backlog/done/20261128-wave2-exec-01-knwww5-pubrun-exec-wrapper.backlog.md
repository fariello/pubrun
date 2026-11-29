- Id: knwww5
- Status: done
- Graduated-To: wave2-exec
- Set: wave2-exec
- Work-Kind: feature
- Priority: high
- Summary: Add pubrun exec wrapper for arbitrary non-Python executables (Rust, C++, R, DuckDB, containers)
- Short-Description: Add pubrun exec wrapper for arbitrary non-Python executables (Rust, C++, R, DuckDB, containers)

> Write and proofread this backlog item per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md` (`.agents/workflows/technical-writing/technical-writing.md` in a legacy-layout install), including requirement 12 (diagrams).

## Workflow history
- 2026-11-29 done (aw backlog): closed by aw agy run: IPD aibu4s executed (every IPD carrier is executed and this run executed .aw/records/plans/executed/20261128-wave2-exec-00-aibu4s-add-pubrun-exec-wrapper-for-arbitrary-non-python-executables.ipd.md, .aw/records/plans/executed/20261128-wave2-exec-01-ue4o74-manifest-schema-executable-identity-target-pid-tree-resource.ipd.md, .aw/records/plans/executed/20261128-wave2-exec-02-0838pf-executable-identity-inspector-tty-safe-signal-forwarder-and.ipd.md, .aw/records/plans/executed/20261128-wave2-exec-03-hnzvdb-downstream-status-show-reproducibility-and-methods-support-f.ipd.md, .aw/records/plans/executed/20261128-wave2-exec-04-bfzzgp-wire-pubrun-exec-cli-subcommand-synchronize-docs-and-run-who.ipd.md); evidence .aw/records/plans/executed/20261128-wave2-exec-00-aibu4s-add-pubrun-exec-wrapper-for-arbitrary-non-python-executables.ipd.md
- 2026-11-28 graduated (aw backlog): graduated by run run-20261128T182209Z-3915674: 0838pf, aibu4s, bfzzgp, hnzvdb, ue4o74
- 2026-11-28 created (aw backlog): Add pubrun exec wrapper for arbitrary non-Python executables (Rust, C++, R, DuckDB, containers)

Add dedicated pubrun exec subcommand (keeping pubrun run for Python import-mode override) recording manifest, executable identity, tree RSS/CPU, --input/--output registration, PUBRUN_PARENT_RUN_ID double-tracking guard, and TTY-safe signal forwarding (avoiding start_new_session=True on interactive TTYs).
