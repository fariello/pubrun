# Review findings: plan ycln5u

- Subject-Id: ycln5u
- Subject-Type: ipd
- Reviewed-At: 2026-11-29
- Reviewer: Antigravity
- Verdict: APPROVE WITH REVISIONS APPLIED

## Round 1

### Proofreading

#### Changes
| Location | Old text summary | New text summary | Reason |
|---|---|---|---|
| `## Goal` (Mermaid diagram) | Unquoted node labels containing `#`, `:`, `+`, `/` | Quoted all Mermaid node labels | Prevent Mermaid syntax errors (PR-004) |
| `## Detailed Implementation Checklist (TODO)` | No mention of sibling `499yzi` overlap on `details.py` empty-state widgets | Added sibling overlap rule referencing `499yzi` E-03 (`#pkg-empty-state`, `#sub-empty-state`) | Prevent duplicate empty-state widgets if `499yzi` executes first (PR-002) |
| `## Deferred / out of scope (with reason)` | Deferred `UX-17` bullet lacked `Carrier: 6ypa0q` | Added `- Carrier: 6ypa0q` | Satisfies `check.ipd-uncarried-obligation` (PR-001) |
| `## Approval and execution gate` | Omitted never-push rule, `--scope-reason`/`--scope-ack`, and conditional `aw ipd finalize` ownership | Expanded with full S7 execution contract | Satisfies Plan Review S7 execution contract (PR-003) |

#### Issues
| ID | Location | Ambiguity | Information needed | Recommended answer | Recommendation strength |
|---|---|---|---|---|---|

### Step T

1. No. Changes are confined to TUI widgets; no spec or public CLI/API/file-format contract changes.
2. No. Does not touch private-data guards, commit helpers, worktree isolation, or sandbox code.
3. Moderate. Touches 6 TUI widget files + 1 test file across 4 task groups (5 E-items) -> `standard` tier.
4. Yes. `- Scope-Paths:` lists all 7 files.
5. Moderate. Could regress TUI widget behavior or duplicate sibling `499yzi` empty-state widgets if not guarded.

### Step R1

- Checked: `src/pubrun/config.py::resolve_config_with_provenance`, `src/pubrun/report/crash_diag.py::diagnose_run`, `format_crash_banner`, `src/pubrun/analysis/regression.py::build_regression_deltas`, and all cited methods in `sidebar.py`, `details.py`, `diff.py`, `config.py`, `resources.py`, and `actions.py`.
- Verified: every cited symbol resolves cleanly.

### Step R2

- Checked: E/V bijection (`E-01`..`E-05` <-> `V-01`..`V-05`), `- Scope-Paths:`, `- Item-Dependencies: executed:dri5dn`, deferred carrier (`PR-001`), and S7 execution contract (`PR-003`).

### Step R3

- Checked: security and privacy across all 5 E-items. Markup escaping (`rich.text.Text` / `_escape_markup`) prevents Rich/Textual markup injection; `ConfigPanel` avoids silently persisting `PUBRUN_*` env overrides into `.pubrun.toml`; no network calls, secrets, or privilege boundaries touched.

### Step R4

- Checked: architecture, anti-regression, testing, right-sizing, and cross-plan overlap with `499yzi` (`PR-002`). All 5 E-items reuse canonical modules (`crash_diag`, `regression`, `config.resolve_config_with_provenance`) and have behavioral pytest + mypy validation.

### Step S5

- Checked: `## Open questions` (none), `## Deferred / out of scope (with reason)` (`UX-17` now carries `Carrier: 6ypa0q`), and findings `PR-001`..`PR-004` (all fixed in place, Low Remediation Risk). Zero blocking open questions remain.

### Findings

| ID | Severity | Scope | Area | Evidence | Finding | Remediation Risk | Decision | Resolution |
|---|---|---|---|---|---|---|---|---|
| PR-001 | MEDIUM | UNDER-SCOPE | `check.ipd-uncarried-obligation` | `.aw/records/plans/pending/20261128-a1128-uiux-02-ycln5u-improve-tui-empty-states-search-shortcuts-crash-diff-parity.ipd.md:112` (`## Deferred / out of scope (with reason)`) | Deferred `UX-17` bullet lacked a durable `- Carrier: 6ypa0q` declaration, which fails `aw ipd lint --phase review-finalize`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Added `- Carrier: 6ypa0q` (recommendation strength: `very strong`). |
| PR-002 | MEDIUM | IN-SCOPE | R4 Sibling overlap | `.aw/records/plans/pending/20261128-a1128-uiux-02-ycln5u-improve-tui-empty-states-search-shortcuts-crash-diff-parity.ipd.md:42` (`E-01`) vs `.aw/records/plans/pending/20261128-a1128-sdoc-03-499yzi-improve-tui-labels-archive-warning-empty-states-and-help.ipd.md:92` (`E-03`) | Both `ycln5u` E-01 and sibling `499yzi` E-03 add empty-state `Static` banners for `#packages-table` and `#subprocesses-table` in `src/pubrun/tui/widgets/details.py`; `ycln5u` lacked a sibling-overlap guard. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Added sibling-overlap rule instructing the executor to reuse `#pkg-empty-state`/`#sub-empty-state` if `499yzi` already shipped them (recommendation strength: `strong`). |
| PR-003 | LOW | UNDER-SCOPE | Plan Review S7 execution contract | `.aw/records/plans/pending/20261128-a1128-uiux-02-ycln5u-improve-tui-empty-states-search-shortcuts-crash-diff-parity.ipd.md:166` (`## Approval and execution gate`) | Execution gate omitted explicit never-push rule, `--scope-reason`/`--scope-ack` justification, and conditional runner/executor ownership of `aw ipd finalize`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Updated `## Approval and execution gate` with the complete S7 execution contract (recommendation strength: `very strong`). |
| PR-004 | LOW | IN-SCOPE | Technical writing req. 12 (Mermaid) | `.aw/records/plans/pending/20261128-a1128-uiux-02-ycln5u-improve-tui-empty-states-search-shortcuts-crash-diff-parity.ipd.md:28` (`## Goal`) | Mermaid node labels contained unquoted `#`, `:`, `+`, and `/` characters. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Quoted all Mermaid node labels (recommendation strength: `strong`). |
