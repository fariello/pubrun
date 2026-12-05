---
subject: 25tut-jev33
subject_type: ipd
---
<!-- aw-managed: review metadata lives in .aw/records/meta/25tut-jev33.jsonl; use aw show 25tut-jev33; agents read .aw/AGENT_QUICKSTART.md -->
# Review findings: ipd 25tut-jev33

## Round 1

### Step P

- Checked: the complete text of `.aw/records/plans/pending/20261128-a1128-edge-03-25tut-jev33-harden-console-resource-polling-liveness-hardware-and-filesy.ipd.md` against `.aw/system/workflows/technical-writing/technical-writing.md` requirements 1 through 12. The plan had no diagram, bundled three to five concerns per E-item, named tests only in two files that do not hold the affected tests, carried severities and mechanism claims the code does not support, and said "N/A" for documentation sync.

### Proofreading

#### Changes
| Location | Old text summary | New text summary | Reason |
|---|---|---|---|
| `## Goal` | One sentence listing fixes | Six numbered outcomes, a sibling-ownership paragraph, and two diagrams (PID liveness decision, console mode resolution) whose labels match E-03 and E-07 | Requirements 2, 5, 12 (`PR-016`) |
| Checklist preamble | Non-template right-sizing sentence | Template right-sizing sentence (`IPD-Z603` guidance wording) | `PR-016` |
| `E-01`..`E-08` | Five E-items, each spanning two to five concerns, one shared test item | Eight E-items, each one module or one document set, with numbered expected outcomes and their own test file | Requirements 2, 6; R6 followability (`PR-012`) |
| `## Findings` EC-15, EC-17, EC-18b, EC-20, EC-21, EC-22 | Severities and claims from the assessment | Corrected severities, each claim marked "reproduced in review" where a probe confirmed it, sibling ownership named | Requirement 11 (`PR-004`, `PR-006`, `PR-007`, `PR-011`) |
| `## Approval and execution gate` | One paragraph | Five-clause execution contract | `s7-finalize.md` gate rule (`PR-015`) |

#### Issues
| ID | Location | Ambiguity | Information needed | Recommended answer | Recommendation strength |
|---|---|---|---|---|---|

### Step T

- Checked: front matter (`- Kind: child`, `- Set: a1128-edge`, `- Order: 3`, `- Item-Dependencies: none`), 7 `- Scope-Paths:` and 5 E-items in 2 task groups before review, orchestrator `16mer-gug58`.

1. Yes: it changes the recorded `console` section of a never-started interceptor, the recorded `capture.console_capture_mode`, the resolved console mode for unrecognized values, and the liveness verdict for Linux zombies.
2. No: it touches no commit, merge, worktree, or sandbox code.
3. Yes: five capture modules (`console.py`, `resources.py`, `liveness.py`, `hardware.py`, `filesystem.py`) plus `tracker.py` after review.
4. Yes: the original `- Scope-Paths:` omitted every test file that holds the affected tests except `tests/test_liveness.py`, and listed `tests/test_resources.py`, which holds no tree CPU or console tests.
5. Yes: `is_pid_alive` and `is_same_process` feed `pubrun status` crashed-run close-out (`src/pubrun/status.py` `close_out_crashed_run`), `pubrun status --reconcile` (`src/pubrun/reconcile/local.py`), and crash diagnostics (`src/pubrun/report/crash_diag.py`). A false "dead" makes `pubrun status` rewrite the manifest and remove the lock of a live run.

AW-TIER: complex

### Step R1

- Checked: every symbol, path, and behavior the plan cites, by reading the code and by probe scripts in the gitignored `.aw/state/probe-25tut-jev33/` directory (removed afterwards; no tracked file changed).
  - `EC-15`: two `start()` calls followed by `stop()` left `sys.stdout` as a `TqdmSafeTee`; the second call stored the first tee as `original_stdout` and opened a second pair of log files. `stop()` without `start()` returned `captured: True` and `status: "complete"`. `Run._bootstrap_engines` calls `start()` once and `stop()` only after it, so only direct use of the class reaches either path; severity lowered to Low.
  - `EC-16`: with every `/proc/<pid>/stat` unreadable, `_get_tree_cpu_jiffies_linux` returned `0`, `_poll_tree_cpu` reset its baseline to `0`, and the next readable sample reported `28.0` percent for an idle tree. `tests/test_runtime_safety.py` `test_resource_watcher_bounds_linux_rparen_and_windows_ctypes_cache` step 4 asserts `== 0` for a sample that parses nothing; the fix changes that value to `-1`.
  - `EC-17`: duplicated by `20sik-maj10` E-06 and `67bev-pux26` E-04 (see R7).
  - `EC-18b` zombie: a forked child that exited without being reaped had state `Z`; `is_pid_alive` and `is_same_process` returned `True`, and `_check_command_linux` returned `None` (empty `cmdline`). A further probe showed that a process whose main thread exited while another thread still ran also reports state `Z`, with `num_threads` `2`; a plain state check would call that live process dead. The fix requires `num_threads` at most `1`.
  - `EC-18b` NaN: `is_same_process(pid, float("nan"))` returned `False`. Every in-repository caller already filters non-finite values (`status._as_float`, `crash_diag._as_finite_float`, `reconcile/local._valid_finite_float`); severity Low.
  - `EC-18b` PID validation: `get_rss_bytes("self")` on Linux returned the caller's RSS. `-1`, `0`, and `True` already returned `None`; severity Low.
  - `EC-20`: a fake `nvidia-smi` printing byte `0xff` made `_get_gpus({})` return `[]`; a fake `mount` made `_mac_mount_table` raise `UnicodeDecodeError`. With `errors="replace"` both returned the expected entries. The plan named only `_get_gpus`; seven strict `text=True` calls exist across `_get_cpu_model`, `_get_total_memory_bytes`, and `_get_gpus`. The proposed `encoding="utf-8"` would change how `wmic` output in the Windows code page is decoded.
  - `EC-21`: `.pubrun.toml` with `console = "standard"` made `pubrun exec -- python -c "print(1)"` exit `1` with `AttributeError: 'str' object has no attribute 'get'` from `effective_console_mode = resolve_console_mode(config)` in `run_exec`; severity raised to Medium. New: `capture_mode = "bogus"` and `"Basic"` produced manifests that fail `jsonschema` validation on `capture.console_capture_mode`, through `pubrun.start()` and through `run_exec`; `"Basic"` also silently disabled capture under `pubrun.start()`. `[capture]` with `hardware = "x"` failed the `hardware` section. `capture = "x"` gave exit code `0` with sections recorded as `failed (bootstrap)`.
  - `EC-22`: while one thread was inside `_handle_log_error`, a `write()` from another thread was dropped from the terminal and from the log. The trailing `\r` flush is duplicated by `67bev-pux26` E-03 (see R7).

### Step R2

- Checked: E/V bijection after revision (`E-01`..`E-08` with `V-01`..`V-08`, `Highest E allocated: 08`); every E-item has `Depends on` and `Execution state`; every V-item names each unit and demands pasted diffs and test output with test names. `pytest --collect-only` on the nineteen E-05 suites collected 674 tests.

### Step R3

- Checked: security and privacy effects. No change adds egress or reads new data. The E-07 warning names a console mode value from the user's own configuration file, which is not a secret. The E-03 zombie rule narrows a false "alive" without creating a false "dead" for a multithreaded process whose main thread exited, which would otherwise let `pubrun status` remove a live run's lock.

### Step R4

- Checked: Python 3.8 compatibility (`math.isfinite`, `threading.local`, `subprocess.check_output(errors=...)` exist on 3.8); standard-library-only lazy modules (`pubrun.config` imports only the standard library and is loaded by `import pubrun`); the three CI `mypy` forms; behavior-based tests only; the existing `resolve_console_mode` tests in `tests/test_new_features.py` and `tests/test_full_mode.py` use only recognized lower-case values and keep passing; the existing `TqdmSafeTee.__getattr__` delegation means the thread-local must be created in `__init__`.

### Step R5

- Checked: the eight personas against the revised plan.
  - QA: each case has a named assertion on returned values, stream identity, schema-validated manifest fields, or captured log records.
  - Software engineer: E-07 adds one normalizer used by both `resolve_console_mode` and `Run.to_manifest_dict`, so the recorded and resolved modes cannot disagree.
  - Maintainer: E-01 and E-02 name the sibling edits to the same functions (`35jin-qah63` E-04, `23gew-hof80` E-05) and say to keep both.
  - User and documentation reader: two documents change with the behavior (`PR-010`); `non_tty_mode` documentation is corrected to list the values the code accepts.
  - Security: covered in R3.
  - Operations and HPC user: a zombie child left by a crashed wrapper is now classified as dead, and a transient `/proc` read failure no longer inflates `peak_tree_cpu_percent`.
  - Release manager: `CHANGELOG.md` has a declined carrier; whole-Set verification stays with `56yej-vod44`.
  - Accessibility: not applicable (no output formatting change).

### Step R6

- Checked: whether to split the plan into a Set. Revision raised the plan to 8 E-items and 15 Scope-Paths (6 source, 2 documents, 7 tests), and `IPD-Z603` advises splitting (advisory only). Not recommended: the plan is already one child of the `a1128-edge` Set, every item is one module or one document set, and the items share one theme (capture and liveness boundaries).

### Step R7

- Checked: every pending `a1128` plan whose `- Scope-Paths:` overlaps this plan, for duplicate or conflicting fixes (file overlap alone is handled by the runner and is not a finding).
  - `20sik-maj10` E-06 (`COMPAT-05`, status `reviewed`) and `67bev-pux26` E-04 (`BUG-14`) already pass `LC_ALL=C` to `ps` in `_get_cpu_percent_darwin`. Removed from this plan and carried to `20sik-maj10`.
  - `67bev-pux26` E-03 (`BUG-15`) already adds the final flush of a trailing `\r`-terminated line through `ConsoleInterceptor._cleanup_resources`. Removed from this plan and carried.
  - `35jin-qah63` E-04 changes the `except` clause of `ConsoleInterceptor.start`; E-01 item 1 states both changes must survive.
  - `23gew-hof80` E-05 adds a single-pass tree helper beside `_get_tree_cpu_jiffies_linux`; E-02 item 3 states both changes must survive and extends the `-1` rule to that helper.
  - `50daq-yum47` E-04 owns the `environment.py` section guard. `36gib-den99` reasons about zombies only through `os.kill` in `exec_wrapper/signals.py`, which this plan does not change. `87toy-yow49` edits `reconcile/local.py`, which consumes `is_pid_alive` and `is_same_process` but does not redefine them.

### Step S5

- Checked: `## Open questions` is `None.`. Every finding had overall Remediation Risk below Medium-High and was fixed in place from repository evidence and probes. The design choices (the never-started `capture_state`, unknown mode handling, the zombie thread-count rule, and declining the sibling-module guards) follow existing precedent and are recorded as D-4 through D-8.

### Findings

| ID | Severity | Scope | Area | Evidence | Finding | Remediation Risk | Decision | Resolution |
|---|---|---|---|---|---|---|---|---|
| PR-001 | HIGH | IN-SCOPE | R1 / EC-18b | review probe: `/proc/<pid>/stat` state `Z`, `num_threads` `2` for a process whose main thread exited | The proposed "state `Z` means dead" rule would classify a live multithreaded process as dead, letting `pubrun status` close out a running run and remove its lock. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | E-03 item 1 requires state `Z` or `X` and `num_threads` at most `1`; E-03 item 5 tests both thread counts. |
| PR-002 | HIGH | IN-SCOPE | R7 | `20sik-maj10` E-06 (`COMPAT-05`); `67bev-pux26` E-04 (`BUG-14`), E-03 (`BUG-15`) | Two fixes (`LC_ALL=C` for macOS `ps`, trailing `\r` teardown flush) duplicated sibling plans. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Removed; each deferral carries `Carrier: 20sik-maj10` or `Carrier: 67bev-pux26`. |
| PR-003 | MEDIUM | UNDER-SCOPE | R1 / EC-21 | `src/pubrun/exec_wrapper/runner.py` `run_exec` (`effective_console_mode = resolve_console_mode(config)`); review probe exit code `1` | A non-table `[console]` crashes `pubrun exec`; the plan rated EC-21 Low and scoped the guard to "`config.get(\"console\")`" without naming the crashing path. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | EC-21 raised to Medium; E-07 item 1 guards `resolve_console_mode` with `_section` and adds an exec-level test. |
| PR-004 | MEDIUM | UNDER-SCOPE | R1 / new | `schemas/manifest.schema.json` `capture.console_capture_mode` enum; `src/pubrun/tracker.py` `to_manifest_dict`; review probes | An unrecognized or mixed-case console mode produces a schema-invalid manifest through both entry points, and `"Basic"` silently disables capture. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | E-07 items 2-4 normalize and validate the three mode keys and the recorded value; `src/pubrun/tracker.py` added to Scope-Paths. |
| PR-005 | MEDIUM | IN-SCOPE | R4 / EC-20 | `src/pubrun/capture/hardware.py` `wmic` calls in `_get_cpu_model`, `_get_total_memory_bytes`, `_get_gpus` | The proposed `encoding="utf-8"` would change how Windows `wmic` output (Windows code page) is decoded. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | E-04 item 1 and E-06 item 1 add `errors="replace"` only. |
| PR-006 | MEDIUM | UNDER-SCOPE | R1 / EC-20 | seven strict `check_output(..., text=True)` calls in `hardware.py` | The plan fixed only `_get_gpus`; the CPU model and memory probes have the same failure. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | E-04 item 1 lists all seven calls; V-04 pastes a `grep` of every `text=True` call. |
| PR-007 | MEDIUM | IN-SCOPE | R1 / EC-18b | `status._as_float`, `crash_diag._as_finite_float`, `reconcile/local._valid_finite_float`; review probe for `get_rss_bytes("self")` | The NaN and PID-validation claims were rated Medium and listed `-1` and `True` as unvalidated; callers already filter NaN and only `"self"`-like values reach the helpers. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Finding row split into Medium (zombie) and Low (NaN, PID); E-03 items 3-4 scoped to direct callers. |
| PR-008 | MEDIUM | IN-SCOPE | R4 / EC-16 | `tests/test_runtime_safety.py` `test_resource_watcher_bounds_linux_rparen_and_windows_ctypes_cache` step 4 | The `-1` sentinel breaks an existing assertion (`== 0`), and the file was not in Scope-Paths. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | E-02 item 5 updates the expected value with its reason; file added to Scope-Paths. |
| PR-009 | MEDIUM | IN-SCOPE | R1 / EC-15 | schema `status_value` enum; `src/pubrun/capture/console.py` `stop` | The plan did not say what `stop()` without `start()` records, and `__getattr__` delegation constrains the thread-local guard. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | E-01 item 2 records `"unavailable"` with a detail; E-01 item 3 creates the thread-local in `__init__`. |
| PR-010 | MEDIUM | UNDER-SCOPE | Doc sync | `docs/configuration.md` `[console]` table; `docs/manifest.md` `console` section and `console_capture_mode` row | Doc sync said "N/A", but E-01 and E-07 change documented behavior, and `non_tty_mode` documentation omits values the code accepts. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Added E-08 and V-08 and the two documents to Scope-Paths. |
| PR-011 | MEDIUM | IN-SCOPE | R1 / EC-21 | review probe with `capture = "x"` (exit `0`, sections `failed (bootstrap)`) | The plan claimed the same `AttributeError` for "sibling capture modules" without scoping them; they are caught and recorded, not crashes. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Deferred with `Carrier-Declined` and the probe evidence; `environment.py` noted as owned by `50daq-yum47`. |
| PR-012 | MEDIUM | IN-SCOPE | R6 / R2 | plan E-01..E-05 (before revision) | E-items bundled several unrelated concerns, and one test item covered every fix in two files that do not hold the affected tests. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Restructured into eight items, one module or document set each, each naming its own test file and per-case V evidence. |
| PR-013 | MEDIUM | UNDER-SCOPE | R4 | plan validation (before revision); `.github/workflows/ci.yml` `mypy` steps; `AGENTS.md` Matrix-validation discipline | Validation ran five suites and plain `mypy` on five files, omitting suites that consume liveness and console capture, with no skip-reporting or CI-matrix note. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | E-05 runs nineteen suites and three `mypy` platforms; Required tests items 4-5 add skip reporting and the matrix note. |
| PR-014 | LOW | IN-SCOPE | R5 | macOS liveness has no `/proc` | Zombie detection on macOS was implied by "Linux/macOS helpers" but would need a `ps` call per liveness check. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Deferred with `Carrier-Declined`; E-03 is Linux-only. |
| PR-015 | MEDIUM | UNDER-SCOPE | S7 gate | plan gate (before revision); `s7-finalize.md` | The gate lacked the open-questions gate, scope fence, paste-actual-output rule, never-push, and conditional finalize ownership. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Five-clause execution contract. |
| PR-016 | LOW | IN-SCOPE | Step P | plan Goal and preamble (before revision) | No diagram, non-template right-sizing sentence, one-sentence Goal. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Rewrote the Goal with numbered outcomes and two diagrams; used the template sentence. |

### Decisions

| ID | Question | Chosen | Alternatives considered | Basis | Reversible |
|---|---|---|---|---|---|
| D-1 | Review depth | `complex` | `standard` | Step T answers 1, 3, 4, and 5 are yes; liveness drives crashed-run close-out. | yes |
| D-2 | What to do with the two sibling duplicates (`PR-002`) | Remove and carry to `20sik-maj10` and `67bev-pux26` | Keep both fixes here | Two plans editing the same lines differently is a merge conflict; the siblings already specify the fixes. | yes |
| D-3 | Split the plan (R6) | No split | Split into console and liveness child plans | Already one child of a Set; each item is one module; `IPD-Z603` is advisory. | yes |
| D-4 | `capture_state` for `stop()` without `start()` (`PR-009`) | `"unavailable"` with detail `"console interceptor was not started"` | `"failed"`; `"complete"` with `captured: False` | Nothing failed and nothing was captured; `"unavailable"` is in the schema `status_value` enum and is not counted as a failure in the top-level detail. | yes |
| D-5 | Outcome of an unrecognized console mode value (`PR-004`) | Warn once and use `"off"` | Raise; record `capture_state` `failed`; keep the raw value | Console capture is opt-in and `"off"` is the documented default; the tracker already maps unknown resolved modes to `"off"`; raising would break `pubrun exec` again. | yes |
| D-6 | Case-normalize console mode values (`PR-004`) | `.strip().lower()` | Exact match only | `"Basic"` is an obvious intent to capture; normalization keeps recorded values inside the schema enum. Matches `50daq-yum47` D-6 for environment mode. | yes |
| D-7 | Linux zombie rule (`PR-001`) | State `Z` or `X` and `num_threads` at most `1` | State only; `/proc/<pid>/status` `State:` line | Probe showed state `Z` with two threads for a live process whose main thread exited; `num_threads` is in the same `stat` read. | yes |
| D-8 | Guard the sibling capture modules for non-table sections (`PR-011`) | `Carrier-Declined` | Add five modules to this plan | Probe showed no crash and a `failed (bootstrap)` record that surfaces the misconfiguration; adding them doubles the plan. | yes |

### Step S6

- Checked: E-06 through E-08 and V-06 through V-08 were added, `- Scope-Paths:` changed, and two items were removed. Per `steps/s6-rereview.md` rule 1, a second pass is required.

AW-REVIEW: AGAIN

## Round 2

### Step P

- Checked: re-read the full revised plan against requirements 1 through 12. Swept for stale wording (`encoding="utf-8"` as a proposed change, `N/A`, `LC_ALL` outside Deferred and Findings, `tests/test_resources.py` in Scope-Paths): none remain in normative text. Confirmed both diagrams' decision labels match E-03 and E-07 item text.

### Step R1

- Checked: re-verified symbols added in Round 1: `pubrun.config._section`; `Run.to_manifest_dict` (`console_cfg = _section(self.config, "console")`); `Run._bootstrap_engines` (the `resolve_console_mode(` call); `run_exec`; `test_allow_nested_env_and_suppressed_resources_depth`; `TestResolveConsoleMode`; `TestTreeCpuCapture`; `test_nonnumeric_expected_start_stays_conservative`; `test_mac_mount_table_bypasses_active_subprocess_spy_and_handles_missing_module`; `test_resource_watcher_bounds_linux_rparen_and_windows_ctypes_cache`. All resolve. Code is cited by symbol or quoted text, not bare line ranges (`IPD-C801`).

### Step R2

- Checked: `aw ipd lint --phase review-finalize --agent` exits `0` (`outcome: clean`, errors `0`, warnings `0`, two `IPD-Z603` advisories). Bijection `E-01`..`E-08` with `V-01`..`V-08` holds; `Highest E allocated: 08`.

### Step R7

- Checked: carriers `20sik-maj10` and `67bev-pux26` exist in `.aw/records/plans/pending/`; E-01 notes the shared function with `35jin-qah63`, and E-02 notes the shared traversal with `23gew-hof80`; no new duplicate fix introduced.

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

- Checked: the complete text of `.aw/records/plans/pending/20261128-a1128-edge-03-25tut-jev33-harden-console-resource-polling-liveness-hardware-and-filesy.ipd.md` against `.aw/system/workflows/technical-writing/technical-writing.md` requirements 1 through 12 after demotion to `to-review`. Both Mermaid diagrams used unquoted node labels containing colons, commas, question marks, and equals signs; sibling cross-references to `67bev-pux26` and `23gew-hof80` had drifted after those plans were revised; `E-07` item 1 inaccurately called `pubrun.config` standard-library-only (omitting conditional `tomli` on Python `< 3.11`); and `## Approval and execution gate` still read `- Size assessment: standard` despite two `IPD-Z603` advisories.

### Proofreading

#### Changes
| Location | Old text summary | New text summary | Reason |
|---|---|---|---|
| `## Goal` & Mermaid diagrams | Stale `67bev-pux26` E-03/E-04 refs; unquoted Mermaid labels with `:`, `,`, `?`, `=` | Updated to `67bev-pux26` E-06/E-07; quoted Mermaid node labels and edge labels with commas; included `actual_start` in finite check label | Requirement 12; cross-plan parity (`PR-019`, `PR-021`) |
| `E-07` items 1, 2, 4 & `V-07` | Called `pubrun.config` stdlib-only; bare inline `from pubrun.capture.console import _normalize_console_mode` inside `Run.to_manifest_dict` | Accurate `tomli` `< 3.11` wording; module-level `_section` import in `console.py`; house `sys.modules.get("pubrun.capture.console")` lookup in `to_manifest_dict` plus `_preload_mod` entry in `_bootstrap_engines` | Avoid `pubrun-hw` import-lock deadlock; accuracy (`PR-017`, `PR-019`) |
| `E-02` item 3 | Described `23gew-hof80` E-05 as adding a separate single-pass helper beside `_get_tree_cpu_jiffies_linux` | Aligned to `23gew-hof80` E-05 passing pre-collected PIDs via optional keyword argument | Cross-plan parity (`PR-019`) |
| `E-03` items 1, 3, 4, 5 | Missing `encoding="utf-8", errors="replace"` on `/proc/<pid>/stat`; missing `import math` and `actual_start` finiteness check; `os.fork()` in pytest zombie test | Added `encoding="utf-8", errors="replace"`, `import math`, `math.isfinite(actual_start)`, `_is_valid_pid(pid: Any) -> bool` on `is_pid_alive`, and `subprocess.Popen` + `finally: proc.wait(timeout=5)` for the Linux zombie test | Robustness and Python 3.12-3.14 multithreaded pytest safety (`PR-018`) |
| `E-04` item 2 & `V-04` | Did not constrain import site of `pubrun.config._section` in `hardware.py`; `grep -n "text=True"` could not display multi-line `errors="replace"` | Module-level `from pubrun.config import _section` in `hardware.py`; `grep -n -A 2 "text=True"` in V-04 | Avoid `pubrun-hw` import-lock acquisition; accurate V-04 command (`PR-017`, `PR-020`) |
| `E-08`, `V-08`, `## Spec / documentation sync`, `E-05`, `V-05` | Missing no-dash requirement in E-08 and `grep` exit code `1` note in V-08; E-05 omitted `--no-cov -p randomly`, `test_manifest_schema.py`, and `test_tracker.py` | Added no-dash rule to E-08 item 4 (renumbered item 5 + sync reference), exit code `1` / `HEAD~1` note in V-08, and `--no-cov -p randomly` + both test suites in E-05/V-05 | Verification completeness and CI parity (`PR-020`) |
| `## Findings`, `## Deferred`, `## Approval and execution gate` | Stale `67bev-pux26` E-03/E-04 refs; `- Size assessment: standard` | Updated to `67bev-pux26` E-06/E-07; set `- Size assessment: exception` with `- Cohesion rationale:` | Cross-plan parity and R6/IPD-Z603 consistency (`PR-019`, `PR-021`) |

#### Issues
| ID | Location | Ambiguity | Information needed | Recommended answer | Recommendation strength |
|---|---|---|---|---|---|

### Step T

- Checked: front matter (`- Kind: child`, `- Set: a1128-edge`, `- Order: 3`, `- Item-Dependencies: none`, 8 E-items, 15 Scope-Paths, orchestrator `16mer-gug58`).
- Re-verified all five tier questions independently:
  1. Yes: changes `console` manifest `capture_state` on never-started `stop()`, normalized `capture.console_capture_mode`, console mode resolution, and Linux zombie liveness verdicts.
  2. No: does not touch git, worktree, or sandbox code.
  3. Yes: six production modules (`console.py`, `tracker.py`, `resources.py`, `liveness.py`, `hardware.py`, `filesystem.py`) and two user-facing docs.
  4. Yes: touches `Run.to_manifest_dict` (called from `pubrun-hw` thread) and `hardware.get_hardware` (runs inside `pubrun-hw` thread), plus cross-plan seams with `67bev-pux26`, `20sik-maj10`, `35jin-qah63`, `77cuv-sah50`, and `23gew-hof80`.
  5. Yes: `is_pid_alive` / `is_same_process` drive crashed-run closeout in `status.py`, `reconcile/local.py`, and `crash_diag.py`, and `to_manifest_dict` runs under `_run_lock` inside `pubrun-hw`.

AW-TIER: complex

### Step R1

- Checked: independently read all six production modules (`src/pubrun/capture/console.py`, `src/pubrun/tracker.py`, `src/pubrun/capture/resources.py`, `src/pubrun/capture/liveness.py`, `src/pubrun/capture/hardware.py`, `src/pubrun/capture/filesystem.py`), `src/pubrun/exec_wrapper/runner.py`, `src/pubrun/config.py`, `docs/configuration.md`, `docs/manifest.md`, `schemas/manifest.schema.json`, and existing test suites (`tests/test_capture.py`, `tests/test_new_features.py`, `tests/test_runtime_safety.py`, `tests/test_liveness.py`, `tests/test_env_capture.py`, `tests/test_hardware.py`, `tests/test_exec_runner.py`). Verified `/proc/self/stat` field indices empirically on Linux (`fields[0]` = state, `fields[17]` = `num_threads`, `fields[19]` = `starttime`).
- Found and fixed:
  - `src/pubrun/tracker.py:1445-1496,2474-2481,2535`: `Run.to_manifest_dict` is called from the background `pubrun-hw` thread under `_run_lock` (`writer.write_startup_manifest(is_refresh=True)`), where every existing module lookup uses `sys.modules.get(...)` backed by `_preload_mod` (`lines 1445-1453`) to avoid Python import-lock deadlocks; E-07 item 4 prescribed a bare inline import. Likewise `hardware.py::get_hardware` runs inside `pubrun-hw` and must import `_section` at module level (`PR-017`).
  - `src/pubrun/capture/liveness.py:1-14,44-60,269-277`: `math` is not imported yet; `/proc/<pid>/stat` can contain non-UTF-8 bytes in `comm` (`encoding="utf-8", errors="replace"` needed); checking `math.isfinite(actual_start)` covers non-finite actual timestamps too; and `os.fork()` in `tests/test_liveness.py` risks deadlocks and `DeprecationWarning` on Python 3.12-3.14 in multithreaded pytest runs (`subprocess.Popen` + `finally: proc.wait(timeout=5)` creates a real Linux zombie cleanly) (`PR-018`).
  - `src/pubrun/config.py:18-26`: imports conditional `tomli` on Python `< 3.11`, so E-07 item 1's "imports only the standard library" claim was slightly inaccurate (`PR-019`).
  - `src/pubrun/capture/hardware.py:505-801`: all 7 strict `text=True` `subprocess.check_output` calls verified; `text=True,` is on a separate line from `errors="replace",`, so V-04's `grep -n "text=True"` needed `-A 2` (`PR-020`).

### Step R2

- Checked: `E-01`..`E-08` and `V-01`..`V-08` bijection holds (`Highest E allocated: 08`). Every V-item demands pasted diffs and command/pytest outputs. Updated V-04 (`grep -n -A 2`), V-05 (`--no-cov -p randomly` + randomized seed), V-07 (`_preload_mod` + `sys.modules.get`), and V-08 (`grep` exit code `1` / `HEAD~1`). Confirmed `aw ipd lint --phase review-finalize --agent` exits `0` (`outcome: "clean"`, 0 errors, 0 warnings, 2 info `IPD-Z603` advisories).

### Step R3

- Checked: security, privacy, and concurrency safety. Fixing `PR-017` eliminates a `pubrun-hw` import-lock inversion hazard when `to_manifest_dict` or `get_hardware` executes concurrently with main-thread imports. No secret leakage or new egress introduced.

### Step R4

- Checked: Python 3.8-3.14 compatibility, CI `pytest -p randomly` (`pyproject.toml:106`, `.github/workflows/ci.yml:45`), and 3-platform `mypy` (`mypy`, `--platform win32`, `--platform darwin`). Added `--no-cov -p randomly`, `tests/test_manifest_schema.py`, and `tests/test_tracker.py` to E-05 (`PR-020`). Replaced `os.fork()` with `subprocess.Popen` in E-03's Linux zombie test for Python 3.12-3.14 multithreaded pytest safety (`PR-018`). Verified `TqdmSafeTee._handle_log_error` thread-local guard test does not deadlock because `self.log_file = None` is set before calling `logger.debug`, so the second thread bypasses `self._lock`.

### Step R5

- Checked: all eight reviewer personas against the revised plan:
  - QA / QC: caught `pubrun-hw` import-lock hazard (`PR-017`), `os.fork()` multithreaded pytest hazard (`PR-018`), non-UTF-8 `/proc/<pid>/stat` `comm` decoding (`PR-018`), and multi-line `grep -A 2` in V-04 (`PR-020`).
  - Testing & regression: added `--no-cov -p randomly`, `tests/test_manifest_schema.py`, and `tests/test_tracker.py` (`PR-020`), plus guaranteed zombie reaping in `finally:` (`PR-018`).
  - Software engineer: clean module-level `_section` imports in `console.py` and `hardware.py`, house `sys.modules.get` + `_preload_mod` pattern in `tracker.py`, explicit `import math` and `_is_valid_pid(pid: Any) -> bool` in `liveness.py`.
  - Architect: aligns cleanly with `tracker.py`'s background `pubrun-hw` non-blocking import discipline and composes cleanly with `67bev-pux26`, `20sik-maj10`, `35jin-qah63`, `77cuv-sah50`, and `23gew-hof80`.
  - UI / UX & docs: explicit no-em/en-dash rule in E-08 matching V-08 (`PR-020`); Mermaid diagrams safely quoted (`PR-021`).
  - Operations / HPC user: Linux zombie detection uses `num_threads <= 1` and handles arbitrary `comm` bytes without false-dead classification.
  - Novice: clear numbered Goal outcomes and readable Mermaid flowcharts.
  - Release manager / stakeholder: `CHANGELOG.md` declined per release-notes convention; whole-Set validation stays with `56yej-vod44`.

### Step R6

- Checked: decomposition (`IPD-Z603` advisories: 8 E-items vs guidance 5; 15 work Scope-Paths vs guidance 8). Splitting is NOT recommended: `25tut-jev33` is Order 03 of Set `a1128-edge` (referenced by `16mer-gug58` and `56yej-vod44`), 9 of 15 Scope-Paths are test and doc files, and each E-item maps cleanly to one module or one doc/validation pass. Updated `- Size assessment: exception` with `- Cohesion rationale:` (`PR-021`, Decision `D-11`).

### Step R7

- Checked: Set `a1128-edge` orchestrator `16mer-gug58` and verifier `56yej-vod44` (`- Item-Dependencies: ..., executed:25tut-jev33, ...`), plus cross-Set overlapping plans `67bev-pux26` (`a1128-bugs` Order 02), `20sik-maj10` (`a1128-compat` Order 02), `35jin-qah63` (`a1128-memres` Order 01), `77cuv-sah50` (`a1128-memres` Order 02), and `23gew-hof80` (`a1128-perf` Order 01).
- Found and fixed: updated stale `67bev-pux26` E-item refs (`E-03` -> `E-06` for `BUG-15`, `E-04` -> `E-07` for `BUG-14`) across Goal, Findings, and Deferred, and aligned `23gew-hof80` E-05 description in E-02 item 3 to optional keyword parameter on `_get_tree_cpu_jiffies_linux` (`PR-019`). Confirmed `77cuv-sah50` E-02 (Win32 ctypes locking in `hardware.py`) and `35jin-qah63` E-04 (`BaseException` cleanup in `ConsoleInterceptor.start`) do not conflict with `25tut-jev33`.

### Step S5

- Checked: `## Open questions` is `None.`. All five Round 3 findings (`PR-017`..`PR-021`) have Low overall Remediation Risk and were fixed in place from repository evidence. All Round 3 decisions (`D-9`..`D-11`) are reversible (`Reversible: yes`). Zero blocking or human-only questions remain; lane outcome JSON carries `"questions": []`.

### Findings

| ID | Severity | Scope | Area | Evidence | Finding | Remediation Risk | Decision | Resolution |
|---|---|---|---|---|---|---|---|---|
| PR-017 | HIGH | IN-SCOPE | R1 / R4 / Concurrency | `src/pubrun/tracker.py:1445-1496`, `:2474-2481`, `:2535`; `src/pubrun/capture/hardware.py:840` | `Run.to_manifest_dict` is called from the background `pubrun-hw` thread under `_run_lock` (`write_startup_manifest(is_refresh=True)`), and `get_hardware` runs inside `pubrun-hw`; bare inline `from ... import ...` inside either acquires Python's global import lock from `pubrun-hw`, risking import-lock deadlock (the exact hazard `tracker.py`'s `_preload_mod` + `sys.modules.get` avoids). | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Updated E-07 item 4 / V-07 to use `sys.modules.get("pubrun.capture.console")` (with fallback) and add `"pubrun.capture.console"` to `_preload_mod`, and updated E-04 item 2 to import `_section` at module level in `hardware.py` (recommendation strength: `very strong`). |
| PR-018 | MEDIUM | IN-SCOPE | R4 / R2 / EC-18b | `src/pubrun/capture/liveness.py:1-14`, `:44-60`, `:269-277`; plan E-03 items 1, 3, 5 | E-03 item 5 used `os.fork()` in `tests/test_liveness.py` (unsafe / `DeprecationWarning` in multithreaded `pytest -p randomly` on Python 3.12-3.14); `_is_linux_zombie` omitted `encoding="utf-8", errors="replace"` for non-UTF-8 `/proc/<pid>/stat` `comm`; `liveness.py` lacked `import math` and `math.isfinite(actual_start)`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Updated E-03 items 1, 3, 4, 5 to use `subprocess.Popen` + `finally: proc.wait(timeout=5)`, `encoding="utf-8", errors="replace"`, `import math`, `math.isfinite(actual_start)`, and `_is_valid_pid(pid: Any) -> bool` on `is_pid_alive` (recommendation strength: `strong`). |
| PR-019 | MEDIUM | IN-SCOPE | R1 / R7 | `67bev-pux26` E-06 (`BUG-15`), E-07 (`BUG-14`); `23gew-hof80` E-05; `src/pubrun/config.py:18-26` | Sibling references drifted after `67bev-pux26` and `23gew-hof80` were revised (`67bev-pux26` E-03/E-04 -> E-06/E-07; `23gew-hof80` E-05 passes pre-collected PIDs via optional kwarg to `_get_tree_cpu_jiffies_linux`), and E-07 item 1 called `pubrun.config` stdlib-only despite conditional `tomli` on Python `< 3.11`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Updated all `67bev-pux26` and `23gew-hof80` references in Goal, E-02, Findings, and Deferred, and corrected `pubrun.config` dependency wording in E-07 item 1 (recommendation strength: `very strong`). |
| PR-020 | MEDIUM | UNDER-SCOPE | R2 / R4 | `pyproject.toml:106`; `.github/workflows/ci.yml:45`; `src/pubrun/capture/hardware.py:505-801`; plan E-05, V-04, V-05, E-08, V-08 | E-05 omitted `--no-cov -p randomly`, `tests/test_manifest_schema.py`, and `tests/test_tracker.py`; V-04's plain `grep -n "text=True"` cannot show multi-line `errors="replace"` lines; E-08 omitted the no-dash requirement checked by V-08, and V-08 omitted `grep` exit code `1` / `HEAD~1`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Added `--no-cov -p randomly` and both test files to E-05/V-05, updated V-04 to `grep -n -A 2`, added the no-dash requirement to E-08 item 4 (updating the sync ref to item 5), and clarified V-08's `grep` exit code `1` (recommendation strength: `strong`). |
| PR-021 | LOW | IN-SCOPE | Step P / R6 | plan Goal lines 42-83, Gate lines 292-293; `aw ipd lint` (`IPD-Z603`) | Unquoted Mermaid node/edge labels with special characters (`:`, `,`, `?`, `=`), and `- Size assessment: standard` despite two `IPD-Z603` advisories that Step R6 justified keeping unsplit. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Quoted Mermaid labels in both diagrams and set `- Size assessment: exception` with `- Cohesion rationale:` (recommendation strength: `strong`). |

### Decisions

| ID | Question | Chosen | Alternatives considered | Basis | Reversible |
|---|---|---|---|---|---|
| D-9 | How `Run.to_manifest_dict` and `get_hardware` should import `_normalize_console_mode` and `_section` (`PR-017`) | `sys.modules.get("pubrun.capture.console")` + `_preload_mod` in `tracker.py`; module-level `from pubrun.config import _section` in `hardware.py` and `console.py` | Inline `from ... import ...` inside each function | Matches `tracker.py:1445-1458,2474` and prevents `pubrun-hw` from acquiring Python's global import lock under `_run_lock`. | yes |
| D-10 | How to create a real Linux zombie in `tests/test_liveness.py` (`PR-018`) | `subprocess.Popen([sys.executable, "-c", "pass"])` with `finally: proc.wait(timeout=5)` | `os.fork()` + `os._exit(0)` + `os.waitpid` | Produces a real unreaped `Z` child without `os.fork()` deadlock/warning hazards in multithreaded `pytest -p randomly` on Python 3.12-3.14. | yes |
| D-11 | Record `- Size assessment: exception` vs split `25tut-jev33` (`PR-021` / R6) | No split; `- Size assessment: exception` with cohesion rationale | Split into two child plans | Already Order 03 of Set `a1128-edge` (`16mer-gug58`, `56yej-vod44`); 9 of 15 Scope-Paths are tests/docs; every E-item targets one module. | yes |

### Step S6

- Checked: whether Round 3 edits require another full pass. No `E-*` or `V-*` items were added or removed, and neither `- Scope-Paths:` nor `- Item-Dependencies:` changed. Re-read modified sections and ran `aw ipd lint --phase review-finalize --agent` (`outcome: "clean"`, exit `0`). No stale tokens or contradictions remain.

AW-REVIEW: DONE
