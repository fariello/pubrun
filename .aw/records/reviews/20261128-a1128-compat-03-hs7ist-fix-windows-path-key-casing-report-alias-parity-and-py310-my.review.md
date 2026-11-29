# Review findings: ipd hs7ist

- Subject-Id: hs7ist
- Subject-Type: ipd
- Reviewed-At: 2026-11-29
- Reviewer: Antigravity (Claude Opus 5.5)
- Verdict: APPROVE WITH REVISIONS APPLIED

## Round 1

### Step P

- Checked: the complete text of `.aw/records/plans/pending/20261128-a1128-compat-03-hs7ist-fix-windows-path-key-casing-report-alias-parity-and-py310-my.ipd.md` against `.aw/system/workflows/technical-writing/technical-writing.md` requirements 1 through 12 and the Section 11.1 citation forms. The plan was tracked and unchanged (`git status --short` empty at HEAD `cc7a752`), so no pre-review snapshot commit was needed. `aw ipd lint --phase author --agent` exited `0` (`outcome: clean`) before revision. Writing defects found: the Goal was one 60-word sentence; "under Windows `normcase` semantics" named no mechanism (PR-005); the `## Spec / documentation sync` N/A claim was false (PR-003). Requirement 12: the plan changes three or more related components with a dependency graph that fans in, so a flowchart of the E-items was added in Goal (PR-009). It uses the item IDs and file names of the text.

### Proofreading

#### Changes
| Location | Old text summary | New text summary | Reason |
|---|---|---|---|
| Goal | One long sentence | Numbered list of the three defects plus the whole-Set run, and an E-item flowchart | Requirements 2, 9, 12 |
| E-01 | Three files, "on Windows" | Two helpers; exact return value per platform; `import sys`; display casing kept | PR-001, PR-004 |
| E-02 | Parser only | Parser plus the two document statements, with exact `show_parser` argument shapes | PR-003 |
| E-03 | Fix plus CI step | Same, plus the order (fix first) and "runtime behavior unchanged" | Requirement 5 |
| E-04 | Two files, six behaviors, no mechanism | One file, four numbered tests, explicit Windows simulation mechanism | PR-004, PR-005 |
| E-06, E-07, E-08 | (absent) | New items split out of E-01 and E-04 | PR-002, PR-004 |
| Project conventions | Four bullets | Adds the doc wording, the `file_io.py` key facts, the measured `mypy` floor, and the CI test matrix | Context the executor needs |
| Spec / documentation sync | "N/A ... restores documented parity" | Names the two document statements E-02 rewrites | PR-003 |
| Deferred | One prose line | Three rows, each with a carrier | `check.ipd-uncarried-obligation` |
| Approval and execution gate | One sentence | Five-point execution contract | PR-006 |

#### Issues
| ID | Location | Ambiguity | Information needed | Recommended answer | Recommendation strength |
|---|---|---|---|---|---|

### Step T

- Checked: front matter (`- Kind: child`, `- Set: a1128-compat`, `- Order: 3`, `- Item-Dependencies: executed:lmu6rh, executed:mcm1er`), `- Scope-Paths:` (7 files before review), 5 E-items in 3 task groups before review, and orchestrator `d6gyw9`.

1. Yes: adds a positional argument and the `--all` flag to the `pubrun report` command, changes `docs/cli.md` and `docs/functional_spec.md`, and adds a CI gate.
2. No: none of the listed guard modules; `file_io.py` records provenance and does not guard private data, commits, worktrees, or the sandbox.
3. Yes: three unrelated modules (reconciliation, CLI, file I/O capture) plus packaging metadata and CI.
4. Yes: `- Scope-Paths:` lists every file (ten after review).
5. Yes: a wrong deduplication key can merge distinct provenance records in `manifest.json` (PR-001), which is hard to notice and hard to undo for runs already recorded.

AW-TIER: complex

### Step R1

- Checked: `src/pubrun/reconcile/engine.py` (`_norm_nonresolving`:91, `_lookup_observation`:356, `reconcile_runs`:367 and its early `"error"` branch:389); `src/pubrun/__main__.py` (`_norm_run_dir_key`:134, `_refresh_reconciled_runs`:139, `report_parser`:5407, `show_parser`:5540 with `config_extra`:5549 and `--all`:5557, dispatch `args.command in {"show", "report"}`:5709 reading `config_extra`:5712, `_canonical_root_key`:3215); `src/pubrun/roots.py::_path_key`:47; `src/pubrun/capture/file_io.py` (`_REMOTE_URI_RE`:1414, `_is_remote_uri`:1417, `_PendingRegistration` fields:1522, `_record_dedup_key`:1534, `_completed_hash_key`:1660, `_index_record`:1670, `_get_synced_pending_index`:1779, `append_or_deduplicate_record`:1804, `_find_unchanged_completed_record`:1875 with `p_key`:1890 and `c_key`:1891, `_upgrade_pending_or_append`:1946, `register_file_provenance`:2719 with the remote branch:2797, `normalized_path`:2849, `p_key`:2868, `record["path"]`:2928); `src/pubrun/__init__.py::_read_pyproject_project_meta`:92; `.github/workflows/ci.yml` (`test` matrix:17, `typecheck`:245); `pyproject.toml` (`[tool.mypy]`, `tomli` override, `requires-python`); `tests/test_compatibility.py` (helpers:74-319, `_has_strict_mypy_mode_check`:423, `test_ci_workflow_compatibility_matrix_structural`:549); `tests/test_show_config.py`; `tests/test_file_io_provenance.py` (`defer=True` usage:1035); `docs/cli.md`:784; `docs/functional_spec.md`:506; `README.md`:327; executed plan `pqcx6o`; orchestrator `d6gyw9`; siblings `lmu6rh`, `mcm1er`.
- Verified: COMPAT-07 (no `normcase` in the two helpers or in any `file_io.py` key), COMPAT-08 (`report_parser` defines only `run_dir` and `section`), and COMPAT-09. COMPAT-09 measured: `mypy --no-incremental --cache-dir=/dev/null --python-version 3.10` printed `src/pubrun/__init__.py:106: error: Name "toml_mod" already defined on line 98  [no-redef]` and `Found 1 error in 1 file (checked 92 source files)`, so the redefinition is the only error. The `mypy` floor claim was measured: `mypy 2.3.1` with `--python-version 3.9` prints `Python 3.9 is not supported (must be 3.10 or higher)`.
- Contradicted: the `## Spec / documentation sync` claim that the change "restores documented parity". `docs/cli.md`:784 says "It does not accept `--all` and has no third positional argument, so `pubrun report run config <id>` is not accepted", and `docs/functional_spec.md`:506 says the alias omits `--all` and the third positional (PR-003).

### Step R2

- Checked: E/V bijection (now E-01..E-08 to V-01..V-08), `- Scope-Paths:` against every file the items modify, `- Item-Dependencies:` (only E-05 needs the siblings; the runner rechecks at dispatch), evidence demands, and the execution contract.
- Found: E-04's "under Windows `normcase` semantics" gave no mechanism, and on Linux `os.path` is `posixpath`, whose `normcase` returns its input (demonstrated: `posixpath.normcase('/Runs/X')` printed `/Runs/X`), so patching `sys.platform` alone cannot exercise the fix (PR-005). V-04 demanded only "newly added tests passing", which cannot show which behaviors were covered (PR-004). The gate lacked never-push, the scope-fence wording, and runner-versus-executor lifecycle ownership (PR-006).
- Reachability: no V-item demands an observed runtime behavior beyond test output, diffs, `grep`, and `mypy`, so all are reachable by construction. E-04 (1) relies on nonexistent directories taking the early `"error"` branch at `reconcile_runs`:389, which runs before any adapter.

### Step R3

- Checked: B. Security and privacy, full form.
- PR-001: applying `os.path.normcase` to `_record_dedup_key` as written would also fold remote URI records, which reach that key through `register_file_provenance`'s remote branch and `append_or_deduplicate_record`. Demonstrated: `ntpath.normcase('s3://bucket/Key.csv') == ntpath.normcase('s3://bucket/key.csv')` printed `True`. On Windows two distinct object-store objects would become one provenance record, a silent integrity loss in the manifest. Fixed by excluding remote URIs and non-strings in `_path_lookup_key`.
- No identity, authorization, secret, shell, or network surface changes. The `report` alias gains only arguments that `show` already accepts and routes through the same handler.

### Step R4

- Checked: A, C, D, E, F, right-sizing, and spec/documentation sync.
- A: keys are in-memory only; `RunReconciliationOutcome.run_dir`, `record["path"]`, and `item.normalized_path` keep caller casing, so no serialized format changes. PR-002: partial folding (dedup key folded, `c_key` and `_completed_hash_key` not) would make the unchanged-file fast path in `_find_unchanged_completed_record` miss for every Windows path containing an uppercase letter, and folding the `normalized_path` variable would lowercase displayed paths because `register_file_provenance` writes it into `record["path"]`.
- C: reuses the existing `sys.platform == "win32"` gate of `roots._path_key` and `_canonical_root_key`; one helper per call site family; no new dependency. `mypy` floor dependency on the latest release noted; no change needed.
- D: invariants and their tests: POSIX keys unchanged (E-04 (3), E-07 (3)); remote URIs stay distinct (E-07 (2)); display casing kept (E-04 (1), E-07 (1)); `show config` behavior unchanged (V-02 runs `tests/test_show_config.py`); default `mypy` still passes (E-05).
- E: native Windows coverage through E-04 (4) in the CI `test` matrix; skip-honesty rule added (PR-007).
- F: the CI-step test now uses parsed commands rather than raw text, per the `AGENTS.md` rule against tests that pin text (PR-008).
- Right-sizing: PR-004. E-01 bundled three files in three modules and E-04 bundled six behaviors in two files. Split into E-01, E-06, E-04, E-07, and E-08.
- Spec/doc sync: PR-003.

### Step R5

- Checked: the eight viewpoints in `.aw/system/workflows/release-review/00-run-protocol.md#Review mindset: the eight reviewer personas`.
- QA/QC and testing: per-behavior V-items and an explicit Windows simulation mechanism (PR-004, PR-005).
- UI/UX and novice: `pubrun report` now behaves like `pubrun show`, and the documents say so (PR-003).
- Architect and software engineer: one helper in `file_io.py` covers every path-keyed index (PR-002).
- Power user: Windows users get one provenance record per file regardless of the casing a script uses, while object-store URIs stay distinct (PR-001).
- Stakeholder: the Python 3.10 CI gate closes the type-check gap that the 3.8 floor in `pyproject.toml` leaves open; `mypy` cannot check below 3.10.

### Step R6

- Checked: whether the plan should become a Set of its own. The three concerns are unrelated, but each E-item is one concern in about one file, and the plan already sits in Set `a1128-compat` as the child that owns whole-Set validation. `aw ipd lint` reports advisory `IPD-Z603` twice at `info` severity (8 E-items against a guidance of 5; 10 Scope-Paths against 8). The extra items come from the PR-004 split, which this review prefers over denser items. No split recommended (D-5).

### Step R7

- Checked: orchestrator `.aw/records/plans/pending/20261128-a1128-compat-00-d6gyw9-compatibility-assessment-remediation-set.ipd.md` (child table row Order 03, completion criteria, `- Scope-Paths:`) and siblings `lmu6rh` (`src/pubrun/bundle/`, its tests) and `mcm1er` (`capture/resources.py`, `capture/liveness.py`, `capture/filesystem.py`, `exec_wrapper/identity.py`, its tests).
- Scope partitions are disjoint. Ordering is consistent: this plan depends on both siblings, and the orchestrator depends on this plan. The orchestrator's `- Scope-Paths:` does not list the two documents and two test files this review added; that list belongs to the orchestrator, which was not in this review's scope, so it is left unchanged. The orchestrator's completion criterion ("`pubrun report` matches `pubrun show` config arguments") still matches this plan.

### Step S5

- Checked: open questions (none in the plan), questions created by findings, and instruction conflicts. Every question was answerable from repository evidence and is recorded below. No decision is irreversible. No finding is left `OPEN` or `DEFERRED`, so nothing needs escalation. No human question was raised.
- HOW demonstrations: the E-03 alias mechanism was demonstrated on a scratch copy of the function: `mypy --python-version 3.10` and `--python-version 3.12` both printed `Success: no issues found in 1 source file` (with `ignore_missing_imports`, which `pyproject.toml` sets for `tomli`). The E-04 simulation mechanism was demonstrated: `ntpath.normcase('C:/Runs/X') == ntpath.normcase('c:\\runs\\x')` printed `True`, while `posixpath.normcase` returned its input.

### Findings

| ID | Severity | Scope | Area | Evidence | Finding | Remediation Risk | Decision | Resolution |
|---|---|---|---|---|---|---|---|---|
| PR-001 | HIGH | IN-SCOPE | R3 / R4 A data integrity | `src/pubrun/capture/file_io.py::register_file_provenance`:2797 remote branch then `append_or_deduplicate_record`; `_record_dedup_key`:1534 uses `record.get("path")`; `ntpath.normcase` folds `s3://bucket/Key.csv` and `s3://bucket/key.csv` to one value | Folding `_record_dedup_key` as written would merge case-distinct remote objects into one provenance record on Windows. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | E-06 helper skips remote URIs and non-strings; E-07 (2) pins it. Recommendation strength: very strong. |
| PR-002 | MEDIUM | UNDER-SCOPE | R4 A / C | `_completed_hash_key`:1660 and hand-built `c_key` in `_find_unchanged_completed_record`:1891; `record["path"] = ... normalized_path`:2928 | E-01 named only `_record_dedup_key` and `p_key`. Partial folding breaks the unchanged-file fast path on Windows, and folding the stored `normalized_path` would lowercase displayed paths. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | E-06 names every key site and forbids changing stored values; V-06 checks each. Recommendation strength: strong. |
| PR-003 | MEDIUM | UNDER-SCOPE | R4 spec/doc sync | `docs/cli.md`:784 "so `pubrun report run config <id>` is not accepted"; `docs/functional_spec.md`:506 "omitting `--all`" | The plan claimed N/A ("restores documented parity"), but both documents state the limits E-02 removes. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | E-02 rewrites both statements; Scope-Paths and V-02 updated. Recommendation strength: very strong. |
| PR-004 | MEDIUM | IN-SCOPE | R4 right-sizing / R2 evidence | Original E-01 (three files, three modules); original E-04 and V-04 ("newly added tests passing") | Two items held several independent concerns or test surfaces, and V-04 could not show which behaviors were covered. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Split into E-01, E-06, E-04, E-07, E-08 with numbered tests and per-test evidence in V-04, V-07, V-08. Recommendation strength: medium. |
| PR-005 | MEDIUM | IN-SCOPE | R2 testability | `os.path` is `posixpath` on Linux; `posixpath.normcase('/Runs/X')` returns `/Runs/X` | "Under Windows `normcase` semantics" named no mechanism, and patching `sys.platform` alone cannot exercise the fix on Linux CI. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | E-04 specifies patching `sys.platform` and `os.path.normcase` (`ntpath.normcase`), plus a native Windows test and POSIX-unchanged tests. Recommendation strength: strong. |
| PR-006 | MEDIUM | UNDER-SCOPE | S7 execution contract | Original `## Approval and execution gate` "transition this IPD to `.aw/records/plans/executed/`" | The gate lacked never-push and the `--scope-reason`/`--scope-ack` fence wording, and read as a hand move. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Five-point execution contract. Recommendation strength: strong. |
| PR-007 | LOW | IN-SCOPE | R2 evidence honesty | `.github/workflows/ci.yml` `test` matrix includes `windows-latest` | No rule said how to report Windows-only tests skipped on a Linux executor. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Skip-honesty rule in Required tests, E-05, V-04, and the gate. Recommendation strength: medium. |
| PR-008 | LOW | IN-SCOPE | R4 F / `AGENTS.md` no text-pinning tests | `tests/test_compatibility.py::test_ci_workflow_compatibility_matrix_structural`:549 uses parsed-command helpers | "Verifies the presence of the step" allowed a raw substring check of `ci.yml`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | E-08 (3) requires the existing parsed-command helpers. Recommendation strength: medium. |
| PR-009 | LOW | IN-SCOPE | Technical writing requirement 12 | Plan `## Goal` | The plan changes three or more related components with a fan-in dependency graph but had no diagram. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Flowchart of E-items added. Recommendation strength: medium. |

### Decisions

| ID | Question | Chosen | Alternatives considered | Basis | Reversible |
|---|---|---|---|---|---|
| D-1 | Review tier for `hs7ist` | `complex` | `standard` | Tier Q1, Q3, Q5 yes (CLI contract and docs change; three unrelated modules; deduplication keys affect recorded manifests) | yes |
| D-2 | Restore `report` parity and update the documents, or keep the documented limits and drop `COMPAT-08`? | Restore parity and rewrite both documents | Keep the limits; restore parity without doc edits (leaves false docs) | `README.md`:327 calls `report` "a backward-compatible alias"; commit `4ce18cf` "report/show parity"; executed plan `pqcx6o` finding C-01 rewrote `docs/cli.md` to describe the code ("overstates `report` alias parity"), not to choose the limit | yes |
| D-3 | How should `file_io.py` fold path keys? | One helper applied to the path element of every key, skipping remote URIs and non-strings | Fold `normalized_path` at creation (lowercases displayed paths); fold only `_record_dedup_key` and `p_key` (fast-path misses) | `file_io.py`:1891, :2928, :2797 | yes |
| D-4 | How should tests exercise Windows key folding on Linux and macOS CI? | Patch `sys.platform` and `os.path.normcase`; add a native Windows test | Call `normcase` unconditionally (diverges from `roots._path_key`); native Windows tests only (no Linux coverage) | `tests/test_cli.py`:2137 already patches `os.path.normcase`; CI `test` matrix runs `windows-latest` | yes |
| D-5 | Split the plan further, given advisory `IPD-Z603` (8 items, 10 paths)? | No | Move the `report` alias or the `mypy` gate into separate child plans | Each item is one concern in about one file; this child owns whole-Set validation; a split adds orchestration without reducing risk | yes |
| D-6 | Where do the `file_io.py` regression tests go? | `tests/test_file_io_provenance.py` | `tests/test_compatibility.py` (original), which has no run-instance fakes | `tests/test_file_io_provenance.py`:1035 already drives `register_file_provenance(..., defer=True)` | yes |

### Step S6

- Checked: whether the review's edits need another pass. E-06, E-07, and E-08 were added and `- Scope-Paths:` changed, so rule 1 required one. I re-read the full revised plan against R1 through R7 and swept for stale wording: the old "5 targeted production/CI files", "Depends on: E-01, E-02, E-03" on E-04, `file_io` in E-01 and V-01, the original test command, the doc-sync N/A claim, and every `E-0n` in dependencies, the diagram, Proposed changes, and V-items. The sweep found two more defects, corrected in the same pass: the V-02 `grep "is not accepted"` check would also match `docs/cli.md`:91 and :889, so it now matches `does not accept .--all|omitting .--all`; and E-07 (1) placed `registration_count` on the pending entry, while the code stores it in `item.record_ref` (`file_io.py`:2892). E-05 was moved after its dependencies and E-06 into task group 1. `aw ipd lint --phase review-finalize` exits `0` with two `info` advisories (`IPD-Z603`, addressed in D-5).

AW-REVIEW: DONE
