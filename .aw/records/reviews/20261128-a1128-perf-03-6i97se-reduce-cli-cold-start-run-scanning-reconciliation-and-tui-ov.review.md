# Review findings: ipd 6i97se

- Subject-Id: 6i97se
- Subject-Type: ipd
- Reviewed-At: 2026-11-29
- Reviewer: Claude Opus 5.5
- Verdict: APPROVE WITH REVISIONS APPLIED

## Round 1

### Step P

- Checked: the complete text of `.aw/records/plans/pending/20261128-a1128-perf-03-6i97se-reduce-cli-cold-start-run-scanning-reconciliation-and-tui-ov.ipd.md` against `.aw/system/workflows/technical-writing/technical-writing.md` requirements 1 through 12. The plan was tracked and unchanged at HEAD `6c70f78`, so no pre-review snapshot commit was needed. `aw ipd lint --phase author --agent` before the review: outcome clean, 0 findings.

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
| E-05 / E-06 | E-05 held the details worker change and whole-Set validation | E-06 holds the worker change with guards; E-05 keeps whole-Set validation (orchestrator `9ptewu` cites V-05) | PR-009, PR-010 |
| Findings table | PERF-04 and PERF-06 author measurements | Author text kept; review re-measurement and import trace appended | PR-002, PR-001 |
| Deferred | Two bullets, one without a carrier | Carriers for siblings and PERF-11; two Carrier-Declined items; `yr2aww` carrier for the rest of `BUG-53` | PR-002, PR-005, PR-009 |
| V-01 to V-06 | Absolute bars against authoring baselines; "test output verifying" without a mechanism | Same-machine before and after measurements, named test groups, counting mechanisms, code paths for runtime observations | PR-003, PR-004, PR-007 |
| Approval and execution gate | `standard`; one sentence with "move this plan to executed/" | `exception` with cohesion rationale; five-point execution contract | PR-010, PR-011 |

#### Issues
| ID | Location | Ambiguity | Information needed | Recommended answer | Recommendation strength |
|---|---|---|---|---|---|

### Step T

- Checked: front matter (`- Kind: child`, `- Set: a1128-perf`, `- Order: 3`, `- Item-Dependencies: executed:8uh9hj, executed:d30p1u`), the original eight Scope-Paths, five E-items in three task groups, and the `6i97se` row in orchestrator `9ptewu`.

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

- Checked: QA/QC (named tests, counters), testing and regression (existing TUI tests change only waits), UI/UX (search shows the final value; live view never shows a stale run), architect (status labels in a dependency-free module), software engineer (no `NameError` from removing the module-level `__version__`), power user (CLI output identical, faster `status`), novice (help text unchanged), stakeholder (orchestrator `9ptewu` V-05 citation preserved).

### Step R6

- Checked: whether the plan should become a Set of its own. Each E-item now has one concern and one subsystem; orchestrator `9ptewu` assigns PERF-04, PERF-06, PERF-08, and the whole-Set check to this child as one row, and its completion criteria cite this plan's V-05. No split recommended (D-2). E-05 was split into E-06 and E-05 (PR-010).

### Step R7

- Checked: siblings `8uh9hj` and `d30p1u` (disjoint Scope-Paths; both `reviewed`, `go-pending-approval`; `d30p1u` adds the `bundle_redact_and_verify` scenario that V-05 expects), orchestrator `9ptewu` (row and completion criteria), and pending plans outside the Set that name the same symbols: `yr2aww` (E-04 posts a message from `refresh_live_metrics`; `BUG-53` defers thread workers with Medium-High risk), `9y3v5i` (rich `Text` labels in `populate_dropdowns`), `ycln5u` (Escape handling in the sidebar), `8h0pq4` (new `candidate_from_run_dir` tests), `hm25wu`.
- Found: PR-009. E-06 keeps the finished branch on the UI thread so `yr2aww` E-04 composes with it; E-04's changes leave option labels and selection rules alone, so `9y3v5i` composes; the optional keyword keeps `8h0pq4` calls valid.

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
| PR-009 | MEDIUM | IN-SCOPE | R7 cross-plan | `yr2aww` Deferred `BUG-53` (thread workers, Medium-High); `yr2aww` E-04 posts from `refresh_live_metrics` | The worker change was rated Low with no guards while a sibling plan defers the same class of change and edits the same function. | C:Medium; U:Low; S:Low; F:Medium; Overall:Medium | FIXED | E-06 adds a dedicated worker group, in-flight skip, stale-selection guard, and UI-thread apply that keeps today's branches; Deferred carrier `yr2aww` for the other calls. |
| PR-010 | MEDIUM | IN-SCOPE | R4 right-sizing / R6 | Original E-05 "Move periodic live-process polling ... and run whole-Set validation" | One item held a concurrency change and the whole-Set run. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Split into E-06 (worker) and E-05 (validation, still V-05 as `9ptewu` cites); size exception recorded. |
| PR-011 | MEDIUM | UNDER-SCOPE | G execution contract | Original gate "commit only listed `Scope-Paths` ... move this plan to `.aw/records/plans/executed/`" | Gate lacked the scope-fence justification rule, honesty rule, and conditional finalize ownership, and implied a hand move. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Five-point execution contract added. |
| PR-012 | LOW | IN-SCOPE | Writing (req. 2, 5, 12) | Original Goal one sentence; diagram edges did not match dependencies; Deferred sibling bullet without carrier | Compressed Goal, inaccurate diagram, and a missing carrier. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Goal list, dependency flowchart, per-sibling carriers. |

### Decisions

| ID | Question | Chosen | Alternatives considered | Basis | Reversible |
|---|---|---|---|---|---|
| D-1 | Review tier | `complex` | `standard` | Tier answers 1 and 3 are yes; four subsystems | yes |
| D-2 | Split this plan into its own Set? | No | Separate scan/reconcile, CLI, and TUI plans | `9ptewu` child table assigns all three findings and the whole-Set check to Order 03; each E-item is one subsystem | yes |
| D-3 | Where `VALID_STATUSES` lives for the CLI parser | New dependency-free `src/pubrun/_status_labels.py`, re-exported by `status.py` | Duplicate the tuple in `__main__.py`; lazy help string object | Import-hook trace; a duplicate tuple can drift; argparse has no lazy help | yes |
| D-4 | Keep the legacy Slurm scan change? | Remove and defer (Carrier-Declined) | Micro-optimized loop; rely on sorted order | Probe: optimized loop 21% slower; sorted order not guaranteed for older manifests; share 7.2% | yes |
| D-5 | Keep the `refresh_live_metrics` worker change despite `yr2aww` deferring `BUG-53`? | Keep, limited to this one call, with guards | Remove E-06 and leave it to `yr2aww` | `BUG-53` covers five calls including destructive archive and prune; one read-only probe with a stale guard is bounded | yes |
| D-6 | Manifest probe for `has_manifest` | `is_file()` replacing `exists()` in `_classify` | Keep `exists()`; add a second probe | Matches the diff widget's old filter at no extra `stat`; a directory named `manifest.json` stays `crashed` | yes |
| D-7 | How E-02 signals "already read" | Pass only a dict; keep the `has_manifest` probe | Private sentinel default | Same results in every non-racing case; keeps the authored signature | yes |
| D-8 | Performance bars | Same-machine before and after, plus a deterministic `stat` count | Authored absolute baselines and a 35% target | Authored baselines came from another machine; 21.0% re-measured share | yes |
