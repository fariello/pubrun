# IPD: Crash root-cause diagnostics engine and pubrun show compact banner

- Date: 2026-11-28
- Kind: child
- Concern: Backlog item `89rslf` requires ranked post-hoc crash root-cause diagnostics covering host Out of Memory (OOM), Graphics Processing Unit (GPU) OOM, disk space or quota exhaustion (`ENOSPC`/`EDQUOT`), execution timeouts, signal aborts, and network filesystem input/output wait (`iowait`), plus a compact crash banner in `pubrun show`, without adding a duplicate `diagnose` Command-Line Interface (CLI) verb.
- Scope: Build a Python standard-library-only, read-only crash diagnostics engine in `src/pubrun/report/crash_diag.py` (never imported on the `import pubrun` runtime host path), render a compact crash banner for failed, crashed, or interrupted runs in `src/pubrun/report/diagnostics.py::print_report`, guard host-path import isolation across all six import modes in `tests/test_report_subpackage_integrity.py`, and add comprehensive unit and formatter tests in `tests/test_crash_diag.py`.
- Scope-Paths: src/pubrun/report/crash_diag.py, src/pubrun/report/diagnostics.py, tests/test_crash_diag.py, tests/test_report_subpackage_integrity.py
- Item-Dependencies: none
- Status: executed
- Readiness: go-pending-approval
- Review-Depth: complex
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

- 2026-11-29 executed (aw agy run model=Gemini-4-Neon-High): aw agy run self-finalize: iagh4m verified (set wave2-diag, attempt 1).
- 2026-11-28 approved (aw set): status set to approved
- 2026-11-28 /plan-review (Antigravity): APPROVE WITH REVISIONS APPLIED; PR-001, PR-002, PR-003, PR-004, PR-005, PR-006
- 2026-11-28 to-review (aw set): Authored review-ready child plans for Set wave2-diag from backlog item 89rslf
- 2026-11-28 draft (Antigravity): created.

## Goal

Provide a deterministic, read-only crash root-cause analysis engine in `pubrun.report.crash_diag` that ranks concrete failure causes from manifests, lock files, `events.jsonl`, and bounded console log tails without fabricating causes, and surface its top finding as a compact banner in `pubrun show`.

### Crash diagnostic evaluation flow

```mermaid
flowchart TD
    IN["Run directory, manifest, and optional lock data"] --> APP{"Crash diagnosis applicable?"}
    APP -->|"No (healthy completed, ghost, live running, or unverified remote running)"| NA["Return applicable=False, status='not_applicable', candidates=[]"]
    APP -->|"Yes (failed, crashed, dead-PID running, interrupted, broken pipe, non-zero exit, fatal signal, or dead lock-only)"| COLLECT["Read bounded regular-file log tails, stream events.jsonl, and extract manifest/lock signals"]
    COLLECT --> RULES["Evaluate 6 primary diagnostic rules (gpu_oom, host_oom, disk_space_or_quota, timeout, signal_abort, network_iowait)"]
    RULES --> MATCH{"Any primary rule matched?"}
    MATCH -->|"Yes"| RANK["Sort primary candidates by explicit precedence, confidence, and rule_id; status='diagnosed'"]
    MATCH -->|"No"| FALLBACK{"Unhandled Python exception recorded?"}
    FALLBACK -->|"Yes"| PYEXC["Emit python_exception candidate; status='diagnosed'"]
    FALLBACK -->|"No"| UNK["Emit low-confidence unknown_crash candidate naming missing evidence; status='inconclusive'"]
    RANK --> OUT["Return RFC 8259 JSON-safe crash_diagnosis dict + ASCII-safe terse, detail, and compact show banner formatters"]
    PYEXC --> OUT
    UNK --> OUT
```

## Detailed Implementation Checklist (TODO)

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: write for a modest executor that cannot hold much in its head. Each E-item is one step (one concern, about one file, executable in one focused pass) and its V-item names each unit it covers with its own check; a plan stays at about 5 E-items and 8 work Scope-Paths, else split it into more child plans (guidance, `IPD-Z603`). Accepted execution states: blocked, failed, pending, performed; terminal gate demands 'performed'.

### Task group 1: Crash root-cause diagnostics engine

- [x] E-01 Create `src/pubrun/report/crash_diag.py` using only the Python standard library and existing `pubrun.report` / `pubrun.capture.redaction` / `pubrun.capture.liveness` helpers (report/CLI-only; never imported by `import pubrun`):
  - Define stable constants:
    - `CRASH_DIAG_SCHEMA_VERSION = "1.0"`.
    - `RULE_IDS = ("gpu_oom", "host_oom", "disk_space_or_quota", "timeout", "signal_abort", "network_iowait", "python_exception", "unknown_crash")`.
    - `CONFIDENCE_LEVELS = ("high", "medium", "low")` and `EVIDENCE_BASES = ("observed", "inferred")`.
    - `_MAX_LOG_TAIL_BYTES = 262_144` (256 kibibytes (KiB) bounded tail per log file), `_MAX_EXCERPT_LEN = 200`, `_MAX_PHASE_STACK_DEPTH = 256`, and `_MAX_EVENT_LINE_BYTES = 262_144`.
  - Implement bounded, failure-tolerant evidence readers (never raise on missing, unreadable, truncated, symlinked, non-regular, or corrupt files):
    - `_read_log_tail(path: Path, max_bytes: int = _MAX_LOG_TAIL_BYTES) -> str`: verify via `lstat` that `path` is not a symlink and is a regular file (`stat.S_ISREG`), seek to `max(0, size - max_bytes)` in binary mode, decode as UTF-8 with `errors="replace"`, drop any split leading partial line when truncated, and return the tail text. Inspect `stderr.log`, `stdout.log`, and `console.log` under `run_dir`.
    - `_sanitize_excerpt(text: str) -> str`: strip full American National Standards Institute (ANSI) escape sequences (CSI, OSC, and 2-byte ESC sequences, matching `src/pubrun/report/diagnostics.py::_ANSI_ESCAPE_RE`) and American Standard Code for Information Interchange (ASCII) C0/DEL control characters, collapse whitespace to a single line, apply `pubrun.capture.redaction._redact_diagnostic_message` (redacting `key=val`, `key: val`, `--flag val`, URIs, `sk-...`, and Bearer tokens, failing safe if unavailable), and cap at `_MAX_EXCERPT_LEN` characters. Apply `_sanitize_excerpt` (or ANSI/control stripping) to all untrusted strings placed in `evidence[*].detail`, `summary`, `active_phase`, `suggestions`, and `run_ref`.
    - `_read_event_crash_context(events_path: Path) -> Dict[str, Any]`: verify via `lstat` that `events_path` is a non-symlink regular file, then stream `events.jsonl` line-by-line in O(1) memory (skipping lines exceeding `_MAX_EVENT_LINE_BYTES` as corrupt) to extract:
      - `active_phase`: the innermost unclosed `phase_start` name (maintaining a bounded open-phase stack capped at `_MAX_PHASE_STACK_DEPTH`) if the run died mid-phase, or the last `phase_end` name whose payload carried `"error"`.
      - `phase_error`: optional error class string from that `phase_end` payload.
      - `rss_samples`: bounded deque of the last 8 positive finite Resident Set Size (RSS) values (`max(rss_bytes, tree_rss_bytes)` per `resource_sample` event, ignoring `0`, negative, `bool`, `NaN`, or `Inf` polls) to detect steep memory climb before abrupt death.
      - `corrupt_lines`: count of malformed or oversized JSON Lines (JSONL) records skipped.
  - Implement `is_crash_diagnostic_applicable(manifest: Optional[Dict[str, Any]], *, lock_data: Optional[Dict[str, Any]] = None, run_status: Optional[str] = None) -> bool`:
    - Return `False` when `run_status in ("running", "ghost")`.
    - Return `True` when `run_status in ("failed", "crashed", "interrupted", "broken pipe")`.
    - Inspect `manifest["status"]["outcome"]`, `signals.exit_code` (falling back to `status.exit_code`), `signals.exit_exception`, `signals.signals_received` (falling back to `status.signal`), rejecting `bool` on all integer checks (`isinstance(v, int) and not isinstance(v, bool)`):
      - Return `True` when `outcome in ("failed", "crashed", "interrupted")`, OR exit code is a non-zero integer, OR `exit_exception` is a non-empty string (other than clean `"SystemExit(0)"` / `"SystemExit(None)"`), OR a lethal/abort/interrupt signal is recorded (`SIGTERM`, `SIGKILL`, `SIGABRT`, `SIGSEGV`, `SIGBUS`, `SIGFPE`, `SIGILL`, `SIGXCPU`, `SIGALRM`, `SIGHUP`, `SIGINT`, `SIGPIPE`, `SIGBREAK`).
      - **Unfinalized startup manifest (`outcome == "running"`) and lock-only runs (`manifest is None and lock_data is not None`) when `run_status is None`:** check local Process Identifier (PID) liveness via `pubrun.capture.liveness.is_same_process` and `get_hostname()` (matching `src/pubrun/status.py:737-755`). For an unfinalized startup manifest with `outcome == "running"`, return `True` (and classify as abrupt death for `host_oom` inference) ONLY when `process.pid` is a positive integer, `host.hostname` is absent or matches the local host, and `is_same_process(...)` returns `False`; return `False` when the process is still alive, `pid` is absent, or `host.hostname` is a different host. For a lock-only run (`manifest is None and lock_data is not None`), return `False` if a local PID in `lock_data` is verified alive via `is_same_process(...)`; otherwise return `True`.
    - Return `False` for healthy `completed` or `ghost` runs (`exit_code in (None, 0)` and no fatal/interrupt signal) so successful runs produce zero crash noise.
  - Implement six ranked primary diagnostic rule evaluators plus two explicit fallback evaluators (every candidate carries `rule_id`, `category`, `confidence`, `evidence_basis`, `summary`, `evidence` list of `{"source", "signal", "detail"}`, and `suggestions` list of concrete actions; never emit fake calibrated probabilities). Scan `signals.exit_exception`, `errors.records[*]` (`type`, `message`, and `traceback`), and bounded console log tails consistently across rules:
    1. **`gpu_oom`** (GPU Out of Memory): match `exit_exception`, `errors.records`, and console log tails against GPU OOM patterns (`CUDA out of memory`, `torch.OutOfMemoryError`, `torch.cuda.OutOfMemoryError`, `HIP out of memory`, `MPS backend out of memory`, `CUDNN_STATUS_ALLOC_FAILED`, `cublas_status_alloc_failed`, `cudaErrorMemoryAllocation`, `cupy.cuda.memory.OutOfMemoryError`, `OOM when allocating tensor`, and `RESOURCE_EXHAUSTED` with GPU/CUDA/XLA/tensor context). Emit `confidence="high"`, `evidence_basis="observed"`, enrich with `hardware.gpus` model and Video Random-Access Memory (VRAM) (guarding positive finite `memory_total_bytes`) when present, and rank above generic exceptions and bare `host_oom`.
    2. **`host_oom`** (Host Out of Memory): define abrupt death as `outcome == "crashed"`, `run_status == "crashed"`, dead-PID `outcome == "running"`, `exit_code in (137, -9)`, or lock-only crash, and derive the memory ceiling as the smaller positive finite value of `hardware.memory_total_bytes` and plain `SLURM_MEM_PER_NODE` from `manifest.environment.variables` (parsing integer mebibytes (MiB) or optional `K`/`M`/`G`/`T` suffix; ignoring `<= 0` or malformed values):
       - `high` / `observed`: `MemoryError`, `std::bad_alloc`, `Cannot allocate memory`, kernel `Out of memory: Killed process` / `oom-kill`, or Slurm `Detected .* oom[-_]kill event` / `Exceeded job memory limit` in `exit_exception`, `errors.records`, or console log tails.
       - `high` / `inferred`: abrupt death corroborated by `peak_rss_bytes` or `peak_tree_rss_bytes` reaching `>= 85%` of the memory ceiling, OR `resources.system_memory.min_available.available_bytes` dropping to `<= 5%` of positive finite `total_bytes` (or `<= 256 MiB`).
       - `medium` / `inferred`: abrupt death with `min_available <= 10%` of positive finite `total_bytes`, OR `peak_rss` / `peak_tree_rss >= 75%` of the memory ceiling, OR a rising `events.jsonl` RSS trajectory (`len(rss_samples) >= 3`, non-decreasing across the tail, `rss_samples[-1] >= 1.25 * rss_samples[0]`, AND `rss_samples[-1] >= 70%` of the known memory ceiling).
    3. **`disk_space_or_quota`** (Disk Space / Quota Exhausted): match `ENOSPC`, `Errno 28`, `No space left on device`, `EDQUOT`, `Errno 122`, `Disk quota exceeded`, `Quota exceeded`, and `SQLITE_FULL` in `exit_exception`, `errors.records` (including `capture-error` records when `pubrun` itself failed to write artifacts), and console log tails. Emit `confidence="high"`, `evidence_basis="observed"`, and include recorded `filesystem` mount points (`run_dir`, `output_dir`, `tmpdir`) in suggestions.
    4. **`timeout`** (Execution Timeout / Wall-Time Limit): read scheduler metadata from `manifest.scheduler` or `lock_data.get("scheduler")`:
       - `high` / `observed`: Slurm, Portable Batch System (PBS), or Load Sharing Facility (LSF) wall-time messages (`DUE TO TIME LIMIT`, `TIME LIMIT`, `job killed: walltime`, `TERM_RUNLIMIT`), `TimeoutError` / `TimeoutExpired` in `exit_exception` / `errors.records` / logs, exit code `124` (GNU `timeout`), `SIGXCPU` (signal `24` or exit code `152` / `-24`), or `SIGALRM` (signal `14` or exit code `142` / `-14`).
       - `medium` / `inferred`: `SIGUSR1` or `SIGUSR2` preceding `SIGTERM` in `signals.signals_received`, or `SIGTERM` received inside a detected Slurm allocation (`scheduler.kind == "slurm"`).
    5. **`signal_abort`** (Signal / Native Abort):
       - `high` / `observed` (native crash tier): fatal native crash signals or exit codes (`SIGSEGV` `11`/`139`/`-11`, `SIGABRT` `6`/`134`/`-6`, `SIGBUS` `7`/`135`/`-7`, `SIGFPE` `8`/`136`/`-8`, `SIGILL` `4`/`132`/`-4`) or console log crash messages (`Segmentation fault`, `Fatal Python error: Segmentation fault`, `Bus error`, `Aborted`, `double free`, `corrupted size`, `Assertion .* failed`).
       - `high` / `observed` (termination/interrupt tier): caught termination or interruption signals in `signals.signals_received` / `status.signal` or exit codes (`SIGTERM` `15`/`143`/`-15`, `SIGINT` `2`/`130`/`-2`, `SIGHUP` `1`/`129`/`-1`, `SIGPIPE` `13`/`141`/`-13` with a downstream-pipe summary, `SIGBREAK` on Windows), or `SIGKILL` (`9`/`137`/`-9`) ranked below any corroborated `host_oom` or `timeout` finding.
       - `medium` / `observed` (subprocess tier): any child record in `manifest.subprocesses` with fatal signal exit code (`< 0` or in `{132, 134, 135, 136, 137, 139}`), naming sanitized `argv[0]` explicitly as a child subprocess crash.
    6. **`network_iowait`** (Network Filesystem / I/O Wait):
       - `high` / `observed`: Network File System (NFS) or network filesystem errors in `exit_exception`, `errors.records` (including `capture-error`), or console logs (`Stale file handle`, `Errno 116`, `ESTALE`, `NFS server .* not responding`, `Transport endpoint is not connected`, or `Input/output error` / `Errno 5` when a recorded mount has `is_network == True`).
       - `medium` / `inferred`: finite `resources.system_iowait_pct.max >= 20.0` (or `last >= 20.0`) paired with at least one network mount (`filesystem.*.is_network == True`) or `git.capture_state.status == "timeout"`.
       - `low` / `inferred`: finite `resources.system_iowait_pct.max >= 25.0` (or `last >= 25.0`) alone without network mount markers.
       - Every `network_iowait` finding relying on `system_iowait_pct` MUST state explicitly that `system_iowait_pct` is a node-wide counter and indicative only (never claiming certainty that this process caused the wait).
    7. **Fallbacks** (evaluated ONLY when none of the six primary rules matched):
       - `python_exception` (`high` / `observed`): unhandled Python exception recorded in `signals.exit_exception` or `errors.records` (strictly `kind == "exception"`, excluding `capture-error` records), quoting the bounded, redacted exception summary.
       - `unknown_crash` (`low` / `inferred`): abrupt crash with insufficient telemetry; list missing evidence explicitly (for example console capture disabled, no resource samples, no finalized manifest) and recommend enabling `[console].capture_mode = "standard"` or `import pubrun.full`.
  - Implement `diagnose_run(run_dir: Optional[Union[str, Path]], manifest: Optional[Dict[str, Any]] = None, *, lock_data: Optional[Dict[str, Any]] = None, run_status: Optional[str] = None) -> Dict[str, Any]`:
    - Return a strictly Request for Comments (RFC) 8259 JSON-serializable dict (no `NaN`/`Inf` floats, `Path` objects, or non-JSON types) with keys: `schema_version`, `applicable`, `status` (`"not_applicable"` when `applicable is False`; `"inconclusive"` when the only candidate is `unknown_crash`; `"diagnosed"` when any primary rule or `python_exception` matched), `active_phase`, `top_cause` (first candidate or `None`), `candidates` (ranked list with 1-based `rank`), `evidence_sources_checked`, and `missing_evidence`.
    - Sort candidates deterministically by `(-internal_rank_score, confidence_order, rule_id)` and assign 1-based `rank`, using explicit precedence tiers so specific root causes outrank generic termination signals: `gpu_oom` (observed) > `host_oom` (observed) >= `disk_space_or_quota` (observed) >= `timeout` (observed) > `host_oom` (inferred high) > `signal_abort` (native crash) > `host_oom` (inferred medium) > `timeout` (inferred medium) > `network_iowait` (observed) > `signal_abort` (termination/interrupt including `SIGKILL`/`SIGTERM`/`SIGPIPE`) > `signal_abort` (child subprocess) > `network_iowait` (inferred medium/low) > `python_exception` > `unknown_crash`. Never raise on malformed inputs.
  - Implement pure ASCII-safe text formatters honoring `use_color` and `NO_COLOR` (consistent with `src/pubrun/report/output.py::get_color_mode()` so `NO_COLOR` suppresses ANSI color unless `get_color_mode() == "always"`), never emitting ANSI `DIM` (`\033[2m`), with authoritative ASCII textual badges (`[CRASH ]`, `[HIGH]`, `[MEDIUM]`, `[LOW]`):
    - `format_crash_diagnosis_terse(diagnosis: Dict[str, Any], *, use_color: bool = False) -> str`
    - `format_crash_diagnosis_detail(diagnosis: Dict[str, Any], *, use_color: bool = False) -> str`
    - `format_crash_banner(diagnosis: Dict[str, Any], *, run_ref: Optional[str] = None, use_color: bool = False) -> str` (compact 2-to-3-line ASCII-safe banner for `pubrun show`, naming the top cause, confidence badge, active phase when present, and sanitized `pubrun inspect <run_ref> -v` hint; returns `""` when `applicable` is `False`).
  - Depends on: none
  - Expected outcome: `src/pubrun/report/crash_diag.py` implements all six ranked crash rules, both fallbacks, dead-PID unfinalized manifest handling, bounded O(1)-memory regular-file readers, diagnostic-level redaction/sanitization of evidence excerpts, strict RFC 8259 JSON-safe output, and ASCII-safe terse/detail/banner formatters with zero non-stdlib dependencies.
  - Execution state: performed

### Task group 2: Compact crash banner in `pubrun show`

- [x] E-02 Integrate the compact crash banner into `src/pubrun/report/diagnostics.py::print_report`:
  - After hydrating the manifest and printing any header warnings (and ONLY when `section is None`, never for `logs`, `env`, or `packages` extracts), resolve `run = _as_dict(manifest.get("run"))` BEFORE the banner block (currently assigned at line 784 after `--- Basic Information ---`, so moving it above avoids an `UnboundLocalError` inside the defensive `try/except`), then lazily import `diagnose_run` and `format_crash_banner` from `pubrun.report.crash_diag` inside a defensive `try/except` block.
  - Call `diagnose_run(Path(manifest_path).parent, manifest)`. When `diagnosis.get("applicable")` is `True`, format the compact banner with `run_ref = run.get("run_id") or Path(manifest_path).parent.name` and `use_color = use_color`, and print it to `stream` immediately before `--- Basic Information ---`.
  - Leave output for healthy `completed` runs and for all `section in SHOW_SECTIONS` extracts byte-for-byte unchanged, and preserve ASCII-stream compatibility (`tests/test_diagnostics_seams.py::test_ascii_stream_gets_ascii_glyphs`).
  - Depends on: E-01
  - Expected outcome: `print_report` prints a compact, accessible crash diagnosis banner on failed, crashed (including dead-PID `outcome="running"`), or interrupted runs and emits zero extra lines on completed runs or section extracts.
  - Execution state: performed

### Task group 3: Subpackage isolation guard and unit test suite

- [x] E-03 Update `tests/test_report_subpackage_integrity.py` to add `"crash_diag"` to `_REPORT_SUBMODULES` and `"pubrun.report.crash_diag"` to `_REPORT_ONLY_MODULES`, ensuring all six import modes (`auto`, `noauto`, `full`, `nopatch`, `noconsole`, `minimal`) verify that `import pubrun.<mode>` never loads `pubrun.report.crash_diag` and never shadows the `pubrun.report` subpackage.
  - Depends on: E-01
  - Expected outcome: `tests/test_report_subpackage_integrity.py` passes across all six import modes with `crash_diag` guarded.
  - Execution state: performed

- [x] E-04 Create `tests/test_crash_diag.py` exercising observable behavior of `pubrun.report.crash_diag` and `pubrun.report.diagnostics.print_report`:
  - Test all six primary diagnostic rules with realistic manifests, `events.jsonl`, and console log fixtures:
    - `gpu_oom` (CUDA, PyTorch `OutOfMemoryError`, XLA `RESOURCE_EXHAUSTED`, VRAM enrichment, and precedence over generic Python exception).
    - `host_oom` (`MemoryError`, Slurm `oom-kill` log, exit code `137` + `peak_rss_bytes` >= 85% host RAM, `SLURM_MEM_PER_NODE` MiB/unit parsing + `"0"` ignored, `system_memory.min_available` <= 5%, rising `events.jsonl` RSS trajectory meeting the `>= 1.25x` and `>= 70%` ceiling bar while ignoring `0`-byte polls, and dead-PID unfinalized `outcome="running"` startup manifest).
    - `disk_space_or_quota` (`ENOSPC` / `Errno 28`, `EDQUOT` / `Errno 122`, and `errors.records` `capture-error` ENOSPC).
    - `timeout` (Slurm `DUE TO TIME LIMIT`, `TimeoutError`, exit code `124`, `SIGXCPU`/`152`, `SIGALRM`/`142`, and Slurm `SIGUSR1`+`SIGTERM` sequence).
    - `signal_abort` (`SIGSEGV`/`139`, `SIGABRT`/`134`, `SIGBUS`/`135`, `SIGTERM`/`143`, `SIGPIPE`/`141`, `SIGBREAK`, native crash log text, `status.exit_code`/`status.signal` fallback, and child subprocess fatal signal attribution).
    - `network_iowait` (`ESTALE` / `Stale file handle` on NFS, high `system_iowait_pct.max`/`last` with `is_network=True`, high `system_iowait_pct.max`/`last` alone, asserting the node-wide / indicative-only honesty wording is present).
  - Test deterministic ranking precedence when multiple signals coexist (GPU OOM + `exit_code=1`; host OOM high/medium + `exit_code=137` outranking bare `signal_abort`; Slurm timeout + `SIGTERM` outranking bare `signal_abort`).
  - Test fallback rules (`python_exception` for `ValueError` with `status == "diagnosed"`, excluding `capture-error` records; and `unknown_crash` for an empty crashed run with `status == "inconclusive"` listing missing evidence).
  - Test lock-only crashed runs (`manifest=None`, `lock_data={...}` including `scheduler`, `events.jsonl` with unclosed `phase_start`, and `stderr.log`), plus strict RFC 8259 `json.dumps(..., allow_nan=False)` round-trip of `diagnose_run(...)`.
  - Test bounded tail reads on a synthetic multi-megabyte `stderr.log` (> 1 MiB) where the crash signature appears at the tail, symlink rejection on log/event files, and secret/ANSI redaction in returned evidence excerpts (no raw API keys, `password=...` / `api_key:...` values, or CSI/OSC ANSI escape codes leak into excerpts or banner output).
  - Test non-applicability on healthy `completed` runs, `ghost` runs, `run_status="running"`, and live-PID `outcome="running"` runs (using `os.getpid()`).
  - Test `print_report` compact banner rendering: present on failed, crashed, and dead-PID `outcome="running"` runs (across `--basic`, `--standard`, `--deep`, and both UTF-8 and ASCII streams), absent on healthy `completed` runs, absent on `section="logs"|"env"|"packages"`, honors `NO_COLOR`, and emits zero ANSI `DIM` (`\033[2m`).
  - Depends on: E-01, E-02
  - Expected outcome: All tests in `tests/test_crash_diag.py` pass with exit `0`.
  - Execution state: performed

## Project conventions discovered (Step 0)

- `src/pubrun/report/reproducibility.py` and `src/pubrun/report/checks.py` establish the CLI/report-only module contract: stdlib-only, read-only, never raise on malformed inputs, never imported by `import pubrun`, and never emit unexplained numerical scores.
- `tests/test_report_subpackage_integrity.py` lists every report-only module in `_REPORT_ONLY_MODULES` and every public submodule in `_REPORT_SUBMODULES`, verifying isolation across all six import modes in fresh subprocesses.
- `src/pubrun/report/diagnostics.py::print_report` handles `SHOW_SECTIONS = ("logs", "env", "packages")` before rendering the full report header and `--- Basic Information ---`, binds `run = _as_dict(manifest.get("run"))` after `--- Basic Information ---` (line 784, so `E-02` must bind `run` before the banner block), uses `Colors` without `Colors.DIM`, defines `_ANSI_ESCAPE_RE` / `_CONTROL_CHAR_RE`, and respects `NO_COLOR` via `_has_color(stream)`.
- `src/pubrun/capture/system_metrics.py` and `src/pubrun/report/diagnostics.py::print_resources_report` explicitly label `resources.system_iowait_pct` as node-wide and indicative only.
- `src/pubrun/capture/redaction.py::_redact_diagnostic_message` provides stdlib single-line secret scrubbing across URIs, `sk-...`, Bearer tokens, `key=val`, `key: val`, and `--flag val` patterns.
- `src/pubrun/status.py` (lines 737-755 and 796) classifies dead-PID unfinalized `outcome="running"` startup manifests as `crashed` via `pubrun.capture.liveness.is_same_process` + `get_hostname()` and reads `scheduler` metadata from `.pubrun.lock`.

## Findings

| ID | Concerns | Severity | Remediation Risk | Persona | Summary |
|---|---|---|---|---|---|
| `DIAG-01` | modularity; host-isolation | High | Low (`new-module`) | Architect | Keeping crash diagnostic rules in a dedicated report-only module `src/pubrun/report/crash_diag.py` avoids bloating `diagnostics.py` or `reproducibility.py` and guarantees zero import cost on the `import pubrun` host path. |
| `DIAG-02` | honesty; signal-quality | Medium | Low (`rule-design`) | Skeptic | `resources.system_iowait_pct` is node-wide and `SIGKILL` (`137`) can stem from OOM, wall-time, or manual kills; rules must separate `observed` vs `inferred` evidence bases and preserve explicit node-wide caveats rather than overclaiming causation. |
| `DIAG-03` | memory-safety; security | Medium | Low (`bounded-io`) | Red-Teamer | Console logs can be gigabytes long and may contain ANSI escapes or secrets; tail reads must be byte-bounded (256 KiB) and excerpts must be ANSI-stripped, length-capped, and redacted. |

## Proposed changes (ordered, validatable)

1. `E-01` (`src/pubrun/report/crash_diag.py`): Implement the stdlib-only crash diagnostics engine, bounded regular-file log/event readers, dead-PID unfinalized manifest liveness check, six ranked diagnostic rule families plus two fallbacks, strict RFC 8259 JSON-safe output, and ASCII-safe terse/detail/banner formatters.
2. `E-02` (`src/pubrun/report/diagnostics.py`): Wire the compact crash banner into `print_report` (binding `run` before the banner block) for failed/crashed/interrupted full reports while leaving completed runs and section extracts unchanged.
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
2. `python3 -m mypy src/pubrun/report/crash_diag.py src/pubrun/report/diagnostics.py && python3 -m mypy --platform win32 src/pubrun/report/crash_diag.py src/pubrun/report/diagnostics.py && python3 -m mypy --platform darwin src/pubrun/report/crash_diag.py src/pubrun/report/diagnostics.py`

## Spec / documentation sync

N/A for Order 01. User-facing and technical documentation (`docs/cli.md`, `docs/architecture.md`, `docs/functional_spec.md`, `README.md`) is synchronized once CLI integration lands in child `bq9ba7` (Order 03).

## Open questions

None. All manifest fields (`signals`, `errors`, `resources`, `hardware`, `filesystem`, `scheduler`, `subprocesses`), event record shapes (`phase_start`, `phase_end`, `resource_sample`), and `print_report` display conventions are verified directly in `schemas/manifest.schema.json`, `src/pubrun/core.py`, `src/pubrun/capture/resources.py`, and `src/pubrun/report/diagnostics.py`.

## Validation and cross-check (verify before reporting done)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'. Runtime-demonstration reachability rule: for each `V-*` item demanding the software be observed acting (such as a run, a dispatch, or a transition), as distinct from items demanding a diff, a file's content, or a test result, which are reachable by construction, name the code path that produces the observation or the sibling `E-*` that creates it, else the demand is UNDER-SCOPE.

- [x] V-01 validates E-01
  - Required evidence: Pasted `python3 -m pytest tests/test_crash_diag.py -v` output confirming all six primary rules (`gpu_oom`, `host_oom`, `disk_space_or_quota`, `timeout`, `signal_abort`, `network_iowait`), both fallbacks, ranking precedence, dead-PID unfinalized startup manifests, lock-only runs, bounded regular-file tail reads, symlink rejection, diagnostic-level redaction, strict RFC 8259 JSON serialization, and non-applicability pass, plus pasted 3-platform `mypy` (`linux`, `win32`, `darwin`) output on `src/pubrun/report/crash_diag.py` with 0 errors.
  - Observed evidence: `python3 -m pytest tests/test_crash_diag.py -v` -> `collected 25 items` ... `25 passed in 0.36s` (covering `TestGpuOomRule`, `TestHostOomRule`, `TestDiskSpaceTimeoutSignalNetworkRules`, `TestFallbacksLockOnlyAndSecurity`, `TestNonApplicability`, and `TestPrintReportCrashBanner`). Three-platform `mypy` (`linux`, `--platform win32`, `--platform darwin`) on `src/pubrun/report/crash_diag.py` and `src/pubrun/report/diagnostics.py`: `Success: no issues found in 2 source files` (x3, exit 0).
  - Result: pass

- [x] V-02 validates E-02
  - Required evidence: Pasted `python3 -m pytest tests/test_crash_diag.py tests/test_show_sections.py tests/test_diagnostics_seams.py -v` output confirming `print_report` renders the compact crash banner on failed, crashed, and dead-PID `outcome="running"` runs (on both UTF-8 and ASCII streams) without `Colors.DIM` and emits zero crash banner lines on completed runs or `logs`/`env`/`packages` section extracts, plus pasted 3-platform `mypy` (`linux`, `win32`, `darwin`) output on `src/pubrun/report/diagnostics.py` with 0 errors.
  - Observed evidence: `python3 -m pytest tests/test_crash_diag.py tests/test_show_sections.py tests/test_diagnostics_seams.py -v` -> `collected 62 items` ... `62 passed in 2.52s` (0 failed, 0 skipped). Combined required suite (`tests/test_crash_diag.py tests/test_report_subpackage_integrity.py tests/test_show_sections.py tests/test_diagnostics_seams.py -v`) -> `76 passed in 6.66s`. Three-platform `mypy` (`linux`, `--platform win32`, `--platform darwin`) on `src/pubrun/report/crash_diag.py` and `src/pubrun/report/diagnostics.py`: `Success: no issues found in 2 source files` (x3, exit 0).
  - Result: pass

- [x] V-03 validates E-03
  - Required evidence: Pasted `python3 -m pytest tests/test_report_subpackage_integrity.py -v` output confirming all six import modes pass with `pubrun.report.crash_diag` unimported on the host path and `pubrun.report` callable and intact.
  - Observed evidence: `python3 -m pytest tests/test_report_subpackage_integrity.py -v` -> `collected 14 items` ... `14 passed in 4.05s` (all 6 modes `auto`, `noauto`, `full`, `nopatch`, `noconsole`, `minimal` plus `test_bare_import_pubrun_isolates_report_only_modules` and `test_report_call_and_submodule_coexist_same_process` passed with `pubrun.report.crash_diag` guarded in `_REPORT_SUBMODULES` and `_REPORT_ONLY_MODULES`).
  - Result: pass

- [x] V-04 validates E-04
  - Required evidence: Pasted `python3 -m pytest tests/test_crash_diag.py -v` summary showing zero failures and zero skips across all unit, edge-case, redaction, and banner tests (and `-p randomly` when `pytest-randomly` is installed).
  - Observed evidence: `python3 -m pytest tests/test_crash_diag.py -v` -> `25 passed in 0.36s` (0 failed, 0 skipped). `python3 -m pytest tests/test_crash_diag.py -v -p randomly` (`Using --randomly-seed=732176670`, `plugins: randomly-4.1.0`) -> `25 passed in 0.40s` (0 failed, 0 skipped). Combined required suite (`tests/test_crash_diag.py tests/test_report_subpackage_integrity.py tests/test_show_sections.py tests/test_diagnostics_seams.py`) -> `76 passed in 6.45s`. Full suite `aw suite` -> `2891 passed in 163.05s (0:02:43)`. Full 3-platform `mypy src/pubrun` (`linux`, `--platform win32`, `--platform darwin`): `Success: no issues found in 80 source files` (x3, exit 0). `python3 scripts/sanitize_paths.py --check --all`: exit 0. Fresh-subprocess host-import isolation check (`import pubrun`): `ISOLATED_OK`.
  - Result: pass

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

Execution contract (applies once approved by a human):
1. **Open questions and approval:** This plan is a proposal and must not be executed until explicit human approval is recorded (`aw ipd set approved iagh4m --by-human`). All open questions are resolved (zero open questions).
2. **Scope declaration:** `- Scope-Paths:` declares the expected files this plan creates or modifies (`src/pubrun/report/crash_diag.py`, `src/pubrun/report/diagnostics.py`, `tests/test_crash_diag.py`, `tests/test_report_subpackage_integrity.py`). Keep changes within this scope; if execution genuinely requires an additional file or leaving a declared file untouched, justify the delta at finalization with `--scope-reason` or `--scope-ack`.
3. **Validation honesty (hard requirement):** Paste actual command outputs from this workspace in every `V-*` `Observed evidence:` field. Never claim tests or type checks passed without running them.
4. **Commits and push policy:** Commit only this plan's changed files via `aw commit iagh4m -- <paths>`. Never use `git add -A`, bare `git add`, `git commit -a`, or raw `git commit`, never commit unrelated files, and never push, tag, or publish.
5. **Lifecycle finalization:** Finalize this plan to `.aw/records/plans/executed/` only after every `E-*` item is `performed` and every `V-*` item is `pass`. When run under `aw oc run` or `aw agy run`, the runner owns `aw ipd finalize iagh4m`; when executed manually outside a runner, run `aw ipd finalize iagh4m` after `aw ipd lint --phase pre-transition` passes.
