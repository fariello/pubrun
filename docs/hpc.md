[README](../README.md) | [Architecture](architecture.md) | [Functional Spec](functional_spec.md) | [API](api.md) | [CLI](cli.md) | [Configuration](configuration.md) | [Manifest](manifest.md) | [Performance](performance.md) | [Research Use](research-use.md) | [HPC](hpc.md) | [Changelog](../CHANGELOG.md)

# pubrun in HPC and large-scale pipelines

**pubrun scales from one laptop run to thousands of array jobs without turning provenance into overhead.** It runs unmodified on HPC clusters (Slurm, PBS, LSF, SGE), captures the same trustworthy run record on a compute node as on your laptop, and uses parent-child manifest hydration (`PUBRUN_META_REF`) so a large batch does not re-record the shared environment on every job. This page covers running pubrun at scale, where it fits alongside the tools you may already use, and the two most common performance surprises on clusters (**slow network filesystems** and **shared-node contention**) with the commands that spot them: `pubrun self-check` (before/around a run) and `pubrun inspect` (after a run).

## Where pubrun fits (alongside MLflow, Weights and Biases, and DVC)

pubrun is a lightweight, zero-dependency (Python 3.11+), zero-infrastructure provenance and reproducibility **component**, not a platform. It complements experiment-tracking and data-versioning tools rather than replacing them:

- **MLflow / Weights and Biases** are experiment-tracking services (metrics, params, model registries, dashboards, usually a server or account). pubrun does not track metrics or host a dashboard; it captures the *execution provenance* of a run (code, dependencies, hardware, environment, inputs, logs) into a local schema-validated manifest. Use them together: track your metrics in MLflow or W&B, and let pubrun record exactly what produced each run.
- **DVC** versions data and pipeline stages. pubrun does not version data; it records what a run actually used and did. They are complementary: DVC pins the inputs, pubrun captures the run.

pubrun's design wins where those tools are awkward: **air-gapped or egress-restricted HPC nodes** (no server, no account, no network needed), **regulated environments** where a self-contained on-disk record is preferable to a hosted service, and **fast local rigor** where you want a trustworthy run record without standing up infrastructure. (For the research/ML angle, see [Research Use](research-use.md).)

## The most common pitfall: pubrun (or your runs) on a network filesystem

On clusters, home directories and shared venvs are usually mounted over **NFS/Lustre/GPFS**,
which is far slower than node-local disk. If `pubrun` itself is imported from an NFS-mounted
venv, or if your run output directory lives on NFS, startup and per-run I/O can be markedly
slower, and it is easy to mistake this for pubrun overhead.

Check the current machine:

```bash
pubrun self-check --show-suggestions
```

This flags when the pubrun install, the run output directory, or `$TMPDIR` sit on a network
filesystem, and suggests remedies, e.g.:

- Install pubrun into a **node-local** venv (on local scratch or `$TMPDIR`) or use
  `pip install --target` to local disk.
- Point `[core].output_dir` at node-local or scratch storage (for example `output_dir = "${SLURM_TMPDIR:-runs}/pubrun"` in your repository root `.pubrun.toml`) and copy results back afterward. Because `pubrun` discovers the nearest ancestor `.pubrun.toml` (stopping at `.git` or `$HOME`) and anchors relative `[core].output_dir` paths to that project root, batch scripts that `cd` into stage subdirectories will not scatter or nest run folders. Set `PUBRUN_NO_CONFIG_WALK=1` if you want strict CWD-only config lookup.
- Point `$TMPDIR` at node-local storage.
- Tune network-filesystem settings if your runs must stay on NFS or Lustre: review `[core].artifact_durability` ([Artifact Durability Policy](configuration.md#artifact-durability-policy) and [Durability Trade-offs](performance.md#durability-trade-offs-and-local-versus-shared-storage-nfs--lustre)), set `[capture.git].check_dirty = false` on large network-mounted repositories ([`[capture.git]`](configuration.md#capturegit)), and keep `[capture.file_io].level = "stat"` rather than `"realpath"` when wrapping many files on shared storage ([`[capture.file_io]`](configuration.md#capturefile_io)). Note that scanning 500+ run directories stored directly on NFS is markedly slower than local disk (see `benchmarks/scaling_bench.py`); archive or prune old runs periodically with `pubrun clean`.

## Diagnosing a finished run

After a run, `pubrun inspect` reads the run's manifest and reports both what was captured
and **what was not** (and how to capture more next time):

```bash
pubrun inspect                    # most recent run (terse summary)
pubrun inspect <run> -v           # full detail + suggestions
pubrun inspect <run> --json       # machine-readable findings
```

During a run, `pubrun` records the `filesystem` section (backing filesystem types) and, when `[capture.resources].depth != "off"` and `[capture.resources].system_metrics = true` (the default; see [Configuration](configuration.md)), records `resources.system_memory`, `resources.load_average`, `resources.system_iowait_pct`, and `resources.io_counters` into `manifest.json`.

After a run:

- **`pubrun inspect`** is read-only and evaluates recorded network filesystems, capture completeness, parent-snapshot checks, and optional `--preflight` checks.
- **`pubrun res`** (alias `resources`) displays the recorded `system_memory`, `load_average`, `system_iowait_pct` (a node-wide Linux `/proc/stat` counter, indicative only; it reflects the whole node rather than only your run), and per-process `io_counters` alongside memory and CPU charts.
- **`pubrun self-check`** inspects the live host for network filesystems, available memory, and load average.

### The "different system" banner

On HPC you typically **run on a compute node** but **inspect from the head/login node**.
`pubrun inspect` prints a glaring banner when the host you are inspecting from differs from
the host the run executed on, because any live re-checks would reflect the wrong machine.

### Preflight on a cluster

`pubrun inspect --preflight` compares the recorded run with the machine you are on now,
read-only and offline (see [CLI: inspect](cli.md#inspect-post-hoc-run-diagnosis)). Run it on
the node type where you plan to rerun, for example inside an interactive allocation on a
compute node, rather than on the login node:

```bash
pubrun inspect <run> --preflight -v                 # per-check detail
pubrun inspect <run> --preflight --fail-on mismatch # job pre-check: exit 1 on material mismatch
pubrun rerun <run> --preflight --fail-on mismatch | bash
```

Preflight separates expected cluster differences from ones that can change results:

- **Portability differences** (`portability_diff`), such as a different hostname, a newer
  Python patch release, or a different OS release string, are reported but do not fail
  `--fail-on mismatch`.
- **Material mismatches** (`mismatch`), such as a different Python minor version or
  implementation, a missing package or different package version, a different Git commit or
  script digest, a missing, non-executable, or content-changed `pubrun exec` binary
  (`entrypoint_executable`) or local container image (`entrypoint_container_image`, leaving
  remote registry references with `image_path: null` untouched, strictly read-only without
  executing the binary or probing `--version`), or a missing or content-changed input file,
  fail `--fail-on mismatch`.
- **Unknowns** (`unknown` or `not_checked`), such as an input recorded only by path and size,
  a Git query that timed out on a slow filesystem, or a section that was not captured, fail
  only `--fail-on unknown`. pubrun never reports an unknown as a match.

The plain `--strict` threshold (`warn`) also fails on portability warnings such as the
different-host banner, so prefer `--fail-on mismatch` for cross-node checks.

### Parent snapshots (`meta_ref`)

In the parent-child workflow, a setup step writes one shared parent snapshot to a cluster directory, configures the hydration allowlist, and points child tasks at that shared path while disabling heavy per-child capture:

```bash
# 1. Parent snapshot on shared storage (default depth: --deep)
pubrun meta --out /shared/proj/meta.json

# 2. Child tasks reference the shared path
export PUBRUN_META_REF=/shared/proj/meta.json
python train.py
```

Add the shared directory to `[report].meta_ref_allowed_dirs` in `.pubrun.toml` (or set `[report].allow_external_meta_ref = true` to permit any external `.json` path). The allowlist is read by the process that reads the child manifest (any hydrating caller: `pubrun show` / `report`, `pubrun inspect`, `pubrun methods`, `pubrun diff`, `pubrun res`, `pubrun rerun --preflight`, `pubrun bundle`, `pubrun ui`, or the Python Application Programming Interface (API) `pubrun.diff()`), from the configuration resolved in that process's working directory (`src/pubrun/report/utils.py::_is_meta_ref_allowed` calls `resolve_config()`), so it must be visible where reports or bundle exports run, not only where the compute jobs ran:

```toml
[report]
meta_ref_allowed_dirs = ["/shared/proj"]
```

Relative `meta_ref` paths resolve against each child's run directory (`Path(manifest_path).parent`), not the current working directory. Before checking whether the file exists, `pubrun` checks the `.json` extension and directory policy; any path outside the run directory and configured allowlist is blocked by policy.

At read time, `pubrun` fills missing or incomplete hydrable sections (`hardware`, `process`, `python`, `packages`, `environment`, `git`, `host`) from the parent snapshot in memory only, reporting inherited sections as weaker evidence than direct child capture. Note that `pubrun meta` writes 6 sections (`hardware`, `python`, `packages`, `git`, `environment`, `host`); it does not capture `process`. All hydrating callers use this same hydration path: `pubrun show` (and hidden alias `report`), `pubrun res` (`resources`, `cpu`, `mem`), `pubrun methods` (including `--all`), `pubrun inspect`, `pubrun rerun --preflight`, `pubrun diff`, `pubrun bundle`, Python `pubrun.diff()`, and the TUI (`pubrun ui`, `tui`, `gui`).

The Parent Metadata category checks the snapshot before trusting it:

- **Availability and policy:** a missing, moved, non-`.json`, malformed, or wrong-type
  snapshot, or one outside the directories allowed by `[report].allow_external_meta_ref` and
  `[report].meta_ref_allowed_dirs`, is reported as unavailable. pubrun does not invent the
  missing sections.
- **Age:** a snapshot taken more than one day before the child run is flagged as stale, and a
  snapshot dated after the child run started is flagged as post-dated.
- **Identity:** a snapshot whose hostname, OS name, Python version, or Git commit disagrees
  with what the child observed directly is flagged as an identity mismatch.
- **Script drift:** a script modified after the snapshot is flagged. An unchanged script
  modification time does not prove the dependencies matched, because packages can change
  without the script changing. Regenerate the snapshot, or capture packages on the child,
  when dependency evidence matters.

### Capture-completeness

`inspect` also tells you which provenance features were **not** enabled, so your next run
can capture more:

- process-tree resources (`[capture.resources].scope = "tree"`) for multiprocessing/Dask/Ray,
- subprocess tracking (`[capture.subprocesses].enabled = true`),
- file-I/O provenance: pubrun does **not** patch `open()` globally, so record inputs and
  outputs by calling `pubrun.open(...)` instead of `open(...)`, or use
  `pubrun.register_input()`, `pubrun.register_output()`, and `pubrun.register_file()` for
  libraries (such as pandas, NumPy, or h5py) that do not use Python `open()`.

Each suggestion comes with an honest performance note; see [Performance](performance.md).

## Running the benchmark suite on a cluster

`pubrun bench` runs directly from a `pip`-installed wheel using the packaged standard-library
benchmark runtime (`src/pubrun/_bench/`) and packaged scheduler submission scripts
(`src/pubrun/_bench/scripts/`, with source-checkout shims under `benchmarks/`; see
`benchmarks/README.md`). Result JSONs capture filesystem type and scheduler allocation context
so results are comparable across nodes. By default, results are written to
`./pubrun-bench-results/` outside a source checkout, `benchmarks/results/` inside a checkout,
or `PUBRUN_RESULTS_DIR` when set in the environment.

`pubrun bench` auto-detects the batch scheduler (**Slurm, PBS/Torque, LSF, or SGE/Grid
Engine**, precedence Slurm > PBS > LSF > SGE) from environment variables and submit tools on
`PATH`, and **offers** to submit to a compute node (never without confirmation). Because PBS
and SGE both use `qsub`, an ambiguous environment is reported; pick one with
`--scheduler pbs|sge`.

Scheduler placement differs by script: `submit_bench.sh` queries `sinfo` and pins the Slurm
job to a random idle node via `--nodelist` when idle nodes are available (falling back to
unpinned scheduler placement when none are idle), whereas `submit_bench_pbs.sh`,
`submit_bench_lsf.sh`, and `submit_bench_sge.sh` submit to the default queue and let the
scheduler place the job. All four scheduler scripts write only the redacted `.redacted.json`
result file by default (set `PUBRUN_UNREDACTED=1` or pass `--unredacted` to also write the
identifying copy). Treat all submit scripts as **starting points** and set your site's account,
queue, and walltime (only the Slurm path is exercised in CI).

On a Slurm login node, `pubrun bench` runs a submit-and-wait flow that polls until the
compute-node job completes or `--wait-timeout` expires (default about 1800s; `0` waits
indefinitely). If the wait times out, or if you run on an air-gapped compute node (no
network or no `gh`), finish on the login node with
`pubrun bench --submit-file <result>.redacted.json`.

Tip: `pubrun self-check` on a login node prints an informational nudge suggesting you run the
benchmark on a compute node for representative numbers.

## Tracking runs across repositories and scratch workspaces (`pubrun roots`)

On shared clusters, researchers often write runs across `/scratch`, `/project`, and multiple
repository directories. `pubrun` maintains a lock-free user-level run-root registry under
`$XDG_STATE_HOME/pubrun/roots` (default `~/.local/state/pubrun/roots`, overridable via
`PUBRUN_STATE_DIR` or `[registry].state_dir`). Each run root gets its own marker file
(`<sha256[:16]>.json`), created atomically with `os.replace()` and zero file locking:

- Once a directory is registered, subsequent tasks (such as 500 Slurm array tasks targeting the
  same directory) perform a single `stat()` check and zero writes.
- Temporary directories (`/tmp`, `/var/tmp`, `$TMPDIR`, `pytest-*`) and runs under
  `PYTEST_CURRENT_TEST` are skipped automatically so test suites never pollute your registry.
- List all known run directories (flagging expired scratch workspaces as `missing`, and
  permission-denied directories separately as `unreadable`): `pubrun roots` (or `pubrun roots --json`).
- View runs across every registered root from any login directory: `pubrun status --all-roots`
  (or bare `pubrun status` when no local runs exist and `[registry].fallback_on_empty = true`).
- Clean stale markers after scratch purges without deleting any run directories:
  `pubrun roots prune --dry-run`, then `pubrun roots prune --yes`.
- Opt out of auto-registration per job with `PUBRUN_REGISTER_ROOT=0` or `[registry].enabled = false`.

## Monitoring scheduler job arrays and sweeps (`pubrun status`)

When a tracked run starts inside a supported High-Performance Computing (HPC) batch allocation, `pubrun` records compact scheduler metadata directly from `os.environ` with zero subprocess calls into both `.pubrun.lock` and `manifest.json` (`scheduler` section), and preserves it across crashed-run closeout. Zero-subprocess metadata capture covers four schedulers in deterministic precedence order (**Slurm, Portable Batch System (PBS, including Torque), Load Sharing Facility (LSF), and Sun Grid Engine (SGE)**):

- **Slurm** (`SLURM_JOB_ID` or `SLURM_ARRAY_JOB_ID` set): `array_job_id` comes directly from `SLURM_ARRAY_JOB_ID` (`array_task_id` from `SLURM_ARRAY_TASK_ID`, `array_task_count` from `SLURM_ARRAY_TASK_COUNT`, `job_name` from `SLURM_JOB_NAME`, `partition` from `SLURM_JOB_PARTITION`). Historical manifests without a `scheduler` section are grouped retroactively from recorded `environment.variables` when `SLURM_*` variables were captured.
- **PBS / Torque** (`PBS_JOBID` set): `array_task_id` uses the first non-empty value of `PBS_ARRAY_INDEX`, `PBS_ARRAYID`, or digits inside brackets in `PBS_JOBID` (for example `3` in `12345[3].pbs-server`). When an array task index is present, `array_job_id` is the prefix before `[` in `PBS_JOBID` (or the full trimmed `PBS_JOBID` if no `[` is present); otherwise both array fields are omitted (`job_name` from `PBS_JOBNAME`, `partition` from `PBS_QUEUE`).
- **LSF** (`LSB_JOBID` set): when `LSB_JOBINDEX` parses as a positive integer (`> 0`; `0` indicates a non-array job), `array_job_id` is set to `LSB_JOBID` and `array_task_id` to the integer string; otherwise both array fields are omitted (`job_name` from `LSB_JOBNAME`, `partition` from `LSB_QUEUE`).
- **SGE** (`JOB_ID` set together with at least one SGE marker: `SGE_TASK_ID`, `SGE_ROOT`, or `SGE_O_HOST`, so a bare generic `JOB_ID` is never misclassified): when `SGE_TASK_ID` is non-empty and not `"undefined"` (case-insensitive), `array_job_id` is set to `JOB_ID` and `array_task_id` to `SGE_TASK_ID`; otherwise both array fields are omitted (`job_name` from `JOB_NAME`, `partition` from `QUEUE`).

All four schedulers group and drill down identically in `pubrun status`:

- By default (`[display].group_arrays = "auto"`), `pubrun status` collapses multi-task arrays
  into a single rollup row (`#` = `arr`) showing task status counts, non-zero exit counts (`<N>!`),
  and max elapsed time.
- Drill down into individual tasks sorted numerically by `TASK` ID:
  `pubrun status --job <ARRAY_JOB_ID>` (compose with `-s failed,crashed` to inspect only failures).
- Toggle flat vs grouped views on demand with `--no-group` / `--group` (last flag wins) or
  `PUBRUN_GROUP_ARRAYS=never|auto|always`.
- Group non-array parameter sweeps or multi-stage batches with `PUBRUN_GROUP=<name>` or
  `pubrun.start(group="<name>")`, then drill down with `pubrun status --job <name>`.

### Out-of-band reconciliation (`pubrun status --reconcile`)

Compute-node jobs killed by an Out of Memory (OOM) event, walltime timeout, preemption, node failure, or host reboot often exit without running Python finalization hooks, leaving `.pubrun.lock` behind on shared storage. Plain `pubrun status` refuses to guess about locks created on another host, so those runs appear stuck in `running`. Out-of-band `pubrun status --reconcile` ships five built-in adapters (Slurm, PBS, LSF, SGE, and local) plus the `pubrun.reconcile_adapters` plugin interface for site-specific scheduler adapters. Run `pubrun status --reconcile` from a login or compute node to resolve unfinalized runs out of band:

- **Batched Slurm queries (`<= 200` IDs per call):** The built-in Slurm adapter validates job and array task IDs strictly and executes two-phase batched `squeue` then `sacct` queries capped at 200 IDs per subprocess call (`TZ=UTC`, `LC_ALL=C`, `SLURM_TIME_FORMAT=%Y-%m-%dT%H:%M:%S` for ISO 8601 timestamps, with inherited `SQUEUE_*` and `SACCT_*` environment variables removed so shell settings cannot hide jobs or change timestamps), converting timestamps to Portable Operating System Interface (POSIX) epoch floats. Command output is decoded as UTF-8, and bytes that are not valid UTF-8 are replaced so one unusual job name or reason does not stop reconciliation. Active jobs confirmed in `squeue` skip `sacct`. Multi-row `sacct` records elevate step-level `OUT_OF_MEMORY` (excluding `.extern` steps) over generic `FAILED` or non-zero `COMPLETED` allocation rows and aggregate peak `MaxRSS`. When `sacct` is unavailable, returns no row, or returns no usable allocation or `batch` row (for example only `.extern` rows), terminal `squeue` states act as a medium-confidence fallback. Trailing `by <uid|username>` suffixes on `CANCELLED` states are stripped before writing evidence. If `squeue` or `sacct` is absent, exits non-zero, or times out, reconciliation degrades non-fatally with a bounded warning on Standard Error (`stderr`) and leaves unresolved runs untouched.
- **Batched PBS queries (`qstat`, `<= 200` IDs per call):** The built-in PBS adapter runs `qstat -x -f -F json` for at most 200 job IDs per call with `TZ=UTC` (Coordinated Universal Time) and `LC_ALL=C`. It requires OpenPBS or PBS Professional with `job_history_enable=true` on the server; TORQUE is not supported. For finished jobs, memory kills (`Exit_status` `-27` and `-26`) map to `crashed` with reason `oom_killed`, wall-time and CPU-time kills (`-29` and `-28`) map to `crashed` with reason `timeout`, signal kills (`256 + N`) map to `crashed` with reason `failed` with the signal recorded, `Exit_status` `0` maps to `completed`, other negative codes map to `crashed` with reason `failed`, and other non-zero codes map to `failed`. Unknown or purged job IDs, unknown states, finished records without `Exit_status`, and colliding aliases stay unresolved.
- **Batched LSF queries (`bjobs`, `<= 200` IDs per call):** The built-in LSF adapter runs `bjobs -a -json -o "<fields>"` for at most 200 job IDs per call with `TZ=UTC`, `LC_ALL=C`, and `LSB_DISPLAY_YEAR=Y`, with inherited `LSB_BJOBS_FORMAT` and `LSB_HMS_TIME_FORMAT` removed. It requires LSF 10.1 or later. `DONE` maps to `completed`, `TERM_MEMLIMIT` and `TERM_SWAP` map to `crashed` with reason `oom_killed`, `TERM_RUNLIMIT`, `TERM_CPULIMIT`, and `TERM_DEADLINE` map to `crashed` with reason `timeout`, `TERM_PREEMPT` maps to `interrupted` with reason `preempted`, `TERM_OWNER` and `TERM_ADMIN` (and their `FORCE` forms `TERM_FORCE_OWNER` and `TERM_FORCE_ADMIN`) map to `interrupted` with reason `cancelled`, signal exit codes (`129` to `192`) map to `crashed` with reason `failed` with the signal recorded, and other `EXIT` jobs map to `failed`. `bjobs` keeps finished jobs only for `CLEAN_PERIOD` seconds (one hour by default), so older runs, unknown states, and duplicate records stay unresolved.
- **Per-job SGE queries (`qacct`, `<= 200` calls per pass):** The built-in SGE adapter runs one `qacct -j <job>` call per distinct job number, capped at 200 calls per reconciliation pass and stopping after the first timeout, with `TZ=UTC` and `LC_ALL=C` (preserving `SGE_ROOT` and `SGE_CELL`). `qacct` scans the whole accounting file on each call, so large accounting files make each call slow. `failed` `0` with `exit_status` `0` maps to `completed`, signal exit codes (`129` to `192`) map to `crashed` with reason `failed` with the signal recorded, `failed` `37` and `100` map to `crashed` with reason `failed` (because `qacct` does not say which limit stopped the job), and other non-zero outcomes map to `failed`. A running task has no accounting record and stays unresolved, as do a task that SGE will run again (`failed` `24` or `25`), a record missing `failed`, and ambiguous duplicate records.
- **Confidence and cleanup for PBS, LSF, and SGE:** Every verdict from the PBS, LSF, and SGE adapters carries `medium` confidence because their output formats are tested against recorded examples, not against live clusters. `pubrun clean` therefore still requires `--force-remote-locks` to delete a remote-locked run that one of these adapters reconciled, and `pubrun ui` refuses to delete such runs (the Terminal User Interface (TUI) has no `--force-remote-locks` bypass; delete them from the CLI with `pubrun clean --force-remote-locks`). Each adapter also rejects a scheduler record whose start or end time does not fit the run's start time (within a 300-second tolerance), which protects against reused job IDs.
- **Local PID, `boot_id`, and Linux control group (cgroup) OOM detection:** For unfinalized runs on the current host (and never guessing for remote hostnames), the built-in local adapter checks Linux host reboot signals (`boot_id` from `.pubrun.lock` and `/proc/stat` `btime`) before Process Identifier (PID) liveness to defeat post-reboot PID recycling, then inspects path-confined Linux cgroup v1 (`memory.oom_control` exact `oom_kill` key) and v2 (`memory.events` `oom_kill` and `oom_group_kill` counters, with `/proc/self/mountinfo` fallback) against startup baselines captured in `.pubrun.lock`. Raw host Universally Unique Identifiers (UUIDs) and User Identifier (UID)-bearing cgroup paths are omitted from emitted sidecars.
- **Immutable write-once sidecar:** Terminal outcomes are written once atomically to `reconciliation.json` (never overwriting an existing sidecar, refusing symlinks, and never mutating `manifest.json`). Subsequent `pubrun status` calls read `reconciliation.json` directly and never auto-close the run into `manifest.json`.
- **Downstream read and cleanup consumers:** `pubrun inspect` (including `--last-failed`), `pubrun show` (text mode showing `<status> (reconciled)` and a sanitized `Reconciled` summary line, plus `--json` `"effective_status"` and the 7-key `"reconciliation"` object), `pubrun clean`, and `pubrun ui` (details pane, single-run delete, and bulk prune) read a valid `reconciliation.json` sidecar read-only without modifying `manifest.json` or `.pubrun.lock`, and ignore the sidecar when `manifest.json` already has a finalized outcome. `pubrun clean` and the TUI delete and prune actions allow deleting a remote-locked run automatically only when a valid `high`-confidence `reconciliation.json` sidecar has a non-empty `run_id` matching `.pubrun.lock` (or `manifest.json` when the lock omits `run_id`). For runs with `medium`-confidence or `low`-confidence sidecars, missing or mismatched `run_id` values, or unverified remote locks, `pubrun clean` requires `--force-remote-locks` and `pubrun ui` skips or refuses deletion. Non-bypassable guards (symlinked run directories, path escapes, symlinked locks, unreadable or corrupt locks, and active local PIDs) remain strictly enforced in both CLI and TUI.
- **Composing with cluster monitoring flags:** Combine `--reconcile` with `--job`, status filters, grouping, or cross-root views:

```bash
pubrun status --reconcile --job 42000 -s crashed   # Reconcile an array and show crashed tasks
pubrun status --reconcile --job 5001 -s crashed    # Works the same for PBS, LSF, and SGE job IDs
pubrun status --reconcile --group                  # Reconcile local runs and show array rollups
pubrun status --reconcile --all-roots              # Batch-reconcile across all registered roots
```

---

[README](../README.md) | [Architecture](architecture.md) | [Functional Spec](functional_spec.md) | [API](api.md) | [CLI](cli.md) | [Configuration](configuration.md) | [Manifest](manifest.md) | [Performance](performance.md) | [Research Use](research-use.md) | [HPC](hpc.md) | [Changelog](../CHANGELOG.md)
