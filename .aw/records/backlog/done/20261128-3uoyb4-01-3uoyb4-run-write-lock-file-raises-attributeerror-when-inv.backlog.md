- Id: 3uoyb4
- Status: done
- Graduated-To: 3uoyb4
- Set: 3uoyb4
- Work-Kind: bug
- Priority: high
- Summary: Run._write_lock_file raises AttributeError when invocation_data or scheduler_data is unset, failing test_lock_file_argv_redaction_fails_closed
- Short-Description: Run._write_lock_file raises AttributeError when invocation_data or scheduler_data is unset, failing test_lock_file_argv_redaction_fails_closed
- Blocks-Release: next

> Write and proofread this backlog item per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md` (`.agents/workflows/technical-writing/technical-writing.md` in a legacy-layout install), including requirement 12 (diagrams).

## Workflow history
- 2026-11-29 done (aw backlog): closed by aw agy run: IPD f5xgbr executed (every IPD carrier is executed and this run executed .aw/records/plans/executed/20261128-3uoyb4-01-f5xgbr-harden-run-write-lock-file-defensive-attribute-reads-and-add.ipd.md); evidence .aw/records/plans/executed/20261128-3uoyb4-01-f5xgbr-harden-run-write-lock-file-defensive-attribute-reads-and-add.ipd.md
- 2026-11-29 graduated (aw backlog): graduated by run run-20261129T024631Z-1061621: f5xgbr
- 2026-11-28 created (aw backlog): Run._write_lock_file raises AttributeError when invocation_data or scheduler_data is unset, failing test_lock_file_argv_redaction_fails_closed

src/pubrun/tracker.py::Run._write_lock_file accesses self.invocation_data and self.scheduler_data directly instead of using getattr(self, ..., None). On a minimal Run instance created with Run.__new__(Run) (as in tests/test_redaction.py::TestValueHeuristics::test_lock_file_argv_redaction_fails_closed), _write_lock_file raises AttributeError which is swallowed by its outer try/except, preventing .pubrun.lock from being written and causing the test to fail with FileNotFoundError. Fix by reading getattr(self, 'invocation_data', None) and getattr(self, 'scheduler_data', None) defensively in Run._write_lock_file.
