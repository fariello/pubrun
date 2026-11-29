# Review findings: ipd d4fpad

- Subject-Id: d4fpad
- Subject-Type: ipd
- Reviewed-At: 2026-11-29
- Reviewer: Claude Opus 5.5
- Verdict: APPROVE WITH REVISIONS APPLIED

## Round 1

### Step P

- Checked: the complete text of `.aw/records/plans/pending/20261128-a1128-bugs-07-d4fpad-fix-analysis-diff-regression-render-and-benchmark-harness-bu.ipd.md` against `.aw/system/workflows/technical-writing/technical-writing.md` requirements 1 through 12. The plan was tracked and unchanged (`git status --short` empty at HEAD `ce7bbfd`), so no pre-review snapshot commit was needed. `aw ipd lint --phase author --agent` exited `0` (`outcome: clean`, seven `IPD-C802` dash advisories) before revision. Writing defects: the Goal said "five defects" and listed six; the Findings table had one `BUG-46` row while E-03 and E-04 cited `BUG-46b` and `BUG-46a` (PR-001); each E-item stated an outcome with no test inputs or expected values (PR-002 to PR-007); the gate was one sentence (PR-010). Requirement 12: the plan had no diagram; a flowchart from each E-item to the functions it fixes and the test file that covers it is now in the Goal.

### Proofreading

#### Changes
| Location | Old text summary | New text summary | Reason |
|---|---|---|---|
| Goal | One sentence, "five defects", six listed | Numbered list of six defects, each with its ID and observed symptom | PR-001, requirement 2 |
| Goal diagram | None | Flowchart from E-items to fixed functions to test files to E-05 | Requirement 12 |
| E-01 to E-04 | One-sentence outcomes | Code change with line references, then one bullet per test with input, call, expected value, and the HEAD value seen by probe | PR-002 to PR-007 |
| E-05 | Six test files, unspecified `mypy` | Eight test files, `-p randomly`, isolated cache, `mypy` from `[tool.mypy].files` | PR-008 |
| Project conventions | Two bullets | Test files per module, CI platforms, `-p randomly`, no source-reading tests, `av9iix` overlap rule | PR-008, PR-011 |
| Findings | One `BUG-46` row covering two modules | `BUG-46a` (render) and `BUG-46b` (regression) rows | PR-001 |
| Proposed changes | Code details with em dashes | One line per module pointing at its E-item | PR-010 |
| Deferred | "None" | `CHANGELOG.md` with `Carrier-Declined`, `av9iix` edge cases with `Carrier: av9iix` | PR-011 |
| V-01 to V-05 | "Paste pytest output showing tests passing" | Named diff hunks, named tests, `-p randomly`, CI matrix status | PR-009 |
| Approval and execution gate | One sentence | Five-point execution contract | PR-010 |

#### Issues
| ID | Location | Ambiguity | Information needed | Recommended answer | Recommendation strength |
|---|---|---|---|---|---|

### Step T

- Checked: front matter (`- Kind: child`, `- Set: a1128-bugs`, `- Order: 7`, `- Item-Dependencies: none`), `- Scope-Paths:` (four source files, two test files), five E-items in five task groups, and the row for `d4fpad` in orchestrator `u658v4` (E-07 confirms `d4fpad` reaches `executed` with tests for `BUG-42` through `BUG-46`).

1. No: no spec, CLI flag, configuration key, or manifest schema change. `yr2aww` (Order 08) depends on `executed:d4fpad`. The `--table` default output changes (PR-007), which restores documented behavior.
2. No: `redact_result` scrubs identifying strings from shared benchmark results, but the change only stops degenerate needles; real home paths stay scrubbed, and the share-safety check after it is unchanged.
3. Moderately: five E-items reach four modules in two subsystems (diff analysis and the benchmark harness).
4. Yes: `- Scope-Paths:` lists all six files.
5. Low: every change is local and reversible; the worst failure is a wrong diff or benchmark row.

AW-TIER: standard

### Step R1

- Checked: `src/pubrun/_bench/harness.py` (`_child_env_with_checkout_src`:227, `_time_once`:270, `_run_baseline_pass`:381 with the env copy at :401, `redact_result`:715); `src/pubrun/_bench/scenarios.py`:184-210 (six `file_read.py` scenarios); `src/pubrun/_bench/workloads/file_read.py` (`_mode`:54, `_read_once`); `src/pubrun/bundle/share_safety.py` (`_DEGENERATE_HOME_VALUES`:596, `_clean_home_dir_candidates`:713); `src/pubrun/analysis/diff.py` (`_infer_manifest_os_family`:34, `_infer_pathsep`:58, `_is_path_var`:139, `_normalize_manifest`:164 with markers at :195-201, `compare_manifests`:391, `path_split` branch :465); `src/pubrun/analysis/regression.py` (`_nonneg_finite_size`:100, `diff_data_files`:472 with `size_bytes` reads at :500, :515, :528, :529, `_stream_git_patch`:1107 with `Popen` at :1152-1159, numstat `subprocess.run`:1387); `src/pubrun/analysis/render.py` (`_summarize_change`:728, `_render_table`:769, `_cell`:777, `print_diff`:824); `src/pubrun/__main__.py`:1163-1165; `src/pubrun/resources/default.toml`:643-648; `tests/test_cli_diff_bugs.py` (`_env_manifest`:379, `TestDiffEngine`:383, `TestRender`:462, `test_table_truncates_added_removed_same`:491); `tests/test_bench_command.py` (`_load_harness`:24, `TestRedaction`:40); `tests/test_benchmark_intake_bugs.py`:189-202; `benchmarks/test_benchmarks.py`:131-165; `tests/test_sample_hash_and_dir_consumers.py` (`_sampled_dir_record`); `pyproject.toml` (`addopts`:106, markers:107, `[tool.mypy]`:125).
- Verified by probe (`BUG-42`): with `_time_once` replaced by a recorder, `_run_baseline_pass` passes `PUBRUN_BENCH_FILE_MODE` values `baseline`, `open-stat`, `open-hash-stream`, `open-hash-fallback`, `register-stat`, `register-hash` to the six `file_read.py` scenarios. Running `file_read.py` with the recorded `hotpath-open-stat` environment exits `0` and creates `runs/pubrun-file_read-*` under its cwd; with `PUBRUN_BENCH_FILE_MODE=baseline` it exits `0` and creates no `runs` directory.
- Verified by probe (`BUG-43`): with `expanduser` returning `"/"`, `getuser` `"benchuser"`, and `node` `"localhost"`, `redact_result` gives `Linux 6.1 x86_64<redacted>GNU`, `gpu<redacted>a100`, `needs <redacted>dev<redacted>shm`. With `"C:\\"` and `"C:"`, `C:\tmp\x` becomes `<redacted>tmp\x` and `<redacted>\tmp\x`. With `"/opt/benchhome/"`, `/opt/benchhome/project` becomes `<redacted>project` (the needle keeps its trailing slash at HEAD) and the other strings are unchanged.
- Verified by probe (`BUG-44`): hashed `aaa` versus `bbb` gives `path_split` with `added ['bbb]']`; plain `/a:/b` versus redacted gives `path_split` with `added ['[REDACTED]']`; plain versus hashed gives `added ['[HASHED', 'ccc]', 'sha256']`; plain `PATH` `/x:/y` versus `/x:/new:/y` gives `path_split` with `added ['/new']`.
- Verified by probe (`BUG-45`): directory records with `size_bytes` 4096 versus 64, equal `directory_fingerprint.total_size_bytes` 100, and no digest give one `content_changed` entry with sizes 4096 and 64.
- Verified by probe (`BUG-46b`): a `Popen` wrapper that starts a Python child writing 200,000 bytes to standard error returns `('', False, 'git diff timed out')` after the full 3-second deadline; with `stderr=subprocess.DEVNULL` it returns `('diff --git a/x b/x\n+line\n', False, None)` in 0.02 seconds.
- Verified by probe (`BUG-46a`): `print_diff(..., table=True, wrap=True, max_length=10)` cuts both cells to 10 characters; `max_length=-3` prints 47 `v` characters (`s[:-3]`).

### Step R2

- Checked: E/V bijection (E-01 to E-05 to V-01 to V-05), dependencies (E-05 on E-01 to E-04), `- Scope-Paths:` against every file to change, and whether each V-item can be checked from pasted output.
- Found: the original V-items accepted "tests passing" with no named test, case, or diff hunk (PR-009). E-05 omitted the two other test files that call the changed harness functions and did not say how to run `mypy` (PR-008). The original "creates no pubrun run directory" claim cannot be observed when `_time_once` is replaced by a recorder (PR-002).
- Reachability: every V-item demands a diff or test output, so all are reachable by construction.

### Step R3

- Checked: whether any new test can touch state outside `tmp_path` or depend on the host.
- `import pubrun` with default settings starts a run in `./runs/` (seen during this review). The E-01 subprocess test runs in a fresh `tmp_path` cwd and asserts that directory, so it cannot write into the repository.
- The E-01 redaction test patches `os.path.expanduser`, `getpass.getuser`, and `platform.node`, so the real host name and user name never enter the assertion and Windows reads no `USERPROFILE` (PR-003).
- The E-03 `_stream_git_patch` test starts `sys.executable` rather than a fake `git` script, so it runs on Windows, and writes stdout in binary mode so Windows adds no `\r` (PR-006).

### Step R4

- Checked: A, C, D, E, F, right-sizing, and spec/documentation sync.
- A: no data or migration.
- C: the degenerate-home rule matches `_clean_home_dir_candidates`; the plan copies the rule rather than importing a private helper from `pubrun.bundle` into `pubrun._bench`.
- D: `av9iix` (Set `a1128-edge`) proposes the same `_stream_git_patch` and table-view fixes (PR-011).
- E: the original E-03 changed only the content comparison, leaving added and removed directory rows with the inode size (PR-005). The original E-04 did not say that the default `[diff].wrap = true` makes `pubrun diff --table` stop truncating after the fix (PR-007).
- F: escape-sequence sanitizing and other `diff.py` edge cases stay with `av9iix`.
- Right-sizing: five E-items, six Scope-Paths, one source module per E-item except E-01 (two functions in one module).
- Spec/doc sync: none needed; `print_diff`'s docstring, `docs/cli.md` (`--wrap` / `--no-wrap`), and the benchmark README already describe the fixed behavior.
- Platform: the main CI test job runs `tests/` on Windows and macOS. The path separator in E-02 comes from `host.os_name` through `_infer_pathsep`, so the tests set it (PR-004).

### Step R7

- Checked: pending plans naming these files or functions. `av9iix` (Set `a1128-edge`, Order 7, `to-review`, no dependency edge) repeats the `stderr=subprocess.DEVNULL` fix (its E-02) and the `wrap` / `max_length` fix (its E-03), and adds new `_normalize_manifest` markers for `"suppressed"` and `"unavailable"` (its E-01). `yr2aww` (Order 08) depends on `executed:d4fpad`. Orchestrator `u658v4` E-07 expects this plan to reach `executed`.
- Duplicate work, not file overlap, is the concern: Project conventions now tell the executor to confirm an already-applied fix with this plan's tests, add only missing tests, and extend the E-02 marker helper with any marker `av9iix` added. File overlap is handled by runner isolation and is not raised.

### Step S5

- Checked: whether any finding needs the human's decision. None does. The `--table` behavior change restores the documented contract (docstring, `docs/cli.md`), so it is a bug fix rather than a policy choice; it is stated in E-04 so an approver sees it. Every expected value was settled by running the code. No open questions remain.

### Findings

| ID | Severity | Scope | Area | Evidence | Finding | Remediation Risk | Decision | Resolution |
|---|---|---|---|---|---|---|---|---|
| PR-001 | LOW | IN-SCOPE | Writing / IDs | Goal "five defects" with six listed; Findings row `BUG-46`; E-03 `BUG-46b`, E-04 `BUG-46a` | Defect count and IDs disagree across sections. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Six numbered defects in the Goal; Findings split into `BUG-46a` and `BUG-46b`. Recommendation strength: very strong. |
| PR-002 | MEDIUM | IN-SCOPE | R2 observability | `harness.py`:401 env copy; probe: `file_read.py` with `open-stat` creates `runs/pubrun-file_read-*` | "Creates no pubrun run directory" cannot be seen with `_time_once` mocked, and the plan did not say which scenarios to check. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | E-01 has a recorder test over all six named scenarios plus one real `file_read.py` child in `tmp_path` asserting no `runs/pubrun-*`. Recommendation strength: strong. |
| PR-003 | MEDIUM | IN-SCOPE | R3 portability | `os.path.expanduser` reads `USERPROFILE` on Windows; probes of `"/"`, `"C:\\"`, `"C:"`, `"/opt/benchhome/"` | A test that sets `HOME="/"` does nothing on Windows; host user and node names could collide with test strings; no check that real home paths stay scrubbed. | C:Low; U:Low; S:Medium; F:Low; Overall:Low | FIXED | E-01 patches `expanduser`, `getuser`, `platform.node`; covers `/`, `C:\`, `C:`, and a real home, with probed HEAD values. Recommendation strength: strong. |
| PR-004 | MEDIUM | IN-SCOPE | R4 portability | `diff.py` `_infer_pathsep`:58 falls back to `os.pathsep` (`;` on Windows) | Without `host.os_name` the `:` split, and so the failure at HEAD, does not happen on Windows; the redacted case and the plain-`PATH` non-regression were missing. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | E-02 sets `"host": {"os_name": "Linux"}` and lists four cases with exact expected dicts. Recommendation strength: strong. |
| PR-005 | MEDIUM | IN-SCOPE | R4 E completeness | `regression.py`:500, :515 `added`/`removed` read `size_bytes` | Fixing only the content comparison leaves added and removed directory rows showing the inode size. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | E-03 uses the helper at all four reads and tests the `added` row and the no-fingerprint case. Recommendation strength: strong. |
| PR-006 | MEDIUM | IN-SCOPE | R3 portability | Probe: `Popen` wrapper with 200,000-byte stderr times out at HEAD, returns in 0.02 s with `DEVNULL` | A fake `git` shell script cannot run on Windows CI, and the plan gave no mechanism or expected tuple. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | E-03 specifies the `sys.executable` wrapper, binary stdout, the call arguments, the expected tuple, and a 5-second bound. Recommendation strength: strong. |
| PR-007 | MEDIUM | IN-SCOPE | R4 E user-visible change | `default.toml`:645 `wrap = true`; `__main__.py`:1163 | The fix makes `pubrun diff --table` stop truncating by default; the plan did not say so or give exact negative-`max_length` output. | C:Low; U:Medium; S:Low; F:Low; Overall:Low | FIXED | E-04 states the change and its documentation basis and lists three cases with exact assertions, plus the existing truncation test. Recommendation strength: strong. |
| PR-008 | MEDIUM | UNDER-SCOPE | R2 validation set | `tests/test_benchmark_intake_bugs.py`:189 calls `redact_result`; `benchmarks/test_benchmarks.py`:131-165 checks Pass 0 env; `pyproject.toml`:125 | E-05 skipped two test files that exercise the changed functions, ran without `-p randomly`, and left `mypy` unspecified. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | E-05 runs eight files with `-m "not slow" -p randomly` and bare `mypy`. Recommendation strength: strong. |
| PR-009 | MEDIUM | IN-SCOPE | R2 evidence | Original V-01 to V-05 | V-items accepted "tests passing" without naming tests, cases, or diff hunks. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Each V-item names its diff hunks and test cases; V-05 records CI matrix status. Recommendation strength: strong. |
| PR-010 | MEDIUM | UNDER-SCOPE | S7 execution contract | Original gate; seven `IPD-C802` advisories | The gate lacked the scope fence, never-push, the rule against weakening a failing test, and runner-versus-executor lifecycle ownership. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Five-point execution contract; dashes removed. Recommendation strength: strong. |
| PR-011 | LOW | IN-SCOPE | R7 duplicate work | `av9iix` E-01, E-02, E-03 | Two of this plan's fixes are also in `av9iix`, which may run first; `av9iix` may add new markers that E-02 must recognize. Deferred had no carriers. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Project conventions give the already-applied rule; Deferred lists `Carrier: av9iix` and a `Carrier-Declined` for `CHANGELOG.md`. Recommendation strength: strong. |

### Decisions

| ID | Question | Chosen | Alternatives considered | Basis | Reversible |
|---|---|---|---|---|---|
| D-1 | Review tier for `d4fpad` | `standard` | `simple` | Tier Q3 moderate (four modules, two subsystems), Q2 no | yes |
| D-2 | Reuse `_clean_home_dir_candidates` in the harness? | Copy the rule | Import the private helper from `pubrun.bundle.share_safety` | Avoids a private cross-subsystem import; the rule is four checks | yes |
| D-3 | How to observe "no run directory" in Pass 0? | One real `file_read.py` child in `tmp_path` | Drop the claim | The claim is the defect's user-visible effect, and the child runs in under a second | yes |
| D-4 | Raise the `--table` default change as a human question? | No, state it in E-04 | Open question | The docstring and `docs/cli.md` already promise this behavior | yes |
| D-5 | Directory record without a fingerprint | No size, no size-based change | Fall back to `size_bytes` | The inode size is the defect; falling back would keep it | yes |

### Step S6

- Checked: whether the review's edits need another pass. Every E-item and V-item was rewritten, so rule 1 required one. I re-read the revised plan and swept for stale wording: `BUG-46` without suffix, "five defects", `HOME="/"` as a test mechanism, "fake git", `stderr=subprocess.PIPE`, the E-05 file list, the diagram, Proposed changes, and every V-item. The sweep found two more defects, fixed in the same pass: the `_stream_git_patch` child printed text, which adds `\r` on Windows and breaks the expected tuple, so it now writes binary; and the `C:` drive case did not say what value it checks, so it now names `C:\tmp\x` and the probed HEAD outputs. No further findings. `aw ipd lint --phase review-finalize --agent` exits `0` (`outcome: clean`, no findings), and `aw check plans` does not list `d4fpad`.

AW-REVIEW: DONE
