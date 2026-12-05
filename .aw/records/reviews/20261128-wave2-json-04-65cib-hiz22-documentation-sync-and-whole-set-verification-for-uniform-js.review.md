---
subject: 65cib-hiz22
subject_type: ipd
---
<!-- aw-managed: review metadata lives in .aw/records/meta/65cib-hiz22.jsonl; use aw show 65cib-hiz22; agents read .aw/AGENT_QUICKSTART.md -->
# Review findings: ipd 65cib-hiz22

## Round 1

### Step P

- Checked: the complete text of `.aw/records/plans/pending/20261128-wave2-json-04-65cib-hiz22-documentation-sync-and-whole-set-verification-for-uniform-js.ipd.md` against `.aw/system/workflows/technical-writing/technical-writing.md` requirements 1 through 12 and spec Section 11.1 code citation rules. Working tree was clean (`git status --short` empty), so no pre-review snapshot commit was needed. `aw ipd lint --phase author --agent` exited `0` (`outcome: clean`, `error: 0`, `warning: 0`, `info: 2` for `IPD-C802` em dashes on line 129) and `aw ipd lint --phase author --citation-anchors --detail` exited `0`. Found two advisory Unicode em dashes (`IPD-C802`), unexpanded first-use `JSON`/`JSONL`/`CLI` acronyms in `Concern:`, an uncaptioned `erDiagram` with mismatched entity names (`CLI_DOCS` instead of actual filenames/steps), and `docs` shorthand (`PR-004`).

### Proofreading

#### Changes
| Location | Old text summary | New text summary | Reason |
|---|---|---|---|
| `### Documentation sync and verification flow` | Uncaptioned `erDiagram` using `CLI_DOCS`, `README_MD`, `ARCH_DOCS`, `FUNC_SPEC` | Added one-sentence caption and `flowchart TD` naming `E-01`, `E-02`, `E-03`, exact filenames, and the five verification gates | Satisfy Technical Writing Standard Requirements 12(b), 12(d), and 12(e) (`PR-004`) |
| `E-01`, `E-02`, `## Project conventions discovered`, `## Findings`, `## Proposed changes` | Generic bullet summaries that missed `docs/cli.md` `inspect` 10-vs-11 key count and `rerun --preflight --json` distinction, `docs/functional_spec.md` lacking a `roots` subsection, and exact builder names in `docs/architecture.md` | Enumerated every affected section in `docs/cli.md`, `README.md`, `docs/architecture.md`, and `docs/functional_spec.md`, including `inspect`/`rerun` distinction and a new `11.23` `roots` subsection | Prevent stale contradictions and missing spec coverage (`PR-002`) |
| `E-03`, `## Required tests / validation`, `V-01`..`V-03` | Prose dash check, unisolated `import pubrun` Command 5 omitting `PYTHONPATH=src`, temp `PUBRUN_OUTPUT_DIR`, `pubrun.report.checks`, and wheel-path check, Command 1 missing 3 Order-02 test files, and two `IPD-C802` em dashes on line 129 | Replaced with concrete runnable Commands 4a/4b and 5a/5b, added `tests/test_diagnostics_seams.py`, `tests/test_reports.py`, and `tests/test_templates.py` to Command 1, tightened `V-01`/`V-02` content checks, and removed the two em dashes | Ensure executable, isolated whole-Set verification and zero lint advisories (`PR-003`, `PR-004`) |
| `## Approval and execution gate` | Contained "Do not expand scope; if additional edits appear necessary, STOP and report." and inverted lifecycle-transition wording | Updated scope fence to the `--scope-reason` / `--scope-ack` declaration contract and aligned conditional runner/executor `aw ipd finalize` wording with reviewed siblings | Satisfy `steps/s7-finalize.md` execution-contract rules (`PR-001`) |

#### Issues
| ID | Location | Ambiguity | Information needed | Recommended answer | Recommendation strength |
|---|---|---|---|---|---|

### Step T

- Checked: front matter, `- Kind: child`, `- Set: wave2-json`, `- Order: 4`, `- Scope-Paths:` (4 documentation files), `- Item-Dependencies: executed:36dax-rof43`, 3 E-items in 2 task groups, backlog item `97har-rur59`, and sibling plans `47kij-mor54` (Order 0), `67mah-boz97` (Order 1, reviewed), `45voc-bof42` (Order 2, reviewed), and `36dax-rof43` (Order 3, reviewed).

1. Yes: updates `docs/functional_spec.md`, `docs/cli.md`, `docs/architecture.md`, and `README.md` (documenting the public `--json`/`--jsonl` envelope and exit-code contract across all seven read commands) and serves as the whole-Set verification gate before orchestrator `47kij-mor54` retires Set `wave2-json`.
2. No: modifies only documentation files (`docs/cli.md`, `docs/architecture.md`, `docs/functional_spec.md`, `README.md`) and runs read-only verification checks.
3. No: 3 cohesive E-items across 2 task groups and 4 documentation files.
4. Yes: `- Scope-Paths:` explicitly lists all 4 files (`docs/cli.md`, `docs/architecture.md`, `docs/functional_spec.md`, `README.md`).
5. Yes: inaccurate public documentation (such as claiming `inspect --json` has ten keys or leaving `roots` missing from `docs/functional_spec.md`), unisolated verification commands that write `./runs` into the checkout or miss `pubrun.report.checks`/wheel-path checks, or a "STOP and report" scope fence would undermine Set `wave2-json` verification and runner execution.

AW-TIER: complex

### Step R1

- Checked: `.aw/records/backlog/graduated/20261128-wave2-json-01-97har-rur59-uniform-json-cli-output.backlog.md`, sibling plans `47kij-mor54`, `67mah-boz97` (reviewed), `45voc-bof42` (reviewed), and `36dax-rof43` (reviewed), `docs/cli.md`, `docs/architecture.md`, `docs/functional_spec.md`, `README.md`, `pyproject.toml`, `.github/workflows/ci.yml`, and `scripts/sanitize_paths.py`.
- Verified: `docs/cli.md`, `docs/architecture.md`, `docs/functional_spec.md`, `README.md`, `pyproject.toml`, and `scripts/sanitize_paths.py` all exist as cited. Discovered three documentation discrepancies: (1) `docs/cli.md:263` says `inspect --json` has "ten top-level keys" and `docs/cli.md:717` claims `rerun --preflight --json`'s `assessment` is the same ten-key object, so adding `pubrun_version` to `inspect --json` (11 keys) while keeping `rerun` out of scope requires updating both sections (`PR-002`); (2) `docs/functional_spec.md` Section 11 has no `roots` subsection at all, while `diff` (`11.9`) omits `--json` entirely (`PR-002`); (3) `65cib-hiz22`'s `E-03` Command 1 omitted three test files checked by Order 02 (`45voc-bof42`), Command 4 was prose for the dash check, and Command 5 omitted `PYTHONPATH=src`, clean `PUBRUN_OUTPUT_DIR` isolation, `pubrun.report.checks`, and the `pyproject.toml` wheel-path check (`PR-003`).

### Step R2

- Checked: E/V bijection (`E-01`..`E-03` <-> `V-01`..`V-03`), `- Scope-Paths:` fence (4 files), `- Item-Dependencies: executed:36dax-rof43` (matching `47kij-mor54` and transitively depending on `67mah-boz97` and `45voc-bof42`), `- From-Backlog: 97har-rur59`, `## Deferred / out of scope` carrier-declined entries, `## Approval and execution gate`, and runtime-demonstration reachability of `V-01`..`V-03`.
- Found and fixed: `## Approval and execution gate` carried the prohibited "STOP and report" scope-fence wording and inverted runner/executor `aw ipd finalize` ownership (`PR-001`), Command 4b and Command 5b were prose rather than concrete runnable commands (`PR-003`), and `V-01`/`V-02` did not verify the updated content sections (`PR-003`).

### Step R3

- Checked: workspace cleanliness and isolation of verification commands (`E-03` Command 5a must not import a stale site-packages install or create an untracked `./runs/` directory inside the worktree via auto-start on bare `import pubrun`), `scripts/sanitize_paths.py --check --all` path-leak verification, and zero Unicode em/en dashes in user-facing documentation.
- Found and fixed: isolated Command 5a with `PYTHONPATH=src`, stripped ambient `PUBRUN_*` environment variables, a temporary `PUBRUN_OUTPUT_DIR`, and `pubrun.stop()` cleanup, and added `pubrun.report.checks` to the assertion (`PR-003`).

### Step R4

- Checked: accuracy of all documented flags, envelopes, error codes, and module/builder names against `67mah-boz97`, `45voc-bof42`, and `36dax-rof43`; right-sizing (3 focused E-items across 2 task groups and 4 Scope-Paths); and truthfulness of `## Spec / documentation sync`.
- Found and fixed: `PR-001` through `PR-004`.

### Step R5

- Checked: all eight reviewer personas against `.aw/system/workflows/release-review/00-run-protocol.md#Review mindset: the eight reviewer personas`:
  1. QA/QC: caught `docs/cli.md:263` vs `docs/cli.md:717` (`inspect` 11 keys vs `rerun` 10-key `assessment`), missing `roots` subsection in `docs/functional_spec.md`, and prose-only Command 4b / missing Command 5b (`PR-002`, `PR-003`).
  2. Testing/regression: added `tests/test_diagnostics_seams.py`, `tests/test_reports.py`, and `tests/test_templates.py` to Command 1 so whole-Set verification is a strict superset of `67mah-boz97`, `45voc-bof42`, and `36dax-rof43` (`PR-003`).
  3. UI/UX: ensured `docs/cli.md` and `README.md` clearly document zero ANSI escapes on `stdout` even under `FORCE_COLOR=1`/`--color`, empty `stdout` for zero-record `--jsonl`, and `stderr`-only warnings (`PR-002`).
  4. Architect: verified `docs/architecture.md` names `src/pubrun/report/json_output.py` and every structured builder from `45voc-bof42`, and Command 5a checks all four report modules (`json_output`, `diagnostics`, `methods`, `checks`) (`PR-002`, `PR-003`).
  5. Software engineer: isolated Command 5a with `PYTHONPATH=src` and temporary `PUBRUN_OUTPUT_DIR` so bare `import pubrun` never leaves untracked `./runs/` artifacts in the worktree (`PR-003`).
  6. Power user: ensured `docs/cli.md` documents `show config` / `show run config` / `show default config` JSON/JSONL modes, `show logs --json` 10 MiB cap vs unbounded `--jsonl`, `status --jsonl` local-only behavior, and `--json`/`--jsonl` exit `2` conflict rules (`PR-002`).
  7. Novice: ensured zero added Unicode em or en dashes across `docs/cli.md`, `docs/architecture.md`, `docs/functional_spec.md`, and `README.md`, verified by runnable Command 4b (`PR-003`, `PR-004`).
  8. Stakeholder: confirmed `## Approval and execution gate` matches the managed-lane `--scope-reason`/`--scope-ack` and `aw ipd finalize` contract so `aw oc run` / `aw agy run` can execute and retire Set `wave2-json` cleanly (`PR-001`).

### Step R6

- Checked: decomposition and conceptual density of `65cib-hiz22` as Order 04 of Set `wave2-json`. `65cib-hiz22` has 3 cohesive E-items (`E-01` user-facing CLI docs, `E-02` architecture and functional spec docs, `E-03` whole-Set verification) across 4 documentation Scope-Paths. Each item is bounded and executable in one pass. No split is recommended.

### Step R7

- Checked: cross-plan consistency across Set `wave2-json` (`47kij-mor54` Order 00, `67mah-boz97` Order 01 reviewed, `45voc-bof42` Order 02 reviewed, `36dax-rof43` Order 03 reviewed, `65cib-hiz22` Order 04).
- Verified and aligned:
  - With `67mah-boz97` (Order 01): `E-01` and `E-02` match `CLI_JSON_SCHEMA_VERSION = "1.0"`, `pubrun_version`, non-finite float sanitization, `BrokenPipeError`-safe streaming, and stdlib-only `src/pubrun/report/json_output.py`; `E-03` runs `tests/test_json_output.py` and `tests/test_report_subpackage_integrity.py` plus isolated host-import and wheel-path checks.
  - With `45voc-bof42` (Order 02): `E-01` and `E-02` match `MAX_JSON_LOG_BYTES` (10 MiB), `build_show_payload`, `build_lock_only_logs_payload`, `iter_show_section_jsonl`, `build_resources_payload`, `iter_resources_jsonl`, and `build_methods_payload`; `E-03` Command 1 now includes all six test suites from `45voc-bof42` (`test_structured_read_builders.py`, `test_show_sections.py`, `test_methods_multi.py`, `test_diagnostics_seams.py`, `test_reports.py`, `test_templates.py`).
  - With `36dax-rof43` (Order 03): `- Item-Dependencies: executed:36dax-rof43` matches `47kij-mor54`'s dependency table (transitively requiring `67mah-boz97` and `45voc-bof42`); `E-01` and `E-02` match every command, alias (`report`, `resources`, `cpu`, `mem`), `show config` subform, `rerun --preflight --json` exclusion, and `0`/`1`/`2` exit-code rule from `36dax-rof43`.
  - With `47kij-mor54` (Order 00): `65cib-hiz22` fulfills all documentation and whole-Set verification obligations assigned to Order 04 in `47kij-mor54` `## Completion criteria` and `## Cross-IPD validation`.

### Step S5

- Checked: `## Open questions` contains `None.`. All four findings (`PR-001` through `PR-004`) had `Low` overall Remediation Risk, were settled directly from repository documentation, `pyproject.toml`, `.github/workflows/ci.yml`, `steps/s7-finalize.md`, and reviewed sibling plans `67mah-boz97`, `45voc-bof42`, and `36dax-rof43`, and were fixed in place. Zero open, deferred, or unfixed findings remain and zero irreversible decisions require human escalation. The lane outcome JSON carries `"questions": []`.

### Findings

| ID | Severity | Scope | Area | Evidence | Finding | Remediation Risk | Decision | Resolution |
|---|---|---|---|---|---|---|---|---|
| PR-001 | HIGH | IN-SCOPE | `r2-executability.md` / `s7-finalize.md` (prohibited "STOP and report" scope fence and inverted `aw ipd finalize` ownership) | `.aw/records/plans/pending/20261128-wave2-json-04-65cib-hiz22-documentation-sync-and-whole-set-verification-for-uniform-js.ipd.md:153,156` vs `.aw/system/workflows/plan-review/steps/s7-finalize.md:33-46` | Line 153 instructed the executor to "STOP and report" if an additional edit appears necessary (prohibited by the 2026-09-01 maintainer ruling in `s7-finalize.md:37-46`), and line 156 prioritized executor-run `aw ipd finalize` ahead of managed-lane runner ownership instead of matching the reviewed sibling execution contract (`67mah-boz97`, `45voc-bof42`, `36dax-rof43`). | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Replaced item 2 with the `--scope-reason` / `--scope-ack` declaration wording (stopping only on a genuinely unsafe condition) and aligned item 5 with conditional managed-lane vs direct-execution `aw ipd finalize` ownership (recommendation strength: `very strong`). |
| PR-002 | MEDIUM | IN-SCOPE | `r1-references.md` / `r7-cross-plan.md` (documentation sync gaps and `inspect` vs `rerun` key contradiction) | `.aw/records/plans/pending/20261128-wave2-json-04-65cib-hiz22-documentation-sync-and-whole-set-verification-for-uniform-js.ipd.md:47-66` vs `docs/cli.md:263,717`, `docs/functional_spec.md:531-716`, `docs/architecture.md:340`, `36dax-rof43:58-114` | `E-01` missed updating `docs/cli.md:263` ("ten top-level keys" for `inspect --json`, becoming 11 with `pubrun_version`) and clarifying `docs/cli.md:717` (`rerun --preflight --json`'s `assessment` stays the ten-key `assess_run()` object), omitted `show config` and `report`/`resources` aliases in `E-01`, and `E-02` asked to update a `roots` spec in `docs/functional_spec.md` where no `roots` subsection currently exists. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Updated `E-01`, `E-02`, and `## Project conventions discovered` to enumerate every affected section across all four documentation files, explicitly clarify `inspect` vs `rerun --preflight --json`, name the exact `45voc-bof42` builders for `docs/architecture.md`, and add `### 11.23 Run-Root Registry (roots)` plus shared machine-readable output rules in `docs/functional_spec.md` (recommendation strength: `strong`). |
| PR-003 | MEDIUM | IN-SCOPE | `r2-executability.md` G / `r3-safety.md` (unisolated Command 5, prose Command 4b, missing Order-02 test suites, and weak `V-01`/`V-02` content checks) | `.aw/records/plans/pending/20261128-wave2-json-04-65cib-hiz22-documentation-sync-and-whole-set-verification-for-uniform-js.ipd.md:69-78,113-118,131-145` vs `45voc-bof42:167`, `pyproject.toml:71-74,100-106` | Command 1 omitted `tests/test_diagnostics_seams.py`, `tests/test_reports.py`, and `tests/test_templates.py` (tested by Order 02 `45voc-bof42`); Command 4 left the em/en dash check as prose; Command 5 ran bare `import pubrun` without `PYTHONPATH=src` or temporary `PUBRUN_OUTPUT_DIR` (risking stale site-packages imports and untracked `./runs/` artifacts), omitted `pubrun.report.checks` promised in `E-03:75`, and omitted a runnable wheel-path check; and `V-01`/`V-02` checked only `git diff --stat` and dashes without checking required content. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Added the three missing Order-02 test files to Command 1, added concrete runnable Commands 4b, 5a (isolated subprocess with `PYTHONPATH=src`, clean `PUBRUN_*`, temporary `PUBRUN_OUTPUT_DIR`, `pubrun.stop()`, and all four report modules), and 5b (wheel-path check), and tightened `V-01`..`V-03` required evidence (recommendation strength: `strong`). |
| PR-004 | LOW | IN-SCOPE | `p-proofread.md` / `technical-writing.md` Reqs 1, 12(b)/(d)/(e) and `IPD-C802` | `.aw/records/plans/pending/20261128-wave2-json-04-65cib-hiz22-documentation-sync-and-whole-set-verification-for-uniform-js.ipd.md:5,31-39,109,129` | Line 129 carried two advisory Unicode em dashes (`IPD-C802`); the Mermaid diagram lacked a caption and used `CLI_DOCS`/`ARCH_DOCS`/`FUNC_SPEC` entity labels not matching the text; `Concern:` used `CLI` and `JSON`/`JSONL` before expansion; and `docs` shorthand appeared in prose. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Removed the two em dashes on the validation-state rule line, replaced the diagram with a captioned `flowchart TD` naming `E-01`/`E-02`/`E-03`, exact filenames, and the five verification gates, expanded acronyms on first use, and replaced `docs` shorthand (recommendation strength: `strong`). |

### Decisions

| ID | Question | Chosen | Alternatives considered | Basis | Reversible |
|---|---|---|---|---|---|
| D-1 | Review tier for `65cib-hiz22` | `complex` | `standard`, `simple` | Updates four public/spec documentation files (`docs/cli.md`, `docs/architecture.md`, `docs/functional_spec.md`, `README.md`) and serves as the Order 04 whole-Set verification gate for Set `wave2-json`, requiring R5, R6, and R7 checks alongside reviewed siblings `67mah-boz97`, `45voc-bof42`, and `36dax-rof43`. | yes |
| D-2 | How to document `pubrun roots` in `docs/functional_spec.md` | Add a concise `### 11.23 Run-Root Registry (roots)` subsection beside `11.22` covering `list`, `add`, `remove`, `prune`, `--json`/`--jsonl`, and exit `2` rules | Omit `roots` from `docs/functional_spec.md` or fold it into `11.11 status` | `docs/functional_spec.md` Section 11 currently has no `roots` subsection while `E-02` and `97har-rur59` explicitly include `roots` among the seven read commands. | yes |
| D-3 | Whether to keep `- Item-Dependencies: executed:36dax-rof43` or add `67mah-boz97` and `45voc-bof42` explicitly | Keep `- Item-Dependencies: executed:36dax-rof43` | Expand to `executed:67mah-boz97, executed:45voc-bof42, executed:36dax-rof43` | `47kij-mor54` (Order 00) declares `65cib-hiz22` depends on `03` (`36dax-rof43`), and `36dax-rof43` already depends on `executed:67mah-boz97, executed:45voc-bof42`, enforcing the exact same transitive order without diverging from the orchestrator table. | yes |

### Step S6

- Checked: neither the `E-*`/`V-*` item sets nor `- Scope-Paths:` nor `- Item-Dependencies:` changed during Round 1. Swept the complete revised plan end-to-end across front matter, Mermaid diagram, `E-01`..`E-03`, `## Project conventions discovered`, `## Findings`, `## Proposed changes`, `## Required tests / validation`, `## Spec / documentation sync`, `V-01`..`V-03`, and `## Approval and execution gate`. Verified `aw ipd lint --phase review-finalize --agent`, `aw check plans`, and `aw check reviews` cleanly. No further pass is needed.

AW-REVIEW: DONE
