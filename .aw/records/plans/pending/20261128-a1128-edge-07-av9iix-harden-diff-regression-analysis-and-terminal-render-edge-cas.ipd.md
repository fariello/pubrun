# IPD: Harden diff regression analysis and terminal render edge cases

- Date: 2026-11-28
- Kind: child
- Concern: edge-cases
- Scope: whole project (pubrun)
- Scope-Paths: src/pubrun/analysis/diff.py, src/pubrun/analysis/regression.py, src/pubrun/analysis/render.py, tests/test_cli_diff_bugs.py, tests/test_diff_regression.py
- Item-Dependencies: none
- Status: to-review
- Review-Depth: standard
- Work-Kind: bug
- Priority: medium
- Set: a1128-edge
- Order: 7
- Highest E allocated: 04
- Author: Antigravity
- Id: av9iix

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md`, including requirement 12 (diagrams).

## Workflow history

- 2026-11-29 to-review (aw set): demoted reviewed -> to-review: gemini-4-neon-low was not good enough gemini-4-neon-high said so.
- 2026-11-29 /plan-review (Antigravity): APPROVE WITH REVISIONS APPLIED; PR-001, PR-002
- 2026-11-28 /assess edge-cases (Antigravity): assessed; proposed 4 changes covering manifest diffing, regression analysis, and terminal rendering edge cases.

## Goal

Eliminate the `git diff` stderr pipe-buffer deadlock in `regression.py`, fix unhashable package versions, `bool` timestamp coercion, and `"suppressed"`/`"unavailable"` conflation in `diff.py`, harden path/hex-case boundaries in `regression.py`, and sanitize untrusted terminal escape sequences and bounds in `render.py`.

## Detailed Implementation Checklist (TODO)

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: each `E-*` item covers one focused change and its matching `V-*` item verifies concrete pasted evidence. Accepted execution states: blocked, failed, pending, performed; terminal gate demands `performed`.

### Task group 1: Diff, regression, and render boundary hardening

- [ ] E-01 Fix unhashable package versions, `bool`/non-finite `*_utc` timestamps, and `"suppressed"`/`"unavailable"` env var conflation in `src/pubrun/analysis/diff.py`.
  - Depends on: none
  - Expected outcome: `compare_manifests` never crashes with `TypeError: unhashable type` when a malformed manifest contains list-of-dict package versions or unhashable tags; `_normalize_manifest` guards `not isinstance(v, bool) and math.isfinite(v)` before `_format_epoch`; and `"suppressed"` / `"unavailable"` env representations map to distinct markers rather than `""`.
  - Execution state: pending

- [ ] E-02 Fix `_stream_git_patch` stderr pipe deadlock, NUL-byte stat crashes, empty-string `run_dir` CWD read, and hex digest case sensitivity in `src/pubrun/analysis/regression.py`.
  - Depends on: none
  - Expected outcome: `_stream_git_patch` passes `stderr=subprocess.DEVNULL` so heavy `git` stderr warnings cannot fill the OS pipe buffer and deadlock; `_open_regular_file_binary` catches `(OSError, ValueError)`; `diff_phase_timings` treats empty string `run_dir` as absent rather than reading `./events.jsonl`; and `_extract_canonical_digest` normalizes hex digest values to lowercase so identical hashes never report false `content_changed`.
  - Execution state: pending

- [ ] E-03 Sanitize untrusted terminal escape sequences and fix negative `max_length`, `wrap=True`, and malformed bucket handling in `src/pubrun/analysis/render.py`.
  - Depends on: none
  - Expected outcome: `_render_inline` and `_render_table` sanitize untrusted manifest keys and values via `_sanitize_untrusted_text` (or newline-preserving ANSI/control stripping in `_fmt` for multi-line JSON `dict`/`list` values so pretty-printed indentation is preserved) before applying `pubrun`'s own ANSI color tags; `_summarize_change` and `_render_table` clamp `max_length >= 0` and honor `wrap=True`; and both `_render_inline` and `_render_table` handle `None`/non-dict buckets and missing `mod["type"]` keys without raising `AttributeError` or `KeyError`.
  - Execution state: pending

### Task group 2: Behavior-based regression tests and validation

- [ ] E-04 Add behavior-based regression tests in `tests/test_cli_diff_bugs.py` and `tests/test_diff_regression.py` and run targeted `pytest` and `mypy`.
  - Depends on: E-01, E-02, E-03
  - Expected outcome: Regression tests verify every diff, regression, and render fix and pass alongside existing suites and `mypy`.
  - Execution state: pending

## Project conventions discovered (Step 0)

- `src/pubrun/analysis/` is CLI/analysis-only, standard-library-only, and never loaded on `import pubrun`.
- `render.py` already provides `_sanitize_untrusted_text` for regression sections; reuse it consistently in `_render_inline` and `_render_table` without breaking intentional color tags in `_format_array_diff`.
- Tests verify observable outputs and behavior; no code-pinning tests.

## Findings

| ID | Severity | Remediation Risk | Persona | Finding |
|---|---|---|---|---|
| EC-49b | Medium | Low (functionality) | QA / Software Engineer | `src/pubrun/analysis/regression.py` (`_stream_git_patch`): opens `stderr=subprocess.PIPE` without ever draining stderr, causing a pipe-buffer deadlock and spurious `"git diff timed out"` when `git diff` emits >16-64 KiB of warnings. |
| EC-52 | Medium | Low-Medium (security) | Security / QA Engineer | `src/pubrun/analysis/render.py` (`_render_inline`, `_render_table`, `_fmt`, `_summarize_change`): prints raw untrusted manifest keys and values verbatim without `_sanitize_untrusted_text`, permitting ANSI OSC/CSI terminal escape injection. |
| EC-53 | Medium | Low (functionality) | QA Engineer | `src/pubrun/analysis/diff.py` (`_normalize_manifest`, `compare_manifests`): unhashable list items in `packages.records[*].version` crash `collections.Counter` with `TypeError`; `bool` on `*_utc` is silently coerced to `"1970-01-01 00:00:01"`; `"suppressed"`/`"unavailable"` env vars collapse to `""` and hide differences from empty plain strings. |
| EC-56 | Low | Low (functionality) | QA Engineer | `src/pubrun/analysis/regression.py` (`_open_regular_file_binary`, `diff_phase_timings`, `_extract_canonical_digest`): NUL byte raises uncaught `ValueError` in `os.lstat`; `diff_phase_timings("", b)` reads `./events.jsonl` from CWD; uppercase vs lowercase hex digests trigger false `content_changed`. |
| EC-57 | Low | Low (functionality) | QA Engineer | `src/pubrun/analysis/render.py` (`_render_inline`, `_summarize_change`, `_render_table`): negative `max_length` slices from string end, `_render_table` ignores `wrap=True`, and `None` buckets or missing `mod["type"]` raise `AttributeError`/`KeyError`. |

## Proposed changes (ordered, validatable)

1. **`src/pubrun/analysis/diff.py`:** Guard `not isinstance(v, bool) and math.isfinite(v)` before `_format_epoch`. Convert unhashable list items safely (e.g. canonical JSON string fallback) before `collections.Counter` comparisons in `compare_manifests`. Map `"suppressed"` and `"unavailable"` env representations to distinct sentinels (`"[SUPPRESSED]"`, `"[UNAVAILABLE]"`) instead of `""`.
2. **`src/pubrun/analysis/regression.py`:** Set `stderr=subprocess.DEVNULL` in `_stream_git_patch`. Catch `(OSError, ValueError)` in `_open_regular_file_binary`. Treat empty/blank string `run_dir_a`/`run_dir_b` as `None` in `diff_phase_timings`. Normalize hex digest values with `.strip().lower()` in `_extract_canonical_digest`.
3. **`src/pubrun/analysis/render.py`:** Sanitize untrusted keys and single-line values with `_sanitize_untrusted_text` in `_render_inline`, `_summarize_change`, and `_render_table` (and strip ANSI/control characters line-by-line in `_fmt` so multi-line `json.dumps(val, indent=2)` formatting is preserved) before wrapping with `pubrun`'s ANSI color codes. Clamp `max_length = max(0, max_length)`, honor `wrap=True` in `_render_table`, treat non-dict/`None` buckets as empty dicts in both `_render_inline` and `_render_table`, and use `mod.get("type")` safely in `_render_inline`.
4. **`tests/test_cli_diff_bugs.py` & `tests/test_diff_regression.py`:** Add behavior-based regression tests for all fixes above.

## Deferred / out of scope (with reason)

None.

## Scope check

- Over-scope: none.
- Under-scope: none for this subsystem.

## Required tests / validation

Run `python -m pytest tests/test_cli_diff_bugs.py tests/test_diff_regression.py tests/test_diff_usability.py tests/test_render.py tests/test_diag_diff_cli.py` and `mypy src/pubrun/analysis/diff.py src/pubrun/analysis/regression.py src/pubrun/analysis/render.py`.

## Spec / documentation sync

N/A: changes align diff and rendering behavior with existing contracts in `docs/cli.md` and `docs/architecture.md`.

## Open questions

None.

## Validation and cross-check (verify before reporting done)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands `pass`.

- [ ] V-01 validates E-01
  - Required evidence: Pasted `git diff src/pubrun/analysis/diff.py` and pasted `pytest` output confirming unhashable package versions do not raise `TypeError`, `bool` `*_utc` is not coerced to 1970, and `"suppressed"` vs `""` plain env var reports a modification.
  - Observed evidence:
  - Result: pending

- [ ] V-02 validates E-02
  - Required evidence: Pasted `git diff src/pubrun/analysis/regression.py` and pasted `pytest` output confirming large `git diff` stderr output does not deadlock, NUL bytes return `None`, empty `run_dir` does not read CWD `events.jsonl`, and mixed-case identical SHA-256 digests do not emit `content_changed`.
  - Observed evidence:
  - Result: pending

- [ ] V-03 validates E-03
  - Required evidence: Pasted `git diff src/pubrun/analysis/render.py` and pasted `pytest` output confirming ANSI OSC/CSI sequences in manifest keys/values are stripped, negative `max_length` does not slice backwards, `wrap=True` is honored in `_render_table`, and malformed buckets/modified dicts do not crash `_render_inline`.
  - Observed evidence:
  - Result: pending

- [ ] V-04 validates E-04
  - Required evidence: Pasted `pytest` and `mypy` runner output across all targeted analysis suites and modules showing exit code 0.
  - Observed evidence:
  - Result: pending

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

Human approval is required before executing this plan. Do not execute until `Status: approved` is set by a human reviewer and all blocking open questions are resolved.

Execution contract:
- Scope fence: edits are declared under `- Scope-Paths:`; any out-of-scope file modified or declared file left unmodified must be justified at finalize with `--scope-reason` or `--scope-ack`.
- Honesty rule: you MUST run every required test and check and paste the actual runner output into `Observed evidence:`; never claim tests or checks passed without running them.
- Commits and push: commit only the paths you modified via `aw commit <plan> -- <paths>`; never push without an explicit human directive.
- Lifecycle transition: once all `E-*` items are `performed` and all `V-*` items are `pass`, the plan must be finalized to `.aw/records/plans/executed/` via `aw ipd finalize`. When executed by a runner, the runner owns `aw ipd finalize`; when executed manually, the executor runs `aw ipd finalize`.
