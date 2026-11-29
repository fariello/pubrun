# Review findings: ipd 26vvpj

- Subject-Id: 26vvpj
- Subject-Type: ipd
- Reviewed-At: 2026-11-29
- Reviewer: Gemini 4 Neon (Low)
- Verdict: APPROVE WITH REVISIONS APPLIED

## Round 1

### Step P

- Checked: Complete text, front matter, Mermaid flowchart diagram, `E-01`..`E-05`, `Project conventions discovered`, `Findings`, `Proposed changes`, `Deferred / out of scope`, `Scope check`, `Required tests / validation`, `Spec / documentation sync`, `Open questions` (`OQ-01`), `V-01`..`V-05`, and `Approval and execution gate` of `.aw/records/plans/pending/20261128-a1128-uiux-03-26vvpj-improve-cli-prompt-filter-consistency-typo-suggestions-and-p.ipd.md` against `.aw/system/workflows/technical-writing/technical-writing.md` and `.aw/system/workflows/plan-review/steps/p-proofread.md`.

### Proofreading

#### Changes

| Location | Old text summary | New text summary | Reason |
|---|---|---|---|
| `Findings` (`UX-14`) & `Proposed changes` item 3 | Claimed `parse_duration` rejects whitespace between number and unit (e.g. `"10 m"`) | Clarified that `parse_duration` currently relies on `float()` whitespace tolerance rather than explicit `.strip()` normalization and lacks test coverage for `"10 m"` | Evidence accuracy (Check R1) |
| `Proposed changes` item 4 | Widened `diff()` outer parameters to `Union[str, os.PathLike]` without mentioning inner `_load()` | Added widening of inner `_load(d: Union[str, os.PathLike]) -> dict` so `mypy` passes cleanly | Executability and type-check accuracy (Check R2/R4) |
| `Approval and execution gate` | Instructed a hand-rolled move to `.aw/records/plans/executed/` and omitted explicit `never push`, resolved-OQ, and `--scope-reason`/`--scope-ack` clauses | Replaced with full execution contract: resolved blocking OQs, scope-fence justification (`--scope-reason`/`--scope-ack`), HARD MUST pasted runner output, `aw commit` + never push, and conditional runner/executor `aw ipd finalize` ownership | Execution contract compliance (Check R2/S7) |

#### Issues

| ID | Location | Ambiguity | Information needed | Recommended answer | Recommendation strength |
|---|---|---|---|---|---|
| (none) | - | No unresolved ambiguities remain after in-place revisions. | None | None | very strong |

### Step T

1. Yes: changes CLI behavior (rejecting positional `RUN` + filter flags with exit `2`, adding `--file-level sample_hash`, non-TTY prompt exit `1` + hints, `[WARN ]` prefixes, alphabetical primary commands) and widens `pubrun.diff()` Python API signature and accepted inputs.
2. No: touches `src/pubrun/__main__.py`, `src/pubrun/status.py`, `src/pubrun/report/diagnostics.py`, `src/pubrun/core.py`, and tests; no privacy/commit/worktree/sandbox guard code.
3. No: moderate size (5 execution items across 4 task groups, 4 production files).
4. Yes: `- Scope-Paths:` explicitly lists all 8 production and test files.
5. Yes: changing CLI exit codes on non-TTY prompts and positional `RUN` + filter flags, and modifying `pubrun.diff()` and `clean_runs`, could break existing scripts or callers if done carelessly.

AW-TIER: standard

### Step R1

- Checked: Verified cited symbols and behaviors in `src/pubrun/__main__.py` (`_get_manifest_path`, `_run_clean`, `_run_combined`, `_PRIMARY_COMMANDS`, `_SubcommandAwareArgumentParser`, `cpu_parser`/`mem_parser`/`res_parser` `--last`, `exec_parser` `--file-level`, `--create-config`, `--show-config`), `src/pubrun/report/diagnostics.py` (`parse_duration`), `src/pubrun/core.py` (`diff`, `diff._load`), `src/pubrun/status.py` (`_parse_older_than_days`, `clean_runs`), and prerequisite plan `ycln5u` in `.aw/records/plans/pending/`. Caught factual inaccuracy in `UX-14` (`parse_duration("10 m")` already succeeds via Python's `float("10 ")` tolerance rather than rejecting whitespace) and missing `_load` annotation update in `Proposed changes` item 4 (PR-001, PR-003).

### Step R2

- Checked: Ran `aw ipd lint --phase author --agent` (clean, exit 0) and `aw ipd lint --phase review-finalize --agent` after revisions. Verified 1:1 `E-01`..`E-05` / `V-01`..`V-05` bijection, concrete pasted-evidence requirements, `- Scope-Paths:` completeness, `- Item-Dependencies: executed:ycln5u`, and `## Approval and execution gate`. Fixed hand-rolled `executed/` move instruction and missing execution-contract clauses in the gate (PR-002).

### Step R3

- Checked: Reviewed all proposed CLI and Python API changes for security and privacy. No secrets, authentication, or privilege boundaries are affected. Non-TTY interactive prompts fail closed with exit `1` rather than silently succeeding. `pubrun.diff()` accepts `Path` or direct `manifest.json` file paths within the same local-filesystem trust boundary as its existing `str` argument. No security findings.

### Step R4

- Checked: Verified correctness, anti-regression (`clean_runs()` direct-call behavior preserved for `tests/test_status.py`), KISS reuse (`_out.warn`, `_print_error`, `difflib.get_close_matches`), per-item right-sizing and cohesion (`E-01`..`E-05`), and `## Spec / documentation sync` truthfulness.

### Step S5

- Checked: `OQ-01` is already `- Status: resolved` (`- Blocking: no`, `- Owner: maintainer`, resolved 2026-11-29 by user via `/askme`). No new blocking or non-blocking open questions remain.

### Findings

| ID | Severity | Scope | Area | Evidence | Finding | Remediation Risk | Decision | Resolution |
|---|---|---|---|---|---|---|---|---|
| PR-001 | LOW | IN-SCOPE | R1 / Evidence accuracy | `src/pubrun/report/diagnostics.py::parse_duration:1360-1387` | `Findings` row `UX-14` and `Proposed changes` item 3 claimed `parse_duration` rejects whitespace between number and unit (e.g. `"10 m"`), whereas `float("10 ")` already succeeds in Python. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Corrected `UX-14` and `Proposed changes` item 3 in place to state that `parse_duration` relies on `float()` whitespace tolerance rather than explicit `.strip()` normalization and lacks test coverage for `"10 m"` (very strong). |
| PR-002 | MEDIUM | IN-SCOPE | R2 / S7 Execution contract | `.aw/records/plans/pending/20261128-a1128-uiux-03-26vvpj-improve-cli-prompt-filter-consistency-typo-suggestions-and-p.ipd.md#Approval and execution gate:181` | Gate instructed a hand-rolled move to `.aw/records/plans/executed/` without conditional runner/executor `aw ipd finalize` ownership, and omitted explicit `never push`, resolved-OQ, and `--scope-reason`/`--scope-ack` clauses. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Updated `## Approval and execution gate` in place with the complete execution contract and conditional runner/executor `aw ipd finalize` ownership (very strong). |
| PR-003 | LOW | IN-SCOPE | R2 / R4 Executability | `src/pubrun/core.py::diff._load:409` | `Proposed changes` item 4 widened `diff()` outer parameters to `Union[str, os.PathLike]` but omitted widening inner `_load(d: str) -> dict`, which would fail `mypy`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Updated `Proposed changes` item 4 in place to widen `_load(d: Union[str, os.PathLike]) -> dict` alongside `diff()` (very strong). |
| PR-004 | MEDIUM | IN-SCOPE | R2 / S5 Obligation carrier | `.aw/records/plans/pending/20261128-a1128-uiux-03-26vvpj-improve-cli-prompt-filter-consistency-typo-suggestions-and-p.ipd.md#Deferred / out of scope (with reason):122` | Deferred `UX-18` item lacked a `- Carrier:` or `- Carrier-Declined:` line, failing `check.ipd-uncarried-obligation` at `review-finalize`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Added `- Carrier-Declined:` rationale under the deferred `UX-18` bullet in place (very strong). |

### Decisions

| ID | Question | Chosen | Alternatives considered | Basis | Reversible |
|---|---|---|---|---|---|
| (none) | - | - | - | - | - |
