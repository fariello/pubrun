---
id: 36joq-vun20
status: done
---
<!-- aw-managed: metadata lives in .aw/records/meta/36joq-vun20.jsonl; use `aw show 36joq-vun20`; agents read .aw/AGENT_QUICKSTART.md -->
> Write and proofread this backlog item per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md` (`.agents/workflows/technical-writing/technical-writing.md` in a legacy-layout install), including requirement 12 (diagrams).

Deferred from orchestrator 25wic-kaz36 (Set a1128-usecase), finding UC-12. docs/functional_spec.md section 14.3 (Deferred APIs (Future Work)) lists register_metadata() and register_seed() as planned but not implemented. The other UC-12 features stay declined: automatic RNG seed locking (docs/architecture.md section 22 points to TODO.md Removed from Roadmap), and a remote experiment server or dataset versioning (docs/architecture.md section 20 Non-Goals).

## Summary

Implement register_metadata() and register_seed() APIs
