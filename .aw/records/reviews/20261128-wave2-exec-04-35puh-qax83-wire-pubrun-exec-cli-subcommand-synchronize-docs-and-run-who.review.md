---
subject: 35puh-qax83
subject_type: ipd
---
<!-- aw-managed: review metadata lives in .aw/records/meta/35puh-qax83.jsonl; use aw show 35puh-qax83; agents read .aw/AGENT_QUICKSTART.md -->
# Review findings: ipd 35puh-qax83

## Round 1

### Step P

- Checked: the complete text of `.aw/records/plans/pending/20261128-wave2-exec-04-35puh-qax83-wire-pubrun-exec-cli-subcommand-synchronize-docs-and-run-who.ipd.md` against `.aw/system/workflows/technical-writing/technical-writing.md` requirements 1 through 12 and spec Section 11.1 code citation rules. Working tree was clean (`git status --short` empty), so no pre-review snapshot commit was needed. `aw ipd lint --phase author --agent` exited `0` (`outcome: clean`, `error: 0`, `warning: 0`, `info: 2` for `IPD-C802` em dashes on line 169) and `aw ipd lint --phase author --citation-anchors --detail` exited `0`. Found two advisory Unicode em dashes (`IPD-C802`), unexpanded first-use `JSON`/`JSONL`, `doc` shorthand, and Mermaid diagram omissions relative to hardened `E-01` (`PR-005`).

### Proofreading

#### Changes
| Location | Old text summary | New text summary | Reason |
|---|---|---|---|
| `### CLI dispatch and preprocessing flow` | Mentioned only `_preprocess_argv_with_color` and omitted leading `--` stripping and blank `--input`/`--output` validation | Aligned Mermaid flowchart nodes and validation branch with normative `E-01` text | Satisfy Technical Writing Standard Requirements 12(d) and 12(e) (`PR-005`) |
| `E-01`, `## Project conventions discovered`, `## Findings`, `## Proposed changes` | Omitted `Command groups:` `Setup & run:` update, `{prog_name} exec` `Examples:` epilog, explicit `run_exec(...)` keyword mapping (`probe_version=not args.no_version_probe`), blank `--input`/`--output` validation, and `_run_rerun` `.py`-suffix bug when `sys_argv` is absent on `exec_wrapper` lock files | Hardened `E-01` with exact `Command groups:`, `Examples:`, `25duj-duc54`-aligned `run_exec(...)` call, blank path rejection, and full `exec_wrapper` lock-file `rerun` handling (with and without `sys_argv`) | Fix real `rerun` `.py`-suffix bug, top-level help omission, and `25duj-duc54` parameter alignment (`PR-001`, `PR-002`) |
| `E-02`, `E-03`, `E-04`, `## Required tests / validation`, `## Spec / documentation sync`, `V-01`..`V-04` | Omitted `docs/manifest.md` `timing.cpu_time_seconds` contradiction, `docs/cli.md` global `--no-color` and Exit Codes `126`, `docs/functional_spec.md` env vars (`PUBRUN_PARENT_RUN_ID`/`PUBRUN_ALLOW_NESTED`), `tests/test_cli_seams.py`/`tests/test_cli_negative_paths.py` in Command 1, concrete Command 5 scripts, `PYTHONPATH=src`/clean `PUBRUN_*` isolation, and `pubrun res` / help / lock-only-no-`sys_argv` tests; line 169 carried two `IPD-C802` em dashes | Enumerated every affected documentation section across all 5 docs, expanded `E-02` and Command 1, replaced Command 5 with concrete Commands 5a/5b/5c, isolated `E-02`/`V-01` subprocesses, expanded `JSON`/`JSONL`, and removed the two em dashes | Ensure documentation truthfulness, executable verification commands, complete CLI coverage, and zero lint advisories (`PR-003`, `PR-004`, `PR-005`) |

#### Issues
| ID | Location | Ambiguity | Information needed | Recommended answer | Recommendation strength |
|---|---|---|---|---|---|

### Step T

- Checked: front matter, `- Kind: child`, `- Set: wave2-exec`, `- Order: 4`, `- Scope-Paths:` (7 files), `- Item-Dependencies: executed:83num-weg83, executed:25duj-duc54, executed:43qeh-xad11`, 4 E-items in 3 task groups, backlog item `67vuc-jek67`, and sibling plans `52duv-kig50` (Order 0), `83num-weg83` (Order 1, reviewed), `25duj-duc54` (Order 2, reviewed), and `43qeh-xad11` (Order 3, reviewed).

1. Yes: introduces the public `pubrun exec` CLI subcommand (options, exit-code contract, child-flag preprocessing rules) and updates five specification and user documentation files (`docs/cli.md`, `docs/architecture.md`, `docs/functional_spec.md`, `docs/manifest.md`, `README.md`).
2. Yes: modifies shared argv preprocessing (`_preprocess_argv*`) and lock-file rerun reconstruction in `src/pubrun/__main__.py` and exposes `PUBRUN_PARENT_RUN_ID` / `--nested` and `--no-version-probe` safety controls.
3. No: 4 cohesive E-items across 3 task groups and 7 Scope-Paths wiring CLI, CLI tests, documentation sync, and whole-Set verification.
4. Yes: `- Scope-Paths:` explicitly lists all 7 files (`src/pubrun/__main__.py`, `tests/test_exec_cli.py`, `docs/cli.md`, `docs/architecture.md`, `docs/functional_spec.md`, `docs/manifest.md`, `README.md`).
5. Yes: modifies shared `src/pubrun/__main__.py` preprocessing and `rerun` code paths relied on by every existing `pubrun` subcommand, and integrates all three predecessor children in Set `wave2-exec`.

AW-TIER: complex

### Step R1

- Checked: `.aw/records/backlog/graduated/20261128-wave2-exec-01-67vuc-jek67-pubrun-exec-wrapper.backlog.md`, carrier backlog items (`97har-rur59`, `77pis-van74`, `30poc-xor28`), sibling plans `52duv-kig50`, `83num-weg83` (reviewed), `25duj-duc54` (reviewed), `43qeh-xad11` (reviewed), `src/pubrun/__main__.py`, `docs/cli.md`, `docs/manifest.md`, `docs/architecture.md`, `docs/functional_spec.md`, `README.md`, `pyproject.toml`, `.github/workflows/ci.yml`, `tests/test_cli.py`, and `tests/test_cli_negative_paths.py`.
- Verified: `_preprocess_argv`, `_preprocess_argv_with_color`, `run_parser`, `_run_rerun` (`RunInProgressOrCrashedError` branch), `_PRIMARY_COMMANDS`, `subcommands`, and `pyproject.toml` wheel packages all exist as cited. Discovered three codebase discrepancies: (1) `src/pubrun/__main__.py::_run_rerun:620-624` appends `.py` to `script` when `sys_argv` is absent, which would corrupt non-Python `exec` lock-only fallback commands (`PR-001`); (2) `src/pubrun/__main__.py::main:3714` hardcodes `Command groups:` `Setup & run:` outside `subparsers.choices` (`PR-002`); (3) `docs/manifest.md:70` currently claims `timing.cpu_time_seconds` is "not currently emitted by `pubrun`", and `docs/cli.md:11,1022` and `docs/functional_spec.md:391,712` only document `pubrun run` for `--no-color` pass-through / exit codes and omit `PUBRUN_PARENT_RUN_ID`/`PUBRUN_ALLOW_NESTED` (`PR-003`).

### Step R2

- Checked: E/V bijection (`E-01`..`E-04` <-> `V-01`..`V-04`), `- Scope-Paths:` fence (7 files), `- Item-Dependencies: executed:83num-weg83, executed:25duj-duc54, executed:43qeh-xad11`, `- From-Backlog: 67vuc-jek67`, carrier obligations on `## Deferred / out of scope` (`Carrier: 97har-rur59`, `77pis-van74`, `30poc-xor28`), execution contract in `## Approval and execution gate` (approval gate, scope declaration with `--scope-reason`/`--scope-ack`, validation honesty, `aw commit`, conditional runner/executor `aw ipd finalize` ownership), runtime-demonstration reachability of `V-01`..`V-04`, and absence of hardcoded mutable-tree or test counts.
- Found and fixed: Command 5 was prose rather than concrete runnable commands, and `E-02`/`V-01` subprocess checks omitted `PYTHONPATH=src` and clean `PUBRUN_*` isolation (`PR-004`).

### Step R3

- Checked: child-flag isolation in `_preprocess_argv*` (preventing `--color`/`--no-color` corruption after `exec`), validation of `--sample-interval` (finite and `> 0`), blank `--input`/`--output` path rejection, non-Python lock-file `rerun` safety (defensive string coercion on `sys_argv`, no bogus `.py` appending), preservation of `pubrun run` unchanged, and `PUBRUN_PARENT_RUN_ID` / `--nested` / `--no-version-probe` wiring.
- Found and fixed: `exec_wrapper` lock-only `rerun` fallback without `sys_argv` (`PR-001`), blank `--input`/`--output` exit-`2` guard (`PR-002`), and clean `PUBRUN_*` env stripping in `E-02`/`V-01` (`PR-004`).

### Step R4

- Checked: lazy import of `pubrun.exec_wrapper.runner.run_exec`, exact argument alignment with `25duj-duc54:114` (especially `probe_version=not args.no_version_probe`), zero impact on `pubrun run`, top-level help and `Examples:` consistency, right-sizing (4 focused E-items across 3 task groups and 7 Scope-Paths), and `## Spec / documentation sync` truthfulness across all five documentation files.
- Found and fixed: `PR-001` through `PR-004` covering `_run_rerun`, `Command groups:` / `run_exec` mapping, all five documentation files, and concrete verification commands.

### Step R5

- Checked: all eight reviewer personas against `.aw/system/workflows/release-review/00-run-protocol.md#Review mindset: the eight reviewer personas`:
  1. QA/QC: caught `_run_rerun:622` appending `.py` when `sys_argv` is absent on `exec_wrapper` lock files, `docs/manifest.md:70` `cpu_time_seconds` contradiction, and prose-only Command 5 (`PR-001`, `PR-003`, `PR-004`).
  2. Testing/regression: added `tests/test_cli_seams.py` and `tests/test_cli_negative_paths.py` to Command 1; added `pubrun res`, help surfaces, invalid `--sample-interval` (`0`/`-1`/`nan`/`inf`), `--console`/`--no-version-probe`/`--quiet`, and lock-only-no-`sys_argv` tests to `E-02` (`PR-004`).
  3. UI/UX: added `exec` to `Command groups:` `Setup & run:`, required `{prog_name} exec` `Examples:` epilog, and updated `docs/cli.md` `--no-color` and Exit Codes `126` (`PR-002`, `PR-003`).
  4. Architect: verified exact 1:1 parameter mapping between `35puh-qax83` `E-01` and `25duj-duc54` `run_exec` (including `probe_version=not args.no_version_probe`) and lazy import isolation (`PR-002`, `PR-004`).
  5. Software engineer: added defensive string coercion on `lock_data["sys_argv"]`, blank `--input`/`--output` exit-`2` checks, and `PYTHONPATH=src` + temporary `PUBRUN_OUTPUT_DIR` host-import probe (`PR-001`, `PR-002`, `PR-004`).
  6. Power user: verified `--color`/`--no-color`/`--input`/`--output`/`--dir`/`--help` pass through verbatim after `--`, and `pubrun exec -- help` is never rewritten by `help` translation (`PR-001`, `PR-004`).
  7. Novice: updated `docs/cli.md`, `docs/manifest.md`, `docs/architecture.md`, `docs/functional_spec.md`, and `README.md` across all relevant sections with zero added Unicode em/en dashes (`PR-003`).
  8. Stakeholder: confirmed `pubrun run` stays untouched and `PUBRUN_PARENT_RUN_ID` / `PUBRUN_ALLOW_NESTED` are documented in `docs/functional_spec.md#10.3 Supported Environment Variables` (`PR-003`).

### Step R6

- Checked: decomposition and conceptual density of `35puh-qax83` as Order 04 of Set `wave2-exec`. `35puh-qax83` has 4 cohesive E-items (`E-01` CLI wiring, `E-02` CLI tests, `E-03` documentation sync, `E-04` whole-Set verification) across 7 Scope-Paths. Each item is bounded and executable in one pass. No split is recommended.

### Step R7

- Checked: cross-plan consistency across Set `wave2-exec` (`52duv-kig50` Order 00, `83num-weg83` Order 01 reviewed, `25duj-duc54` Order 02 reviewed, `43qeh-xad11` Order 03 reviewed, `35puh-qax83` Order 04).
- Verified and aligned:
  - With `83num-weg83` (Order 01): `- Item-Dependencies` includes `executed:83num-weg83`; `E-03` now documents all `$defs.executable_identity` fields (including 8 `container` sub-fields), `run.parent_run_id`, and `PUBRUN_PARENT_RUN_ID` / `PUBRUN_ALLOW_NESTED` (`PR-003`).
  - With `25duj-duc54` (Order 02): `- Item-Dependencies` includes `executed:25duj-duc54`; `E-01` maps every `exec_parser` flag 1:1 to `run_exec(...)` (including `probe_version=not args.no_version_probe`), `E-03` updates `docs/manifest.md` `timing.cpu_time_seconds` for POSIX `wait4` capture, and `E-04` verifies wheel packaging of `pubrun/exec_wrapper/{__init__,identity,signals,runner}.py` (`PR-002`, `PR-003`, `PR-004`).
  - With `43qeh-xad11` (Order 03): `- Item-Dependencies` includes `executed:43qeh-xad11`; `E-02` and `V-01` now also exercise `pubrun res` alongside `status`, `show`, `inspect`, `methods`, and `rerun` (`PR-004`).
  - With `52duv-kig50` (Order 00): scope boundaries, deliverables, and `## Deferred / out of scope` carriers (`97har-rur59`, `77pis-van74`, `30poc-xor28`) match the orchestrator table and completion criteria.

### Step S5

- Checked: `## Open questions` contains `None.`. All five findings (`PR-001` through `PR-005`) had `Low` overall Remediation Risk, were settled directly from repository source code, documentation, CI workflows, and reviewed sibling plans `83num-weg83`, `25duj-duc54`, and `43qeh-xad11`, and were fixed in place. Zero open, deferred, or unfixed findings remain and zero irreversible decisions require human escalation. The lane outcome JSON carries `"questions": []`.

### Findings

| ID | Severity | Scope | Area | Evidence | Finding | Remediation Risk | Decision | Resolution |
|---|---|---|---|---|---|---|---|---|
| PR-001 | HIGH | IN-SCOPE | `r1-references.md` / `r4-engineering.md` A (`_run_rerun` lock-only `.py`-suffix bug and malformed `sys_argv` guard) | `.aw/records/plans/pending/20261128-wave2-exec-04-35puh-qax83-wire-pubrun-exec-cli-subcommand-synchronize-docs-and-run-who.ipd.md:72` vs `src/pubrun/__main__.py::_run_rerun:617-638` | When `lock_data.get("exec_wrapper")` is truthy and `lock_data["sys_argv"]` is absent or empty, `_run_rerun:622` appends `.py` to `script` (turning e.g. `cargo` into `cargo.py`) before reconstructing the command; `E-01` also did not defensively coerce `sys_argv` elements to `str` or verify `pubrun exec -- help` stays untouched by `_preprocess_argv`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Updated `E-01`, `E-02`, and `## Project conventions discovered` to branch on `is_exec_lock = bool(lock_data.get("exec_wrapper"))` before the `.py`-appending fallback (reconstructing `[str(script)] + argv` without `.py` and without `python `), coerce `sys_argv` elements to `str`, and test both `sys_argv`-present and `sys_argv`-absent lock files in `E-02` (recommendation strength: `very strong`). |
| PR-002 | MEDIUM | IN-SCOPE | `r1-references.md` / `r7-cross-plan.md` (`Command groups:` omission, `Examples:` epilog, and `25duj-duc54` argument mapping) | `.aw/records/plans/pending/20261128-wave2-exec-04-35puh-qax83-wire-pubrun-exec-cli-subcommand-synchronize-docs-and-run-who.ipd.md:52-71` vs `src/pubrun/__main__.py::main:3713-3718`, `tests/test_cli.py:1361-1370`, `25duj-duc54:114` | `E-01` assumed `"exec"` appears automatically everywhere in `pubrun --help`, missing the hardcoded `Command groups:` `Setup & run:` line (`src/pubrun/__main__.py:3714`), `{prog_name} exec` `Examples:` epilog convention, explicit `probe_version=not bool(args.no_version_probe)` polarity mapping to `25duj-duc54`'s `run_exec(...)`, and exit-`2` rejection of blank `--input`/`--output` values. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Updated `E-01`, `E-02`, and `V-01` to add `exec` to `Command groups:` `Setup & run:`, require `{prog_name} exec` examples, specify exact `run_exec(...)` keyword arguments including `probe_version=not bool(args.no_version_probe)`, and reject blank `--input`/`--output` with exit `2` (recommendation strength: `strong`). |
| PR-003 | MEDIUM | IN-SCOPE | `r4-engineering.md` Spec/doc sync (stale `docs/manifest.md` `cpu_time_seconds`, `docs/cli.md` global `--no-color` & Exit Codes, and `docs/functional_spec.md` env vars) | `.aw/records/plans/pending/20261128-wave2-exec-04-35puh-qax83-wire-pubrun-exec-cli-subcommand-synchronize-docs-and-run-who.ipd.md:94-101` vs `docs/manifest.md:25,70,102-103,190,215`, `docs/cli.md:11,1022-1034`, `docs/functional_spec.md:391,712`, `README.md:62-70,285-296`, `25duj-duc54:123` | `E-03` missed updating `docs/manifest.md:70` (`timing.cpu_time_seconds` says "not currently emitted by `pubrun`", contradicting `25duj-duc54:123`), `docs/cli.md:11,1022` (global `--no-color` pass-through and Exit Codes including `126`), `docs/functional_spec.md:391,712` (`PUBRUN_PARENT_RUN_ID`/`PUBRUN_ALLOW_NESTED` and `--no-color` pass-through), and exact section placement in `README.md`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Enumerated every affected section across all five documentation files in `E-03` and `## Spec / documentation sync` so zero stale contradictions remain (recommendation strength: `strong`). |
| PR-004 | MEDIUM | IN-SCOPE | `r2-executability.md` G / `r4-engineering.md` E (prose Command 5, missing CLI seam/negative tests, subprocess isolation, and `pubrun res` / flag coverage) | `.aw/records/plans/pending/20261128-wave2-exec-04-35puh-qax83-wire-pubrun-exec-cli-subcommand-synchronize-docs-and-run-who.ipd.md:79-91,153,157,172` vs `tests/test_cli.py::run_pubrun:20-37`, `43qeh-xad11:76` | Command 5 (line 157) was prose instead of runnable commands; Command 1 omitted `tests/test_cli_seams.py` and `tests/test_cli_negative_paths.py`; `E-02` and `V-01` omitted `PYTHONPATH=src` and clean `PUBRUN_*` env isolation (including `PUBRUN_PARENT_RUN_ID`/`PUBRUN_ALLOW_NESTED`); and `E-02` omitted `pubrun res`, help-surface checks, `--console`/`--no-version-probe`/`--quiet`, and `nan`/`inf`/`0`/`-1` `--sample-interval` cases. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Replaced Command 5 with concrete Commands 5a, 5b, and 5c; added `tests/test_cli_seams.py` and `tests/test_cli_negative_paths.py` to Command 1; added `PYTHONPATH=src` and clean `PUBRUN_*` isolation to `E-02` and `V-01`; and added `pubrun res`, help-surface, and flag-validation coverage to `E-02` (recommendation strength: `strong`). |
| PR-005 | LOW | IN-SCOPE | `p-proofread.md` / `technical-writing.md` Reqs 1, 12(d)/(e) and `IPD-C802` | `.aw/records/plans/pending/20261128-wave2-exec-04-35puh-qax83-wire-pubrun-exec-cli-subcommand-synchronize-docs-and-run-who.ipd.md:33-42,106,135,139,169` | Line 169 carried two advisory Unicode em dashes (`IPD-C802`); first uses of `JSON` and `JSONL` (line 139) were unexpanded; `doc` shorthand appeared on lines 106/135; and the Mermaid flowchart omitted `_preprocess_argv`, leading `--` stripping, and blank `--input`/`--output` validation. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Removed the two em dashes on the validation-state rule line, expanded `JavaScript Object Notation (JSON)` and `JSON Lines (JSONL)`, replaced `doc` shorthand, and aligned the Mermaid flowchart with `E-01` (recommendation strength: `strong`). |

### Decisions

| ID | Question | Chosen | Alternatives considered | Basis | Reversible |
|---|---|---|---|---|---|
| D-1 | Review tier for `35puh-qax83` | `complex` | `standard`, `simple` | Adds the public `pubrun exec` CLI subcommand, modifies shared `_preprocess_argv*` and `_run_rerun` paths in `src/pubrun/__main__.py`, updates 5 docs/specs (`t-tier.md` Q1, Q2, Q5 yes), and is Order 04 of Set `wave2-exec` needing R5, R6, and R7 checks. | yes |
| D-2 | How `_run_rerun` should reconstruct lock-only commands for `exec_wrapper` runs when `sys_argv` is absent | Branch on `bool(lock_data.get("exec_wrapper"))` before the `.py`-appending fallback, building `[str(script)] + argv` without `.py` and without `python ` | Only skip `python ` when `sys_argv` is present (still appends `.py` if `sys_argv` is missing) | `src/pubrun/__main__.py::_run_rerun:617-638` and `EX-10` non-Python rerun fidelity. | yes |
| D-3 | How `_run_exec` should validate blank `--input` / `--output` and non-positive/non-finite `--sample-interval` | Reject blank `--input`/`--output` and non-finite or `<= 0` `--sample-interval` up front in `_run_exec` with exit `2` | Pass empty strings through to `register_file_provenance` or rely on downstream exceptions | `docs/cli.md#Exit Codes` (`2` = invalid CLI arguments) and `r4-engineering.md` F ("Prevent silent failure"). | yes |

### Step S6

- Checked: neither the `E-*`/`V-*` item sets nor `- Scope-Paths:` nor `- Item-Dependencies:` changed during Round 1. Swept the complete revised plan end-to-end across front matter, Mermaid diagram, `E-01`..`E-04`, `## Project conventions discovered`, `## Findings`, `## Proposed changes`, `## Required tests / validation`, `## Spec / documentation sync`, `V-01`..`V-04`, and `## Approval and execution gate`. Verified `aw ipd lint --phase review-finalize --agent` and `aw check plans` cleanly. No further pass is needed.

AW-REVIEW: DONE
