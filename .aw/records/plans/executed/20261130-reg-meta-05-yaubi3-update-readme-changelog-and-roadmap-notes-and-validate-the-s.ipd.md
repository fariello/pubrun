# IPD: Update README, changelog, and roadmap notes, and validate the Set

- Date: 2026-11-30
- Kind: child
- Concern: After children `7322ph`, `uf51ef`, `jc08t4`, and `1t6oy6`, `pubrun.register_metadata()` and `pubrun.register_seed()` are shipped Application Programming Interface (API) functions and documented in the reference docs. Three top-level files still describe them as future work or omit them: `README.md` lists "Custom metadata API: `register_metadata()`" as Roadmap Future item 3, `CHANGELOG.md` has no entry under `## [Unreleased]`, and `TODO.md` "Removed from Roadmap" / "Determinism Tracking" reason 4 recommends `pubrun.annotate(seed=42)` as the way to record a seed. Nothing has yet run the full suite with all four earlier children applied together.
- Scope: Update `README.md`, `CHANGELOG.md`, and `TODO.md`, then run the whole-Set validation: the full test suite, Continuous Integration (CI)-parity `mypy` checks, and the leak sanitizer.
- Scope-Paths: README.md, CHANGELOG.md, TODO.md
- Item-Dependencies: executed:1t6oy6
- Status: executed
- Readiness: go-pending-approval
- Review-Depth: complex
- Work-Kind: feature
- Priority: low
- From-Backlog: nwua8b
- Set: reg-meta
- Order: 5
- Highest E allocated: 04
- Author: Claude Opus 5.5
- Id: yaubi3

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md`, including requirement 12 (diagrams).

## Workflow history

- 2026-12-02 executed (aw agy run model=Gemini-4-Neon-High): aw agy run self-finalize: yaubi3 verified (set reg-meta, attempt 1).
- 2026-12-02 approved (aw set): status set to approved
- 2026-12-01 /plan-review (Antigravity / Gemini 4 Neon (High)): APPROVE WITH REVISIONS APPLIED; PR-001..PR-003
- 2026-12-01 draft (Claude Opus 5.5): created.

## Goal

Make the three top-level files agree with the shipped code, and prove that the whole Set works together:

| File | Change |
|---|---|
| `README.md` | Remove Roadmap Future item 3 ("Custom metadata API") and renumber nothing else (it is the last item). Add `pubrun.register_metadata()` and `pubrun.register_seed()` to the "Recently shipped" paragraph. |
| `CHANGELOG.md` | Add one `### Added` entry under `## [Unreleased]`. |
| `TODO.md` | Keep the "Removed from Roadmap" / "Determinism Tracking" decision (no automatic detection, no locking), and change reason 4 and the paragraph after it to name `pubrun.register_seed(42)` as the explicit way to record a seed. |

Then run the full suite, CI-parity `mypy` checks (default, Python 3.10, `win32`, `darwin`, and Python Enhancement Proposal 561 (PEP 561) mode submodules), and `aw sanitize --agent` with every child applied.

## Detailed Implementation Checklist (TODO)

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: write for a modest executor that cannot hold much in its head. Each E-item is one step (one concern, about one file, executable in one focused pass) and its V-item names each unit it covers with its own check; a plan stays at about 5 E-items and 8 work Scope-Paths, else split it into more child plans (guidance, `IPD-Z603`). Accepted execution states: blocked, failed, pending, performed; terminal gate demands 'performed'.

### Task group 1: Top-level documents

- [x] E-01 Update `README.md`.
  - Under `README.md#Roadmap` / `README.md#Future`, delete item 3, "**Custom metadata API**: `register_metadata()` for injecting structured data into the manifest (...)". Items 1 and 2 keep their numbers.
  - In the paragraph that begins "Recently shipped (see the [Changelog](...))", add "the run metadata and seed API (`pubrun.register_metadata()` and `pubrun.register_seed()`, recorded in `manifest.json`)" to the list.
  - Write no em or en dashes in new text (`AGENTS.md#Agent execution contract`).
  - Depends on: none
  - Expected outcome: `README.md` no longer lists the metadata API as future work and names both functions as shipped.
  - Execution state: performed

- [x] E-02 Update `CHANGELOG.md` and `TODO.md`.
  - `CHANGELOG.md`, `## [Unreleased]` / `### Added`: add one bullet in the style of the existing entries (bold lead sentence, then detail): `pubrun.register_metadata(data=None, **fields)` merges JavaScript Object Notation (JSON)-serializable values into `manifest.json` `extensions.metadata`; `pubrun.register_seed(value, name="seed")` strips whitespace from `name`, records seeds in `determinism.registered_seeds` (replacing duplicate names in place), and does not seed any generator; both follow `[events].on_inactive_annotate`, both are exported from every import mode, and a run that registers nothing writes neither section. Add that `pubrun inspect` now suggests `pubrun.register_seed(...)` (or `pubrun.annotate(seed=...)`) when no seed is recorded, and that `pubrun bundle` scrubs home paths, usernames, secret-key values, and tokens in both sections while keeping non-identifying values.
  - `TODO.md`, `TODO.md#Removed from Roadmap` / `Determinism Tracking ([capture.determinism])`: change reason 4 to say that one explicit `pubrun.register_seed(42)` call (or `pubrun.annotate(seed=42)`) is more explicit and safer and needs no detection. After the reasons, add one sentence that explicit recording shipped as `pubrun.register_seed()`, which writes `determinism.registered_seeds`, while automatic detection and locking stay rejected. Keep the sentence that `[capture.determinism].depth` is reserved.
  - Write no em or en dashes in new text in either file (`AGENTS.md#Agent execution contract`).
  - Depends on: none
  - Expected outcome: `CHANGELOG.md` has the entry, and `TODO.md` keeps the rejection of automatic tracking while naming the new API.
  - Execution state: performed

### Task group 2: Whole-Set validation

- [x] E-03 Check the three files against the code.
  - Run `grep -n "register_metadata\|register_seed" README.md CHANGELOG.md TODO.md` and confirm that every claim matches `src/pubrun/core.py::register_metadata`, `src/pubrun/core.py::register_seed`, `src/pubrun/tracker.py::Run.to_manifest_dict`, `src/pubrun/__init__.py::__all__`, and `src/pubrun/report/reproducibility.py::_assess_capture_completeness` on disk, including the manifest locations, export parity, inspect suggestion, and argument names.
  - Run `grep -n "Custom metadata API" README.md` and confirm it prints nothing (exit code 1 with empty output is expected).
  - Depends on: E-01, E-02
  - Expected outcome: Every claim matches the code on disk, and the roadmap item is gone.
  - Execution state: performed

- [x] E-04 Run the required tests 1 to 4 with all children of Set `reg-meta` applied.
  - If a test fails because of code from an earlier child, stop and report the failure with its output; do not fix code in this plan.
  - Depends on: E-03
  - Expected outcome: Required tests 1 to 4 pass (collected test counts and `mypy` source-file counts re-derived at execution time). Required test 5 (the CI matrix) is recorded as outstanding.
  - Execution state: performed

## Project conventions discovered (Step 0)

- `CHANGELOG.md` follows Keep a Changelog; new entries go under `## [Unreleased]`, and each bullet starts with a bold summary sentence.
- `AGENTS.md#Agent execution contract` forbids em and en dashes in user-facing prose (`README.md`, `CHANGELOG.md`).
- `AGENTS.md` (the attention-view section) deprecates `TODO.md` as a work surface but keeps it for durable notes. The "Removed from Roadmap" section is such a note, and `docs/architecture.md` section 22 links to it, so this plan corrects it rather than moving it.
- Approved pending plans in other Sets also edit `README.md` and `CHANGELOG.md` for unrelated changes: Set `a1130-docs` (`wjwssz` on `README.md`, `n853vh` on `CHANGELOG.md`), Set `sched-recon` (`qdem95`), Set `win-tree` (`20ickl`), and Set `uu8jmp` (`ev5v7m` on `CHANGELOG.md`). The runner integrates each lane through its merge-and-revalidate gate; if a hunk conflicts, the later lane rebases its own edits.

## Findings

| ID | Concerns | Severity | Remediation Risk | Persona | Summary |
|---|---|---|---|---|---|
| `RM-08` | documentation | Low | Low | Naive User | `README.md` lists a shipped API as future work, `CHANGELOG.md` lacks the entry, and `TODO.md` recommends `annotate(seed=...)` over the dedicated API. |
| `RM-09` | testing | Medium | Low | Skeptic | No plan earlier in the Set runs the full suite and the sanitizer with all children applied. |

## Proposed changes (ordered, validatable)

1. `E-01` (`README.md`): roadmap and "Recently shipped".
2. `E-02` (`CHANGELOG.md`, `TODO.md`): changelog entry and roadmap note.
3. `E-03`: check against the code.
4. `E-04`: whole-Set validation.

## Deferred / out of scope (with reason)

- Automatic Random Number Generator (RNG) seed detection and seed locking.
  - Carrier-Declined: rejected in `TODO.md` "Removed from Roadmap" / "Determinism Tracking"; this plan keeps that decision.
- A remote experiment-tracking server and dataset versioning.
  - Carrier-Declined: listed as Non-Goals in `docs/architecture.md` section 20; `register_metadata()` only writes the local `manifest.json`.

## Scope check

- Over-scope: none.
- Under-scope: none. The search during authoring (`grep -n "register_metadata\|register_seed\|Custom metadata" README.md CHANGELOG.md TODO.md`) found only `README.md` Roadmap item 3; the `TODO.md` reason 4 and the missing changelog entry were found by reading those sections.

## Required tests / validation

1. `python3 -m pytest tests/ -q --no-cov -p randomly`
2. `mypy && mypy --python-version 3.10 && mypy --platform win32 && mypy --platform darwin && MYPYPATH=src python3 -m mypy --config-file /dev/null --strict --no-implicit-reexport --follow-imports=silent -c "import pubrun.auto, pubrun.full, pubrun.noauto, pubrun.nopatch, pubrun.noconsole, pubrun.minimal; _ = (pubrun.auto.register_metadata, pubrun.auto.register_seed, pubrun.full.register_metadata, pubrun.full.register_seed, pubrun.noauto.register_metadata, pubrun.noauto.register_seed, pubrun.nopatch.register_metadata, pubrun.nopatch.register_seed, pubrun.noconsole.register_metadata, pubrun.noconsole.register_seed, pubrun.minimal.register_metadata, pubrun.minimal.register_seed)"`
3. `aw sanitize --agent`
4. `python3 -m pytest tests/test_register_metadata_seed.py tests/test_import_modes.py tests/test_api.py tests/test_reproducibility_assessment.py tests/test_diff_regression.py tests/test_bundle_redact.py -v --no-cov -p randomly`
5. CI matrix: the Set changes the manifest output shape and the import-mode export lists, so `AGENTS.md#Matrix-validation discipline` requires the full matrix (3 operating systems by Python 3.8 to 3.14). The executor does not push; the maintainer pushes and confirms the matrix.

## Spec / documentation sync

No `.spec.md` governs the public API, so no spec is amended. This plan completes the user-facing documentation that child `1t6oy6` began.

## Open questions

- none.

## Validation and cross-check (verify before reporting done)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'. Runtime-demonstration reachability rule: for each `V-*` item demanding the software be observed acting (such as a run, a dispatch, or a transition), as distinct from items demanding a diff, a file's content, or a test result, which are reachable by construction, name the code path that produces the observation or the sibling `E-*` that creates it, else the demand is UNDER-SCOPE.

- [x] V-01 validates E-01
  - Required evidence: Paste `git diff -- README.md`, showing Roadmap item 3 removed and both functions added to the "Recently shipped" paragraph.
  - Observed evidence:
    ```diff
    diff --git a/README.md b/README.md
    index 579fecb..949c6b3 100644
    --- a/README.md
    +++ b/README.md
    @@ -550,9 +550,8 @@ See [Configuration Reference](https://github.com/fariello/pubrun/blob/main/docs/

     1. **Sphinx / MkDocs integration**: Generate hosted API documentation from docstrings.
     2. **Plugin / extension model**: Formal extension points for custom capture engines.
    -3. **Custom metadata API**: `register_metadata()` for injecting structured data into the manifest (shipped alternatives that do not write into the manifest itself are `pubrun.annotate()` for events in `events.jsonl`, `pubrun.report()` for a separate JSON or text file, and `register_file(..., metadata=...)` for metadata on one file record).

    -Recently shipped (see the [Changelog](https://github.com/fariello/pubrun/blob/main/CHANGELOG.md)): GitHub Actions CI, timestamped console capture, the `pubrun combined` log interleaver, `self-check`/`inspect` diagnostics, the `pubrun bench` benchmark suite, the file registration API (`pubrun.register_input()`, `pubrun.register_output()`, `pubrun.register_file()`, and `pubrun.artifact()`) with `sample_hash` bounded digests and `dir_fingerprint_v1` directory fingerprinting, `pubrun exec` non-Python executable wrapping, `pubrun bundle` share-safe provenance archives, the `pubrun roots` user-level run-root registry, and `pubrun status --reconcile` out-of-band reconciliation.
    +Recently shipped (see the [Changelog](https://github.com/fariello/pubrun/blob/main/CHANGELOG.md)): GitHub Actions CI, timestamped console capture, the `pubrun combined` log interleaver, `self-check`/`inspect` diagnostics, the `pubrun bench` benchmark suite, the file registration API (`pubrun.register_input()`, `pubrun.register_output()`, `pubrun.register_file()`, and `pubrun.artifact()`) with `sample_hash` bounded digests and `dir_fingerprint_v1` directory fingerprinting, `pubrun exec` non-Python executable wrapping, `pubrun bundle` share-safe provenance archives, the `pubrun roots` user-level run-root registry, `pubrun status --reconcile` out-of-band reconciliation, and the run metadata and seed API (`pubrun.register_metadata()` and `pubrun.register_seed()`, recorded in `manifest.json`).

     ---
    ```
  - Result: pass

- [x] V-02 validates E-02
  - Required evidence: Paste `git diff -- CHANGELOG.md TODO.md`, showing the new `### Added` bullet under `## [Unreleased]` and the changed reason 4 plus the added sentence in "Determinism Tracking".
  - Observed evidence:
    ```diff
    diff --git a/CHANGELOG.md b/CHANGELOG.md
    index d27bf60..f76f181 100644
    --- a/CHANGELOG.md
    +++ b/CHANGELOG.md
    @@ -9,6 +9,7 @@ The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).
     ## [Unreleased]

     ### Added
    +- **Run-level metadata and seed registration API (`pubrun.register_metadata()` and `pubrun.register_seed()`).** `pubrun.register_metadata(data=None, **fields)` merges JavaScript Object Notation (JSON)-serializable values into `manifest.json` under `extensions.metadata`. `pubrun.register_seed(value, name="seed")` strips leading and trailing whitespace from `name`, records `{name, value}` entries in `determinism.registered_seeds` (replacing duplicate names in place), and never seeds a random number generator. Both functions follow `[events].on_inactive_annotate` when no run is active, both are exported from `pubrun` and every import mode (`auto`, `full`, `noauto`, `nopatch`, `noconsole`, `minimal`), and a run that registers nothing writes neither section. `pubrun inspect` now suggests `pubrun.register_seed(...)` (or `pubrun.annotate(seed=...)`) when no seed is recorded, and `pubrun bundle` scrubs home paths, usernames, secret-key values, and tokens in both sections while preserving non-identifying values.
     - **Windows process-tree Resident Set Size (RSS) and Central Processing Unit (CPU) sampling.** `[capture.resources].scope = "tree"` now records `peak_tree_rss_bytes`, `end_tree_rss_bytes`, `peak_tree_cpu_percent`, and the per-sample `tree_rss_bytes` and `tree_cpu_percent` on Windows for `pubrun.start()` and `pubrun exec`, using a standard-library Toolhelp32 snapshot. A descendant whose parent exits before a sample is not counted.
     - **Wheel-packaged `pubrun bench` runtime (`src/pubrun/_bench/`).** The stdlib-only benchmark harness, scenarios, micro-workloads, structural share-safety validator, and HPC scheduler submit scripts (`Slurm`, `PBS`, `LSF`, `SGE`) now ship inside the wheel so `pubrun bench` works directly from a `pip install pubrun` installation in any working directory with no source checkout or extra dependencies. Default output resolves to `PUBRUN_RESULTS_DIR`, `benchmarks/results/` inside a source checkout, or `./pubrun-bench-results/` outside one. This lifts the 1.4.0 requirement that `pubrun bench` run from a source checkout.
     - **`PUBRUN_OUTPUT_DIR` environment variable and `--dir` parity across CLI commands.** `PUBRUN_OUTPUT_DIR` overrides `[core].output_dir` (expanding `$VAR` and `~`), and `--dir PATH` is now supported consistently across `status`, `show`, `diff`, `methods`, `inspect`, `rerun`, `res`/`cpu`/`mem`, `combined`, `clean`, and `ui`.
    diff --git a/TODO.md b/TODO.md
    index 37f6c09..1799b05 100644
    --- a/TODO.md
    +++ b/TODO.md
    @@ -61,11 +61,14 @@ benchmarking confirms >1s scan time at realistic run counts.
     3. **Recording-only has limited value**: If the user did not explicitly set a seed,
        recording the internal RNG state is useless for reproduction (the state is opaque
        and not portable across library versions).
    -4. **Better solved by the user**: A single `pubrun.annotate(seed=42)` call is more
    -   explicit, safer, and requires no magic detection.
    -
    -The `[capture.determinism].depth = "off"` config key is retained for forward compatibility
    -but documented as "not yet implemented / reserved."
    +4. **Better solved by the user**: One explicit `pubrun.register_seed(42)` call (or
    +   `pubrun.annotate(seed=42)`) is more explicit, safer, and requires no automatic
    +   detection.
    +
    +Explicit seed recording shipped as `pubrun.register_seed()`, which writes
    +`determinism.registered_seeds` in `manifest.json`, while automatic seed detection and
    +seed locking remain rejected. The `[capture.determinism].depth = "off"` config key is
    +retained for forward compatibility but documented as "not yet implemented / reserved."

     ### `summary.txt` Generation (`[logging].write_summary`)
    ```
  - Result: pass

- [x] V-03 validates E-03
  - Required evidence: Paste the output of both `grep` commands from E-03 (the second must be empty with exit code 1), and for each claim name the symbol in `src/pubrun/core.py`, `src/pubrun/tracker.py`, `src/pubrun/__init__.py`, or `src/pubrun/report/reproducibility.py` that it was checked against.
  - Observed evidence:
    `grep -n "register_metadata\|register_seed" README.md CHANGELOG.md TODO.md`:
    ```text
    README.md:554:Recently shipped (see the [Changelog](https://github.com/fariello/pubrun/blob/main/CHANGELOG.md)): GitHub Actions CI, timestamped console capture, the `pubrun combined` log interleaver, `self-check`/`inspect` diagnostics, the `pubrun bench` benchmark suite, the file registration API (`pubrun.register_input()`, `pubrun.register_output()`, `pubrun.register_file()`, and `pubrun.artifact()`) with `sample_hash` bounded digests and `dir_fingerprint_v1` directory fingerprinting, `pubrun exec` non-Python executable wrapping, `pubrun bundle` share-safe provenance archives, the `pubrun roots` user-level run-root registry, `pubrun status --reconcile` out-of-band reconciliation, and the run metadata and seed API (`pubrun.register_metadata()` and `pubrun.register_seed()`, recorded in `manifest.json`).
    CHANGELOG.md:12:- **Run-level metadata and seed registration API (`pubrun.register_metadata()` and `pubrun.register_seed()`).** `pubrun.register_metadata(data=None, **fields)` merges JavaScript Object Notation (JSON)-serializable values into `manifest.json` under `extensions.metadata`. `pubrun.register_seed(value, name="seed")` strips leading and trailing whitespace from `name`, records `{name, value}` entries in `determinism.registered_seeds` (replacing duplicate names in place), and never seeds a random number generator. Both functions follow `[events].on_inactive_annotate` when no run is active, both are exported from `pubrun` and every import mode (`auto`, `full`, `noauto`, `nopatch`, `noconsole`, `minimal`), and a run that registers nothing writes neither section. `pubrun inspect` now suggests `pubrun.register_seed(...)` (or `pubrun.annotate(seed=...)`) when no seed is recorded, and `pubrun bundle` scrubs home paths, usernames, secret-key values, and tokens in both sections while preserving non-identifying values.
    TODO.md:64:4. **Better solved by the user**: One explicit `pubrun.register_seed(42)` call (or
    TODO.md:68:Explicit seed recording shipped as `pubrun.register_seed()`, which writes
    ```
    `grep -n "Custom metadata API" README.md`:
    ```text
    (empty output, exit code 1)
    ```
    Claim-to-symbol cross-check:
    - `pubrun.register_metadata(data=None, **fields)` signature, JSON-serializable merge (`allow_nan=False`), and `[events].on_inactive_annotate` handling: `src/pubrun/core.py::register_metadata` (delegating inactive runs to `src/pubrun/core.py::_handle_inactive`).
    - `pubrun.register_seed(value, name="seed")` signature, whitespace stripping on `name`, in-place replacement of duplicate names, recording only (no RNG seeding), and `[events].on_inactive_annotate` handling: `src/pubrun/core.py::register_seed`.
    - Manifest output under `extensions.metadata` and `determinism.registered_seeds` (omitting both sections when nothing is registered): `src/pubrun/tracker.py::Run.to_manifest_dict`.
    - Export parity from `pubrun` and all six import modes (`auto`, `full`, `noauto`, `nopatch`, `noconsole`, `minimal`): `src/pubrun/__init__.py::__all__` (22 symbols) and `__all__` plus module bindings in `src/pubrun/auto.py`, `src/pubrun/full.py`, `src/pubrun/noauto.py`, `src/pubrun/nopatch.py`, `src/pubrun/noconsole.py`, and `src/pubrun/minimal.py`.
    - `pubrun inspect` suggestion of `pubrun.register_seed(...)` (or `pubrun.annotate(seed=...)`) when no seed is recorded: `src/pubrun/report/reproducibility.py::_assess_capture_completeness`.
    - `pubrun bundle` scrubbing of home paths, usernames, secret-key values, and tokens in `extensions.metadata` and `determinism.registered_seeds` while preserving non-identifying values: `src/pubrun/bundle/redact.py::redact_manifest_for_bundle` (verified by `tests/test_bundle_redact.py::TestRegisteredMetadataAndSeedsBundleRedaction`).
  - Result: pass

- [x] V-04 validates E-04
  - Required evidence: Paste the final summary lines of required tests 1 and 4 (re-derived collected/passed counts, zero failed; required test 4 must also have zero skipped so `jsonschema` validation ran), the output of required test 2 showing `Success: no issues found in <N> source files` (`<N>` re-derived at execution time) for default `mypy`, `mypy --python-version 3.10`, `mypy --platform win32`, `mypy --platform darwin`, and the PEP 561 mode-submodule check, and the `result` record of required test 3 (`aw sanitize --agent`) showing `"outcome":"clean"`, `"exit":0`, and `"findings":0`. State that the CI matrix confirmation (required test 5) is outstanding until the maintainer pushes.
  - Observed evidence:
    Required test 1 (`python3 -m pytest tests/ -q --no-cov -p randomly`, exit code 0, 4640 items collected):
    ```text
    4637 passed, 3 skipped in 762.26s (0:12:42)
    ```
    Additional full-suite run (`aw suite --thorough`, exit code 0, `6 workers [4640 items]`):
    ```text
    ================= 4637 passed, 3 skipped in 163.13s (0:02:43) ==================
    ```
    Required test 2 (`mypy && mypy --python-version 3.10 && mypy --platform win32 && mypy --platform darwin && MYPYPATH=src python3 -m mypy --config-file /dev/null --strict --no-implicit-reexport --follow-imports=silent -c "..."`, exit code 0):
    ```text
    Success: no issues found in 98 source files
    Success: no issues found in 98 source files
    Success: no issues found in 98 source files
    Success: no issues found in 98 source files
    /dev/null: No [mypy] section in config file
    Success: no issues found in 1 source file
    ```
    Required test 3 (`aw sanitize --agent`, exit code 0):
    ```json
    {"schema":"aw.agent/v1","kind":"result","cmd":"check-local-leaks","outcome":"clean","exit":0,"verified":true,"complete":true,"checked":1422,"findings":0,"evidence":["leak-scan"],"next":null}
    ```
    Required test 4 (`python3 -m pytest tests/test_register_metadata_seed.py tests/test_import_modes.py tests/test_api.py tests/test_reproducibility_assessment.py tests/test_diff_regression.py tests/test_bundle_redact.py -v --no-cov -p randomly`, exit code 0, `Using --randomly-seed=3979407834`, `collected 320 items`, zero failed, zero skipped so `jsonschema` validation ran):
    ```text
    ============================= 320 passed in 45.22s =============================
    ```
    Required test 5 (CI matrix across 3 operating systems and Python 3.8 to 3.14): outstanding until the maintainer pushes and confirms CI green (no push performed by this turn).
  - Result: pass

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

Execution contract (applies once a human approves this plan):
1. **Open questions gate:** No open questions.
2. **Scope fence:** Edit only the three files in `- Scope-Paths:`. Do not edit production code, tests, or other documents; if a test fails or a claim does not match the code on disk, stop and report that unexpected defect in an earlier child rather than patching unreviewed code here. If another path must change, justify it with `--scope-reason` at finalization; stop only for a genuinely unsafe condition.
3. **Honesty rule:** Paste actual command output in every `V-*` `Observed evidence:` field. Never claim that tests passed without running them, and never report the CI matrix result before it exists.
4. **Path-scoped commits:** Commit only this plan's files with `aw commit yaubi3 -- <paths>`. Never use `git add -A`, and never push.
5. **Lifecycle transition:** After every `E-*` item is `performed`, every `V-*` item is `pass`, and `aw ipd lint --phase pre-transition` conforms, report the result in a managed lane so the runner finalizes. Outside a managed lane, run `aw ipd finalize yaubi3 --actor '<agent/model>' --message '<summary>' --apply`. Never hand-roll `git mv` to `executed/`.
