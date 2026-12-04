# IPD: Improve README onboarding, troubleshooting, and key examples

- Date: 2026-12-04
- Kind: child
- Concern: The documentation audit surfaced novice-onboarding and example-accuracy defects across `README.md` and key example scripts: (1) `README.md` has no Troubleshooting section, stops `## Quick Start` before `pubrun status` / `pubrun show`, omits optional extras (`pubrun[tui]` with Python `>=3.8.1`, `pubrun[bench]`) from `## Installation`, never links to `CONTRIBUTING.md` or `CODE_OF_CONDUCT.md`, loosely calls `examples/minimal-research-workflow/` "inspect" (which can be confused with `pubrun inspect`), and omits commit hash and Apache-2.0 attribution from the `--version` description; (2) `examples/13_hpc_array_meta_ref.py` claims to demonstrate parent-snapshot sharing so child tasks skip redundant package capture, yet calls `pubrun meta --basic` (which suppresses `packages` in the parent snapshot too, so zero packages are captured or hydrated); (3) `examples/10_hardware_probe.py` passes `capture={"hardware": {"depth": "deep"}}` and claims "deep hardware depth" even though `src/pubrun/capture/hardware.py::get_hardware` treats `"basic"`, `"standard"`, and `"deep"` identically; and (4) `examples/06_subprocess_spy.py`, `examples/07_file_capture.py`, and `examples/12_external_file_provenance.py` still use the legacy `os.environ["PUBRUN_AUTO_START"] = "false"` pattern and private/indirect `run_dir` lookups instead of `import pubrun.noauto as pubrun` and public `run_dir`.
- Scope: Update `README.md`, `examples/13_hpc_array_meta_ref.py`, `examples/10_hardware_probe.py`, `examples/06_subprocess_spy.py`, `examples/07_file_capture.py`, and `examples/12_external_file_provenance.py`. Remaining numbered examples (`01` through `05`, `08`, `14`) and whole-Set validation are handled in child `1ms03j`.
- Scope-Paths: README.md, examples/13_hpc_array_meta_ref.py, examples/10_hardware_probe.py, examples/06_subprocess_spy.py, examples/07_file_capture.py, examples/12_external_file_provenance.py
- Item-Dependencies: none
- Status: to-review
- Work-Kind: chore
- Priority: medium
- Set: doc-audit
- Order: 3
- Highest E allocated: 05
- Author: Antigravity model=Gemini
- Id: 5om37y

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md`, including requirement 12 (diagrams).

## Workflow history

- 2026-12-04 /assess documentation (Antigravity model=Gemini): assessed; proposed 4 improvements covering DOC-01 (example 10), DOC-02 (example 13), DOC-05 (README), and DOC-09 (examples 06, 07, 12).

## Goal

Ensure a new user can install, run, inspect, and troubleshoot `pubrun` from `README.md` alone, and fix misleading patterns in `examples/13_hpc_array_meta_ref.py`, `examples/10_hardware_probe.py`, `examples/06_subprocess_spy.py`, `examples/07_file_capture.py`, and `examples/12_external_file_provenance.py`.

## Detailed Implementation Checklist (TODO)

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: write for a modest executor that cannot hold much in its head. Each E-item is one step (one concern, about one file, executable in one focused pass) and its V-item names each unit it covers with its own check; a plan stays at about 5 E-items and 8 work Scope-Paths, else split it into more child plans (guidance, `IPD-Z603`). Accepted execution states: blocked, failed, pending, performed; terminal gate demands 'performed'.

### Task group 1: Improve README onboarding and fix key examples

- [ ] E-01 Update `README.md` onboarding sections (`## Installation`, `## Quick Start`, `### Examples`, and `### Diagnostic Flags`) to document Python `>=3.8` and optional extras (`pubrun[tui]` requiring Python `>=3.8.1`, `pubrun[bench]`), add immediate `pubrun status` and `pubrun show` follow-up commands to Quick Start, clarify the `examples/minimal-research-workflow/` command list, and note commit hash and Apache-2.0 attribution on `--version`.
  - Depends on: none
  - Expected outcome: A novice reading `README.md` can install optional extras and inspect a first run without scrolling to the bottom of the page.
  - Execution state: pending

- [ ] E-02 Add concise `## Troubleshooting` (covering the 5 common pitfalls: default-off console capture, `PUBRUN_META_REF` `blocked_by_policy`, NFS/Lustre slowness with `pubrun self-check`, `pubrun clean` remote-lock skips, and ghost mode) and `## Contributing` (linking `CONTRIBUTING.md` and `CODE_OF_CONDUCT.md` using GitHub `blob/main` URLs) sections to `README.md`.
  - Depends on: E-01
  - Expected outcome: `README.md` includes concise troubleshooting and contributor pointers with valid links and zero em/en dashes.
  - Execution state: pending

- [ ] E-03 Fix `examples/13_hpc_array_meta_ref.py` so Step 2 runs `pubrun meta --standard --out <meta_path>` (instead of `--basic`, which suppresses `packages` in the parent snapshot per `src/pubrun/report/meta_snapshot.py::_DEPTH_CAPTURE_OVERRIDES`), update its module docstring accordingly, use public `active.run_dir`, and assert in Step 5 not only that `"packages"` is in `parent_metadata.inherited_sections` but also that the hydrated `manifest["packages"]` has `capture_state.status != "suppressed"` and non-empty `records`.
  - Depends on: none
  - Expected outcome: `examples/13_hpc_array_meta_ref.py` genuinely demonstrates parent-to-child package hydration and passes standalone and under `examples/verify_all.py`.
  - Execution state: pending

- [ ] E-04 Update `examples/10_hardware_probe.py` so its docstring and `tracked_run(...)` call accurately reflect `src/pubrun/capture/hardware.py::get_hardware` (documenting default hardware capture and optional `capture_gpu_clock_speed` rather than implying `depth = "deep"` differs from `"basic"`), and use public `active.run_dir` instead of `getattr(getattr(active, "run_tracker", active), "run_dir", None)`.
  - Depends on: none
  - Expected outcome: `examples/10_hardware_probe.py` teaches accurate hardware capture configuration and passes standalone and under `tests/test_examples_smoke.py`.
  - Execution state: pending

- [ ] E-05 Update `examples/06_subprocess_spy.py`, `examples/07_file_capture.py`, and `examples/12_external_file_provenance.py` to replace the legacy `os.environ["PUBRUN_AUTO_START"] = "false"` + `import pubrun` pattern with canonical `import pubrun.noauto as pubrun`, and replace `getattr(getattr(active, "run_tracker", active), "run_dir", None)` with public `active.run_dir`.
  - Depends on: none
  - Expected outcome: All three examples use the canonical `pubrun.noauto` import mode and public `run_dir` property and pass under `tests/test_examples_smoke.py`.
  - Execution state: pending

## Project conventions discovered (Step 0)

- `README.md` uses full `https://github.com/fariello/pubrun/blob/main/...` links so links work when rendered on PyPI (`pyproject.toml` sets `readme = "README.md"`). Preserve that link style in `README.md`.
- `examples/verify_all.py` and `tests/test_examples_smoke.py` execute all numbered `examples/[0-9]*.py` scripts and assert `[PASS]` in stdout plus a generated `manifest.json`.
- Zero Unicode em/en dashes (`U+2014`/`U+2013`) in user-facing prose (`AGENTS.md`).

## Findings

| ID | Severity | Remediation Risk | Persona | Evidence | Proposed Action |
|---|---|---|---|---|---|
| `DOC-01` (ex 10) | High | Low | Software Engineer, Novice | `examples/10_hardware_probe.py` passes `capture={"hardware": {"depth": "deep"}}` as if `"deep"` differed from `"basic"` (contradicted by `src/pubrun/capture/hardware.py::get_hardware`). | `E-04` |
| `DOC-02` (ex 13) | High | Low | Operator, Novice | `examples/13_hpc_array_meta_ref.py` calls `pubrun meta --basic`, which sets `packages.mode = "off"` (`src/pubrun/report/meta_snapshot.py::_DEPTH_CAPTURE_OVERRIDES`), so zero packages are captured or hydrated. | `E-03` |
| `DOC-05` | Medium | Low | Complete Novice, Operator | `README.md` lacks Troubleshooting, `pubrun status`/`show` in Quick Start, `[tui]`/`[bench]` extras in Installation, and `CONTRIBUTING.md`/`CODE_OF_CONDUCT.md` links; minor wording drift on `minimal-research-workflow` and `--version`. | `E-01`, `E-02` |
| `DOC-09` (part 1) | Low | Low | Complete Novice, Software Engineer | `examples/06_subprocess_spy.py`, `07_file_capture.py`, and `12_external_file_provenance.py` use legacy `PUBRUN_AUTO_START="false"` and indirect `run_tracker` lookups. | `E-05` |

## Proposed changes (ordered, validatable)

1. `README.md` (`E-01`, `E-02`, Remediation Risk: Low): Tighten Installation and Quick Start, refine the `minimal-research-workflow` and `--version` blurbs, and add concise Troubleshooting and Contributing sections.
2. `examples/13_hpc_array_meta_ref.py` (`E-03`, Remediation Risk: Low): Switch to `pubrun meta --standard`, use `active.run_dir`, and verify hydrated `packages.records`.
3. `examples/10_hardware_probe.py` (`E-04`, Remediation Risk: Low): Align docstring/config with actual `hardware.py` behavior and use `active.run_dir`.
4. `examples/06_subprocess_spy.py`, `examples/07_file_capture.py`, `examples/12_external_file_provenance.py` (`E-05`, Remediation Risk: Low): Migrate to `import pubrun.noauto as pubrun` and `active.run_dir`.

## Deferred / out of scope (with reason)

- Remaining numbered examples (`01` through `05`, `08`, `14`): handled in child `1ms03j` to keep Scope-Paths within the right-sizing limit.

## Scope check

- Over-scope: none. Keep the new `README.md` Troubleshooting section concise (5 short bullet items pointing to existing deep-dive docs) to avoid README bloat (Complexity axis).
- Under-scope: none.

## Required tests / validation

- Run `python3 -m pytest tests/test_examples_smoke.py` and verify every modified example (`06`, `07`, `10`, `12`, `13`) passes.
- Verify all links added to `README.md` point to existing repository paths and valid heading anchors, and confirm zero Unicode em/en dashes in `README.md`.

## Spec / documentation sync

`README.md` and `examples/` are aligned with `docs/cli.md`, `docs/configuration.md`, `docs/api.md`, and `docs/hpc.md`; no behavior changes.

## Open questions

None.

## Validation and cross-check (verify before reporting done)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'. Runtime-demonstration reachability rule: for each `V-*` item demanding the software be observed acting (such as a run, a dispatch, or a transition), name the code path that produces the observation or the sibling `E-*` that creates it, else the demand is UNDER-SCOPE.

- [ ] V-01 validates E-01
  - Required evidence: Diff of `README.md` confirming updated Installation, Quick Start, `minimal-research-workflow`, and `--version` entries with GitHub `blob/main` URLs and zero Unicode em/en dashes.
  - Observed evidence:
  - Result: pending

- [ ] V-02 validates E-02
  - Required evidence: Diff of `README.md` confirming concise `## Troubleshooting` (5 pitfalls) and `## Contributing` (`CONTRIBUTING.md` and `CODE_OF_CONDUCT.md` links) sections with verified anchors and zero Unicode em/en dashes.
  - Observed evidence:
  - Result: pending

- [ ] V-03 validates E-03
  - Required evidence: Diff of `examples/13_hpc_array_meta_ref.py` confirming `pubrun meta --standard` and hydrated `packages.records` assertion, plus pasted passing run output of `python3 -m pytest tests/test_examples_smoke.py -k 13`.
  - Observed evidence:
  - Result: pending

- [ ] V-04 validates E-04
  - Required evidence: Diff of `examples/10_hardware_probe.py` confirming accurate hardware depth wording and `active.run_dir`, plus pasted passing run output of `python3 -m pytest tests/test_examples_smoke.py -k 10`.
  - Observed evidence:
  - Result: pending

- [ ] V-05 validates E-05
  - Required evidence: Diff of `examples/06_subprocess_spy.py`, `examples/07_file_capture.py`, and `examples/12_external_file_provenance.py` confirming zero `PUBRUN_AUTO_START` or `run_tracker` references, plus pasted passing output of `python3 -m pytest tests/test_examples_smoke.py`.
  - Observed evidence:
  - Result: pending

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

Human approval is required before executing this plan (optionally run `/plan-review` first). Follow the agent execution contract: run `aw ipd begin` before edits, commit only files modified for this plan through `aw commit 5om37y -- <paths>`, paste actual validation outputs into `Observed evidence:`, and complete the terminal lifecycle transition via `aw ipd finalize` once every `E-*` is `performed` and every `V-*` is `pass`.
