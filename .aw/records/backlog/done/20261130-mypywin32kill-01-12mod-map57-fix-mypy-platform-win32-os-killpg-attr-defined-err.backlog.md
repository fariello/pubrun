---
id: 12mod-map57
status: done
---
<!-- aw-managed: metadata lives in .aw/records/meta/12mod-map57.jsonl; use `aw show 12mod-map57`; agents read .aw/AGENT_QUICKSTART.md -->
> Write and proofread this backlog item per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md` (`.agents/workflows/technical-writing/technical-writing.md` in a legacy-layout install), including requirement 12 (diagrams).

## Summary

Fix mypy --platform win32 os.killpg attr-defined errors in src/pubrun/exec_wrapper/runner.py lines 687 and 718

## Context

Running `mypy --platform win32` fails with two `attr-defined` errors in `src/pubrun/exec_wrapper/runner.py` at lines 687 and 718 (introduced in commit `2eae772`, IPD `35jin-qah63`):

- `src/pubrun/exec_wrapper/runner.py:687: error: Module has no attribute "killpg"  [attr-defined]`
- `src/pubrun/exec_wrapper/runner.py:718: error: Module has no attribute "killpg"  [attr-defined]`

The helper computes `use_pg = sys.platform != "win32" and ... and hasattr(os, "killpg") and ...` into a local boolean variable before calling `os.killpg(...)`. Because `mypy` does not narrow `os.killpg` through a stored boolean, static type checking under `--platform win32` rejects both call sites.

## Acceptance criteria

- Guard the `os.killpg` calls in `src/pubrun/exec_wrapper/runner.py` so `mypy --platform win32` narrows them statically (for example with an inline `sys.platform != "win32"` check or a `getattr(os, "killpg", None)` lookup) without changing runtime behavior on POSIX or Windows.
- `mypy`, `mypy --platform win32`, and `mypy --platform darwin` all pass with zero errors.
- Existing tests in `tests/test_exec_runner.py` continue to pass.
