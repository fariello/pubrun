- Id: 3tym2t
- Status: done
- Graduated-To: 3tym2t
- Set: 3tym2t
- Work-Kind: bug
- Priority: high
- Summary: Fix mypy --platform win32 os.killpg attr-defined errors in src/pubrun/exec_wrapper/runner.py lines 687 and 718
- Short-Description: Fix mypy --platform win32 os.killpg attr-defined errors in src/pubrun/exec_wrapper/runner.py lines 687 and 718
- Blocks-Release: next

> Write and proofread this backlog item per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md` (`.agents/workflows/technical-writing/technical-writing.md` in a legacy-layout install), including requirement 12 (diagrams).

## Workflow history
- 2026-12-01 done (aw backlog): closed by aw agy run: IPD n8km0z executed (every IPD carrier is executed and this run executed .aw/records/plans/executed/20261130-3tym2t-01-n8km0z-verify-the-mypy-win32-narrowing-of-os-killpg-in-the-exec-run.ipd.md); evidence .aw/records/plans/executed/20261130-3tym2t-01-n8km0z-verify-the-mypy-win32-narrowing-of-os-killpg-in-the-exec-run.ipd.md
- 2026-12-01 graduated (aw backlog): graduated by run run-20261201T034340Z-3137431: n8km0z
- 2026-11-30 created (aw backlog): Fix mypy --platform win32 os.killpg attr-defined errors in src/pubrun/exec_wrapper/runner.py lines 687 and 718

## Context

Running `mypy --platform win32` fails with two `attr-defined` errors in `src/pubrun/exec_wrapper/runner.py` at lines 687 and 718 (introduced in commit `2eae772`, IPD `561xy8`):

- `src/pubrun/exec_wrapper/runner.py:687: error: Module has no attribute "killpg"  [attr-defined]`
- `src/pubrun/exec_wrapper/runner.py:718: error: Module has no attribute "killpg"  [attr-defined]`

The helper computes `use_pg = sys.platform != "win32" and ... and hasattr(os, "killpg") and ...` into a local boolean variable before calling `os.killpg(...)`. Because `mypy` does not narrow `os.killpg` through a stored boolean, static type checking under `--platform win32` rejects both call sites.

## Acceptance criteria

- Guard the `os.killpg` calls in `src/pubrun/exec_wrapper/runner.py` so `mypy --platform win32` narrows them statically (for example with an inline `sys.platform != "win32"` check or a `getattr(os, "killpg", None)` lookup) without changing runtime behavior on POSIX or Windows.
- `mypy`, `mypy --platform win32`, and `mypy --platform darwin` all pass with zero errors.
- Existing tests in `tests/test_exec_runner.py` continue to pass.
