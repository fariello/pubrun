# IPD: Crash root-cause diagnostics engine and pubrun show compact banner

- Date: 2026-11-28
- Kind: child
- Concern: Backlog item `89rslf` requires ranked post-hoc crash root-cause diagnostics covering host Out of Memory (OOM), Graphics Processing Unit (GPU) OOM, disk space or quota exhaustion (`ENOSPC`/`EDQUOT`), execution timeouts, signal aborts, and network filesystem input/output wait (`iowait`), plus a compact crash banner in `pubrun show`, without adding a duplicate `diagnose` Command-Line Interface (CLI) verb.
- Scope: Build a Python standard-library-only, read-only crash diagnostics engine in `src/pubrun/report/crash_diag.py` (never imported on the `import pubrun` runtime host path), render a compact crash banner for failed, crashed, or interrupted runs in `src/pubrun/report/diagnostics.py::print_report`, guard host-path import isolation across all six import modes in `tests/test_report_subpackage_integrity.py`, and add comprehensive unit and formatter tests in `tests/test_crash_diag.py`.
- Scope-Paths: src/pubrun/report/crash_diag.py, src/pubrun/report/diagnostics.py, tests/test_crash_diag.py, tests/test_report_subpackage_integrity.py
- Item-Dependencies: none
- Status: to-review
- Short-Description: Build ranked crash root-cause diagnostics engine under pubrun.report.crash_diag and render compact crash banner in pubrun show
- Work-Kind: feature
- Priority: high
- From-Backlog: 89rslf
- Set: wave2-diag
- Order: 1
- Highest E allocated: 04
- Author: Antigravity
- Id: iagh4m

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md` (`.agents/workflows/technical-writing/technical-writing.md` in a legacy-layout install), including requirement 12 (diagrams).

## Workflow history

- 2026-11-28 to-review (aw set): Authored review-ready child plans for Set wave2-diag from backlog item 89rslf
- 2026-11-28 draft (Antigravity): created.

## Goal

Provide a deterministic, read-only crash root-cause analysis engine in `pubrun.report.crash_diag` that ranks concrete failure causes from manifests, lock files, `events.jsonl`, and bounded console log tails without fabricating causes, and surface its top finding as a compact banner in `pubrun show`.

### Crash diagnostic evaluation flow

```mermaid
flowchart TD
    IN["Run directory, manifest, and optional lock data"] --> APP{"Crash diagnosis applicable?"}
    APP -->|"No (healthy completed or live running)"| NA["Return applicable=False, candidates=[]"]
    APP -->|"Yes (failed, crashed, interrupted, non-zero exit, or fatal signal)"| COLLECT["Read bounded log tails, stream events.jsonl, and extract manifest/lock signals"]
    COLLECT --> RULES["Evaluate 6 diagnostic rules (gpu_oom, host_oom, disk_space_or_quota, timeout, signal_abort, network_iowait)"]
    RULES --> MATCH{"Any primary rule matched?"}
    MATCH -->|"Yes"| RANK["Sort candidates deterministically by precedence, confidence, and rule_id"]
    MATCH -->|"No"| FALLBACK{"Unhandled Python exception recorded?"}
    FALLBACK -->|"Yes"| PYEXC["Emit python_exception candidate"]
    FALLBACK -->|"No"| UNK["Emit low-confidence unknown_crash candidate naming missing evidence"]
    PYEXC --> RANK
    UNK --> RANK
    RANK --> OUT["Return crash_diagnosis dict + terse, detail, and compact show banner formatters"]
```

## Detailed Implementation Checklist (TODO)

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: write for a modest executor that cannot hold much in its head. Each E-item is one step (one concern, about one file, executable in one focused pass) and its V-item names each unit it covers with its own check; a plan stays at about 5 E-items and 8 work Scope-Paths, else split it into more child plans (guidance, `IPD-Z603`). Accepted execution states: blocked, failed, pending, performed; terminal gate demands 'performed'.

### Task group 1: Crash root-cause diagnostics engine

- [ ] E-01 Create `src/pubrun/report/crash_diag.py` using only the Python standard library and existing `pubrun.report` / `pubrun.capture.redaction` helpers (report/CLI-only; never imported by `import pubrun`):
  - Define stable constants:
    - `CRASH_DIAG_SCHEMA_VERSION = "1.0"`.
    - `RULE_IDS = ("gpu_oom", "host_oom", "disk_space_or_quota", "timeout", "signal_abort", "network_iowait", "python_exception", "unknown_crash")`.
    - `CONFIDENCE_LEVELS = ("high", "medium", "low")` and `EVIDENCE_BASES = ("observed", "inferred")`.
    - `_MAX_LOG_TAIL_BYTES = 262_144` (256 KiB bounded tail per log file) and `_MAX_EXCERPT_LEN = 200`.
  - Implement bounded, failure-tolerant evidence readers (never raise on missing, unreadable, truncated, or corrupt files):
    - `_read_log_tail(path: Path, max_bytes: int = _MAX_LOG_TAIL_BYTES) -> str`: seek to `max(0, size - max_bytes)` in binary mode, decode as UTF-8 with `errors="replace"`, drop any split leading partial line when truncated, and return the tail text. Inspect `stderr.log`, `stdout.log`, and `console.log` under `run_dir`.
    - `_sanitize_excerpt(text: str) -> str`: strip American National Standards Institute (ANSI) escape sequences and ASCII control characters, collapse whitespace to a single line, apply `pubrun.capture.redaction._redact_value_string_heuristics` (failing safe if unavailable), and cap at `_MAX_EXCERPT_LEN` characters.
    - `_read_event_crash_context(events_path: Path) -> Dict[str, Any]`: stream `events.jsonl` line-by-line in O(1) memory to extract:
      - `active_phase`: the innermost unclosed `phase_start` name if the run died mid-phase, or the last `phase_end` name whose payload carried `"error"`.
      - `phase_error`: optional error class string from that `phase_end` payload.
      - `rss_samples`: bounded deque of the last 8 finite `rss_bytes` / `tree_rss_bytes` values from `resource_sample` events (to detect steep memory climb before abrupt death).
      - `corrupt_lines`: count of malformed JSON Lines (JSONL) records skipped.
  - Implement `is_crash_diagnostic_applicable(manifest: Optional[Dict[str, Any]], *, lock_data: Optional[Dict[str, Any]] = None, run_status: Optional[str] = None) -> bool`:
    - Return `False` when `run_status == "running"`.
    - Return `True` when `run_status in ("failed", "crashed", "interrupted", "broken pipe")`, OR `manifest["status"]["outcome"] in ("failed", "crashed", "interrupted")`, OR `signals.exit_code` is a non-zero integer, OR `signals.exit_exception` is a non-empty string (other than clean `SystemExit(0)` / `SystemExit(None)`), OR `signals.signals_received` contains a lethal or abort signal (`SIGTERM`, `SIGKILL`, `SIGABRT`, `SIGSEGV`, `SIGBUS`, `SIGFPE`, `SIGILL`, `SIGXCPU`, `SIGALRM`, `SIGHUP`, `SIGINT`, `SIGPIPE`), OR `manifest is None and lock_data is not None` (lock-only crashed run).
    - Return `False` for healthy `completed` runs (`exit_code in (None, 0)` and no fatal signal) so successful runs produce zero crash noise.
  - Implement six ranked diagnostic rule evaluators plus two explicit fallback evaluators (every candidate carries `rule_id`, `category`, `confidence`, `evidence_basis`, `summary`, `evidence` list of `{"source", "signal", "detail"}`, and `suggestions` list of concrete actions; never emit fake calibrated probabilities):
    1. **`gpu_oom`** (GPU Out of Memory): match `exit_exception`, `errors.records`, and console log tails against GPU OOM patterns (`CUDA out of memory`, `torch.OutOfMemoryError`, `torch.cuda.OutOfMemoryError`, `HIP out of memory`, `MPS backend out of memory`, `CUDNN_STATUS_ALLOC_FAILED`, `cublas_status_alloc_failed`, `cudaErrorMemoryAllocation`, `cupy.cuda.memory.OutOfMemoryError`, `OOM when allocating tensor`, and `RESOURCE_EXHAUSTED` with GPU/CUDA/XLA/tensor context). Emit `confidence="high"`, `evidence_basis="observed"`, enrich with `hardware.gpus` model and Video Random-Access Memory (VRAM) when present, and rank above generic exceptions and bare `host_oom`.
    2. **`host_oom`** (Host Out of Memory):
       - `high` / `observed`: `MemoryError`, `std::bad_alloc`, `Cannot allocate memory`, kernel `Out of memory: Killed process` / `oom-kill`, or Slurm `Detected .* oom[-_]kill event` / `Exceeded job memory limit` in `exit_exception`, `errors.records`, or console log tails.
       - `high` / `inferred`: abrupt death (`outcome == "crashed"` or `exit_code in (137, -9)` or lock-only crash) corroborated by `peak_rss_bytes` or `peak_tree_rss_bytes` reaching `>= 85%` of `hardware.memory_total_bytes` (or plain `SLURM_MEM_PER_NODE` MiB limit from `manifest.environment.variables`), OR `resources.system_memory.min_available.available_bytes` dropping to `<= 5%` of `total_bytes` (or `<= 256 MiB`).
       - `medium` / `inferred`: abrupt death (`crashed`, `137`, `-9`, or lock-only crash) with `min_available <= 10%` of `total_bytes`, OR `peak_rss` / `peak_tree_rss >= 75%` of host RAM, OR monotonic rising `events.jsonl` RSS samples ending near available RAM.
    3. **`disk_space_or_quota`** (Disk Space / Quota Exhausted): match `ENOSPC`, `Errno 28`, `No space left on device`, `EDQUOT`, `Errno 122`, `Disk quota exceeded`, `Quota exceeded`, and `SQLITE_FULL` in `exit_exception`, `errors.records` (including `capture-error` records when `pubrun` itself failed to write artifacts), and console log tails. Emit `confidence="high"`, `evidence_basis="observed"`, and include recorded `filesystem` mount points (`run_dir`, `output_dir`, `tmpdir`) in suggestions.
    4. **`timeout`** (Execution Timeout / Wall-Time Limit):
       - `high` / `observed`: Slurm/PBS/LSF wall-time messages (`DUE TO TIME LIMIT`, `TIME LIMIT`, `job killed: walltime`, `TERM_RUNLIMIT`), `TimeoutError` / `TimeoutExpired` in `exit_exception` / `errors.records` / logs, exit code `124` (GNU `timeout`), `SIGXCPU` (signal `24` or exit code `152` / `-24`), or `SIGALRM` (signal `14` or exit code `142` / `-14`).
       - `medium` / `inferred`: `SIGUSR1` or `SIGUSR2` followed by `SIGTERM` in `signals.signals_received`, or `SIGTERM` received inside a detected Slurm allocation (`manifest.scheduler.kind == "slurm"`).
    5. **`signal_abort`** (Signal / Native Abort):
       - `high` / `observed`: fatal native crash signals or exit codes (`SIGSEGV` `11`/`139`/`-11`, `SIGABRT` `6`/`134`/`-6`, `SIGBUS` `7`/`135`/`-7`, `SIGFPE` `8`/`136`/`-8`, `SIGILL` `4`/`132`/`-4`) or console log crash messages (`Segmentation fault`, `Fatal Python error: Segmentation fault`, `Bus error`, `Aborted`, `double free`, `corrupted size`, `Assertion .* failed`).
       - `high` / `observed`: caught termination or interruption signals in `signals.signals_received` or exit codes (`SIGTERM` `15`/`143`/`-15`, `SIGINT` `2`/`130`/`-2`, `SIGHUP` `1`/`129`/`-1`, `SIGPIPE` `13`/`141`/`-13`), or `SIGKILL` (`9`/`137`/`-9`) when not already explained by higher-priority `host_oom` or `timeout` (or ranked below them as secondary evidence).
       - `medium` / `observed`: any child record in `manifest.subprocesses` with fatal signal exit code (`< 0` or in `{132, 134, 135, 136, 137, 139}`), naming `argv[0]` explicitly as a child subprocess crash.
    6. **`network_iowait`** (Network Filesystem / I/O Wait):
       - `high` / `observed`: network filesystem errors in `exit_exception`, `errors.records`, or console logs (`Stale file handle`, `Errno 116`, `ESTALE`, `NFS server .* not responding`, `Transport endpoint is not connected`, or `Input/output error` / `Errno 5` when a recorded mount has `is_network == True`).
       - `medium` / `inferred`: `resources.system_iowait_pct.max >= 20.0` (or `last >= 20.0`) paired with at least one network mount (`filesystem.*.is_network == True`) or `git.capture_state.status == "timeout"`.
       - `low` / `inferred`: `resources.system_iowait_pct.max >= 25.0` alone without network mount markers.
       - Every `network_iowait` finding relying on `system_iowait_pct` MUST state explicitly that `system_iowait_pct` is a node-wide counter and indicative only (never claiming certainty that this process caused the wait).
    7. **Fallbacks** (only when none of the six primary rules matched):
       - `python_exception` (`high` / `observed`): unhandled Python exception recorded in `signals.exit_exception` or `errors.records` (`kind == "exception"`), quoting the bounded, redacted exception summary.
       - `unknown_crash` (`low` / `inferred`): abrupt crash with insufficient telemetry; list missing evidence explicitly (for example console capture disabled, no resource samples, no finalized manifest) and recommend enabling `[console].capture_mode = "standard"` or `import pubrun.full`.
  - Implement `diagnose_run(run_dir: Optional[Union[str, Path]], manifest: Optional[Dict[str, Any]] = None, *, lock_data: Optional[Dict[str, Any]] = None, run_status: Optional[str] = None) -> Dict[str, Any]`:
    - Return a JSON-serializable dict with keys: `schema_version`, `applicable`, `status` (`"diagnosed"` | `"inconclusive"` | `"not_applicable"`), `active_phase`, `top_cause` (first candidate or `None`), `candidates` (ranked list with 1-based `rank`), `evidence_sources_checked`, and `missing_evidence`.
    - Sort candidates deterministically by `(-internal_rank_score, confidence_order, rule_id)` and assign 1-based `rank`. Never raise on malformed inputs.
  - Implement pure text formatters honoring `use_color` and `NO_COLOR`, never emitting ANSI `DIM` (`\033[2m`), with authoritative ASCII textual badges (`[CRASH ]`, `[HIGH]`, `[MEDIUM]`, `[LOW]`):
    - `format_crash_diagnosis_terse(diagnosis: Dict[str, Any], *, use_color: bool = False) -> str`
    - `format_crash_diagnosis_detail(diagnosis: Dict[str, Any], *, use_color: bool = False) -> str`
    - `format_crash_banner(diagnosis: Dict[str, Any], *, run_ref: Optional[str] = None, use_color: bool = False) -> str` (compact 2-to-3-line banner for `pubrun show`, naming the top cause, confidence badge, active phase when present, and `pubrun inspect <run_ref> -v` hint; returns `""` when `applicable` is `False`).
  - Depends on: none
  - Expected outcome: `src/pubrun/report/crash_diag.py` implements all six ranked crash rules, both fallbacks, bounded O(1)-memory readers, redaction/sanitization of evidence excerpts, and terse/detail/banner formatters with zero non-stdlib dependencies.
  - Execution state: pending

### Task group 2: Compact crash banner in `pubrun show`

- [ ] E-02 Integrate the compact crash banner into `src/pubrun/report/diagnostics.py::print_report`:
  - After hydrating the manifest and printing any header warnings (and ONLY when `section is None`, never for `logs`, `env`, or `packages` extracts), lazily import `diagnose_run` and `format_crash_banner` from `pubrun.report.crash_diag` inside a defensive `try/except` block.
  - Call `diagnose_run(Path(manifest_path).parent, manifest)`. When `diagnosis.get("applicable")` is `True`, format the compact banner with `run_ref = run.get("run_id") or Path(manifest_path).parent.name` and `use_color = use_color`, and print it to `stream` immediately before `--- Basic Information ---`.
  - Leave output for healthy `completed` runs and for all `section in SHOW_SECTIONS` extracts byte-for-byte unchanged.
  - Depends on: E-01
  - Expected outcome: `print_report` prints a compact, accessible crash diagnosis banner on failed, crashed, or interrupted runs and emits zero extra lines on completed runs or section extracts.
  - Execution state: pending

### Task group 3: Subpackage isolation guard and unit test suite

- [ ] E-03 Update `tests/test_report_subpackage_integrity.py` to add `"crash_diag"` to `_REPORT_SUBMODULES` and `"pubrun.report.crash_diag"` to `_REPORT_ONLY_MODULES`, ensuring all six import modes (`auto`, `noauto`, `full`, `nopatch`, `noconsole`, `minimal`) verify that `import pubrun.<mode>` never loads `pubrun.report.crash_diag` and never shadows the `pubrun.report` subpackage.
  - Depends on: E-01
  - Expected outcome: `tests/test_report_subpackage_integrity.py` passes across all six import modes with `crash_diag` guarded.
  - Execution state: pending

- [ ] E-04 Create `tests/test_crash_diag.py` exercising observable behavior of `pubrun.report.crash_diag` and `pubrun.report.diagnostics.print_report`:
  - Test all six primary diagnostic rules with realistic manifests, `events.jsonl`, and console log fixtures:
    - `gpu_oom` (CUDA, PyTorch `OutOfMemoryError`, XLA `RESOURCE_EXHAUSTED`, VRAM enrichment, and precedence over generic Python exception).
    - `host_oom` (`MemoryError`, Slurm `oom-kill` log, exit code `137` + `peak_rss_bytes` >= 85% host RAM, `system_memory.min_available` <= 5%, and rising `events.jsonl` RSS trajectory).
    - `disk_space_or_quota` (`ENOSPC` / `Errno 28`, `EDQUOT` / `Errno 122`, and `errors.records` `capture-error` ENOSPC).
    - `timeout` (Slurm `DUE TO TIME LIMIT`, `TimeoutError`, exit code `124`, `SIGXCPU`/`152`, `SIGALRM`/`142`, and Slurm `SIGUSR1`+`SIGTERM` sequence).
    - `signal_abort` (`SIGSEGV`/`139`, `SIGABRT`/`134`, `SIGBUS`/`135`, `SIGTERM`/`143`, native crash log text, and child subprocess fatal signal attribution).
    - `network_iowait` (`ESTALE` / `Stale file handle` on NFS, high `system_iowait_pct.max` with `is_network=True`, high `system_iowait_pct.max` alone, asserting the node-wide / indicative-only honesty wording is present).
  - Test deterministic ranking precedence when multiple signals coexist (for example GPU OOM + `exit_code=1`; host OOM + `exit_code=137` outranking bare `signal_abort`).
  - Test fallback rules (`python_exception` for `ValueError` and `unknown_crash` for an empty crashed run listing missing evidence).
  - Test lock-only crashed runs (`manifest=None`, `lock_data={...}`, `events.jsonl` with unclosed `phase_start`, and `stderr.log`).
  - Test bounded tail reads on a synthetic multi-megabyte `stderr.log` (> 1 MiB) where the crash signature appears at the tail, and verify secret/ANSI redaction in returned evidence excerpts (no raw API keys or ANSI escape codes leak into excerpts).
  - Test non-applicability on healthy `completed` runs and live `running` runs.
  - Test `print_report` compact banner rendering: present on failed/crashed runs (both `--basic`, `--standard`, `--deep`), absent on healthy `completed` runs, absent on `section="logs"|"env"|"packages"`, honors `NO_COLOR`, and emits zero ANSI `DIM` (`\033[2m`).
  - Depends on: E-01, E-02
  - Expected outcome: All tests in `tests/test_crash_diag.py` pass with exit `0`.
  - Execution state: pending

## Project conventions discovered (Step 0)

- `src/pubrun/report/reproducibility.py` and `src/pubrun/report/checks.py` establish the CLI/report-only module contract: stdlib-only, read-only, never raise on malformed inputs, never imported by `import pubrun`, and never emit unexplained numerical scores.
- `tests/test_report_subpackage_integrity.py` lists every report-only module in `_REPORT_ONLY_MODULES` and every public submodule in `_REPORT_SUBMODULES`, verifying isolation across all six import modes in fresh subprocesses.
- `src/pubrun/report/diagnostics.py::print_report` handles `SHOW_SECTIONS = ("logs", "env", "packages")` before rendering the full report header and `--- Basic Information ---`, uses `Colors` without `Colors.DIM`, and respects `NO_COLOR` via `_has_color(stream)`.
- `src/pubrun/capture/system_metrics.py` and `src/pubrun/report/diagnostics.py::print_resources_report` explicitly label `resources.system_iowait_pct` as node-wide and indicative only.
- `src/pubrun/capture/redaction.py::_redact_value_string_heuristics` provides stdlib heuristic scrubbing for secrets in free-text strings.

## Findings

| ID | Concerns | Severity | Remediation Risk | Persona | Summary |
|---|---|---|---|---|---|
| `DIAG-01` | modularity; host-isolation | High | Low (`new-module`) | Architect | Keeping crash diagnostic rules in a dedicated report-only module `src/pubrun/report/crash_diag.py` avoids bloating `diagnostics.py` or `reproducibility.py` and guarantees zero import cost on the `import pubrun` host path. |
| `DIAG-02` | honesty; signal-quality | Medium | Low (`rule-design`) | Skeptic | `resources.system_iowait_pct` is node-wide and `SIGKILL` (`137`) can stem from OOM, wall-time, or manual kills; rules must separate `observed` vs `inferred` evidence bases and preserve explicit node-wide caveats rather than overclaiming causation. |
| `DIAG-03` | memory-safety; security | Medium | Low (`bounded-io`) | Red-Teamer | Console logs can be gigabytes long and may contain ANSI escapes or secrets; tail reads must be byte-bounded (256 KiB) and excerpts must be ANSI-stripped, length-capped, and redacted. |

## Proposed changes (ordered, validatable)

1. `E-01` (`src/pubrun/report/crash_diag.py`): Implement the stdlib-only crash diagnostics engine, bounded log/event readers, six ranked diagnostic rule families plus two fallbacks, and terse/detail/banner formatters.
2. `E-02` (`src/pubrun/report/diagnostics.py`): Wire the compact crash banner into `print_report` for failed/crashed/interrupted full reports while leaving completed runs and section extracts unchanged.
3. `E-03` (`tests/test_report_subpackage_integrity.py`): Guard `pubrun.report.crash_diag` in `_REPORT_SUBMODULES` and `_REPORT_ONLY_MODULES`.
4. `E-04` (`tests/test_crash_diag.py`): Add comprehensive behavioral unit and `print_report` banner tests.

## Deferred / out of scope (with reason)

- Wiring `crash_diagnosis` and `--last-failed` into `pubrun inspect` and lock-only crash banner rendering in `pubrun.__main__::_run_report` is handled by child `bq9ba7` (Order 03) to keep Scope-Paths disjoint and plans right-sized.
  - Carrier: bq9ba7
- Consuming an out-of-band `reconciliation.json` sidecar (from `pubrun status --reconcile`) is tracked separately by backlog item `iq836y`.
  - Carrier: iq836y
- Adding a separate `pubrun diagnose` subcommand is explicitly excluded by backlog item `89rslf`.
  - Carrier-Declined: Backlog item `89rslf` specifies folding crash diagnostics into `pubrun inspect` and `pubrun show` rather than adding a duplicate `diagnose` verb.

## Scope check

- Over-scope: none. Every listed file directly builds, surfaces, or verifies the crash diagnostics engine and `print_report` compact banner required by backlog item `89rslf`.
- Under-scope: none for Order 01. CLI integration (`inspect --last-failed`, `inspect` JSON/text wiring, lock-only `show` banner), diff extensions, documentation sync, and whole-Set verification are assigned to sibling children `9e14zx` (Order 02) and `bq9ba7` (Order 03).

## Required tests / validation

1. `python3 -m pytest tests/test_crash_diag.py tests/test_report_subpackage_integrity.py tests/test_show_sections.py tests/test_diagnostics_seams.py -v`
2. `python3 -m mypy src/pubrun/report/crash_diag.py src/pubrun/report/diagnostics.py`

## Spec / documentation sync

N/A for Order 01. User-facing and technical documentation (`docs/cli.md`, `docs/architecture.md`, `docs/functional_spec.md`, `README.md`) is synchronized once CLI integration lands in child `bq9ba7` (Order 03).

## Open questions

None. All manifest fields (`signals`, `errors`, `resources`, `hardware`, `filesystem`, `scheduler`, `subprocesses`), event record shapes (`phase_start`, `phase_end`, `resource_sample`), and `print_report` display conventions are verified directly in `schemas/manifest.schema.json`, `src/pubrun/core.py`, `src/pubrun/capture/resources.py`, and `src/pubrun/report/diagnostics.py`.

## Validation and cross-check (verify before reporting done)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'. Runtime-demonstration reachability rule: for each `V-*` item demanding the software be observed acting (such as a run, a dispatch, or a transition)—as distinct from items demanding a diff, a file's content, or a test result, which are reachable by construction—name the code path that produces the observation or the sibling `E-*` that creates it, else the demand is UNDER-SCOPE.

- [ ] V-01 validates E-01
  - Required evidence: Pasted `python3 -m pytest tests/test_crash_diag.py -v` output confirming all six primary rules (`gpu_oom`, `host_oom`, `disk_space_or_quota`, `timeout`, `signal_abort`, `network_iowait`), both fallbacks, ranking precedence, lock-only runs, bounded tail reads, redaction, and non-applicability pass, plus pasted `python3 -m mypy src/pubrun/report/crash_diag.py` output with 0 errors.
  - Observed evidence:
  - Result: pending

- [ ] V-02 validates E-02
  - Required evidence: Pasted `python3 -m pytest tests/test_crash_diag.py tests/test_show_sections.py tests/test_diagnostics_seams.py -v` output confirming `print_report` renders the compact crash banner on failed/crashed runs without `Colors.DIM` and emits zero crash banner lines on completed runs or `logs`/`env`/`packages` section extracts, plus pasted `python3 -m mypy src/pubrun/report/diagnostics.py` output with 0 errors.
  - Observed evidence:
  - Result: pending

- [ ] V-03 validates E-03
  - Required evidence: Pasted `python3 -m pytest tests/test_report_subpackage_integrity.py -v` output confirming all six import modes pass with `pubrun.report.crash_diag` unimported on the host path and `pubrun.report` callable and intact.
  - Observed evidence:
  - Result: pending

- [ ] V-04 validates E-04
  - Required evidence: Pasted `python3 -m pytest tests/test_crash_diag.py -v` summary showing zero failures and zero skips across all unit, edge-case, redaction, and banner tests.
  - Observed evidence:
  - Result: pending

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

Execution contract (applies once approved by a human):
1. **Open questions gate:** All open questions are resolved (zero open questions).
2. **Scope fence:** Modify only the four paths listed in `Scope-Paths` (`src/pubrun/report/crash_diag.py`, `src/pubrun/report/diagnostics.py`, `tests/test_crash_diag.py`, `tests/test_report_subpackage_integrity.py`). Do not expand scope; if additional edits appear necessary, STOP and report.
3. **Honesty rule:** Paste actual command outputs in every `V-*` `Observed evidence:` field. Never claim tests or type checks passed without running them.
4. **Path-scoped commits:** Commit only this plan's changed files via `aw commit iagh4m -- <paths>`. Never use `git add -A`, never commit unrelated files, and never push.
5. **Lifecycle transition:** After all `E-*` items are `performed`, all `V-*` items are `pass`, and `aw ipd lint --phase pre-transition` passes, finalize the plan through `aw ipd finalize iagh4m` (or report completed work and evidence so the runner finalizes the transition in a managed lane).
