# Review findings: plan 386ej4

- Subject-Id: 386ej4
- Subject-Type: ipd
- Reviewed-At: 2026-11-29
- Reviewer: Antigravity
- Verdict: APPROVE WITH REVISIONS APPLIED

## Round 1

### Proofreading

#### Changes
| Location | Old text summary | New text summary | Reason |
|---|---|---|---|
| `## Approval and execution gate` | Brief gate without resolved-OQ prerequisite, scope-fence justification, hard-MUST paste runner output, never-push rule, or conditional runner/executor `aw ipd finalize` ownership | Full execution contract with resolved-OQ prerequisite, scope-fence justification (`--scope-reason`/`--scope-ack`), hard-MUST paste actual runner outputs, path-scoped `aw commit`, never-push, and conditional `aw ipd finalize` ownership | Satisfies plan-review S7 execution contract |

#### Issues
| ID | Location | Ambiguity | Information needed | Recommended answer | Recommendation strength |
|---|---|---|---|---|---|

### Step T

- Checked: `.aw/records/plans/pending/20261128-a1128-edge-09-386ej4-harden-benchmark-intake-path-sanitizer-and-run-whole-set-ver.ipd.md` front matter, `E-01`..`E-05`, and `- Scope-Paths:`.
1. No — hardens internal benchmark share-safety, aggregation, intake, and local path-sanitizer tooling without changing a spec, CLI option, or public contract.
2. Yes — touches privacy/local-leak redaction and validation code (`src/pubrun/_bench/share_safety.py`, `src/pubrun/_bench/harness.py`, `scripts/sanitize_paths.py`).
3. No — five cohesive execution items in three task groups across three small subsystems and their tests.
4. Yes — `- Scope-Paths:` lists `src/pubrun/_bench/share_safety.py, src/pubrun/_bench/harness.py, benchmarks/aggregate.py, benchmarks/pull_submissions.py, scripts/sanitize_paths.py, benchmarks/test_share_safety.py, benchmarks/test_pull_submissions.py, tests/test_sanitize_paths.py`.
5. Yes — `scripts/sanitize_paths.py --fix` mutates tracked files in place and `share_safety.py` is the publish-time privacy gate.

Tier: `standard`

### Step R1

- Checked: `src/pubrun/_bench/share_safety.py`, `benchmarks/aggregate.py`, `benchmarks/pull_submissions.py`, and `scripts/sanitize_paths.py`.
- Verified: every cited function, regex, and failure mode (`EC-65` through `EC-70`) matches the repository source.

### Step R2

- Checked: `E-01`..`E-05` and `V-01`..`V-05` 1:1 bijection, dependency chain (`E-04` depends on `E-01..E-03`; `E-05` depends on `E-04`), `- Scope-Paths:`, `- Item-Dependencies:`, and concrete pasted evidence requirements. Fixed incomplete execution contract in `## Approval and execution gate` (`PR-001`).

### Step R3

- Checked: fail-closed share-safety (`ensure_ascii=False`, Unicode `/home/` and `/Users/` matching, non-list `sys_path`, list-nested `filesystem`), symlinked `HOME` realpath scrubbing, fail-closed `git -z` exit checks, strict UTF-8 decoding and symlink skipping in `scripts/sanitize_paths.py`, and atomic writes in `benchmarks/pull_submissions.py`. All changes strengthen privacy and file safety.

### Step R4

- Checked: right-sizing (5 focused E-items, 8 Scope-Paths), stdlib-only invariant in `share_safety.py` / `aggregate.py` / `sanitize_paths.py`, behavioral regression tests (no code-pinning), and whole-Set `pytest` + benchmark/intake suites + three-platform `mypy` verification (`E-05`/`V-05`).

### Step S5

- Checked: `## Open questions` (none), `## Deferred / out of scope (with reason)` (none), and finding `PR-001` (fixed in place, Low Remediation Risk). Zero blocking open questions remain.

### Findings

| ID | Severity | Scope | Area | Evidence | Finding | Remediation Risk | Decision | Resolution |
|---|---|---|---|---|---|---|---|---|
| PR-001 | LOW | UNDER-SCOPE | Plan Review S7 execution contract | `.aw/records/plans/pending/20261128-a1128-edge-09-386ej4-harden-benchmark-intake-path-sanitizer-and-run-whole-set-ver.ipd.md:143` (`## Approval and execution gate`) | Execution gate omitted resolved-open-questions prerequisite, scope-fence justification (`--scope-reason`/`--scope-ack`), explicit never-push rule, hard-MUST wording for pasting actual runner outputs, and conditional runner/executor ownership of `aw ipd finalize`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Expanded `## Approval and execution gate` with the full execution contract (recommendation strength: `very strong`). |
