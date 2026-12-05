---
subject: 87toy-yow49
subject_type: ipd
---
<!-- aw-managed: review metadata lives in .aw/records/meta/87toy-yow49.jsonl; use aw show 87toy-yow49; agents read .aw/AGENT_QUICKSTART.md -->
# Review findings: ipd 87toy-yow49

## Round 1

### Step P

- Checked: the complete text of `.aw/records/plans/pending/20261128-a1128-edge-04-87toy-yow49-harden-out-of-band-reconciliation-and-run-root-registry-edge.ipd.md` against `.aw/system/workflows/technical-writing/technical-writing.md` requirements 1 through 12. The plan's one diagram described the engine change that sibling plan `38poh-hub60` owns, each E-item bundled two to four concerns, one shared test item covered every fix, several proposed mechanisms were left as alternatives ("or raise `ValueError`", `"surrogateescape"` / `"replace"`), and documentation sync said "N/A".

### Proofreading

#### Changes
| Location | Old text summary | New text summary | Reason |
|---|---|---|---|
| `## Goal` | One sentence listing fixes; engine finalized-manifest diagram | Four numbered outcomes, a sibling-ownership paragraph, and a `register_root` decision diagram whose labels match E-03 | Requirements 2, 5, 12 (`PR-013`) |
| Checklist preamble | Non-template right-sizing sentence | Template right-sizing sentence (`IPD-Z603` guidance wording) | `PR-013` |
| `E-01`..`E-05` | Four bundled fix items and one shared test item | Three fix items (one module each, each naming its own test file and cases), one documentation item, one validation item | Requirements 2, 6; R6 followability (`PR-009`) |
| `## Findings` | Severities and mechanisms from the assessment | Corrected severities, ownership by `38poh-hub60` named, claims marked "reproduced in review" where a probe confirmed them | Requirement 11 (`PR-001`, `PR-002`, `PR-003`, `PR-006`, `PR-007`) |
| `## Deferred` | One deferral without a carrier line | Nine deferrals, each with `Carrier:` or `Carrier-Declined:` | `check.ipd-uncarried-obligation` (`PR-008`) |
| `## Approval and execution gate` | One paragraph | Five-clause execution contract | `s7-finalize.md` gate rule (`PR-012`) |

#### Issues
| ID | Location | Ambiguity | Information needed | Recommended answer | Recommendation strength |
|---|---|---|---|---|---|

### Step T

- Checked: front matter (`- Kind: child`, `- Set: a1128-edge`, `- Order: 4`, `- Item-Dependencies: none`), 8 `- Scope-Paths:` and 5 E-items in 3 task groups before review, orchestrator `16mer-gug58`.

1. Yes: it changes which `reconciliation.json` sidecars `load_reconciliation` accepts, the stored form of sidecar `evidence`, and the `register_root` Python API behavior for manual, blank, and non-UTF-8 paths.
2. No: it touches no commit, merge, worktree, or sandbox code.
3. Yes: before review it spanned four reconcile modules (`engine.py`, `sidecar.py`, `slurm.py`, `local.py`) and `roots.py`.
4. Yes: `- Scope-Paths:` was present; it listed `engine.py` and `local.py`, whose fixes are owned elsewhere or declined, and no documentation.
5. Yes: a sidecar is immutable and write-once, so a wrong classification cannot be undone by re-running; and a stricter `load_reconciliation` changes which existing sidecars the engine treats as malformed.

AW-TIER: complex

### Step R1

- Checked: every symbol, path, and behavior the plan cites, by reading the code and by probe scripts in the gitignored `.aw/state/probe-87toy-yow49/` directory (removed afterwards; no tracked file changed). One in-process probe imported `pubrun`, which auto-registered the probe directory in the user registry; that marker (`~/.local/state/pubrun/roots/359ceb97fc3fb015.json`, pointing at the probe directory) was confirmed and deleted.
  - `EC-23`: duplicated by `38poh-hub60` E-01 (`BUG-25`); see R7.
  - `EC-24`: `subprocess.run(["printf", "a\\377b"], capture_output=True, text=True)` raised `UnicodeDecodeError`, which is a `ValueError` and not an `OSError`; `_run_slurm_cmd` callers catch only `subprocess.TimeoutExpired` and `OSError`. The engine's `except Exception` around `adapter.reconcile_batch` catches it, so the batch is left unresolved with a warning; nothing crashes and no sidecar is written. Severity lowered from High to Medium. With `encoding="utf-8", errors="replace"` the output decoded to `'a\ufffdb'`.
  - `EC-25` `DerivedExitCode`: executed plan `85jud-but89` specifies the derived-exit fallback only when the authoritative `ExitCode` is missing or has no signal under step OOM; `tests/test_reconcile_slurm.py` asserts `_map_slurm_state("COMPLETED", exit_code=0, step_oom=True)` returns `completed` and the `c_clean` case (`50002` `COMPLETED 0:0` with step `50002.0` `OUT_OF_MEMORY`) "must stay completed". The proposed change reverses an approved contract.
  - `EC-25` requeue: the `sacct` command built in `reconcile_batch` passes `--noheader --parsable2 --delimiter=| --jobs ... --format=...` and no `--duplicates`; the Slurm `sacct` documentation states that without `--duplicates` only the most recent record of a requeued job is shown. The stale-row claim is not reproducible.
  - `EC-25` `.extern` fallthrough: duplicated by `38poh-hub60` E-02 (`BUG-28`).
  - `EC-26`: `json.dumps({"p": Path("x")}, indent=2, sort_keys=True, allow_nan=False)` raised `TypeError: Object of type PosixPath is not JSON serializable`, and `{1: "a", "b": 2}` raised `TypeError: '<' not supported between instances of 'str' and 'int'`. `writer._sanitize_json_value` returns non-float objects untouched by design (its docstring says callers keep their own type policy). Built-in adapters build evidence from `str`, `int`, `float`, `bool`, and `None`; only an entry-point adapter can pass other types. Severity lowered from Medium to Low. The engine `TypeError` catch is duplicated by `38poh-hub60` E-01 (`BUG-26`).
  - `EC-27`: `load_reconciliation` checks only `record_type`, `status`, `final`, and `reconciled_at_utc`. `schemas/reconciliation.schema.json` requires `confidence` in `high`/`medium`/`low` and `detail` as a string of at most 500 characters. `adapter`/`reason` checks are duplicated by `38poh-hub60` E-03 (`BUG-30`). `pubrun status` uses its own `_load_reconciliation_sidecar` in `src/pubrun/status.py`, which already checks `adapter` and `reason`.
  - `EC-28`: `Run` writes `"started_at_utc": self.started_at_utc` into the lock, `_write_exec_lock_file` writes `"started_at_utc": run_rec.started_at_utc`, and `engine` falls back to `manifest.json` `timing.started_at_utc`. With no start time, `same_process = True` gives a non-terminal `still_running`, so no sidecar is written.
  - `EC-29`: `register_root` passes `root_path` to `_canonical_path` without `_expand_path_str`, while `remove_root` expands. The CLI `roots add` already rejects blank input ("No path provided") and expands `~`/`$VAR` before calling `register_root`; auto callers pass `self.output_base_dir` (tracker) and `base_dir` (`run_exec`), which the configuration loader already expanded. Severity lowered from Medium to Low. A probe with a directory name containing byte `0xff`: `pubrun roots add` exited `1` with "surrogates not allowed"; `pubrun roots remove` exited `1` with a `UnicodeEncodeError` traceback from `_marker_filename`. A second probe with surrogate-safe hashing registered the root, after which `pubrun roots` exited `1` with a `UnicodeEncodeError` traceback from `print(render_roots_table(entries))`, while `pubrun roots --json` succeeded. The proposed `_marker_filename` fix therefore moves the crash from `add` to every later `list`.

### Step R2

- Checked: E/V bijection after revision (`E-01`..`E-05` with `V-01`..`V-05`, `Highest E allocated: 05`); every E-item has `Depends on` and `Execution state`; every V-item names each case and demands pasted diffs and test output with test names. `pytest --collect-only` on the seven E-05 suites collected 303 tests. `aw ipd lint --phase review-finalize` before revision reported 1 error, `check.ipd-uncarried-obligation`, for the `EC-50` deferral.

### Step R3

- Checked: security and privacy effects. E-01 makes the sidecar loader stricter, so an edited sidecar with an invalid `confidence` or an over-long `detail` is reported as malformed and never overwritten, matching the existing rule for malformed sidecars. E-01 item 3 stores `str(value)` for third-party evidence; built-in adapters already omit `boot_id` and UID-bearing paths, and `str()` of an object does not reveal more than the adapter chose to pass. E-02's replacement characters affect only text that is already sanitized by `_sanitize_slurm_text` before it is stored. No new egress.

### Step R4

- Checked: Python 3.8 compatibility (`subprocess.run(encoding=, errors=)` and `str.encode` error handling exist on 3.8); standard-library-only modules; the three CI `mypy` forms; behavior-based tests only. Existing tests that write sidecars by hand use complete records (`tests/test_reconcile_cli.py` record factory with `confidence="high"` and a string `detail`; `tests/test_reconcile_core.py` uses `build_reconciliation_record`), so the stricter loader keeps them passing. `os.path.expandvars` handles `$VAR` on Windows too, so the manual-path test runs on all platforms; only the surrogate-path test is POSIX-only.

### Step R5

- Checked: the eight personas against the revised plan.
  - QA: each case has a named assertion on returned observations, records loaded from disk, unchanged file bytes, or raised exceptions.
  - Software engineer: E-01 normalizes evidence in the reconcile package, leaving the shared `writer._sanitize_json_value` policy unchanged for its other callers.
  - Maintainer: E-01, E-02, and E-03 name the sibling edits to the same functions (`38poh-hub60` E-03, `38poh-hub60` E-02, `69qas-zes57` E-04) and say to keep both.
  - User and documentation reader: two documents change with the behavior (`PR-010`).
  - Security: covered in R3.
  - Operations and HPC user: one unusual byte in a Slurm job name or reason no longer stops reconciliation for every job in the batch.
  - Release manager: `CHANGELOG.md` has a declined carrier; whole-Set verification stays with `56yej-vod44`.
  - Accessibility: not applicable (no output formatting change).

### Step R6

- Checked: whether to split the plan. After revision it has 5 E-items and 8 Scope-Paths (3 source, 2 documents, 3 tests), inside the `IPD-Z603` guidance. No split.

### Step R7

- Checked: every pending plan whose `- Scope-Paths:` overlaps this plan, for duplicate or conflicting fixes (file overlap alone is handled by the runner and is not a finding).
  - `38poh-hub60` (Set `a1128-bugs`, Order 4, status `to-review`) E-01 (`BUG-25`, `BUG-26`), E-02 (`BUG-28`), and E-03 (`BUG-30`) make four of this plan's proposed changes. Removed from this plan and carried to `38poh-hub60`; `src/pubrun/reconcile/engine.py` leaves Scope-Paths.
  - `38poh-hub60` E-02 (`BUG-29`) also edits `_run_slurm_cmd` (environment); E-02 of this plan states both changes survive. `38poh-hub60` E-03 also edits `load_reconciliation`; E-01 of this plan states both changes survive.
  - `69qas-zes57` E-04 edits `_is_auto_registration_enabled` in `src/pubrun/roots.py`; E-03 states both changes survive.
  - `20web-xix93` is the `a1128-bugs` orchestrator and makes no direct edit. `69puy-fex94` changes Windows path casing in `engine._norm_nonresolving`, which this plan no longer edits. `25tut-jev33` E-03 changes `is_same_process` for non-finite start times; this plan no longer edits `local.py` (`EC-28` declined).

### Step S5

- Checked: `## Open questions` is `None.`. Every finding the plan keeps was fixed in place from repository evidence and probes. The one finding with Medium-High remediation risk (`EC-25` `DerivedExitCode`) is Medium severity, below the `HIGH` escalation threshold, and is declined with the executed contract as evidence. The design choices are recorded as D-1 through D-8.

### Findings

| ID | Severity | Scope | Area | Evidence | Finding | Remediation Risk | Decision | Resolution |
|---|---|---|---|---|---|---|---|---|
| PR-001 | HIGH | IN-SCOPE | R7 | `38poh-hub60` E-01 (`BUG-25`, `BUG-26`), E-02 (`BUG-28`), E-03 (`BUG-30`) | Four proposed fixes (engine finalized-manifest skip and re-check, engine `TypeError` catch, `.extern` `squeue` fallthrough, `adapter`/`reason` loader checks) duplicate a sibling plan that edits the same lines. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Removed; each deferral carries `Carrier: 38poh-hub60`; `engine.py` removed from Scope-Paths. |
| PR-002 | HIGH | IN-SCOPE | R1 / EC-25 | `.aw/records/plans/executed/20261128-wave2-recon-03-85jud-but89-batched-slurm-squeue-and-sacct-reconciliation-adapter.ipd.md` derived-exit rule; `tests/test_reconcile_slurm.py` `test_map_slurm_state_active_terminal_and_unknown`, `test_sacct_multi_row_step_oom_elevation_max_rss_and_job_id_raw` (`c_clean`) | Using a non-zero `DerivedExitCode` for a `COMPLETED` `0:0` job with a step OOM reverses an approved contract that two existing tests assert. | C:Low; U:Low; S:Low; F:Medium-High; Overall:Medium-High | FIXED | Removed from the plan; deferral `Carrier-Declined` with the contract evidence; `EC-25` lowered to Medium and its Remediation Risk recorded as Medium-High. |
| PR-003 | MEDIUM | IN-SCOPE | R1 / EC-25 | `reconcile_batch` `sacct` arguments (no `--duplicates`); Slurm `sacct` documentation, option `--duplicates` | The "requeued jobs read a stale first row" claim cannot occur: `sacct` without `--duplicates` returns only the most recent record. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Removed; deferral `Carrier-Declined` as not reproducible. |
| PR-004 | MEDIUM | IN-SCOPE | R1 / EC-29 | review probe: surrogate-safe hashing then `pubrun roots` traceback from `render_roots_table` | The proposed `_marker_filename` encoding fix registers a non-UTF-8 root that then crashes every `pubrun roots` listing. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | E-03 item 3 refuses such paths in `register_root` and skips them in `remove_root`; no change to `_marker_filename`. |
| PR-005 | MEDIUM | IN-SCOPE | R1 / EC-29 | `__main__.py` `roots add` (expands, rejects blank); tracker and `run_exec` auto callers | Expanding `~`/`$VAR` in every `register_root` call would re-expand already-expanded auto paths and register the wrong directory when a name contains a literal `$`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | E-03 item 2 expands in manual mode only and tests the literal-`$` auto path. |
| PR-006 | MEDIUM | IN-SCOPE | R1 | review probes for EC-24, EC-26; CLI guards for EC-29 | `EC-24` (High), `EC-26` (Medium), and `EC-29` (Medium) overstated impact: the Slurm failure is caught and leaves runs unresolved, bad evidence needs a third-party adapter, and the registry gaps need direct Python calls. Plan `Priority: high` followed from them. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | `EC-24` Medium, `EC-26` Low, `EC-29` Low, `Priority: medium`, each with the reason in the row. |
| PR-007 | MEDIUM | IN-SCOPE | R1 / EC-28 | `tracker.py` lock payload `"started_at_utc"`; `exec_wrapper/runner.py` `_write_exec_lock_file`; `engine` manifest `timing` fallback | The missing-start-time path is unreachable through pubrun's writers, yields only a non-terminal result, and a fix depends on `25tut-jev33` E-03's non-finite rule. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Removed; deferral `Carrier-Declined`; `local.py` removed from Scope-Paths. |
| PR-008 | MEDIUM | IN-SCOPE | Lint | `aw ipd lint --phase review-finalize` `check.ipd-uncarried-obligation` | The `EC-50` deferral had no carrier line, and the orchestrator `16mer-gug58` does not carry it either. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | `Carrier-Declined` with the `tests/test_reconcile_local.py` contract. |
| PR-009 | MEDIUM | IN-SCOPE | R6 / R2 | plan E-01..E-05 (before revision) | E-items bundled two to four concerns across modules, and one test item covered every fix with no named cases. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Restructured into one module per fix item, each with numbered outcomes, named tests, and per-case V evidence. |
| PR-010 | MEDIUM | UNDER-SCOPE | Doc sync | `docs/manifest.md` reconciliation `evidence` row; `docs/hpc.md` "Batched Slurm queries" bullet | Doc sync said "N/A", but E-01 changes the stored evidence form and E-02 changes how Slurm output is decoded. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Added E-04 and V-04 and the two documents to Scope-Paths. |
| PR-011 | MEDIUM | UNDER-SCOPE | R4 | plan validation (before revision); `.github/workflows/ci.yml` `mypy` steps; `AGENTS.md` Matrix-validation discipline | Validation ran plain `mypy` on five files and omitted `tests/test_status.py` and `tests/test_bundle_export.py`, which read sidecars, with no skip reporting or CI-matrix note. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | E-05 runs seven suites and three `mypy` platforms; Required tests items 4-5 add skip reporting and the matrix note. |
| PR-012 | MEDIUM | UNDER-SCOPE | S7 gate | plan gate (before revision); `s7-finalize.md` | The gate lacked the open-questions gate, scope fence, paste-actual-output rule, never-push, and conditional finalize ownership. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Five-clause execution contract. |
| PR-013 | LOW | IN-SCOPE | Step P | plan Goal and preamble (before revision) | The Goal diagram showed the engine change owned by `38poh-hub60`; non-template right-sizing sentence; one-sentence Goal. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Rewrote the Goal with numbered outcomes and a `register_root` diagram; used the template sentence. |
| PR-014 | LOW | IN-SCOPE | R1 / EC-26 | `writer._sanitize_json_value` docstring (callers keep their own type policy) | The plan left the mechanism open ("normalize ... (or raise `ValueError`)", in `build_reconciliation_record` or `write_reconciliation`). | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | E-01 item 3 normalizes in `build_reconciliation_record` only, with the key-conversion and collision rules, and leaves `writer.py` unchanged. |
| PR-015 | LOW | IN-SCOPE | R1 / EC-27 | `schemas/reconciliation.schema.json` `confidence` enum, `detail` `maxLength` 500 | The plan said "types/patterns" without the rules. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | E-01 item 1 names `CONFIDENCE_LEVELS` and `_DETAIL_MAX_LENGTH`. |

### Decisions

| ID | Question | Chosen | Alternatives considered | Basis | Reversible |
|---|---|---|---|---|---|
| D-1 | Review depth | `complex` | `standard` | Step T answers 1, 3, 4, and 5 are yes; sidecars are immutable. | yes |
| D-2 | What to do with the `38poh-hub60` duplicates (`PR-001`) | Remove and carry to `38poh-hub60` | Keep both fixes here | Two plans editing the same lines differently is a merge conflict; `38poh-hub60` already specifies the fixes. | yes |
| D-3 | `DerivedExitCode` reclassification (`PR-002`) | `Carrier-Declined` | Fix here; ask the maintainer | The executed `85jud-but89` contract and its tests decide it; a `COMPLETED` `0:0` script handled its failed step. Changing it is a product decision outside an edge-case plan. Finding severity is Medium, below the escalation threshold. | yes |
| D-4 | Non-UTF-8 run-root paths (`PR-004`) | Refuse in `register_root`, skip in `remove_root` | Surrogate-safe hashing in `_marker_filename`; hashing with `errors="replace"` | Probe showed that a registered non-UTF-8 root crashes `pubrun roots`; `"replace"` could also map two paths to one marker. | yes |
| D-5 | Where to expand `~`/`$VAR` (`PR-005`) | Manual mode only | Every call | Auto callers pass already-expanded directories; the CLI already expands. | yes |
| D-6 | Where to normalize evidence (`PR-014`) | `build_reconciliation_record` | `write_reconciliation`; `writer._sanitize_json_value`; raise `ValueError` | One record builder feeds the writer; the shared writer helper documents that callers keep their own type policy; refusing a whole verdict for one odd evidence value loses the classification. | yes |
| D-7 | Slurm decoding (`EC-24`) | `encoding="utf-8", errors="replace"` | `errors="replace"` with the locale codec | `text=True` alone decodes with the pubrun process's own locale codec, which varies by host (ASCII under a plain C locale on older setups); the child runs under `LC_ALL=C` and writes the stored bytes unchanged, which are UTF-8 in practice. | yes |
| D-8 | Split the plan (R6) | No split | Split reconcile and roots into two plans | 5 E-items and 8 Scope-Paths, inside guidance. | yes |

### Step S6

- Checked: E-items were restructured, `- Scope-Paths:` changed, and five fixes were removed. Per `steps/s6-rereview.md` rule 1, a second pass is required.

AW-REVIEW: AGAIN

## Round 2

### Step P

- Checked: re-read the full revised plan against requirements 1 through 12. Swept for stale wording (`engine.py` or `local.py` as a change target outside Findings and Deferred, `"surrogateescape"`, `DerivedExitCode` as a proposed change, `N/A`): none remain in normative text. Confirmed the diagram's decision labels match E-03 items 1 to 3.

### Step R1

- Checked: re-verified symbols added in Round 1: `CONFIDENCE_LEVELS` (`pubrun.reconcile.base`), `_DETAIL_MAX_LENGTH`, `_sanitize_json_value`, `_load_reconciliation_sidecar`, `_expand_path_str`, `_canonical_path`, `_marker_filename`, `_write_exec_lock_file`, `render_roots_table`, `test_load_reconciliation_rejects_invalid_payloads_safely`, `test_builder_rejects_bools_ranges_non_terminal_and_non_dict_evidence`, `test_register_root_markers_idempotency_and_permissions`, `TestRootsRegistryStore`, and the reconcile engine's "is malformed or invalid; refusing to overwrite." message. All resolve. Code is cited by symbol or quoted text, not bare line ranges (`IPD-C801`).

### Step R2

- Checked: `aw ipd lint --phase review-finalize --agent` exits `0` (`outcome: clean`, findings `0`). Bijection `E-01`..`E-05` with `V-01`..`V-05` holds; `Highest E allocated: 05`.

### Step R7

- Checked: carriers `38poh-hub60`, `69qas-zes57`, and `25tut-jev33` exist in `.aw/records/plans/pending/`; no new duplicate fix introduced.

### Step S5

- Checked: `## Open questions` remains `None.`; no new finding and no human decision.

### Findings

| ID | Severity | Scope | Area | Evidence | Finding | Remediation Risk | Decision | Resolution |
|---|---|---|---|---|---|---|---|---|

### Step S6

- Checked: Round 2 changed no E-item, V-item, Scope-Path, or dependency. Ready to finalize.

AW-REVIEW: DONE


## Round 3

### Step P

- Checked: the complete text of `.aw/records/plans/pending/20261128-a1128-edge-04-87toy-yow49-harden-out-of-band-reconciliation-and-run-root-registry-edge.ipd.md` against `.aw/system/workflows/technical-writing/technical-writing.md` requirements 1 through 12 after demotion to `to-review`. The Goal Mermaid diagram used unquoted node and edge labels containing commas, question marks, and `$VAR`; the sibling reference to `69qas-zes57` in E-03 item 4 was stale (`E-04` instead of `E-08`); and E-04 omitted the no-em/en-dash rule checked by V-04.

### Proofreading

#### Changes
| Location | Old text summary | New text summary | Reason |
|---|---|---|---|
| `## Goal` Mermaid diagram | Unquoted node/edge labels; blank check placed before manual expansion | Quoted all Mermaid node/edge labels; placed manual expansion before the blank check so empty-expanded env vars are caught | Requirements 5, 12 (`PR-018`, `PR-020`) |
| `E-01` items 3, 5 & `V-01` | Did not specify `bool`-before-`int`/`float` key check or order-independent explicit-`str` precedence; omitted cross-plan compatibility with `38poh-hub60` E-01's `TypeError` isolation test | Specified `bool` check order, non-finite float key fallback, order-independent `str`-key precedence (`{"1": "str", 1: "int"}`), and updating `38poh-hub60` E-01's `TypeError` isolation test if present | Cross-plan test safety and edge-case completeness (`PR-016`) |
| `E-03` items 1, 2, 4, 5 & `V-03` | Blank check before manual expansion; stale `69qas-zes57` E-04 ref | Check blankness after manual expansion (`$PUBRUN_EMPTY_ROOT` test case added); updated sibling ref to `69qas-zes57` E-08 (`BUG-08`) | Catch empty-expanded env vars; cross-plan parity (`PR-017`, `PR-018`) |
| `E-04`, `## Spec / documentation sync`, `V-04`, `E-05`, `V-05` | Missing `38poh-hub60` E-07 coexistence note on `docs/hpc.md`; missing no-dash rule in E-04 and `grep` exit code `1` note in V-04; E-05 omitted `--no-cov -p randomly` | Added `38poh-hub60` E-07 preservation note, E-04 item 3 no-dash rule (renumbering item 4 + sync ref), V-04 `grep` exit code `1` / `HEAD~1` note, and `--no-cov -p randomly` in E-05/V-05 | Cross-plan doc parity and CI verification parity (`PR-017`, `PR-019`) |

#### Issues
| ID | Location | Ambiguity | Information needed | Recommended answer | Recommendation strength |
|---|---|---|---|---|---|

### Step T

- Checked: front matter (`- Kind: child`, `- Set: a1128-edge`, `- Order: 4`, `- Item-Dependencies: none`, 5 E-items, 8 Scope-Paths, orchestrator `16mer-gug58`).
- Re-verified all five tier questions independently:
  1. Yes: changes `load_reconciliation` acceptance rules, sidecar `evidence` normalization, and `register_root` / `remove_root` Python API behavior.
  2. No: does not touch git, worktree, or sandbox code.
  3. Yes: three production modules (`sidecar.py`, `slurm.py`, `roots.py`) and two user-facing docs (`docs/manifest.md`, `docs/hpc.md`).
  4. Yes: direct cross-plan test and code interactions with `38poh-hub60` (`a1128-bugs` Order 04) and `69qas-zes57` (`a1128-bugs` Order 01).
  5. Yes: `reconciliation.json` is write-once and immutable; a loader or serialization defect affects crash classification permanently.

AW-TIER: complex

### Step R1

- Checked: independently read all three production modules (`src/pubrun/reconcile/sidecar.py`, `src/pubrun/reconcile/slurm.py`, `src/pubrun/roots.py`), `src/pubrun/writer.py` (`_sanitize_json_value`), `schemas/reconciliation.schema.json`, `docs/manifest.md`, `docs/hpc.md`, and existing tests (`tests/test_reconcile_core.py`, `tests/test_reconcile_slurm.py`, `tests/test_reconcile_cli.py`, `tests/test_reconcile_local.py`, `tests/test_roots.py`).
- Found and fixed:
  - `src/pubrun/reconcile/sidecar.py:203` vs `38poh-hub60` E-01: normalizing `Path` and mixed-key `evidence` in `build_reconciliation_record` prevents `TypeError` in `json.dumps`, which directly breaks `38poh-hub60` E-01's `TypeError` isolation test in `tests/test_reconcile_core.py` (which uses `evidence={"p": Path("x")}` and `{1: "a", "b": 2}` to assert `action == "error"` and `summary.errors == 2`). Also clarified `isinstance(k, bool)` before `int`/`float` and insertion-order-independent explicit-`str` precedence in `_normalize_evidence` (`PR-016`).
  - `src/pubrun/roots.py:35-44,216-226`: checking `raw.strip()` only before `_expand_path_str(raw)` allows `"$PUBRUN_EMPTY_ROOT"` (when `PUBRUN_EMPTY_ROOT=""`) to expand to `""` and canonicalize to CWD via `os.path.realpath("")`. Checking blankness after manual expansion closes the hole (`PR-018`).
  - Confirmed all existing valid sidecar fixtures in `tests/test_reconcile_*.py` include valid `confidence` and `detail`, so E-01's stricter `load_reconciliation` does not break existing tests.

### Step R2

- Checked: `E-01`..`E-05` and `V-01`..`V-05` bijection holds (`Highest E allocated: 05`). Updated V-01 (`38poh-hub60` `TypeError` test compatibility and both key-collision orders), V-03 (`$PUBRUN_EMPTY_ROOT`), V-04 (`grep` exit code `1` / `HEAD~1`), and V-05 (`--no-cov -p randomly` and seed). Confirmed `aw ipd lint --phase review-finalize --agent` exits `0` (`outcome: "clean"`, 0 errors, 0 warnings).

### Step R3

- Checked: security and privacy effects. Stricter `load_reconciliation` refuses tampered/corrupt sidecars without overwriting them; `register_root` refuses blank and empty-expanded manual paths and non-UTF-8 paths before touching the registry directory; Slurm replacement decoding feeds existing `_sanitize_slurm_text`. No new egress.

### Step R4

- Checked: Python 3.8-3.14 compatibility, stdlib-only `reconcile/` and `roots.py`, CI `pytest -p randomly` (`pyproject.toml:106`, `.github/workflows/ci.yml:45`), and 3-platform `mypy`. Added `--no-cov -p randomly` to E-05/V-05 (`PR-019`). Confirmed `remove_root` with lone-surrogate paths skips `_marker_filename` cleanly on POSIX without raising `UnicodeEncodeError`.

### Step R5

- Checked: all eight reviewer personas against the revised plan:
  - QA / QC: caught cross-plan `38poh-hub60` `TypeError` test breakage (`PR-016`), empty-expanded env var bypassing blank check (`PR-018`), and insertion-order key-collision nuance (`PR-016`).
  - Testing & regression: added `--no-cov -p randomly` (`PR-019`), both `{1: "int", "1": "str"}` and `{"1": "str", 1: "int"}` (`PR-016`), and `$PUBRUN_EMPTY_ROOT` (`PR-018`).
  - Software engineer: clear `bool`-before-`int`/`float` ordering in `_normalize_evidence`, clean post-expansion blank check in `_do_register`, and `38poh-hub60` E-07 coexistence note on `docs/hpc.md`.
  - Architect: clean separation of concerns between `87toy-yow49` (sidecar normalization + strict `confidence`/`detail` load + UTF-8 Slurm decode + roots validation) and `38poh-hub60` (engine finalized check + `TypeError` catch + `.extern` fallback + `adapter`/`reason` load).
  - UI / UX & docs: explicit no-em/en-dash rule in E-04 matching V-04 (`PR-019`); quoted Mermaid labels (`PR-020`).
  - Operations / HPC user: non-UTF-8 bytes in `squeue`/`sacct` no longer drop whole batches.
  - Novice: clear Goal outcomes and accurate `register_root` flowchart.
  - Release manager / stakeholder: `CHANGELOG.md` declined per release-notes convention; whole-Set validation stays with `56yej-vod44`.

### Step R6

- Checked: 5 E-items and 8 Scope-Paths sit squarely within `IPD-Z603` guidance (`- Size assessment: standard`, 0 `IPD-Z603` advisories). No split needed.

### Step R7

- Checked: Set `a1128-edge` orchestrator `16mer-gug58` and verifier `56yej-vod44` (`- Item-Dependencies: ..., executed:87toy-yow49, ...`), plus cross-Set overlapping plans `38poh-hub60` (`a1128-bugs` Order 04, status `reviewed`, `Priority: high`), `69qas-zes57` (`a1128-bugs` Order 01, status `reviewed`, `Priority: high`), and `85kem-dut16` (`a1128-test` Order 03).
- Found and fixed:
  - `38poh-hub60` E-01 (`BUG-26`) `TypeError` isolation test conflict resolved in E-01 item 5 and V-01 (`PR-016`).
  - `69qas-zes57` stale reference `E-04` updated to `E-08` (`BUG-08`) in E-03 item 4, and `38poh-hub60` E-07 coexistence note added on `docs/hpc.md` in E-04 item 2 (`PR-017`).

### Step S5

- Checked: `## Open questions` is `None.`. All five Round 3 findings (`PR-016`..`PR-020`) have Low overall Remediation Risk and were fixed in place from repository evidence. All Round 3 decisions (`D-9`..`D-10`) are reversible (`Reversible: yes`). Zero blocking or human-only questions remain; lane outcome JSON carries `"questions": []`.

### Findings

| ID | Severity | Scope | Area | Evidence | Finding | Remediation Risk | Decision | Resolution |
|---|---|---|---|---|---|---|---|---|
| PR-016 | HIGH | IN-SCOPE | R7 / R4 | `38poh-hub60` E-01 Change 3 & Test 3; `src/pubrun/reconcile/sidecar.py:203`; `tests/test_reconcile_core.py` | `38poh-hub60` E-01 (`Priority: high`, `reviewed`) adds a `TypeError` isolation test in `tests/test_reconcile_core.py` passing `evidence={"p": Path("x")}` and `{1: "a", "b": 2}` through `reconcile_runs` and asserting `action == "error"` and `summary.errors == 2`; once `87toy-yow49` E-01 normalizes those exact shapes, `38poh-hub60`'s test fails unless updated to inject `TypeError` directly. E-01 item 3 also omitted `bool`-before-`int`/`float` ordering and insertion-order-independent `str`-key precedence. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Updated E-01 items 3 and 5 and V-01 to clarify key conversion/precedence (testing both `{1: "int", "1": "str"}` and `{"1": "str", 1: "int"}`) and instruct updating `38poh-hub60` E-01's `TypeError` isolation test (if present) to inject `TypeError` directly via monkeypatched `write_reconciliation` / `build_reconciliation_record` (recommendation strength: `very strong`). |
| PR-017 | MEDIUM | IN-SCOPE | R1 / R7 | `69qas-zes57` E-08 (`BUG-08`); `38poh-hub60` E-07; `docs/hpc.md:220`; plan E-03 item 4, E-04 item 2 | E-03 item 4 cited stale `69qas-zes57` E-04 instead of `69qas-zes57` E-08 for `_is_auto_registration_enabled`, and E-04 item 2 edited the same `docs/hpc.md` sentence as `38poh-hub60` E-07 without noting to preserve `38poh-hub60`'s `SLURM_TIME_FORMAT` / `SQUEUE_*` / `SACCT_*` text. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Updated E-03 item 4 to `69qas-zes57` E-08 (`BUG-08`) and added the `38poh-hub60` E-07 preservation note to E-04 item 2 (recommendation strength: `very strong`). |
| PR-018 | MEDIUM | IN-SCOPE | R4 / EC-29 | `src/pubrun/roots.py:35-44`, `:216-226`; plan E-03 items 1-2, 5 | Checking `raw.strip()` only before `_expand_path_str(raw)` in manual mode lets an empty env var (`"$PUBRUN_EMPTY_ROOT"` with `PUBRUN_EMPTY_ROOT=""`) expand to `""` and canonicalize to the current working directory. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Updated Goal diagram, E-03 items 1, 2, 5, and V-03 to check blankness after manual expansion and test `$PUBRUN_EMPTY_ROOT` (recommendation strength: `strong`). |
| PR-019 | MEDIUM | UNDER-SCOPE | R2 / R4 | `pyproject.toml:106`; `.github/workflows/ci.yml:45`; plan E-04, V-04, E-05, V-05 | E-05 omitted `--no-cov -p randomly` (CI runs `-p randomly`); E-04 omitted the no-dash requirement checked by V-04; and V-04 omitted `grep` exit code `1` / `HEAD~1`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Added `--no-cov -p randomly` to E-05/V-05, added the no-dash requirement to E-04 item 3 (updating the sync ref to item 4), and clarified V-04's `grep` exit code `1` / `HEAD~1` (recommendation strength: `strong`). |
| PR-020 | LOW | IN-SCOPE | Step P | plan Goal Mermaid diagram lines 40-53 | Unquoted Mermaid node and edge labels containing commas, question marks, and `$VAR`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Quoted all Mermaid node and edge labels in the Goal diagram (recommendation strength: `strong`). |

### Decisions

| ID | Question | Chosen | Alternatives considered | Basis | Reversible |
|---|---|---|---|---|---|
| D-9 | How to keep `38poh-hub60` E-01's `TypeError` isolation test green after `87toy-yow49` E-01 normalizes evidence (`PR-016`) | Instruct E-01 to update `38poh-hub60`'s test (if present) to inject `TypeError` directly via monkeypatched `write_reconciliation` or `build_reconciliation_record` | Drop evidence normalization here; accept a failing `38poh-hub60` test | Preserves both guarantees: normal adapter evidence types (`Path`, mixed keys) succeed via normalization, and unexpected `TypeError` in write/build still isolates to one run. | yes |
| D-10 | Whether to check blankness before or after `_expand_path_str` in manual `register_root` (`PR-018`) | Check blankness after manual expansion (and directly on raw string in auto mode) | Check only before expansion | Prevents `"$EMPTY_VAR"` from silently registering CWD while keeping auto mode free of expansion. | yes |

### Step S6

- Checked: whether Round 3 edits require another full pass. No `E-*` or `V-*` items were added or removed, and neither `- Scope-Paths:` nor `- Item-Dependencies:` changed. Re-read modified sections and ran `aw ipd lint --phase review-finalize --agent` (`outcome: "clean"`, exit `0`). No stale tokens or contradictions remain.

AW-REVIEW: DONE
