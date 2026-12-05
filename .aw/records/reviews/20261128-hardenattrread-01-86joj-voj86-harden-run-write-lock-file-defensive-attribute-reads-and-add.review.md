---
subject: 86joj-voj86
subject_type: ipd
---
<!-- aw-managed: review metadata lives in .aw/records/meta/86joj-voj86.jsonl; use aw show 86joj-voj86; agents read .aw/AGENT_QUICKSTART.md -->
# Review findings: ipd 86joj-voj86

## Round 1

### Step P

- Checked: the complete text of `.aw/records/plans/pending/20261128-hardenattrread-01-86joj-voj86-harden-run-write-lock-file-defensive-attribute-reads-and-add.ipd.md` against `.aw/system/workflows/technical-writing/technical-writing.md` requirements 1 through 12 and spec Section 11.1 code citation rules. Working tree was clean (`git status --short` empty), so no pre-review snapshot commit was needed. `aw ipd lint --phase author --agent` exited `0` (`outcome: clean`, `findings: 0`). Found minor technical-writing and diagram alignment defects: `### Defensive attribute resolution flow in Run._write_lock_file` lacked a one-sentence prose introduction, omitted `sys_argv` from the `CFG` redaction node, and named the decision node `_lock_script_name is None?` instead of `script_name is None?` as written in `E-01` (Requirements 12(d)/(e)); `JSON` on line 80 was unexpanded on first use (Requirement 1); and line 93 referenced bare `parallel lane 14reb-fem88` without stating that `14reb-fem88` is an executed IPD (`PR-002`).

### Proofreading

#### Changes
| Location | Old text summary | New text summary | Reason |
|---|---|---|---|
| `### Defensive attribute resolution flow in Run._write_lock_file`, `E-02`, `## Project conventions discovered (Step 0)` | Bare Mermaid flowchart without intro prose, `CFG` mentioning only `argv`, and `SCR_SET` reading `_lock_script_name is None?`; unexpanded `JSON` in `E-02`; bare `parallel lane 14reb-fem88` in Step 0 | Added one-sentence intro prose, updated `CFG` to mention both `argv` and `sys_argv`, aligned `SCR_SET` to `script_name is None?`, expanded `JavaScript Object Notation (JSON)` on first use, and clarified `parallel execution lane for executed IPD 14reb-fem88` | Satisfy Technical Writing Standard Requirements 1, 12(d), and 12(e) (`PR-002`) |
| `E-01`, `E-02`, `## Proposed changes (ordered, validatable)`, `V-02` | Unspecified placement of `config = getattr(self, "config", None)` relative to the inner redaction `try:` block; `E-02` item 1 asserted only secret absence and unspecified `argv` redaction; item 3 omitted malformed `config`; item 4 omitted a custom `config` proving `self.config` is read and honored | Placed `config = getattr(self, "config", None)` inside the inner redaction `try:` block in `E-01`; required exact `argv` and `sys_argv` redacted assertions in `E-02` item 1, malformed `config="not-a-dict"` redaction assertion in item 3, and custom `sensitive_keys_regex` config redaction assertion in item 4; swept `## Proposed changes` and `V-02` to match | Close fail-closed placement and regression-coverage gaps for `self.config` and `argv`/`sys_argv` redaction (`PR-001`) |

#### Issues
| ID | Location | Ambiguity | Information needed | Recommended answer | Recommendation strength |
|---|---|---|---|---|---|

### Step T

- Checked: front matter, `- Kind: child`, `- Set: 45fur-mey12`, `- Order: 1`, `- Scope-Paths:` (2 files: `src/pubrun/tracker.py`, `tests/test_runtime_safety.py`), `- Item-Dependencies: none`, 2 E-items in 2 task groups, and graduated backlog item `45fur-mey12`.

1. No: modifies only internal optional-attribute reads inside private method `src/pubrun/tracker.py::Run._write_lock_file` and adds unit tests in `tests/test_runtime_safety.py`; no spec, CLI option, `.pubrun.lock` schema field, configuration key, or public API signature changes.
2. Yes: `src/pubrun/tracker.py::Run._write_lock_file` guards private CLI secrets by calling `redact_argv(_raw_lock_argv, config)` and `redact_argv(_raw_sys_argv, config)` before writing `.pubrun.lock`, and `E-01` changes the `self.config` read passed into that fail-closed redaction block.
3. No: 2 cohesive E-items in 2 task groups across 2 Scope-Paths.
4. Yes: `- Scope-Paths:` explicitly lists both modified files (`src/pubrun/tracker.py`, `tests/test_runtime_safety.py`).
5. Yes: a mistake in `Run._write_lock_file`'s `config` read or fail-closed `redact_argv` fallback could leak unredacted CLI arguments into `.pubrun.lock` or silently suppress `.pubrun.lock` creation (swallowed by the outer `except Exception: pass`), breaking `pubrun status` liveness detection.

AW-TIER: standard

### Step R1

- Checked: `.aw/records/backlog/graduated/20261128-hardenattrread-01-45fur-mey12-run-write-lock-file-raises-attributeerror-when-inv.backlog.md`, `src/pubrun/tracker.py` (`Run.__init__`:600-745, `Run.LOCK_FILENAME`:992, `Run._write_lock_file`:994-1075, `Run._bootstrap_engines`:1232, `_read_linux_lock_identity`:430), `src/pubrun/capture/redaction.py` (`_redaction_section`:26-31, `_get_secret_pattern`:34-59, `redact_argv`:322-390), `src/pubrun/writer.py` (`_atomic_json_write`:139), `src/pubrun/status.py` (`_display_lock_script`:216-243, `RunInfo._load_from_lock`:892-975), `src/pubrun/exec_wrapper/runner.py` (`_ExecRunRecord`:198, `_write_exec_lock_file`:566-621, `run_exec`:642), `tests/test_redaction.py` (`TestValueHeuristics.test_lock_file_argv_redaction_fails_closed`:220-252), `tests/test_runtime_safety.py` (`test_write_lock_file_survives_deleted_cwd`:360-376), `tests/test_status.py`, `tests/test_reconcile_core.py`, `pyproject.toml`, `.github/workflows/ci.yml`, and git commits `56bb648b` (IPD `20yus-bat96`, `2026-11-28 18:23:40 -0500`), `c1217b54` (lane `14reb-fem88`, `2026-11-28 18:23:47 -0500`), and `5b8f250` (IPD `83num-weg83`, `2026-11-28 18:57:21 -0500`).
- Verified: every cited file, symbol, test, CI setting, and historical commit resolves accurately. In `src/pubrun/tracker.py::Run._write_lock_file`, `invocation_data` (line 1047), `scheduler_data` (line 1053), and `parent_run_id` (line 1064) already use `getattr(self, ..., None)`, while `self.git_data` (line 1000), `self.config` (lines 1020-1021), eager `self.script_name` in `getattr(self, "_lock_script_name", self.script_name)` (line 1037), and the second/third read of `self.group_id` (lines 1062-1063) still access `self` directly.

### Step R2

- Checked: E/V bijection (`E-01` <-> `V-01`, `E-02` <-> `V-02`), `- Scope-Paths:` fence (`src/pubrun/tracker.py`, `tests/test_runtime_safety.py`), `- Item-Dependencies: none`, `- From-Backlog: 45fur-mey12`, `- Blocks-Release: next` inheritance, `## Deferred / out of scope (with reason)`, `## Approval and execution gate` (all five execution-contract clauses, canonical `--scope-reason`/`--scope-ack` wording, conditional runner/executor `aw ipd finalize`), absence of hardcoded collected test counts or new test function names as V-item bars, and runtime-demonstration reachability of `V-01` and `V-02`.
- Verified: all structural and semantic executability requirements are satisfied; swept `V-02` to align with the strengthened `E-02` assertions (`PR-001`).

### Step R3

- Checked: fail-closed CLI argument redaction in `src/pubrun/tracker.py::Run._write_lock_file:1015-1028`, `_redaction_section` non-dict handling in `src/pubrun/capture/redaction.py:26-31`, custom `sensitive_keys_regex` redaction in `redact_argv`, and lock-file secret exposure across both `argv` and `sys_argv`.
- Found and fixed: clarified placing `config = getattr(self, "config", None)` inside the inner redaction `try:` block so a raising `config` descriptor still falls back to `redact_argv(..., None)` without aborting lock-file creation, and strengthened `E-02` items 1, 3, and 4 to assert exact redacted `argv` and `sys_argv` values across unset, malformed, and custom `config` cases (`PR-001`).

### Step R4

- Checked: correctness and data integrity (`_display_lock_script` and `RunInfo._load_from_lock` safely handle `"script": None` and `"git_commit": None`; `_atomic_json_write(..., durability="atomic")` and outer best-effort `try/except` preserved; `mypy` compatibility across Linux, `win32`, and `darwin`), anti-regression and domain invariants (identical `.pubrun.lock` output for fully initialized `Run` instances, `self.config` genuinely forwarded to `redact_argv`), test isolation under `pytest -p randomly` (all `sys.argv` mutations scoped via `monkeypatch.setattr`), KISS / fallback guiding principles (no `GUIDING_PRINCIPLES.md` in repository root), right-sizing (2 E-items in 2 task groups across 2 Scope-Paths; no split needed), and `## Spec / documentation sync` truthfulness (`Not applicable` verified because `Run._write_lock_file` is private and no CLI, schema, config, or public API contract changes).
- Found and fixed: `self.config` custom-redaction regression gap, `sys_argv` redaction verification, and malformed `config` test coverage (`PR-001`).

### Step S5

- Checked: `## Open questions` contains `None.`. Both findings (`PR-001`, `PR-002`) had `Low` overall Remediation Risk, were settled directly from repository evidence and backlog item `45fur-mey12`, and were fixed in place. Zero open, deferred, or unfixed findings remain and zero irreversible decisions require human escalation. The lane outcome JSON carries `"questions": []`.

### Findings

| ID | Severity | Scope | Area | Evidence | Finding | Remediation Risk | Decision | Resolution |
|---|---|---|---|---|---|---|---|---|
| PR-001 | MEDIUM | UNDER-SCOPE | `r4-engineering.md` D & E / `r3-security.md` B (`self.config` fail-closed placement and regression coverage across `argv`/`sys_argv`) | `.aw/records/plans/pending/20261128-hardenattrread-01-86joj-voj86-harden-run-write-lock-file-defensive-attribute-reads-and-add.ipd.md:65,80,82-83,141` (`E-01`, `E-02`, `V-02`) vs `src/pubrun/tracker.py::Run._write_lock_file:1017-1028`, `src/pubrun/capture/redaction.py::redact_argv:322-366` | `E-02` never tested a populated custom `self.config` (so silently dropping `self.config` to `None` would pass every test), item 1 did not assert exact redacted `argv` and `sys_argv` values (allowing a fail-closed `[]` regression to hide behind raw-secret absence), item 3 omitted malformed `config`, and `E-01` did not specify placing `config = getattr(self, "config", None)` inside the inner redaction `try:` block. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Specified placing `config = getattr(self, "config", None)` inside the inner redaction `try:` block in `E-01`, required exact redacted `argv` and `sys_argv` assertions in `E-02` item 1, added malformed `config="not-a-dict"` redaction testing in item 3, added custom `sensitive_keys_regex` config testing in item 4, and swept `## Proposed changes` and `V-02` to match (recommendation strength: `very strong`). |
| PR-002 | LOW | IN-SCOPE | `p-proofread.md` / `technical-writing.md` Reqs 1, 12(d), 12(e) | `.aw/records/plans/pending/20261128-hardenattrread-01-86joj-voj86-harden-run-write-lock-file-defensive-attribute-reads-and-add.ipd.md:32-51,80,93` | `### Defensive attribute resolution flow in Run._write_lock_file` lacked a one-sentence prose introduction, omitted `sys_argv` from the `CFG` redaction node, and named the branch check `_lock_script_name is None?` instead of `script_name is None?` as written in `E-01`; `JSON` on line 80 was unexpanded on first use; and line 93 referenced bare `parallel lane 14reb-fem88` without naming it as an executed IPD. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Added a one-sentence intro to the flowchart, updated `CFG` to mention both `argv` and `sys_argv` and `SCR_SET` to `script_name is None?`, expanded `JavaScript Object Notation (JSON)` on first use in `E-02`, and clarified `parallel execution lane for executed IPD 14reb-fem88` in Step 0 (recommendation strength: `strong`). |

### Decisions

| ID | Question | Chosen | Alternatives considered | Basis | Reversible |
|---|---|---|---|---|---|
| D-1 | Review tier for `86joj-voj86` | `standard` | `simple`, `complex` | Modifies `self.config` read feeding fail-closed CLI-secret redaction (`redact_argv`) in `src/pubrun/tracker.py::Run._write_lock_file:1017-1028` (tier Q2 = yes, Q5 = yes) while changing no public contract and touching only 2 files (Q1 = no, Q3 = no). | yes |
| D-2 | Where should `config = getattr(self, "config", None)` sit relative to the redaction `try:` block in `Run._write_lock_file`? | Inside the inner redaction `try:` block before `redact_argv(_raw_lock_argv, config)` | Outside the redaction `try:` block | Placing it inside the inner `try:` block preserves fail-closed fallback to `redact_argv(..., None)` even if a pathological `config` descriptor raises, without aborting `.pubrun.lock` creation (`src/pubrun/tracker.py:1017-1027`). | yes |

### Step S6

- Checked: neither the `E-*`/`V-*` item sets nor `- Scope-Paths:` nor `- Item-Dependencies:` changed during Round 1. Swept the complete revised plan end-to-end across front matter, workflow history, Mermaid diagram, `E-01`, `E-02`, `## Project conventions discovered (Step 0)`, `## Findings`, `## Proposed changes`, `## Required tests / validation`, `V-01`, `V-02`, and `## Approval and execution gate`. Verified `aw ipd lint --phase review-finalize --agent`, `aw check plans`, and `aw check reviews` pass cleanly with zero errors or warnings. No further pass is needed.

AW-REVIEW: DONE
