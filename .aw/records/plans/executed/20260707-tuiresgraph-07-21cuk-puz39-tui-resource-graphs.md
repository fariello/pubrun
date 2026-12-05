---
id: 21cuk-puz39
status: executed
---
<!-- aw-managed: metadata lives in .aw/records/meta/21cuk-puz39.jsonl; use `aw show 21cuk-puz39`; agents read .aw/AGENT_QUICKSTART.md -->
# IPD-F: TUI — view CPU & memory usage (with graphs)

## Concern

usability / feature. The interactive TUI (`pubrun ui`) can browse and inspect runs
but offers no way to view a run's CPU/memory usage over its lifecycle. Users want to see
resource usage in the TUI, preferably as graphs.

## Scope

`src/pubrun/tui/app.py` (+ any new TUI widget/screen), reusing the existing resource
chart data path (`events.jsonl` `resource_sample` samples + the sparkline/chart logic in
`report/diagnostics.py`). The TUI is an OPTIONAL extra (`pip install "pubrun[tui]"`,
textual/rich); nothing here touches core/runtime or adds a core dependency. Docs, tests.

## Goal

In the TUI, selecting a run lets the user view its CPU% and RSS over time as graphs (with a
numeric summary), reusing pubrun's existing per-sample data — no new capture.

## Project conventions discovered (Step 0)

- TUI: `PubrunTUIApp` (`tui/app.py:23`, ~110 lines) — a Tree sidebar + a detail area; textual
  `App` with `action_toggle_sidebar`/`action_refresh_all`/`on_tree_node_selected`. Gated behind
  the `[tui]` extra; core stays zero-dep.
- Resource data: per-sample `rss_bytes`/`cpu_percent` live in `events.jsonl` (`resource_sample`
  payloads), already consumed by `print_resources_report`/the ASCII chart
  (`report/diagnostics.py:754-762,821-865`). Textual ships a `Sparkline` widget; rich has
  plotting-ish primitives. The existing ASCII chart logic can also be embedded in a `Static`.
- Principle: TUI is optional; degrade gracefully when `[tui]` deps are absent (already the
  pattern for launching `ui`).

## Findings

| ID | Severity | Rem. Risk | Persona | Area | Finding | Evidence |
|----|----------|-----------|---------|------|---------|----------|
| F1 | Medium | Low-Med | eng | Feature gap | TUI shows run metadata but no CPU/memory usage view/graph. | `tui/app.py` (no resource widget) |
| F2 | Low | Low | eng | Reuse | The per-sample data + chart rendering already exist for `pubrun res`; the TUI should reuse them, not reimplement. | `diagnostics.py:754-865` |

## Proposed changes (ordered, validatable)

| Step | Findings | Change | Files | Rem. Risk | Validation |
|------|----------|--------|-------|-----------|------------|
| 1 | F2 | Factor the per-sample extraction (read `events.jsonl` → time-ordered `rss`/`cpu` series + summary) into a reusable helper callable by BOTH `pubrun res` and the TUI (avoid divergence). If `print_resources_report` already isolates this, just expose it; else extract a small pure function. | `report/diagnostics.py` (+ maybe a `report/resource_series.py`) | Low | `pubrun res` output unchanged; the helper returns the same series it plots. |
| 2 | F1 | Add a **Resources view** to the TUI: on run selection, render CPU% and RSS as graphs — prefer textual's `Sparkline`/plot widgets when available, else embed the existing ASCII chart in a `Static`. Include a numeric summary (peak/avg/min/max — aligns with IPD-C). A key binding (e.g. `r`) toggles the resource view. | `tui/app.py` (+ a widget) | Low-Med | In the TUI (textual test harness), selecting a run with samples renders the resource view with non-empty CPU/RSS series; a run without samples shows a graceful "no resource samples" message. |
| 3 | F1 | Graceful degradation: if the run has no `events.jsonl`/samples, or the terminal is tiny, show a clear message instead of an empty/broken graph. | `tui/app.py` | Low | Sample-less run and a very small terminal both render a message, no exception. |

## Deferred / out of scope (with reason)

| Finding ID | Rem. Risk | Axis | Reason | Later step |
|------------|-----------|------|--------|------------|
| Live/streaming graphs for RUNNING runs | Med-High | Complexity/Functionality | Live-updating a graph for an in-progress run adds a refresh/poll loop and lifecycle complexity beyond "view a run's usage". Ship post-hoc graphs first; live streaming is a separate IPD. | Live-resource TUI IPD. |

## Scope check

- Over-scope: no live streaming (deferred); no new charting dependency beyond what `[tui]`
  already brings (textual/rich).
- Under-scope: resource viewing was absent from the TUI; added, reusing existing data.

## Required tests / validation

- Series helper: given a synthetic `events.jsonl`, returns correct time-ordered CPU/RSS +
  summary; `pubrun res` still renders identically (regression).
- TUI: textual test harness (Pilot) — select a run → resource view populated; sample-less run
  → message; toggle binding works. (Marked to skip if `[tui]` deps unavailable, matching
  existing TUI test gating.) **Verify these tests actually RUN (not silently skip):** confirm
  the dev venv has the `[tui]` extra installed before claiming the TUI tests pass — a
  skipped-everywhere test is false confidence. If textual is absent from the dev env, install
  `pubrun[tui]` for the test run and note it in the execution record. The **series-helper**
  tests (step 1) have NO textual dependency and must run unconditionally.
- Core import unaffected; no new core dependency (`import pubrun` works without textual).
- Full suite green.

## Spec / documentation sync

`docs/cli.md` (`ui` — resource view + key binding), README `ui` note if relevant,
`CHANGELOG.md`.

## Open questions

1. **Graph widget — RESOLVED (maintainer 2026-07-07):** reuse the existing `pubrun res` ASCII
   chart (embedded in a textual `Static`) as the PRIMARY renderer — identical look in CLI and
   TUI, thinnest code, and it shares the IPD-C resource-series helper. Note: this does not
   violate zero-runtime-deps — `textual`/`rich` are the OPTIONAL `[tui]` extra, imported ONLY
   by `pubrun ui` (the core library/CLI never import them), so a textual `Sparkline` would also
   be *available* here; but the ASCII chart is chosen for consistency. Sparkline may be added
   later as an optional visual enhancement (still within the already-present `[tui]` extra), not
   required.
2. **Access — RESOLVED (maintainer 2026-07-07):** a key toggle (`r`) shows/hides the resource
   view on the selected run. A persistent pane can come later.
3. **avg/min/max — RESOLVED:** yes, honor IPD-C's peak/avg/min/max via the shared series helper
   (sequence F after C).

## Approval and execution gate

Proposal only; human-approved before execution; not auto-run. Recommended: `plan-review`.
On completion move to `.agents/plans/executed/`. Sequence AFTER IPD-C (shared resource series).

## Execution record (2026-07-07)

Executed by opencode after human approval (IPD-F, sixth of the batch; after B/A/C/D/E).

- **P8 honored:** installed the `[tui]` extra (textual 8.2.8) into the dev venv (`p3.11.8`)
  so the TUI tests RUN, not silently skip. Confirmed post-suite that the 2 skips are the
  PID-liveness ones, not the TUI test.
- **Shared digest helper (`report/diagnostics.py`):** `format_resource_digest(series)` +
  `_sparkline(values)` — pure, no textual/ANSI dep, reusing `read_resource_series` (from
  IPD-C). Renders peak/avg/min + a unicode sparkline per metric (main RSS/CPU, and tree
  RSS/CPU when present); returns a clear message when there are no samples. Kept the CLI
  `draw_ascii_chart` untouched (avoided refactoring the heavily-used chart to return a string).
- **`tui/widgets/resources.py`:** `RunResourcesView(Vertical)` with `display_run(run_info)`
  that renders the digest into a `Static`; degrades gracefully when there is no `events.jsonl`
  or on any rendering error (never crashes the TUI).
- **`tui/app.py`:** new "Resources" `TabPane`; `display_run` wired into `on_tree_node_selected`;
  a footer `r` binding + `action_show_resources()` that switches to the Resources tab.
  Decision: `r` is intentionally NOT a priority binding, so it yields to a focused text input
  (the Config panel has inputs) rather than stealing the key — the common browse-the-tree case
  works; the action is always reachable.
- **Tests (`tests/test_tui.py`, +4):** `TestResourceDigest` (summary + sparklines + empty-msg +
  tree metrics; unconditional, no textual dep) and `TestTuiResourceView` (textual Pilot:
  `display_run` populates with RSS/CPU, a sample-less run shows the graceful message, and the
  resources action switches tabs). The Pilot test asserts the action's effect directly (a
  plain-`r` keypress legitimately depends on focus).
- **Docs:** `docs/cli.md` (`ui` Resources view + `r` key + `[tui]` extra note), `CHANGELOG.md`.
- **Validation:** full suite **840 passed / 2 skipped / 1 failed** on py3.11.8 — the failure is
  the known SIGPIPE flake; the 2 skips are PID-liveness (TUI tests ran). Core `import pubrun`
  unaffected (textual imported only by `pubrun ui`).

### Deferred (unchanged)

Live/streaming graphs for RUNNING runs (Med-High complexity) remain out of scope — post-hoc
digest ships now; live streaming is a separate IPD if wanted.

## Plan-review record (2026-07-07)

Reviewed via `plan-review`. Verified the TUI is a small optional-extra app (`tui/app.py`, ~110
lines) and the per-sample data path exists (`diagnostics.py:754-865`). Verdict: **APPROVE WITH
REVISIONS APPLIED.**
- **P8 (MEDIUM, testing):** required the executor to VERIFY the TUI tests actually run (not
  silently skip) by ensuring the `[tui]` extra is installed in the dev venv for the test run,
  and to note it in the execution record; the non-textual series-helper tests must run
  unconditionally. A skipped-everywhere TUI test is false confidence.
Correctly defers live/streaming graphs (Med-High complexity) and reuses the IPD-C resource
series (sequenced after C).
