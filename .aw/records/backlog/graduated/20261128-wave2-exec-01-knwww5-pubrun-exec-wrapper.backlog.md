- Id: knwww5
- Status: graduated
- Graduated-To: wave2-exec
- Set: wave2-exec
- Work-Kind: feature
- Priority: high
- Summary: Add pubrun exec wrapper for arbitrary non-Python executables (Rust, C++, R, DuckDB, containers)
- Short-Description: Add pubrun exec wrapper for arbitrary non-Python executables (Rust, C++, R, DuckDB, containers)

> Write and proofread this backlog item per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md` (`.agents/workflows/technical-writing/technical-writing.md` in a legacy-layout install), including requirement 12 (diagrams).

## Workflow history
- 2026-11-28 graduated (aw backlog): graduated by run run-20261128T182209Z-3915674: 0838pf, aibu4s, bfzzgp, hnzvdb, ue4o74
- 2026-11-28 created (aw backlog): Add pubrun exec wrapper for arbitrary non-Python executables (Rust, C++, R, DuckDB, containers)

Add dedicated pubrun exec subcommand (keeping pubrun run for Python import-mode override) recording manifest, executable identity, tree RSS/CPU, --input/--output registration, PUBRUN_PARENT_RUN_ID double-tracking guard, and TTY-safe signal forwarding (avoiding start_new_session=True on interactive TTYs).
