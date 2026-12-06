---
id: 96jag-qus13
status: reviewed
---
<!-- aw-managed: metadata lives in .aw/records/meta/96jag-qus13.jsonl; use `aw show 96jag-qus13`; agents read .aw/AGENT_QUICKSTART.md -->
# IPD: Simplify run_dir access in remaining numbered examples

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md`, including requirement 12 (diagrams).

## Concern

Seven numbered example scripts (`examples/01_minimal_start_stop.py`, `examples/02_context_manager.py`, `examples/03_audit_decorator.py`, `examples/04_annotate_events.py`, `examples/05_execution_phases.py`, `examples/08_diff_engine.py`, and `examples/14_ml_train_eval.py`) still use defensive private attribute fallbacks (`getattr(tracker, "_run_dir", None)` or `getattr(getattr(active, "run_tracker", active), "run_dir", None)`) instead of the documented public `Run.run_dir` and `tracked_run.run_dir` properties (`src/pubrun/core.py::tracked_run.run_dir`, `docs/api.md#2. Explicit Tracking Control`, and `docs/api.md#5. Lifecycle Wrappers`). In addition, this final child owns whole-Set cross-documentation link checking, Unicode dash hygiene verification, and full example and Command-Line Interface (CLI) / configuration regression validation after siblings `93ton-fej55`, `67wop-pik16`, and `95yaf-vir94` execute.

## Scope

Simplify `run_dir` lookups in those seven declared example scripts to the public API and run whole-Set validation (markdown link/anchor audit, Set-wide Unicode dash hygiene check, `examples/verify_all.py`, and targeted `pytest` suites). Make no changes under `src/pubrun/` or `docs/`.

```mermaid
erDiagram
    CORE_RUN_DIR_API ||--o{ EXAMPLES_01_TO_04 : governs
    CORE_RUN_DIR_API ||--o{ EXAMPLES_05_08_14 : governs
    PREREQ_CHILDREN ||--o{ WHOLE_SET_VALIDATION : feeds
    EXAMPLES_01_TO_04 ||--o{ WHOLE_SET_VALIDATION : verified_by
    EXAMPLES_05_08_14 ||--o{ WHOLE_SET_VALIDATION : verified_by
```

## Goal

Ensure every numbered example script models the idiomatic public `run_dir` API for novices copying code from `examples/`, and validate the entire Set `doc-audit` across all documentation links, examples, and tests.

## Detailed Implementation Checklist (TODO)

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: write for a modest executor that cannot hold much in its head. Each E-item is one step (one concern, about one file, executable in one focused pass) and its V-item names each unit it covers with its own check; a plan stays at about 5 E-items and 8 work Scope-Paths, else split it into more child plans (guidance, `IPD-Z603`). Accepted execution states: blocked, failed, pending, performed; terminal gate demands 'performed'.

### Task group 1: Simplify example run_dir access and run whole-Set validation

- [ ] E-01 Update `examples/01_minimal_start_stop.py`, `examples/02_context_manager.py`, `examples/03_audit_decorator.py` (both lookup sites), and `examples/04_annotate_events.py` to replace private `_run_dir` and `run_tracker` fallbacks with direct public `tracker.run_dir` or `active_run.run_dir` access (`src/pubrun/core.py::tracked_run.run_dir`).
  - Depends on: none
  - Expected outcome: All four examples use clean public `run_dir` properties with zero `_run_dir` or `run_tracker` workarounds.
  - Execution state: pending

- [ ] E-02 Update `examples/05_execution_phases.py`, `examples/08_diff_engine.py` (both `tracker1` and `tracker2` sites), and `examples/14_ml_train_eval.py` to replace private `_run_dir` and `run_tracker` fallbacks with direct public `tracker.run_dir` (`tracker1.run_dir`/`tracker2.run_dir`) or `active.run_dir` access.
  - Depends on: none
  - Expected outcome: All three examples use clean public `run_dir` properties with zero `_run_dir` or `run_tracker` workarounds.
  - Execution state: pending

- [ ] E-03 Execute whole-Set verification across all changes from `93ton-fej55`, `67wop-pik16`, `95yaf-vir94`, and `96jag-qus13`: (a) run the deterministic markdown link and heading-anchor check across all tracked project `.md` files (excluding `.aw/`, `.agents/`, `.claude/`, and `.opencode/`); (b) verify zero Unicode em/en dashes (`U+2014`/`U+2013`) across all user-facing docs and `default.toml` edited by Set `doc-audit` (`README.md`, `docs/architecture.md`, `docs/configuration.md`, `docs/cli.md`, `docs/functional_spec.md`, `docs/api.md`, `docs/manifest.md`, `docs/hpc.md`, `src/pubrun/resources/default.toml`); (c) verify zero remaining `_run_dir`, `run_tracker`, or `PUBRUN_AUTO_START` references across all `examples/[0-9]*.py`; (d) run `python3 examples/verify_all.py`; and (e) run `python3 -m pytest tests/test_examples_smoke.py tests/test_example_minimal_research_workflow.py tests/test_config.py tests/test_show_config.py tests/test_cli.py`.
  - Depends on: E-01, E-02
  - Expected outcome: Zero broken markdown links or anchors, zero em/en dashes in Set-edited user-facing files, zero legacy example patterns across `examples/[0-9]*.py`, `[SUCCESS] All examples passed.` from `examples/verify_all.py`, and all five `pytest` modules passing.
  - Execution state: pending

## Project conventions discovered (Step 0)

- `src/pubrun/core.py::tracked_run` exposes pass-through properties (`run_dir`, `run_id`, `config`, `is_active`, `started_at_utc`) documented in `docs/api.md#5. Lifecycle Wrappers`.
- `Run.run_dir` is a public `Path` attribute; pass it directly to `os.path.join(run_dir, ...)` or convert with `str(run_dir)` / `Path(run_dir)` where needed.
- `examples/verify_all.py` executes every `examples/[0-9]*.py` and `examples/minimal-research-workflow/analysis.py` inside a `tempfile.TemporaryDirectory`, leaving the repository clean, and prints `[SUCCESS] All examples passed.` on exit 0.
- Cite code by symbol (`path::Symbol`, `path::Class.method`) and Markdown sections by exact heading (`path#Heading text`), never by bare line numbers (`IPD-C801`).

## Findings

| ID | Severity | Remediation Risk | Persona | Evidence | Proposed Action |
|---|---|---|---|---|---|
| `DOC-09` (part 2) | Low | Low | Complete Novice, Software Engineer | `examples/01_minimal_start_stop.py`, `02_context_manager.py`, `03_audit_decorator.py`, `04_annotate_events.py`, `05_execution_phases.py`, `08_diff_engine.py`, and `14_ml_train_eval.py` use `getattr(..., "_run_dir", None)` or `run_tracker` fallbacks instead of the documented public `run_dir` property (`src/pubrun/core.py::tracked_run.run_dir`). | `E-01`, `E-02`, `E-03` |

## Proposed changes (ordered, validatable)

1. `examples/01_minimal_start_stop.py`, `02_context_manager.py`, `03_audit_decorator.py`, `04_annotate_events.py` (`E-01`, Remediation Risk: Low): Replace `_run_dir` / `run_tracker` lookups with `tracker.run_dir` / `active_run.run_dir`.
2. `examples/05_execution_phases.py`, `08_diff_engine.py`, `14_ml_train_eval.py` (`E-02`, Remediation Risk: Low): Replace `_run_dir` / `run_tracker` lookups with `tracker.run_dir` / `active.run_dir`.
3. Whole-Set validation (`E-03`, Remediation Risk: Low): Verify all tracked project markdown links/anchors, Set-edited user-facing dash hygiene, zero legacy example patterns across `examples/[0-9]*.py`, `examples/verify_all.py`, and regression tests across the combined Set.

## Deferred / out of scope (with reason)

None within this child plan. Set-level out-of-scope items are tracked on orchestrator `59qut-giv82`: `DOC-10` (`pubrun meta --help`, carrier backlog `51fef-vuv84`) and `DOC-11` (maintainer email unification, resolved on 2026-12-06 and carried by backlog `64gab-kis86`).

## Scope check

- Over-scope: none.
- Under-scope: none.

## Required tests / validation

- Whole-project markdown link and heading-anchor check across all tracked project `.md` files (excluding `.aw/`, `.agents/`, `.claude/`, and `.opencode/`):
  `python3 -c 'import pathlib, re, subprocess; root = pathlib.Path("."); slug = lambda s: re.sub(r"[^a-z0-9 _-]", "", s.lower()).replace(" ", "-"); cache = {}; anchors = lambda p: cache.setdefault(p, {slug(m.group(1)) for m in re.finditer(r"^#+\s+(.+)$", p.read_text(encoding="utf-8"), re.M)}); mds = [p for p in subprocess.check_output(["git", "ls-files", "*.md"], text=True).splitlines() if not p.startswith((".aw/", ".agents/", ".claude/", ".opencode/"))]; broken = []; [broken.append((rel, t)) for rel in mds for t in re.findall(r"\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)", re.sub(r"```.*?```", "", (root / rel).read_text(encoding="utf-8"), flags=re.S)) if not t.startswith("mailto:") and (not t.startswith(("http://", "https://")) or re.match(r"https://github\.com/fariello/pubrun/(?:blob|tree)/main/", t)) for tp, frag in [((root / re.sub(r"^https://github\.com/fariello/pubrun/(?:blob|tree)/main/", "", t).partition("#")[0]).resolve(), t.partition("#")[2]) if t.startswith("https://") else ((root / rel).resolve(), t[1:]) if t.startswith("#") else ((root / rel).parent.joinpath(t.partition("#")[0]).resolve(), t.partition("#")[2])] if (not tp.exists()) or (frag and tp.is_file() and tp.suffix == ".md" and frag not in anchors(tp))]; print("checked_mds:", len(mds), "broken_links:", broken); assert not broken'`
- Set-wide Unicode em/en dash check across all Set-edited user-facing docs and `default.toml`:
  `python3 -c 'import pathlib; files = ["README.md", "docs/architecture.md", "docs/configuration.md", "docs/cli.md", "docs/functional_spec.md", "docs/api.md", "docs/manifest.md", "docs/hpc.md", "src/pubrun/resources/default.toml"]; hits = [(f, i) for f in files for i, l in enumerate(pathlib.Path(f).read_text(encoding="utf-8").splitlines(), 1) if "\u2013" in l or "\u2014" in l]; print("dash_hits:", hits); assert not hits'`
- Whole-examples legacy-pattern check across all numbered examples (`examples/[0-9]*.py`):
  `python3 -c 'import pathlib; files = sorted(pathlib.Path("examples").glob("[0-9]*.py")); hits = [(str(p), i, l.strip()) for p in files for i, l in enumerate(p.read_text(encoding="utf-8").splitlines(), 1) if any(k in l for k in ("_run_dir", "run_tracker", "PUBRUN_AUTO_START"))]; print("checked_examples:", len(files), "legacy_hits:", hits); assert not hits'`
- `python3 examples/verify_all.py`
- `python3 -m pytest tests/test_examples_smoke.py tests/test_example_minimal_research_workflow.py tests/test_config.py tests/test_show_config.py tests/test_cli.py`

## Spec / documentation sync

N/A: this child aligns example code with the already-documented public `run_dir` API and validates the documentation updated by prerequisite siblings `93ton-fej55`, `67wop-pik16`, and `95yaf-vir94`.

## Open questions

None.

## Validation and cross-check (verify before reporting done)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'. Runtime-demonstration reachability rule: for each `V-*` item demanding the software be observed acting (such as a run, a dispatch, or a transition), name the code path that produces the observation or the sibling `E-*` that creates it, else the demand is UNDER-SCOPE.

- [ ] V-01 validates E-01
  - Required evidence: Diff of `examples/01_minimal_start_stop.py`, `examples/02_context_manager.py`, `examples/03_audit_decorator.py`, and `examples/04_annotate_events.py` confirming direct public `run_dir` usage and zero `_run_dir` or `run_tracker` references remain.
  - Observed evidence:
  - Result: pending

- [ ] V-02 validates E-02
  - Required evidence: Diff of `examples/05_execution_phases.py`, `examples/08_diff_engine.py`, and `examples/14_ml_train_eval.py` confirming direct public `run_dir` usage and zero `_run_dir` or `run_tracker` references remain.
  - Observed evidence:
  - Result: pending

- [ ] V-03 validates E-03
  - Required evidence: Pasted command outputs confirming (a) `broken_links: []` from the whole-project markdown link/anchor check, (b) `dash_hits: []` from the Set-wide Unicode dash check, (c) `legacy_hits: []` across all `examples/[0-9]*.py`, (d) `[SUCCESS] All examples passed.` from `python3 examples/verify_all.py`, and (e) passing `pytest` summary for `tests/test_examples_smoke.py`, `tests/test_example_minimal_research_workflow.py`, `tests/test_config.py`, `tests/test_show_config.py`, and `tests/test_cli.py`.
  - Observed evidence:
  - Result: pending

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

Human approval is required before executing this plan (status must be `approved` via `aw ipd set approved 96jag-qus13 --by-human`; no blocking open questions remain; prerequisite siblings `93ton-fej55`, `67wop-pik16`, and `95yaf-vir94` must reach `executed` first per `item_dependencies`). Follow the agent execution contract:

- **Scope fence:** Declared `scope_paths` (`aw show 96jag-qus13`) are `examples/01_minimal_start_stop.py`, `examples/02_context_manager.py`, `examples/03_audit_decorator.py`, `examples/04_annotate_events.py`, `examples/05_execution_phases.py`, `examples/08_diff_engine.py`, and `examples/14_ml_train_eval.py`. Keep edits within those paths; if an out-of-scope edit is required or a declared path needs no edit, justify it via `--scope-reason` or `--scope-ack` at finalize rather than stopping over a scope question (stop only for a genuinely unsafe condition such as an unresolvable concurrent-edit conflict or absent prerequisite symbols).
- **Honesty rule:** You MUST execute every required validation command and paste the actual runner output into `Observed evidence:`; never claim unrun test passes or checks.
- **Commits and push:** Commit only files modified for this plan through `aw commit 96jag-qus13 -- <paths>` (never `git add -A` or `git commit -a`). Never push without explicit human instruction.
- **Lifecycle transition:** When running under `aw oc run` or `aw agy run`, the runner owns `aw ipd begin` and `aw ipd finalize`. When executing directly without a runner, run `aw ipd begin` before edits and complete the terminal transition via `aw ipd finalize` once every `E-*` is `performed` and every `V-*` is `pass` (never hand-run `git mv` to `executed/`).
