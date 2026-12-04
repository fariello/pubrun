[README](../README.md) | [Architecture](architecture.md) | [Functional Spec](functional_spec.md) | [API](api.md) | [CLI](cli.md) | [Configuration](configuration.md) | [Manifest](manifest.md) | [Performance](performance.md) | [Research Use](research-use.md) | [HPC](hpc.md) | [Changelog](../CHANGELOG.md)

# pubrun CLI Reference

The `pubrun` CLI is accessible via `pubrun <command>`, `pbr <command>` (a convenient shorthand alias), or `python -m pubrun <command>`. It provides a family of subcommands for setup, post-execution analysis, diagnostics, and benchmarking, plus top-level diagnostic flags. Run `pubrun -h` for the authoritative command list (shown alphabetically).

**Help, shorthand, and global flags:**
- `pubrun help [CMD]` and `pubrun <CMD> help` print top-level or subcommand help.
- Bare `pubrun` (with no subcommand or flag) prints top-level help followed by the number of runs found in the output directory.
- **Selector-first shorthand:** you can place a run selector (index, run-id prefix, or path) before the subcommand, for example `pubrun 1 cpu` (rewritten to `pubrun cpu 1`).
- **Global `--no-color` and `--color`:** accepted in any position on the command line (last flag wins). `--no-color` disables ANSI color even when `FORCE_COLOR` or `[display].color = "always"` is set; `--color` forces ANSI color even when piped or `NO_COLOR` is set. When placed after `pubrun run` or `pubrun exec`, neither flag is consumed by `pubrun` and both are passed through to the child command instead.

### Output conventions

pubrun status lines use a consistent set of prefixes so output is easy to scan and grep:

| Prefix | Meaning |
|---|---|
| `[INFO ]` | informational / progress (green) |
| `[ OK  ]` | success (green) |
| `[WARN ]` | warning (yellow) |
| `[ERROR]` | error (red) |
| `[DEBUG]` | debug detail (light blue) - silent unless `PUBRUN_DEBUG` is set |
| `[FAIL ]` | a failed built-in self-test (`--run-tests`) (red) |

Color and status icons are optional reinforcement only, and the textual label is authoritative. All
CLI commands share a centralized TTY-aware color helper (`use_color`) with zero `DIM` styling.
Color follows this precedence (highest to lowest): CLI `--no-color` / `--color` (last flag wins)
> `NO_COLOR` > `FORCE_COLOR` (any non-empty value other than `"0"`) > `PUBRUN_COLOR`
(`auto`/`always`/`never`) > `[display].color` in config > TTY detection. Unicode status icons in
`status` and `clean` tables (`▶` running, `✓` completed, `✗` failed, `✖` crashed, `■` interrupted,
`⚠` broken pipe, `○` ghost) follow `PUBRUN_ICONS` / `[display].icons` (`auto`/`always`/`never`),
rendering automatically on UTF-8 terminals (or when color is forced) and falling back to plain
ASCII when piped. Elapsed durations in `pubrun status` follow `PUBRUN_ELAPSED_FORMAT` /
`[display].elapsed_format` (`hms` default `00:00:03`, `units` `00h00m03s`, or `compact` `3s`). If
you parse pubrun output in a script, match on the status or level word (for example `WARN` or
`completed`), not the icon or bracketing.

#### Machine-readable output (`--json` and `--jsonl`)

All seven read commands (`status`, `show` / `report`, `inspect`, `diff`, `methods`, `roots`, and `res` / `resources` / `cpu` / `mem`) share one strict Request for Comments (RFC) 8259 JavaScript Object Notation (JSON) and JSON Lines (JSONL) contract:

- **Versioned envelope on `stdout`:** Every `--json` document and every `--jsonl` record line includes top-level `"schema_version"` (currently `"1.0"`) and `"pubrun_version"` (the installed `pubrun` package version) on Standard Output (`stdout`).
- **Strict RFC 8259 serialization:** Non-finite floats (`NaN`, `Inf`, `-Inf`) are sanitized to `null`, and path values are serialized as strings so output always parses with standard strict JSON decoders.
- **No ANSI escapes on `stdout`:** `--json` and `--jsonl` output never emits American National Standards Institute (ANSI) color escapes on `stdout`, even when `FORCE_COLOR=1` or `--color` is set.
- **Warnings and notices on `stderr`:** Hydration warnings, skip counts, truncation notices, empty-stream notices, and auto-detection notices are written to Standard Error (`stderr`), keeping `stdout` parseable.
- **Empty streams in `--jsonl`:** When a `--jsonl` command matches zero records (for example zero runs, zero diff changes with `--same` off, zero resource samples, or zero registered roots), it writes zero bytes to `stdout` and exits `0`.
- **Mutual exclusion:** `--json` and `--jsonl` cannot be combined; passing both prints an error to `stderr` and exits `2`.

### Selecting a run

Every command that takes a run (`show`/`report`, `res`/`cpu`/`mem`, `methods`, `bundle`, `inspect`,
`rerun`, `diff`, `status`, and `combined`) accepts run selectors from the forms below:

| Form | Example | Meaning |
|---|---|---|
| **Recency index** | `pubrun show 1` | `1` = most recent run, `2` = second most recent, and so on (1-based). A bare positive integer up to the number of runs found. |
| **Run id / prefix** | `pubrun show 8b9dc889` | The full run id or a unique leading prefix. |
| **Directory-name substring** | `pubrun show train-20260509` | A unique substring of the run directory name. |
| **Directory path** | `pubrun show ./runs/pubrun-20260509` | A run directory or its `manifest.json` path. |

Every command above, including `status` and `combined`, accepts all four selector forms: a
recency index, a run-id prefix, a unique substring of the run directory name (searched within
`--dir` or the configured output directory), or a direct run directory path or `manifest.json`
path.

The recency index counts within the active output directory (from `--dir`, `PUBRUN_OUTPUT_DIR`,
configured `[core].output_dir`, or `./runs`). `pubrun status` shows the index in its leading `#` column, so the
number you see is the number you pass. Omitting the argument entirely selects the most recent
matching run (equivalent to `1`).

A run id being a bare small integer is effectively impossible (ids are timestamp+hash), so the
recency index never collides in practice; in the vanishing case it would, pubrun refuses to
guess and asks you to pass the full id or the directory path.

### Standard run filters

Commands that scan or select runs share a common set of run-filter flags:

| Flag | Description |
|---|---|
| `-f QUERY`, `--filter QUERY` | Include only runs where the case-insensitive regular expression (regex) `QUERY` matches the script name, arguments, run id, or run label. If `QUERY` is not a valid regex, `pubrun` falls back to a case-insensitive substring match. Escape regex metacharacters such as `.` or `+` when you mean them literally. |
| `-F QUERY`, `--not-filter QUERY` | Exclude runs where the case-insensitive regular expression (regex) `QUERY` matches the script name, arguments, run id, or run label. If `QUERY` is not a valid regex, `pubrun` falls back to a case-insensitive substring match. Escape regex metacharacters such as `.` or `+` when you mean them literally. |
| `-s STATUS`, `--status STATUS` | Include only runs with one of the comma-separated statuses (for example `completed,failed`). Passing an unknown status exits `1`. |
| `-S STATUS`, `--not-status STATUS` | Exclude runs with one of the comma-separated statuses. Passing an unknown status exits `1`. |
| `--older-than AGE` | Include only runs older than `AGE` (for example `7d`, `24h`, `30m`, `90s`, or `30` for 30 days). Passing an unparseable or negative `AGE` exits `1`. |
| `--exit-code CODE` | Include only runs whose exit code equals the integer `CODE`. |
| `-n N`, `--limit N` | Limit selection to the `N` most recent matching runs. Passing a negative `N` exits `1`. |

`-n`/`--limit` is accepted only by `bundle` (with `--all`), `clean`, `combined`, `methods` (with `--all`), `show`/`report`, and `status`.
It is not accepted by `inspect`, `diff`, `rerun`, or `res`/`cpu`/`mem`.

---

## Commands

### `init`: Project Initialization

Creates a `.pubrun.toml` configuration file and displays getting-started guidance.

```bash
pubrun init [DEST]
```

**Options:**

| Argument | Description |
|---|---|
| `DEST` | Destination path (default: `.pubrun.toml`) |

**Example:**
```bash
pubrun init                    # Create .pubrun.toml in current directory
pubrun init ./config/.pubrun.toml  # Custom path
```

After init, add `import pubrun` to your script to begin tracking.

---

### `completion`: Shell Tab Completion

Generates a zero-dependency shell tab-completion script for `pubrun` (and its `pbr` alias) by introspecting the live CLI parser, or writes it atomically to your user completion directory with `--install` (never mutating `~/.bashrc`, `~/.zshrc`, or PowerShell `$PROFILE` automatically).

```bash
pubrun completion <bash|zsh|fish|powershell> [--install [--dest PATH]]
```

**Options:**

| Flag | Description |
|---|---|
| `--install` | Atomically write the completion script to the shell's user completion directory instead of printing to `stdout` (refuses symlinks and directories). |
| `--dest PATH` | Custom file path when used with `--install` (passing `--dest` without `--install` exits `2`). |

**Default `--install` destinations:**
- `bash`: `${XDG_DATA_HOME:-~/.local/share}/bash-completion/completions/pubrun`
- `zsh`: `${XDG_DATA_HOME:-~/.local/share}/zsh/site-functions/_pubrun`
- `fish`: `${XDG_CONFIG_HOME:-~/.config}/fish/completions/pubrun.fish`
- `powershell`: `%LOCALAPPDATA%\pubrun\pubrun-completion.ps1` on Windows (`${XDG_CONFIG_HOME:-~/.config}/pubrun/pubrun-completion.ps1` on POSIX)

**Examples:**
```bash
eval "$(pubrun completion bash)"
eval "$(pubrun completion zsh)"
pubrun completion fish | source
pubrun completion powershell | Out-String | Invoke-Expression
pubrun completion bash --install
```

---

### `report-bug` / `feedback`: Report a Bug or Send Feedback

Prints system-configuration diagnostics for easy copy-paste and, on an interactive local
graphical session, opens the GitHub issue tracker in your default browser. `feedback` is an
alias of `report-bug` that runs the same handler. On non-TTY streams, headless Linux sessions
without `DISPLAY`/`WAYLAND_DISPLAY`, or SSH sessions without display forwarding, opening a
browser is skipped automatically and the GitHub issue URL is printed instead.

```bash
pubrun report-bug [--no-browser]
pubrun feedback [--no-browser]
```

**Options:**

| Flag | Description |
|---|---|
| `--no-browser` | Print diagnostics and the GitHub issue URL without opening a web browser. |

---

### `cite`: Academic Citation

Generates a formatted citation for crediting `pubrun` in academic publications. The
citation includes the archived Zenodo **concept DOI** (`10.5281/zenodo.20801392`), which
always resolves to the latest archived release.

```bash
pubrun cite [--style apa|mla|chicago|bibtex]
```

When `--style` is omitted, it defaults to `apa`.

**Example:**
```bash
pubrun cite --style bibtex
```

---

### `self-check`: Environment / Install Diagnostics

Report-only checks of the **current machine** for pubrun performance/config pitfalls and
install health. It flags network filesystems (NFS/Lustre/GPFS/CIFS) backing the pubrun
install, output dir, `$TMPDIR`, or Python install (a common cause of slow runs on HPC), low
free RAM, high load, an unwritable output dir, missing `git`, an unsupported Python, and
config errors. It never modifies anything.

It also runs a short **live filesystem probe** (a `statvfs` capacity check in a background
daemon thread, with a ~5s wait budget) and warns if a mount is **wedged/hung** or **slow to
respond**. These warnings are framed honestly as a **system-wide** hazard - a mount that
takes 34s to answer a capacity query will slow *any* script doing I/O there, not just pubrun.
This probe runs only when you invoke `self-check` (or `bench`); it is **never** run by
`import pubrun` or during a normal run, so it can never hang your host script.

**By default it is itemized**: one line per check with its outcome (`[ OK  ]`/`[WARN ]`/
`[INFO ]`) so you can see *what* was checked and how each did, plus a `N checks in 0.0Xs`
timing footer - not just a bare "OK".

```bash
pubrun self-check [--show-suggestions|-v] [--quiet|-q] [--json] [--strict]
```

**Options:**

| Flag | Description |
|---|---|
| `--show-suggestions`, `-v` | Add per-item remediation detail beneath each WARN/INFO check. |
| `--quiet`, `-q` | Print only a one-line verdict instead of the itemized per-check list. |
| `--json` | Emit the full structured result - `checks` (every check + outcome), `findings`, and `elapsed_seconds`. |
| `--strict` | Exit non-zero if any warning fired (useful in CI / HPC job pre-checks). Keys on WARN only, so the HPC login-node `INFO` nudge does not trip it. |

See [Research Use & HPC](hpc.md) for guidance on diagnosing slow runs on clusters.

---

### `inspect`: Post-hoc Run Diagnosis

Report-only reproducibility assessment and crash root-cause diagnosis of a recorded run. `inspect` reads
the recorded manifest (or lock, log, and event artifacts for a lock-only crashed run), first fills in sections from a parent snapshot when the manifest
names one in `meta_ref` (see **Parent snapshots** below), and then
sorts the recorded evidence into seven categories:

| Category | What it looks at |
|---|---|
| Source | Git commit, dirty state, and whether a dirty tree was recorded without its changes. |
| Runtime | Python version and implementation, host, and operating system. |
| Dependencies | Package capture mode, capture status, and recorded package versions. |
| Inputs & Outputs | Files recorded through `pubrun.open()` or the `register_*` APIs, and how strongly each was verified. |
| Capture Completeness | Run outcome, per-section capture status, resource scope, console, subprocess tracking, and seeds. |
| Parent Metadata | Whether the `meta_ref` parent snapshot was found, allowed, recent, and consistent with the child run. |
| Invocation | Script identity, working directory, and whether the rerun command was redacted. |

Each category gets a status (`adequate`, `gaps`, `mismatch`, `uncertain`, or `not_checked`).
There is no numerical reproducibility score. `inspect` also lists findings, a prioritized
**next step**, and the recorded signals from the run (filesystem type, memory, load). It
prints a glaring banner when the inspecting host differs from where the run executed (for
example an HPC login node versus a compute node), because live re-checks then reflect the
wrong machine.

Output is **terse by default** (a summary, the categories that need attention, the next
step, and the non-guarantee note); use `--show-suggestions` for per-category, per-check,
and per-finding detail, or `--json` / `--jsonl` for the complete structured assessment.

```bash
pubrun inspect [RUN_DIR] [--dir PATH] [--last-failed] [--show-suggestions|-v] [--preflight] [--json | --jsonl] [--strict] [--fail-on {warn,mismatch,unknown}] [-f QUERY] [-F QUERY] [-s STATUS] [-S STATUS] [--older-than AGE] [--exit-code CODE]
```

**Options:**

| Flag | Description |
|---|---|
| `RUN_DIR` | Run directory to inspect. Defaults to the most recent matching run. |
| `--dir PATH` | Override the output directory to scan (default: configured `output_dir`, `PUBRUN_OUTPUT_DIR`, or `./runs`). |
| `--last-failed` | Automatically select and diagnose the most recent failed, crashed, interrupted, or non-zero-exit run (skips newer completed runs). Cannot be combined with `RUN_DIR`, `-s`/`--status`, or `-S`/`--not-status` (exits `2`). |
| `--show-suggestions`, `-v` | Show per-category status, preflight checks, full itemized crash evidence, and per-finding detail with next steps. |
| `--preflight` | Also compare supported recorded requirements against the current machine (read-only and offline; see below). |
| `--json` | Emit the full versioned structured assessment (`schema_version`, `pubrun_version`, all nine remaining reproducibility keys including top-level `findings`, and `crash_diagnosis`) as strict JSON on `stdout` (cannot be combined with `--jsonl`; exits `2`). Hydration warnings go to `stderr`. |
| `--jsonl` | Emit the same versioned assessment envelope as one compact strict JSONL line on `stdout` (cannot be combined with `--json`; exits `2`). Hydration warnings go to `stderr`. |
| `--strict` | Exit `1` when the strict threshold triggers. The threshold is `warn` unless `--fail-on` is given. Under `--json` or `--jsonl`, JSON output is emitted before exiting `1`. |
| `--fail-on {warn,mismatch,unknown}` | Set the strict threshold. Passing `--fail-on` turns on strict exit checking by itself (no `--strict` needed) and works with or without `--preflight`. Under `--json` or `--jsonl`, JSON output is emitted before exiting `1`. |
| `-f`/`--filter`, `-F`/`--not-filter`, `-s`/`--status`, `-S`/`--not-status`, `--older-than`, `--exit-code` | Standard run selectors (which single run to inspect). With `--last-failed`, `-f`, `-F`, `--older-than`, and `--exit-code` narrow the failed-run search. |

**Crash root-cause diagnostics:** when the selected run failed, crashed, was interrupted, exited non-zero, died as a lock-only run without writing `manifest.json`, or has an unfinalized manifest paired with a valid non-`completed` `reconciliation.json` sidecar, `inspect` evaluates bounded console log tails, `events.jsonl`, lock metadata, manifest signals, and any valid `reconciliation.json` sidecar (recorded as `"reconciliation.json"` in `evidence_sources_checked`) to rank candidate root causes across six primary rule families plus explicit fallbacks:

| Rule ID | What it detects |
|---|---|
| `gpu_oom` | Graphics Processing Unit (GPU) out-of-memory errors (CUDA, ROCm/HIP, JAX, XLA) enriched with recorded GPU memory details. |
| `host_oom` | Host or cgroup Out of Memory (OOM) kills (`SIGKILL`/exit `137`, Slurm `oom_kill`, kernel OOM messages, or near-limit memory pressure). |
| `disk_space_or_quota` | Disk space (`ENOSPC`) or quota (`EDQUOT`) failures, enriched with recorded run and temp mount points. |
| `timeout` | Execution timeouts (Slurm `DUE TO TIME LIMIT`, `TimeoutError`, GNU `timeout` exit `124`, `SIGXCPU`, `SIGALRM`, or `SIGUSR1` followed by `SIGTERM`). |
| `signal_abort` | Native crashes (`SIGSEGV`, `SIGABRT`, `SIGBUS`, `SIGFPE`, `SIGILL`), termination signals (`SIGTERM`, `SIGINT`, `SIGKILL`), or failing child subprocesses. |
| `network_iowait` | Network filesystem stalls (`ESTALE`, network `EIO`) or elevated `system_iowait_pct` (explicitly marked as a node-wide counter, indicative only). |
| `python_exception` / `unknown_crash` | Fallbacks for an unhandled Python exception or an inconclusive crash with explicit missing-evidence notes. |

In text mode, terse output prints the top ranked cause and next step before the reproducibility summary, while `-v`/`--show-suggestions` prints all ranked candidates with itemized evidence and suggestions. Healthy `completed` runs (including unfinalized runs reconciled as `completed`) produce unchanged text output and `"applicable": false` in `--json`. `inspect` reads valid `reconciliation.json` sidecars read-only without mutating `manifest.json` or `.pubrun.lock`, and ignores sidecars when `manifest.json` already records a finalized outcome (`completed`, `failed`, `interrupted`, or `ghost`).

**Lock-only crashed runs:** if a run died before finalizing `manifest.json` (dead local Process Identifier (PID) or corrupt lock), `inspect` still diagnoses the crash from `.pubrun.lock`, logs, `events.jsonl`, and any valid `reconciliation.json` sidecar, emits a degraded reproducibility payload carrying a `run_not_finalized` material warning (which triggers `--strict` and `--fail-on mismatch`), and preserves all twelve top-level `--json`/`--jsonl` keys (`schema_version`, `pubrun_version`, the nine remaining reproducibility keys, and `crash_diagnosis`). Lock-only runs reconciled as `completed` return `crash_diagnosis.applicable: false` instead of being mislabeled as crashed. Live `running` runs without a manifest still exit `1` cleanly without being misdiagnosed as crashed.

**`--last-failed`:** scans the runs directory (applying `-f`, `-F`, `--older-than`, and `--exit-code` when provided) and picks the most recent failed, crashed, interrupted, broken-pipe, or non-zero-exit run (finalized, lock-only dead PID, or unfinalized with a valid non-`completed` `reconciliation.json` sidecar; runs reconciled as `completed` are skipped). Exits `1` if no matching failed run exists or `--dir` does not exist; exits `2` if combined with a positional `RUN_DIR`, `-s`/`--status`, or `-S`/`--not-status`. Auto-detection notices are written to `stderr` so `--json` and `--jsonl` `stdout` stays pure JSON.

**Evidence statuses:** every category, finding, and preflight check says where its evidence
came from:

| Status | Meaning |
|---|---|
| `observed` | pubrun measured it directly on the run (or, during preflight, on this machine). |
| `inferred` | Derived indirectly, for example a command reconstructed from `.pubrun.lock` or an input guessed from `argv`. |
| `asserted` | Supplied by the caller (for example a digest passed to `register_input()`) and not verified by pubrun. |
| `inherited` | Copied from a parent `meta_ref` snapshot rather than observed on the child run. |
| `unavailable` | pubrun tried to obtain it and could not (capture failed, a file is missing, a snapshot was blocked). |
| `not_checked` | Not evaluated, for example capture was off or a file was recorded by path or size only. |

`unavailable` and `not_checked` are never reported as a match: unknown is not the same as
verified.

**Preflight (`--preflight`):** compares what the run recorded with the machine you are on now.
It checks Python version and implementation, platform, recorded package versions, source
state (Git commit, dirty tree, script digest, and for `pubrun exec` runs the
`entrypoint_executable` check verifying recorded `invocation.executable` path, POSIX execute
permission, and `max_hash_bytes`-bounded SHA-256 digest or file size, plus the
`entrypoint_container_image` check verifying local `invocation.executable.container.image_path`
files by SHA-256 digest or size while leaving remote registry references with
`image_path: null` untouched), accessible
input files and directories (existence, size, and digest when one was recorded), the working
directory, and command redaction. Both `pubrun inspect --preflight` and `pubrun rerun --preflight` share this
comparison and verify `sampled_3x1mib_v1` files (even when larger than `max_hash_bytes`,
because sampling reads at most 3 MiB) and `dir_fingerprint_v1` directory copies locally
using their recorded `directory_fingerprint.bounds`. Each check is `match`, `mismatch`,
`portability_diff` (an expected difference such as a different hostname or a newer Python
patch release), `unknown`, or `not_checked`. Preflight is read-only and offline: it never
runs the recorded command or executable (including no `--version` probe), never installs or
fetches anything, never contacts the network, and never changes files, environment variables,
or random seeds. It only stats and reads files and runs local `git` queries.

**Strict thresholds (`--strict` / `--fail-on`):** without either flag, `inspect` exits `0`
after a successful assessment, whatever it found.

| Threshold | Exits `1` when |
|---|---|
| `warn` (default for `--strict`) | Any finding has severity `warn`, including portability differences such as a different host. |
| `mismatch` | Any finding or preflight check is a `mismatch`, or any `warn` finding has `material` impact. Portability-only warnings pass. |
| `unknown` | Anything `mismatch` catches, plus any preflight check that is `unknown` or `not_checked`. Without `--preflight`, also any category that is `uncertain` or `not_checked`. |

**JSON output (`--json` and `--jsonl`):** a single versioned envelope object with twelve top-level keys (the ten core `assess_run()` keys, `pubrun_version`, and additive `crash_diagnosis`). `--jsonl` emits the same envelope as one compact single-line JSON record, and both modes route hydration warnings to `stderr` and still exit `1` when `--strict` or `--fail-on` triggers:

| Key | Contents |
|---|---|
| `schema_version` | Assessment format version (currently `"1.0"`). |
| `pubrun_version` | Installed `pubrun` package version that produced the envelope. |
| `mode` | `"manifest"`, or `"preflight"` when `--preflight` was given. |
| `summary` | One-sentence overall summary. |
| `next_action` | The single highest-value next step. |
| `next_actions` | All suggested next steps, highest priority first. |
| `disclaimer` | The non-guarantee note (always present). |
| `categories` | Seven objects with `name`, `label`, `status`, `evidence_status`, `summary`, `finding_codes`, `warn_count`, and `info_count` (empty list on lock-only crashed runs). |
| `findings` | Objects with `severity`, `code`, `message`, `suggestion`, `category`, `evidence_status`, `impact` (`material`, `portability`, `incidental`, or `informational`), `comparison`, and `details`. |
| `parent_metadata` | The parent snapshot report: `meta_ref`, `resolved_path`, `status`, `inherited_sections`, `direct_sections`, `parent_started_at_utc`, `child_started_at_utc`, `age_seconds`, `script_modified_after_parent`, `identity_mismatches`, and `warnings` (`null` when not hydrated). |
| `preflight` | `requested`, `status`, `counts` per outcome, and `checks`. When `--preflight` is not given, `requested` is `false` and `status` is `"not_checked"`. |
| `crash_diagnosis` | Ranked crash root-cause report (`schema_version`, `applicable`, `status`, `active_phase`, `top_cause`, `candidates`, `evidence_sources_checked`, `missing_evidence`). On healthy completed runs, `applicable` is `false` and `candidates` is empty. |

> **Not a guarantee:** recorded provenance and an absence of findings support reproduction
> analysis, but they do not guarantee equivalent scientific or bitwise results, especially for
> legacy or sparse manifests. Every output form says so.

**Parent snapshots (`meta_ref`):** when the manifest names a parent `meta.json`, `inspect`
fills sections the child did not capture (hardware, process, python, packages, environment,
git, host) from the parent, in memory only; `manifest.json` is never modified. Inherited sections
are reported as `inherited`, not `observed`. The Parent Metadata category reports whether the
snapshot was missing, blocked by the `[report]` path policy, invalid, older than one day,
newer than the child run, or inconsistent with what the child observed directly (for example
hostname or Python version). A script modified after the parent snapshot is flagged, but an
unchanged script modification time does not prove the dependencies matched. See
[HPC](hpc.md#diagnosing-a-finished-run) and [Manifest](manifest.md#meta-snapshot).

> **Honesty note:** pubrun never patches builtin `open()` globally, so file-I/O provenance is
> recorded only when the script uses `pubrun.open()` or explicit external file registration
> (`pubrun.register_input()`, `pubrun.register_output()`, or `pubrun.register_file()`).
> Subprocess patching is controlled by `[capture.subprocesses].enabled` and the active import mode
> (`pubrun.nopatch` and `pubrun.minimal` skip global `subprocess` patching, in which case
> `pubrun.subprocess` records calls explicitly). `inspect` does not claim a feature was "off" when
> the manifest merely shows no records unless it can determine this definitively.

**File-provenance findings:** `inspect` evaluates recorded `data_files` (`inputs`, `outputs`, and `mixed`) by evidence strength and hashing outcome:

- **`WARN` findings (fail `--strict`):** `file_provenance_changed` (a tracked file changed between access and hashing) and `file_provenance_hash_failed` (content hashing failed, a target was unavailable, or a verified caller-supplied digest did not match).
- **`INFO` findings (do not fail `--strict`):** `no_file_provenance` (no files were recorded), `file_provenance_sampled_only` (tracked files or directory datasets used bounded sampled digests (`sampled_3x1mib_v1`) or directory fingerprints (`dir_fingerprint_v1`) instead of full-file byte-for-byte hashes), `file_provenance_unverified_paths` (files recorded by path/stat metadata only or pending outputs without content hashes), `file_provenance_asserted_only` (caller-asserted digests not independently verified by pubrun), and `file_provenance_over_budget` (files skipped because hashing size or time budgets were exceeded).

**Example:**
```bash
pubrun inspect                          # diagnose the most recent run
pubrun inspect --last-failed            # diagnose the most recent failed or crashed run
pubrun inspect --last-failed -v         # full itemized crash evidence and suggestions
pubrun inspect --last-failed -f train.py --json
pubrun inspect runs/pubrun-XYZ -v       # full detail for a specific run
pubrun inspect -f train.py --json       # latest run matching "train.py", as JSON
pubrun inspect runs/pubrun-XYZ --preflight                    # compare against this machine
pubrun inspect runs/pubrun-XYZ --preflight --fail-on mismatch # CI or job gate: exit 1 on material mismatch
pubrun inspect runs/pubrun-XYZ --preflight --json | jq '.preflight.status'
```

---

### `bench`: Overhead Benchmark Runner

Command-line front-end over the packaged standard-library benchmark harness
(`pubrun._bench.harness`, with source-checkout shim `benchmarks/harness.py`). The benchmark
runtime ships in the `pubrun` wheel and works from any working directory after
`pip install pubrun` with no extra runtime dependencies. It runs locally by default; on a
high-performance computing (HPC) login node it detects the batch scheduler (**Slurm,
PBS/Torque, LSF, or SGE/Grid Engine**) and **offers** to submit to a compute node (and never
submits without confirmation; on Slurm it can wait for completion and then contribute from the
login node). By default it writes **only a redacted, share-safe** result file
(`*.redacted.json`) and, on an interactive terminal, offers to contribute it to
`fariello/pubrun`.

**Default output directory.** `pubrun bench` resolves the results directory in this order:
`PUBRUN_RESULTS_DIR` when set in the environment, `benchmarks/results/` when run inside a
`pubrun` source checkout, or `./pubrun-bench-results/` under the current working directory
outside a checkout.

```bash
pubrun bench [--quick | --full | --rigorous] [--no-baseline] [--iterations N] [--passes N]
             [--local | --submit] [--scheduler {auto,slurm,pbs,lsf,sge,local}] [-y|--yes]
             [--unredacted] [--json] [--contribute | --no-contribute]
             [--prepare-submission] [--wait-timeout SECONDS] [--no-submit] [--gh-repo O/N]
pubrun bench --submit-file FILE [--contribute | --no-contribute] [--prepare-submission] [--gh-repo O/N]
```

Every run begins with one **uncaptured baseline pass** (pubrun absent) that warms caches and
records the cost floor, followed by N measured passes of M iterations. Three tiers:

| Tier | Passes x iterations | Use |
|---|---|---|
| `--quick` | baseline + 2 x 15 | fast smoke check |
| `--full` (default) | baseline + 3 x 30 | the standard run |
| `--rigorous` | baseline + 5 x 50 | tight confidence intervals; can take many minutes |

The result JSON records `mode`, `baseline_pass`, the baseline sweep (separately, so it never
mixes into pubrun-overhead stats), and `total_wall_time_s` (whole-invocation wall time).

**Options:**

| Flag | Description |
|---|---|
| `--quick` / `--full` / `--rigorous` | Select a tier (see table above; `--full` is the default). |
| `--no-baseline` | Skip the initial uncaptured baseline pass (the pubrun-absent reference sweep). |
| `--iterations N` | Override iterations per scenario (takes precedence over the tier). |
| `--passes N` | Override the number of measured sweeps (default depends on tier: quick=2, full=3, rigorous=5). |
| `--local` | Run here even if an HPC scheduler is detected. |
| `--submit` | Submit the benchmark job to the detected HPC scheduler without prompting (no effect off HPC; never implies GitHub contribution). |
| `--scheduler {auto,slurm,pbs,lsf,sge,local}` | Which HPC scheduler to submit to (default `auto`). `local` forces a local run. Use to resolve the PBS-vs-SGE `qsub` ambiguity. |
| `-y`, `--yes` | Assume "yes" to the HPC scheduler submit prompt (never implies GitHub contribution). |
| `--unredacted` | Also write the identifying, unredacted result (`*.unredacted.json`, embeds hostname/paths; for local debugging only, do not share). By default only the redacted file is written. |
| `--json` | Emit the redacted/unredacted result paths as JSON. |
| `--contribute` | Publish the share-checked redacted result to GitHub after the run without prompting (uses `gh`: unlisted Gist linked from an issue, or inline if small). |
| `--no-contribute` | Never offer or attempt GitHub publication. The share-check summary and `--prepare-submission` still work. |
| `--prepare-submission` | Copy only the redacted (safe) file into a clean `pubrun-share/` folder for a manual browser attachment via the Issue Form. |
| `--submit-file FILE` | Contribute an existing **redacted** result file (share-check + publish or prepare), without running a benchmark. |
| `--wait-timeout SECONDS` | For Slurm submit-and-wait: how long the login-node process waits for the queued job before pointing you at `--submit-file` (default ~1800s; `0` = wait forever). |
| `--no-submit` | After a local benchmark run, print only the result file paths: skips the share-check summary, `--prepare-submission`, and the contribution offer. With `--submit-file` or a Slurm submit-and-wait run, skips only the contribution offer. |
| `--gh-repo OWNER/NAME` | Target GitHub repo for the contribution (default `fariello/pubrun`). |

**HPC scheduler submission.** On a login node, `pubrun bench` auto-detects the batch scheduler
(Slurm, PBS/Torque, LSF, or SGE/Grid Engine; precedence Slurm > PBS > LSF > SGE) from
environment variables and submit tools on `PATH` (no scheduler is queried and no network call
is made at detection). If one is found and you are not already inside an allocation, it prints
the exact submit command and prompts before submitting (never submits without `--submit`/`--yes`
or an interactive "y"). On Slurm, after submission, the login-node process polls for completion
(bounded by `--wait-timeout`), then runs the share-check and contribution offer from the login
node; if interrupted or timed out, finish later with `--submit-file`. Because PBS and SGE both
use `qsub`, an ambiguous environment is reported and you resolve it with `--scheduler pbs|sge`.
The packaged per-scheduler submit scripts live under `src/pubrun/_bench/scripts/`
(`submit_bench.sh`, `run_bench.sbatch`, `submit_bench_pbs.sh`, `submit_bench_lsf.sh`,
`submit_bench_sge.sh`), with source-checkout shims under `benchmarks/`; treat them as starting
points to adapt to your site.

**Contributing a result (consent-gated).** After a run, `pubrun bench` runs the packaged
structural share-safety check (`pubrun._bench.share_safety`, with source-checkout shim
`benchmarks/share_safety.py`), prints a safe-file block, and on an interactive terminal offers
to publish the redacted result to `fariello/pubrun` (Enter accepts; pass `--contribute` or
`--no-contribute` to pre-decide). When publishing, it uses the GitHub CLI (`gh`): it creates an
unlisted Gist of the redacted file and opens an issue linking the raw URL, falling back to
embedding the JSON inline when under GitHub's ~65 KB body cap, and finally to the browser Issue
Form (`https://github.com/fariello/pubrun/issues/new?template=benchmark-result.yml`) when `gh`
is unavailable. A validate-only GitHub Actions workflow checks the submission as data only and
posts a pass/fail receipt; maintainers collect accepted results locally via
`benchmarks/pull_submissions.py` into `benchmarks/data/`.

**"Submit later" / HPC recovery.** Because the redacted file persists on disk (under
`./pubrun-bench-results/` outside a checkout, `benchmarks/results/` inside a checkout, or
`PUBRUN_RESULTS_DIR`), you can submit it later without re-running:

```bash
pubrun bench --submit-file pubrun-bench-results/pubrun-bench-<hash>-<ts>.redacted.json
```

**Safety.** pubrun never auto-transmits an unredacted result: by default only `*.redacted.json`
is written, and the contribution path re-runs `share_safety` immediately before sending and
refuses any file that fails. The redacted copy masks hostname, OS username, and every
home-directory path while preserving analysis-relevant data (CPU/GPU model, timings,
versions, filesystem type, Slurm partition). Even redacted, a distinctive CPU/GPU model plus
a named Slurm partition can be re-identifying in a small group. See
[HPC & performance diagnosis](hpc.md) and `benchmarks/README.md` for more.

**Example:**
```bash
pubrun bench --quick --local                           # quick local run, then offers to contribute
pubrun bench --quick --contribute                      # run and publish via gh without prompting
pubrun bench --prepare-submission                      # stage redacted file in pubrun-share/ for browser attach
pubrun bench --submit-file res.redacted.json           # contribute a previously produced redacted file
```

---

### `bundle`: Portable Provenance Bundle Export

Exports one or more tracked runs into a self-contained, share-safe `.zip` or `.tar.gz` provenance bundle, or verifies an existing bundle archive in memory without extracting files to disk.

```bash
pubrun bundle [RUN ...] [--dir PATH] [-o|--output PATH] [--format zip|tar.gz]
              [--ro-crate] [--license ID] [--include-logs] [--no-events]
              [--all] [--redact-literal TEXT ...] [--redact-pattern REGEX ...]
              [--force] [--json]
              [-f QUERY] [-F QUERY] [-s STATUS] [-S STATUS]
              [--older-than AGE] [--exit-code CODE] [-n N]

pubrun bundle --verify ARCHIVE [--json]
```

**Options:**

| Flag | Description |
|---|---|
| `RUN ...` | Zero (single latest matching run), one, or multiple run selectors (recency index, run ID/prefix, directory-name substring, or run directory / `manifest.json` path). Duplicate selectors pointing to the same run directory are deduplicated with a stderr warning. Cannot be combined with `--all` or run-filter flags |
| `--dir PATH` | Override the output directory to scan |
| `-o`, `--output PATH` | Destination archive path (expands `~` and environment variables). Defaults to `pubrun-bundle-<safe_run_id>.<ext>` for a single run or `pubrun-bundle-<N>runs-<timestamp>.<ext>` for multiple runs in the current working directory |
| `--format {zip,tar.gz}` | Archive format. Defaults to inference from `--output` suffix (`.tar.gz`/`.tgz` or `.zip`), otherwise `zip` |
| `--ro-crate` | Emit a Research Object Crate (RO-Crate) 1.1 JavaScript Object Notation for Linking Data (JSON-LD) descriptor (`ro-crate-metadata.json`) at the archive root |
| `--license ID` | Optional Software Package Data Exchange (SPDX) license identifier or Uniform Resource Locator (URL) for the RO-Crate Root Data Entity (requires `--ro-crate` and a non-empty value) |
| `--include-logs` | Include redacted console logs (`stdout.log`, `stderr.log`, `console.log`), gated by the fail-closed share-safety validator |
| `--no-events` | Omit `events.jsonl` from the bundle |
| `--all` | Export all runs matching the standard filter flags (cannot be combined with explicit `RUN` selectors) |
| `--redact-literal TEXT` | Additional non-empty exact string to redact before share-safety gating (repeatable) |
| `--redact-pattern REGEX` | Additional regular expression to redact before share-safety gating (repeatable; must compile cleanly and must not match the empty string) |
| `--verify ARCHIVE` | Verify an existing `.zip` or `.tar.gz` bundle archive purely in memory (read-only). Cannot be combined with `RUN` selectors or export flags |
| `--force` | Overwrite an existing destination archive |
| `--json` | Emit strict Request for Comments (RFC) 8259 JSON to stdout (`schema_version`, `pubrun_version`, `mode`, plus export or verification fields) while routing notices, warnings, and errors to stderr |
| `-f`/`--filter`, `-F`/`--not-filter`, `-s`/`--status`, `-S`/`--not-status`, `--older-than`, `--exit-code`, `-n`/`--limit` | See [Standard run filters](#standard-run-filters). `-n`/`--limit` requires `--all` |

**Allowlisted bundle layout:**

Every exported archive contains only regular files from a strict allowlist:

- `bundle_manifest.json`: Bundle metadata and Secure Hash Algorithm 256 (SHA-256) integrity inventory of all bundled run files.
- `ro-crate-metadata.json` (optional, when `--ro-crate` is passed): RO-Crate 1.1 JSON-LD graph describing the bundle, runs, and files.
- `runs/<safe_run_id>/manifest.json`: Schema-valid (`schemas/manifest.schema.json`), parent-hydrated (with transient `is_hydrated` markers stripped), redacted run manifest.
- `runs/<safe_run_id>/config.resolved.json`: Redacted resolved configuration (when present).
- `runs/<safe_run_id>/reconciliation.json`: Redacted reconciliation record (when present).
- `runs/<safe_run_id>/events.jsonl`: Redacted event stream (when present and `--no-events` is not set).
- `runs/<safe_run_id>/methods.md` / `methods.tex`: Redacted methodology report (auto-generated as `methods.md` when absent).
- `runs/<safe_run_id>/stdout.log`, `stderr.log`, `console.log`: Redacted console logs (only when `--include-logs` is set).

Raw external datasets and large model files are not archived; provenance bundles record metadata, cryptographic digests, and optional redacted console logs.

**Fail-closed share-safety gate:**

Before writing any archive bytes, `pubrun bundle` redacts every member using union-normalized secret rules (never weaker than defaults), strips home/user-profile paths, masks observed and live usernames and hostnames, applies custom `--redact-literal` and `--redact-pattern` rules, and scrubs `.tar.gz` gzip filename and tar owner/group headers (`uid=0`, `gid=0`, `uname=""`, `gname=""`). The structural share-safety validator then inspects every member in memory. If any finding fails, `pubrun bundle` refuses the export, writes zero archive files to disk, reports non-echoing finding locations and rule IDs to stderr without printing raw leaked values, and exits `1`. Archives are written via temporary files and atomic `os.replace()`.

**Standalone verification (`--verify`):**

`pubrun bundle --verify ARCHIVE` inspects `.zip` and `.tar.gz` archives purely in memory with bounded decompression limits, rejecting path traversal, symlinks, hardlinks, encrypted zip members, duplicate members, embedded gzip filenames, non-zero tar identity headers, SHA-256 or size mismatches, undeclared members, invalid RO-Crate graphs, and share-safety findings. Under `--json`, both valid (`exit 0`) and invalid (`exit 1`) verification results emit pure JSON to stdout.

**Exit codes:**

- `0`: Export succeeded or verified archive passed all integrity, RO-Crate, and share-safety checks.
- `1`: Runtime failure (missing or ambiguous run, run without `manifest.json`, destination exists without `--force`, fail-closed share-safety refusal, or failed `--verify` check).
- `2`: Invalid CLI arguments, invalid or empty-matching `--redact-pattern`, blank `--redact-literal`/`--license`/`--output`, or incompatible flag combinations.

**Examples:**
```bash
pubrun bundle                                                           # Latest run to ./pubrun-bundle-<id>.zip
pubrun bundle 1 2 -o study.tar.gz --ro-crate --license CC-BY-4.0        # Multi-run tar.gz with RO-Crate 1.1
pubrun bundle --all -s completed -n 5 -o batch.zip --include-logs       # Filtered batch with redacted logs
pubrun bundle 1 --redact-literal ACME-INTERNAL --redact-pattern 'ID-\d+'
pubrun bundle --verify study.tar.gz --json                              # In-memory integrity + share-safety check
```

---

### `clean`: Run Cleanup

Interactively delete old run directories. Lists candidates with their age and size, then prompts for confirmation before removal.

```bash
pubrun clean [--dir PATH] [-f QUERY] [-F QUERY] [-s STATUS] [-S STATUS] [--older-than AGE] [--exit-code CODE] [-n N] [-y|--yes] [--dry-run] [--force-remote-locks]
```

**Options:**

| Flag | Description |
|---|---|
| `--dir PATH` | Override the output directory to scan |
| `--older-than AGE` | Only consider runs older than AGE (e.g. `7d`, `24h`, `30m`, `90s`, `30` for 30 days). Units are `d` (days), `h` (hours), `m` (minutes), and `s` (seconds); a bare number means days. An invalid, empty, or negative AGE is an error and deletes nothing |
| `-s`, `--status STATUS` | Comma-separated status filter (e.g. `completed,failed`). Without `--status`, `clean` selects all non-running runs (`completed`, `failed`, `interrupted`, `broken pipe`, `crashed`, and `ghost`) |
| `-f`/`--filter`, `-F`/`--not-filter`, `-S`/`--not-status`, `--exit-code`, `-n`/`--limit` | See [Standard run filters](#standard-run-filters) |
| `-y`, `--yes` | Skip confirmation prompt (non-interactive mode) |
| `--dry-run` | Show what would be deleted without actually deleting |
| `--force-remote-locks` | Allow deleting runs locked by a different host even when no valid `high`-confidence `reconciliation.json` sidecar with a matching `run_id` confirms the job ended (never bypasses active local PID, unreadable lock, or symlink confinement checks) |

Running processes are never deleted, even if explicitly included in `--status`. Runs holding a remote-host lock are skipped unless `--force-remote-locks` is passed or a valid `high`-confidence `reconciliation.json` sidecar has a non-empty `run_id` matching `.pubrun.lock` (or `manifest.json` when the lock omits `run_id`), in which case `clean` prints a note that those remote-locked runs were included via `reconciliation.json`. Runs with `medium`-confidence or `low`-confidence sidecars, missing or mismatched `run_id` values, or unverified remote locks still require `--force-remote-locks`. Non-bypassable safety guards remain strictly enforced even when `--force-remote-locks` is passed: symlinked run directories, path escapes, symlinked locks, unreadable or corrupt locks, and active local Process Identifiers (PIDs) are always refused.

**Interactive mode** (default): displays a numbered list with exit codes, args, age, and size. The user must explicitly select runs by number, range (e.g. `1-3,5`), or type `all`. The selected runs are then displayed in a confirmation table before a final `y/N` prompt. Nothing is deleted without explicit confirmation.

**Non-interactive mode:** when standard input (`stdin`) is not a terminal and neither `--yes` nor `--dry-run` is given, `clean` prints `"Refusing to run interactive cleanup on a non-interactive stream"` and exits `1` without deleting anything. Pass `--yes` to delete without prompting, or `--dry-run` to preview candidates.

**Example:**
```bash
pubrun clean                              # Interactive: list and confirm
pubrun clean --older-than 7d --yes        # Non-interactive: delete every non-running run older than 7 days
pubrun clean --status crashed,ghost --yes # Delete all crashed/ghost runs
pubrun clean --dry-run                    # Preview without deleting
```

---

### `combined`: Log Interleaver

Post-execution command that chronologically interleaves stdout and stderr logs from one or more runs using the log-line timestamps written in `standard` or `deep` console mode.

```bash
pubrun combined [RUN_ID ...] [--dir PATH] [--output FILE] [-y|--yes] [--force] [-f QUERY] [-F QUERY] [-s STATUS] [-S STATUS] [--older-than AGE] [--exit-code CODE] [-n N]
```

**Options:**

| Flag | Description |
|---|---|
| `--dir PATH` | Override the output directory to scan (default: configured `output_dir`, `PUBRUN_OUTPUT_DIR`, or `./runs`) |
| `--output FILE` | Write combined logs to this file instead of stdout |
| `-y`, `--yes` | Skip confirmation prompt for files > 250 MB |
| `--force` | Force execution for files > 500 MB |
| `-f`/`--filter`, `-F`/`--not-filter`, `-s`/`--status`, `-S`/`--not-status`, `--older-than`, `--exit-code`, `-n`/`--limit` | See [Standard run filters](#standard-run-filters) (select which runs to combine when no run IDs are given) |

> **Changed in 1.4.0:** `combined -f` now means `--filter` (consistent with every other command). The force flag is now `--force` (long form only). Previously `-f` meant `--force`.

- If multiple run IDs are supplied, each output line is prefixed with the run ID and stream origin, e.g. `[runA][stdout]`.
- If a single run is combined, each output line is prefixed with the stream origin only, e.g. `[stdout]`.
- If the logs lack timestamps (captured with `"basic"` console mode), it falls back to sequential concatenation and prints a warning.
- **Large log size thresholds and non-interactive streams:** when the combined logs exceed 250 MB, `combined` asks for confirmation unless `-y`/`--yes` is given, and on a non-interactive stream without `-y`/`--yes` it exits `1`. When the combined logs exceed 500 MB, `combined` exits `1` unless `--force` is given; because the 250 MB confirmation check still runs afterward, non-interactive runs above 500 MB require both `--force` and `-y`/`--yes`.

**Example:**
```bash
pubrun combined a3f9               # Interleave stdout/stderr for run a3f9
pubrun combined a3f9 b2c1 --output all.log  # Combine multiple runs into a file
```

---

### `diff`: Semantic Comparison

Generates a structural comparison between two execution traces, filtering volatile noise
(timestamps, PIDs, per-run absolute paths) so the *meaningful* differences stand out.

```bash
pubrun diff [RUN_DIR_A [RUN_DIR_B]] [--dir PATH] [--json | --jsonl] [OPTIONS]
```

**Depth levels** - each level is nested: `--basic` hides the most, `--deep` hides nothing.

| Flag | What it shows |
|---|---|
| `--basic` | The user-facing, high-signal differences only: script/argv, python, git, user config. Hides volatile fields and the high-volume sections (process, hardware, resources, environment, subprocesses, packages). A single `argv` change is reported once (not also as `command_line`/`rerun_command`, which are derived from it). |
| `--standard` (default) | The above plus hardware/resource changes and **summarized** list sections - e.g. `subprocesses.count: 300 → 302` and `subprocesses.by_command.bash: +2`, rather than thousands of per-process leaf lines. |
| `--deep` | No filtering; every field, every subprocess element, and the derived `command_line`/`rerun_command` are compared. |

**Other options:**

| Flag | Description |
|---|---|
| `--dir PATH` | Override the output directory to scan (default: configured `output_dir`, `PUBRUN_OUTPUT_DIR`, or `./runs`) |
| `--json` | Emit the versioned structured diff report (`schema_version`, `pubrun_version`, `run_a`, `run_b`, `depth`, `diff`, `extensions`) as strict JSON to `stdout` (cannot be combined with `--jsonl` or `--export`; exits `2`). Hydration and auto-detection notices go to `stderr`. |
| `--jsonl` | Emit diff changes as strict JSONL on `stdout`, one record per change in deterministic bucket order (`added`, `removed`, `modified`, plus optional `same` when `--same` is active), each carrying `schema_version`, `pubrun_version`, `run_a`, `run_b`, `depth`, `change`, `field`, and change-specific values (`new`, `old`, `detail`, or `value`). Writes empty `stdout` when zero differences exist and `--same` is off. Cannot be combined with `--json` or `--export` (exits `2`). |
| `--git-diff` | Include a read-only `git` diff summary and bounded unified patch between the two runs' recorded commits (cannot be combined with `--export`; exits `2`) |
| `--table` | Render a compact aligned table (`change / field / A → B`) instead of the default git-style `+/-/~` lines. |
| `--same` / `--no-same` | Show or hide unchanged values |
| `--wrap` / `--no-wrap` | `--wrap` wraps long values instead of truncating them (default: `[diff].wrap`, which is true). `--no-wrap` truncates long values at `--max-length` with an ellipsis. |
| `--max-length N` | Max characters per value before truncation (default: `[diff].max_string_length`, which is 300). The default view truncates only with `--no-wrap`; `--table` always truncates at this length. |
| `--color` / `--no-color` | Force or disable ANSI color output |
| `--export [txt\|json]` | Export flattened key-value output for external diff tools (for example `meld` or VS Code) by writing `.pubrun_diff_A_<run>_clean.<fmt>` and `.pubrun_diff_B_<run>_clean.<fmt>` into the current directory. The format defaults to `[diff].export_format` (default `txt`). Cannot be combined with `--json`, `--jsonl`, or `--git-diff` (exits `2`). |
| `-f`/`--filter`, `-F`/`--not-filter`, `-s`/`--status`, `-S`/`--not-status`, `--older-than`, `--exit-code` | Standard run filters. When run directories are omitted, the auto-selected pair is drawn from the runs matching these filters (with no filters, from all runs - the historical behavior) |

**Regression delta sections:** alongside the structural manifest diff, `pubrun diff` computes and renders four regression-focused sections (in both inline and `--table` views when changes exist, and under `extensions` in `--json`):

- **Phase Timing Deltas** (`phase_timing`): streams `events.jsonl` from both run directories to report per-phase duration, call-count, error-count, and clock-source deltas.
- **Data Files Deltas** (`data_files`): compares recorded `data_files` (`inputs`, `outputs`, `mixed`) semantically by path and same-algorithm digest, separating added/removed files, content changes, evidence-strength changes, and metadata-only (`mtime`, `inode`, `mode`) changes without index-shift noise.
- **Contention & Resource Deltas** (`contention`): compares load average, available host memory, local-versus-network filesystem shifts, and `system_iowait_pct`. Because `system_iowait_pct` is measured across the whole node rather than the single process, it is always labeled as a node-wide counter, indicative only.
- **Git Code Diff** (`git_diff`, opt-in via `--git-diff`): validates both recorded commit hashes and runs read-only `git diff --no-ext-diff --no-textconv` to display file stats, binary markers, dirty-tree warnings, and a bounded patch. When `--git-diff` is omitted, `git_diff` is excluded from `extensions` and `diff` spawns no `git` diff subprocesses.

**Run arguments:** `diff` accepts zero, one, or two run arguments:
- **Zero arguments:** compares the two most recent runs with a `manifest.json` (drawn from runs matching the standard run filters when given).
- **One argument:** compares that run with the most recent other run that has a `manifest.json` (matching the standard run filters when given).
- **Two arguments:** compares `RUN_DIR_A` and `RUN_DIR_B`.
- **More than two arguments:** prints an error to stderr and exits `2`.

If a filter matches fewer than two runs (or no other run when one argument is given), `diff` reports a clear error and exits non-zero rather than silently ignoring the filter.

> **Changed in 1.4.0:** `--basic` and `--standard` are now genuinely concise - they no longer
> explode subprocess-heavy runs into thousands of lines, and they hide per-run volatile paths
> and the derived `command_line`/`rerun_command` (shown only at `--deep`). `--deep` output is
> unchanged. If you parse diff output, use `--deep` for the full element-by-element detail.

**Example:**
```bash
pubrun diff ./runs/pubrun-A ./runs/pubrun-B --same --wrap
pubrun diff ./runs/pubrun-A ./runs/pubrun-B --git-diff          # include read-only git code diff
pubrun diff ./runs/pubrun-A ./runs/pubrun-B --git-diff --json   # JSON with extensions.git_diff
pubrun diff -f train.py            # diff the two most recent runs whose command matches "train.py"
pubrun diff A B --table            # compact aligned table view
```

---

### `exec`: Wrap Arbitrary Non-Python Executables

Executes an arbitrary external or non-Python command (Rust, C++, R, DuckDB, shell scripts, or container runtimes) and records a schema-valid `manifest.json`, executable identity, process-tree Resident Set Size (RSS) and Central Processing Unit (CPU) telemetry, explicit `--input`/`--output` file provenance, and signal/exit history.

**Comparison with `pubrun run`:** Use `pubrun exec` to wrap external executables directly and record a run from the wrapper process. Use `pubrun run --mode MODE -- python script.py` only to override the import mode of a Python script that already calls `import pubrun`. `pubrun exec` marks `invocation.entrypoint_type` as `"exec"` and sets `python` and `packages` to `capture_state.status = "suppressed"` (`"non-Python exec wrapper"`).

```bash
pubrun exec [OPTIONS] -- COMMAND [ARGS...]
```

**Options:**

| Flag | Description |
|---|---|
| `-i PATH`, `--input PATH` | Register an input file path before execution (repeatable; must be non-blank). |
| `-o PATH`, `--output PATH` | Register a deferred output file path inspected after execution (repeatable; must be non-blank). |
| `--dir PATH` | Override the output directory for recorded runs (default: configured `output_dir`, `PUBRUN_OUTPUT_DIR`, or `./runs`). |
| `--group GROUP_ID` | Set `manifest["run"]["group_id"]` to group related runs in `pubrun status`. |
| `--label LABEL` | Set `manifest["run"]["run_label"]` and `.pubrun.lock["run_label"]` for human-readable run labeling. Overrides `PUBRUN_LABEL` and `[core].label`. |
| `--console {off,basic,standard,deep}` | Override `[console].capture_mode`. When omitted, inherits resolved config (`"off"` by default for transparent Teletypewriter (TTY) passthrough). |
| `--resource-scope {tree,process}` | Monitor the target process tree (`"tree"`, default) or only the direct child process (`"process"`). |
| `--sample-interval SECONDS` | Override `[capture.resources].sample_interval_seconds` (must be a finite positive number; otherwise exits `2`). |
| `--file-level {none,name,stat,realpath,sample_hash,hash}` | Override `[capture.file_io].level` for `--input` and `--output` registrations. Levels add detail in this order: `none`, `name`, `stat`, `realpath`, `sample_hash` (bounded `sampled_3x1mib_v1` digest reading three 1 MiB windows or the whole file up to 3 MiB, plus `dir_fingerprint_v1` for directory targets), `hash` (full SHA-256 for regular files plus `dir_fingerprint_v1` for directory targets). |
| `--nested` | Record a linked child run (setting `run.parent_run_id`) even when `PUBRUN_PARENT_RUN_ID` is already set. |
| `--no-version-probe` | Disable allowlisted read-only `--version` probing of the target executable. |
| `-q`, `--quiet` | Suppress non-error `pubrun exec` stderr notices (such as nested passthrough warnings). |
| `-- COMMAND [ARGS...]` | Target executable and arguments. Place `--` before the command so child flags (including `--no-color`, `--color`, `--input`, `--output`, `--dir`, and `--help`) are passed through untouched. |

**Key behaviors:**

- **Executable identity and `--no-version-probe`:** `pubrun exec` resolves the executable before creating a run directory and records its path, canonical `real_path`, file size, timestamps, magic-byte format (`elf`, `mach-o`, `pe`, `script`, or `unknown`), redacted `#!` shebang, bounded SHA-256 digest (`[capture.exec].max_executable_hash_bytes`, default 64 MiB), and container runtime/image metadata (`docker`, `podman`, `apptainer`, `singularity`). Read-only `--version` probing runs only for a static allowlist of known runtimes (never arbitrary user binaries) and can be disabled with `--no-version-probe` or `[capture.exec].probe_version = false`.
- **File provenance (`--input` / `--output`):** Inputs are inspected before spawning the child; outputs are registered as deferred and inspected after the child exits using the active `[capture.file_io].level` (overridable via `--file-level`). No `strace`, `ptrace`, or `LD_PRELOAD` hooking is used.
- **Process-tree RSS and CPU monitoring:** `ResourceWatcher` samples the target child process tree (`--resource-scope tree`, default) or direct child (`--resource-scope process`). On POSIX systems, `os.wait4` records `rusage` peak RSS as a floor (so short-lived commands still report peak memory) and writes user plus system CPU time to `timing.cpu_time_seconds`.
- **Double-tracking guard (`PUBRUN_PARENT_RUN_ID` / `PUBRUN_ALLOW_NESTED` / `--nested`):** `pubrun exec` exports `PUBRUN_PARENT_RUN_ID=<run_id>` to the child environment. A wrapped Python script that calls `import pubrun` skips auto-starting a duplicate run, and a nested `pubrun exec` prints a warning (unless `-q`/`--quiet` is passed) and executes in passthrough mode without creating a second run. Pass `--nested` or set `PUBRUN_ALLOW_NESTED=1` to record a linked child run with `run.parent_run_id` set to the parent's `run_id`.
- **Console capture (`--console`):** Defaults to config (`"off"`), leaving stdin, stdout, and stderr attached directly to the terminal. When set to `basic`, `standard`, or `deep`, `pubrun exec` tees child stdout and stderr through deadlock-free background reader threads into `stdout.log` and `stderr.log`.
- **TTY-safe signal forwarding:** When attached to an interactive TTY, `pubrun exec` spawns the child with `start_new_session=False` so the child keeps the controlling terminal, foreground process group, window-resize signals, and job control. On non-TTY POSIX runs (pipes, batch jobs, HPC), `pubrun exec` spawns the child in its own session (`start_new_session=True`) and forwards `SIGINT`, `SIGTERM`, `SIGHUP`, `SIGUSR1`, and `SIGUSR2` to the child's process group via `os.killpg`.
- **Exit codes:** Returns `0` on success, the child's nonzero exit code on failure, `2` for invalid `pubrun exec` arguments (missing command, blank `--input`/`--output`, or invalid `--sample-interval`), `126` when the command path is a directory or lacks execute permission, `127` when the command is not found (without creating a run directory), and `128+N` when terminated by POSIX signal `N` (for example `143` for `SIGTERM`).

**Examples:**
```bash
pubrun exec -- ./target/release/solver --threads 8
pubrun exec -i data/in.csv -o out/model.rds --file-level hash -- Rscript fit.R data/in.csv out/model.rds
pubrun exec -i data/events.parquet -o out/summary.parquet -- duckdb -c "COPY (SELECT * FROM 'data/events.parquet') TO 'out/summary.parquet'"
pubrun exec --group sweep-1 --label run-a -- docker run --rm alpine:3.20 /bin/sh -c 'echo ok'
```

---

### `meta`: Global Environment Snapshot

Generates a standalone `meta.json` snapshot of the current environment (hardware, packages, git, environment variables) without running any script. Designed for HPC parent-child hydration workflows.

```bash
pubrun meta [--out PATH] [--basic|--standard|--deep]
```

- If `--out` is omitted, writes to `./runs/meta.json`.
- Default depth is `--deep` (captures full virtual environment).
- The console output **itemizes each gathered section** (hardware, python, packages, git,
  environment, host) with an `[ OK  ]`/`[WARN ]` outcome and per-section timing, plus a total,
  so you can see what was collected. A section that fails to capture cleanly is shown as
  `[WARN ]`. The `meta.json` file remains the complete source of truth.

**Example:**
```bash
pubrun meta --out ./shared/meta.json --deep
```

---

### `methods`: Academic Methodology Writer

Compiles a run's manifest into a publication-ready "Computational Methods" paragraph in Markdown or LaTeX.

```bash
pubrun methods [RUN_DIR] [--dir PATH] [--format markdown|latex] [--all] [--json | --jsonl] [-n N] [-f/-F/-s/-S ...]
```

- Pass `--dir PATH` to scan a non-default output directory (defaults to configured `output_dir`, `PUBRUN_OUTPUT_DIR`, or `./runs`).
- When `--format` is omitted, `pubrun methods` uses `[methods].format` from resolved configuration (defaulting to `markdown`). Decorative banners are printed to `stderr` so `stdout` stays pipe-clean Markdown or LaTeX.
- Pass `--json` to emit one versioned strict JSON object on `stdout`, or `--jsonl` to emit the same payload as a single compact JSONL record on `stdout` (cannot be combined; exits `2`). Structured output suppresses decorative banners on `stdout` and includes the top-level keys `schema_version`, `pubrun_version`, `mode` (`"single"` or `"aggregate"`), `format`, `run_count`, `skipped_count`, `runs`, `text`, `variance`, `failed_sections`, and `warnings`. Hydration warnings and `--all` skip or large-set notes are routed to `stderr`.
- If `RUN_DIR` is omitted, automatically uses the **most recent** run in the output directory (the default, single-run behavior). Run filters (`-f`, `-F`, `-s`, `-S`, `--older-than`, `--exit-code`) still select the most-recent *matching* run; `-n`/`--limit` requires `--all` (exits `2` without `--all`).
- If the manifest references a `meta_ref`, the parent context is hydrated before generating the output.
- When a run (or aggregated `--all` set) records tracked `data_files`, `methods` adds a concise file-provenance evidence breakdown that distinguishes independently verified full-file content digests from bounded sampled digests (`sampled_3x1mib_v1`) and directory fingerprints (`dir_fingerprint_v1`), caller-asserted digests, path or stat-only identifications, over-budget skips, pending outputs, and changed or failed hashes. When no `data_files` are recorded, the output is unchanged.

**Aggregating many runs (`--all`):** for a study run many times (sweeps, seeds, folds), `pubrun methods --all` aggregates the whole matching set into **one** representative paragraph plus a variance note listing only the fields that differ across runs (OS, CPU, RAM, Python, git commit, pubrun version, packages). If the runs are environment-homogeneous, the output reads like the single-run paragraph with "across N runs" added.

- Bound/curate the set with the shared run filters: `-n N` (most-recent N; requires `--all`), `-f`/`-F` (include/exclude by script/args/**run-id**), `-s`/`-S` (by status). A differing git commit across the set is *disclosed as variance*, never an error.
- When more than 25 runs are aggregated (the built-in threshold) or when at least one matching run had an unreadable or missing manifest and was skipped, `pubrun methods --all` prints a note to stderr, **clearly marked as not part of the methods section** (so it cannot be pasted into a paper). This note respects `NO_COLOR`.
- **Note the difference from `show`:** bare `pubrun show` (no run dir, filter, or `-n`) reports only the single most recent run, and `pubrun show` with run filters or `-n` prints a *separate report per matching run*; `pubrun methods` stays single-run unless you pass `--all`, and then produces *one aggregated paragraph*. This is deliberate: a methods section is a single publication artifact, so aggregation is opt-in.

**Examples:**
```bash
pubrun methods ./runs/pubrun-train-20260509-a1b2 --format latex
pubrun methods --all -f train.py            # one paragraph across all train.py runs
pubrun methods --all -n 20 -s completed      # aggregate the 20 most-recent completed runs
```

---

### `show`: Diagnostic Viewer

Renders a human-readable diagnostic summary of one or more runs, including timing, hardware, dependencies, codebase drift, and an event timeline.

```bash
pubrun show [RUN_DIR] [logs|env|packages] [--dir PATH] [--basic|--standard|--deep] [--utc] [--json | --jsonl] [run filters] [-n N]
pubrun show [logs|env|packages] [RUN_DIR] [--dir PATH] [--utc] [--json | --jsonl]
pubrun show config [--all] [--json | --jsonl] | show run config [<id>] [--dir PATH] [--all] [--json | --jsonl] | show default config [--json | --jsonl]
```

**Alias:** `report` (hidden backward-compatible alias). `report` accepts the same arguments and flags as `show`, including `--dir PATH`, the depth flags (`--basic`, `--standard`, `--deep`), `--utc`, `--all`, `--json` / `--jsonl`, [Standard run filters](#standard-run-filters), `-n`/`--limit`, `logs`/`env`/`packages` section extracts, and the `config` forms (`report config`, `report default config`, and `report run config [<id>]`).

- With no `RUN_DIR`, run filter, or `-n`/`--limit`, `pubrun show` reports the single most recent run.
  When `RUN_DIR` is omitted, passing any run filter (`-f`, `-F`, `-s`, `-S`, `--older-than`, `--exit-code`)
  or `-n`/`--limit` prints a separate report for every matching run (up to `N` most recent matches when
  `-n N` is given). `RUN_DIR` must be omitted for filters or `-n` to select several runs.
- **Section extracts (`logs`, `env`, `packages`):** pass `logs`, `env`, or `packages` before or after
  `RUN_DIR` (for example `pubrun show 1 env` or `pubrun show env 1`) to print only that section
  (captured console logs, environment variables, or recorded packages). A bare section name in the
  `RUN_DIR` position (for example `pubrun show env`) selects the most recent matching run and prints
  that section. Passing an unknown section or two section keywords exits `2`.
- **Machine-readable output (`--json` and `--jsonl`):** `--json` and `--jsonl` cannot be combined (exits `2`), and all hydration, config, and missing-log warnings go to `stderr`:
  - **Single-run report:** `--json` emits `mode: "run"` with `schema_version`, `pubrun_version`, `depth`, `run_id`, `run_dir`, `manifest_path`, `effective_status` (the reconciled sidecar status when applied to an unfinalized manifest, otherwise `manifest.status.outcome` or `null`), `reconciliation` (`null` when no valid sidecar applies to an unfinalized manifest, or a 7-key summary matching `pubrun status --json`: `adapter`, `status`, `reason`, `confidence`, `reconciled_at_utc`, `detail`, and `sidecar`), `manifest` (always untouched, matching on-disk `manifest.json`), `parent_metadata`, `failed_sections`, `warnings`, `events_summary`, `reproducibility` (`null` at `--basic`), and `resolved_config` (populated at `--deep`). `--jsonl` emits one compact record per run.
  - **Multi-run report (filters or `-n` without `RUN_DIR`):** `--json` emits `mode: "runs"` (`schema_version`, `pubrun_version`, `mode`, `depth`, `section`, `matched_runs`, `runs`). `--jsonl` emits one record per matching run (or per section item when combined with `logs`, `env`, or `packages`).
  - **Section extracts (`logs`, `env`, `packages`):** `--json` emits `mode: "section"` for `logs` (including active or crashed lock-only runs without `manifest.json`), `env`, and `packages`. In `show logs --json`, each stream (`stdout` and `stderr`) is capped at 10 mebibytes (MiB, `MAX_JSON_LOG_BYTES = 10485760`), setting `truncated: true` and warning on `stderr` when exceeded. In `show logs --jsonl`, lines stream unbounded in O(1) memory (`stream`, `line_number`, `line`). `show env --jsonl` streams variable records (`name`, `value`), and `show packages --jsonl` streams package and unresolved records (`record_type` of `"package"` or `"unresolved"`).
- If the manifest references a `meta_ref`, the parent context is hydrated automatically.
- Timestamps display in **local time** by default; pass `--utc` for UTC. Both local and `--utc`
  timestamps use the compact `YYYY-MM-DD HH:MM:SS` form without a trailing `Z` suffix.
- The **event timeline** shows all events when there are ≤ 20; above that, it shows the
  oldest 10 and newest 10 with a `... [ N events truncated ] ...` marker between them.

**Depth Controls:**

| Flag | Scope |
|---|---|
| `--basic` | Timing and outcome only |
| `--standard` | Hardware, Git, Python, dependency summary, and `Data Files` evidence-category counts when tracked files exist (default) |
| `--deep` | Full environment variables, complete package list, subprocesses, and `[ Data Files ]` per-file listing with evidence badges (`[verified]`, `[sampled]`, `[asserted]`, `[metadata-only]`, `[path-only]`, `[over-budget]`, `[pending]`, `[changed]`, `[unavailable]`, `[failed]`), abbreviated digests, dataset-format annotations, and anomaly details |

**Reproducibility summary:** `--standard` and `--deep` reports include a short
`--- Reproducibility ---` block from the same assessment `pubrun inspect` uses: the summary, the
evidence categories that need attention, sections inherited from a `meta_ref` parent snapshot
(with a note that an unchanged script modification time does not prove matching
dependencies), the next step, and the non-guarantee note. `show` never runs a preflight
comparison; the block points to `pubrun inspect --preflight` for that. The block is omitted
from `--basic` and from section extracts (`logs`, `env`, `packages`).

**Reconciliation visibility:** when an unfinalized manifest has a valid `reconciliation.json` sidecar, `pubrun show` reads the sidecar read-only without mutating `manifest.json` (finalized manifests ignore any stray sidecar). In text mode, it displays the status as `<status> (reconciled)`, surfaces the reconciled exit code when the manifest lacks one, and prints a sanitized `Reconciled` summary line (`adapter`, `reason`, `confidence`, timestamp, and `detail`). On lock-only reconciled runs without `manifest.json`, `pubrun show` prints the actual reconciled status (instead of unconditionally printing `Status: CRASHED`) along with sanitized reconciliation details. In `--json` (`mode: "run"`), `"effective_status"` and the 7-key `"reconciliation"` object expose the same sidecar summary while keeping `"manifest"` and on-disk `manifest.json` untouched.

**Compact crash banner:** on failed, crashed, or interrupted full reports (finalized manifests, unfinalized manifests reconciled as failed, crashed, or interrupted, and lock-only crashed runs without a `manifest.json`), `pubrun show` renders a compact 2-to-3-line
`[CRASH ]` banner showing the top ranked cause, active phase (when recorded), and a pointer to
`pubrun inspect <run> -v`. On manifest-bearing runs the banner appears above `--- Basic Information ---`;
on lock-only runs it is printed to stderr after the status line (`Status: CRASHED` or the reconciled status) and before the log tail.
The banner honors `NO_COLOR`, never emits ANSI dim styling, and is omitted on healthy completed runs (including unfinalized runs reconciled as `completed`)
and on `logs`, `env`, and `packages` section extracts.

#### `show config`: inspect resolved configuration

`show` also renders the resolved pubrun **configuration** for three distinct contexts, so you
can see exactly what settings are (or were) in effect and how any ambiguity resolved:

```bash
pubrun show config                 # what "import pubrun" would use RIGHT NOW in this directory
pubrun show run config [<id>]      # the config a PAST run actually used (default: most recent)
pubrun show default config         # the shipped built-in defaults only
```

- **`show config`** resolves the full hierarchy (built-in defaults + user config + local
  `.pubrun.toml` + environment variables) as of now, relative to the current directory. Because
  it reflects the *ambient* environment at invocation time, a specific run may have differed;
  use `show run config` for a past run's exact config.
- **Ambiguity surfacing:** by default, only keys whose value was **overridden** by a
  higher-precedence layer are annotated, e.g.
  `capture.hardware.depth = 'off'    [local, overrides built-in 'basic']`. A config with no
  conflicts prints clean. Add `--all` to annotate every key with its source layer.
- **`show run config [<id>] [--dir PATH]`** accepts the same run selectors as other commands (recency index,
  id prefix, path) and honors `--dir PATH`. A run that **crashed before finalizing** shows its startup snapshot, labeled
  `from startup snapshot (run did not finalize...)`; a **ghost** run (one that could not write to
  disk) has no recorded config and reports a clear error.
- **`show default config`** is the canonical replacement for the deprecated `--show-config` flag.
- **Machine-readable config output (`--json` and `--jsonl`):** all five `show config` forms support `--json` and `--jsonl` (mutually exclusive; exits `2`). `--json` emits `mode: "config"` with `schema_version`, `pubrun_version`, `config_source` (`"current"`, `"run"`, or `"default"`), `config`, `provenance` (present for `"current"`, `null` otherwise), `run_dir`, and `finalized`. `--jsonl` emits sorted flattened dotted-key leaf records (`schema_version`, `pubrun_version`, `config_source`, `key`, `value`, plus `run_dir`/`finalized` for `"run"` and `layer`/`overrides` for `"current"`).
- **Shorthand redirects:** `pubrun show config default` is accepted as an equivalent of
  `pubrun show default config`, and `pubrun show config <run>` logs an informational note to `stderr` and
  redirects to `pubrun show run config <run>`.

The keywords `config`, `run`, and `default` are recognized in these forms before run selection,
so `pubrun show config` shows the current config rather than searching for a run named "config".
A run whose id genuinely starts with one of these words must be selected by its full id or path.

---

### `rerun`: Reproducibility Command

Extracts the exact shell command needed to re-execute a recorded run.

```bash
pubrun rerun [RUN_DIR] [--dir PATH] [--preflight [--strict] [--fail-on {warn,mismatch,unknown}] [--json]] [-f QUERY] [-F QUERY] [-s STATUS] [-S STATUS] [--older-than AGE] [--exit-code CODE]
```

Prints the `rerun_command` from the manifest to stdout. Internal log messages go to stderr, so this is safe for piping:

```bash
pubrun rerun ./runs/pubrun-A | bash
```

pubrun never runs the recorded command itself. It only prints it.

**Options:**

| Flag | Description |
|---|---|
| `RUN_DIR` | Run to read. Defaults to the most recent matching run. |
| `--dir PATH` | Override the output directory to scan (default: configured `output_dir`, `PUBRUN_OUTPUT_DIR`, or `./runs`). |
| `--preflight` | Before printing the command, run the same read-only, offline preflight comparison as `pubrun inspect --preflight`. Diagnostics go to stderr. |
| `--strict` | Requires `--preflight`. If the strict threshold triggers, exit `1` and print nothing to stdout. The threshold is `warn` unless `--fail-on` is given. |
| `--fail-on {warn,mismatch,unknown}` | Requires `--preflight`. Set the strict threshold; implies `--strict`. Thresholds are the same as for [`inspect`](#inspect-post-hoc-run-diagnosis). |
| `--json` | Requires `--preflight`. Print one JSON object to stdout instead of the bare command. |
| `-f`/`--filter`, `-F`/`--not-filter`, `-s`/`--status`, `-S`/`--not-status`, `--older-than`, `--exit-code` | See [Standard run filters](#standard-run-filters) (select which run to read when `RUN_DIR` is omitted; `-n`/`--limit` is not accepted). |

**Behavior:**

- **Default (no flags):** unchanged. stdout contains only the command, so `pubrun rerun | bash`
  keeps working.
- **Invalid combinations:** `--strict`, `--fail-on`, or `--json` without `--preflight` prints an
  error to stderr, prints nothing to stdout, and exits `2`.
- **`--preflight`:** the reproducibility summary, and an advisory when the command contains
  `[REDACTED]` placeholders, go to stderr. stdout still contains only the command, so piping
  still works. A redacted command is not directly executable: supply the redacted argument
  values yourself before running it.
- **`--preflight --strict` (or `--fail-on`):** when the threshold triggers, the command exits
  `1` with empty stdout, so `pubrun rerun --preflight --strict | bash` runs nothing.
- **`--preflight --json`:** stdout is an object with three keys: `rerun_command` (the printed
  command), `executable_as_printed` (`false` when the command contains `[REDACTED]`), and
  `assessment` (the ten-key `assess_run()` object: `schema_version`, `mode`, `summary`,
  `next_action`, `next_actions`, `disclaimer`, `categories`, `findings`, `parent_metadata`,
  and `preflight`, without the read-command CLI `pubrun_version` envelope field or
  `crash_diagnosis`, because `rerun` is outside the seven read commands' envelope). With
  `--strict` or `--fail-on`, the JSON is still printed and the exit code is `1` when the
  threshold triggers.
- **Running or crashed runs:** a run without `manifest.json` falls back to the command
  reconstructed from `.pubrun.lock`, with a warning on stderr. Under `--preflight`, that command
  is reported as `inferred` and the comparison is `unknown`, because preflight needs a finalized
  manifest; `--json` reports `preflight.status = "unknown"`, and `--strict` or `--fail-on` exits
  `1`.

**Examples:**

```bash
pubrun rerun runs/pubrun-XYZ --preflight                          # summary on stderr, command on stdout
pubrun rerun runs/pubrun-XYZ --preflight --fail-on mismatch | bash # run only if no material mismatch
pubrun rerun runs/pubrun-XYZ --preflight --json                    # structured result
```

---

### `res`: Resource Monitoring (comprehensive)

> `resources` is a backward-compatible alias of `res` (`pubrun resources` behaves identically).

Renders a **comprehensive** resource summary for a run plus CPU and memory utilization
graphs. Unlike `cpu`/`mem` (which focus on a single metric), `res` surfaces **all** captured
resource signals, each shown only when present in the manifest. Where per-sample data exists
(`events.jsonl`), each metric shows **peak / avg / min** on one line; otherwise it falls back
to the recorded peak:

- **main-process** RSS (`RSS (main)`) and CPU% (`CPU (main)`), plus end RSS,
- **process-tree** RSS (`RSS (tree)`) and CPU% (`CPU (tree)`) when the run used
  `[capture.resources].scope = "tree"`. Tree CPU is computed from summed CPU-time deltas
  across the tree and is labeled *"% of one core"* - it may legitimately exceed 100% on
  multiple cores (it is not clamped). Tree CPU is measured on Linux and Windows and is omitted where unmeasured.
- **system memory**: available RAM at start and the lowest point during the run,
- **load average** (start and 1-min peak),
- **node iowait** (labeled *node-wide, indicative only* - a whole-node hint, not run-scoped),
- **per-process I/O volume**: bytes read/written (storage layer and logical), from
  `/proc/self/io` (Linux).

```bash
pubrun res [RUN_DIR] [--dir PATH] [--average] [-l LAST] [-w WIDTH] [--utc] [--json | --jsonl] [run filters]
```

**Options** (shared by `res`, `cpu`, and `mem`):

| Flag | Description |
|---|---|
| `--dir PATH` | Override the output directory to scan (default: configured `output_dir`, `PUBRUN_OUTPUT_DIR`, or `./runs`). |
| `--average` | Plot average/mean values instead of the default per-bucket maximum. |
| `-l`, `--last DURATION` | Only chart or include samples from the last window of the run (for example `30s`, `10m`, `2h`, `1d`; bare numbers are seconds). Under `--json`, `summary` still covers the full run while `samples` and `sample_count` reflect the `--last` window. An invalid duration exits `1`. |
| `-w`, `--width N` | Override the chart width in columns. |
| `--utc` | Display chart axis timestamps in UTC instead of local time. |
| `--json` | Emit a versioned strict JSON payload (`schema_version`, `pubrun_version`, `run_id`, `run_dir`, `script`, `status`, `metric`, `scope`, `last`, `events_file_present`, `summary`, `sample_count`, `samples`) to `stdout` (cannot be combined with `--jsonl`; exits `2`). Hydration and missing-sample notices go to `stderr`. |
| `--jsonl` | Emit one flat strict JSONL record per resource sample (`schema_version`, `pubrun_version`, `timestamp_utc`, metric fields, `run_id`, `run_dir`, `metric`, `scope`) to `stdout` (cannot be combined with `--json`; exits `2`). Writes empty `stdout` with a notice on `stderr` when no samples exist. |
| `-f`/`--filter`, `-F`/`--not-filter`, `-s`/`--status`, `-S`/`--not-status`, `--older-than`, `--exit-code` | Standard run selectors (pick which run to chart when no `RUN_DIR` is given). |

- `RUN_DIR` may be a recency index (`1` = most recent), an id prefix, or a path; if omitted,
  the most recent matching run is used.
- Parses `resource_sample` events from `events.jsonl` to render utilization timelines.
- Older runs (before these fields were captured) simply show fewer lines - no error.

The `cpu` and `mem` commands show a single focused chart; `res` shows the full picture.

**Example:**
```bash
pubrun res ./runs/pubrun-train-20260509-a1b2
pubrun res 1 --json           # structured summary + samples
pubrun cpu                    # CPU chart only (most recent run)
pubrun mem -w 120 --utc       # Memory chart, custom width, UTC timestamps
```

---

### `cpu`: CPU Utilization Chart

Renders the CPU utilization history for a run. Standalone shortcut for the CPU portion of `res`; takes the same options (`--dir`, `--average`, `-l/--last`, `-w/--width`, `--utc`, `--json`/`--jsonl`, and the standard run selectors).

```bash
pubrun cpu [RUN_DIR] [--dir PATH] [--average] [-l LAST] [-w WIDTH] [--utc] [--json | --jsonl] [run filters]
```

---

### `mem`: Memory Utilization Chart

Renders the memory (RSS) utilization history for a run. Standalone shortcut for the memory portion of `res`; takes the same options (`--dir`, `--average`, `-l/--last`, `-w/--width`, `--utc`, `--json`/`--jsonl`, and the standard run selectors).

```bash
pubrun mem [RUN_DIR] [--dir PATH] [--average] [-l LAST] [-w WIDTH] [--utc] [--json | --jsonl] [run filters]
```

---

### `run`: Import Mode Wrapper

Spawns a child process with `PUBRUN_RUN_MODE_OVERRIDE` and `PUBRUN_IMPORT_MODE` set in the environment so the launch-time `--mode` value overrides explicit in-code `import pubrun.<mode>` imports. Setting `PUBRUN_IMPORT_MODE` alone without `PUBRUN_RUN_MODE_OVERRIDE` still yields to explicit submodule imports. **Prerequisite:** the target Python script must already `import pubrun` (or `import pubrun.<mode>`); `pubrun run` overrides the import mode at launch time and does not inject `pubrun` into scripts that never import it. Useful for CI pipelines, shell scripts, Slurm submissions, and switching import modes without modifying source code.

```bash
pubrun run [--mode MODE] -- COMMAND [ARGS...]
```

**Options:**

| Flag | Description |
|---|---|
| `--mode MODE` | Import mode for the child process: `auto` (default), `full` (capture everything incl. console), `noauto`, `nopatch`, `noconsole`, or `minimal` |

The double dash (`--`) separates pubrun wrapper options from the target command.

**Example:**
```bash
pubrun run --mode minimal -- python script.py      # No auto-start in child
pubrun run --mode nopatch -- python train.py     # Auto-start but no hooks
pubrun run --mode noconsole -- python train.py   # Auto-start but no console wrap
pubrun run -- python script.py                   # Default auto mode
```

The wrapper returns the child process exit code. It does not create a run in the wrapper process itself.

---

### `roots`: Run-Root Registry

Inspect and curate the user-level run-root registry (lock-free per-root JSON markers stored under
`$XDG_STATE_HOME/pubrun/roots`, `~/.local/state/pubrun/roots`, `%LOCALAPPDATA%\pubrun\roots`,
or `PUBRUN_STATE_DIR`). Non-ephemeral output directories are registered automatically on first run
startup (and after mid-run `output_dir` migration) with a single `stat()` fast path on subsequent
runs. `pubrun roots` manages registry markers only and never deletes run directories on disk.

```bash
pubrun roots [list] [--json | --jsonl] [--utc]
pubrun roots add PATH
pubrun roots remove PATH
pubrun roots prune [--dry-run] [-y|--yes]
```

**Subcommands and options:**

| Usage | Description |
|---|---|
| `pubrun roots` / `pubrun roots list` | List registered roots sorted by state tier (`ok` by latest activity, `empty`, `unreadable`, `missing`), showing run counts, latest activity, and source (`auto`/`manual`). |
| `pubrun roots --json` / `list --json` | Emit strict versioned JSON (`{"schema_version": "1.0", "pubrun_version": "...", "state_dir": "...", "roots": [...]}`) to `stdout` (cannot be combined with `--jsonl`; exits `2`). |
| `pubrun roots --jsonl` / `list --jsonl` | Emit strict versioned JSONL to `stdout`, one record per registered root (carrying `schema_version`, `pubrun_version`, `state_dir`, and the root entry fields). Writes empty `stdout` when no roots are registered. |
| `pubrun roots --utc` / `list --utc` | Format latest-activity timestamps in UTC instead of local time. |
| `pubrun roots add PATH` | Manually register an existing directory (`source = "manual"`, bypassing temp-path auto-skip). Exits `1` if `PATH` does not exist or is not a directory; passing `--json` or `--jsonl` exits `2`. |
| `pubrun roots remove PATH` | Remove the registry marker for `PATH` (supports deleted directories). Exits `1` if `PATH` is not registered; passing `--json` or `--jsonl` exits `2`. |
| `pubrun roots prune [--dry-run] [-y|--yes]` | Remove markers whose target directory is confirmed `missing` (never prunes `ok`, `empty`, or `unreadable` roots). Prompts `[y/N]` on a TTY; requires `--yes` on non-TTY streams (exits `1` without it); passing `--json` or `--jsonl` exits `2`. |

---

### `status`: Run Monitoring

Lists all runs in the output directory with their current status, or inspects a specific run in detail. Classifies runs as completed, failed, interrupted, broken pipe, running, crashed, or ghost via lock-file Process Identifier (PID) liveness checks and any existing `reconciliation.json` sidecar. When a local-host crashed run (whose `.pubrun.lock` hostname matches the current host and whose process is no longer alive) has no `reconciliation.json` sidecar, plain `pubrun status` closes it out by writing or updating `manifest.json` and removing `.pubrun.lock`, so plain `pubrun status` can modify local crashed run directories (it never auto-closes remote-host locks on shared storage). By contrast, `pubrun status --reconcile` skips crashed-run `manifest.json` closeout and writes only immutable `reconciliation.json` sidecars; once a run directory carries `reconciliation.json`, subsequent `pubrun status` calls never auto-close or overwrite its `manifest.json`.

```bash
pubrun status [RUN_ID] [--dir PATH | --all-roots] [--job JOB_ID] [--group | --no-group] [--reconcile] [-v|--verbose] [--utc] [--json | --jsonl] [-f QUERY] [-F QUERY] [-s STATUS] [-S STATUS] [--older-than AGE] [--exit-code CODE] [-n N]
```

**Modes:**

| Usage | Description |
|---|---|
| `pubrun status` | Compact table listing local runs, automatically collapsing multi-task scheduler arrays (and runs sharing `run.group_id`) into one rollup row (`#` = `arr`, task status counts, `<N>!` non-zero exit count). In text mode with no `--dir`, no `--reconcile`, and no `PUBRUN_OUTPUT_DIR`, falls back to registered roots with an informational banner when no local runs exist and `[registry].fallback_on_empty = true`. |
| `pubrun status --reconcile` | Command-Line Interface (CLI)-only out-of-band reconciliation for unfinalized runs using local PID/`boot_id`/Linux control group (cgroup) OOM checks, batched Slurm `squeue`/`sacct`, PBS `qstat`, and LSF `bjobs` queries (`<= 200` job IDs per call) and per-job SGE `qacct` queries (`<= 200` calls per pass), writing immutable write-once `reconciliation.json` sidecars without mutating `manifest.json`. |
| `pubrun status --job <ID>` | Drill down into individual tasks matching `array_job_id`, `job_id`, or `run.group_id`, sorted numerically by `TASK` ID ascending. Composes with `--reconcile`, `-s`, `-f`, `-n`, `-v`, `--json`, and `--jsonl`. Rejects a positional `RUN_ID` with exit `2`. |
| `pubrun status --all-roots` | Scan all existing registered roots (plus the local root if present, deduplicated canonically) and display runs grouped by root directory. Applies `-n N` globally across all roots combined. Composes with `--reconcile` (batching across all scanned roots). Rejects `--dir` or positional `RUN_ID` with exit `2`. |
| `pubrun status -v` | Verbose listing with PID, hostname, scheduler details (when present), RSS, CPU, events, signals, reconciliation summary (when reconciled), and directory. |
| `pubrun status <run-id>` | Detailed inspection of a single run (supports recency index, ID prefix, or directory path), including reconciliation adapter, reason, confidence, timestamp, and detail when `reconciliation.json` is present. |

**Options:**

| Flag | Description |
|---|---|
| `--dir PATH` | Override the output directory to scan (default: configured `output_dir`, `PUBRUN_OUTPUT_DIR`, or `./runs`). Cannot be combined with `--all-roots`. |
| `--all-roots` | List runs across all registered run roots grouped by canonical directory. Under `--json`, emits `{"schema_version", "pubrun_version", "total_runs", "matched_runs", "roots", "runs", ["array_groups"], ["reconciliation_summary"]}` with a `"root"` field on each run object. Bare `pubrun status --json` and `pubrun status --jsonl` without `--all-roots` always stay strictly local (no cross-root fallback). |
| `--job JOB_ID` | Filter and drill down into individual runs matching scheduler `array_job_id`, `job_id`, or `run.group_id` (always ungrouped with a right-aligned `TASK` column). Cannot be combined with a positional `RUN_ID` (exits `2`). |
| `--group`, `--no-group` | Force or disable scheduler array and `group_id` rollup grouping (last flag wins; overrides `PUBRUN_GROUP_ARRAYS` and `[display].group_arrays`). When grouping is active, `-n N` caps top-level grouped items (`array_groups` + standalone runs) in both text and `--json` mode, including all constituent tasks of selected groups in `runs`; pass `--no-group -n N` to cap individual runs strictly to `N`. |
| `--reconcile` | Reconcile unfinalized runs out of band via pluggable adapters (built-in Slurm, PBS, LSF, SGE, and local PID/`boot_id`/cgroup adapters) and persist immutable write-once `reconciliation.json` sidecars (Portable Operating System Interface (POSIX) epoch floats) without mutating `manifest.json`. CLI-only: never runs during `import pubrun` or plain `pubrun status`. Validates CLI filter and limit arguments fail-closed before running adapters or writing any sidecar, suppresses implicit empty-local `fallback_on_empty` (use `--all-roots` explicitly to reconcile across registered roots), routes adapter warnings to Standard Error (`stderr`), and composes with `<RUN_ID>`, `--dir`, `--all-roots`, `--job`, `--group`/`--no-group`, `-s`/`-S`, `-v`, `--json`, and `--jsonl`. |
| `-v`, `--verbose` | Show detailed information for each run in the listing |
| `--utc` | Display timestamps in UTC (`YYYY-MM-DD HH:MM` with a trailing `Z` suffix) instead of local time. Timestamps are always stored as UTC epochs; this only affects display. Also available on `pubrun show` (which omits the `Z` suffix), `pubrun roots`, and `pubrun res`/`cpu`/`mem`. |
| `--json` | Emit strict versioned JSON to `stdout` (`{"schema_version", "pubrun_version", "total_runs", "matched_runs", "runs", ["array_groups"], ["reconciliation_summary"]}` for a single-root listing, `{"schema_version", "pubrun_version", "total_runs", "matched_runs", "roots", "runs", ["array_groups"], ["reconciliation_summary"]}` with `--all-roots`, or `{"schema_version", "pubrun_version", "run": {...}, ["reconciliation_summary"]}` when `RUN_ID` is given). Per-run `"scheduler"`, `"group_id"`, `"reconciliation"` (`adapter`, `status`, `reason`, `confidence`, `reconciled_at_utc`, `detail`, `sidecar`), top-level `"array_groups"`, and top-level `"reconciliation_summary"` (`inspected`, `reconciled`, `already_reconciled`, `still_running`, `unresolved`, `skipped_finalized`, `errors`, `adapters_used`, `warnings`) are included additively only when present. Cannot be combined with `--jsonl` (exits `2`). |
| `--jsonl` | Emit strict versioned JSONL to `stdout`, one per-run record per line with `"schema_version"`, `"pubrun_version"`, and `"record_type": "run"` (preserving `"index"` on single-run lookups, `"root"` under `--all-roots`, and additive `"reconciliation"` when present). Writes empty `stdout` when zero runs match, and bare `pubrun status --jsonl` stays strictly local with no cross-root fallback. Cannot be combined with `--json` (exits `2`). |
| `-f`/`--filter`, `-F`/`--not-filter`, `-s`/`--status`, `-S`/`--not-status`, `--older-than`, `--exit-code`, `-n`/`--limit` | See [Standard run filters](#standard-run-filters). When combined with `--reconcile`, scope filters (`-f`, `-F`, `--older-than`, `--job`) narrow which unfinalized runs are reconciled, while outcome filters (`-s`, `-S`, `--exit-code`) and `-n` are applied after reconciliation so newly reconciled statuses match accurately. |

**Out-of-band reconciliation (`--reconcile`):**

`pubrun status --reconcile` runs strictly from the CLI; neither `import pubrun` nor plain `pubrun status` ever invokes reconciliation adapters. Before inspecting or querying any run, `--reconcile` validates all CLI filters and limits fail-closed so an invalid option exits non-zero without querying external schedulers or writing any sidecar. For each unfinalized run in scope that resolves to a terminal state, `pubrun` writes `reconciliation.json` once atomically (never overwriting an existing sidecar, refusing symlinks, storing timestamps as finite POSIX epoch floats, and never modifying `manifest.json`). Adapter warnings (such as a missing `squeue`, `qstat`, `bjobs`, or `qacct` binary, or a timeout) go to `stderr` so `--json` and `--jsonl` `stdout` stay valid JSON, while text mode appends a one-line `Reconciliation:` summary footer. PBS, LSF, and SGE verdicts carry `medium` confidence, so `pubrun clean` still requires `--force-remote-locks` for those runs when the lock belongs to another host; see [HPC](hpc.md).

**Status Values:**

| Status | Meaning |
|---|---|
| `completed` | Run finished successfully (manifest exists with outcome `"completed"`, or `reconciliation.json` recorded `"completed"`) |
| `failed` | Run finished with an error (manifest exists with outcome `"failed"`, or `reconciliation.json` recorded `"failed"`) |
| `interrupted` | Run received a termination signal (SIGINT, SIGTERM, or SIGHUP), or `reconciliation.json` recorded `"interrupted"` (for example cancelled or preempted) |
| `broken pipe` | Run completed but received SIGPIPE (downstream reader closed) |
| `running` | Lock file exists and the process is still alive |
| `crashed` | Lock file exists and the process is dead (killed without cleanup), or `reconciliation.json` recorded `"crashed"` (for example OOM kill, timeout, node failure, or host reboot) |
| `ghost` | Run entered ghost mode (filesystem write failure) |

**Example:**
```bash
pubrun status                           # List all runs
pubrun status -v                        # Detailed listing
pubrun status a3f9                      # Inspect run by ID prefix
pubrun status --dir /shared/runs        # Scan a different directory
pubrun status -n 10                     # Show last 10, full summary
pubrun status --reconcile               # Reconcile unfinalized runs in the local root
pubrun status --reconcile --job 42000 -s crashed  # Reconcile array tasks and show crashes
pubrun status --reconcile --all-roots --json      # Reconcile across registered roots as JSON
```

The listing ends with a colored summary line showing total run count, date range, status frequencies, and non-zero exit codes:

```
504 runs | 2026-05-31 13:57 to 2026-07-04 14:31
  488 completed, 10 interrupted, 3 crashed, 3 broken pipe | exit 1: 10
```

When using `-n` to limit displayed rows, the summary still reflects all runs (with "(showing N)" appended).

For running processes, the inspect view also shows live RSS memory and CPU usage (cross-platform: Linux, macOS, Windows).

---

### `ui`: Interactive Dashboard

Launches the terminal user interface (TUI) dashboard to browse, inspect, and manage run records interactively. Tabs are `Run Details`, `Console Logs`, `Resources` (CPU/memory usage), `Semantic Diff`, `Actions & Citations`, and `Project Config`.

Requires the optional TUI extra: `pip install "pubrun[tui]"` (requires Python `>=3.8.1`, while core `pubrun` requires Python `>=3.8`).

```bash
pubrun ui [--dir PATH]
```

**Aliases:** `tui`, `gui`

**Options:**

| Flag | Description |
|---|---|
| `--dir PATH` | Override the directory containing the runs (default: configured `output_dir`, `PUBRUN_OUTPUT_DIR`, or `./runs`) |

**Keyboard shortcuts:**

| Key | Action |
|---|---|
| `1` - `6` | Switch workspace tabs (`Run Details`, `Console Logs`, `Resources`, `Semantic Diff`, `Actions & Citations`, `Project Config`) |
| `Up` / `Down` | Move through the runs list in the sidebar |
| `Enter` | Open the highlighted run |
| `Tab` / `Shift+Tab` | Move focus forward or backward |
| `r` | Jump directly to the `Resources` tab |
| `/` | Focus the sidebar run search box |
| `?` | Show the keyboard shortcuts help dialog |
| `Ctrl+S` | Toggle the runs sidebar |
| `Ctrl+R` | Refresh the runs list and diff dropdowns from disk |
| `Ctrl+Q` | Quit the Pubrun TUI Manager |
| `Esc` | Close an open dialog |

**Resources view:** selecting a run populates the **Resources** tab with peak/avg/min CPU and
memory usage (main process, and the process tree when captured), a compact sparkline of each over
the run's lifecycle (the same per-sample data `pubrun res` uses), and the manifest resource summary
(system RAM, load average, node iowait, and I/O counters when present). Press `r` to jump to it.
Runs with no resource samples (very short runs, or capture off) show a clear message.

**Reproducibility and reconciliation view:** `Run Details` includes a `REPRODUCIBILITY & EVIDENCE`
section with the same summary `pubrun show` prints (categories needing attention, inherited parent
sections, next step, and the non-guarantee note). Browsing runs never starts a live preflight
comparison; use `pubrun inspect --preflight` for that. A run that is still in progress shows a
note instead. When an unfinalized run carries a valid `reconciliation.json` sidecar, `Run Details`
also displays a `RECONCILIATION` block (adapter, reconciled status, reason, confidence, timestamp,
and sanitized detail).

**Actions, cleanup guards, and Project Config:** When a run's rerun command contains `[REDACTED]`
placeholders, `Actions & Citations` shows a separate advisory below the command while keeping the
copied command unchanged. Single-run deletion and bulk prune enforce the same safety guards as
`pubrun clean`: a remote-locked run is deleted only when a valid `high`-confidence
`reconciliation.json` sidecar matches the run's `run_id`. Because the TUI provides no
`--force-remote-locks` override, runs with `medium`-confidence or `low`-confidence sidecars or
unreconciled remote locks are refused/skipped and must be removed from the CLI with
`pubrun clean --force-remote-locks`. The `Project Config` tab edits `.pubrun.toml` atomically,
validating regex settings before saving and preserving `${VAR}` templates.

**Example:**
```bash
pubrun ui
pubrun gui
```

---

## Diagnostic Flags

These flags can be used independently of any subcommand.

### `--version`

Prints the installed pubrun version and exits.

```bash
pubrun --version
```

### `--create-config [DEST]`

Bootstraps a fully commented `.pubrun.toml` configuration file.

```bash
pubrun --create-config                    # Interactive: asks local vs global
pubrun --create-config .pubrun.toml       # Direct: writes to specified path
```

- If no destination is given, an interactive prompt offers Local (`./.pubrun.toml`) or Global (`~/.config/pubrun/config.toml`).
- If no `DEST` is given on a non-interactive stream, `--create-config` exits `1` instead of prompting; scripts must pass `DEST` explicitly.
- Refuses to overwrite an existing file.

### `--show-config` (deprecated)

Prints the complete built-in default configuration to the terminal.

```bash
pubrun --show-config
```

> **Deprecated:** use `pubrun show default config` instead. `--show-config` still works but prints
> a deprecation notice to stderr and will be removed in a future release. To see the *resolved*
> configuration (defaults plus your overrides) rather than just the defaults, use
> `pubrun show config`.

### `--info`

Prints an import-mode diagnostic block (the active mode, its behavior flags `auto_start`, `global_hooks`, `patch_subprocesses`, `patch_console`, `force_console` (`True` in `full` mode and `False` otherwise), the configured `[console].capture_mode` line with an explanatory note, `signal_hooks`, and any `PUBRUN_IMPORT_MODE` environment override), followed by a `Live Probe Invocation` block (labeled as the `pubrun --info` process itself, not a recorded run) with invocation details and hardware probe output as JSON. Use `pubrun --version` for the installed version and `pubrun show config` for the resolved configuration.

```bash
pubrun --info
```

### `--run-tests`

Executes the built-in self-test suite to verify the installation.

```bash
pubrun --run-tests
```

---

## Exit Codes

All seven read commands (`status`, `show`/`report`, `inspect`, `diff`, `methods`, `roots`, `res`/`resources`/`cpu`/`mem`) enforce a uniform `0` / `1` / `2` exit-code contract:

| Code | Meaning |
|---|---|
| `0` | Success (including valid zero-record `--jsonl` streams that write zero bytes to `stdout`) |
| `1` | Operational or data error (missing or corrupt manifest, invalid path, lock-only non-logs run, invalid `res --last` duration, config already exists, `pubrun run` with no command after `--`, non-interactive `clean`/`combined`/`--create-config` refusal, `combined` exceeding 500 MB without `--force`, `bundle` share-safety or verification failure, or an invalid `-s`/`-S` status, negative `-n`/`--limit`, or unparseable/negative `--older-than`), or a triggered `--strict` / `--fail-on` threshold on `inspect`, `rerun --preflight`, or `self-check` |
| `2` | Invalid command-line arguments, an unknown subcommand (the error message ends with a `"Did you mean: ...?"` suggestion when a close match exists), or an unsupported flag combination: `--json` combined with `--jsonl`, `diff --json`/`--jsonl`/`--git-diff` with `--export`, `roots --json`/`--jsonl` with `add`/`remove`/`prune`, `bundle` incompatible flags or invalid `--redact-pattern`, `completion --dest` without `--install`, unknown or multiple `show` sections, `inspect --last-failed` with `RUN_DIR` or `-s`/`-S`, `status --all-roots` with `--dir` or `RUN_ID`, `status --job` with `RUN_ID`, a positional `RUN` selector combined with run-filter flags (`-f`, `-F`, `-s`, `-S`, `--older-than`, `--exit-code`, `-n`) on `status`, `show`/`report`, `inspect`, `rerun`, `methods`, or `res`/`resources`/`cpu`/`mem`, `rerun --strict`/`--fail-on`/`--json` without `--preflight`, or `pubrun exec` with a missing command, blank `--input`/`--output`, or invalid `--sample-interval` |
| child exit code | For `pubrun run` and `pubrun exec`, returns the child process's exit code directly |
| `126` | For `pubrun exec`, the target path is a directory or lacks execute permission (non-executable). `pubrun run` returns `126` only when `subprocess.Popen` raises `IsADirectoryError`; when `subprocess.Popen` raises `PermissionError` (`EACCES`, which occurs on Linux and macOS for non-executable files and directories), `pubrun run` exits `127` instead |
| `127` | For `pubrun run` and `pubrun exec`, the target command could not be found. In `pubrun run`, `PermissionError` from `subprocess.Popen` also exits `127` for both a non-executable file and (on platforms such as Linux where `execve` reports `EACCES`) a directory target |
| `128+N` | For `pubrun run` and `pubrun exec`, the child process was terminated by POSIX signal `N` (for example `143` for `SIGTERM`, signal 15) |
| `130` | For `pubrun run` and `pubrun exec`, interrupted by `Ctrl+C` (`SIGINT` / `KeyboardInterrupt`) |

`pubrun bench` returns the benchmark harness's nonzero exit code directly; it does not apply the `126`, `127`, `128+N`, or `130` exit-code mappings used by `pubrun run` and `pubrun exec`.

---

[README](../README.md) | [Architecture](architecture.md) | [Functional Spec](functional_spec.md) | [API](api.md) | [CLI](cli.md) | [Configuration](configuration.md) | [Manifest](manifest.md) | [Performance](performance.md) | [Research Use](research-use.md) | [HPC](hpc.md) | [Changelog](../CHANGELOG.md)
