---
id: 51yum-zoq13
status: executed
---
<!-- aw-managed: metadata lives in .aw/records/meta/51yum-zoq13.jsonl; use `aw show 51yum-zoq13`; agents read .aw/AGENT_QUICKSTART.md -->
# IPD-D: verbose, transparent `self-check` and `meta` output

## Concern

usability. `pubrun self-check` prints only a one-line verdict ("no concerns found."
or "N concern(s): …") — it never shows *what was checked*, how long it took, or the outcome
of each check. A bare "everything OK" is a poor experience for a diagnostic command.
`pubrun meta` is similarly terse (2 status lines + a 4-line brief). Both should, by default
or via a verbose flag, show the checks/steps performed and their outcomes.

## Scope

`src/pubrun/__main__.py` (`_run_self_check` `:779`, `_emit_findings` `:754`,
`_run_meta` `:683`), `src/pubrun/report/checks.py` (`live_findings`/`summarize`),
`src/pubrun/report/meta_snapshot.py`. Docs, tests. Read-only diagnostics; no runtime change.

## Goal

Turn `self-check` and `meta` into transparent diagnostics that show the checks/steps run,
their pass/warn/info outcome, and timing — so "OK" is *earned and visible*, not a black box.

## Project conventions discovered (Step 0)

- `_run_self_check`: no findings → `pubrun self-check: no concerns found.` (`__main__.py:761`);
  findings → one summary line (`summarize()`, `checks.py:367-374`, ≤4 codes) + a nudge;
  `--show-suggestions` → one line per FINDING only. **Passing checks are silent** — there is
  no enumeration of what was checked, no timing, no per-check OK.
- The checks themselves live as separate functions in `checks.py` (`_network_fs_findings`,
  `_install_health_findings`, `_live_fs_health_findings`, `_hpc_login_node_findings`, memory/
  load checks). They currently only APPEND findings for problems; a "check ran and passed"
  has no representation.
- `meta`: writes JSON; prints `[*] Analyzing…`, `[OK] saved to …`, and a 4-line brief
  (`meta_snapshot.py:19,58,61-72`). (Prefixes will be normalized by IPD-B.)
- Principle: honest, self-documenting output; accessibility (non-DIM color).

## Findings

| ID | Severity | Rem. Risk | Persona | Area | Finding | Evidence |
|----|----------|-----------|---------|------|---------|----------|
| D1 | Medium | Low | novice/eng | Usability | `self-check` shows no list of checks performed, no per-check outcome, no timing — only a verdict. | `__main__.py:761-776`; `checks.py:367` |
| D2 | Low | Low | eng | Transparency | Checks model only records PROBLEMS; a passed check is invisible (can't show "✓ output dir writable"). | `checks.py` (findings-only) |
| D3 | Low | Low | novice | Usability | `meta` console output is terse (2 lines + 4-line brief); doesn't show what was gathered or timing. | `meta_snapshot.py:19,58,61-72` |

## Proposed changes (ordered, validatable)

| Step | Findings | Change | Files | Rem. Risk | Validation |
|------|----------|--------|-------|-----------|------------|
| 1 | D2 | Extend the checks model so each check reports an OUTCOME (`ok`/`info`/`warn`) with a short label, not only problems. Introduce a lightweight "check ran" record (name + status + optional detail) that `live_findings` accumulates alongside the existing findings. Keep `--json` emitting the full structured result. | `checks.py` | Low | `live_findings`-equivalent returns both the passed-check records and the findings; existing finding behavior unchanged; `--strict` still keys on WARN only. |
| 2 | D1 | Make `self-check` output enumerate each check with a normalized prefix (IPD-B): `[ OK  ] output directory writable`, `[ OK  ] $TMPDIR is local (ext4)`, `[WARN ] pubrun installed on NFS → …`, plus a final summary line and **total time taken**. Default becomes this itemized view (not just the verdict); keep a `--quiet`/`-q` for the old one-line summary, and `--show-suggestions` still expands remediation detail. `--json` unchanged (now includes the passed checks). | `__main__.py`, `checks.py` | Low | `self-check` on a healthy machine lists each check as `[ OK  ]` + a timing line; on a problem machine mixes `[ OK  ]`/`[WARN ]`; `--quiet` prints the single verdict; `--json` parses and includes passed checks. |
| 3 | D3 | Make `meta` verbose in the same spirit: itemize what was gathered (`[ OK  ] packages: N recorded`, `[ OK  ] git: <commit>`, `[ OK  ] hardware: <cpu>`, `[ OK  ] python: <ver>`, `[WARN ]` on any capture_state != complete), the output path, and total time. Keep the JSON file as the source of truth. | `meta_snapshot.py`, `__main__.py` | Low | `meta` lists each gathered section with an outcome + timing; a section that failed to capture shows `[WARN ]`; the JSON file still written. |
| 4 | D1,D3 | Add an elapsed-time measurement around the check/gather phases and print it (`Checked N items in 0.3s`). | `__main__.py`, `meta_snapshot.py` | Low | Timing line present and plausible; no measurable overhead added to the checks themselves. |

## Deferred / out of scope (with reason)

None deferred on risk (all Low, output-only). Depends on IPD-B for the normalized prefixes;
if IPD-B has not landed, this IPD uses the same canonical prefixes and IPD-B's migration
subsumes them (sequence D after B, or share the helper).

## Scope check

- Over-scope: not turning self-check into a full linter; it enumerates the checks it already
  runs. Not adding new checks here (those belong to their own IPDs).
- Under-scope: the "show what passed + timing" transparency was missing; added.

## Required tests / validation

- Checks model: a passed check produces an `ok` record; a problem produces a `warn` finding;
  `--json` includes both; `--strict` exit code still keys on WARN only (unchanged).
- self-check default: itemized `[ OK  ]`/`[WARN ]` lines + timing; `--quiet` → single verdict.
- meta: itemized gather outcomes + timing; JSON still written; failed section → `[WARN ]`.
- No new network/subprocess/statvfs on the import path (unaffected; these are CLI commands).
- Full suite green; update existing self-check tests that assert the old one-line default
  (intentional output change; `--quiet` preserves the terse form for any script relying on it).

## Spec / documentation sync

`docs/cli.md` (`self-check` new default + `--quiet`; `meta` verbose output), `CHANGELOG.md`.

## Open questions

1. **Default verbosity — RESOLVED (maintainer 2026-07-07):** itemized is the DEFAULT (one line
   per check with an outcome + a total-time line); `--quiet`/`-q` restores the single-line
   verdict (for scripts/CI); `--show-suggestions` adds remediation detail.
2. **Show passed checks — RESOLVED (maintainer 2026-07-07):** ALWAYS show one line per check
   (pass or fail); `--show-suggestions` adds the remediation detail beneath WARN/INFO items.
3. Timing granularity: total only, or per-check? (Leaning: total in the human view + per-check
   only in `--json`. Confirm at execution — minor.)

## Approval and execution gate

Proposal only; human-approved before execution; not auto-run. Recommended: `plan-review`.
On completion move to `.agents/plans/executed/`. Sequence AFTER IPD-B (shared prefixes).

## Execution record (2026-07-07)

Executed by opencode after human approval (IPD-D, fourth of the batch; after B/A/C).

**Environment note:** the dev machine changed mid-batch (WSL → a dedicated Linux workstation);
the old `p3.14` venv (editable pubrun + pytest) was gone. Re-established the dev env: installed
`pytest==8.2.2` + `pytest-cov` and `pip install -e .` into `~/venv/p3.11.8` (pytest 9.1.1 had
an internal error; pinned to 8.2.x). This surfaced **two pre-existing py3.11-vs-py3.13
argparse-help-format test failures** (`test_combined_f_is_filter_not_force`, `test_clean_f_is_filter`
asserted the 3.13+ `-f, --filter` help string; 3.11 renders `-f QUERY, --filter QUERY`). These
failed at the prior commit too (confirmed via `git stash`), i.e. not caused by this IPD. Fixed
them to be **version-robust** (regex `-f(?: \w+)?, --filter`), since 3.8–3.14 are all supported.

- **`live_checks()` (`report/checks.py`):** returns `(checks, findings)`. `findings` is the
  existing problem list (unchanged — `--strict` still keys on it). `checks` is a per-check
  record list `{name,label,status,detail}` covering EVERY logical check via a `_CHECK_CATALOG`
  mapping check→finding-code(s); a check with no matching finding is `ok`, else it mirrors the
  finding's severity/message. No probe duplicated.
- **`self-check` (`_run_self_check`):** itemized by DEFAULT — one `[ OK ]`/`[WARN ]`/`[INFO ]`
  line per check + a `N checks in 0.0Xs` timing footer; `--quiet`/`-q` restores the pre-1.4.0
  one-liner (via the existing `_emit_findings`); `--show-suggestions` adds remediation detail;
  `--json` emits `{checks, findings, elapsed_seconds}`. `--strict` unchanged (WARN only).
- **`meta` (`generate_meta_snapshot`):** each section gathered via a timed `_gather()` helper
  that itemizes `[ OK ] <section>: <summary> (N ms)` (or `[WARN ]` when `capture_state != complete`
  / capture raised), plus a total-time footer. `meta.json` still written as the source of truth.
- **Tests (`tests/test_checks_commands.py`, +8, and 2 argparse tests made robust):**
  `live_checks()` shape + findings-parity-with-`live_findings`; self-check itemized-default +
  timing, `--quiet` one-liner, `--json` includes checks/elapsed, NO_COLOR; meta itemizes +
  writes JSON.
- **Docs:** `docs/cli.md` (`self-check` itemized default + `--quiet`/`--json` shape; `meta`
  itemized), `CHANGELOG.md`.
- **Validation:** full suite **830 passed / 2 skipped / 1 failed** on Python 3.11.8 — the lone
  failure is the known SIGPIPE flake (passes in isolation). Depends on IPD-B's output helper
  (present). Only the pre-existing benign LSP warnings remain.

## Plan-review record (2026-07-07)

Reviewed via `plan-review`. Verified the findings-only checks model (`checks.py`), the terse
self-check default (`__main__.py:761-776`), and terse meta (`meta_snapshot.py:19,58,61-72`).
Verdict: **APPROVE** (no revisions needed). The plan already: keeps `--strict` keyed on WARN
only (unchanged), preserves the one-line summary behind `--quiet` (so any script relying on the
terse default is not broken — a real anti-regression concern the plan handles), and depends on
IPD-B for the canonical prefixes (correctly sequenced). Open questions (default verbosity,
always-show-passed, timing granularity) are UX calls for execution-time with sensible leanings.
