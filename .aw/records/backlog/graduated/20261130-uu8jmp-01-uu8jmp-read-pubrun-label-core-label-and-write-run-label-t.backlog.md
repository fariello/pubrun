- Id: uu8jmp
- Status: graduated
- Graduated-To: uu8jmp
- Set: uu8jmp
- Work-Kind: followup
- Priority: low
- Summary: Read PUBRUN_LABEL/[core].label and write run_label to .pubrun.lock in pubrun exec (exec_wrapper/runner.py)
- Short-Description: Read PUBRUN_LABEL/[core].label and write run_label to .pubrun.lock in pubrun exec (exec_wrapper/runner.py)

> Write and proofread this backlog item per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md` (`.agents/workflows/technical-writing/technical-writing.md` in a legacy-layout install), including requirement 12 (diagrams).

## Workflow history
- 2026-12-01 graduated (aw backlog): graduated by run run-20261201T034340Z-3137431: ev5v7m
- 2026-11-30 created (aw backlog): Read PUBRUN_LABEL/[core].label and write run_label to .pubrun.lock in pubrun exec (exec_wrapper/runner.py)

## Context

Implementation Plan Document (IPD) `ogpfbh` added `[core].label` and `PUBRUN_LABEL` support to `src/pubrun/config.py` and `src/pubrun/tracker.py`, and updated `src/pubrun/status.py` to read `run_label` from `manifest.json` and `.pubrun.lock`. During that work, two remaining parity gaps were observed in `src/pubrun/exec_wrapper/runner.py`, which was outside `ogpfbh`'s declared scope:

1. `run_exec` reads `core_cfg.get("group")` (so `PUBRUN_GROUP` and `[core].group` apply to `pubrun exec`), but computes `run_label` only from the `--label` Command-Line Interface (CLI) argument, ignoring `PUBRUN_LABEL` and `[core].label`.
2. `_write_exec_lock_file` writes `group_id` and `parent_run_id` into `.pubrun.lock`, but omits `run_label`, so a lock-only `pubrun exec` run without a startup `manifest.json` does not surface its label in `pubrun status`.

## Acceptance criteria

- `run_exec` in `src/pubrun/exec_wrapper/runner.py` passes `--label` into `core` overrides (or falls back to `core_cfg.get("label")`) so `--label` overrides `PUBRUN_LABEL`, `[core].label`, and user config in the same order as `--group` / `PUBRUN_GROUP`.
- `_write_exec_lock_file` in `src/pubrun/exec_wrapper/runner.py` writes trimmed non-empty `run_label` to `.pubrun.lock`.
- Optional config-metadata parity: add `"core.label": "PUBRUN_LABEL"` in `src/pubrun/tui/widgets/config.py` and document `label = ""` under `[core]` in `src/pubrun/resources/default.toml`.
- Behavior tests verify `PUBRUN_LABEL` with `pubrun exec`, `--label` precedence over `PUBRUN_LABEL`, and `.pubrun.lock["run_label"]` on `exec` runs.
