---
id: ctx0hj
status: done
---
<!-- aw-managed: metadata lives in .aw/records/meta/ctx0hj.jsonl; use `aw show ctx0hj`; agents read .aw/AGENT_QUICKSTART.md -->
> Write and proofread this backlog item per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md` (`.agents/workflows/technical-writing/technical-writing.md` in a legacy-layout install), including requirement 12 (diagrams).

During import pubrun.nopatch (when [capture.git].enabled is true), src/pubrun/capture/git.py::_run_git_raw unconditionally executes 'from pubrun.capture.subprocesses import disable_spy' on the main thread during Step 2 of Run._bootstrap_engines() before SubprocessSpy is installed. Use a sys.modules-based _disable_spy_if_loaded() helper (matching src/pubrun/capture/hardware.py, filesystem.py, and resources.py from IPD 3ed2o4) so nopatch runs keep pubrun.capture.subprocesses unloaded even with git capture enabled.

## Summary

Avoid importing pubrun.capture.subprocesses in src/pubrun/capture/git.py::_run_git_raw when SubprocessSpy is not loaded
