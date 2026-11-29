# IPD: Add worked HPC array, ML train-eval, and exec-bundle examples

- Date: 2026-11-28
- Kind: child
- Concern: use-cases
- Scope: whole project (pubrun)
- Scope-Paths: examples/13_hpc_array_meta_ref.py, examples/14_ml_train_eval.py, examples/15_exec_and_bundle.py, README.md, tests/test_examples_smoke.py
- Item-Dependencies: none
- Status: to-review
- Work-Kind: feature
- Priority: low
- Set: a1128-usecase
- Order: 4
- Highest E allocated: 04
- Author: Antigravity
- Id: iuo5kh

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md`, including requirement 12 (diagrams).

## Workflow history

- 2026-11-28 draft (Antigravity): created.
- 2026-11-28 /assess use-cases (Antigravity): assessed; proposed 4 changes closing UC-07.

## Goal

Provide self-contained, fast, offline runnable worked examples for the three core workflows currently missing from `examples/` and explicitly flagged as missing in `README.md`: an HPC array job with `PUBRUN_META_REF`, a pure-stdlib ML training/evaluation workflow with phases/metrics/comparison, and a polyglot `pubrun exec` + share-safe `pubrun bundle` workflow.

## Detailed Implementation Checklist (TODO)

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: each E-item is one focused step and its matching V-item requires pasted empirical output. Accepted execution states: blocked, failed, pending, performed; terminal gate demands 'performed'.

### Task group 1: Author three runnable offline worked examples

- [ ] E-01 Create `examples/13_hpc_array_meta_ref.py` demonstrating a simulated Slurm job array workflow (`pubrun snapshot` -> `PUBRUN_META_REF` shared across 3 array tasks with `SLURM_ARRAY_JOB_ID`/`SLURM_ARRAY_TASK_ID` env vars -> `pubrun status` array rollup and `pubrun diff` across tasks), printing `[PASS]` and writing valid `runs/*/manifest.json` files offline with zero external dependencies.
  - Depends on: none
  - Expected outcome: Running `python examples/13_hpc_array_meta_ref.py` in a fresh temporary directory exits 0, prints `[PASS]`, creates hydrated array-task manifests under `runs/`, and verifies `PUBRUN_META_REF` inheritance.
  - Execution state: pending

- [ ] E-02 Create `examples/14_ml_train_eval.py` demonstrating an offline pure-Python training and evaluation workflow (two sequential runs with `pubrun.tracked_run`, `pubrun.phase` for data-prep/train/eval, `pubrun.annotate` for hyperparameters and validation metrics, `pubrun.report` for an evaluation summary, and `pubrun.diff` comparing baseline vs tuned run), printing `[PASS]` and creating valid manifests under `runs/`.
  - Depends on: none
  - Expected outcome: Running `python examples/14_ml_train_eval.py` in a fresh temporary directory exits 0, prints `[PASS]`, writes two completed manifests under `runs/`, and prints the structured diff between baseline and tuned runs.
  - Execution state: pending

- [ ] E-03 Create `examples/15_exec_and_bundle.py` demonstrating a non-Python / polyglot pipeline step wrapped via `python -m pubrun exec -i <input> -o <output> --label ... -- <cmd>` followed by `python -m pubrun bundle <run-id>` and `python -m pubrun bundle --verify`, printing `[PASS]` and verifying share-safe redaction and manifest integrity offline.
  - Depends on: none
  - Expected outcome: Running `python examples/15_exec_and_bundle.py` in a fresh temporary directory exits 0, prints `[PASS]`, creates an `exec` run manifest under `runs/`, exports a verified share-safe bundle archive, and confirms sensitive dummy env vars are redacted inside the bundle.
  - Execution state: pending

### Task group 2: Link examples in `README.md` and validate under smoke suite

- [ ] E-04 Update `README.md` (replacing the "no dedicated worked example yet" placeholders for HPC array job and ML training/evaluation and adding a link for the polyglot `pubrun exec` + `pubrun bundle` example) and verify `tests/test_examples_smoke.py` and `examples/verify_all.py` discover and pass all numbered examples including `13_hpc_array_meta_ref.py`, `14_ml_train_eval.py`, and `15_exec_and_bundle.py` (extending `tests/test_examples_smoke.py` if any additional assertion is needed for the new examples' artifacts).
  - Depends on: E-01, E-02, E-03
  - Expected outcome: `README.md` links cleanly to all three new examples with no em or en dashes in user-facing prose, and both `pytest tests/test_examples_smoke.py` and `python examples/verify_all.py` pass with zero failures.
  - Execution state: pending

## Project conventions discovered (Step 0)

- `examples/verify_all.py` and `tests/test_examples_smoke.py` automatically discover every `examples/[0-9]*.py` script, execute each in a fresh temporary directory with `PYTHONPATH=src` and stripped `PUBRUN_*` env vars, require exit code 0, require `[PASS]` in stdout, and require at least one `runs/*/manifest.json` file to be created.
- `README.md` currently notes explicitly that no dedicated worked examples exist yet for an HPC array job or an ML training and evaluation run.
- User-facing prose in `README.md` must contain no em or en dashes (per repository prose convention).
- All examples must run cleanly offline using only the Python standard library and `pubrun` (no `torch`/`numpy` dependency required).

## Findings

| Finding ID | Severity | Remediation Risk | Persona | Summary |
|---|---|---|---|---|
| UC-07 | Low-Medium | Low | Novice / Researcher / HPC Operator | `README.md` explicitly notes there is no dedicated worked example yet for an HPC array job or an ML training and evaluation run, and `examples/` contains no end-to-end example exercising `pubrun exec` + `pubrun bundle` (nor smoke tests for those three core workflows). |

## Proposed changes (ordered, validatable)

1. **`examples/13_hpc_array_meta_ref.py`**: Self-contained offline script that creates a parent snapshot via `python -m pubrun snapshot`, launches 3 simulated Slurm array tasks with `PUBRUN_META_REF` and `SLURM_ARRAY_JOB_ID`/`SLURM_ARRAY_TASK_ID`, verifies `python -m pubrun status --json` sees the array runs, and prints `[PASS]`.
2. **`examples/14_ml_train_eval.py`**: Self-contained pure-stdlib gradient-descent / linear-model training + evaluation example running baseline and tuned variants via `pubrun.tracked_run`, `pubrun.phase`, `pubrun.annotate`, `pubrun.report`, and `pubrun.diff`, verifying both manifests and printing `[PASS]`.
3. **`examples/15_exec_and_bundle.py`**: Self-contained script that invokes `python -m pubrun exec` on a non-Python-style standalone command with explicit `-i` input, `-o` output, and `--label`, exports a share-safe bundle via `python -m pubrun bundle`, verifies it via `python -m pubrun bundle --verify`, checks that a dummy `OPENAI_API_KEY` env var is redacted in the bundled manifest, and prints `[PASS]`.
4. **`README.md` & `tests/test_examples_smoke.py`**: Update `README.md` workflow links (no em/en dashes) and confirm `tests/test_examples_smoke.py` exercises all new examples cleanly.

## Deferred / out of scope (with reason)

- Live Slurm `sbatch` submission examples or GPU-dependent PyTorch examples are out of scope because CI and developer laptops run offline without Slurm daemons or GPUs.

## Scope check

- Over-scope: none. Only adds three offline worked examples, updates `README.md` links, and validates with the existing smoke harness.
- Under-scope: none. Closes every example gap called out in `README.md` plus `exec` + `bundle`.

## Required tests / validation

- Run `pytest tests/test_examples_smoke.py` and paste actual output.
- Run `python examples/verify_all.py` and paste actual output.

## Spec / documentation sync

- Update `README.md` worked-examples section to link to `examples/13_hpc_array_meta_ref.py`, `examples/14_ml_train_eval.py`, and `examples/15_exec_and_bundle.py`.

## Open questions

None.

## Validation and cross-check (verify before reporting done)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'.

- [ ] V-01 validates E-01
  - Required evidence: Paste runner output of `python examples/13_hpc_array_meta_ref.py` (or `pytest -k 13_hpc_array_meta_ref`) showing exit 0, `[PASS]`, and created `runs/*/manifest.json` array manifests.
  - Observed evidence:
  - Result: pending

- [ ] V-02 validates E-02
  - Required evidence: Paste runner output of `python examples/14_ml_train_eval.py` (or `pytest -k 14_ml_train_eval`) showing exit 0, `[PASS]`, two manifests, and diff output.
  - Observed evidence:
  - Result: pending

- [ ] V-03 validates E-03
  - Required evidence: Paste runner output of `python examples/15_exec_and_bundle.py` (or `pytest -k 15_exec_and_bundle`) showing exit 0, `[PASS]`, bundle verification success, and confirmed secret redaction.
  - Observed evidence:
  - Result: pending

- [ ] V-04 validates E-04
  - Required evidence: Paste actual output of `pytest tests/test_examples_smoke.py` and `python examples/verify_all.py`, plus `git diff README.md` confirming updated links with no em or en dashes.
  - Observed evidence:
  - Result: pending

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

Do not execute until a human approves this plan (`- Status: approved`). Commit only the scoped paths via `aw commit iuo5kh -- <paths>` after all `E-*` and `V-*` items pass with pasted empirical evidence, then perform the post-gate lifecycle transition to `.aw/records/plans/executed/`.
