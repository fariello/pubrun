# IPD: Align configuration, CLI, API, HPC, and README documentation with shipped features

- Date: 2026-11-28
- Kind: child
- Concern: functionality
- Scope: whole project (pubrun)
- Scope-Paths: docs/configuration.md, docs/api.md, docs/cli.md, docs/functional_spec.md, docs/hpc.md, README.md
- Item-Dependencies: executed:scycky, executed:h3m06z
- Status: approved
- Readiness: go-pending-approval
- Review-Depth: standard
- Work-Kind: chore
- Priority: low
- Set: a1128-func
- Order: 3
- Highest E allocated: 04
- Author: Antigravity
- Id: cs3zg3
- Approval: 2026-11-30, recorded via aw ipd set: status set to approved

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md`, including requirement 12 (diagrams).

## Workflow history

- 2026-11-30 approved (aw set): status set to approved
- 2026-11-30 /plan-review (Antigravity (Gemini 4 Neon)): APPROVE WITH REVISIONS APPLIED; PR-201..PR-203
- 2026-11-29 to-review (aw set): demoted reviewed -> to-review: gemini-4-neon-low was not good enough gemini-4-neon-high said so.
- 2026-11-29 /plan-review (Antigravity / Gemini 4 Neon (Low)): APPROVE WITH REVISIONS APPLIED; PR-001, PR-002
- 2026-11-28 /assess functionality (Antigravity): assessed; proposed 2 documentation changes (`FUNC-06`, `FUNC-07`) plus documentation sync for `scycky` and `h3m06z`.

## Goal

Bring `docs/configuration.md`, `docs/api.md`, `docs/cli.md`, `docs/functional_spec.md`, `docs/hpc.md`, and `README.md` into exact parity with every shipped configuration key, Python Application Programming Interface (API) shortcut, Command-Line Interface (CLI) subcommand and flag, High-Performance Computing (HPC) reconciliation behavior, and cleanup contract, and execute the whole-Set `pytest` validation after `scycky` and `h3m06z` complete.

### Documentation parity map

```mermaid
flowchart LR
    DEF["src/pubrun/resources/default.toml + config.py"] --> CFG["docs/configuration.md + docs/api.md"]
    MAIN["src/pubrun/__main__.py + status.py"] --> CLI["docs/cli.md + docs/functional_spec.md + docs/hpc.md"]
    MAIN --> RM["README.md"]
    CFG --> VAL["Whole-Set validation (default.toml key audit + pytest)"]
    CLI --> VAL
    RM --> VAL
```

## Detailed Implementation Checklist (TODO)

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: write for a modest executor that cannot hold much in its head. Each E-item is one step (one concern, about one file, executable in one focused pass) and its V-item names each unit it covers with its own check; a plan stays at about 5 E-items and 8 work Scope-Paths, else split it into more child plans (guidance, `IPD-Z603`). Accepted execution states: blocked, failed, pending, performed; terminal gate demands 'performed'.

### Task group 1: Configuration and Python API documentation parity

- [ ] E-01 Update `docs/configuration.md` and `docs/api.md` to document `[core].group` (including as the fifth `pubrun.start()` flat shortcut), `[capture.exec]` (`max_executable_hash_bytes`, `probe_version`), and `PUBRUN_ALLOW_NESTED` / `PUBRUN_PARENT_RUN_ID`
  - Depends on: none
  - Expected outcome: Every key present in `src/pubrun/resources/default.toml` is documented accurately in `docs/configuration.md`; both `docs/configuration.md` and `docs/api.md` list all five `_CORE_SHORTCUTS` (`profile`, `output_dir`, `auto_start`, `meta_ref`, `group`) matching `src/pubrun/config.py::_CORE_SHORTCUTS` and `src/pubrun/core.py::start`; and `PUBRUN_ALLOW_NESTED` / `PUBRUN_PARENT_RUN_ID` appear in the environment variables reference.
  - Execution state: pending

### Task group 2: CLI, functional specification, and HPC documentation sync

- [ ] E-02 Update `docs/cli.md`, `docs/functional_spec.md`, and `docs/hpc.md` to document `pubrun exec --file-level sample_hash`, `exec` `--preflight` executable/container checks, `pubrun --info` `force_console`, reconciliation visibility in `inspect`/`show` (text and `--json`), and `high`-confidence `run_id`-verified remote-lock cleanup semantics for `pubrun clean`
  - Depends on: none
  - Expected outcome: `docs/cli.md` and `docs/functional_spec.md` list all six `--file-level` values (`none`, `name`, `stat`, `realpath`, `sample_hash`, `hash`) for `pubrun exec`; document read-only offline `entrypoint_executable` and local `entrypoint_container_image` verification under `pubrun inspect --preflight` and `pubrun rerun --preflight` for `exec` runs; note `force_console` in `pubrun --info` output; document that `pubrun inspect` / `--last-failed` and `pubrun show` honor valid `reconciliation.json` sidecars without mutating `manifest.json` (including `<status> (reconciled)` / `Reconciled` summary lines and the additive `--json` `"effective_status"` and 7-key `"reconciliation"` fields); and document (alongside `docs/hpc.md`) that `pubrun clean` deletes a remote-locked run without `--force-remote-locks` only when a valid `high`-confidence `reconciliation.json` has a non-empty `run_id` matching `.pubrun.lock` (or `manifest.json`), while `"medium"`/`"low"` confidence, mismatched/missing `run_id`, and unverified remote locks still require `--force-remote-locks` and non-bypassable guards remain strictly enforced.
  - Execution state: pending

### Task group 3: `README.md` CLI Reference and feature summary refresh

- [ ] E-03 Update `README.md` to add a `### pubrun roots` subsection, document `pubrun status` multi-root and array flags (`--all-roots`, `--job`, `--group`/`--no-group`), mention `sample_hash` / directory fingerprinting, and refresh the `Recently shipped` summary
  - Depends on: none
  - Expected outcome: Every top-level read command listed in `README.md` (`status`, `show`, `inspect`, `diff`, `methods`, `roots`, `res`) has a clear CLI Reference entry; cluster/array flags and `sample_hash` are discoverable from `README.md`; and all edited user-facing documentation (`README.md`, `docs/*.md`) contains zero em dashes (`—`) and zero en dashes (`–`).
  - Execution state: pending

### Task group 4: Cross-document parity check and whole-Set test validation

- [ ] E-04 Verify section-scoped `default.toml`-to-`docs/configuration.md` key completeness, zero em/en dashes across edited user-facing docs, and run the full `pytest` suite as the whole-Set regression check
  - Depends on: E-01, E-02, E-03
  - Expected outcome: A section-scoped key-audit script (parsing `### \`[<section>]\`` headings and ``| `<key>` |`` table rows in `docs/configuration.md`, not bare whole-file substring search) confirms every leaf key in `src/pubrun/resources/default.toml` is documented in its own section table in `docs/configuration.md`; a programmatic dash check confirms zero em/en dashes in the six edited user-facing documentation files; and the full repository `pytest` suite passes with zero failures.
  - Execution state: pending

## Project conventions discovered (Step 0)

- User-facing prose (`README.md`, `docs/*.md`) MUST NOT contain em dashes (`—`) or en dashes (`–`) per `AGENTS.md`.
- Follow `.aw/system/workflows/technical-writing/technical-writing.md`: define acronyms on first use, keep prose concise and factual, and keep documented defaults strictly aligned with `src/pubrun/resources/default.toml`.
- Cite code by symbol (`path::Symbol`) or quoted content string, never bare line numbers (`IPD-C801`).

## Findings

| ID | Severity | Remediation Risk | Summary |
|---|---|---|---|
| `FUNC-06` | Medium | Low (`usability`) | `docs/configuration.md` and `docs/api.md` omit `[core].group` as a `pubrun.start()` flat shortcut, omit `[capture.exec]`, and omit `PUBRUN_ALLOW_NESTED` / `PUBRUN_PARENT_RUN_ID`. |
| `FUNC-07` | Low | Low (`usability`) | `README.md` CLI Reference omits `pubrun roots`, `pubrun status` cluster flags (`--all-roots`, `--job`, `--group`/`--no-group`), and `sample_hash` / directory fingerprinting. |

## Proposed changes (ordered, validatable)

1. **`docs/configuration.md` and `docs/api.md`**: Add `group` to the `### \`[core]\`` table and update the four-shortcut statement to list all five shortcuts (`profile`, `output_dir`, `auto_start`, `meta_ref`, `group`); add a `### \`[capture.exec]\`` table documenting `max_executable_hash_bytes` (`67108864`) and `probe_version` (`true`); document `PUBRUN_ALLOW_NESTED` and `PUBRUN_PARENT_RUN_ID` in the `## Environment Variables` table.
2. **`docs/cli.md`, `docs/functional_spec.md`, and `docs/hpc.md`**: Add `sample_hash` to `pubrun exec --file-level` documentation; document `exec` binary/container checks in `--preflight` and `force_console` in `pubrun --info`; document `reconciliation.json` support in `pubrun inspect` and `pubrun show` (both text and additive `--json` `"effective_status"` / `"reconciliation"` fields); and document `pubrun clean`'s exact `high`-confidence plus matching-`run_id` rule for remote-locked runs versus `"medium"`/`"low"` confidence and unverified remote-host locks.
3. **`README.md`**: Add `### pubrun roots`, add `--all-roots`, `--job`, and `--group`/`--no-group` examples under `### pubrun status`, mention `sample_hash` / directory fingerprinting, and refresh `Recently shipped` to include `pubrun exec`, `pubrun bundle`, `pubrun roots`, and `pubrun status --reconcile`.
4. **Whole-Set verification**: Run the section-scoped `default.toml`-vs-`docs/configuration.md` key-coverage check, the em/en dash check on all six edited files, and the full `pytest` test suite.

## Deferred / out of scope (with reason)

- Generating hosted Sphinx / MkDocs API documentation remains a separate roadmap item (`README.md` Roadmap #1).
  - Carrier-Declined: tracked as a separate long-term roadmap item in `README.md` (Roadmap #1); out of scope for Set `a1128-func` documentation parity.

## Scope check

- Over-scope: none. Only the six documentation files needed for `FUNC-06`, `FUNC-07`, and `scycky`/`h3m06z` doc sync are in scope.
- Under-scope: none. Also performs the whole-Set `pytest` regression check assigned by orchestrator `zhx4y0`.

## Required tests / validation

Run the section-scoped `default.toml` key-coverage check, the em/en-dash check on all six edited documentation files, and the full repository `pytest` suite; paste actual command output.

## Spec / documentation sync

This child IPD IS the documentation synchronization pass for Set `a1128-func` (`scycky`, `h3m06z`, `FUNC-06`, and `FUNC-07`).

## Open questions

None.

## Validation and cross-check (verify before reporting done)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'. Runtime-demonstration reachability rule: for each `V-*` item demanding the software be observed acting (such as a run, a dispatch, or a transition)—as distinct from items demanding a diff, a file's content, or a test result, which are reachable by construction—name the code path that produces the observation or the sibling `E-*` that creates it, else the demand is UNDER-SCOPE.

- [ ] V-01 validates E-01
  - Required evidence: Pasted output from a section-scoped key-audit script confirming zero leaf keys in `src/pubrun/resources/default.toml` are missing from their matching `### \`[<section>]\`` table in `docs/configuration.md`, plus pasted `git diff` excerpts showing `[core].group`, `[capture.exec]`, `PUBRUN_ALLOW_NESTED`, `PUBRUN_PARENT_RUN_ID`, and all five `pubrun.start()` shortcuts in `docs/configuration.md` and `docs/api.md`.
  - Observed evidence:
  - Result: pending
- [ ] V-02 validates E-02
  - Required evidence: Pasted `git diff` excerpts from `docs/cli.md`, `docs/functional_spec.md`, and `docs/hpc.md` confirming `sample_hash` on `pubrun exec --file-level`, `exec` `--preflight` executable/container checks, `pubrun --info` `force_console`, `reconciliation.json` support in `inspect`/`show` (including `--json` `"effective_status"` and `"reconciliation"`), and `high`-confidence plus matching-`run_id` remote-lock cleanup semantics for `pubrun clean`.
  - Observed evidence:
  - Result: pending
- [ ] V-03 validates E-03
  - Required evidence: Pasted `git diff` excerpts from `README.md` showing `pubrun roots`, `--all-roots`, `--job`, `--group`/`--no-group`, `sample_hash`, and the updated `Recently shipped` summary, plus pasted zero-match output from checking all six edited documentation files for em (`—`) and en (`–`) dashes.
  - Observed evidence:
  - Result: pending
- [ ] V-04 validates E-04
  - Required evidence: Pasted command outputs covering each unit: (1) section-scoped `src/pubrun/resources/default.toml` vs `docs/configuration.md` key-audit script reporting zero missing section tables or key rows; (2) Unicode em/en-dash check across `docs/configuration.md`, `docs/api.md`, `docs/cli.md`, `docs/functional_spec.md`, `docs/hpc.md`, and `README.md` reporting zero matches; and (3) full `python -m pytest` run output showing `tests/test_reconcile_consumers.py`, `tests/test_exec_consumers.py`, `tests/test_tui.py`, and the complete repository suite passing with zero failures and zero errors.
  - Observed evidence:
  - Result: pending

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

Do not execute until approved by a human (`- Status: approved`), all blocking open questions are resolved (zero open questions), and both `scycky` and `h3m06z` reach `executed`. Execute under the repository execution contract: commit only named `Scope-Paths` via `aw commit <plan> -- <paths>` (justifying any out-of-scope edit with `--scope-reason` or unmodified path with `--scope-ack` if needed), never push without explicit human instruction, paste actual runner and test outputs into `Observed evidence`, keep user-facing docs free of em/en dashes, and once all `E-*` and `V-*` items pass, let the runner own the post-gate lifecycle transition in a managed lane or run `aw ipd finalize` if executing by hand.
