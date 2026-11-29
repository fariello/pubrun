# Review findings: ipd 8h0pq4

- Subject-Id: 8h0pq4
- Subject-Type: ipd
- Reviewed-At: 2026-11-29
- Reviewer: Claude Opus 5.5
- Verdict: APPROVE WITH REVISIONS APPLIED

## Round 1

### Step P

- Checked: the complete text of `.aw/records/plans/pending/20261128-a1128-test-02-8h0pq4-close-bundle-reconcile-json-broken-pipe-and-plot-py-test-gap.ipd.md` against `.aw/system/workflows/technical-writing/technical-writing.md` requirements 1 through 12. The plan was tracked and unchanged (`git status --short` empty at HEAD `edc0ea6`), so no pre-review snapshot commit was needed. `aw ipd lint --phase author --agent` exited `0` (`outcome: clean`, two `IPD-C802` dash advisories) before revision. Writing defects: each E-item packed five to seven test cases into one sentence with no expected values (PR-008); the V-items named a result field that does not exist (PR-002); the entity-relationship diagram described ownership rather than which function each test reaches. Requirement 12: the diagram is now a flowchart from each E-item to the functions it exercises and the entry point it calls.

### Proofreading

#### Changes
| Location | Old text summary | New text summary | Reason |
|---|---|---|---|
| Goal | One sentence listing five areas | Numbered list of the five areas plus "only test files change" | Requirement 2 |
| Goal diagram | `erDiagram` of test file to module | Flowchart from each E-item to the functions and entry point it tests | Requirement 12 |
| E-01 to E-05 | One sentence each, cases listed without inputs or expected text | One bullet per case with input, call, and expected value or message | PR-001, PR-003, PR-005, PR-008 |
| Project conventions | Coverage baseline from older HEADs | Baseline measured at `edc0ea6`, target missed lines per module, `extra-suites` job facts, `-p no:randomly`, cross-plan note | PR-007 |
| Deferred | Two bullets without carriers | Three bullets, each with `- Carrier:` or `- Carrier-Declined:` | PR-009 |
| Approval and execution gate | One sentence | Five-point execution contract | PR-010 |

#### Issues
| ID | Location | Ambiguity | Information needed | Recommended answer | Recommendation strength |
|---|---|---|---|---|---|

### Step T

- Checked: front matter (`- Kind: child`, `- Set: a1128-test`, `- Order: 2`, `- Item-Dependencies: none`), `- Scope-Paths:` (five test files, one new), five E-items in one task group, and orchestrator `q2nrrq`.

1. No: tests only; no spec, CLI, file format, or configuration change. `z1mzab` and `vslh3s` depend on this plan reaching `executed`.
2. No: no code guarding private data, commits, worktree isolation, merges, or the sandbox.
3. Moderately: five E-items reach five modules in four unrelated subsystems (bundle export, RO-Crate, reconciliation, JSON output) plus a benchmark script, and one test file is new and collected by a separate CI job.
4. Yes: `- Scope-Paths:` lists all five files.
5. No for data loss. A careless broken-pipe test can silence the test session's own output (PR-004), which is recoverable.

AW-TIER: standard

### Step R1

- Checked: `src/pubrun/bundle/export.py` (`BundleVerifyResult.valid`:163, `_detect_archive_format`:956, `_inspect_gzip_header`:1052, `_read_targz_in_memory`:1070, `verify_bundle`:1179); `src/pubrun/bundle/rocrate.py` (`_sanitize_run_id_fragment`:45, `_normalize_redacted_runs`:121, `build_rocrate_metadata`:183, `validate_rocrate_graph`:514); `src/pubrun/reconcile/engine.py` (`_SLURM_LEGACY_ENV_KEYS`:38, `_plain_env_value`:171, `_extract_legacy_slurm_env`:182, `_extract_scheduler`:208, `candidate_from_run_dir`:273); `src/pubrun/report/json_output.py` (`_is_broken_pipe_error`:183, `_neutralize_broken_stdout`:194); `benchmarks/plot.py` (`_need_matplotlib`, `_fnum`, `plot_group`, `main`); `tests/test_bundle_export.py` (`test_verify_bundle_detects_tar_and_gzip_header_and_link_violations`:849); `tests/test_bundle_rocrate.py` (`test_multi_run_rocrate_and_collision_safe_ids`:249, `test_validate_rocrate_graph_negative_cases`:438); `tests/test_reconcile_core.py` (`test_candidate_from_run_dir_extracts_lock_manifest_and_legacy_slurm`:820); `tests/test_json_output.py`:255-366; `benchmarks/test_benchmarks.py` loader; `.github/workflows/ci.yml` `extra-suites`; `tox.ini` `[testenv:extra]`; `pyproject.toml` pytest `addopts`.
- Verified by running the four `tests/` files with coverage at `edc0ea6`: 114 passed; `export.py` 84% (121 missed), `rocrate.py` 84% (60), `engine.py` 88% (41, not the plan's 89% and 37), `json_output.py` 85% (29). The plan's target lines are in the `Missing` column.
- Verified by probe: every `.tar.gz` case in the revised E-01 produces the quoted error with `valid False`, and `tmp_path` holds only the written archives afterwards. A non-gzip file is routed to the tar reader only by its `.tar.gz` suffix (`_detect_archive_format`).
- Verified by probe: the three `#run-` lists and the nine rejection messages in E-02; the seven `scheduler` results in E-03.
- Verified in Python: `OSError(errno.EPIPE, "x")` is constructed as `BrokenPipeError`; `exc = OSError("x"); exc.errno = errno.EPIPE` stays `OSError` and `_is_broken_pipe_error` returns `True` for it (PR-003). Probed the four `_neutralize_broken_stdout` stream cases of E-04 on test-owned files: on `linux` a file stays `sys.stdout` and holds only `"before"`; on `win32` `sys.stdout` becomes `StringIO` and the file is closed; a wrapper whose `flush()` raises is closed and replaced; an `io.StringIO` stays in place.
- Verified by running `benchmarks/plot.py` `main()`: `summary.csv` writes three PNG files starting `\x89PNG\r\n\x1a\n`; an all-blank CSV prints `No plottable rows found in the CSV.`; with `sys.modules["matplotlib"] = None` it exits `2`.

### Step R2

- Checked: E/V bijection (E-01 to E-05 to V-01 to V-05), dependencies (none), `- Scope-Paths:` against every file to change, and whether each V-item can be checked from pasted output.
- Found: V-01 to V-04 accepted "coverage increased above the file baseline", which a single new line satisfies (PR-007). The V-items and Proposed changes asserted `result.ok`, which does not exist (PR-002). E-05 required both a module-level `importorskip` and a test that runs without `matplotlib` (PR-005).
- Reachability: every V-item demands test output, so all are reachable by construction.

### Step R3

- Checked: whether any test can touch state outside `tmp_path`.
- `_neutralize_broken_stdout` calls `os.dup2` on the stream's descriptor. A test that passes the real `sys.stdout` (descriptor `1`) would point the pytest process's output at `os.devnull` for the rest of the session, and replacing `sys.stdout` without `monkeypatch` would leak to later tests (PR-004). Fixed: only test-owned streams, installed through `monkeypatch`.
- `benchmarks/plot.py main()` writes to `benchmarks/results/` by default. Fixed: always pass `--out` under `tmp_path` (PR-005).
- The plan's validation command already isolates `COVERAGE_FILE` and `cache_dir`; the V-items now do too.

### Step R4

- Checked: A, C, D, E, F, right-sizing, and spec/documentation sync.
- A: no data or migration.
- C: reuse of existing helpers (`_sample_redacted_manifest`, `_write_json`, the tar builder, the `benchmarks/test_benchmarks.py` loader) is now required.
- D: the original E-01 re-specified seven cases the existing tar test already pins (PR-001); E-03 repeated the existing list-form case (PR-008). Both now say what is already covered.
- E: E-03 said "ignores redacted or non-plain values", but a plain string value is accepted. The revised cases state the real rule (PR-008).
- F: `CONTRIBUTING.md` and the `jsonschema` guards stay with `vslh3s` and `z1mzab`.
- Right-sizing: five E-items, five Scope-Paths, each one file.
- Spec/doc sync: none needed; tests only.
- Platform: the main test job runs `tests/` on Windows, so an `EINVAL` test without a fixed platform would return `True` there and fail (PR-006).

### Step R7

- Checked: pending plans naming these functions or test files: `vslh3s` (Order 04, carries `CONTRIBUTING.md`, depends on `executed:8h0pq4`), `z1mzab` (Order 03, `jsonschema` guards in two of these files, depends on `executed:8h0pq4`), `nnx2ae` (Order 01, names `8h0pq4` as the owner of these gaps), `wr3nlm` (Set `a1128-edge`, changes `_read_targz_in_memory` error handling), `hm25wu` (Set `a1128-bugs`) and `6i97se` (Set `a1128-perf`), both editing `reconcile/engine.py`, and `nigkvw` (mentions `_neutralize_broken_stdout` as context only).
- No duplicate test work. Production changes in other Sets can change the expected messages or line numbers, so Project conventions now tell the executor to assert the newer behavior and record it. File overlap itself is handled by runner isolation and is not raised as a hazard.

### Step S5

- Checked: whether any finding needs the human's decision. None does: every expected value was settled by running the code, and the deferrals follow sibling ownership already recorded in orchestrator `q2nrrq`. No open questions remain.

### Findings

| ID | Severity | Scope | Area | Evidence | Finding | Remediation Risk | Decision | Resolution |
|---|---|---|---|---|---|---|---|---|
| PR-001 | MEDIUM | IN-SCOPE | R4 D duplicate work | `tests/test_bundle_export.py`:849-955 already tests symlink, hardlink, `uname`/`gname`, `uid`/`gid`, `FNAME`, bomb, PAX `uname` | The original E-01 listed cases already pinned and omitted others that are untested (truncated stream, absolute and `../` paths, `max_members`). | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | E-01 names the covered cases to skip and specifies ten uncovered cases with exact messages, all verified by probe. Recommendation strength: strong. |
| PR-002 | MEDIUM | IN-SCOPE | R1 reference | `src/pubrun/bundle/export.py`:163 `valid: bool`; `_detect_archive_format`:966-973 | The plan asserted `result.ok`, which does not exist, and an invalid-magic file reaches the tar reader only when named `.tar.gz`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | E-01 asserts `result.valid is False` and names the file `bad.tar.gz`. Recommendation strength: very strong. |
| PR-003 | MEDIUM | IN-SCOPE | R1 correctness | Python: `type(OSError(errno.EPIPE, "x")).__name__ == "BrokenPipeError"` | The `EPIPE` case as written tests the `BrokenPipeError` branch again; the separate `errno == EPIPE` branch (line 187-188) stays unreached. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | E-04 builds `exc = OSError("x"); exc.errno = errno.EPIPE`; V-04 requires quoting that line. Recommendation strength: very strong. |
| PR-004 | MEDIUM | IN-SCOPE | R3 test isolation | `src/pubrun/report/json_output.py`:207-208 `os.dup2(devnull_fd, stdout_fd)`; :227 `sys.stdout = io.StringIO()` | Testing "a real file-backed `sys.stdout`" with the process's own standard output would redirect descriptor `1` to `os.devnull` for the rest of the session and leak a replaced `sys.stdout`. | C:Low; U:Low; S:Low; F:Medium; Overall:Medium | FIXED | E-04 requires test-owned files under `tmp_path`, installed with `monkeypatch.setattr(sys, "stdout", ...)`, and forbids the real descriptor. Recommendation strength: strong. |
| PR-005 | MEDIUM | IN-SCOPE | R2 executability | `benchmarks/plot.py` `main()`: path check before `_need_matplotlib()`; default `--out` is `benchmarks/results` | Module-level `importorskip("matplotlib")` contradicts a test that runs without `matplotlib`; the default output path writes into the repository; the exit-`2` test needs an existing CSV. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | E-05 skips per rendering test, always passes `--out` under `tmp_path`, loads the script with `spec_from_file_location`, and states the CSV precondition. Recommendation strength: strong. |
| PR-006 | LOW | IN-SCOPE | R4 portability | `.github/workflows/ci.yml` main job runs `tests/` on Windows | "`False` for `EINVAL` on Linux" without fixing `sys.platform` fails on the Windows runner. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Every platform-dependent case sets `sys.platform` with `monkeypatch`. Recommendation strength: strong. |
| PR-007 | MEDIUM | IN-SCOPE | R2 evidence | Coverage run at `edc0ea6`: `engine.py` 88% (41 missed), not 89% (37) | "Coverage increased above the file baseline" passes with one new line and does not show the named functions were reached; one baseline was stale. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Project conventions list target missed lines per module; each V-item requires those lines absent from `Missing`, with a rule for moved lines. Recommendation strength: strong. |
| PR-008 | MEDIUM | IN-SCOPE | R2 / R4 E | Probes of `build_rocrate_metadata` and `candidate_from_run_dir`; `_plain_env_value`:172-174 accepts plain strings | E-02 and E-03 gave no inputs or expected values, E-03 repeated an existing case, and "ignores non-plain values" is wrong for plain strings. The `_extract_scheduler` precedence was not tested. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | E-02 gives three derivation cases and nine rejections; E-03 gives seven cases including lock and manifest precedence, all with probed results. Recommendation strength: strong. |
| PR-009 | LOW | IN-SCOPE | Lifecycle record | `aw check plans`: `check.ipd-uncarried-obligation` listed `8h0pq4` | The Deferred bullets named owners in prose only. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Added `- Carrier: vslh3s`, `- Carrier: z1mzab`, and a `- Carrier-Declined:` for the stream cap; `8h0pq4` no longer appears in that check. Recommendation strength: very strong. |
| PR-010 | MEDIUM | UNDER-SCOPE | S7 execution contract | Original gate | The gate lacked the scope-fence declaration, never-push, a rule against changing code to fit a test, and runner-versus-executor lifecycle ownership, and told the executor to move the plan itself. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Five-point execution contract. Recommendation strength: strong. |

### Decisions

| ID | Question | Chosen | Alternatives considered | Basis | Reversible |
|---|---|---|---|---|---|
| D-1 | Review tier for `8h0pq4` | `standard` | `simple` | Tier Q3 moderate (four subsystems, new CI-collected file); test isolation risk in E-04 | yes |
| D-2 | Test the `.tar.gz` stream cap? | No, `Carrier-Declined` | Build a more than 1 MiB header archive | The size limit is already tested; the cap is a backstop | yes |
| D-3 | How should V-items prove the new tests reach their target? | Named missed lines absent from `Missing` | Percentage above baseline (original) | A percentage rise does not show which branch was reached | yes |
| D-4 | Where should `importorskip("matplotlib")` go? | Inside each rendering test | Module level (original) | Exit-code tests must run without `matplotlib` | yes |

### Step S6

- Checked: whether the review's edits need another pass. Every E-item and V-item was rewritten, so rule 1 required one. I re-read the revised plan and swept for stale wording: `result.ok`, `OSError(errno.EPIPE`, `importorskip` placement, `84% file baseline`, `89%`, `BadGzipFile`, the diagram, Proposed changes, and every V-item. The sweep found one more defect, fixed in the same pass: the target-line list for `rocrate.py` named lines 559-560, which belong to the `conformsTo` list form that E-02 does not test. I removed them. No further findings. `aw ipd lint --phase review-finalize --agent` exits `0` (`outcome: clean`, no findings).

AW-REVIEW: DONE
