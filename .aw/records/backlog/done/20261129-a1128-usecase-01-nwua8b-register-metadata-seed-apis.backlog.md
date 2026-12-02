- Id: nwua8b
- Status: done
- Graduated-To: reg-meta
- Set: a1128-usecase
- Work-Kind: feature
- Priority: low
- Summary: Implement register_metadata() and register_seed() APIs
- Short-Description: Implement register_metadata() and register_seed() APIs

> Write and proofread this backlog item per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md` (`.agents/workflows/technical-writing/technical-writing.md` in a legacy-layout install), including requirement 12 (diagrams).

## Workflow history
- 2026-12-02 done (aw backlog): closed by aw agy run: IPD e8e2tr executed (every IPD carrier is executed and this run executed .aw/records/plans/executed/20261130-reg-meta-00-e8e2tr-ship-the-register-metadata-and-register-seed-apis.ipd.md, .aw/records/plans/executed/20261130-reg-meta-01-7322ph-record-registered-metadata-and-seeds-in-the-run-manifest.ipd.md, .aw/records/plans/executed/20261130-reg-meta-02-uf51ef-export-register-metadata-and-register-seed-from-every-import.ipd.md, .aw/records/plans/executed/20261130-reg-meta-03-jc08t4-report-registered-seeds-and-metadata-in-checks-diffs-and-bun.ipd.md, .aw/records/plans/executed/20261130-reg-meta-04-1t6oy6-document-register-metadata-and-register-seed-in-the-referenc.ipd.md, .aw/records/plans/executed/20261130-reg-meta-05-yaubi3-update-readme-changelog-and-roadmap-notes-and-validate-the-s.ipd.md); evidence .aw/records/plans/executed/20261130-reg-meta-00-e8e2tr-ship-the-register-metadata-and-register-seed-apis.ipd.md
- 2026-12-01 graduated (aw set): graduated via salvaged Set reg-meta (e8e2tr + 5 children)
- 2026-11-29 open (aw backlog): Deferred work carried by orchestrator vyqd2t; parked carriers count as abandoned
- 2026-11-29 created (aw backlog): Deferred from orchestrator vyqd2t (UC-12) at plan review

Deferred from orchestrator vyqd2t (Set a1128-usecase), finding UC-12. docs/functional_spec.md section 14.3 (Deferred APIs (Future Work)) lists register_metadata() and register_seed() as planned but not implemented. The other UC-12 features stay declined: automatic RNG seed locking (docs/architecture.md section 22 points to TODO.md Removed from Roadmap), and a remote experiment server or dataset versioning (docs/architecture.md section 20 Non-Goals).
