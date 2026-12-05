---
id: 16roq-zoq31
status: done
---
<!-- aw-managed: metadata lives in .aw/records/meta/16roq-zoq31.jsonl; use `aw show 16roq-zoq31`; agents read .aw/AGENT_QUICKSTART.md -->
> Write and proofread this backlog item per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md` (`.agents/workflows/technical-writing/technical-writing.md` in a legacy-layout install), including requirement 12 (diagrams).

Running pytest -p randomly with --cov=pubrun.<submodule> on Python 3.14 (coverage.py 7.1.0 with sys.monitoring) deadlocks during pytest startup before test collection and creates stray runs/pubrun-pytest-* directories in the repository root. Faulthandler shows coverage.inorout.file_and_path_for_module calling importlib.util.find_spec('pubrun.<submodule>') inside sysmon_py_start, which imports src/pubrun/__init__.py and runs _execute_boot_sequence() when PUBRUN_IMPORT_MODE is unset. That spawns the pubrun-hw background thread (src/pubrun/tracker.py::_collect_hardware -> write_startup_manifest -> _get_dep -> importlib.import_module), deadlocking with the main thread on Python _ModuleLock ('pubrun.capture' / 'pubrun.capture.subprocesses'). Setting PUBRUN_IMPORT_MODE=minimal avoids the deadlock.

## Summary

Avoid import-lock deadlock when coverage.py probes pubrun submodules during auto-start
