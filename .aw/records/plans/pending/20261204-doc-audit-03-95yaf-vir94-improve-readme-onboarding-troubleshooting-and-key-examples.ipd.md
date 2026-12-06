---
id: 95yaf-vir94
status: reviewed
---
<!-- aw-managed: metadata lives in .aw/records/meta/95yaf-vir94.jsonl; use `aw show 95yaf-vir94`; agents read .aw/AGENT_QUICKSTART.md -->
# IPD: Improve README onboarding, troubleshooting, and key examples

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md`, including requirement 12 (diagrams).

## Concern

The documentation audit surfaced four novice-onboarding and example-accuracy defects across `README.md` and key example scripts:

1. **README onboarding and troubleshooting gaps:** `README.md` has no Troubleshooting section, stops `README.md#Quick Start` before `pubrun status` and `pubrun show`, omits optional extras (`pubrun[tui]` requiring Python `>=3.8.1` and `pubrun[bench]` per `pyproject.toml`) from `README.md#Installation`, never links to `CONTRIBUTING.md` or `CODE_OF_CONDUCT.md`, loosely calls `examples/minimal-research-workflow/` "inspect" (which can be confused with `pubrun inspect`, whereas `examples/minimal-research-workflow/README.md` runs `pubrun status`, `pubrun methods`, `pubrun rerun`, and `pubrun diff`), and omits commit hash and Apache-2.0 attribution from the `--version` description (`src/pubrun/__main__.py::_LazyVersionAction.__call__`).
2. **Broken parent package hydration in Example 13:** `examples/13_hpc_array_meta_ref.py` claims to demonstrate High-Performance Computing (HPC) parent-snapshot sharing so child tasks skip redundant package capture, yet calls `pubrun meta --basic` (which sets `packages.mode = "off"` per `src/pubrun/report/meta_snapshot.py::_DEPTH_CAPTURE_OVERRIDES`, so zero packages are captured or hydrated).
3. **Misleading hardware depth in Example 10:** `examples/10_hardware_probe.py` passes `capture={"hardware": {"depth": "deep"}}` and claims "deep hardware depth" even though `src/pubrun/capture/hardware.py::get_hardware` treats `"basic"`, `"standard"`, and `"deep"` identically.
4. **Legacy import and `run_dir` patterns in Examples 06, 07, and 12:** `examples/06_subprocess_spy.py`, `examples/07_file_capture.py`, and `examples/12_external_file_provenance.py` still use the legacy `os.environ["PUBRUN_AUTO_START"] = "false"` pattern and indirect `getattr(getattr(active, "run_tracker", active), "run_dir", None)` lookups instead of canonical `import pubrun.noauto as pubrun` and public `active.run_dir`.

## Scope

Update six declared files: `README.md`, `examples/13_hpc_array_meta_ref.py`, `examples/10_hardware_probe.py`, `examples/06_subprocess_spy.py`, `examples/07_file_capture.py`, and `examples/12_external_file_provenance.py`. Remaining numbered examples (`01` through `05`, `08`, `14`) and whole-Set validation are handled in child `96jag-qus13`. Make no library runtime code changes under `src/pubrun/`.

```mermaid
erDiagram
    PYPROJECT_AND_CLI ||--o{ README_MD : governs
    DOCS_GUIDES ||--o{ README_MD : linked_from
    META_SNAPSHOT_AND_DIAG ||--o{ EXAMPLE_13 : governs
    HARDWARE_CAPTURE ||--o{ EXAMPLE_10 : governs
    NOAUTO_AND_TRACKED_RUN ||--o{ EXAMPLES_06_07_12 : governs
    SMOKE_TESTS ||--o{ EXAMPLE_13 : validates
    SMOKE_TESTS ||--o{ EXAMPLE_10 : validates
    SMOKE_TESTS ||--o{ EXAMPLES_06_07_12 : validates
```

## Goal

Ensure a new user can install, run, inspect, and troubleshoot `pubrun` from `README.md` alone, and fix misleading patterns in `examples/13_hpc_array_meta_ref.py`, `examples/10_hardware_probe.py`, `examples/06_subprocess_spy.py`, `examples/07_file_capture.py`, and `examples/12_external_file_provenance.py`.

## Detailed Implementation Checklist (TODO)

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: write for a modest executor that cannot hold much in its head. Each E-item is one step (one concern, about one file, executable in one focused pass) and its V-item names each unit it covers with its own check; a plan stays at about 5 E-items and 8 work Scope-Paths, else split it into more child plans (guidance, `IPD-Z603`). Accepted execution states: blocked, failed, pending, performed; terminal gate demands 'performed'.

### Task group 1: Improve README onboarding and fix key examples

- [ ] E-01 Update `README.md` onboarding sections (`README.md#Installation`, `README.md#Quick Start`, `README.md#Examples`, and `README.md#Diagnostic Flags`) to: (a) document Python `>=3.8` and optional extras (`pip install "pubrun[tui]"` requiring Python `>=3.8.1` and `pip install "pubrun[bench]"`, per `pyproject.toml`); (b) add immediate `pubrun status` and `pubrun show` follow-up commands to `README.md#Quick Start`; (c) clarify the `examples/minimal-research-workflow/` bullet in `README.md#Examples` to name the actual commands exercised in `examples/minimal-research-workflow/README.md` (`pubrun status`, `pubrun methods`, `pubrun diff`, and `pubrun rerun`) instead of ambiguous "inspect"; and (d) update the `--version` row in `README.md#Diagnostic Flags` to note commit hash (when available), original author attribution, and Apache-2.0 `NOTICE` reminder per `src/pubrun/__main__.py::_LazyVersionAction.__call__`.
  - Depends on: none
  - Expected outcome: A novice reading `README.md` can install optional extras, run and view a first run immediately from Quick Start, and read accurate workflow and `--version` descriptions.
  - Execution state: pending

- [ ] E-02 Add concise `## Troubleshooting` (covering five common pitfalls with GitHub `blob/main` links to existing deep-dive docs: default-off console capture, `PUBRUN_META_REF` `blocked_by_policy`, Network File System (NFS) / Lustre slowness with `pubrun self-check`, `pubrun clean` remote-lock skips, and ghost mode) and `## Contributing` (linking `https://github.com/fariello/pubrun/blob/main/CONTRIBUTING.md` and `https://github.com/fariello/pubrun/blob/main/CODE_OF_CONDUCT.md`) sections to `README.md`.
  - Depends on: E-01
  - Expected outcome: `README.md` includes concise troubleshooting and contributor pointers with valid GitHub `blob/main` links/anchors and zero Unicode em/en dashes.
  - Execution state: pending

- [ ] E-03 Fix `examples/13_hpc_array_meta_ref.py` so Step 2 runs `pubrun meta --standard --out <meta_path>` (instead of `--basic`, which suppresses `packages` in the parent snapshot per `src/pubrun/report/meta_snapshot.py::_DEPTH_CAPTURE_OVERRIDES`), update its module docstring accordingly, use public `active.run_dir` in the child snippet, and assert in Step 5 on `show_payload["manifest"]["packages"]` (returned by `src/pubrun/report/diagnostics.py::build_show_payload`) that `"packages"` is in `parent_metadata.inherited_sections`, `packages["is_hydrated"] is True`, `packages["capture_state"]["status"] != "suppressed"`, and `packages["records"]` is a non-empty list.
  - Depends on: none
  - Expected outcome: `examples/13_hpc_array_meta_ref.py` genuinely demonstrates parent-to-child package hydration and passes standalone and under `python3 -m pytest tests/test_examples_smoke.py -k 13`.
  - Execution state: pending

- [ ] E-04 Update `examples/10_hardware_probe.py` so its docstring and `tracked_run(...)` call accurately reflect `src/pubrun/capture/hardware.py::get_hardware` (documenting default hardware capture and optional `capture_gpu_clock_speed` rather than passing `capture={"hardware": {"depth": "deep"}}` or implying `depth = "deep"` differs from `"basic"`), and use public `active.run_dir` instead of `getattr(getattr(active, "run_tracker", active), "run_dir", None)`.
  - Depends on: none
  - Expected outcome: `examples/10_hardware_probe.py` teaches accurate hardware capture configuration, uses public `active.run_dir`, and passes standalone and under `python3 -m pytest tests/test_examples_smoke.py -k 10`.
  - Execution state: pending

- [ ] E-05 Update `examples/06_subprocess_spy.py`, `examples/07_file_capture.py`, and `examples/12_external_file_provenance.py` to replace the legacy `os.environ["PUBRUN_AUTO_START"] = "false"` + `import pubrun` pattern with canonical `import pubrun.noauto as pubrun`, and replace `getattr(getattr(active, "run_tracker", active), "run_dir", None)` with public `active.run_dir`.
  - Depends on: none
  - Expected outcome: All three examples use canonical `import pubrun.noauto as pubrun` and public `active.run_dir`, contain zero `PUBRUN_AUTO_START` or `run_tracker` references, and pass under `python3 -m pytest tests/test_examples_smoke.py`.
  - Execution state: pending

## Project conventions discovered (Step 0)

- `README.md` uses full `https://github.com/fariello/pubrun/blob/main/...` and `https://github.com/fariello/pubrun/tree/main/...` links so links work when rendered on the Python Package Index (PyPI; `pyproject.toml` sets `readme = "README.md"`). Preserve that link style in `README.md`.
- `examples/verify_all.py` and `tests/test_examples_smoke.py` execute all numbered `examples/[0-9]*.py` scripts and assert `[PASS]` in stdout plus a generated `runs/*/manifest.json`.
- User-facing prose must contain zero Unicode em dashes (`U+2014`) or en dashes (`U+2013`), per `AGENTS.md`.
- Cite code by symbol (`path::Symbol`, `path::Class.method`) and Markdown sections by exact heading (`path#Heading text`), never by bare line numbers (`IPD-C801`).
- Sibling child plans in Set `doc-audit` edit disjoint files (`93ton-fej55` edits `docs/architecture.md`, `docs/configuration.md`, `src/pubrun/resources/default.toml`, `docs/cli.md`, `docs/functional_spec.md`; `67wop-pik16` edits `docs/api.md`, `docs/manifest.md`, `docs/hpc.md`); `96jag-qus13` depends on `executed:95yaf-vir94`.

## Findings

| ID | Severity | Remediation Risk | Persona | Evidence | Proposed Action |
|---|---|---|---|---|---|
| `DOC-01` (ex 10) | High | Low | Software Engineer, Novice | `examples/10_hardware_probe.py` passes `capture={"hardware": {"depth": "deep"}}` as if `"deep"` differed from `"basic"` (contradicted by `src/pubrun/capture/hardware.py::get_hardware`). | `E-04` |
| `DOC-02` (ex 13) | High | Low | Operator, Novice | `examples/13_hpc_array_meta_ref.py` calls `pubrun meta --basic`, which sets `packages.mode = "off"` (`src/pubrun/report/meta_snapshot.py::_DEPTH_CAPTURE_OVERRIDES`), so zero packages are captured or hydrated. | `E-03` |
| `DOC-05` | Medium | Low | Complete Novice, Operator | `README.md` lacks Troubleshooting, `pubrun status`/`show` in Quick Start, `[tui]`/`[bench]` extras in Installation (`pyproject.toml`), and `CONTRIBUTING.md`/`CODE_OF_CONDUCT.md` links; minor wording drift on `minimal-research-workflow` (`examples/minimal-research-workflow/README.md`) and `--version` (`src/pubrun/__main__.py::_LazyVersionAction.__call__`). | `E-01`, `E-02` |
| `DOC-09` (part 1) | Low | Low | Complete Novice, Software Engineer | `examples/06_subprocess_spy.py`, `07_file_capture.py`, and `12_external_file_provenance.py` use legacy `PUBRUN_AUTO_START="false"` and indirect `run_tracker` lookups. | `E-05` |

## Proposed changes (ordered, validatable)

1. `README.md` (`E-01`, `E-02`, Remediation Risk: Low): Update Installation and Quick Start, refine the `minimal-research-workflow` and `--version` descriptions, and add concise `## Troubleshooting` and `## Contributing` sections using GitHub `blob/main` URLs.
2. `examples/13_hpc_array_meta_ref.py` (`E-03`, Remediation Risk: Low): Switch Step 2 to `pubrun meta --standard`, use `active.run_dir`, and verify hydrated `show_payload["manifest"]["packages"]` (`is_hydrated`, non-suppressed status, non-empty `records`).
3. `examples/10_hardware_probe.py` (`E-04`, Remediation Risk: Low): Align docstring/config with `src/pubrun/capture/hardware.py::get_hardware` and use `active.run_dir`.
4. `examples/06_subprocess_spy.py`, `examples/07_file_capture.py`, `examples/12_external_file_provenance.py` (`E-05`, Remediation Risk: Low): Migrate to `import pubrun.noauto as pubrun` and `active.run_dir`.

## Deferred / out of scope (with reason)

- Remaining numbered examples (`01` through `05`, `08`, `14`): handled in child `96jag-qus13` to keep `scope_paths` within the right-sizing limit (`96jag-qus13` depends on `executed:95yaf-vir94`; if `96jag-qus13` were ever already in `executed/`, replace `- Carrier: 96jag-qus13` with `- Carrier-Evidence: <executed path>` per `.aw/system/workflows/templates/plans-README.md`).
  - Carrier: 96jag-qus13

## Scope check

- Over-scope: none. Keep the new `README.md` Troubleshooting section concise (five short bullet items pointing to existing deep-dive docs) to avoid README bloat (Complexity axis).
- Under-scope: none. Every finding assigned to this child has an explicit E-item and falsifiable V-item.

## Required tests / validation

- Run `python3 -m pytest tests/test_examples_smoke.py` and verify every modified example (`06`, `07`, `10`, `12`, `13`) passes.
- Verify every `https://github.com/fariello/pubrun/(blob|tree)/main/...` link and heading anchor in `README.md` resolves to an existing repository path/heading and confirm zero Unicode `U+2013`/`U+2014` dashes in `README.md`:
  `python3 -c 'import pathlib, re; slug = lambda s: re.sub(r"[^a-z0-9 _-]", "", s.lower()).replace(" ", "-"); readme = pathlib.Path("README.md").read_text(encoding="utf-8"); broken = []; [broken.append(t) for t in re.findall(r"https://github\.com/fariello/pubrun/(?:blob|tree)/main/([^)\s]+)", readme) if (not pathlib.Path(t.partition("#")[0]).exists()) or (t.partition("#")[2] and pathlib.Path(t.partition("#")[0]).is_file() and t.partition("#")[2] not in {slug(m.group(1)) for m in re.finditer(r"^#+\s+(.+)$", pathlib.Path(t.partition("#")[0]).read_text(encoding="utf-8"), re.M)})]; dash_hits = [i for i, l in enumerate(readme.splitlines(), 1) if "\u2013" in l or "\u2014" in l]; print("readme_broken:", broken, "readme_dash_hits:", dash_hits); assert not broken and not dash_hits'`
- Confirm zero remaining `PUBRUN_AUTO_START` or `run_tracker` references across the five edited example scripts:
  `python3 -c 'import pathlib; files = ["examples/06_subprocess_spy.py", "examples/07_file_capture.py", "examples/10_hardware_probe.py", "examples/12_external_file_provenance.py", "examples/13_hpc_array_meta_ref.py"]; hits = [(f, i, l.strip()) for f in files for i, l in enumerate(pathlib.Path(f).read_text(encoding="utf-8").splitlines(), 1) if "PUBRUN_AUTO_START" in l or "run_tracker" in l]; print("legacy_hits:", hits); assert not hits'`

## Spec / documentation sync

`README.md` and `examples/` are aligned with `docs/cli.md`, `docs/configuration.md`, `docs/api.md`, `docs/hpc.md`, `pyproject.toml`, and `src/pubrun/`; no behavior changes.

## Open questions

None.

## Validation and cross-check (verify before reporting done)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'. Runtime-demonstration reachability rule: for each `V-*` item demanding the software be observed acting (such as a run, a dispatch, or a transition), name the code path that produces the observation or the sibling `E-*` that creates it, else the demand is UNDER-SCOPE.

- [ ] V-01 validates E-01
  - Required evidence: Diff of `README.md` confirming updated `## Installation` (Python `>=3.8`, `pubrun[tui]` `>=3.8.1`, `pubrun[bench]`), `## Quick Start` (`pubrun status`, `pubrun show`), `### Examples` (`minimal-research-workflow` command list), and `### Diagnostic Flags` (`--version` commit hash and Apache-2.0 attribution) with GitHub `blob/main` URLs and pasted output of the `README.md` link/dash check (`readme_broken: [] readme_dash_hits: []`).
  - Observed evidence:
  - Result: pending

- [ ] V-02 validates E-02
  - Required evidence: Diff of `README.md` confirming concise `## Troubleshooting` (five pitfalls) and `## Contributing` (`CONTRIBUTING.md` and `CODE_OF_CONDUCT.md` GitHub `blob/main` links), plus pasted output of the `README.md` link/dash check (`readme_broken: [] readme_dash_hits: []`).
  - Observed evidence:
  - Result: pending

- [ ] V-03 validates E-03
  - Required evidence: Diff of `examples/13_hpc_array_meta_ref.py` confirming `pubrun meta --standard`, `active.run_dir`, and Step 5 assertions on `show_payload["manifest"]["packages"]` (`is_hydrated`, `capture_state.status != "suppressed"`, non-empty `records`), plus pasted passing output of `python3 -m pytest tests/test_examples_smoke.py -k 13`.
  - Observed evidence:
  - Result: pending

- [ ] V-04 validates E-04
  - Required evidence: Diff of `examples/10_hardware_probe.py` confirming accurate hardware capture wording/configuration (no `depth = "deep"` claim) and `active.run_dir`, plus pasted passing output of `python3 -m pytest tests/test_examples_smoke.py -k 10`.
  - Observed evidence:
  - Result: pending

- [ ] V-05 validates E-05
  - Required evidence: Diff of `examples/06_subprocess_spy.py`, `examples/07_file_capture.py`, and `examples/12_external_file_provenance.py` confirming `import pubrun.noauto as pubrun` and `active.run_dir`, pasted output of the legacy-pattern check (`legacy_hits: []`), and pasted passing output of `python3 -m pytest tests/test_examples_smoke.py`.
  - Observed evidence:
  - Result: pending

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

Human approval is required before executing this plan (status must be `approved` via `aw ipd set approved 95yaf-vir94 --by-human`; no blocking open questions remain). Follow the agent execution contract:

- **Scope fence:** Declared `scope_paths` (`aw show 95yaf-vir94`) are `README.md`, `examples/13_hpc_array_meta_ref.py`, `examples/10_hardware_probe.py`, `examples/06_subprocess_spy.py`, `examples/07_file_capture.py`, and `examples/12_external_file_provenance.py`. Keep edits within those paths; if an out-of-scope edit is required or a declared path needs no edit, justify it via `--scope-reason` or `--scope-ack` at finalize rather than stopping over a scope question (stop only for a genuinely unsafe condition such as an unresolvable concurrent-edit conflict or absent prerequisite symbols).
- **Honesty rule:** You MUST execute every required validation command and paste the actual runner output into `Observed evidence:`; never claim unrun test passes or checks.
- **Commits and push:** Commit only files modified for this plan through `aw commit 95yaf-vir94 -- <paths>` (never `git add -A` or `git commit -a`). Never push without explicit human instruction.
- **Lifecycle transition:** When running under `aw oc run` or `aw agy run`, the runner owns `aw ipd begin` and `aw ipd finalize`. When executing directly without a runner, run `aw ipd begin` before edits and complete the terminal transition via `aw ipd finalize` once every `E-*` is `performed` and every `V-*` is `pass` (never hand-run `git mv` to `executed/`).
