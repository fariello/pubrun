---
subject: 28joh-zor24
subject_type: ipd
---
<!-- aw-managed: review metadata lives in .aw/records/meta/28joh-zor24.jsonl; use aw show 28joh-zor24; agents read .aw/AGENT_QUICKSTART.md -->
# Review findings: ipd 28joh-zor24

## Round 1

### Step P

- Checked: the complete text of `.aw/records/plans/pending/20261128-wave2-prov-00-28joh-zor24-add-sample-hash-and-mtime-free-directory-fingerprinting-to-c.ipd.md` against `.aw/system/workflows/technical-writing/technical-writing.md` requirements 1 through 12 and spec Section 11.1 citation forms. Working tree was clean (`git status --short` empty), so no pre-review snapshot commit was needed. Preflight `aw ipd lint --phase author --agent` exited `0` (`outcome: clean`, `error: 0`, `warning: 0`, `info: 2` for `IPD-C802` em dashes on line 130), `aw ipd lint --phase author --citation-anchors --detail` exited `0`, and `aw ipd coverage 28joh-zor24` reported `Orchestrator 28joh-zor24 is ready for review.`. Mermaid `flowchart TD` accurately depicts all four child plans (`90juf-cih86`, `97fef-tas23`, `58zob-ged29`, `99teb-qer10`) and their dependencies feeding into Order 00 orchestrator `28joh-zor24`. Added a one-sentence caption above the Mermaid diagram, expanded first uses of `MiB`, `mtime`, `FIFO`, `URI`, and `TUI`, replaced `stdlib-only` shorthand, and removed the two advisory Unicode em dashes on line 130 (`PR-003`).

### Proofreading

#### Changes
| Location | Old text summary | New text summary | Reason |
|---|---|---|---|
| `### Set dependency architecture` | Bare Mermaid `flowchart TD` with no introductory sentence | Added one-sentence caption explaining the four-child dependency sequence into `28joh-zor24` | Align with sibling plans and Technical Writing Standard Requirement 12 (`PR-003`) |
| `- Scope:`, `## Child IPDs`, `## Completion criteria`, `## Cross-IPD validation`, `## Required tests / validation` | Used `stdlib-only` shorthand and omitted hardened deliverables, scope paths, and gates from reviewed children `90juf-cih86`, `97fef-tas23`, `58zob-ged29`, and `99teb-qer10` (`tests/test_reports.py` in `58zob-ged29`, `docs/cli.md` and 6-doc sync in `99teb-qer10`, `verify_digest=True` and regular-file-only sampled dedup in `90juf-cih86`, injective framing / `from_bounds()` / `verify_digest=True` at any level in `97fef-tas23`, `inspect --preflight` / `generate_report_multi` / `None`-safe bounds in `58zob-ged29`, all 14 targeted suites, `-p randomly`, isolated fresh-subprocess lazy-import check, and offline + live wheel-packaging checks in `99teb-qer10`) | Synchronized orchestrator summaries, Scope-Paths overview, completion criteria, cross-IPD validation, and required tests with all four reviewed child plans and replaced `stdlib-only` shorthand | Align orchestrator roll-up with reviewed Set `wave2-prov` children (`PR-002`, `PR-003`) |
| `- Concern:`, `## Completion criteria`, `## Deferred / out of scope`, `## Validation and cross-check` | Left `MiB`, `mtime`, `FIFO`, `URI`, and `TUI` unexpanded at first use; line 130 carried two `IPD-C802` advisory Unicode em dashes | Expanded `mebibytes (MiB)`, `modification-time (mtime)`, `First-In, First-Out named pipes (FIFOs)`, `Uniform Resource Identifiers (URIs)`, and `Textual User Interface (TUI)` at first use and replaced the two em dashes with commas and parentheses | Satisfy Technical Writing Standard Requirement 1 and clear `IPD-C802` advisories (`PR-003`) |
| `## Approval and execution gate` | Three-clause gate omitted open-questions clearance, explicit `- Scope-Paths:` / `--scope-reason`/`--scope-ack` declaration, hard-MUST validation honesty, path-scoped `aw commit` / never-push policy, and conditional manual finalization (`aw ipd lint --phase pre-transition` + `aw ipd finalize 28joh-zor24`) | Replaced with the five-clause orchestrator execution contract covering both automated runner retirement and manual finalization paths | Satisfy `r2-executability.md` and `s7-finalize.md` execution-contract rules (`PR-001`) |

#### Issues
| ID | Location | Ambiguity | Information needed | Recommended answer | Recommendation strength |
|---|---|---|---|---|---|

### Step R1

- Checked: every material citation in `28joh-zor24` against live repository state:
  - All four child IPD filenames in `## Child IPDs`, `E-01`..`E-04`, and `V-01`..`V-04` match exact filenames in `.aw/records/plans/pending/20261128-wave2-prov-0[1-4]-*.ipd.md`.
  - Verified all four children (`90juf-cih86`, `97fef-tas23`, `58zob-ged29`, `99teb-qer10`) are `Status: reviewed` and `Readiness: go-pending-approval`.
  - Verified backlog item `30poc-xor28` resides in `.aw/records/backlog/graduated/20261128-wave2-prov-01-30poc-xor28-sample-hash-dir-fingerprint.backlog.md` (`Status: graduated`, `Graduated-To: wave2-prov`, listing `90juf-cih86, 99teb-qer10, 28joh-zor24, 58zob-ged29, 97fef-tas23`).
  - Verified all 16 cited repository files (`schemas/manifest.schema.json`, `src/pubrun/resources/default.toml`, `src/pubrun/core.py`, `src/pubrun/capture/file_io.py`, `src/pubrun/report/file_evidence.py`, `src/pubrun/report/diagnostics.py`, `src/pubrun/report/methods.py`, `src/pubrun/report/reproducibility.py`, `docs/configuration.md`, `docs/api.md`, `docs/cli.md`, `docs/manifest.md`, `docs/architecture.md`, `docs/functional_spec.md`, `docs/design/file-io-provenance-evaluation.md`, `scripts/sanitize_paths.py`) exist.

### Step R2

- Checked: E/V bijection (`E-01`..`E-04` <-> `V-01`..`V-04`, `Highest E allocated: 04`); orchestrator row check (`IPD-S407`: all 4 rows follow `CONFIRM <id6> REACHED executed` with zero unowned work); orchestrator coverage (`IPD-S408`: `aw ipd coverage 28joh-zor24` passed at preflight and `aw ipd coverage --no-commit --host agy 28joh-zor24` re-verified and updated `- Coverage-Fingerprint:` cleanly after revision); `- Scope-Paths:` covers only the orchestrator file itself; `- Item-Dependencies:` lists all four children (`executed:90juf-cih86, executed:97fef-tas23, executed:58zob-ged29, executed:99teb-qer10`); every `V-*` demands concrete pasted `aw ipd lint --phase post-transition` confirmation on the executed child path (reachable by construction); every item in `## Deferred / out of scope` carries a valid `- Carrier-Declined:`. Expanded `## Approval and execution gate` into the complete five-clause orchestrator execution contract (`PR-001`).

### Step R7

- Checked: all four reviewed child plans in `Set: wave2-prov` side-by-side (`90juf-cih86`, `97fef-tas23`, `58zob-ged29`, `99teb-qer10`) and graduated backlog item `30poc-xor28`:
  - **Requirements coverage:** All requirements of `30poc-xor28` (`level = "sample_hash"`, `on_over_budget = "sample_hash"`, deterministic 3x1 MiB `sampled_3x1mib_v1` never stored in `sha256`, bounded `mtime`-free `dir_fingerprint_v1` for Hive Parquet, Zarr, Arrow, and general directories, downstream consumer support, and documentation) map completely to `90juf-cih86`, `97fef-tas23`, `58zob-ged29`, and `99teb-qer10` with zero gaps or unowned work.
  - **Scope-Paths partition and serialization:** `90juf-cih86` (`schemas/manifest.schema.json`, `src/pubrun/resources/default.toml`, `src/pubrun/core.py`, `src/pubrun/capture/file_io.py`, `tests/test_sample_hash.py`, `tests/test_manifest_schema.py`), `97fef-tas23` (`src/pubrun/capture/dir_fingerprint.py`, `src/pubrun/capture/file_io.py`, `tests/test_dir_fingerprint.py`, `tests/test_file_registration.py`, serialized after `executed:90juf-cih86`), `58zob-ged29` (`src/pubrun/report/{file_evidence,diagnostics,methods,reproducibility}.py`, `tests/test_sample_hash_and_dir_consumers.py`, `tests/test_reports.py`), `99teb-qer10` (`docs/configuration.md`, `docs/api.md`, `docs/cli.md`, `docs/manifest.md`, `docs/architecture.md`, `docs/functional_spec.md`), and `28joh-zor24` (orchestrator plan file only) have cleanly partitioned `Scope-Paths` with the single shared file (`src/pubrun/capture/file_io.py`) explicitly serialized.
  - **Dependency graph and deliverable roll-up:** `90juf-cih86` (`none`), `97fef-tas23` (`executed:90juf-cih86`), `58zob-ged29` (`executed:90juf-cih86, executed:97fef-tas23`), `99teb-qer10` (`executed:90juf-cih86, executed:97fef-tas23, executed:58zob-ged29`), and `28joh-zor24` (`executed:90juf-cih86, executed:97fef-tas23, executed:58zob-ged29, executed:99teb-qer10`) agree verbatim across front matter, `E-01`..`E-04`, `## Child IPDs`, and the Mermaid diagram. Synchronized `- Scope:`, `## Child IPDs`, `## Completion criteria`, `## Cross-IPD validation`, and `## Required tests / validation` with all four reviewed children (`PR-002`).

### Step S5

- Checked: `## Open questions` contains `None.`. All three findings (`PR-001` through `PR-003`) had `Low` overall Remediation Risk and were fixed cleanly in place from repository evidence and the four reviewed child plans, leaving zero open or deferred findings and zero unresolved human decisions. The lane outcome JSON carries `"questions": []`.

### Findings

| ID | Severity | Scope | Area | Evidence | Finding | Remediation Risk | Decision | Resolution |
|---|---|---|---|---|---|---|---|---|
| PR-001 | MEDIUM | IN-SCOPE | `r2-executability.md` / `s7-finalize.md` (Execution contract completeness) | `.aw/records/plans/pending/20261128-wave2-prov-00-28joh-zor24-add-sample-hash-and-mtime-free-directory-fingerprinting-to-c.ipd.md:157-160` vs `.aw/system/workflows/plan-review/steps/r2-executability.md:57-60`, `s7-finalize.md:31-46` | The three-clause execution contract omitted explicit open-questions clearance, `- Scope-Paths:` / `--scope-reason`/`--scope-ack` declaration, hard-MUST validation honesty, path-scoped `aw commit` / never-push rules, and the conditional manual-finalization branch (`aw ipd lint --phase pre-transition` + `aw ipd finalize 28joh-zor24`). | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Replaced the gate clauses with the five-clause orchestrator execution contract covering both automated runner retirement and manual finalization (recommendation strength: `very strong`). |
| PR-002 | MEDIUM | IN-SCOPE | `r7-cross-plan.md` (Child deliverable, Scope-Paths, and verification roll-up sync) | `.aw/records/plans/pending/20261128-wave2-prov-00-28joh-zor24-add-sample-hash-and-mtime-free-directory-fingerprinting-to-c.ipd.md:6,87-97,101-104,122` vs `90juf-cih86:115-123`, `97fef-tas23:68,88-101,112-123`, `58zob-ged29:7,89-120,180`, `99teb-qer10:7,61-63,93-97,136-151` | Orchestrator summaries lagged behind reviewed children (`90juf-cih86` regular-file-only sampled dedup and `verify_digest=True`; `97fef-tas23` injective framing, `from_bounds()`, and `verify_digest=True` at any level; `58zob-ged29` added `tests/test_reports.py`, `generate_report_multi`, and `inspect --preflight`; and `99teb-qer10` added `docs/cli.md`, all 14 targeted suites, `-p randomly`, isolated fresh-subprocess lazy-import check, and offline + live wheel checks). | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Synchronized `- Scope:`, `## Child IPDs`, `## Completion criteria`, `## Cross-IPD validation`, and `## Required tests / validation` with all four reviewed child plans (recommendation strength: `very strong`). |
| PR-003 | LOW | IN-SCOPE | `p-proofread.md` / `technical-writing.md` Reqs 1, 12, and `IPD-C802` | `.aw/records/plans/pending/20261128-wave2-prov-00-28joh-zor24-add-sample-hash-and-mtime-free-directory-fingerprinting-to-c.ipd.md:5-6,35-55,88,95,109,112,130` | Line 130 carried two advisory Unicode em dashes (`IPD-C802`); `### Set dependency architecture` lacked intro prose; `MiB`, `mtime`, `FIFO`, `URI`, and `TUI` were unexpanded on first use; and lines 6 and 88 used `stdlib-only` shorthand. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Replaced the two em dashes on line 130 with commas and parentheses, added diagram intro prose, expanded first-use acronyms, and replaced `stdlib-only` with `Python standard-library-only` (recommendation strength: `strong`). |

### Decisions

| ID | Question | Chosen | Alternatives considered | Basis | Reversible |
|---|---|---|---|---|---|
| D-1 | Review depth for `28joh-zor24` | `orchestrator` (skip Step T) | Rate with Step T | `plan-review.md` step 3 and spec `k3yx72` Section 5.1 specify skipping check T for Order-00 orchestrators (`- Kind: orchestrator`). | yes |

### Step S6

- Checked: Round 1 made surgical reconciliation edits without adding or removing `E-*`/`V-*` items, without changing `- Scope-Paths:` or `- Item-Dependencies:`, and without introducing new open questions or structural ambiguities. Verified `aw ipd coverage --no-commit --host agy 28joh-zor24`, `aw ipd lint --phase review-finalize --agent`, `aw check plans`, and `aw check reviews` cleanly. No additional pass is needed.

AW-REVIEW: DONE
