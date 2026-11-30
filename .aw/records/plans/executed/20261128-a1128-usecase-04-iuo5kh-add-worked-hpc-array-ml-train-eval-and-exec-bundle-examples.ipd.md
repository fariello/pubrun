# IPD: Add worked HPC array, ML train-eval, and exec-bundle examples

- Date: 2026-11-28
- Kind: child
- Concern: use-cases
- Scope: whole project (pubrun)
- Scope-Paths: examples/13_hpc_array_meta_ref.py, examples/14_ml_train_eval.py, examples/15_exec_and_bundle.py, README.md, docs/research-use.md, CHANGELOG.md, tests/test_examples_smoke.py
- Item-Dependencies: none
- Status: executed
- Readiness: go-pending-approval
- Review-Depth: standard
- Work-Kind: feature
- Priority: low
- Set: a1128-usecase
- Order: 4
- Highest E allocated: 05
- Author: Antigravity
- Id: iuo5kh

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md`, including requirement 12 (diagrams).

## Workflow history

- 2026-11-30 executed (aw agy run model=Gemini-4-Neon-High): aw agy run self-finalize: iuo5kh verified (set a1128-usecase, attempt 1). [Scope reconciliation - in-scope-unmodified tests/test_examples_smoke.py: declared-but-unmodified (auto-acknowledged by aw agy run)]
- 2026-11-30 approved (aw set): status set to approved
- 2026-11-29 /plan-review (Antigravity (Gemini 4 Neon)): APPROVE WITH REVISIONS APPLIED; PR-201..PR-204
- 2026-11-29 to-review (aw set): demoted reviewed -> to-review: gemini-4-neon-low was not good enough gemini-4-neon-high said so.
- 2026-11-29 /plan-review (Claude Opus 5.5): APPROVE WITH REVISIONS APPLIED; PR-001..PR-014 (13 fixed, 1 deferred: PR-014, orchestrator `vyqd2t` Scope-Paths lacks the two added doc paths); split E-04 into E-04 (README and docs) and E-05 (smoke test and harness run); review record `.aw/records/reviews/20261128-a1128-usecase-04-iuo5kh-add-worked-hpc-array-ml-train-eval-and-exec-bundle-examples.review.md`.
- 2026-11-28 draft (Antigravity): created.
- 2026-11-28 /assess use-cases (Antigravity): assessed; proposed 4 changes closing UC-07.

## Goal

Add three worked examples to `examples/`. Each example is a self-contained Python script that runs offline with only the Python standard library and `pubrun`. Each one closes a gap that `README.md` names today:

1. `examples/13_hpc_array_meta_ref.py`: a simulated High-Performance Computing (HPC) Slurm job array. One parent snapshot (`pubrun meta`) is shared by three array tasks through `PUBRUN_META_REF`. The script then shows both the array rollup (`pubrun status --json`) and per-task drill-down (`pubrun status --json --job`), parent hydration in `pubrun show`, and a task-to-task `pubrun diff`.
2. `examples/14_ml_train_eval.py`: a pure-Python Machine Learning (ML) training and evaluation workflow. A baseline run and a tuned run each use phases, hyperparameter and metric annotations, an evaluation report, and a registered model output. The script then compares the two runs with `pubrun diff`.
3. `examples/15_exec_and_bundle.py`: a pipeline step that is not Python code from pubrun's point of view, wrapped with `pubrun exec` and explicit input, output, and label. The script then exports a share-safe bundle with `pubrun bundle`, checks it with `pubrun bundle --verify`, and confirms that a dummy secret environment variable does not appear in the bundle.

`README.md`, `docs/research-use.md`, and `CHANGELOG.md` then point to the new examples. The existing example harnesses (`tests/test_examples_smoke.py` and `examples/verify_all.py`) find the new scripts automatically and must pass.

Terms used below:

- **Parent snapshot:** the `meta.json` file that `pubrun meta` writes. It holds node and environment details captured once.
- **Hydration:** when `pubrun show`, `inspect`, `methods`, or `diff` read a child run, they merge the parent snapshot's sections into the child manifest for display. The `[report].meta_ref_allowed_dirs` configuration key must allow the snapshot's directory, or hydration is refused with status `blocked_by_policy`.
- **Share-safe bundle:** the archive `pubrun bundle` writes after redacting secrets, usernames, hostnames, and home paths, and after a fail-closed safety scan.

```mermaid
flowchart TD
    subgraph E01["E-01 examples/13_hpc_array_meta_ref.py"]
        A1["Write hpc_project/.pubrun.toml with meta_ref_allowed_dirs"] --> A2["pubrun meta --basic --out hpc_project/meta.json"]
        A2 --> A3["3 child processes: SLURM_ARRAY_* and PUBRUN_META_REF set"]
        A3 --> A4["pubrun status --json (array_groups rollup) and --job ID (tasks 0..2)"]
        A4 --> A5["pubrun show --json from hpc_project/: parent_metadata hydrated"]
        A5 --> A6["pubrun diff --json: scheduler.array_task_id differs"]
    end
    subgraph E02["E-02 examples/14_ml_train_eval.py"]
        B1["baseline run: phases, annotate, register_output, report"] --> B3["pubrun.diff and pubrun diff --json"]
        B2["tuned run: same steps, other learning rate"] --> B3
    end
    subgraph E03["E-03 examples/15_exec_and_bundle.py"]
        C1["pubrun exec -i -o --label with dummy secret env"] --> C2["pubrun bundle RUN_ID -o file --force --json"]
        C2 --> C3["pubrun bundle --verify --json: valid and share_safe"]
        C3 --> C4{"dummy secret and identity values redacted in archive?"}
        C4 -->|yes| C5["[PASS]"]
        C4 -->|no| C6["exit 1"]
    end
    E01 --> D["E-05 tests/test_examples_smoke.py and examples/verify_all.py"]
    E02 --> D
    E03 --> D
    E01 --> R["E-04 README.md, docs/research-use.md, CHANGELOG.md"]
    E02 --> R
    E03 --> R
```

## Detailed Implementation Checklist (TODO)

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: each E-item is one focused step and its matching V-item requires pasted empirical output. Accepted execution states: blocked, failed, pending, performed; terminal gate demands 'performed'.

Rules for every example script (E-01, E-02, E-03). The review checked each rule against the harness code named here.

1. **Harness contract.** `tests/test_examples_smoke.py::test_example_runs_and_creates_manifest` and `examples/verify_all.py::main` run each `examples/[0-9]*.py` as `[sys.executable, <script>]`, remove every `PUBRUN_*` variable from the environment, set `PYTHONPATH` to `src`, set `XDG_CONFIG_HOME` to a temporary directory, and allow 120 seconds. The script must exit 0, print `[PASS]` on stdout, and create at least one new `runs/<run-dir>/manifest.json` under its working directory.
2. **Shared working directory.** `examples/verify_all.py::main` runs ALL examples in ONE temporary directory, one after another, and the `minimal-research-workflow` example runs last in the same directory. So an example MUST NOT write `.pubrun.toml` into its working directory, and MUST NOT leave files that change how a later example behaves. Write any configuration file into a subdirectory the example owns (for example `hpc_project/`). pubrun looks for `.pubrun.toml` in the current directory and its parents (`src/pubrun/config.py::find_local_config_dir`), so a file in a subdirectory affects only commands run with that subdirectory as their working directory.
3. **Identify runs exactly.** Other examples have already created runs in the shared `runs/` directory. Select each run this example created by its run directory or run ID. Take it from `tracked_run().run_dir`, from the child process's printed `run_dir`, or from the `--json` output of the command that created it. Never use "the latest run" or a recency index such as `1`.
4. **Invoke the Command-Line Interface (CLI) as a module.** Call pubrun commands as `subprocess.run([sys.executable, "-m", "pubrun", ...], capture_output=True, text=True)`, as `examples/09_cli_methods.py` and `examples/11_cli_report.py` do. Use `--json` and parse stdout with `json.loads` instead of matching human-readable text. Check `returncode` for every call.
5. **Fail loudly.** When a check fails, print the reason and the captured stderr to stderr, and exit non-zero (`sys.exit(1)` or an uncaught `AssertionError`). Print `[PASS]` only after every check passed.
6. **Portability.** CI runs `examples/verify_all.py` on Ubuntu with Python 3.12 (`.github/workflows/ci.yml` job `extra-suites`, step "Verify examples"). The smoke test runs in the `test` job on Ubuntu, Windows, and macOS with Python 3.8 to 3.14. So: use `os.path` or `pathlib` for paths; use `sys.executable` for every Python command, including the command that `pubrun exec` wraps; use no shell syntax; build `.pubrun.toml` path values with `json.dumps(path)` so Windows backslashes are escaped; and use only syntax valid on Python 3.8 (no `match`, no `X | Y` type unions at runtime).
7. **No secret-looking literals.** The repository runs `gitleaks` and a local-leak check as pre-commit hooks (`.pre-commit-config.yaml`). Build a dummy secret value at runtime, for example `"demo-" + "not-a-real-key-" + uuid.uuid4().hex`, so no committed line looks like a real key. Write no absolute home path or real username in any committed file.
8. **Explain the workflow.** Start each script with a module docstring of the form the other examples use (`"""Test 13: ...`), saying what the workflow shows, which commands it runs, and which real-world command each simulated step stands for (for example "on a cluster, this step is `sbatch --array=0-2 train.sh`").

### Task group 1: Author three runnable offline worked examples

- [x] E-01 Create `examples/13_hpc_array_meta_ref.py`, a simulated Slurm job array with a shared parent snapshot.
  - Depends on: none
  - Steps, in order:
    1. Create a subdirectory `hpc_project/` under the working directory. Write `hpc_project/.pubrun.toml` containing `[report]` and `meta_ref_allowed_dirs = [<json.dumps of the absolute hpc_project path>]`. This allowlist is required: without it, `src/pubrun/report/utils.py::_is_meta_ref_allowed` refuses a snapshot outside the child run's own directory, and hydration reports `blocked_by_policy` (measured at review).
    2. Run `python -m pubrun meta --basic --out hpc_project/meta.json` and require exit 0. The parent snapshot command is `pubrun meta`; there is no `pubrun snapshot` command.
    3. Start 3 child processes with `subprocess.run([sys.executable, "-c", <code>], env=...)`. Each child gets a copy of `os.environ` with `SLURM_ARRAY_JOB_ID` set to one fixed fake ID (for example `990013`), `SLURM_ARRAY_TASK_ID` set to `0`, `1`, or `2`, `SLURM_JOB_ID` set to a distinct value, and `PUBRUN_META_REF` set to the absolute snapshot path. The child code imports `pubrun.noauto`, runs a tiny task inside `pubrun.tracked_run(capture={"packages": {"mode": "off"}})`, and prints `run_dir`. Turning package capture off stands for the cheap per-task capture that `docs/hpc.md` "Parent snapshots (`meta_ref`)" recommends.
    4. Verify both array rollup and per-task drill-down from the working directory:
       - Run `python -m pubrun status --json` and require an entry in `array_groups` with `array_job_id == <fake ID>` and `task_count == 3`.
       - Run `python -m pubrun status --json --job <fake ID>` and require `matched_runs == 3` and that the `scheduler.array_task_id` values of the returned runs are exactly `{"0", "1", "2"}`.
    5. Run `python -m pubrun show <abs task 0 run_dir> --json` passing `str(Path(task0_run_dir).resolve())` with `cwd` set to `hpc_project/`, so the allowlist applies and the path resolves from the subdirectory. Require `parent_metadata.status == "hydrated"` and `"packages"` in `parent_metadata.inherited_sections`.
    6. Run `python -m pubrun diff <task 0 run_dir> <task 1 run_dir> --json` and require exit 0 and that the changed keys include `scheduler.array_task_id`.
    7. Print a short human-readable summary of steps 4 to 6, then `[PASS]`.
  - Expected outcome: `python examples/13_hpc_array_meta_ref.py`, run in an empty temporary directory with `PYTHONPATH=src`, exits 0 and prints `[PASS]`. Three task manifests exist under `runs/`, and no `.pubrun.toml` exists in the working directory itself. A review prototype of steps 1 to 6 passed in about 2 seconds on CPython 3.12.
  - Execution state: performed

- [x] E-02 Create `examples/14_ml_train_eval.py`, an offline training and evaluation workflow with two variants.
  - Depends on: none
  - Steps, in order:
    1. Set `os.environ["PUBRUN_AUTO_START"] = "false"` before `import pubrun`, or import `pubrun.noauto`, so no extra auto-started run wraps the script.
    2. Generate a small synthetic dataset in pure Python (for example 50 points on `y = 2x + 1`).
    3. For each variant, baseline (learning rate 0.01) and tuned (learning rate 0.05), run one `pubrun.tracked_run()` block. Inside it: `pubrun.phase("data_prep")`, `pubrun.phase("train")` with `pubrun.annotate("hyperparameters", learning_rate=..., epochs=...)` and a plain gradient-descent loop, and `pubrun.phase("eval")` with `pubrun.annotate("validation", mse=...)`. Write the model parameters to `<variant>/model.json` and call `pubrun.register_output` on that file. Call `pubrun.report("eval_summary", {...})` with the variant name, learning rate, and mean squared error (MSE). Keep each `run_dir`.
    4. Call `pubrun.diff(baseline_dir, tuned_dir)` and require a dict with the keys `added`, `removed`, `modified`, and `same`.
    5. Run `python -m pubrun diff <baseline_dir> <tuned_dir> --json`. Require exit 0, that `{p["name"] for p in payload["extensions"]["phase_timing"]["phases"]}` contains `data_prep`, `train`, and `eval`, and that `extensions.data_files.available` is true.
    6. Read `eval_summary.json` from both run directories, require that the tuned MSE is lower than the baseline MSE, print both values, then print `[PASS]`.
  - Note: `pubrun.diff` compares manifests. Annotations are stored in each run's `events.jsonl`, not in the manifest, so the hyperparameter difference does not appear in the diff result (measured at review). The script shows the hyperparameters through `eval_summary.json` and must not claim that `diff` reports them.
  - Expected outcome: `python examples/14_ml_train_eval.py` exits 0, prints `[PASS]`, writes two completed manifests under `runs/`, and prints the phase list and both MSE values. A review prototype of steps 2 to 6 passed on CPython 3.12.
  - Execution state: performed

- [x] E-03 Create `examples/15_exec_and_bundle.py`, a wrapped pipeline step exported as a verified share-safe bundle.
  - Depends on: none
  - Steps, in order:
    1. Write a small input file (for example `exec_demo/input.csv`) in a subdirectory the example owns.
    2. Build a dummy secret at runtime (rule 7) and put it in a copy of `os.environ` as `OPENAI_API_KEY`. The default redaction pattern `src/pubrun/capture/redaction.py::DEFAULT_SECRET_REGEX` matches `api_key` and `key`, so this name is redacted.
    3. Run `python -m pubrun exec -i exec_demo/input.csv -o exec_demo/output.csv --label csv-copy-step -- <sys.executable> -c "<copy input to output>"` with that environment. The wrapped command stands for any non-Python tool; the docstring says so. Require exit 0 and that the output file exists.
    4. Find the new run by reading `runs/*/manifest.json` files created after step 3 and selecting the one whose `run.run_label` is `csv-copy-step`. Require `invocation.entrypoint_type == "exec"`, one `data_files.inputs` entry, and one `data_files.outputs` entry. Require the `OPENAI_API_KEY` entry in `environment.variables` to have value `{"representation": "redacted"}`.
    5. Run `python -m pubrun bundle <run_id> -o exec_demo/bundle.zip --force --json` (using `--force` so re-running the example in the same directory stays idempotent). Require exit 0 and `share_safe` true in the JSON.
    6. Run `python -m pubrun bundle --verify exec_demo/bundle.zip --json`. Require exit 0, `valid` true, `share_safe` true, and an empty `share_safety_findings` list.
    7. Open the archive with `zipfile` and decode each member as Unicode Transformation Format 8-bit (UTF-8). Require that no member contains the dummy secret value as a substring. Inspect the bundled `manifest.json` inside the archive and require that `host.hostname` (if present) is `"[REDACTED]"` and `process.user.username` (if present) is redacted. Gather local identity needles by calling `getpass.getuser()` and `socket.gethostname()` inside `try/except Exception` (container-safe), keeping only names with length `>= 3` whose lowercase is not in `{"unknown", "localhost", "local"}` (matching `src/pubrun/bundle/share_safety.py::_DEGENERATE_IDENTITY_LOWER`). For each kept name, require no whole-word match (`(?<![A-Za-z0-9_])` + `re.escape(name)` + `(?![A-Za-z0-9_])`, matching `src/pubrun/bundle/share_safety.py::_matches_identity_needles`) in any JSON string value of `.json`/`.jsonl` members (walking values so JSON schema keys like `"user"` or `"host"` never cause false hits) or in any non-JSON member's text. Print the member list, then `[PASS]`.
  - Expected outcome: `python examples/15_exec_and_bundle.py` exits 0, prints `[PASS]`, creates an `exec` run manifest under `runs/`, and writes a verified share-safe `exec_demo/bundle.zip`. A review prototype of steps 3 to 7 passed on CPython 3.12: the bundle held 5 members and contained neither the secret, the username, nor the hostname, while the raw manifest contained the username and hostname.
  - Execution state: performed

### Task group 2: Document the examples and validate them under both harnesses

- [x] E-04 Update the user documentation that lists the examples.
  - Depends on: E-01, E-02, E-03
  - `README.md`, section "Examples": replace the two bullets "**An HPC array job:** no dedicated worked example yet; ..." and "**An ML training and evaluation run:** no dedicated worked example yet; ..." with links to `examples/13_hpc_array_meta_ref.py` and `examples/14_ml_train_eval.py`, keeping the `docs/hpc.md` link on the HPC bullet. Add one bullet for `examples/15_exec_and_bundle.py` (wrapping a non-Python step and sharing the result). Change "(`00_*` through `12_*`, plus a `verify_all.py` harness)" to "`00_*` through `15_*`" (or the highest numbered example present at execution time). Use the same absolute GitHub URL form as the neighbouring bullets.
  - `docs/research-use.md`: change "(`00_auto_start.py` through `12_external_file_provenance.py`, all 13 numbered scripts)" to name `15_exec_and_bundle.py` and the current total count of `examples/[0-9]*.py` scripts (16 at authoring time).
  - `CHANGELOG.md`, `## [Unreleased]` > `### Documentation`: add one entry naming the three new examples.
  - Write no em dash and no en dash in any added or changed line (`AGENTS.md` dash rule for user-facing prose).
  - Expected outcome: no "no dedicated worked example yet" text remains in `README.md`; all three files name the new examples; the dash check below finds nothing.
  - Execution state: performed

- [x] E-05 Run both example harnesses and confirm that they pick up the new examples.
  - Depends on: E-01, E-02, E-03
  - `tests/test_examples_smoke.py` collects `examples/[0-9]*.py` by glob, so it needs no edit to find the new scripts. Edit it only if a run shows that it cannot check one of them; a behavior assertion added there must call the script and check its output, never read the script's source text (`AGENTS.md`, "TEST OUTCOMES, NOT CODE STRUCTURE"). If no edit is needed, acknowledge the declared path at finalization with `--scope-ack`.
  - Run `python -m pytest tests/test_examples_smoke.py -v --no-cov` and `python examples/verify_all.py`.
  - Expected outcome: every numbered example collected from `examples/[0-9]*.py` at execution time passes under `tests/test_examples_smoke.py` with zero failures and zero skips (16 at authoring time), explicitly including `13_hpc_array_meta_ref.py`, `14_ml_train_eval.py`, and `15_exec_and_bundle.py`. `verify_all.py` reports every script, including the three new ones and `minimal-research-workflow/analysis.py`, with no `[FAIL]` line and exit 0.
  - Execution state: performed

## Project conventions discovered (Step 0)

- `tests/test_examples_smoke.py::test_example_runs_and_creates_manifest` runs each `examples/[0-9]*.py` in its own `tmp_path`. `examples/verify_all.py::main` runs every numbered example and then `minimal-research-workflow/analysis.py` in ONE shared temporary directory. Both strip `PUBRUN_*`, set `PYTHONPATH=src` and `XDG_CONFIG_HOME`, use a 120-second timeout, and require exit 0, `[PASS]`, and a new `runs/*/manifest.json`.
- CI runs `pytest tests/` (which includes the smoke test) on 3 operating systems with Python 3.8 to 3.14, and runs `python examples/verify_all.py` once on Ubuntu with Python 3.12 (`.github/workflows/ci.yml`).
- `README.md` section "Examples" says that no dedicated worked example exists yet for an HPC array job or an ML training and evaluation run, and lists the set as `00_*` through `12_*`. `docs/research-use.md` says "all 13 numbered scripts".
- The parent snapshot command is `pubrun meta` (`--basic`, `--standard`, `--deep`, `--out`). `PUBRUN_META_REF` is read by `src/pubrun/config.py::resolve_config`. Hydration of a snapshot outside the run directory needs `[report].meta_ref_allowed_dirs` or `[report].allow_external_meta_ref` (`src/pubrun/report/utils.py::_is_meta_ref_allowed`, `docs/hpc.md` "Parent snapshots (`meta_ref`)").
- `pubrun status --json --job <id>` filters by `scheduler.array_job_id` and returns `matched_runs` and `runs[].scheduler` (`src/pubrun/__main__.py::_run_status`). Slurm variables are read by `src/pubrun/capture/scheduler.py::get_scheduler_info`.
- `pubrun exec` accepts `-i`, `-o`, and `--label`, which records `run.run_label` in the manifest (`src/pubrun/__main__.py::main`, `exec_parser`). `pubrun bundle` accepts run selectors, `-o`, `--json`, and `--verify ARCHIVE`.
- User-facing prose in `README.md`, `docs/`, and `CHANGELOG.md` must contain no em or en dashes (`AGENTS.md`, agent execution contract).
- Examples must run offline with only the Python standard library and `pubrun`. pubrun needs `tomli` on Python versions before 3.11 (`pyproject.toml`); the installed package provides it.

## Findings

| Finding ID | Severity | Remediation Risk | Persona | Summary |
|---|---|---|---|---|
| UC-07 | Low-Medium | Low | Novice / Researcher / HPC Operator | `README.md` explicitly notes there is no dedicated worked example yet for an HPC array job or an ML training and evaluation run, and `examples/` contains no end-to-end example exercising `pubrun exec` + `pubrun bundle` (nor smoke tests for those three core workflows). |

## Proposed changes (ordered, validatable)

1. **`examples/13_hpc_array_meta_ref.py`** (E-01): writes an allowlist into its own `hpc_project/.pubrun.toml`, creates a parent snapshot with `python -m pubrun meta`, runs 3 simulated Slurm array tasks with `PUBRUN_META_REF`, and checks the `pubrun status --json` array rollup, the `pubrun status --json --job` per-task drill-down, `pubrun show --json` hydration, and a task-to-task `pubrun diff --json`.
2. **`examples/14_ml_train_eval.py`** (E-02): runs a pure-Python linear-model training and evaluation for a baseline and a tuned variant with `pubrun.tracked_run`, `pubrun.phase`, `pubrun.annotate`, `pubrun.register_output`, and `pubrun.report`, then compares them with `pubrun.diff` and `pubrun diff --json`.
3. **`examples/15_exec_and_bundle.py`** (E-03): wraps a stand-in command with `python -m pubrun exec -i -o --label`, exports it with `python -m pubrun bundle --force`, verifies it with `python -m pubrun bundle --verify`, and checks that the dummy `OPENAI_API_KEY` value is absent from the archive and that identity fields and non-degenerate username/hostname values are redacted.
4. **`README.md`, `docs/research-use.md`, `CHANGELOG.md`** (E-04): link and count the new examples, with no em or en dashes.
5. **`tests/test_examples_smoke.py` and `examples/verify_all.py`** (E-05): run both harnesses; edit the smoke test only if needed.

## Deferred / out of scope (with reason)

- Live Slurm `sbatch` submission examples or GPU-dependent PyTorch examples are out of scope because CI and developer laptops run offline without Slurm daemons or GPUs.
  - Carrier-Declined: the examples simulate the scheduler through its environment variables, which is the same input pubrun reads on a real cluster; a live-cluster example cannot run in CI.
- A `--label` on the Python API (`pubrun.tracked_run(label=...)`) is owned by sibling `ogpfbh` E-01. E-02 uses `pubrun.report` for the variant name so it does not depend on that change.
  - Carrier: ogpfbh

## Scope check

- Over-scope: none. The plan adds three examples and updates the three user documents that list the examples.
- Under-scope: none after review. The review added `docs/research-use.md` and `CHANGELOG.md`, which also state the example count or list user-visible changes.

## Required tests / validation

- Run each new example directly in an empty temporary directory with `PYTHONPATH=src`, and paste the output (V-01 to V-03).
- Run `python -m pytest tests/test_examples_smoke.py -v --no-cov` and paste the actual output (V-05).
- Run `python examples/verify_all.py` and paste the actual output (V-05).
- Run the dash check on the documentation diff and paste the output (V-04).
- The smoke test also runs on Windows and macOS with Python 3.8 to 3.14 in CI. The executor does not push, so record that CI confirmation as outstanding in V-05; do not claim it.

## Spec / documentation sync

- No spec changes. The examples use existing commands and keys only.
- `README.md` "Examples", `docs/research-use.md`, and `CHANGELOG.md` `[Unreleased]` are updated in E-04.

## Open questions

None.

## Validation and cross-check (verify before reporting done)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'.

- [x] V-01 validates E-01
  - Required evidence: paste the output of `python <repo>/examples/13_hpc_array_meta_ref.py` run in an empty temporary directory with `PYTHONPATH=<repo>/src`, showing the array rollup (`array_groups`), `--job` drill-down, hydration, and diff summary lines, `[PASS]`, and exit code 0. Paste `ls runs` (3 run directories) and the result of checking that no `.pubrun.toml` exists in that working directory. Paste `grep -n "pubrun snapshot" examples/13_hpc_array_meta_ref.py` with no match.
  - Observed evidence:
    ```text
    Testing 13_hpc_array_meta_ref...
      array_groups rollup: array_job_id=990013, task_count=3
      --job drill-down: matched_runs=3, array_task_ids=['0', '1', '2']
      show hydration: status=hydrated, inherited_sections=['packages', 'git']
      diff changed scheduler keys: ['scheduler.array_task_id', 'scheduler.job_id']
    [PASS] PASS: 13_hpc_array_meta_ref.py
    V01_EXIT=0
    --- ls runs ---
    pubrun-inline-20261130T164808Z-741776-3fc980d9
    pubrun-inline-20261130T164808Z-741784-cf8712a8
    pubrun-inline-20261130T164808Z-741792-f47027bb
    --- root .pubrun.toml check ---
    no .pubrun.toml in working directory (exit 0)
    --- grep pubrun snapshot ---
    GREP_SNAPSHOT_EXIT=1
    ```
  - Result: pass

- [x] V-02 validates E-02
  - Required evidence: paste the output of `python <repo>/examples/14_ml_train_eval.py` run in an empty temporary directory, showing the phase names `data_prep`, `train`, `eval`, both MSE values with the tuned value lower, `[PASS]`, and exit code 0. Paste `ls runs` showing 2 run directories.
  - Observed evidence:
    ```text
    Testing 14_ml_train_eval...
      phases: ['data_prep', 'eval', 'train']
      baseline (eval_summary.json): lr=0.01, mse=0.077948
      tuned (eval_summary.json):    lr=0.05, mse=0.015387
    [PASS] PASS: 14_ml_train_eval.py
    V02_EXIT=0
    --- ls runs ---
    pubrun-14_ml_train_eval-20261130T164809Z-741812-c3b1c48a
    pubrun-14_ml_train_eval-20261130T164809Z-741812-d3dcf61f
    ```
  - Result: pass

- [x] V-03 validates E-03
  - Required evidence: paste the output of `python <repo>/examples/15_exec_and_bundle.py` run in an empty temporary directory, showing the bundle member list, `[PASS]`, and exit code 0. Paste `python -m pubrun bundle --verify exec_demo/bundle.zip --json` output from that directory showing `"valid": true`, `"share_safe": true`, and `"share_safety_findings": []`. Paste `git grep -nE "not-a-real-key-[0-9a-f]{8}" -- examples/15_exec_and_bundle.py` showing no match, which shows the dummy secret is built at runtime and never committed whole.
  - Observed evidence:
    Note: `src/pubrun/bundle/share_safety.py::REDACTED` defines `"<redacted>"` (not `"[REDACTED]"`) for `host.hostname` and `{"representation": "redacted"}` for `process.user.username`; `examples/15_exec_and_bundle.py` checks pubrun's real contract.
    ```text
    Testing 15_exec_and_bundle...
      bundle members (5): ['bundle_manifest.json', 'runs/93a797cf/config.resolved.json', 'runs/93a797cf/events.jsonl', 'runs/93a797cf/manifest.json', 'runs/93a797cf/methods.md']
    [PASS] PASS: 15_exec_and_bundle.py
    V03_EXIT=0
    --- bundle verify ---
    {
      "schema_version": "1.0",
      "pubrun_version": "1.4.0",
      "mode": "verify",
      "archive_path": "exec_demo/bundle.zip",
      "format": "zip",
      "valid": true,
      "share_safe": true,
      "share_safety_version": 1,
      "ro_crate_present": false,
      "ro_crate_valid": null,
      "file_count": 5,
      "run_ids": [
        "93a797cf"
      ],
      "errors": [],
      "share_safety_findings": []
    }
    VERIFY_EXIT=0
    --- git grep -nE "not-a-real-key-[0-9a-f]{8}" -- examples/15_exec_and_bundle.py (post-commit) ---
    GIT_GREP_EXIT=1
    ```
  - Result: pass

- [x] V-04 validates E-04
  - Required evidence: paste `git diff -- README.md docs/research-use.md CHANGELOG.md`. Paste `grep -n "no dedicated worked example yet" README.md` with no match. Paste the output of a portable dash check (`git diff -U0 -- README.md docs/research-use.md CHANGELOG.md | python -c 'import sys; bad = [l for l in sys.stdin if l.startswith("+") and not l.startswith("+++") and ("\u2014" in l or "\u2013" in l)]; print("".join(bad)); sys.exit(1 if bad else 0)'`) showing no match and exit 0.
  - Observed evidence:
    ```diff
    diff --git a/CHANGELOG.md b/CHANGELOG.md
    index cdfbf5d..5138d5f 100644
    --- a/CHANGELOG.md
    +++ b/CHANGELOG.md
    @@ -28,6 +28,7 @@ The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).
     - **Cross-platform and HPC shell compatibility.** Fixed Bash 3.2/4.2 compatibility (`mapfile` replacement, empty `PUBRUN_EXCLUDE` array guard in `submit_bench.sh`, and PBS/LSF/SGE heredoc stdin forwarding), passed `GIT_OPTIONAL_LOCKS=0` on all read-only `git` subprocesses to prevent `.git/index.lock` collisions across concurrent HPC array tasks, fixed Windows `ctypes` structure/DLL caching and native memory/GPU capture, POSIX `popen` signal exit decoding, `git.py` `SubprocessSpy` bypass without importing `subprocesses` under `nopatch`, and Windows Textual modal-mount test stability.

     ### Documentation
    +- Added three offline worked example scripts (`examples/13_hpc_array_meta_ref.py` for a simulated Slurm job array with `PUBRUN_META_REF` parent hydration, `examples/14_ml_train_eval.py` for an ML training and evaluation comparison, and `examples/15_exec_and_bundle.py` for `pubrun exec` plus share-safe `pubrun bundle` verification) and updated example links and counts in `README.md` and `docs/research-use.md`.
     - Synchronized `docs/functional_spec.md`, `docs/architecture.md`, `docs/cli.md`, `docs/configuration.md`, `docs/manifest.md`, `docs/hpc.md`, `docs/api.md`, `docs/design/file-io-provenance-evaluation.md`, `README.md`, `CONTRIBUTING.md`, `CITATION.cff`, `benchmarks/README.md`, and `examples/` with the current runtime surface, fixed five broken markdown anchors, removed Unicode em dashes from user-facing strings and docs, and switched examples `00` and `03` to public `pubrun.get_current_run()`.

     ## [1.4.0] - 2026-11-26
    diff --git a/README.md b/README.md
    index ebd7140..4f7d10b 100644
    --- a/README.md
    +++ b/README.md
    @@ -54,10 +54,11 @@ The [`examples/`](https://github.com/fariello/pubrun/tree/main/examples) directo
     - **A data or analysis run:** [`examples/minimal-research-workflow/`](https://github.com/fariello/pubrun/tree/main/examples/minimal-research-workflow) (a full round trip on synthetic data: run, inspect, diff two runs, extract a rerun command).
     - **Recording inputs and outputs** (ETL, scrapers, file-producing jobs): [`examples/12_external_file_provenance.py`](https://github.com/fariello/pubrun/blob/main/examples/12_external_file_provenance.py) (`register_input()`/`register_output()`), and [`examples/07_file_capture.py`](https://github.com/fariello/pubrun/blob/main/examples/07_file_capture.py) for detection of input files named on the command line.
     - **Comparing two runs:** [`examples/08_diff_engine.py`](https://github.com/fariello/pubrun/blob/main/examples/08_diff_engine.py).
    -- **An HPC array job:** no dedicated worked example yet; see [HPC](https://github.com/fariello/pubrun/blob/main/docs/hpc.md) for the parent-child `PUBRUN_META_REF` pattern.
    -- **An ML training and evaluation run:** no dedicated worked example yet; the pattern is the same one import, plus the deep-dive links above.
    +- **An HPC array job:** [`examples/13_hpc_array_meta_ref.py`](https://github.com/fariello/pubrun/blob/main/examples/13_hpc_array_meta_ref.py) (simulated Slurm job array sharing one `pubrun meta` parent snapshot through `PUBRUN_META_REF`, with array rollup, per-task drill-down, hydration, and task-to-task diff; see [HPC](https://github.com/fariello/pubrun/blob/main/docs/hpc.md) for cluster guidance).
    +- **An ML training and evaluation run:** [`examples/14_ml_train_eval.py`](https://github.com/fariello/pubrun/blob/main/examples/14_ml_train_eval.py) (offline baseline and tuned runs using phases, annotations, registered model outputs, evaluation reports, and `pubrun diff`).
    +- **Wrapping a non-Python step and sharing the result:** [`examples/15_exec_and_bundle.py`](https://github.com/fariello/pubrun/blob/main/examples/15_exec_and_bundle.py) (`pubrun exec` with explicit input, output, and label, followed by `pubrun bundle` export, `--verify`, and secret and identity redaction checks).

    -See [`examples/`](https://github.com/fariello/pubrun/tree/main/examples) for the full set (`00_*` through `12_*`, plus a `verify_all.py` harness).
    +See [`examples/`](https://github.com/fariello/pubrun/tree/main/examples) for the full set (`00_*` through `15_*`, plus a `verify_all.py` harness).

     ## Features

    diff --git a/docs/research-use.md b/docs/research-use.md
    index cb2daac..edaae24 100644
    --- a/docs/research-use.md
    +++ b/docs/research-use.md
    @@ -41,8 +41,8 @@ demonstrates the full round trip:
     7. Extracting a rerun command

     It is exercised by `tests/test_example_minimal_research_workflow.py`, so it stays runnable as
    -the code evolves. The `examples/` directory also holds focused single-feature scripts
    -(`00_auto_start.py` through `12_external_file_provenance.py`, all 13 numbered scripts) plus a
    +the code evolves. The `examples/` directory also holds focused single-feature and workflow scripts
    +(`00_auto_start.py` through `15_exec_and_bundle.py`, all 16 numbered scripts) plus a
     `verify_all.py` harness.

     ## How to cite pubrun
    ```
    ```text
    --- grep no dedicated worked example yet ---
    GREP_NO_EXAMPLE_EXIT=1
    --- dash check ---
    DASH_CHECK_EXIT=0
    ```
  - Result: pass

- [x] V-05 validates E-05
  - Required evidence: paste the actual output of `python -m pytest tests/test_examples_smoke.py -v --no-cov` showing zero failures and zero skips across every numbered example collected from `examples/[0-9]*.py` at execution time (re-derived from disk; 16 at authoring time), explicitly including `13_hpc_array_meta_ref.py`, `14_ml_train_eval.py`, and `15_exec_and_bundle.py`. Paste the actual output of `python examples/verify_all.py` showing each new script and `minimal-research-workflow/analysis.py`, no `[FAIL]` line, and exit code 0. State that the CI matrix confirmation is outstanding until a maintainer pushes.
  - Observed evidence:
    `tests/test_examples_smoke.py` required no edit because it collects `examples/[0-9]*.py` by glob and collected all 16 numbered scripts automatically. Python 3.8 AST compatibility verified with `ast.parse(..., feature_version=(3, 8))` on all three new scripts. CI matrix confirmation (Windows and macOS, Python 3.8 to 3.14) remains outstanding until a maintainer pushes.
    ```text
    ============================= test session starts ==============================
    collecting ... collected 16 items

    tests/test_examples_smoke.py::test_example_runs_and_creates_manifest[00_auto_start.py] PASSED [  6%]
    tests/test_examples_smoke.py::test_example_runs_and_creates_manifest[01_minimal_start_stop.py] PASSED [ 12%]
    tests/test_examples_smoke.py::test_example_runs_and_creates_manifest[02_context_manager.py] PASSED [ 18%]
    tests/test_examples_smoke.py::test_example_runs_and_creates_manifest[03_audit_decorator.py] PASSED [ 25%]
    tests/test_examples_smoke.py::test_example_runs_and_creates_manifest[04_annotate_events.py] PASSED [ 31%]
    tests/test_examples_smoke.py::test_example_runs_and_creates_manifest[05_execution_phases.py] PASSED [ 37%]
    tests/test_examples_smoke.py::test_example_runs_and_creates_manifest[06_subprocess_spy.py] PASSED [ 43%]
    tests/test_examples_smoke.py::test_example_runs_and_creates_manifest[07_file_capture.py] PASSED [ 50%]
    tests/test_examples_smoke.py::test_example_runs_and_creates_manifest[08_diff_engine.py] PASSED [ 56%]
    tests/test_examples_smoke.py::test_example_runs_and_creates_manifest[09_cli_methods.py] PASSED [ 62%]
    tests/test_examples_smoke.py::test_example_runs_and_creates_manifest[10_hardware_probe.py] PASSED [ 68%]
    tests/test_examples_smoke.py::test_example_runs_and_creates_manifest[11_cli_report.py] PASSED [ 75%]
    tests/test_examples_smoke.py::test_example_runs_and_creates_manifest[12_external_file_provenance.py] PASSED [ 81%]
    tests/test_examples_smoke.py::test_example_runs_and_creates_manifest[13_hpc_array_meta_ref.py] PASSED [ 87%]
    tests/test_examples_smoke.py::test_example_runs_and_creates_manifest[14_ml_train_eval.py] PASSED [ 93%]
    tests/test_examples_smoke.py::test_example_runs_and_creates_manifest[15_exec_and_bundle.py] PASSED [100%]

    ============================== 16 passed in 6.76s ==============================
    PYTEST_EXIT=0
    ```
    ```text
    Starting pubrun examples verification...
    ============================================================
    Executing 00_auto_start.py...
    Testing 00_auto_start...
    [PASS] PASS: 00_auto_start.py
    ------------------------------------------------------------
    Executing 01_minimal_start_stop.py...
    Testing 01_minimal_start_stop...
    [PASS] PASS: 01_minimal_start_stop.py
    ------------------------------------------------------------
    Executing 02_context_manager.py...
    Testing 02_context_manager...
    [PASS] PASS: 02_context_manager.py
    ------------------------------------------------------------
    Executing 03_audit_decorator.py...
    Testing 03_audit_decorator...
    [PASS] PASS: 03_audit_decorator.py
    ------------------------------------------------------------
    Executing 04_annotate_events.py...
    Testing 04_annotate_events...
    [PASS] PASS: 04_annotate_events.py
    ------------------------------------------------------------
    Executing 05_execution_phases.py...
    Testing 05_execution_phases...
    [PASS] PASS: 05_execution_phases.py
    ------------------------------------------------------------
    Executing 06_subprocess_spy.py...
    Testing 06_subprocess_spy...
    [PASS] PASS: 06_subprocess_spy.py
    ------------------------------------------------------------
    Executing 07_file_capture.py...
    Testing 07_file_capture...
    [PASS] PASS: 07_file_capture.py
    ------------------------------------------------------------
    Executing 08_diff_engine.py...
    Testing 08_diff_engine...
    [PASS] PASS: 08_diff_engine.py
    ------------------------------------------------------------
    Executing 09_cli_methods.py...
    Testing 09_cli_methods...
    [PASS] PASS: 09_cli_methods.py
    ------------------------------------------------------------
    Executing 10_hardware_probe.py...
    Testing 10_hardware_probe...
    [PASS] PASS: 10_hardware_probe.py
    ------------------------------------------------------------
    Executing 11_cli_report.py...
    Testing 11_cli_report...
    [PASS] PASS: 11_cli_report.py
    ------------------------------------------------------------
    Executing 12_external_file_provenance.py...
    Testing 12_external_file_provenance...
    [PASS] PASS: 12_external_file_provenance.py
    ------------------------------------------------------------
    Executing 13_hpc_array_meta_ref.py...
    Testing 13_hpc_array_meta_ref...
    [PASS] PASS: 13_hpc_array_meta_ref.py
    ------------------------------------------------------------
    Executing 14_ml_train_eval.py...
    Testing 14_ml_train_eval...
    [PASS] PASS: 14_ml_train_eval.py
    ------------------------------------------------------------
    Executing 15_exec_and_bundle.py...
    Testing 15_exec_and_bundle...
    [PASS] PASS: 15_exec_and_bundle.py
    ------------------------------------------------------------
    Executing minimal-research-workflow/analysis.py...
    ------------------------------------------------------------
    [SUCCESS] All examples passed.
    ```
  - Result: pass

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

Execution contract (applies once a human approves, `- Status: approved`):

1. **Open questions gate:** all open questions are resolved (there are none). This plan has no prerequisite plans. Orchestrator `vyqd2t` waits for it. Siblings `1vjfcg` and `ogpfbh` change `pubrun exec` and run labels; if either has executed first, run the new examples against the current code, and keep any check that still holds rather than adapting it to a new feature.
2. **Scope fence:** the declared scope is the paths in `- Scope-Paths:`. If another path must be edited to complete the task correctly, make the edit and justify it with `--scope-reason` at finalization, and acknowledge any declared but unmodified path (for example `tests/test_examples_smoke.py`) with `--scope-ack`. Stop only for a genuinely unsafe condition, such as an unresolvable concurrent-edit conflict.
3. **Honesty rule:** paste the actual runner output in every `V-*` `Observed evidence:` field. Never claim that an example, test, or harness passed without running it. If an example check fails because pubrun behaves differently than this plan states, fix the example only when the plan's statement was wrong; if pubrun's behavior is a defect, mark the item `failed` and report it rather than weakening the check.
4. **Path-scoped commits:** commit only this plan's changed files with `aw commit iuo5kh -- <paths>`. Never use `git add -A`, never commit the generated `runs/`, `hpc_project/`, or `exec_demo/` directories or any bundle archive, never commit unrelated files, and never push.
5. **Lifecycle transition:** after every `E-*` item is `performed`, every `V-*` item is `pass`, and `aw ipd lint --phase pre-transition` passes: in a managed lane, report the completed work and evidence so the runner finalizes the transition; in a direct execution outside a managed lane, run `aw ipd finalize iuo5kh`.
