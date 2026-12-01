# IPD: Fix API reference auto-mode examples and incomplete signatures

- Date: 2026-11-30
- Kind: child
- Concern: `docs/api.md` tells users to pass `console=` to `pubrun.start()` or `audit_run()` and shows `start()`/`stop()` examples under a plain `import pubrun`; under the default auto import mode the run has already started, so `console=` has no effect and a single `stop()` does not finalize the run. The reference also omits the exception `diff()` raises, the shape of `diff()` entries, three `assess_run()` keyword arguments, and five `HydrationReport.to_dict()` keys; the `core.start` docstring omits the `label` shortcut.
- Scope: `docs/api.md` and the `start` docstring in `src/pubrun/core.py`.
- Scope-Paths: docs/api.md, src/pubrun/core.py
- Item-Dependencies: none
- Status: executed
- Readiness: go-pending-approval
- Review-Depth: standard
- Work-Kind: chore
- Priority: high
- Set: a1130-docs
- Order: 4
- Highest E allocated: 05
- Author: OpenCode Claude Opus 5.5
- Id: p577gc

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md`, including requirement 12 (diagrams).

## Workflow history

- 2026-12-01 executed (aw agy run model=Gemini-4-Neon-High): aw agy run self-finalize: p577gc verified (set a1130-docs, attempt 1).
- 2026-12-01 approved (aw set): status set to approved
- 2026-12-01 /plan-review (Antigravity / Gemini 4 Neon (High)): APPROVE WITH REVISIONS APPLIED; PR-001..PR-003
- 2026-12-01 to-review (aw set): Authored from /assess documentation
- 2026-11-30 /assess documentation (OpenCode Claude Opus 5.5): assessed; proposed 5 documentation fixes for 7 verified findings in `docs/api.md` and the `core.start` docstring.
- 2026-11-30 draft (OpenCode Claude Opus 5.5): created.

## Goal

Make every code example in `docs/api.md` produce the documented result when pasted into a fresh script, and make the documented signatures and return shapes match the code, so Application Programming Interface (API) users neither lose console logs silently nor read a manifest that is not yet final.

## Detailed Implementation Checklist (TODO)

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: write for a modest executor that cannot hold much in its head. Each E-item is one step (one concern, about one file, executable in one focused pass) and its V-item names each unit it covers with its own check; a plan stays at about 5 E-items and 8 work Scope-Paths, else split it into more child plans (guidance, `IPD-Z603`). Accepted execution states: blocked, failed, pending, performed; terminal gate demands 'performed'.

### Task group 1: `docs/api.md`

Invariant for every E-item in this plan: do not add, remove, or change any Markdown heading line (`#` to `######`) in `docs/api.md`. Headings such as `### \`pubrun.stop()\`` are link targets (`#pubrunstop`). Add no em dash (U+2014) or en dash (U+2013) to any added or edited line; `AGENTS.md` forbids them in user-facing prose.

Background for E-01 and E-02, verified at assessment time: with the default import mode `auto`, `import pubrun` starts a run and holds one reference to it. A later `pubrun.start(console={"capture_mode": "standard"})` joins that run (it increments `ref_count`) and the manifest still records `console.capture_mode = "off"`; `@audit_run(console=...)` behaves the same. A later single `pubrun.stop()` only decrements `ref_count` back to 1, so the run stays active and is finalized at interpreter exit. With `import pubrun.noauto as pubrun`, the same `start(console=...)` and `stop()` record `"standard"` and finalize the run at `stop()`.

- [x] E-01 Fix the console-capture advice, legacy auto-start caveat, and lifecycle-wrapper examples in `docs/api.md`:
  - **`## 1. Zero-Friction Invocation` `> [!NOTE]`**: replace "or pass `pubrun.start(console={\"capture_mode\": \"standard\"})`" with: set `capture_mode = "standard"` in `.pubrun.toml`, or use `import pubrun.noauto as pubrun` and then `pubrun.start(console={"capture_mode": "standard"})`. Add one sentence stating that `console=` passed to a run that is already active (for example after a plain `import pubrun`) does not turn console capture on.
  - **`### Import Modes` "Legacy approaches still work" line**: qualify `[core].auto_start = false` so it matches sibling `wjwssz` E-02 and `mwjvg3` E-01: `[core].auto_start = false` takes effect only in a config file that does not also set `[imports].mode` (`src/pubrun/_config_boot.py::resolve_import_mode`), and files written by `pubrun init` or `pubrun --create-config` set `[imports].mode = "auto"`, so set `[imports].mode = "noauto"` in those files.
  - **`## 5. Lifecycle Wrappers` (`### \`pubrun.tracked_run(**overrides) → ContextManager\`` and `### \`pubrun.audit_run(**overrides) → Decorator\`` examples)**: change `from pubrun import tracked_run` to `from pubrun.noauto import tracked_run` and `from pubrun import audit_run` to `from pubrun.noauto import audit_run` (both are exported in `src/pubrun/noauto.py::__all__`), so both examples start and finalize their own run and `@audit_run(console={"capture_mode": "standard"})` activates console capture.
  - Depends on: none
  - Expected outcome: No example or note in `docs/api.md` recommends `console=` in a context where it has no effect, both lifecycle-wrapper examples import from `pubrun.noauto`, and the legacy auto-start line states the within-file `[imports].mode` precedence.
  - Execution state: performed

- [x] E-02 Fix the explicit-control examples in `## 2. Explicit Tracking Control`:
  - **The `pubrun.start(**overrides) → Run` example and the timing example under `### \`pubrun.stop()\``**: change `import pubrun` (and `import json, pubrun`) to `import pubrun.noauto as pubrun` (and `import json` plus `import pubrun.noauto as pubrun`). Both examples call `start()` then `stop()` and, in the timing example, read `manifest.json` immediately; under auto mode that manifest is not yet final.
  - **Section lead "When auto-start is disabled, manually control the run lifecycle."**: add that under the default auto mode `import pubrun` already holds one reference, so `start()` joins that run and its overrides are merged into it, and the run is finalized at interpreter exit rather than at the matching `stop()`.
  - Depends on: E-01
  - Expected outcome: Both examples finalize the run at `stop()` when pasted into a fresh script, and the lead states the auto-mode reference count.
  - Execution state: performed

- [x] E-03 Fix `### \`pubrun.diff(...)\`` in `docs/api.md`:
  - Add that `diff()` raises `FileNotFoundError` when a path has no `manifest.json` (`src/pubrun/core.py::diff`, inner `_load`).
  - Document the entry shapes: `added` and `removed` map each flattened dotted key to its value; `modified` maps each key to a dict with `type` (`"standard"`, `"list_diff"`, or `"path_split"`), `old`, and `new`, and for `list_diff` and `path_split` also `added`, `removed`, and `order_changed`; `same` is populated only when `show_same=True` (`src/pubrun/analysis/diff.py::compare_manifests`). Mention the optional `note` key already described under **Timing comparisons**.
  - Depends on: E-02
  - Expected outcome: The `diff()` section names its exception and every key a caller can read.
  - Execution state: performed

- [x] E-04 Fix the `## 9. Post-hoc Reproducibility Diagnostics` signatures in `docs/api.md`:
  - **`### \`pubrun.report.checks.assess_run(...)\`` heading**: leave the heading line unchanged. In the body, add the three keyword arguments its `...` hides, with defaults: `stale_parent_seconds=86400.0`, `max_hash_bytes=104857600` (100 mebibytes (MiB)), and `git_timeout=5.0` (`src/pubrun/report/reproducibility.py::assess_run`, re-exported by `src/pubrun/report/checks.py`, and its `DEFAULT_STALE_PARENT_SECONDS`, `DEFAULT_MAX_HASH_BYTES`, `DEFAULT_GIT_TIMEOUT`).
  - **`hydrate_manifest_with_report` paragraph**: add the `HydrationReport.to_dict()` keys the paragraph omits: `meta_ref`, `resolved_path`, `parent_started_at_utc`, `child_started_at_utc`, and `warnings` (`src/pubrun/report/utils.py::HydrationReport.to_dict`).
  - Depends on: E-03
  - Expected outcome: The `assess_run` keywords and `to_dict()` keys in the doc match the code.
  - Execution state: performed

### Task group 2: `src/pubrun/core.py` docstring

- [x] E-05 Fix the `start` docstring in `src/pubrun/core.py`:
  - In the `**kwargs` description, change the shortcut list "(``output_dir``, ``auto_start``, ``meta_ref``, ``group``, ``profile``)" to include ``label``, matching `src/pubrun/config.py::_CORE_SHORTCUTS`. Change only docstring text: no code line may change.
  - Depends on: E-04
  - Expected outcome: The docstring lists all six shortcuts, and `help(pubrun.start)` shows `label`.
  - Execution state: performed

## Project conventions discovered (Step 0)

- `AGENTS.md` forbids em and en dashes (U+2014, U+2013) in user-facing prose, which includes `docs/api.md` and public docstrings.
- `docs/api.md` already names `src/pubrun/config.py::_CORE_SHORTCUTS` in its flat-shortcut paragraph; the doc is correct there and only the docstring lags.
- `pubrun.noauto` is the documented non-auto import form (`docs/api.md#Import Modes`) and exports both `audit_run` and `tracked_run` (`src/pubrun/noauto.py::__all__`).
- No test under `tests/` reads `docs/api.md`.
- Cite code by `path::Symbol`, Markdown headings by `path#Heading text`, or quoted text by `` `path` "text" ``, with a line number appended only as a hint and never alone (advisory `IPD-C801`).

## Findings

| ID | Severity | Remediation Risk | Persona | Evidence | Finding |
|---|---|---|---|---|---|
| API-01 | High | Low | Researcher | `docs/api.md#1. Zero-Friction Invocation` note, `docs/api.md#2. Explicit Tracking Control` example, `docs/api.md#5. Lifecycle Wrappers` examples vs observed `console.capture_mode = "off"` | Under the default auto mode, `start(console=...)`, `tracked_run(...)`, and `@audit_run(console=...)` join the auto-started run and leave console capture off, so a user following the docs silently gets no logs. |
| API-02 | High | Low | Researcher | `docs/api.md#2. Explicit Tracking Control` examples vs observed `ref_count` 1 after `stop()` | Under auto mode one `stop()` does not finalize the run; the timing example reads a `manifest.json` that is not final. |
| API-03 | Low | Low | Developer | `docs/api.md#6. Semantic Diffing` vs `src/pubrun/core.py::diff` | `FileNotFoundError` on a missing manifest is undocumented. |
| API-04 | Low | Low | Developer | `docs/api.md#6. Semantic Diffing` vs `src/pubrun/analysis/diff.py::compare_manifests` | The `modified` entry shape (`type`, `old`, `new`, list fields) is undocumented. |
| API-05 | Low | Low | Developer | `docs/api.md#9. Post-hoc Reproducibility Diagnostics` vs `src/pubrun/report/reproducibility.py::assess_run` | `stale_parent_seconds`, `max_hash_bytes`, and `git_timeout` are hidden behind `...`. |
| API-06 | Low | Low | Developer | `docs/api.md#9. Post-hoc Reproducibility Diagnostics` vs `src/pubrun/report/utils.py::HydrationReport.to_dict` | Five `to_dict()` keys are omitted. |
| API-07 | Low | Low | Developer | `src/pubrun/core.py::start` docstring vs `src/pubrun/config.py::_CORE_SHORTCUTS` | The docstring omits the `label` shortcut. |

## Proposed changes (ordered, validatable)

1. Fix the console-capture note, legacy auto-start caveat, and both `tracked_run` and `audit_run` lifecycle-wrapper examples (E-01; Remediation Risk: Low).
2. Switch the `## 2.` examples to `import pubrun.noauto as pubrun` and state the auto-mode reference count (E-02; Remediation Risk: Low).
3. Document the `diff()` exception and entry shapes (E-03; Remediation Risk: Low).
4. Document the hidden `assess_run()` keywords and `to_dict()` keys (E-04; Remediation Risk: Low).
5. Add `label` to the `core.start` docstring (E-05; Remediation Risk: Low).

## Deferred / out of scope (with reason)

- Applying `console=` overrides when `start()` joins an active auto-mode run (installing the console interceptor mid-run): Remediation Risk Medium-High on Functionality, because it changes stream wrapping in a live process. Recorded in orchestrator `236ru9`.
  - Carrier-Declined: Runtime console-capture behavior change outside this documentation-only Set.

## Scope check

- Over-scope: none. `src/pubrun/core.py` changes in its docstring only.
- Under-scope: none. The `README.md` console-capture note is owned by sibling `wjwssz` E-02.
- No other plan in Set `a1130-docs` declares these paths. Sibling Set `a1130-bugs` plans had not declared Scope-Paths at assessment time; a docstring-only edit merges cleanly with code edits through the runner's merge-and-revalidate gate.
- Diagram (technical-writing requirement 12): not added. The edits are example and sentence changes with no flow to depict.

## Required tests / validation

- Diff inspection of both files.
- Example probe for E-01 and E-02 (code path: `src/pubrun/noauto.py`, `src/pubrun/core.py::start`, `src/pubrun/core.py::stop`). The command must print `standard completed`:

  ```sh
  REPO="$PWD"; D="$(mktemp -d)"; printf 'import pubrun.noauto as pubrun\npubrun.start(console={"capture_mode": "standard"})\nprint("x")\npubrun.stop()\n' > "$D/a.py"
  (cd "$D" && PUBRUN_NO_CONFIG_WALK=1 PUBRUN_OUTPUT_DIR="$D/runs" PYTHONPATH="$REPO/src" python3 a.py >/dev/null 2>&1)
  python3 -c "import json,glob,sys; m=json.load(open(glob.glob(sys.argv[1]+'/runs/*/manifest.json')[0])); print(m['console']['capture_mode'], m['status']['outcome'])" "$D"; rm -rf "$D"
  ```

- Dash check. For each edited file `<f>`, the command must print nothing and report `exit=1`:

  ```sh
  git diff -U0 -- <f> | grep '^+' | grep -v '^+++' | grep -nP '[\x{2013}\x{2014}]'; echo "exit=$?"
  ```

- Heading check. The command must print nothing and report `exit=1`:

  ```sh
  git diff -U0 -- docs/api.md | grep -E '^[-+]#{1,6} '; echo "exit=$?"
  ```

- Docstring-only check: `git diff -U0 -- src/pubrun/core.py` shows changed lines only inside the `start` docstring.
- Link and anchor check (from executed plan `pqcx6o`). The command must print `broken=0`:

  ```sh
  python3 - README.md docs/*.md <<'PY'
  import re, sys, pathlib
  def load(p):
      body = re.sub(r"```.*?```", "", p.read_text(encoding="utf-8"), flags=re.S)
      return body, {re.sub(r"[^\w\- ]", "", h.lower()).replace(" ", "-") for h in re.findall(r"^#{1,6} +(.+?) *$", body, flags=re.M)}
  bad = 0
  for f in sys.argv[1:]:
      p = pathlib.Path(f); body, own = load(p)
      for t in re.findall(r"\]\(([^)\s]+)\)", body):
          if t.startswith(("http://", "https://", "mailto:")):
              continue
          path, _, anchor = t.partition("#")
          target = p.parent / path if path else p
          if path.startswith("file:") or not target.exists():
              bad += 1; print("BROKEN", f, t); continue
          if anchor and target.suffix == ".md" and anchor not in (own if not path else load(target)[1]):
              bad += 1; print("BROKEN", f, t)
  print("broken=%d" % bad)
  PY
  ```

- `python3 -m pytest tests/ -q -x -k "api or core or start"` passes (verifying core startup/API behavior remains unchanged after the docstring edit).
- `python3 scripts/sanitize_paths.py --check --all` exits 0.

## Spec / documentation sync

- Pure documentation synchronization with shipped code; no runtime behavior changes. Sibling `wjwssz` fixes the same console-capture advice and legacy auto-start caveat in `README.md`, and sibling `mwjvg3` fixes the legacy auto-start caveat in `docs/configuration.md`; use consistent wording.

## Open questions

None.

## Validation and cross-check (verify before reporting done)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'. Runtime-demonstration reachability rule: for each `V-*` item demanding the software be observed acting (such as a run, a dispatch, or a transition)—as distinct from items demanding a diff, a file's content, or a test result, which are reachable by construction—name the code path that produces the observation or the sibling `E-*` that creates it, else the demand is UNDER-SCOPE.

- [x] V-01 validates E-01
  - Required evidence: Pasted `git diff -- docs/api.md` hunks for the `## 1.` note, the `### Import Modes` legacy auto-start line, and both `## 5. Lifecycle Wrappers` examples (`from pubrun.noauto import tracked_run` and `from pubrun.noauto import audit_run`). Pasted output of `grep -n 'or pass \`pubrun.start(console=' docs/api.md; echo "exit=$?"` showing `exit=1`.
  - Observed evidence:
    ```diff
    @@ -18,7 +18,7 @@ print("Training model...")
     ```

     > [!NOTE]
    -> By default, `pubrun` does NOT capture stdout/stderr (the default `capture_mode` is `"off"`). To enable output logging, set `capture_mode = "standard"` in `.pubrun.toml` or pass `pubrun.start(console={"capture_mode": "standard"})`. See [Configuration Reference](configuration.md) for all console options including Jupyter auto-detection and non-TTY overrides.
    +> By default, `pubrun` does NOT capture stdout/stderr (the default `capture_mode` is `"off"`). To enable output logging, set `capture_mode = "standard"` in `.pubrun.toml`, or use `import pubrun.noauto as pubrun` followed by `pubrun.start(console={"capture_mode": "standard"})`. Passing `console=` to a run that is already active (for example after a plain `import pubrun`) does not turn console capture on. See [Configuration Reference](configuration.md) for all console options including Jupyter auto-detection and non-TTY overrides.

     ### Import Modes
    @@ -57,4 +57,4 @@ Or use the CLI wrapper:
     pubrun run --mode minimal -- python script.py
     ```

    -Legacy approaches still work: `PUBRUN_AUTO_START=false` and `[core].auto_start = false`.
    +Legacy approaches still work with one caveat: `PUBRUN_AUTO_START=false` disables auto-start at import time, while `[core].auto_start = false` takes effect only in a config file that does not also set `[imports].mode` (because `[imports].mode` wins within one file). Files written by `pubrun init` or `pubrun --create-config` set `[imports].mode = "auto"`, so set `[imports].mode = "noauto"` in those files instead.
    @@ -248,7 +249,7 @@ A context manager that wraps `start()` and `stop()` for you. When the block exit
     The context object exposes pass-through properties (`run_dir`, `run_id`, `config`, `is_active`, and `started_at_utc`) that delegate to `ctx.run_tracker`. Before entering the `with` block, `is_active` returns `False` and the remaining properties return `None`. `ctx.run_tracker` remains available for full `Run` access.

     ```python
    -from pubrun import tracked_run
    +from pubrun.noauto import tracked_run

     with tracked_run(label="baseline-lr1e-3", events={"enabled": True}) as ctx:
         print(ctx.run_id, ctx.run_dir)  # pass-through properties on the active Run
    @@ -260,7 +261,7 @@ with tracked_run(label="baseline-lr1e-3", events={"enabled": True}) as ctx:
     A decorator that wraps an entire function in a tracked run. The function's return value is preserved.

     ```python
    -from pubrun import audit_run
    +from pubrun.noauto import audit_run

     @audit_run(console={"capture_mode": "standard"})
     def entrypoint():
    ```
    ```text
    === V-01 grep ===
    exit=1
    === Extra probe: audit_run & tracked_run from pubrun.noauto ===
    audit_run: standard completed
    ```
  - Result: pass

- [x] V-02 validates E-02
  - Required evidence: Pasted `git diff -- docs/api.md` hunks for the two `## 2.` examples and the section lead. Pasted output `standard completed` from the example probe (code path `src/pubrun/noauto.py`, `src/pubrun/core.py::start`, `src/pubrun/core.py::stop`).
  - Observed evidence:
    ```diff
    @@ -63,14 +63,14 @@ Legacy approaches still work: `PUBRUN_AUTO_START=false` and `[core].auto_start =
     ## 2. Explicit Tracking Control

    -When auto-start is disabled, manually control the run lifecycle.
    +When auto-start is disabled (for example with `import pubrun.noauto as pubrun`), you control the run lifecycle manually. Under the default `auto` mode, `import pubrun` already starts a run and holds one reference to it. Calling `start()` then joins that active run and merges overrides into it, and the matching `stop()` only decrements the reference count back to `1`, so the run is finalized at interpreter exit rather than at `stop()`.

     ### `pubrun.start(**overrides) → Run`

     Begins tracking. Returns the active `Run` instance. API overrides always take the highest precedence over any config file.

     ```python
    -import pubrun
    +import pubrun.noauto as pubrun

     tracker = pubrun.start(output_dir="./custom_storage", console={"capture_mode": "standard"})

    @@ -126,7 +126,8 @@ pubrun.stop()
     **Timing:** when the reference count reaches zero, `stop()` first marks the end of the tracked workload (`timing.ended_at_utc`) and only then waits (up to 2 s) for background hardware capture, tears down capture engines, refreshes package data, and writes `config.resolved.json`. That finalization work is reported separately as `timing.finalization_overhead_seconds` (with the hardware wait also shown on its own as `timing.hardware_wait_seconds`), so it never inflates `timing.workload_seconds`. The final atomic `manifest.json` write happens after the timing section is frozen, so it is not included in any persisted duration. `timing.elapsed_seconds` equals `timing.workload_seconds` (`timing.elapsed_basis = "workload"`). A nested `stop()` that only decrements the reference count does not end the workload.

     ```python
    -import json, pubrun
    +import json
    +import pubrun.noauto as pubrun

     run = pubrun.start()
     do_work()
    ```
    ```text
    === V-02 example probe ===
    standard completed
    ```
  - Result: pass

- [x] V-03 validates E-03
  - Required evidence: Pasted `git diff -- docs/api.md` hunk for the `diff()` section naming `FileNotFoundError`, the `type` values `standard`, `list_diff`, `path_split`, and the `old`, `new`, `order_changed` keys.
  - Observed evidence:
    ```diff
    @@ -288,11 +289,17 @@ def entrypoint(): ...

     Compare two runs programmatically. Returns a dictionary with `added`, `removed`, `modified`, and `same` keys.

    -*   `run_dir_a`, `run_dir_b`: Paths (`str` or `os.PathLike`, such as `pathlib.Path`) pointing either to a run directory or directly to its `manifest.json` file.
    +*   `run_dir_a`, `run_dir_b`: Paths (`str` or `os.PathLike`, such as `pathlib.Path`) pointing either to a run directory or directly to its `manifest.json` file. Raises `FileNotFoundError` when either path has no `manifest.json`.
     *   `ignores`: List of manifest key prefixes or glob patterns to exclude. When `None`, `diff()` reads `[diff].ignore_{depth}` from the resolved configuration (falling back to legacy `[diff].ignore` when `depth="standard"`).
     *   `depth`: Comparison depth level: `"basic"`, `"standard"` (default), or `"deep"`. Any other value raises `ValueError`.
     *   `show_same`: When `True`, populates the `same` key with identical fields (default `False`).

    +**Return shape:**
    +
    +*   `added` and `removed`: Dictionaries mapping each flattened dotted key to its value in the second or first manifest, respectively.
    +*   `modified`: Dictionary mapping each changed dotted key to a dictionary with `type` (`"standard"`, `"list_diff"`, or `"path_split"`), `old`, and `new`. Entries with `type` `"list_diff"` or `"path_split"` also include `added`, `removed`, and `order_changed`. An entry may also carry an optional `note` key (for example on `timing.elapsed_seconds`; see **Timing comparisons** below).
    +*   `same`: Dictionary mapping identical flattened dotted keys to their values; populated only when `show_same=True` (otherwise `{}`).
    ```
  - Result: pass

- [x] V-04 validates E-04
  - Required evidence: Pasted `git diff -- docs/api.md` hunks naming `stale_parent_seconds`, `max_hash_bytes`, `git_timeout` with their defaults, and the five `to_dict()` keys. Pasted heading check `exit=1` and link check `broken=0`.
  - Observed evidence:
    ```diff
    @@ -593,10 +600,11 @@ if should_fail_strict(assessment, fail_on="mismatch"):
     Fills sections the child did not capture from the parent snapshot named in `meta_ref`, as
     described in [Manifest: Meta Snapshot](manifest.md#meta-snapshot). It returns a new dict and
     does not modify `manifest` or any file. `warnings` is a list of human-readable strings.
    -`report` is a `HydrationReport` with `status` (`none`, `hydrated`, `missing`,
    -`blocked_by_policy`, `invalid_extension`, `invalid_json`, `invalid_type`, or `failed`),
    -`inherited_sections`, `direct_sections`, `age_seconds`, `script_modified_after_parent`,
    -`identity_mismatches`, and a `to_dict()` method.
    +`report` is a `HydrationReport` whose attributes and `to_dict()` keys are `meta_ref`,
    +`resolved_path`, `status` (`none`, `hydrated`, `missing`, `blocked_by_policy`,
    +`invalid_extension`, `invalid_json`, `invalid_type`, or `failed`), `inherited_sections`,
    +`direct_sections`, `parent_started_at_utc`, `child_started_at_utc`, `age_seconds`,
    +`script_modified_after_parent`, `identity_mismatches`, and `warnings`.

     ### `pubrun.report.checks.assess_run(manifest, *, manifest_path=None, hydration_report=None, current_hostname=None, preflight=False, cwd=None, check_hashes=True, ...) → dict`

    @@ -605,7 +613,11 @@ Returns the ten-key assessment documented for
     findings with evidence statuses, prioritized next actions, the parent snapshot report, and the
     non-guarantee `disclaimer`. Pass the `hydration_report` from `hydrate_manifest_with_report` so
     inherited sections are classified as `inherited`. Pass `current_hostname` to enable the
    -different-host finding.
    +different-host finding. Additional keyword arguments are `stale_parent_seconds=86400.0` (age
    +threshold in seconds before a hydrated parent snapshot emits a staleness finding, or `None` to
    +disable the check), `max_hash_bytes=104857600` (100 mebibytes (MiB), per-file byte limit for
    +full-file preflight digest checks), and `git_timeout=5.0` (timeout in seconds for local `git`
    +preflight queries).
    ```
    ```text
    === Heading check: docs/api.md ===
    exit=1
    === Link and anchor check ===
    broken=0
    ```
  - Result: pass

- [x] V-05 validates E-05
  - Required evidence: Pasted `git diff -- src/pubrun/core.py` showing only the docstring line changed, and pasted output of `PYTHONPATH=src python3 -c "import pubrun.noauto as p; print('label' in p.start.__doc__)"` showing `True`. Pasted tail of `python3 -m pytest tests/ -q -x -k "api or core or start"` confirming core startup and API behaviors remain green (re-derived at execution time), dash-check `exit=1` for both files, and `python3 scripts/sanitize_paths.py --check --all; echo "exit=$?"` showing `exit=0`.
  - Observed evidence:
    ```diff
    diff --git a/src/pubrun/core.py b/src/pubrun/core.py
    index ea31652..31d8b1e 100644
    --- a/src/pubrun/core.py
    +++ b/src/pubrun/core.py
    @@ -496 +496 @@ def start(**kwargs: Any) -> "Run":
    -            ``meta_ref``, ``group``, ``profile``).
    +            ``meta_ref``, ``group``, ``label``, ``profile``).
    ```
    ```text
    === Docstring check: src/pubrun/core.py ===
    True
    === Pytest focused suite ===
    ........................................................................ [ 14%]
    ........................................................................ [ 28%]
    ........................................................................ [ 43%]
    ........................................................................ [ 57%]
    ........................................................................ [ 72%]
    ..................................................s..................... [ 86%]
    ....................................................................     [100%]
    499 passed, 1 skipped, 3718 deselected in 116.13s (0:01:56)
    === Dash check: docs/api.md ===
    exit=1
    === Dash check: src/pubrun/core.py ===
    exit=1
    === Sanitize paths check ===
    exit=0
    ```
  - Result: pass

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

Execution begins only after a human approves this plan (`- Status: approved`). This assessment workflow does not execute the plan.

Execution contract:
1. Precondition: wait for human approval (`- Status: approved`). No blocking open questions exist.
2. Scope declaration: `- Scope-Paths:` declares the two paths this plan changes. If an out-of-scope edit proves necessary, make it and justify it at finalize (`--scope-reason <path>=<why>`); acknowledge any declared path left unmodified (`--scope-ack`).
3. Validation honesty: run every command in `## Required tests / validation` after the final edit and paste the actual output into each `V-*` item. Never claim a check passed without pasting its output.
4. Commit discipline: commit through `aw commit p577gc -- docs/api.md src/pubrun/core.py`. Never use `git add -A` or raw `git commit`, and never push without explicit human instruction.
5. Lifecycle transition: the plan reaches `executed/` through `aw ipd finalize p577gc`, never a hand-run `git mv`. When a runner (`aw oc run` or `aw agy run`) drives execution, the runner finalizes; otherwise the executor runs it. Finalize only once every `E-*` is `performed`, every `V-*` is `pass`, and `aw ipd lint --phase pre-transition` reports `conforming`.
