# IPD: Harden diff regression analysis and terminal render edge cases

- Date: 2026-11-28
- Kind: child
- Concern: edge-cases
- Scope: whole project (pubrun)
- Scope-Paths: src/pubrun/analysis/diff.py, src/pubrun/analysis/regression.py, src/pubrun/analysis/render.py, tests/test_cli_diff_bugs.py, tests/test_diff_regression.py, tests/test_render.py
- Item-Dependencies: none
- Status: executed
- Readiness: go-pending-approval
- Review-Depth: complex
- Work-Kind: bug
- Priority: medium
- Set: a1128-edge
- Order: 7
- Highest E allocated: 04
- Author: Antigravity
- Id: av9iix

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md`, including requirement 12 (diagrams).

## Workflow history

- 2026-11-30 executed (aw agy run model=Gemini-4-Neon-High): aw agy run self-finalize: av9iix verified (set a1128-edge, attempt 1).
- 2026-11-30 approved (aw set): status set to approved
- 2026-11-29 /plan-review (Antigravity (Gemini 4 Neon (High))): APPROVE WITH REVISIONS APPLIED; PR-003..PR-009 (deferred EC-49b and EC-57 wrap/max_length to d4fpad; added render.py _tag unhashable handling, _fmt sanitize flag preserving _format_array_diff colors, non-dict mod and non-list field guards, diff.py path_split sentinel guard and dual *_utc guards, regression.py os.open/blank-run_dir/hex-only digest guards, co-located tests, and 3-platform mypy).
- 2026-11-29 to-review (aw set): demoted reviewed -> to-review: gemini-4-neon-low was not good enough gemini-4-neon-high said so.
- 2026-11-29 /plan-review (Antigravity): APPROVE WITH REVISIONS APPLIED; PR-001, PR-002
- 2026-11-28 /assess edge-cases (Antigravity): assessed; proposed 4 changes covering manifest diffing, regression analysis, and terminal rendering edge cases.

## Goal

Harden manifest diffing, regression analysis, and terminal rendering edge cases in `src/pubrun/analysis/` without duplicating fixes already carried by reviewed sibling plan `d4fpad`. Specifically:

1. Fix unhashable package version values, `bool` and non-finite `*_utc` timestamp coercion, and `"suppressed"` / `"unavailable"` environment-variable conflation in `src/pubrun/analysis/diff.py`.
2. Fix NUL-byte `ValueError` crashes, blank `run_dir` current working directory (CWD) reads, and uppercase-versus-lowercase hexadecimal digest false positives in `src/pubrun/analysis/regression.py`.
3. Sanitize untrusted American National Standards Institute (ANSI) escape sequences and control characters, make `_tag` safe for unhashable list elements, and guard malformed `diff_report` buckets and `modified` entries in `src/pubrun/analysis/render.py`.

```mermaid
flowchart TD
    M["Untrusted Manifests (A, B)"] --> D1["diff.py: _normalize_manifest (bool/finite *_utc, env sentinels)"]
    D1 --> D2["diff.py: compare_manifests (hashable _tag, exclude sentinels from path_split)"]
    D2 --> R0{"render.py mode"}
    R0 -->|"inline"| RI1["Sanitize keys, path items, notes; guard buckets and mod entries"]
    RI1 --> RI2{"list_diff at standard/deep?"}
    RI2 -->|"yes"| RI3["_format_array_diff (hashable _tag, repr() + trusted SGR) -> _fmt(..., sanitize=False)"]
    RI2 -->|"no"| RI4["_fmt(..., sanitize=True) (line-by-line ANSI/control strip preserving JSON indent)"]
    R0 -->|"table"| RT1["Sanitize keys, _cell(v), and _summarize_change old/new/note before joining"]
```

## Detailed Implementation Checklist (TODO)

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: each `E-*` item covers one focused change and its matching `V-*` item verifies concrete pasted evidence. Accepted execution states: blocked, failed, pending, performed; terminal gate demands `performed`.

### Task group 1: Diff, regression, and render boundary hardening

- [x] E-01 Fix unhashable package versions, `bool`/non-finite `*_utc` timestamps, and `"suppressed"`/`"unavailable"` environment-variable conflation in `src/pubrun/analysis/diff.py`, and add behavior-based regression tests in `tests/test_cli_diff_bugs.py`.
  - Depends on: none
  - Expected outcome:
    1. `_tag(x)` (`src/pubrun/analysis/diff.py:76-80`) returns a hashable canonical key for unhashable values (try `hash(x)`; on `TypeError`, return `("unhashable", type(x).__name__, json.dumps(_sanitize_json_floats(x), sort_keys=True, default=str))`) so `compare_manifests` never raises `TypeError: unhashable type` when a manifest contains list-of-dict or nested-list values (such as `packages.records[*].version`).
    2. `_normalize_manifest` guards `not isinstance(..., bool) and math.isfinite(...)` before BOTH `_format_epoch` call sites (`src/pubrun/analysis/diff.py:298` for list-of-scalar leaves and `src/pubrun/analysis/diff.py:307` for scalar leaves), and `_format_epoch` (`src/pubrun/analysis/diff.py:152-161`) itself guards `if isinstance(ts, bool) or not math.isfinite(ts): return str(ts)` as defense in depth.
    3. `_normalize_manifest` (`src/pubrun/analysis/diff.py:186-207`) maps `rep == "suppressed"` to `"[SUPPRESSED]"` and `rep == "unavailable"` to `"[UNAVAILABLE]"` so neither collapses to `""`, and `compare_manifests` (`src/pubrun/analysis/diff.py:465`) excludes `"[SUPPRESSED]"` and `"[UNAVAILABLE]"` (staying compatible with any sentinel helper added by sibling `d4fpad`) from the `path_split` branch so PATH-style variables carrying those sentinels report a `standard` diff instead of splitting the sentinel.
    4. Behavior-based regression tests in `tests/test_cli_diff_bugs.py` exercise unhashable list-of-dict package versions, `bool` and `NaN`/`Inf` `*_utc` fields (scalar and inside lists), `"suppressed"`/`"unavailable"` versus empty plain environment variables, and `environment.PATH` with `"suppressed"`/`"unavailable"` representations.
  - Execution state: performed

- [x] E-02 Fix NUL-byte stat/open crashes, empty or whitespace-only `run_dir` CWD reads, and hexadecimal digest case sensitivity in `src/pubrun/analysis/regression.py`, and add behavior-based regression tests in `tests/test_diff_regression.py`.
  - Depends on: none
  - Expected outcome:
    1. `_open_regular_file_binary` (`src/pubrun/analysis/regression.py:145-171`) catches `(OSError, ValueError)` around both `os.lstat(path)` (line 148) and `os.open(str(path), flags)` (line 156) and returns `None` on embedded NUL bytes.
    2. `diff_phase_timings` (`src/pubrun/analysis/regression.py:306-307`) treats empty or whitespace-only string `run_dir_a`/`run_dir_b` as `None` instead of reading `./events.jsonl` from CWD, and `read_phase_timings` (`src/pubrun/analysis/regression.py:183`) treats whitespace-only paths (`not raw_str.strip()`) as absent.
    3. `_extract_canonical_digest` (`src/pubrun/analysis/regression.py:401-430`) normalizes valid hexadecimal digest strings (`^[0-9a-fA-F]+$`) with `.lower()` across all four extraction branches (`digest.value`, `sha256`, `md5`, `caller_digest.value`) while preserving the case of non-hexadecimal digest encodings (such as base64 or Subresource Integrity strings).
    4. Behavior-based regression tests in `tests/test_diff_regression.py` verify NUL-byte paths return `None`, empty and whitespace-only `run_dir` values ignore an `events.jsonl` present in CWD, uppercase-versus-lowercase identical hexadecimal SHA-256 digests do not emit `content_changed`, and case-sensitive non-hex digests still detect case differences.
  - Execution state: performed

- [x] E-03 Sanitize untrusted terminal escape sequences, fix unhashable `_tag`, and guard malformed `diff_report` buckets and `modified` entries in `src/pubrun/analysis/render.py`, and add behavior-based regression tests in `tests/test_render.py`.
  - Depends on: none
  - Expected outcome:
    1. `_tag(x)` (`src/pubrun/analysis/render.py:28-32`) uses the same hashable canonical fallback for unhashable list items as `diff.py` (or imports `_tag` from `pubrun.analysis.diff`), so `_render_inline(..., depth="standard" | "deep")` and `_format_array_diff` never crash with `TypeError` on list-of-dict diffs.
    2. `_fmt(val, max_length, wrap, *, sanitize: bool = True)` (`src/pubrun/analysis/render.py:171-176`) strips ANSI escape sequences (Operating System Command (OSC), Control Sequence Introducer (CSI), and other escapes matched by `_ANSI_ANY_ESC_RE`) and ASCII control characters line-by-line when `sanitize=True` (preserving multi-line JavaScript Object Notation (JSON) indentation and visible spacing via newline-preserving per-line sanitization such as `_sanitize_patch_line` on each `\r\n`/`\r`/`\n`-split line), and `_render_inline` passes `sanitize=False` only at lines 696-697 where `_format_array_diff` formats `repr()`-escaped elements with trusted `Colors.*` Select Graphic Rendition (SGR) tags.
    3. `_render_inline` sanitizes untrusted keys `k`, `path_split` items (`p_add`, `p_sub`), `basic`-depth `list_diff` items (`p_sub`, `p_add`), and `note` via `_sanitize_untrusted_text` before applying `pubrun`'s own ANSI color wrappers.
    4. `_render_table` and `_summarize_change` sanitize untrusted keys `k`, `_cell(v)`, and `_summarize_change`'s `old`, `new`, and `note` individually via `_sanitize_untrusted_text` BEFORE assembling `f"{old}  ->  {new}{note_suffix}"` (preserving the exact `"  ->  "` separator expected by `tests/test_render.py` without touching the `wrap=True` / negative `max_length` behavior deferred to `d4fpad`).
    5. Both `_render_inline` and `_render_table` treat `None` or non-dict `added`/`removed`/`modified`/`same` buckets as `{}`, guard non-dict `mod` entries in `modified` (falling back safely to a sanitized string summary instead of raising `AttributeError`), use `mod.get("type")` instead of `mod["type"]`, and treat non-list `added`/`removed`/`old`/`new` fields inside `path_split`/`list_diff` entries as `[]`.
    6. Behavior-based regression tests in `tests/test_render.py` verify ANSI OSC/CSI stripping across `_render_inline` and `_render_table` (keys, values, path items, notes), preserved `_format_array_diff` colors and preserved multi-line JSON indentation in `_fmt`, unhashable list-of-dict rendering at `depth="standard"`, and malformed `None`/non-dict buckets, non-dict `mod`, missing `mod["type"]`, and non-list `added`/`removed` fields.
  - Execution state: performed

### Task group 2: Combined regression and cross-platform type-check gate

- [x] E-04 Run the targeted analysis `pytest` suites and 3-platform `mypy` type checks across all modified modules.
  - Depends on: E-01, E-02, E-03
  - Expected outcome: All five analysis `pytest` suites (`tests/test_cli_diff_bugs.py`, `tests/test_diff_regression.py`, `tests/test_diff_usability.py`, `tests/test_render.py`, `tests/test_diag_diff_cli.py`) and 3-platform `mypy` (`mypy`, `mypy --platform win32`, `mypy --platform darwin` on `src/pubrun/analysis/diff.py src/pubrun/analysis/regression.py src/pubrun/analysis/render.py`) exit `0`.
  - Execution state: performed

## Project conventions discovered (Step 0)

- `src/pubrun/analysis/` is Command-Line Interface (CLI)/analysis-only, standard-library-only, and never loaded on `import pubrun`.
- `src/pubrun/analysis/render.py` already defines `_ANSI_ANY_ESC_RE`, `_sanitize_untrusted_text` (single-line collapse), and `_sanitize_patch_line` (indentation-preserving per-line strip); reuse them consistently without stripping intentional SGR color tags produced by `_format_array_diff` (`render.py:693-697`) or collapsing the `"  ->  "` separator tested in `tests/test_render.py:253,277`.
- Reviewed sibling plan `d4fpad` (`Set: a1128-bugs`, Order 7, `go-pending-approval`) owns `_stream_git_patch` `stderr=subprocess.DEVNULL` (`BUG-46b`) and `_render_table`/`_summarize_change` `wrap=True` + negative `max_length` clamping (`BUG-46a`, plus its required update to `tests/test_cli_negative_paths.py::test_diff_table_and_max_length`). Keep those fixes out of `av9iix` so execution order between `av9iix` and `d4fpad` cannot break `tests/test_cli_negative_paths.py` or create duplicate edits.
- `.github/workflows/ci.yml` runs `mypy` on the host platform plus `--platform win32` and `--platform darwin`; validate all three platforms in `E-04`.
- Tests verify observable outputs and behavior; no code-pinning tests.

## Findings

| ID | Severity | Remediation Risk | Persona | Finding |
|---|---|---|---|---|
| EC-49b | Medium | Low (functionality) | QA / Software Engineer | `src/pubrun/analysis/regression.py` (`_stream_git_patch`): opens `stderr=subprocess.PIPE` without draining stderr, risking a pipe-buffer deadlock on >16-64 KiB warnings. **Deferred to `d4fpad` (`E-03` / `BUG-46b`).** |
| EC-52 | Medium | Low-Medium (security) | Security / QA Engineer | `src/pubrun/analysis/render.py` (`_render_inline`, `_render_table`, `_fmt`, `_summarize_change`): prints raw untrusted manifest keys, values, path segments, list items, and notes verbatim without ANSI/control sanitization, permitting terminal escape injection. |
| EC-53 | Medium | Low (functionality) | QA Engineer | `src/pubrun/analysis/diff.py` (`_tag`, `_format_epoch`, `_normalize_manifest`, `compare_manifests`) and `src/pubrun/analysis/render.py` (`_tag`): unhashable list items in `packages.records[*].version` crash `collections.Counter` with `TypeError` in both diffing and rendering; `bool` and non-finite floats on `*_utc` are coerced at two call sites; `"suppressed"`/`"unavailable"` env vars collapse to `""` and would be mis-split by `path_split` on `PATH` variables if not excluded. |
| EC-56 | Low | Low (functionality) | QA Engineer | `src/pubrun/analysis/regression.py` (`_open_regular_file_binary`, `read_phase_timings`, `diff_phase_timings`, `_extract_canonical_digest`): embedded NUL bytes raise uncaught `ValueError` in `os.lstat`/`os.open`; empty or whitespace-only `run_dir` reads `./events.jsonl` from CWD; uppercase-versus-lowercase hexadecimal digests trigger false `content_changed`. |
| EC-57 | Low | Low (functionality) | QA Engineer | `src/pubrun/analysis/render.py` (`_render_inline`, `_summarize_change`, `_render_table`): `None`/non-dict buckets, non-dict `mod` entries, missing `mod["type"]`, or non-list `added`/`removed`/`old`/`new` fields raise `AttributeError`/`KeyError`/`TypeError`. (The `wrap=True` and negative `max_length` portion of EC-57 is **deferred to `d4fpad` (`E-04` / `BUG-46a`).**) |

## Proposed changes (ordered, validatable)

1. **`src/pubrun/analysis/diff.py` and `tests/test_cli_diff_bugs.py` (`E-01`):** Make `_tag` return a hashable canonical JSON fallback for unhashable values. Guard `not isinstance(..., bool) and math.isfinite(...)` before both `_format_epoch` call sites (lines 298 and 307) and inside `_format_epoch` (line 152). Map `"suppressed"` and `"unavailable"` environment-variable representations to `"[SUPPRESSED]"` and `"[UNAVAILABLE]"` and exclude those sentinels from `compare_manifests`'s `path_split` branch (line 465). Add behavior-based regression tests in `tests/test_cli_diff_bugs.py`.
2. **`src/pubrun/analysis/regression.py` and `tests/test_diff_regression.py` (`E-02`):** Catch `(OSError, ValueError)` at both `os.lstat` (line 148) and `os.open` (line 156) in `_open_regular_file_binary`. Treat empty or whitespace-only `run_dir` as `None` in `diff_phase_timings` (lines 306-307) and `read_phase_timings` (line 183). Lowercase only valid hexadecimal digest values (`^[0-9a-fA-F]+$`) across all four branches of `_extract_canonical_digest` (lines 401-430). Add behavior-based regression tests in `tests/test_diff_regression.py`.
3. **`src/pubrun/analysis/render.py` and `tests/test_render.py` (`E-03`):** Make `_tag` handle unhashable items identically to `diff.py`. Add `sanitize: bool = True` to `_fmt` with newline-preserving per-line ANSI/control stripping (passing `sanitize=False` only at lines 696-697 for `_format_array_diff`'s trusted SGR output). Sanitize untrusted keys, path/list items, cells, `old`/`new`, and `note` via `_sanitize_untrusted_text` before applying `pubrun`'s own ANSI wrappers or joining `"  ->  "`. Guard `None`/non-dict buckets, non-dict `mod` entries, missing `mod["type"]`, and non-list `added`/`removed`/`old`/`new` fields in `_render_inline`, `_summarize_change`, and `_render_table`. Add behavior-based regression tests in `tests/test_render.py`.
4. **Combined regression and type-check gate (`E-04`):** Run all five targeted analysis `pytest` suites and 3-platform `mypy`.

## Deferred / out of scope (with reason)

- `EC-49b` (`src/pubrun/analysis/regression.py::_stream_git_patch` `stderr=subprocess.DEVNULL`): already owned and reviewed (`go-pending-approval`) as `BUG-46b` in `d4fpad` `E-03`.
  - Carrier: d4fpad
  - Carrier-Evidence: .aw/records/plans/executed/20261128-a1128-bugs-07-d4fpad-fix-analysis-diff-regression-render-and-benchmark-harness-bu.ipd.md
- `EC-57` (partial: `src/pubrun/analysis/render.py::_summarize_change` and `_render_table` honoring `wrap=True` and clamping `max(0, max_length)`): already owned and reviewed (`go-pending-approval`) as `BUG-46a` in `d4fpad` `E-04` alongside its required update to `tests/test_cli_negative_paths.py::test_diff_table_and_max_length`.
  - Carrier: d4fpad
  - Carrier-Evidence: .aw/records/plans/executed/20261128-a1128-bugs-07-d4fpad-fix-analysis-diff-regression-render-and-benchmark-harness-bu.ipd.md
- `CHANGELOG.md` update: internal bug/hardening fixes in `pubrun diff` are released via `/release-notes` rather than per-IPD changelog edits.
  - Carrier-Declined: handled by `/release-notes` at release time per repository convention.

## Scope check

- Over-scope: `EC-49b` and the `wrap=True` / negative `max_length` portion of `EC-57` removed and deferred to reviewed sibling `d4fpad`.
- Under-scope: none for this subsystem (`tests/test_render.py` added to `- Scope-Paths:` to co-locate render regression tests with `E-03`).

## Required tests / validation

Run:
1. `python -m pytest tests/test_cli_diff_bugs.py tests/test_diff_regression.py tests/test_diff_usability.py tests/test_render.py tests/test_diag_diff_cli.py`
2. `mypy src/pubrun/analysis/diff.py src/pubrun/analysis/regression.py src/pubrun/analysis/render.py`
3. `mypy --platform win32 src/pubrun/analysis/diff.py src/pubrun/analysis/regression.py src/pubrun/analysis/render.py`
4. `mypy --platform darwin src/pubrun/analysis/diff.py src/pubrun/analysis/regression.py src/pubrun/analysis/render.py`

## Spec / documentation sync

N/A: changes align diff and rendering behavior with existing contracts in `docs/cli.md` and `docs/architecture.md`; no public CLI flag names, manifest schema versions, or documented contracts change.

## Open questions

None.

## Validation and cross-check (verify before reporting done)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands `pass`.

- [x] V-01 validates E-01
  - Required evidence: Pasted `git diff src/pubrun/analysis/diff.py tests/test_cli_diff_bugs.py` and pasted `python -m pytest tests/test_cli_diff_bugs.py -v` output (exit code `0`) confirming unhashable list-of-dict package versions do not raise `TypeError`, `bool` and non-finite `*_utc` (scalar and list) are not coerced to 1970, `"suppressed"` and `"unavailable"` differ from `""` and each other, and `environment.PATH` with `"suppressed"`/`"unavailable"` produces a `standard` diff rather than `path_split`.
  - Observed evidence:
    - `git diff src/pubrun/analysis/diff.py` (plus three new regression tests in `tests/test_cli_diff_bugs.py::TestDiffEngine`):
      ```diff
      diff --git a/src/pubrun/analysis/diff.py b/src/pubrun/analysis/diff.py
      --- a/src/pubrun/analysis/diff.py
      +++ b/src/pubrun/analysis/diff.py
      @@ -77,7 +77,15 @@ def _tag(x: Any) -> Any:
           if isinstance(x, float) and math.isnan(x):
               return ("float", "nan")
      -    return (type(x).__name__, x)
      +    try:
      +        hash(x)
      +        return (type(x).__name__, x)
      +    except TypeError:
      +        try:
      +            canonical = json.dumps(_sanitize_json_floats(x), sort_keys=True, default=str)
      +        except TypeError:
      +            canonical = repr(x)
      +        return ("unhashable", type(x).__name__, canonical)
      @@ -150,15 +158,17 @@ def _is_path_var(key_path: str) -> bool:
       def _is_protected_env_marker(val: Any) -> bool:
      -    """Return True for hashed or redacted sentinel strings produced by ``_normalize_manifest``."""
      +    """Return True for hashed, redacted, suppressed, or unavailable sentinel strings from ``_normalize_manifest``."""
           if not isinstance(val, str):
               return False
      -    if val in ("[REDACTED]", "[HASHED]"):
      +    if val in ("[REDACTED]", "[HASHED]", "[SUPPRESSED]", "[UNAVAILABLE]"):
               return True
           return val.startswith("[HASHED:") and val.endswith("]") and len(val) > len("[HASHED:]")

       def _format_epoch(ts: float, include_float: bool) -> str:
      +    if isinstance(ts, bool) or not math.isfinite(ts):
      +        return str(ts)
      @@ -208,6 +218,10 @@ def _normalize_manifest(manifest: Dict[str, Any], ignores: List[str], depth: str
                       elif rep == "redacted":
                           val = "[REDACTED]"
      +                elif rep == "suppressed":
      +                    val = "[SUPPRESSED]"
      +                elif rep == "unavailable":
      +                    val = "[UNAVAILABLE]"
                       else:
                           val = val.get("value")
      @@ -304,7 +318,12 @@ def _normalize_manifest(manifest: Dict[str, Any], ignores: List[str], depth: str
                       for x in v:
      -                    if isinstance(x, (int, float)) and full_key.endswith("_utc"):
      +                    if (
      +                        isinstance(x, (int, float))
      +                        and not isinstance(x, bool)
      +                        and math.isfinite(x)
      +                        and full_key.endswith("_utc")
      +                    ):
                               formatted_list.append(_format_epoch(float(x), include_float=(depth != "basic")))
      @@ -313,7 +332,12 @@ def _normalize_manifest(manifest: Dict[str, Any], ignores: List[str], depth: str
                   else:
      -                if isinstance(v, (int, float)) and full_key.endswith("_utc"):
      +                if (
      +                    isinstance(v, (int, float))
      +                    and not isinstance(v, bool)
      +                    and math.isfinite(v)
      +                    and full_key.endswith("_utc")
      +                ):
                           flat[full_key] = _format_epoch(float(v), include_float=(depth != "basic"))
      ```
    - `python3 -m pytest tests/test_cli_diff_bugs.py -v` (exit code `0`):
      ```text
      collected 73 items
      ...
      tests/test_cli_diff_bugs.py::TestDiffEngine::test_hashed_and_redacted_path_env_vars_are_standard_diffs PASSED [ 71%]
      tests/test_cli_diff_bugs.py::TestDiffEngine::test_unhashable_package_versions_diff_without_type_error PASSED [ 72%]
      tests/test_cli_diff_bugs.py::TestDiffEngine::test_bool_and_non_finite_utc_timestamps_not_coerced PASSED [ 73%]
      tests/test_cli_diff_bugs.py::TestDiffEngine::test_suppressed_and_unavailable_env_sentinels_and_path_exclusion PASSED [ 75%]
      ...
      ============================== 73 passed in 4.05s ==============================
      ```
  - Result: pass

- [x] V-02 validates E-02
  - Required evidence: Pasted `git diff src/pubrun/analysis/regression.py tests/test_diff_regression.py` and pasted `python -m pytest tests/test_diff_regression.py -v` output (exit code `0`) confirming NUL-byte paths return `None`, empty and whitespace-only `run_dir` values ignore CWD `events.jsonl`, mixed-case identical hexadecimal SHA-256 digests do not emit `content_changed`, and case-sensitive non-hex digests still detect case changes.
  - Observed evidence:
    - `git diff src/pubrun/analysis/regression.py` (plus three new regression tests in `tests/test_diff_regression.py`):
      ```diff
      diff --git a/src/pubrun/analysis/regression.py b/src/pubrun/analysis/regression.py
      --- a/src/pubrun/analysis/regression.py
      +++ b/src/pubrun/analysis/regression.py
      @@ -35,6 +35,7 @@ _MAX_OPEN_PHASE_STACK: int = 256
       _HEX_SHA_RE = re.compile(r"^[0-9a-fA-F]{7,64}$")
      +_HEX_DIGEST_RE = re.compile(r"^[0-9a-fA-F]+$")
      @@ -146,7 +147,7 @@ def _open_regular_file_binary(path: Path) -> Optional[Any]:
           try:
               st = os.lstat(path)
      -    except OSError:
      +    except (OSError, ValueError):
               return None
      @@ -154,7 +155,7 @@ def _open_regular_file_binary(path: Path) -> Optional[Any]:
           try:
               fd = os.open(str(path), flags)
      -    except OSError:
      +    except (OSError, ValueError):
               return None
      @@ -180,7 +181,7 @@ def read_phase_timings(events_path: Optional[Union[str, Path]]) -> Dict[str, Dic
           raw_str = str(events_path)
      -    if not raw_str:
      +    if not raw_str.strip():
               return {}
      @@ -298,13 +299,23 @@ def read_phase_timings(events_path: Optional[Union[str, Path]]) -> Dict[str, Dic
      +def _events_path_for_run_dir(run_dir: Optional[Union[str, Path]]) -> Optional[Path]:
      +    """Return ``Path(run_dir) / 'events.jsonl'`` or ``None`` when *run_dir* is absent or blank."""
      +    if run_dir is None:
      +        return None
      +    raw = str(run_dir)
      +    if not raw.strip():
      +        return None
      +    return Path(raw) / "events.jsonl"
      +
       def diff_phase_timings(
           run_dir_a: Optional[Union[str, Path]],
           run_dir_b: Optional[Union[str, Path]],
       ) -> Dict[str, Any]:
      -    path_a = (Path(run_dir_a) / "events.jsonl") if run_dir_a is not None else None
      -    path_b = (Path(run_dir_b) / "events.jsonl") if run_dir_b is not None else None
      +    path_a = _events_path_for_run_dir(run_dir_a)
      +    path_b = _events_path_for_run_dir(run_dir_b)
      @@ -398,6 +409,14 @@ def diff_phase_timings(
      +def _normalize_digest_value(raw: str) -> str:
      +    """Strip *raw* and lowercase it only when it is pure hexadecimal."""
      +    stripped = raw.strip()
      +    if _HEX_DIGEST_RE.fullmatch(stripped):
      +        return stripped.lower()
      +    return stripped
      @@ -410,22 +429,22 @@ def _extract_canonical_digest(rec: Dict[str, Any]) -> Optional[Tuple[str, str]]:
      -            return (alg_str, val.strip())
      +            return (alg_str, _normalize_digest_value(val))
      -        return ("sha256", sha256.strip())
      +        return ("sha256", _normalize_digest_value(sha256))
      -        return ("md5", md5.strip())
      +        return ("md5", _normalize_digest_value(md5))
      -            return (alg.strip().lower(), val.strip())
      +            return (alg.strip().lower(), _normalize_digest_value(val))
      ```
    - `python3 -m pytest tests/test_diff_regression.py -v` (exit code `0`):
      ```text
      collected 25 items
      ...
      tests/test_diff_regression.py::TestPhaseTimingDeltas::test_nul_byte_paths_return_none_and_empty_timings PASSED [ 24%]
      tests/test_diff_regression.py::TestPhaseTimingDeltas::test_empty_and_whitespace_run_dir_ignore_cwd_events_jsonl PASSED [ 28%]
      ...
      tests/test_diff_regression.py::TestDataFilesDeltasAndNormalization::test_hex_digest_case_insensitive_while_non_hex_preserves_case PASSED [ 52%]
      ...
      ============================== 25 passed in 0.39s ==============================
      ```
  - Result: pass

- [x] V-03 validates E-03
  - Required evidence: Pasted `git diff src/pubrun/analysis/render.py tests/test_render.py` and pasted `python -m pytest tests/test_render.py -v` output (exit code `0`) confirming ANSI OSC/CSI sequences in manifest keys/values/path items/notes are stripped in both `_render_inline` and `_render_table`, `_format_array_diff` colors and multi-line JSON indentation in `_fmt` are preserved, unhashable list-of-dict diffs render without `TypeError` at `depth="standard"`, and malformed `None`/non-dict buckets, non-dict `mod`, missing `mod["type"]`, and non-list `added`/`removed` fields do not crash.
  - Observed evidence:
    - `git diff src/pubrun/analysis/render.py` summary (plus four new regression tests in `tests/test_render.py::TestRenderEdgeHardening`):
      ```diff
      diff --git a/src/pubrun/analysis/render.py b/src/pubrun/analysis/render.py
      --- a/src/pubrun/analysis/render.py
      +++ b/src/pubrun/analysis/render.py
      @@ -10,2 +10,3 @@ from typing import Any, Dict, Iterable, List, Optional, TextIO, Tuple
      +from pubrun.analysis.diff import _tag as _tag
       from pubrun.report.output import use_color as _output_use_color
      @@ -16,2 +17,3 @@ _ANSI_ANY_ESC_RE = re.compile(
      +_LINE_SPLIT_RE = re.compile(r"\r\n|\r|\n")
      @@ -170,5 +165,12 @@ def _truncate_ansi_aware(text: str, max_length: int) -> str:
      -def _fmt(val: Any, max_length: int, wrap: bool) -> str:
      -    s = json.dumps(val, indent=2) if isinstance(val, (dict, list)) else str(val)
      +def _sanitize_multiline_text(value: str) -> str:
      +    """Strip ANSI escapes and ASCII control characters line-by-line while preserving indentation."""
      +    return "\n".join(_sanitize_patch_line(line) for line in _LINE_SPLIT_RE.split(value))
      +
      +def _fmt(val: Any, max_length: int, wrap: bool, *, sanitize: bool = True) -> str:
      +    """Format a value for display, handling sanitization and truncation or wrapping."""
      +    s = json.dumps(val, indent=2, default=str) if isinstance(val, (dict, list)) else str(val)
      +    if sanitize:
      +        s = _sanitize_multiline_text(s)
      @@ -630,2 +632,8 @@ def _render_extensions(
      +def _dict_bucket(report: Dict[str, Any], key: str) -> Dict[str, Any]:
      +    """Return a dict bucket from *report*, falling back to ``{}`` for ``None`` or non-dict values."""
      +    raw = report.get(key)
      +    return raw if isinstance(raw, dict) else {}
      ```
      (`_render_inline`, `_summarize_change`, and `_render_table` use `_dict_bucket`, guard non-dict `mod`, use `mod.get("type")`, guard non-list `added`/`removed`/`old`/`new`, sanitize keys/items/cells/`old`/`new`/`note` with `_sanitize_untrusted_text`, and pass `sanitize=False` to `_fmt` only on `_format_array_diff` output lines.)
    - `python3 -m pytest tests/test_render.py -v` (exit code `0`):
      ```text
      collected 33 items
      ...
      tests/test_render.py::TestRenderEdgeHardening::test_ansi_osc_csi_and_controls_stripped_inline_and_table PASSED [ 90%]
      tests/test_render.py::TestRenderEdgeHardening::test_fmt_preserves_multiline_json_indentation_and_array_diff_colors PASSED [ 93%]
      tests/test_render.py::TestRenderEdgeHardening::test_unhashable_list_of_dict_renders_at_standard_depth PASSED [ 96%]
      tests/test_render.py::TestRenderEdgeHardening::test_malformed_buckets_mod_entries_and_non_list_fields_do_not_crash PASSED [100%]

      ============================== 33 passed in 0.25s ==============================
      ```
  - Result: pass

- [x] V-04 validates E-04
  - Required evidence: Pasted runner output showing exit code `0` for `python -m pytest tests/test_cli_diff_bugs.py tests/test_diff_regression.py tests/test_diff_usability.py tests/test_render.py tests/test_diag_diff_cli.py` and all three `mypy` commands (host, `--platform win32`, `--platform darwin`) on `src/pubrun/analysis/diff.py src/pubrun/analysis/regression.py src/pubrun/analysis/render.py`.
  - Observed evidence:
    - `python3 -m pytest tests/test_cli_diff_bugs.py tests/test_diff_regression.py tests/test_diff_usability.py tests/test_render.py tests/test_diag_diff_cli.py -p randomly` (exit code `0`, `--randomly-seed=4195670329`):
      ```text
      collected 159 items

      tests/test_cli_diff_bugs.py ............................................ [ 27%]
      .............................                                            [ 45%]
      tests/test_diag_diff_cli.py ................                             [ 55%]
      tests/test_diff_usability.py ............                                [ 63%]
      tests/test_diff_regression.py .........................                  [ 79%]
      tests/test_render.py .................................                   [100%]

      ============================= 159 passed in 11.35s =============================
      ```
    - `mypy`, `mypy --platform win32`, and `mypy --platform darwin` on `src/pubrun/analysis/diff.py src/pubrun/analysis/regression.py src/pubrun/analysis/render.py` (all exit code `0`):
      ```text
      Success: no issues found in 3 source files
      Success: no issues found in 3 source files
      Success: no issues found in 3 source files
      ```
    - Full-repo 3-platform `mypy` (`mypy`, `mypy --platform win32`, `mypy --platform darwin`, all exit code `0`):
      ```text
      Success: no issues found in 92 source files
      Success: no issues found in 92 source files
      Success: no issues found in 92 source files
      ```
    - Full repository test suite (`aw suite`, exit code `0`):
      ```text
      6 workers [3699 items]
      ================= 3698 passed, 1 skipped in 184.26s (0:03:04) ==================
      ```
  - Result: pass

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

Human approval is required before executing this plan. Do not execute until `Status: approved` is set by a human reviewer and all blocking open questions are resolved.

Execution contract:
- Scope fence: edits are declared under `- Scope-Paths:`; any out-of-scope file modified or declared file left unmodified must be justified at finalize with `--scope-reason` or `--scope-ack`.
- Honesty rule: you MUST run every required test and check and paste the actual runner output into `Observed evidence:`; never claim tests or checks passed without running them.
- Commits and push: commit only the paths you modified via `aw commit <plan> -- <paths>`; never push without an explicit human directive.
- Lifecycle transition: once all `E-*` items are `performed` and all `V-*` items are `pass`, the plan must be finalized to `.aw/records/plans/executed/` via `aw ipd finalize`. When executed by a runner, the runner owns `aw ipd finalize`; when executed manually, the executor runs `aw ipd finalize`.
