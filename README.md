[README](https://github.com/fariello/pubrun/blob/main/README.md) | [Architecture](https://github.com/fariello/pubrun/blob/main/docs/architecture.md) | [Functional Spec](https://github.com/fariello/pubrun/blob/main/docs/functional_spec.md) | [API](https://github.com/fariello/pubrun/blob/main/docs/api.md) | [CLI](https://github.com/fariello/pubrun/blob/main/docs/cli.md) | [Configuration](https://github.com/fariello/pubrun/blob/main/docs/configuration.md) | [Manifest](https://github.com/fariello/pubrun/blob/main/docs/manifest.md) | [Performance](https://github.com/fariello/pubrun/blob/main/docs/performance.md) | [Research Use](https://github.com/fariello/pubrun/blob/main/docs/research-use.md) | [HPC](https://github.com/fariello/pubrun/blob/main/docs/hpc.md) | [Changelog](https://github.com/fariello/pubrun/blob/main/CHANGELOG.md)

# pubrun

> **Reproducible runs: know exactly what any run did, and compare any two of them. Automatic provenance and environment capture, from a single `import pubrun`.**

`pubrun` is the reproducibility and provenance component you drop into any Python run: a one-off script, a nightly job, a data pipeline, or a step in a larger ML or scientific workflow. With one `import pubrun` (no config, no infrastructure, no framework) it captures the full **provenance** of a run (a complete record of how it happened: code version, dependency graph, hardware, environment, inputs, logs, exit status, resource usage) into a structured `manifest.json`, then lets you diff any two runs to see exactly what changed. Zero runtime dependencies[^1], non-intrusive ([it never alters, slows, or crashes your program](https://github.com/fariello/pubrun/blob/main/docs/performance.md)), and it scales from a laptop to a thousand-node cluster.

pubrun does one thing well: it makes runs trustworthy. It is **not** an orchestrator, scheduler, or serving platform. It is the provenance layer you use *inside* your pipeline, alongside whatever runs it.

It grew up in scientific and ML workflows, but it is useful for **any** run you would ever want to reproduce, compare, or explain, from a 20-line script to a thousand-node cluster.

[^1]: On Python 3.11+, pubrun uses only the standard library. On Python 3.8-3.10, the sole runtime dependency is `tomli` (a backport of the standard-library `tomllib`).

## Installation

Available on [PyPI](https://pypi.org/project/pubrun/):

```bash
pip install pubrun
```

On Python 3.8-3.10, this also installs `tomli` (a backport of the standard-library `tomllib`). On Python 3.11+, there are zero runtime dependencies.

## Quick Start

```python
import pubrun  # That's it 90% of the time!
```
or
```bash
pubrun -h  # Lots of info here.
```
That's it. No frameworks, no heavy integrations, no syntax hijacking.
When the script exits, `pubrun` silently writes a structured, lightweight **manifest** for the run into your local `./runs/` directory.

> [!NOTE]
> **Console capture**: By default, `pubrun` does NOT wrap stdout/stderr (`capture_mode = "off"`). To enable output logging, set `capture_mode = "standard"` in `.pubrun.toml`, or use `import pubrun.noauto as pubrun` followed by `pubrun.start(console={"capture_mode": "standard"})`. Passing `console=` to `pubrun.start()` after a plain `import pubrun` leaves console capture off because the default auto import mode has already started the run. When enabled, your terminal output is unchanged, and a timestamped copy is saved alongside the manifest. See [Configuration](https://github.com/fariello/pubrun/blob/main/docs/configuration.md) for details.

See [CLI Reference](https://github.com/fariello/pubrun/blob/main/docs/cli.md) and [API Reference](https://github.com/fariello/pubrun/blob/main/docs/api.md) for full details.

## Is pubrun for me?

Almost certainly yes, if you run Python and would ever want to reproduce, compare, or explain a run:

- **New here, or running an everyday script, data job, or scraper?** See [why pubrun helps a plain script or data job](https://github.com/fariello/pubrun/blob/main/docs/research-use.md), then try the worked example below.
- **Running HPC array jobs, large pipelines, or ML training and evaluation?** See [using pubrun at scale and in ML/scientific pipelines](https://github.com/fariello/pubrun/blob/main/docs/hpc.md).

### Examples

The [`examples/`](https://github.com/fariello/pubrun/tree/main/examples) directory has runnable scripts, from trivial to real, so you can find your own use and climb from there:

- **A trivial script:** [`examples/00_auto_start.py`](https://github.com/fariello/pubrun/blob/main/examples/00_auto_start.py) (add provenance to any script in one import; see [`examples/01_minimal_start_stop.py`](https://github.com/fariello/pubrun/blob/main/examples/01_minimal_start_stop.py) for explicit `start()`/`stop()`).
- **A data or analysis run:** [`examples/minimal-research-workflow/`](https://github.com/fariello/pubrun/tree/main/examples/minimal-research-workflow) (a full round trip on synthetic data: run, inspect, diff two runs, extract a rerun command).
- **Recording inputs and outputs** (ETL, scrapers, file-producing jobs): [`examples/12_external_file_provenance.py`](https://github.com/fariello/pubrun/blob/main/examples/12_external_file_provenance.py) (`register_input()`/`register_output()`), and [`examples/07_file_capture.py`](https://github.com/fariello/pubrun/blob/main/examples/07_file_capture.py) for detection of input files named on the command line.
- **Comparing two runs:** [`examples/08_diff_engine.py`](https://github.com/fariello/pubrun/blob/main/examples/08_diff_engine.py).
- **An HPC array job:** [`examples/13_hpc_array_meta_ref.py`](https://github.com/fariello/pubrun/blob/main/examples/13_hpc_array_meta_ref.py) (simulated Slurm job array sharing one `pubrun meta` parent snapshot through `PUBRUN_META_REF`, with array rollup, per-task drill-down, hydration, and task-to-task diff; see [HPC](https://github.com/fariello/pubrun/blob/main/docs/hpc.md) for cluster guidance).
- **An ML training and evaluation run:** [`examples/14_ml_train_eval.py`](https://github.com/fariello/pubrun/blob/main/examples/14_ml_train_eval.py) (offline baseline and tuned runs using phases, annotations, registered model outputs, evaluation reports, and `pubrun diff`).
- **Wrapping a non-Python step and sharing the result:** [`examples/15_exec_and_bundle.py`](https://github.com/fariello/pubrun/blob/main/examples/15_exec_and_bundle.py) (`pubrun exec` with explicit input, output, and label, followed by `pubrun bundle` export, `--verify`, and secret and identity redaction checks).

See [`examples/`](https://github.com/fariello/pubrun/tree/main/examples) for the full set (`00_*` through `15_*`, plus a `verify_all.py` harness).

## Features

- **Automatic Provenance Capture**: Records code version (git), the dependency graph, hardware specs, environment, inputs, logs, exit status, and resource usage into a structured, **schema-validated** `manifest.json`, without manual configuration.
- **Wrap Any Non-Python Executable**: Track Rust, C++, R, DuckDB, shell, or container runs with `pubrun exec -- COMMAND [ARGS...]`, capturing executable identity, process-tree RSS/CPU, explicit `--input`/`--output` provenance, and TTY-safe signal forwarding into the same schema-validated `manifest.json`.
- **Run-to-Run Comparison**: Semantically diffs two runs (`pubrun diff`, at basic / standard / deep depth) so you can see exactly what changed between them.
- **Codebase Drift Detection**: Compares the current code state against a run's snapshot to highlight changes.
- **Reproduce a Run**: Extracts the initialization commands needed to replicate a run's environment (`pubrun rerun`).
- **Secret Redaction**: Automatically detects and redacts passwords, tokens, and API keys in environment variables and CLI arguments *before* the manifest is written.
- **Scales from Laptop to Cluster**: Keeps provenance cheap across thousands of jobs on an HPC cluster: instead of each job re-recording the shared environment, jobs reference one parent snapshot. (See [HPC](https://github.com/fariello/pubrun/blob/main/docs/hpc.md) for `PUBRUN_META_REF` and the mechanics.)
- **Publication-Ready Methods**: Optionally generates LaTeX/Markdown methodology blocks from a run (`pubrun methods`), handy when a run needs to become a paper's Methods section.
- **Portable Share-Safe Provenance Bundles**: Exports one or more runs into self-contained `.zip` or `.tar.gz` archives (`pubrun bundle`) with optional Research Object Crate (RO-Crate) 1.1 JSON-LD metadata, guarded by a fail-closed share-safety gate that redacts secrets, home paths, usernames, and hostnames and supports standalone in-memory verification (`--verify`).

## In Action

### Run status and Slurm array rollups (`pubrun status`)

![pubrun status output showing completed runs, failed runs, and a Slurm array rollup](https://raw.githubusercontent.com/fariello/pubrun/main/docs/assets/pubrun-status.svg)

### CPU and memory utilization over a run (`pubrun res`)

![pubrun res output showing peak/average/minimum RSS memory, CPU utilization, system metrics, and ASCII history charts](https://raw.githubusercontent.com/fariello/pubrun/main/docs/assets/pubrun-res.svg)

### Semantic diff across runs (`pubrun diff`)

![pubrun diff output showing metadata, git commit, argument, phase timing, data file, and resource deltas between two runs](https://raw.githubusercontent.com/fariello/pubrun/main/docs/assets/pubrun-diff.svg)

### Interactive terminal dashboard (`pubrun ui`)

![pubrun ui dashboard showing the runs sidebar and Run Details tab](https://raw.githubusercontent.com/fariello/pubrun/main/docs/assets/pubrun-tui-dashboard.svg)

![pubrun ui Resources tab showing RSS memory and CPU utilization sparklines alongside manifest resource metrics](https://raw.githubusercontent.com/fariello/pubrun/main/docs/assets/pubrun-tui-resources.svg)

## The Problem

Real runs depend on implicit state: the exact code, dependency versions, hardware, and environment that produced a result. Six months later, when a nightly job starts failing, or you need to know which version of your script produced last quarter's output, or you're comparing two runs to explain why the numbers moved (or shipping a model with confidence), that context has usually evaporated and has to be reconstructed from memory.

## The Solution

`pubrun` removes that friction by capturing the state automatically and making it comparable.

With a single `import pubrun`, the library quietly traces your run, records the code version and dependency graph, captures hardware and environment, detects codebase drift, and writes it all to a schema-validated manifest, so any run is immediately auditable, reproducible, and diffable against another. (Need a paper's Methods section from a run? `pubrun methods` will render one.)

## Built to be Trustworthy

Provenance tooling is only as trustworthy as its own engineering, so pubrun holds itself to the same bar:

- **Tested on every supported platform**: continuous integration runs the suite across Linux, macOS, and Windows on Python 3.8 through 3.14.
- **The manifest has a published contract**: its shape is defined by a JSON Schema (`schemas/manifest.schema.json`) that a conformance test enforces, so downstream tooling can rely on the format.
- **Zero runtime dependencies** on Python 3.11+ (a single `tomli` backport on 3.8-3.10), and non-intrusive by design: it never alters, slows, or crashes the program it observes.
- **A real changelog** and honest-documentation discipline: every capability claimed here is checkable against the code.

### Import Modes

By default, `import pubrun` starts tracking immediately. For more control, use namespaced import modes:

```python
import pubrun.auto as pubrun      # Explicit form of the default `import pubrun` (auto-start)
import pubrun.full as pubrun      # Capture everything, incl. console output (forces the console tee on)
import pubrun.noauto as pubrun    # Load API, start later with pubrun.start()
import pubrun.nopatch as pubrun   # Auto-start; no subprocess/console monkeypatching; standard hooks active
import pubrun.noconsole as pubrun # Auto-start; intercepts subprocesses and signals, but skips wrapping console streams
import pubrun.minimal as pubrun   # API only; no auto-start; all monkeypatches and hooks disabled
```

> **Not wrapping console streams?** In `noconsole`/`nopatch`/`minimal` (and by default in
> any mode, since `capture_mode` is `"off"`), pubrun does not tee stdout/stderr. To still
> record output, use `pubrun.print(...)`, a drop-in `print` replacement that writes to
> the run's `stdout.log` **without** monkeypatching your streams. The import mode is
> chosen once per process (first import wins); a mode that forbids console wrapping
> (`noconsole`/`nopatch`/`minimal`) cannot be re-enabled later via `start(console=...)`.
>
> Access it via the top-level package (`import pubrun; pubrun.print(...)`).

> **Silence a noisy block?** Wrap it in `with pubrun.paused(): ...` to suspend
> *recording* for that block. Output still prints and subprocesses still run,
> but the console tee and subprocess spy don't record them. It's thread-local
> (other threads keep being captured), nestable, and resumes automatically even
> on exception. Your `annotate()`/`phase()` markers and resource sampling are not
> affected. See the [API docs](https://github.com/fariello/pubrun/blob/main/docs/api.md#pubrunpaused--contextmanager).

#### Preset Modes Behavior Matrix

The matrix shows whether each mode **permits** a hook. Whether a permitted hook is
actually *active* is a separate, per-feature config decision (see the footnotes).

| Import Mode | Auto-Start | Intercept Subprocesses (`SubprocessSpy`) | Wrap Console Streams (`ConsoleInterceptor`) | Intercept Signals & Exits (`SignalExitCapture`) | Description |
| :--- | :---: | :---: | :---: | :---: | :--- |
| **`auto`** *(default)* | ✅ | ✅ | ⚠️ permitted, **off by default** | ✅ | Tracking begins automatically on import. |
| **`full`** | ✅ | ✅ | ✅ **forced on** | ✅ | Capture everything on import, including console output. Forces the console tee on regardless of config (the mirror of `noconsole`), while still respecting the Jupyter/non-TTY safety guards. |
| **`noauto`** | ❌ | ✅ | ⚠️ permitted, **off by default** | ✅ | Tracking must be started manually; the same hooks as `auto` apply once `start()` is called. |
| **`nopatch`** | ✅ | ❌ | ❌ | ✅ | Telemetry tracking begins automatically; no intrusive stdout/stderr wrapping or subprocess patching; standard exit/signal hooks remain active. |
| **`noconsole`** | ✅ | ✅ | ❌ | ✅ | Telemetry tracking begins automatically; intercepts subprocesses and signals, but skips wrapping stdout/stderr console streams. |
| **`minimal`** | ❌ | ❌ | ❌ | ❌ | API only; tracking must be started manually; all patches and hooks are disabled (zero-footprint mode). |

**Footnotes:**

- **Console wrapping is OFF by default in every mode EXCEPT `full`.** For the other
  modes the mode only *permits* console wrapping; the tee activates only when
  `[console].capture_mode` is set to `"basic"`/`"standard"`/`"deep"` (default `"off"`).
  `nopatch`/`noconsole`/`minimal` forbid it regardless of `capture_mode`. **`full`
  forces it on** regardless of `capture_mode` (still subject to the Jupyter/non-TTY
  guards), the mirror of how `noconsole` forces it off.
- **Subprocess interception** is permitted in `auto`/`full`/`noauto`/`noconsole` and is
  **on by default** there (`[capture.subprocesses].enabled` defaults `true`); disable it
  via that key. **Signal/exit capture** is likewise on by default where permitted
  (`[capture.signals].enabled` defaults `true`).
- **Background resource monitoring is NOT gated by import mode.** It samples in every
  mode whenever a run is active and `[capture.resources].depth != "off"` (default
  `"standard"`), even in `nopatch` and `minimal` once `start()` has been called.
- **Import mode is an absolute imperative.** An in-code `import pubrun.<mode>` overrides
  what any environment variable or config file says about scope/hooks (e.g. `full`
  forces console on even if config sets `capture_mode = "off"`; `noconsole` forces it
  off even if config sets `"standard"`). Only the launch-time CLI override
  `pubrun run --mode <mode> -- <script>` sits above the in-code import.

Or configure project-wide in `.pubrun.toml`:

```toml
[imports]
mode = "noauto"
```

Or use the CLI wrapper to override the import mode at launch time for scripts that already `import pubrun` (or `import pubrun.<mode>`). `pubrun run` does not inject `pubrun` into scripts that never import it:

```bash
pubrun run --mode minimal -- python script.py
```

Legacy approaches still work with one caveat: `PUBRUN_AUTO_START=false` disables auto-start at import time, while `[core].auto_start = false` takes effect only in a config file that does not also set `[imports].mode` (because `[imports].mode` wins within one file). Files written by `pubrun init` or `pubrun --create-config` set `[imports].mode = "auto"`, so set `[imports].mode = "noauto"` in those files instead.

See [Configuration](https://github.com/fariello/pubrun/blob/main/docs/configuration.md) for the full `[imports]` section.

### Explicit Tracking Example

```python
import pubrun.noauto as pubrun

pubrun.start(output_dir="./custom_storage")
# ... your code ...
pubrun.stop()
```

Now extract your method paragraph for your paper:

```bash
pubrun methods --format markdown
```

### Sample Output

> ### Computational Methods
>
> Computational experiments were executed on a machine running Linux (5.15.0-91-generic) equipped with an Intel(R) Core(TM) i7-12700H and 32.0 GB of RAM. The execution environment relied on Python 3.10.12 (Cpython).
>
> Key dependencies tracked include torch (v2.0.1), numpy (v1.24.3).
>
> To facilitate computational reproducibility, the exact state of the source code was archived at Git commit `a1b2c3d4`. Environment and execution provenance were captured with pubrun v1.5.0 [1].
>
> **References:**
> [1] Fariello, G. (2026). pubrun: Low-friction execution provenance for Python research [Computer software]. https://github.com/fariello/pubrun. https://doi.org/10.5281/zenodo.20801392

> [!NOTE]
> **Windows support**: `pubrun` works on Windows, with reduced functionality in some capture and CLI paths. Process `uid` and `gid` fields are unavailable, and `os.system` interception uses shell-string parsing rather than structured argument lists. With `[capture.resources].scope = "tree"`, `pubrun` measures process-tree memory and CPU on Windows from a Toolhelp32 process snapshot; a descendant whose parent exits before a sample is not counted. System memory, load average, node iowait (`system_iowait_pct`), and per-process I/O counters (`io_counters`) are not captured because they rely on `/proc` or `os.getloadavg()`. The Unix-only signals `SIGHUP`, `SIGPIPE`, `SIGUSR1`, and `SIGUSR2` are not captured, and `artifact_durability = "strict"` skips the parent-directory `fsync`. In `pubrun exec`, Windows has no POSIX `os.wait4` `rusage` peak RSS floor, records `timing.cpu_time_seconds` as `null`, and does not perform POSIX process-group signal forwarding (`start_new_session` / `os.killpg`). In `pubrun status --reconcile`, the local adapter lacks Linux `boot_id` reboot detection and cgroup v1/v2 Out of Memory (OOM) detection.

---

## CLI Reference

The `pubrun` CLI (and its convenient shorthand alias `pbr`) provides a family of subcommands and diagnostic flags, all designed to work equally well on a developer laptop or across a Slurm array of thousands of HPC jobs. The most common are covered below; run `pubrun -h` for the full list and see the [CLI Reference](https://github.com/fariello/pubrun/blob/main/docs/cli.md) for exhaustive detail.

**Selecting a run.** Every command that takes a run (including `status` and `combined`) accepts four selector forms: a **recency index** (`1` = most recent run, `2` = second most recent, and so on), a run-id prefix, a unique substring of the run directory name (for example `pubrun show train-20260509`), or a direct run directory or `manifest.json` path. For example, run `pubrun show 1`, `pubrun res 2`, or `pubrun diff 1 2`; `pubrun status` prints the recency index in a leading `#` column. See [Selecting a run](https://github.com/fariello/pubrun/blob/main/docs/cli.md#selecting-a-run) for the complete selector table.

**Output conventions.** Status lines use consistent, `NO_COLOR`-aware prefixes (`[INFO ]`, `[ OK  ]`, `[WARN ]`, `[ERROR]`, `[DEBUG]`) so output is easy to scan and grep (match on the level word, not the brackets). All seven read commands (`status`, `show`, `inspect`, `diff`, `methods`, `roots`, and `res`) also support strict Request for Comments (RFC) 8259 `--json` and `--jsonl` output carrying top-level `schema_version` (`"1.0"`) and `pubrun_version` on `stdout`, with warnings routed to `stderr` and deterministic `0`/`1`/`2` exit codes (`--json` and `--jsonl` cannot be combined; exits `2`).

### `pubrun init`
Initialize pubrun in the current project (writes a commented `.pubrun.toml`) and prints getting-started guidance.
```bash
pubrun init
```

### `pubrun completion`
Generate zero-dependency shell tab-completion scripts for `pubrun` (and its `pbr` alias) directly from the live CLI parser (`bash`, `zsh`, `fish`, or `powershell`), or write them to your user completion directory with `--install` (`--dest PATH` overrides the destination).
```bash
eval "$(pubrun completion bash)"                                        # Enable in current bash session
eval "$(pubrun completion zsh)"                                         # Enable in current zsh session
pubrun completion fish | source                                         # Enable in current fish session
pubrun completion powershell | Out-String | Invoke-Expression           # Enable in current PowerShell session
pubrun completion bash --install                                        # Write to user completion directory
```

### `pubrun report-bug` / `pubrun feedback`
Open the GitHub issue tracker (on interactive graphical sessions; pass `--no-browser` to print the URL only) and print environment diagnostics for copy-pasting. `feedback` is an alias of `report-bug` using the same flow.
```bash
pubrun report-bug [--no-browser]
pubrun feedback [--no-browser]
```

### `pubrun cite`
Generates the bibliographic citation for crediting this library in your paper.
```bash
pubrun cite --style bibtex
```

### `pubrun self-check`
Report-only checks of the **current machine** for pubrun performance/config pitfalls and install health (network filesystems, low RAM, high load, wedged/slow mounts, config errors). Never modifies anything. By default it **itemizes each check** (one `[ OK  ]`/`[WARN ]` line + a timing footer); `--quiet` prints just a one-line verdict.
```bash
pubrun self-check                    # itemized: what was checked + each outcome + timing
pubrun self-check --show-suggestions # add how to address each concern (-v)
pubrun self-check --quiet            # one-line verdict only
pubrun self-check --json             # full structured result (checks + findings)
pubrun self-check --strict           # exit non-zero if any warning fired
```

### `pubrun inspect`
Assess a run's reproducibility evidence and diagnose failed or crashed runs (GPU OOM, host OOM, disk space/quota, timeout, signal abort, and network I/O wait, including lock-only crashes without a `manifest.json`). Pass `--last-failed` to target the most recent failed or crashed run automatically, `-v` for full itemized evidence, `--preflight` for a read-only offline comparison against the current environment, or `--json`/`--jsonl` for versioned machine-readable output.
```bash
pubrun inspect [RUN_DIR] [--show-suggestions] [--preflight] [--json | --jsonl]
pubrun inspect --last-failed -v
```

### `pubrun bench`
Run the pubrun overhead benchmark suite directly from a `pip`-installed wheel in any working directory with no extra runtime dependencies (auto-detects a high-performance computing (HPC) scheduler, Slurm/PBS/LSF/SGE, and offers to submit the job to a compute node). Every run starts with an uncaptured **baseline pass** (pubrun absent), then N measured passes: `--quick` (2x15), `--full`/default (3x30), or `--rigorous` (5x50). Results default to `./pubrun-bench-results/` outside a source checkout, `benchmarks/results/` inside one, or `PUBRUN_RESULTS_DIR` when set.
```bash
pubrun bench                        # default: baseline + 3 passes x 30 iterations
pubrun bench --quick                # baseline + 2 x 15
pubrun bench --rigorous             # baseline + 5 x 50 (tight CIs; can be slow)
pubrun bench --contribute           # publish the result to GitHub after the run (no prompt)
pubrun bench --unredacted           # also keep a private, identifying copy for local debugging
```

**Contribute a benchmark result.** By default `pubrun bench` writes only a redacted, share-safe file
(`*.redacted.json`); pass `--unredacted` if you also want the identifying copy for your own analysis.
After a run pubrun runs a share-safety check and, on an interactive terminal, offers to publish the
redacted result to GitHub for you (press Enter to accept). Publishing uses the GitHub CLI (`gh`): it
creates an unlisted Gist of the redacted file and opens an issue linking it, or embeds the JSON inline
when small. If `gh` is not installed or authenticated, pubrun tells you how to set it up or attach the
file in a browser instead. On a High-Performance Computing (HPC) login node, `pubrun` detects the batch
scheduler (Slurm, PBS, LSF, or SGE; override with `--scheduler`) and offers to submit the job to it.
For Slurm, accepting also waits for the job and then contributes from the login node; for PBS, LSF, and
SGE (or if a Slurm wait is interrupted), `pubrun` submits the job and exits so you can contribute the
written `*.redacted.json` file later with `pubrun bench --submit-file <path>`. A validate-only check on
the issue posts a pass/fail receipt. Use `--no-contribute` to never offer publishing, or `--prepare-submission` to stage
the safe file in a clean `pubrun-share/` folder for a manual browser attach. See [Performance](https://github.com/fariello/pubrun/blob/main/docs/performance.md) for current single-machine measurements; multi-machine representative overhead tables are still awaiting community submissions.

### `pubrun bundle`
Exports one or more tracked runs into a portable, share-safe `.zip` or `.tar.gz` provenance bundle with a SHA-256 inventory (`bundle_manifest.json`) and optional Research Object Crate (RO-Crate) 1.1 JSON-LD metadata (`ro-crate-metadata.json`). A fail-closed share-safety gate redacts secrets, home paths, usernames, hostnames, and custom `--redact-literal`/`--redact-pattern` needles and writes zero archive files if any leak survives. Pass `--verify ARCHIVE` to verify an existing bundle archive in memory without extracting it to disk.
```bash
pubrun bundle                                                      # Latest run to .zip
pubrun bundle 1 2 -o study.tar.gz --ro-crate --license CC-BY-4.0   # Multi-run tar.gz with RO-Crate 1.1
pubrun bundle --all -s completed -n 5 -o batch.zip --include-logs  # Filtered batch with redacted logs
pubrun bundle --verify study.tar.gz --json                         # In-memory integrity + share-safety check
```

### `pubrun clean`
Interactively delete old run directories. Lists candidates with age and size, then prompts for confirmation. On shared storage, `pubrun clean` skips runs whose `.pubrun.lock` belongs to another host unless a valid `high`-confidence `reconciliation.json` sidecar matches the run or you pass `--force-remote-locks` (see [HPC Out-of-Band Reconciliation](https://github.com/fariello/pubrun/blob/main/docs/hpc.md#out-of-band-reconciliation-pubrun-status---reconcile)).
```bash
pubrun clean                        # Interactive: list and confirm
pubrun clean --older-than 7d --yes  # Non-interactive: delete every non-running run older than 7 days
pubrun clean --status crashed --yes # Delete all crashed runs
pubrun clean --dry-run              # Preview what would be deleted
```

### `pubrun combined`
Interleave stdout and stderr logs chronologically from one or more runs.
```bash
pubrun combined [RUN_ID ...] --output combined.log
```

### `pubrun diff`
Generates a semantic comparison between two execution traces, highlighting phase timing (`events.jsonl`), path-keyed `data_files`, and resource/node contention deltas alongside structural manifest changes. `--standard` (the default) filters volatile noise and **summarizes** high-volume sections (e.g. subprocess counts) so it stays concise; `--basic` shows only high-signal user-facing changes; `--deep` shows everything. Add `--table` for a compact aligned view, `--git-diff` for an opt-in read-only code diff between recorded commits, or `--json`/`--jsonl` for versioned machine-readable output.
```bash
pubrun diff ./runs/pubrun-A ./runs/pubrun-B          # standard (default)
pubrun diff A B --basic --table                      # concise, tabular
pubrun diff A B --git-diff                           # include read-only git code diff
pubrun diff A B --json                               # versioned JSON report (--jsonl for per-change lines)
```

### `pubrun exec`
Wrap any arbitrary non-Python or external executable (Rust, C++, R, DuckDB, shell scripts, or container runtimes) with schema-valid manifest recording, executable identity (path, magic-byte format, bounded SHA-256, container image, and allowlisted runtime version), process-tree RSS/CPU monitoring, explicit `--input`/`--output` file provenance across all six `--file-level` levels (`none`, `name`, `stat`, `realpath`, `sample_hash` for bounded 3x1 mebibytes (MiB) `sampled_3x1mib_v1` digests and `mtime`-free `dir_fingerprint_v1` directory fingerprinting, and `hash` for full SHA-256), `PUBRUN_PARENT_RUN_ID` double-tracking protection, and TTY-safe signal forwarding. (Use `pubrun run --mode ...` only to override the import mode of a Python script that already runs `import pubrun`.)
```bash
pubrun exec -- ./target/release/solver --threads 8
pubrun exec -i data/in.csv -o out/model.rds --file-level hash -- Rscript fit.R data/in.csv out/model.rds
pubrun exec -i data/dataset_dir -o out/summary.parquet --file-level sample_hash -- duckdb -c "COPY (SELECT * FROM 'data/dataset_dir/*.parquet') TO 'out/summary.parquet'"
pubrun exec -- docker run --rm alpine:3.20 /bin/sh -c 'echo ok'
```

### `pubrun meta`
Generates a standalone environment snapshot for HPC parent-child hydration.
```bash
pubrun meta --out ./runs/meta.json --deep
```

### `pubrun methods`
Translates raw JSON diagnostic payloads into publication-ready methodology paragraphs (Markdown or LaTeX), or emits versioned structured output with `--json` / `--jsonl`.
```bash
pubrun methods [RUN_DIR] --format markdown|latex [--json | --jsonl]
```

### `pubrun show`
A diagnostic viewer that surfaces execution timing, hardware, dependencies, and codebase drift. Pass an optional section (`logs`, `env`, or `packages`) before or after the run selector (`pubrun show 1 env` or `pubrun show env 1`), use the standard run filters (`-n`, `-f`, `-s`) to inspect several runs, or pass `--json` / `--jsonl` for versioned structured output (`show logs --jsonl` streams unbounded log lines). (The name `report` remains as a backward-compatible alias.)
```bash
pubrun show ./runs/pubrun-A env --deep  # single run, optional section
pubrun show env 1                       # section-first form for most recent run
pubrun show -n 2 --deep                 # two most recent runs
pubrun show -f train.py --json          # structured JSON report (--jsonl for streaming records)
```

### `pubrun show config`
Inspect the resolved configuration for three contexts, and see how any ambiguity resolved (keys overridden by a higher-precedence layer are annotated; add `--all` to annotate every key's source, or `--json`/`--jsonl` for structured output).
```bash
pubrun show config [--json | --jsonl]              # what `import pubrun` would use right now, in this directory
pubrun show run config [<id>] [--json | --jsonl]   # the config a past run actually used (default: most recent)
pubrun show default config [--json | --jsonl]      # the shipped built-in defaults only
```
See the [CLI Reference](https://github.com/fariello/pubrun/blob/main/docs/cli.md) for details.

### `pubrun rerun`
Extracts the exact shell command needed to reproduce a run. Pass `--preflight` to run a read-only offline comparison of the recorded requirements against the current environment; preflight diagnostics go to stderr while stdout keeps only the command.
```bash
pubrun rerun ./runs/pubrun-A [--preflight]
```

### `pubrun res` / `pubrun cpu` / `pubrun mem`
Render resource-utilization charts over a run's lifecycle, or emit structured summaries and samples with `--json` / `--jsonl`: `res` shows the comprehensive picture (**peak/avg/min** for CPU and memory for the main process, and the process tree when captured, plus system memory/load/iowait and per-process I/O), while `cpu` and `mem` show a single focused chart. (`resources` remains as a backward-compatible alias of `res`.)
```bash
pubrun res [RUN_DIR] [--json | --jsonl]
pubrun cpu [RUN_DIR] [--json | --jsonl]
pubrun mem [RUN_DIR] [--json | --jsonl]
```

### `pubrun run`
Spawn a command with a launch-time import-mode override (`PUBRUN_RUN_MODE_OVERRIDE` and `PUBRUN_IMPORT_MODE`). The target script must already `import pubrun` (or `import pubrun.<mode>`); `pubrun run` overrides its import mode without editing source code and does not inject `pubrun` into scripts that never import it. Useful for CI, Slurm, and switching modes at launch time.
```bash
pubrun run --mode minimal -- python script.py
pubrun run --mode nopatch -- python train.py
```

### `pubrun roots`
Inspect and curate the lock-free user-level run-root registry (per-root markers stored under `$XDG_STATE_HOME/pubrun/roots` or `~/.local/state/pubrun/roots` on Linux and macOS, `%LOCALAPPDATA%\pubrun\roots` on Windows, overridable via `PUBRUN_STATE_DIR`). Non-ephemeral run output directories are registered automatically on first run startup; `pubrun roots` manages registry markers only and never deletes run directories on disk.
```bash
pubrun roots                  # List registered run roots (ok, empty, unreadable, missing)
pubrun roots --json           # Versioned JSON listing (--jsonl for one root per line)
pubrun roots add /scratch/runs
pubrun roots remove /scratch/runs
pubrun roots prune --dry-run  # Preview stale markers for missing directories (--yes to remove)
```

### `pubrun status`
Lists all runs with their current status (completed, failed, interrupted, broken pipe, running, crashed, ghost), or inspects a specific run in detail. Detects active processes via cross-platform PID liveness checks, supports multi-root scanning (`--all-roots`), scheduler array and `group_id` rollup grouping (`--group` / `--no-group`) with per-job task drill-down (`--job JOB_ID`), supports `--json` / `--jsonl` for versioned machine-readable output, and supports Command-Line Interface (CLI)-only out-of-band reconciliation (`--reconcile`) for unfinalized local, Slurm, PBS, LSF, or SGE runs via immutable write-once `reconciliation.json` sidecars that never modify `manifest.json`. PBS, LSF, and SGE verdicts are capped at `medium` confidence pending live cluster validation; see [HPC Out-of-Band Reconciliation](https://github.com/fariello/pubrun/blob/main/docs/hpc.md#out-of-band-reconciliation-pubrun-status---reconcile) and [Call for Testers](https://github.com/fariello/pubrun/blob/main/README.md#call-for-testers).
```bash
pubrun status                  # Compact table of local runs (with # index and array rollups)
pubrun status --all-roots      # Scan all registered run roots grouped by directory
pubrun status --job 42000      # Drill down into tasks of a Slurm array or named group
pubrun status --no-group       # Flat ungrouped listing (--group forces array/group rollups)
pubrun status -v               # Verbose listing with PID, RSS, CPU, events
pubrun status 1                # Inspect the most recent run (recency index)
pubrun status a3f9             # Inspect a specific run by ID prefix
pubrun status --dir /path      # Scan a non-default output directory
pubrun status --reconcile      # Reconcile unfinalized local, Slurm, PBS, LSF, and SGE runs
pubrun status --json           # Versioned JSON listing (--jsonl for one run per line)
```

### `pubrun ui`
Launches the interactive terminal user interface (TUI) dashboard to browse, inspect, and manage runs.
Note: Requires optional TUI dependencies (installable via `pip install "pubrun[tui]"` or `pip install textual rich`). Optional `pubrun[tui]` requires Python `>=3.8.1`, while core `pubrun` remains compatible with Python `>=3.8`.
```bash
pubrun ui              # Open the interactive TUI manager (aliases: tui, gui)
pubrun ui --dir /path  # Scan a non-default output directory
```

### Diagnostic Flags

| Flag | Description |
|---|---|
| `--version` | Print the installed pubrun version and exit |
| `--color`, `--no-color` | Force or disable ANSI color output (overrides `NO_COLOR` and `FORCE_COLOR`) |
| `--create-config` | Bootstrap a fully commented `.pubrun.toml` file |
| `--info` | Display import mode, invocation, and hardware/capture diagnostics |
| `--run-tests` | Execute the built-in self-test suite |

> `--show-config` is **deprecated** (hidden from `--help`); it still prints the built-in defaults but use [`pubrun show default config`](https://github.com/fariello/pubrun/blob/main/README.md#pubrun-show-config) instead.

See [CLI Reference](https://github.com/fariello/pubrun/blob/main/docs/cli.md) for full details and examples.

---

## Monitoring Runs

`pubrun` tracks the lifecycle of every run from start to finish, enabling real-time and post-hoc inspection of execution state.

### Lock Files and Liveness Detection

When a run starts, `pubrun` writes a `.pubrun.lock` file to the run directory containing the PID, start timestamp, hostname, and git commit. This file is removed when the run finalizes normally.

If a process is killed (`SIGKILL`, OOM, power loss), the lock file persists. `pubrun status` detects these orphaned runs by checking whether the recorded PID is still alive and whether its start time matches (to handle PID recycling). Runs are classified as:

| Status | Meaning |
|---|---|
| **completed** | Manifest exists, outcome is "completed" |
| **failed** | Manifest exists, outcome is "failed" |
| **interrupted** | Run received SIGINT, SIGTERM, or SIGHUP (e.g., Ctrl+C) |
| **broken pipe** | Run completed but received SIGPIPE (downstream consumer closed) |
| **running** | Lock file present, process is alive |
| **crashed** | Lock file present, process is dead |
| **ghost** | Run entered ghost mode (filesystem write failure at init) |

For unfinalized runs that died silently (such as Linux OOM kills, host reboots, or Slurm, PBS, LSF, or SGE limit kills, timeouts, and preemptions), run `pubrun status --reconcile` to classify terminal status out of band and persist an optional immutable `reconciliation.json` sidecar without mutating `manifest.json`. Because PBS, LSF, and SGE reconciliation adapters are capped at `medium` confidence pending live cluster validation, remote-locked runs reconciled by those adapters still require `pubrun clean --force-remote-locks` for deletion; see [HPC Out-of-Band Reconciliation](https://github.com/fariello/pubrun/blob/main/docs/hpc.md#out-of-band-reconciliation-pubrun-status---reconcile).

### Signal and Exit Code Capture

`pubrun` installs non-intrusive signal handlers that record OS signals (`SIGINT`, `SIGTERM`, `SIGHUP`, etc.) received during execution. These handlers **chain to any pre-existing handlers**: if the importing script has its own `SIGINT` handler, it is called normally after `pubrun` records the signal.

The process exit code is also captured at finalization. All signal and exit data appears in the `"signals"` section of the manifest:

```json
{
  "signals_received": [
    {"signal": 2, "signal_name": "SIGINT", "timestamp_utc": 1780250544.068}
  ],
  "exit_code": 0,
  "exit_exception": null
}
```

Signal capture is configurable via `[capture.signals].enabled` in `.pubrun.toml`.

### Live Process Inspection

For running processes, `pubrun status <run-id>` shows live resource usage (RSS memory and CPU percent) queried cross-platform:
- **Linux**: reads from `/proc/<pid>/status` and `/proc/<pid>/stat`
- **macOS**: queries via `ps`
- **Windows**: uses `ctypes` (`kernel32` for liveness, start time, and CPU, and `K32GetProcessMemoryInfo` / `psapi.GetProcessMemoryInfo` for RSS memory), with a legacy `wmic` fallback only if the Win32 call fails

No external dependencies are required.

---

## Advanced HPC Ecosystems (Global Hydration)

If you run thousands of array jobs across a cluster, you don't want each child run wasting time and disk logging identical dependency graphs. `pubrun` supports **parent-child manifest hydration**.

#### Step 1: Snap the Parent Cluster
On the head node, snapshot the global environment to an absolute path on shared storage:
```bash
pubrun meta --out /shared/proj/meta.json --deep
```
This generates a deep metadata map of hardware, environment variables, and the full Python package tree.

#### Step 2: Hydrate Children
In your Slurm script, reference the parent snapshot by its shared absolute path:
```bash
export PUBRUN_META_REF=/shared/proj/meta.json
python minimal_script.py
```

Allow report-time hydration to read snapshots from `/shared/proj` in `.pubrun.toml` (or in `~/.config/pubrun/config.toml`):
```toml
[report]
meta_ref_allowed_dirs = ["/shared/proj"]
```

Use an absolute path in `PUBRUN_META_REF` because a relative path resolves against each child's run directory, not the working directory. A path outside the run directory is refused with status `blocked_by_policy` unless `[report].meta_ref_allowed_dirs` lists its directory or `[report].allow_external_meta_ref = true`. When `pubrun show` or `pubrun methods` runs, this policy comes from the resolved configuration: the nearest `.pubrun.toml` or `.config/pubrun/config.toml` found by walking up from the current working directory (stopping at `$HOME` or `.git`, unless `PUBRUN_NO_CONFIG_WALK` is set) and the user config (`~/.config/pubrun/config.toml`), with no environment-variable override for `[report]` keys. The setting must therefore be visible where the report command runs.

Setting `PUBRUN_META_REF` records the reference in each child's manifest and enables
**report-time hydration**: when you run `pubrun show` or `pubrun methods`, the orchestrator
detects the `PUBRUN_META_REF`, pulls in the parent `meta.json` context, and stitches the
complete hardware and dependency picture back into any section the child did not capture. It
also compares script timestamps against the parent snapshot and warns you if **environmental
drift** has been detected.

To actually reduce per-child overhead (so children don't each re-capture the identical
hardware/dependency graph), suppress the heavy engines on the child, e.g. run with
`capture.hardware.depth = "off"` and `capture.packages.mode = "off"` in `.pubrun.toml` (or the
equivalent `pubrun.start(capture=...)` overrides). Hydration then fills those suppressed
sections back in from the parent snapshot at report time. Note that the `core.profile` setting
alone does **not** suppress capture; use the explicit `capture.*` keys.

---

## Configuration

`pubrun` supports a hierarchical configuration system (highest to lowest precedence):

1. **API overrides**: `pubrun.start(output_dir="./runs")`
2. **Environment variables**: `PUBRUN_OUTPUT_DIR=/path/to/runs`
3. **Local project config**: nearest ancestor `.pubrun.toml` or `.config/pubrun/config.toml` (bounded by `.git`, `$HOME`, mount boundaries, and world-writable directories; set `PUBRUN_NO_CONFIG_WALK=1` to restrict to the current directory; relative `[core].output_dir` anchors to the project root)
4. **User home config**: `~/.config/pubrun/config.toml` on Linux and macOS (`%APPDATA%\pubrun\config.toml` on Windows)
5. **Built-in defaults**: `default.toml` (shipped with the library)

### Generate a Configuration File
```bash
pubrun init                # Create .pubrun.toml in the current project
pubrun --create-config     # Interactive prompt (project or user-global)
```

For run-level provenance annotations in Python code, use `pubrun.register_metadata(**fields)` (stored under `extensions.metadata`) and `pubrun.register_seed(42, name="numpy")` (stored under `determinism.registered_seeds`; see the [API Reference](https://github.com/fariello/pubrun/blob/main/docs/api.md)). See [Configuration Reference](https://github.com/fariello/pubrun/blob/main/docs/configuration.md) for all settings and examples.

---

## Security & Redaction

`pubrun` automatically detects and redacts sensitive values (passwords, tokens, API keys, credentials) in both environment variables and CLI arguments before writing them to the manifest. Redaction is **destructive by default**, with no hashes generated, to prevent brute-force attacks: sensitive environment-variable values are replaced with `{"representation": "redacted"}` (or the hashed form when `[redaction].representation = "hashed"`), whereas a sensitive command-line value is always replaced by the literal string `"[REDACTED]"` regardless of `[redaction].representation`.

Both environment variable and argv redaction are independently configurable:

```toml
[redaction]
env_enabled = true    # Redact matching environment variable values
argv_enabled = true   # Redact matching CLI argument values
```

See [Configuration Reference](https://github.com/fariello/pubrun/blob/main/docs/configuration.md) for the full redaction policy and regex pattern.

---

## Call for Testers

`pubrun` is tested continuously across Linux, macOS, and Windows on Python 3.8 through 3.14, and its Slurm workflows have been exercised on a live Slurm cluster. A few cluster and cross-platform areas cannot be validated from a single lab environment alone, and community testing will directly strengthen future releases:

1. **Live PBS/OpenPBS, LSF, and SGE clusters (`pubrun status --reconcile` and `pubrun bench`)**: The PBS, LSF, and SGE reconciliation adapters and batch benchmark scripts are verified against recorded command-output fixtures and CI, not live clusters. Because of that, those three reconciliation adapters are deliberately capped at `confidence: "medium"`: `pubrun clean` skips remote-locked runs they reconcile unless you pass `--force-remote-locks`, and `pubrun ui` refuses to delete them until a `high`-confidence sidecar exists. If you have access to a PBS Professional, OpenPBS, IBM Spectrum LSF (10.1+), or SGE cluster, please test `pubrun status --reconcile` and `pubrun bench`, and open an issue on [GitHub Issues](https://github.com/fariello/pubrun/issues) with anonymized `qstat -x -f -F json`, `bjobs -a -json`, or `qacct -j` output (see [HPC Out-of-Band Reconciliation](https://github.com/fariello/pubrun/blob/main/docs/hpc.md#out-of-band-reconciliation-pubrun-status---reconcile)).
2. **Multi-machine overhead benchmark corpus (`pubrun bench`)**: The representative cross-machine overhead table in [Performance](https://github.com/fariello/pubrun/blob/main/docs/performance.md) is currently awaiting community submissions across diverse CPUs, operating systems (especially Windows and macOS), and shared filesystems (NFS, Lustre, GPFS). Run `pubrun bench` and share the redacted, share-safe output with `pubrun bench --contribute`.
3. **Large shared-filesystem run directories and Windows workloads**: Scanning hundreds of runs stored directly on NFS or Lustre is slower than local disk, and Windows has platform-specific limits in `pubrun exec`, `scope = "tree"`, and local `--reconcile` (see the Windows note above and [HPC](https://github.com/fariello/pubrun/blob/main/docs/hpc.md)). Please report unexpected behavior or performance regressions with `pubrun report-bug`.

---

## Roadmap

### Future

1. **Sphinx / MkDocs integration**: Generate hosted API documentation from docstrings.
2. **Plugin / extension model**: Formal extension points for custom capture engines.

Recently shipped (see the [Changelog](https://github.com/fariello/pubrun/blob/main/CHANGELOG.md)): GitHub Actions CI, timestamped console capture, the `pubrun combined` log interleaver, `self-check`/`inspect` diagnostics, the `pubrun bench` benchmark suite, the file registration API (`pubrun.register_input()`, `pubrun.register_output()`, `pubrun.register_file()`, and `pubrun.artifact()`) with `sample_hash` bounded digests and `dir_fingerprint_v1` directory fingerprinting, `pubrun exec` non-Python executable wrapping, `pubrun bundle` share-safe provenance archives, the `pubrun roots` user-level run-root registry, `pubrun status --reconcile` out-of-band reconciliation, and the run metadata and seed API (`pubrun.register_metadata()` and `pubrun.register_seed()`, recorded in `manifest.json`).

---

## Citation

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.20801392.svg)](https://doi.org/10.5281/zenodo.20801392)

If you use `pubrun` in your research, please cite it. Because no peer-reviewed
publication exists yet, cite the software itself (see `pubrun cite`, the `CITATION.cff`
file, or GitHub's "Cite this repository" button):

> Fariello, Gabriele. (2026). *pubrun* [Computer software]. https://github.com/fariello/pubrun. https://doi.org/10.5281/zenodo.20801392

The DOI is archived via [Zenodo](https://zenodo.org/); citing the **concept DOI**
(`10.5281/zenodo.20801392`, above) always resolves to the latest archived version. This
citation will be updated to a peer-reviewed reference only *if and when* a journal article
is actually accepted; pubrun does not yet have one, and this section will not
imply otherwise. See the [License & Attribution](https://github.com/fariello/pubrun/blob/main/README.md#license--attribution) section below for
the required attribution.

---

## About the name

"pubrun" is short for *publication-ready runner*. The name also winks at the original pitch (let your code monitor itself and write its own Methods section while you step out to the pub), which is where the project's character (and its `pub`-flavored aliases) comes from.

## Acknowledgements

`pubrun` was redesigned and rewritten from pre-existing custom libraries, code fragments, scripts, and ideas spanning almost two decades, with the assistance of Google Antigravity for its official release.

## License & Attribution

`pubrun` is licensed under the **Apache License 2.0**. Copyright 2007-2026 Gabriele Fariello. See the [LICENSE](https://github.com/fariello/pubrun/blob/main/LICENSE) and
[NOTICE](https://github.com/fariello/pubrun/blob/main/NOTICE) files for full terms.

**Attribution (required).** Under Apache-2.0 §4(d), any distribution of this software or a
derivative work must retain the `NOTICE` file and display its attribution reasonably
prominently. Concretely, derived/redistributed works must include the following, visibly,
in the project README (or equivalent top-level documentation) and in any "About"/credits
screen the software presents:

> Based on the original pubrun by Gabriele Fariello (https://github.com/fariello/pubrun).

For how to cite `pubrun` in academic work, see the [Citation](https://github.com/fariello/pubrun/blob/main/README.md#citation) section above. The
attribution and citation requests impose no warranty or liability on the author; the software
is provided "AS IS" per the LICENSE.

---

[README](https://github.com/fariello/pubrun/blob/main/README.md) | [Architecture](https://github.com/fariello/pubrun/blob/main/docs/architecture.md) | [Functional Spec](https://github.com/fariello/pubrun/blob/main/docs/functional_spec.md) | [API](https://github.com/fariello/pubrun/blob/main/docs/api.md) | [CLI](https://github.com/fariello/pubrun/blob/main/docs/cli.md) | [Configuration](https://github.com/fariello/pubrun/blob/main/docs/configuration.md) | [Manifest](https://github.com/fariello/pubrun/blob/main/docs/manifest.md) | [Performance](https://github.com/fariello/pubrun/blob/main/docs/performance.md) | [Research Use](https://github.com/fariello/pubrun/blob/main/docs/research-use.md) | [HPC](https://github.com/fariello/pubrun/blob/main/docs/hpc.md) | [Changelog](https://github.com/fariello/pubrun/blob/main/CHANGELOG.md)
