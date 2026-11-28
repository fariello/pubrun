- Id: w5gpy9
- Status: graduated
- Graduated-To: wave2-json
- Set: wave2-json
- Work-Kind: feature
- Priority: medium
- Summary: Standardize versioned --json / --jsonl output and deterministic exit codes across all pubrun read commands
- Short-Description: Standardize versioned --json / --jsonl output and deterministic exit codes across all pubrun read commands

> Write and proofread this backlog item per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md` (`.agents/workflows/technical-writing/technical-writing.md` in a legacy-layout install), including requirement 12 (diagrams).

## Workflow history
- 2026-11-28 graduated (aw backlog): graduated by run run-20261128T182209Z-3915674: 27ret4, 5rjn6a, faez0s, hr8zi7, lvduv6
- 2026-11-28 created (aw backlog): Standardize versioned --json / --jsonl output and deterministic exit codes across all pubrun read commands

Ensure all pubrun read commands (status, show, inspect, diff, methods, roots, res) emit strict RFC 8259 JSON with schema_version and pubrun_version on stdout while routing all warnings/notices to stderr, with consistent 0/1/2 exit codes.
