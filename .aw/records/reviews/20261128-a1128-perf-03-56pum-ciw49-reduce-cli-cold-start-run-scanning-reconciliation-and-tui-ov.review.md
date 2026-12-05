---
subject: 56pum-ciw49
subject_type: ipd
---
<!-- aw-managed: review metadata lives in .aw/records/meta/56pum-ciw49.jsonl; use aw show 56pum-ciw49; agents read .aw/AGENT_QUICKSTART.md -->
# Review findings: ipd 56pum-ciw49

## Round 1

### Step P

- Checked: the complete text of `.aw/records/plans/pending/20261128-a1128-perf-03-56pum-ciw49-reduce-cli-cold-start-run-scanning-reconciliation-and-tui-ov.ipd.md` against `.aw/system/workflows/technical-writing/technical-writing.md` requirements 1 through 12. The plan was tracked and unchanged at HEAD `6c70f78`, so no pre-review snapshot commit was needed. `aw ipd lint --phase author --agent` before the review: outcome clean, 0 findings.

### Proofreading

#### Changes
| Location | Old text summary | New text summary | Reason |
|---|---|---|---|
| Goal | One sentence listing five kinds of overhead | Numbered list of four user-facing paths; each names the code, what it does today, and which E-item fixes it | PR-012, requirements 2 and 5 |
| Goal diagram | Three nodes; edges did not match item dependencies | Flowchart of E-01 to E-06 with the dependency edges stated in `Depends on:` | PR-012, requirement 12(d) |
| E-01 | Lazy sizes, legacy Slurm fast rejection, try-and-open, lock constant in one item | Lazy sizes with an eligibility rule, `RunInfo.has_manifest`, four named test groups, explicit do-not-change list | PR-002, PR-004, PR-005, PR-006 |
| E-02 | Optional `None` default, test in one of two files | `has_manifest` probe kept, dict passed only when read succeeded, test in `tests/test_reconcile_core.py` with a call counter | PR-007 |
| E-03 | "Move `pubrun.status` imports inside dispatch handlers" | `_status_labels.py`, lock constant at four named sites, custom `--version` action, local import in `_run_bundle`, baseline capture | PR-001 |
| E-04 | "already-classified manifest state"; "deterministic for tests" | `has_manifest`; named debounce constant; last value wins; test wait rule; two new tests | PR-004, PR-008 |
| E-05 / E-06 | E-05 held the details worker change and whole-Set validation | E-06 holds the worker change with guards; E-05 keeps whole-Set validation (orchestrator `67pun-mut28` cites V-05) | PR-009, PR-010 |
| Findings table | PERF-04 and PERF-06 author measurements | Author text kept; review re-measurement and import trace appended | PR-002, PR-001 |
| Deferred | Two bullets, one without a carrier | Carriers for siblings and PERF-11; two Carrier-Declined items; `54ves-jes61` carrier for the rest of `BUG-53` | PR-002, PR-005, PR-009 |
| V-01 to V-06 | Absolute bars against authoring baselines; "test output verifying" without a mechanism | Same-machine before and after measurements, named test groups, counting mechanisms, code paths for runtime observations | PR-003, PR-004, PR-007 |
| Approval and execution gate | `standard`; one sentence with "move this plan to executed/" | `exception` with cohesion rationale; five-point execution contract | PR-010, PR-011 |

#### Issues
| ID | Location | Ambiguity | Information needed | Recommended answer | Recommendation strength |
|---|---|---|---|---|---|

### Step T

- Checked: front matter (`- Kind: child`, `- Set: a1128-perf`, `- Order: 3`, `- Item-Dependencies: executed:23gew-hof80, executed:10gah-mar92`), the original eight Scope-Paths, five E-items in three task groups, and the `56pum-ciw49` row in orchestrator `67pun-mut28`.

1. Yes: CLI help and version output must stay identical, and the plan adds a keyword to the public helper `candidate_from_run_dir` and an attribute to `RunInfo`.
2. No: none of the guarded areas (leak sanitizer, commit helpers, lane containment, sandbox).
3. Yes: four unrelated subsystems (status scanning, reconciliation, CLI startup, TUI widgets).
4. Yes: Scope-Paths was listed; review added `src/pubrun/_status_labels.py` and `tests/test_reconcile_core.py`.
5. Moderate: a mistake could misclassify run status, break `--version`, or make TUI tests flaky; nothing deletes data and every change is revertible.

AW-TIER: complex

### Step R1

- Checked: `src/pubrun/status.py` (`RunInfo.__init__`, `_populate_artifact_sizes`, `_make_degraded`, `_classify`, `_load_from_manifest`, `_load_from_lock`, `_apply_scheduler_from_manifest`, `_extract_legacy_slurm_env`, `_load_reconciliation_sidecar`, `render_verbose_list`, `render_inspect`, the four `Run.LOCK_FILENAME` sites, `VALID_STATUSES`); `src/pubrun/tracker.py::Run.LOCK_FILENAME`; `src/pubrun/core.py` (tracker import under `TYPE_CHECKING` only); `src/pubrun/__init__.py` (`__getattr__`, `_get_version`, `_resolve_commit`); `src/pubrun/__main__.py` (module-level `from pubrun import __version__`, `_add_run_filter_args`, `main` `--version` action, `_serialize_run_info`, `_run_bundle` `"pubrun_version"`); `src/pubrun/reconcile/engine.py` (`_LOCK_FILENAME`, `_read_json_dict_readonly`, `candidate_from_run_dir`, `reconcile_runs`); `src/pubrun/capture/environment.py` (sorted list format); `src/pubrun/capture/scheduler.py::get_scheduler_info`; `src/pubrun/capture/liveness.py` (`ps` calls on macOS); `src/pubrun/tui/widgets/diff.py::DiffView.populate_dropdowns`; `src/pubrun/tui/widgets/sidebar.py`; `src/pubrun/tui/widgets/details.py` (`set_interval(1.0, ...)`, `refresh_live_metrics`); `tests/test_status.py::TestScalableScanningAndSelectors`; `tests/test_tui_widgets.py` (sidebar search tests, `populate_dropdowns` test, two `refresh_live_metrics` tests); `tests/test_cli.py` (`--version` tests); `benchmarks/scaling_bench.py::_bench_run_scan_lookup`.
- Found: the plan said `_populate_artifact_sizes` runs "during `scan_runs()`"; it runs during `RunInfo` construction from two success paths (PR-006). The plan said subcommand imports of `pubrun.status` are eager; every handler already imports it lazily, and the eager import is in `_add_run_filter_args` (PR-001). "RunInfo's already-classified manifest state" does not exist (PR-004).
- Verified by probe (PR-001): with an import hook, `main(["pubrun", "--version"])` first imports `pubrun.status` from `_add_run_filter_args` at `from pubrun.status import VALID_STATUSES`, called for `inspect_parser`. `python3 -X importtime -m pubrun --version` showed `pubrun.status` 75,356 us cumulative, `pubrun.tracker` 26,220 us inside it, and `importlib.metadata` 8,463 us.
- Verified by probe (PR-002): a throwaway script built 500 local run directories (80 environment variables, 50 packages, events and split logs) and timed `scan_runs(..., keep_manifest=False)` as the median of 7: baseline 99.7 ms, 78.8 ms with `_populate_artifact_sizes` disabled (21.0%), 92.5 ms with `_extract_legacy_slurm_env` disabled (7.2%). A micro-optimized list loop with identical results on six cases (unsorted, unhashable name, non-dict entry, dict format, `None`, empty) took 10.52 us per manifest against 8.68 us for the current function.
- The author's absolute timings (300.12 ms, 197.09 ms, 127.19 ms) were not re-measured on the author's machine.

### Step R2

- Checked: E/V bijection (E-01 to E-06, V-01 to V-06), dependencies (E-03 and E-04 on E-01; E-05 on all others), Scope-Paths against every file each E-item edits, and whether each V-item demand can be produced.
- Reachability: V-01 timing observation is produced by `scan_runs` -> `RunInfo._classify` -> `RunInfo._load_from_manifest`; V-03 import observation by `__main__.main` -> `_add_run_filter_args`; V-05 depends on sibling plans reaching `executed/` (the `- Item-Dependencies:` gate). All other demands are test output or diffs.
- Found: V-01's 35% bar relied on the removed Slurm change and on an absolute baseline from another machine (PR-003). V-02 and V-04 demanded verification without a mechanism (PR-004, PR-007). E-02 named a test file outside Scope-Paths (PR-007).
- `aw ipd lint --phase review-finalize --agent` after revision: outcome clean, 0 errors, 0 warnings, 2 info (`IPD-Z603`, the size advisory the gate's exception addresses).

### Step R3

- Checked: symlink and regular-file guards in `_load_reconciliation_sidecar` and `_read_json_dict_readonly`; trust of the manifest dict passed by E-02; thread worker data flow in E-06.
- Found: E-01 as written told the executor to remove pre-checks before opening "sidecar files"; the sidecar guards are `is_symlink()` and `is_file()` checks that enforce the no-symlink rule (PR-005). Fixed by an explicit do-not-change list. E-02 passes only a dict returned by the symlink-refusing reader. No secrets, network calls, or new trust boundaries.

### Step R4

- Checked: rubric A (classification correctness, lazy-value timing), C (reuse of `_LOCK_FILENAME` precedent; no new dependency), D (invariants mapped to tests: sizes unchanged on access, `None` for ineligible runs, CLI output identical, candidate parity, last search value wins, stale selection not overwritten), E (exact commands and evidence), F (KISS: dropped low-value Slurm and try-and-open changes), right-sizing per E-item.
- Found: PR-004, PR-005, PR-006, PR-007, PR-008, PR-010. Spec and documentation sync: re-checked `docs/` for `runs-search`, `scan_runs`, and startup timing; only the debounce is user-visible and no document describes it. The N/A reason was made truthful.

### Step R5

- Checked: QA/QC (named tests, counters), testing and regression (existing TUI tests change only waits), UI/UX (search shows the final value; live view never shows a stale run), architect (status labels in a dependency-free module), software engineer (no `NameError` from removing the module-level `__version__`), power user (CLI output identical, faster `status`), novice (help text unchanged), stakeholder (orchestrator `67pun-mut28` V-05 citation preserved).

### Step R6

- Checked: whether the plan should become a Set of its own. Each E-item now has one concern and one subsystem; orchestrator `67pun-mut28` assigns PERF-04, PERF-06, PERF-08, and the whole-Set check to this child as one row, and its completion criteria cite this plan's V-05. No split recommended (D-2). E-05 was split into E-06 and E-05 (PR-010).

### Step R7

- Checked: siblings `23gew-hof80` and `10gah-mar92` (disjoint Scope-Paths; both `reviewed`, `go-pending-approval`; `10gah-mar92` adds the `bundle_redact_and_verify` scenario that V-05 expects), orchestrator `67pun-mut28` (row and completion criteria), and pending plans outside the Set that name the same symbols: `54ves-jes61` (E-04 posts a message from `refresh_live_metrics`; `BUG-53` defers thread workers with Medium-High risk), `66jeq-rop67` (rich `Text` labels in `populate_dropdowns`), `48cuf-zix64` (Escape handling in the sidebar), `75coc-tow30` (new `candidate_from_run_dir` tests), `38poh-hub60`.
- Found: PR-009. E-06 keeps the finished branch on the UI thread so `54ves-jes61` E-04 composes with it; E-04's changes leave option labels and selection rules alone, so `66jeq-rop67` composes; the optional keyword keeps `75coc-tow30` calls valid.

### Step S5

- Checked: pre-existing open questions (none), questions raised by findings, and instruction conflicts. Every question was resolved from repository evidence or a probe and recorded below; all decisions are reversible, so no blocking question was added. No finding is left `OPEN` or `DEFERRED`.

### Step S6

- Checked: the review added E-06 and V-06 and changed Scope-Paths, which triggers a re-review pass. The second pass re-read every E-item, V-item, the gate, Deferred, and Scope check against the revised text, swept for stale wording (`fast rejection`, `.exists()` pre-checks, `already-classified`, `35%`, `300.12 ms` as a bar, `dispatch handlers`), and found none outside the preserved Findings table. Re-lint clean.

AW-REVIEW: DONE

### Findings

| ID | Severity | Scope | Area | Evidence | Finding | Remediation Risk | Decision | Resolution |
|---|---|---|---|---|---|---|---|---|
| PR-001 | HIGH | IN-SCOPE | R1 / R2 executability | `src/pubrun/__main__.py::_add_run_filter_args` "from pubrun.status import VALID_STATUSES"; import-hook trace; module-level `from pubrun import __version__`; `_run_bundle` `"pubrun_version": __version__` | E-03 told the executor to move `pubrun.status` imports into dispatch handlers, where they already are; the real startup import is parser construction. Removing the module-level `__version__` without updating `_run_bundle` would raise `NameError` in bundle export. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | E-03 adds `src/pubrun/_status_labels.py`, a custom `--version` action, a local import in `_run_bundle`, baseline capture, and identity tests. |
| PR-002 | HIGH | IN-SCOPE | R2 HOW question | `src/pubrun/capture/environment.py` sorted list; `src/pubrun/capture/scheduler.py::get_scheduler_info`; probe 8.68 vs 10.52 us; share 7.2% | "Fast rejection" of non-Slurm manifests has no mechanism for the list format the writer produces, and the 18% share was profiler overhead. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Change removed from E-01; Deferred with Carrier-Declined and the probe numbers; Findings row annotated. |
| PR-003 | HIGH | IN-SCOPE | R2 evidence feasibility | Original V-01 "at least 35% wall-time reduction from the 300.12 ms baseline" (paraphrased); V-03 197.09 ms baseline | Bars depended on the removed Slurm gain and on absolute timings from another machine, so they were unattainable or unverifiable. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | V-01 and V-03 demand same-machine before and after runs; V-01 demands 0 artifact-file `stat` calls. |
| PR-004 | HIGH | IN-SCOPE | R4 A correctness | `RunInfo.__init__` has no manifest-presence attribute; `manifest` is `None` with `keep_manifest=False`; `outcome` is unset on the lock plus manifest path | E-04 relied on a manifest flag that does not exist, and V-04 demanded "zero extra `.is_file()` calls" without a counting mechanism. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | E-01 adds `RunInfo.has_manifest` from the existing probe (`is_file()`); E-04 uses it; tests count `Path.is_file` calls. |
| PR-005 | MEDIUM | IN-SCOPE | R3 security / R4 A | `src/pubrun/status.py::_load_reconciliation_sidecar` "sidecar_path.is_symlink() or not sidecar_path.is_file()"; `RunInfo._classify` branches | E-01 asked to remove pre-checks before opening manifest and "sidecar files"; that invites removing the no-symlink guard and restructuring status classification to save at most one `stat` call. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | E-01 step 5 forbids those changes; Deferred with Carrier-Declined. |
| PR-006 | MEDIUM | IN-SCOPE | R4 D invariants | `RunInfo._populate_artifact_sizes` called only from success paths of `_load_from_manifest` and `_load_from_lock`; `_make_degraded` uses `cls(None)` | A plain lazy property would `stat` and show values for runs that report `None` today. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | E-01 step 2 defines eligibility and setter behavior; tests (a) to (c). |
| PR-007 | MEDIUM | IN-SCOPE | R4 A / R2 scope | `candidate_from_run_dir` `has_manifest` probe; original E-02 "in `tests/test_status.py` (or ... `tests/test_reconcile_core.py`)" | `None` as default conflated "not supplied" with "read failed", `has_manifest` derivation was unstated, and the test file was ambiguous and outside Scope-Paths. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Probe kept; dict passed only on success; test with a call counter in `tests/test_reconcile_core.py`, added to Scope-Paths. |
| PR-008 | MEDIUM | IN-SCOPE | R4 E testing | `tests/test_tui_widgets.py::TestRunsSidebar.test_search_filters_by_script_and_run_id_case_insensitively` asserts after one `pilot.pause()`; two `refresh_live_metrics` tests assert right after a synchronous call | A debounce timer and a thread worker break these tests; the plan said only "deterministic for tests". | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | E-04 and E-06 let existing tests change only their waits; new tests cover last value wins, off-thread probe, and stale selection. |
| PR-009 | MEDIUM | IN-SCOPE | R7 cross-plan | `54ves-jes61` Deferred `BUG-53` (thread workers, Medium-High); `54ves-jes61` E-04 posts from `refresh_live_metrics` | The worker change was rated Low with no guards while a sibling plan defers the same class of change and edits the same function. | C:Medium; U:Low; S:Low; F:Medium; Overall:Medium | FIXED | E-06 adds a dedicated worker group, in-flight skip, stale-selection guard, and UI-thread apply that keeps today's branches; Deferred carrier `54ves-jes61` for the other calls. |
| PR-010 | MEDIUM | IN-SCOPE | R4 right-sizing / R6 | Original E-05 "Move periodic live-process polling ... and run whole-Set validation" | One item held a concurrency change and the whole-Set run. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Split into E-06 (worker) and E-05 (validation, still V-05 as `67pun-mut28` cites); size exception recorded. |
| PR-011 | MEDIUM | UNDER-SCOPE | G execution contract | Original gate "commit only listed `Scope-Paths` ... move this plan to `.aw/records/plans/executed/`" | Gate lacked the scope-fence justification rule, honesty rule, and conditional finalize ownership, and implied a hand move. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Five-point execution contract added. |
| PR-012 | LOW | IN-SCOPE | Writing (req. 2, 5, 12) | Original Goal one sentence; diagram edges did not match dependencies; Deferred sibling bullet without carrier | Compressed Goal, inaccurate diagram, and a missing carrier. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Goal list, dependency flowchart, per-sibling carriers. |

### Decisions

| ID | Question | Chosen | Alternatives considered | Basis | Reversible |
|---|---|---|---|---|---|
| D-1 | Review tier | `complex` | `standard` | Tier answers 1 and 3 are yes; four subsystems | yes |
| D-2 | Split this plan into its own Set? | No | Separate scan/reconcile, CLI, and TUI plans | `67pun-mut28` child table assigns all three findings and the whole-Set check to Order 03; each E-item is one subsystem | yes |
| D-3 | Where `VALID_STATUSES` lives for the CLI parser | New dependency-free `src/pubrun/_status_labels.py`, re-exported by `status.py` | Duplicate the tuple in `__main__.py`; lazy help string object | Import-hook trace; a duplicate tuple can drift; argparse has no lazy help | yes |
| D-4 | Keep the legacy Slurm scan change? | Remove and defer (Carrier-Declined) | Micro-optimized loop; rely on sorted order | Probe: optimized loop 21% slower; sorted order not guaranteed for older manifests; share 7.2% | yes |
| D-5 | Keep the `refresh_live_metrics` worker change despite `54ves-jes61` deferring `BUG-53`? | Keep, limited to this one call, with guards | Remove E-06 and leave it to `54ves-jes61` | `BUG-53` covers five calls including destructive archive and prune; one read-only probe with a stale guard is bounded | yes |
| D-6 | Manifest probe for `has_manifest` | `is_file()` replacing `exists()` in `_classify` | Keep `exists()`; add a second probe | Matches the diff widget's old filter at no extra `stat`; a directory named `manifest.json` stays `crashed` | yes |
| D-7 | How E-02 signals "already read" | Pass only a dict; keep the `has_manifest` probe | Private sentinel default | Same results in every non-racing case; keeps the authored signature | yes |
| D-8 | Performance bars | Same-machine before and after, plus a deterministic `stat` count | Authored absolute baselines and a 35% target | Authored baselines came from another machine; 21.0% re-measured share | yes |


## Round 2

### Step P

- Checked: the complete text of `.aw/records/plans/pending/20261128-a1128-perf-03-56pum-ciw49-reduce-cli-cold-start-run-scanning-reconciliation-and-tui-ov.ipd.md` against `.aw/system/workflows/technical-writing/technical-writing.md` requirements 1 through 12 after Round 1 and the demotion back to `to-review`. The plan was clean in `git status` at HEAD `1e6b4dc`, so no pre-review snapshot commit was needed. `aw ipd lint --phase author --agent` before Round 2 edits reported outcome `clean` (0 errors, 0 warnings, 2 `IPD-Z603` size advisories already addressed by `- Size assessment: exception`).

### Proofreading

#### Changes
| Location | Old text summary | New text summary | Reason |
|---|---|---|---|
| Goal & Project conventions | Unexpanded first-use acronyms (`CLI`, `TUI`, `IPD`, `JSON`, `UI`, `HPC`) and omitted `__commit__` parser-time lookup | Expanded first-use acronyms cleanly in prose; noted `pubrun.__commit__` lookup during parser construction and CI `mypy`/randomized pytest commands | PR-019, requirement 3 |
| Checklist header | No sibling-overlap merge guidance | Added concise sibling-overlap rule naming pending plans editing shared modules (`48cuf-zix64`, `66jeq-rop67`, `54ves-jes61`, `72bop-ruw96`, `38poh-hub60`, `69puy-fex94`, `75coc-tow30`) | PR-019 |
| E-01 & V-01 | `_populate_artifact_sizes` flag clearing and `_make_degraded` `OSError` isolation unstated | Required unconditional pending-flag clear + backing private fields + `self.run_dir is None` guard, inner `try/except OSError` around `_make_degraded`'s `is_file()`, and repeat-read / `OSError` test cases | PR-014 |
| E-02 & V-02 | `reconcile_runs` loop variable `manifest_data` could persist across iterations into a locked run | Required per-iteration `prefetched_manifest = None` reset before `if not has_any_lock:` and extended test to a mixed lockless-then-locked batch | PR-013 |
| E-03 | Custom `--version` `argparse.Action` omitted `nargs=0`, `default=argparse.SUPPRESS`, exact `help`, and stdout/exit contract | Specified `nargs=0`, `default=argparse.SUPPRESS`, `help="show program's version number and exit"`, single-newline stdout write, and `parser.exit()` | PR-015 |
| E-04 & V-04 | Pending debounce timer not cancelled on `load_runs()` or guarded on unmount / `48cuf-zix64` submit | Required `load_runs()` to cancel pending search timers, callback to guard `self.is_mounted`, optional `48cuf-zix64` flush on submit, and a timer-cancellation test | PR-016, PR-019 |
| E-06 & V-06 | `call_from_thread` shutdown errors and `self.is_mounted` / `self.run_info is None` not explicitly guarded; V-06 omitted `tests/test_tui_bugs.py` | Required `try/except` around `call_from_thread`, `finally:` in-flight flag cleanup, `self.is_mounted` + non-`None` guard on UI apply, and `tests/test_tui_bugs.py` in V-06 | PR-017 |
| E-05, Required tests, & V-05 | Whole-Set validation omitted `mypy` (3 platforms), `-p randomly`, `benchmarks/test_*.py`, and CI matrix caveat | Added `mypy`, `mypy --platform win32`, `mypy --platform darwin`, randomized pytest, benchmark/compatibility tests, and explicit CI-matrix outstanding note | PR-018 |

#### Issues
| ID | Location | Ambiguity | Information needed | Recommended answer | Recommendation strength |
|---|---|---|---|---|---|

### Step T

- Checked: front matter (`- Kind: child`, `- Set: a1128-perf`, `- Order: 3`, `- Item-Dependencies: executed:23gew-hof80, executed:10gah-mar92`), 10 Scope-Paths across four subsystems, 6 E-items / 6 V-items, and Round 1's tier determination.
- Re-confirmed tier: public CLI `--version`/`--help` contract and additive public API (`RunInfo.has_manifest`, `candidate_from_run_dir(..., manifest_data=...)`), four distinct subsystems including threaded TUI worker lifecycle, and whole-Set verification role.

AW-TIER: complex

### Step R1

- Checked against live files at HEAD `1e6b4dc`:
  - `src/pubrun/status.py` (`RunInfo.__init__` lines 450–505, `_populate_artifact_sizes` lines 520–546, `_make_degraded` lines 548–564, `_classify` lines 640–680, `_load_from_manifest` lines 870–891, `_load_from_lock` lines 892–975, all 4 `Run.LOCK_FILENAME` sites at lines 643, 1189, 1227, 3005, and all `event_count`/`console_log_size` readers across `src/pubrun/`).
  - `src/pubrun/reconcile/engine.py` (`candidate_from_run_dir` lines 273–354, `reconcile_runs` lines 367–640).
  - `src/pubrun/__main__.py` (line 18 `from pubrun import __version__`, lines 4187–4516 `_run_bundle` verify/export `"pubrun_version"` sites at lines 4288 and 4503, line 4669 `_run_bug_report`, line 4700 `_add_run_filter_args`, lines 4943–4954 `main()` `--version` and `__commit__`).
  - `src/pubrun/__init__.py` (`_get_version`, `_resolve_checkout_commit` lines 233–310).
  - `src/pubrun/tui/widgets/sidebar.py` (full, lines 1–111), `src/pubrun/tui/widgets/details.py` (`RunDetailsView` lines 206–310), `src/pubrun/tui/widgets/diff.py`.
  - All 12 test files named in `Required tests / validation` (confirmed present via `ls`), plus `tests/test_tui_widgets.py` (lines 323–368, 1356–1520, 1961–2081), `tests/test_cli.py`, `tests/test_status.py`, `pyproject.toml`, and `.github/workflows/ci.yml`.
- Verified live via narrow foreground probes:
  - `python3 -X importtime -m pubrun --help` and `--version` confirm `pubrun.status`, `pubrun.tracker`, and `importlib.metadata` are currently imported eagerly as described.
  - `python3 -m pubrun --help` prints `--version             show program's version number and exit`, and `python3 -m pubrun --version` prints 3 lines ending in a single `\n` on stdout with exit code 0.
  - `mypy` 2.3.1 is installed in this environment, and `pyproject.toml` checks `files = ["src/pubrun"]` and builds wheels with `packages = ["src/pubrun"]`.
- Found: `PR-013`, `PR-014`, `PR-015`, `PR-016`, `PR-017`, `PR-018`.

### Step R2

- Checked: E/V bijection (`E-01`..`E-06` <-> `V-01`..`V-06`), dependency graph (acyclic; E-03 and E-04 depend on E-01; E-05 depends on all others), Scope-Paths completeness (all 10 declared paths match edits), and reachability of every V-item observation.
- Found: `PR-015` (custom `--version` `argparse.Action` omitted invariants required to pass V-03's `diff`), `PR-018` (`E-05`/`V-05` omitted CI's 3-platform `mypy` checks, `-p randomly`, `benchmarks/test_*.py`, and the CI-matrix outstanding caveat).
- Post-revision `aw ipd lint --phase review-finalize --agent`: verified clean (0 errors, 0 warnings).

### Step R3

- Checked: read-only / no-symlink invariants in `reconcile/engine.py` and `status.py`, cross-run data isolation in `reconcile_runs`, and thread/shutdown safety in `details.py`.
- Found: `PR-013` (a Python loop-variable leak in `reconcile_runs` could pass an unfinalized lockless run's `manifest_data` into a following locked run, corrupting reconciliation decisions). Fixed by per-iteration reset and a mixed-batch regression test. No new trust boundaries, secrets, or network paths.

### Step R4

- Checked: rubric A (correctness, fault tolerance, concurrency/lifecycle), C (reuses existing precedents; zero new dependencies), D (invariants pinned by behavioral tests), E (exact commands and evidence parity with CI and siblings `23gew-hof80`/`10gah-mar92`), F (KISS).
- Found: `PR-013` (loop leakage), `PR-014` (`_make_degraded` `OSError` isolation and `_populate_artifact_sizes` unconditional flag clear + backing fields), `PR-016` (`load_runs` cancelling pending search timer + unmount guard), `PR-017` (`call_from_thread` shutdown catch, `finally:` cleanup, `is_mounted` + non-`None` guard), `PR-018` (`mypy` + randomized pytest + benchmark tests).

### Step R5

- Checked through QA/QC, Software Engineer, Architect, Concurrency/Reliability, UI/UX, and Release/CI perspectives:
  - Concurrency/Reliability surfaced `PR-016` (pending debounce timer racing `load_runs` or widget unmount) and `PR-017` (worker thread racing app shutdown or `show_onboarding()`).
  - Software Engineer surfaced `PR-013` (Python loop-variable persistence across `reconcile_runs` iterations), `PR-014` (`_make_degraded` `OSError` propagation and `_populate_artifact_sizes` backing-field assignment), and `PR-015` (`argparse._VersionAction` parity).
  - Release/CI surfaced `PR-018` (missing 3-platform `mypy` and `-p randomly` in whole-Set validation).

### Step R6

- Checked: whether Round 2 findings warrant splitting `56pum-ciw49`. No split needed (recommendation strength: very strong): every fix tightens an existing E-item without expanding Scope-Paths or adding new E-items, and orchestrator `67pun-mut28` explicitly binds PERF-04, PERF-06, PERF-08, and whole-Set V-05 to this single child.

### Step R7

- Checked:
  - Set `a1128-perf` siblings `23gew-hof80` (Order 01, `reviewed`, `go-pending-approval`) and `10gah-mar92` (Order 02, `reviewed`, `go-pending-approval`): verified disjoint Scope-Paths, verified `10gah-mar92` E-04 adds `bundle_redact_and_verify` to `benchmarks/scaling_bench.py` matching `56pum-ciw49` V-05, and aligned `56pum-ciw49` V-05 with `23gew-hof80`/`10gah-mar92`'s `mypy` and `-p randomly` checks.
  - Orchestrator `67pun-mut28`: its Order 03 row still contains stale prose mentioning "optimizes legacy Slurm env scanning in `status.py`" from before Round 1 dropped that optimization (out of scope for this review of `56pum-ciw49`; note for `67pun-mut28`'s own review, not edited here).
  - Cross-Set pending plans overlapping `56pum-ciw49` Scope-Paths: `48cuf-zix64` E-01 (`sidebar.py` `Escape`/`Enter` and zero-match search text), `66jeq-rop67` E-02 (`diff.py::populate_dropdowns` and `sidebar.py::_render_tree` markup coercion), `54ves-jes61` E-04 (`details.py::refresh_live_metrics` completion message + `tests/test_tui_bugs.py` regression test), `72bop-ruw96` (`__main__.py`, `diff.py`, `details.py`), `38poh-hub60` and `69puy-fex94` (`reconcile/engine.py`), and `75coc-tow30` (`candidate_from_run_dir` tests).
- Found: `PR-019` (added a concise sibling-overlap merge rule to `56pum-ciw49` and noted `48cuf-zix64` `Input.Submitted` flush and `54ves-jes61` `tests/test_tui_bugs.py` test coverage in V-06).

### Step S5

- Checked: all 7 Round 2 findings (`PR-013`..`PR-019`) were resolved from repository evidence with Low Remediation Risk. No blocking or human-judgment questions exist under `askme`'s three-way sort; `questions[]` in the lane outcome JSON is empty.

### Step S6

- Checked: re-read all revised sections of `56pum-ciw49` end to end (Goal, sibling-overlap rule, E-01 through E-06, Project conventions, Required tests, V-01 through V-06) to confirm complete parity between E-items and V-items, zero stale wording, and full compliance with `.aw/system/workflows/technical-writing/technical-writing.md`. Verified `aw ipd lint --phase review-finalize --agent` and `aw check reviews --agent` pass with zero errors and zero warnings.

AW-REVIEW: DONE

### Findings

| ID | Severity | Scope | Area | Evidence | Finding | Remediation Risk | Decision | Resolution |
|---|---|---|---|---|---|---|---|---|
| PR-013 | HIGH | IN-SCOPE | R4 A / R3 correctness | `src/pubrun/reconcile/engine.py:442-456` (`manifest_data` assigned only inside `if not has_any_lock:` in `for run_dir in deduped_dirs:`) | Python loop variables persist across iterations; passing `manifest_data` to `candidate_from_run_dir` without resetting it per iteration leaks an unfinalized lockless run's manifest dict into a following locked run. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | E-02 requires per-iteration `prefetched_manifest = None` reset before `if not has_any_lock:` and extends the `tests/test_reconcile_core.py` test (and V-02) to a mixed lockless-then-locked batch. |
| PR-014 | MEDIUM | IN-SCOPE | R4 A correctness | `src/pubrun/status.py:520-564` (`_populate_artifact_sizes` assigns `self.event_count`/`self.console_log_size`; `_make_degraded` wraps auxiliary `run_id` in inner `try/except`) | An unguarded `is_file()` raising `OSError` in `_make_degraded` would return `None` and drop the run from `scan_runs`; and `_populate_artifact_sizes` must clear the pending flag unconditionally at entry and assign backing private fields so runs with no artifact files never re-stat on repeat reads. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | E-01 and V-01 require unconditional flag clear + backing fields + `run_dir is None` guard, inner `try/except OSError` in `_make_degraded`, and repeat-read / `OSError` test cases. |
| PR-015 | MEDIUM | IN-SCOPE | R4 A / R2 executability | `src/pubrun/__main__.py:4943-4954`; live `python3 -m pubrun --help` (`--version show program's version number and exit`) and `--version` (3 lines, single `\n`) | E-03 specified a custom `--version` `argparse.Action` without naming `nargs=0`, `default=argparse.SUPPRESS`, the exact help string, or `sys.stdout` + `parser.exit()`, risking a broken V-03 `--help`/`--version` diff or leaked `Namespace.version`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | E-03 step 4 states all four `argparse._VersionAction` invariants and Python 3.8+ / `mypy` `__call__` typing. |
| PR-016 | MEDIUM | IN-SCOPE | R4 A concurrency/lifecycle | `src/pubrun/tui/widgets/sidebar.py:53-72, 109-111`; `tests/test_tui_widgets.py:2074-2079` | E-04 cancelled pending search timers only in `on_input_changed`, leaving a stale timer able to fire after `load_runs()` (overwriting a fresh scan or `"Scan failed"` leaf) or during widget teardown. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | E-04 cancels pending timers in `load_runs()`, clears the handle and guards `self.is_mounted` in the timer callback, and tests cancellation in E-04/V-04. |
| PR-017 | MEDIUM | IN-SCOPE | R4 A concurrency/teardown | `src/pubrun/tui/widgets/details.py:246-308` (`show_onboarding` sets `run_info = None`; `refresh_live_metrics` updates panes) | App shutdown or widget unmount while the worker thread runs `RunInfo(...)` can cause `self.app.call_from_thread(...)` to raise `RuntimeError`/`NoActiveAppError`, leaking the in-flight marker or raising an unhandled worker error; UI apply also needs `self.is_mounted` and `self.run_info is not None` guards, and V-06 omitted `tests/test_tui_bugs.py`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | E-06 wraps `call_from_thread` in `try/except Exception`, clears the in-flight marker in `finally:`, guards `self.is_mounted` and `self.run_info is not None`, and V-06 adds `tests/test_tui_bugs.py`. |
| PR-018 | MEDIUM | UNDER-SCOPE | R2 / R4 E validation | `.github/workflows/ci.yml:45, 61, 257-262`; siblings `23gew-hof80` V-05 and `10gah-mar92` V-02/V-05 | `56pum-ciw49` changes types across 7 source modules (including new `src/pubrun/_status_labels.py`, properties, `argparse.Action`, and TUI worker/timer) and owns whole-Set validation (`E-05`/`V-05`), yet omitted 3-platform `mypy`, `-p randomly`, `benchmarks/test_*.py`, and the CI-matrix outstanding note. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Added `mypy`, `mypy --platform win32`, `mypy --platform darwin`, `-p randomly`, `benchmarks/test_*.py tests/test_compatibility.py`, and CI-matrix caveat to `Required tests`, E-05, and V-05. |
| PR-019 | LOW | IN-SCOPE | R7 cross-plan / Writing req. 3 | Sibling plans `48cuf-zix64` (`sidebar.py`), `66jeq-rop67` (`diff.py`/`sidebar.py`), `54ves-jes61` (`details.py`), `72bop-ruw96`, `38poh-hub60`, `69puy-fex94`; `56pum-ciw49` Goal and conventions | Plan lacked a sibling-overlap merge rule (including `48cuf-zix64`'s `Input.Submitted` flush interaction on `#runs-search`) and left first-use acronyms (`CLI`, `TUI`, `IPD`, `JSON`, `UI`, `HPC`) unexpanded. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Added sibling-overlap merge rule to checklist header, noted `48cuf-zix64` flush in E-04 and `54ves-jes61` wait in E-06, and expanded first-use acronyms cleanly. |

### Decisions

| ID | Question | Chosen | Alternatives considered | Basis | Reversible |
|---|---|---|---|---|---|
| D-9 | Add 3-platform `mypy` and `-p randomly` to `E-05`/`V-05`? | Yes (recommendation strength: very strong) | Keep only plain `pytest` | Matches `.github/workflows/ci.yml` and siblings `23gew-hof80`/`10gah-mar92`, and catches typing regressions in new `_status_labels.py`, `RunInfo` properties, `argparse.Action`, and TUI widgets | yes |
| D-10 | Require per-iteration reset and mixed-batch test in `E-02`? | Yes (recommendation strength: very strong) | Rely on executor noticing Python loop-variable scoping | Prevents silent cross-run manifest corruption in `reconcile_runs` at near-zero cost | yes |
| D-11 | Keep `56pum-ciw49` unsplit in Round 2? | Yes (recommendation strength: very strong) | Split TUI worker or CLI cold-start into a fourth child | Every Round 2 revision tightens existing E-items with no new Scope-Paths or E-items; `67pun-mut28` binds V-05 to `56pum-ciw49` | yes |
