---
id: 97xok-him64
status: done
---
<!-- aw-managed: metadata lives in .aw/records/meta/97xok-him64.jsonl; use `aw show 97xok-him64`; agents read .aw/AGENT_QUICKSTART.md -->
> Write and proofread this backlog item per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md` (`.agents/workflows/technical-writing/technical-writing.md` in a legacy-layout install), including requirement 12 (diagrams).

src/pubrun/report/methods.py::_classify_file_record duplicates the file-provenance classifier now canonical in src/pubrun/report/reproducibility.py and classifies records with hash_status=='completed' or evidence_strength=='verified_content' as 'verified' even when no non-empty sha256/digest/md5 value is present. Share the canonical helper from reproducibility.py (or require a non-empty digest value) so methods reports cannot count digestless records as content-verified.

## Summary

Reuse canonical _classify_file_record in methods.py and require a non-empty digest before classifying hash_status=completed as verified
