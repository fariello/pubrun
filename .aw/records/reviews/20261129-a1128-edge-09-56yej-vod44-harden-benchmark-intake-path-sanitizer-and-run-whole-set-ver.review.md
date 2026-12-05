---
subject: 56yej-vod44
subject_type: ipd
---
<!-- aw-managed: review metadata lives in .aw/records/meta/56yej-vod44.jsonl; use aw show 56yej-vod44; agents read .aw/AGENT_QUICKSTART.md -->
# Review findings: plan 56yej-vod44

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

- Checked: `.aw/records/plans/pending/20261128-a1128-edge-09-56yej-vod44-harden-benchmark-intake-path-sanitizer-and-run-whole-set-ver.ipd.md` front matter, `E-01`..`E-05`, and `- Scope-Paths:`.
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
| PR-001 | LOW | UNDER-SCOPE | Plan Review S7 execution contract | `.aw/records/plans/pending/20261128-a1128-edge-09-56yej-vod44-harden-benchmark-intake-path-sanitizer-and-run-whole-set-ver.ipd.md:143` (`## Approval and execution gate`) | Execution gate omitted resolved-open-questions prerequisite, scope-fence justification (`--scope-reason`/`--scope-ack`), explicit never-push rule, hard-MUST wording for pasting actual runner outputs, and conditional runner/executor ownership of `aw ipd finalize`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Expanded `## Approval and execution gate` with the full execution contract (recommendation strength: `very strong`). |


## Round 2

### Proofreading

#### Changes
| Location | Old text summary | New text summary | Reason |
|---|---|---|---|
| `## Goal` | Prose only, no diagram | Added Mermaid `flowchart TD` showing sibling prerequisites -> `E-01`/`E-02`/`E-03` -> `E-04` -> `E-05` | Technical writing standard requirement 12(a)-(b) |
| `## Detailed Implementation Checklist (TODO)` (`E-01`..`E-05`) | Informal symbol references, `build_rules` erroneously assigned `rules["enabled"]` validation, unexpanded acronyms, vague `_retag`/`Rule`/test-file mapping | `path::Symbol` citations, expanded first-use acronyms (POSIX, CSV, UID, HPC), corrected `load_config` vs `build_rules`, explicit contracts and test-file mapping | Check P Section 11.1, technical writing requirements 1, 4, 5, 6, and PR-002..PR-007 |
| `## Findings` & `## Proposed changes (ordered, validatable)` | Parenthetical symbol lists and stale wording | `path::Symbol` citations synchronized with revised `E-01`..`E-05` | Check P Section 11.1 and `_findings.md` sweep-and-reconcile rule |
| `## Spec / documentation sync` | Unsubstantiated reference to `CONTRIBUTING.md` only | Substantiated against `CONTRIBUTING.md`, `.sanitize-local.toml.example`, and `benchmarks/data/README.md` | Check R4 spec/documentation sync |
| `## Validation and cross-check` (`V-01`..`V-05`) | Missing verification items for added guards and auto-start check | Synchronized 1:1 with every revised requirement in `E-01`..`E-05` | Check R2 and `_findings.md` sweep-and-reconcile rule |

#### Issues
| ID | Location | Ambiguity | Information needed | Recommended answer | Recommendation strength |
|---|---|---|---|---|---|

### Step T

- Checked: `.aw/records/plans/pending/20261128-a1128-edge-09-56yej-vod44-harden-benchmark-intake-path-sanitizer-and-run-whole-set-ver.ipd.md` front matter, `E-01`..`E-05`, `- Scope-Paths:`, and referenced contracts.
1. Yes — changes observable output and config validation contracts in `benchmarks/aggregate.py` (empty CSV header, `"-"` Markdown cells), `benchmarks/pull_submissions.py` (`report["errors"]` entries from `_retag`), `scripts/sanitize_paths.py` (fail-closed `rules.enabled` validation and symlink handling), and the shared local/server validator `src/pubrun/_bench/share_safety.py`.
2. Yes — touches privacy/local-leak redaction and validation code (`src/pubrun/_bench/share_safety.py`, `src/pubrun/_bench/harness.py`, `scripts/sanitize_paths.py`).
3. Yes — spans three distinct subsystems (packaged benchmark share-safety/harness, benchmark aggregation/intake scripts, and pre-commit path sanitizer) plus whole-Set cross-subsystem verification across all eight sibling plans.
4. Yes — `- Scope-Paths:` lists all eight modified files (`src/pubrun/_bench/share_safety.py`, `src/pubrun/_bench/harness.py`, `benchmarks/aggregate.py`, `benchmarks/pull_submissions.py`, `scripts/sanitize_paths.py`, `benchmarks/test_share_safety.py`, `benchmarks/test_pull_submissions.py`, `tests/test_sanitize_paths.py`).
5. Yes — `scripts/sanitize_paths.py --fix` mutates tracked files in place and re-stages them, `share_safety.py` is the publish-time privacy gate shared with CI, and `pull_submissions.py` mutates the accepted benchmark corpus and GitHub issues.

Tier: `complex`

### Step R1

- Checked: `src/pubrun/_bench/share_safety.py`, `src/pubrun/_bench/harness.py`, `benchmarks/share_safety.py`, `benchmarks/harness.py`, `benchmarks/aggregate.py`, `benchmarks/pull_submissions.py`, `scripts/sanitize_paths.py`, `schemas/benchmark.schema.json`, `.github/scripts/validate_benchmark_submission.py`, `.github/workflows/ci.yml`, `.sanitize-allow.toml`, `.sanitize-local.toml.example`, `.pre-commit-config.yaml`, `CONTRIBUTING.md`, `benchmarks/data/README.md`, `docs/architecture.md`, `tests/conftest.py`, `benchmarks/test_share_safety.py`, `benchmarks/test_pull_submissions.py`, `benchmarks/test_benchmarks.py`, `tests/test_sanitize_paths.py`, `tests/test_benchmark_intake_bugs.py`, and `tests/test_bench_command.py`.
- Verified: All six original findings (`EC-65`..`EC-70`) correspond to real code defects at HEAD. Found internal contradiction in `E-03` (`rules["enabled"]` lives in `scripts/sanitize_paths.py::load_config:139`, not `build_rules:219`) and undocumented callers/constraints in existing tests (`tests/test_benchmark_intake_bugs.py:615`, `benchmarks/test_pull_submissions.py:268`, `benchmarks/harness.py:64-67`) -> filed `PR-002` through `PR-007` and fixed in place.

### Step R2

- Checked: `E-01`..`E-05` and `V-01`..`V-05` 1:1 bijection, internal dependency ordering (`E-01`/`E-02`/`E-03` -> `E-04` -> `E-05`), `- Scope-Paths:` completeness, `- Item-Dependencies:` accuracy, non-tautological pasted evidence in every `V-*` (zero live artifact or test-function count bars), runtime-demonstration reachability (all `V-*` items demand diffs and pytest/mypy outputs reachable by construction from `E-01`..`E-05`), and full S7 execution contract in `## Approval and execution gate`.
- Verified: `aw ipd lint --phase author --agent` returned clean (exit 0) prior to edits, and `aw ipd lint --phase review-finalize --agent` will be verified after edits.

### Step R3

- Checked: Full security and privacy checklist against `src/pubrun/_bench/share_safety.py`, `src/pubrun/_bench/harness.py`, `schemas/benchmark.schema.json`, `benchmarks/pull_submissions.py`, and `scripts/sanitize_paths.py`.
- Findings closed: Because `schemas/benchmark.schema.json#machine` sets `additionalProperties: true` without sub-object type constraints, `share_safety.py::check_share_safe` must also fail closed on non-dict non-`None` intermediate containers (`machine`, `machine.host`, `machine.python`, `machine.slurm`) and non-dict/non-list `machine.filesystem` (`PR-003`). `_HOME_PATH_RE` must exclude whitespace (`[^/\\\"\s]+`) to avoid false positives on prose while catching Unicode usernames (`PR-003`). `harness.py::redact_result` must exclude trivial root needles (`""`, `"~"`, `"/"`, `"\\"`) so `HOME=/` never corrupts payloads (`PR-003`). `scripts/sanitize_paths.py` must guard `not fp.is_symlink()` at the `--fix` write site in addition to working-tree reads so staged git symlinks never overwrite targets (`PR-004`), and `load_config` must fail closed on invalid `rules.enabled` (`PR-004`).

### Step R4

- Checked: Correctness and data integrity (atomic temp-file + `os.replace` closed before rename for Windows safety in `store_accepted`, non-dict `sources` element guard, extreme-float overflow guard in `aggregate.py::build_rows`, canonical `_CSV_FIELDS` for empty CSV — `PR-005`), anti-regression (preserving `_retag`'s parameter signature for `tests/test_benchmark_intake_bugs.py:615` and using `report.setdefault("errors", [])` for `benchmarks/test_pull_submissions.py:268` — `PR-002`), testing (explicit test-file mapping and `benchmarks/harness.py` shim loading to avoid stray `runs/` auto-start in `benchmarks/test_share_safety.py` — `PR-006`), KISS and `docs/architecture.md` Guiding Principles (stdlib-only preserved, privacy/redaction by default strengthened, honest reporting without silent failure), and `## Spec / documentation sync` verified against `CONTRIBUTING.md`, `.sanitize-local.toml.example`, and `benchmarks/data/README.md` (`PR-007`).

### Step R5

- Checked: Evaluated against all eight reviewer personas by reference to `.aw/system/workflows/release-review/00-run-protocol.md#Review mindset: the eight reviewer personas`:
  1. **QA / QC:** Surfaced `Path.home()` crash before `getpass.getuser()` in UID-less containers (`PR-004`), non-dict elements inside `.meta.json` `sources` (`PR-005`), extreme-float overflow before `round()` (`PR-005`), and whitespace false positives in `_HOME_PATH_RE` (`PR-003`).
  2. **Testing & regression:** Surfaced existing `_retag` monkeypatch lambda signature (`tests/test_benchmark_intake_bugs.py:615`) and `report` dict without `"errors"` (`benchmarks/test_pull_submissions.py:268`) (`PR-002`), plus `benchmarks/test_share_safety.py` `pubrun` auto-start risk when `tests/conftest.py` is absent (`PR-006`).
  3. **UI / UX:** Confirmed clear non-zero stderr diagnostics on git failure, invalid `.sanitize-*.toml`, and `_retag` failure without echoing sensitive payloads (`PR-002`, `PR-004`).
  4. **Architect:** Confirmed stdlib-only invariant preserved across `_bench/share_safety.py`, `aggregate.py`, `pull_submissions.py`, and `sanitize_paths.py`; `Rule.expand: bool` avoids regex-vs-literal coupling (`PR-004`).
  5. **Software engineer:** Surfaced Windows open-handle `os.replace` hazard (`PR-005`), `LC_ALL=C` decoding for `git -z` (`utf-8` with `surrogateescape`, `PR-004`), and `m.expand` silent `\n`/`\t` corruption on literal Windows replacement paths (`PR-004`).
  6. **Power user:** Preserved regex backreference expansion for `home-user`, `home-any`, `regex` blacklist, and `--match`/`--replace` while protecting literal/glob replacements (`PR-004`).
  7. **Complete novice:** Improved plan readability with Mermaid workflow diagram, expanded acronyms, and `path::Symbol` citations (`PR-007`).
  8. **Stakeholder:** Strengthened publish-time privacy gate and pre-commit path hygiene with zero added dependencies and full whole-Set verification (`E-05`).

### Step R6

- Checked: Evaluated decomposition of `56yej-vod44` against `steps/r6-decomposition.md` and `steps/r4-engineering.md` conceptual-density criteria.
- Assessment: `56yej-vod44` is already a bounded child plan (`Order: 9`) inside the nine-child Set `a1128-edge` (orchestrated by `16mer-gug58`, whose right-sizing contract caps each child at `<= 5` `E-*` items and `<= 8` `Scope-Paths`). Its three code-change items (`E-01`..`E-03`) total roughly 120 lines across five small, self-contained stdlib-only files (`share_safety.py`, `harness.py`, `aggregate.py`, `pull_submissions.py`, `sanitize_paths.py`) with zero coupling to core `pubrun` runtime modules. With the concrete contracts now specified in `E-01`..`E-04`, each item is executable in one focused pass without splitting into a new Set or altering `16mer-gug58`'s child table. No split recommended.

### Step R7

- Checked: Cross-plan consistency with orchestrator `20261128-a1128-edge-00-16mer-gug58-harden-edge-cases-and-failure-modes-across-pubrun.ipd.md` (`16mer-gug58`) and all eight sibling child plans (`23yug-gek29`, `50daq-yum47`, `25tut-jev33`, `87toy-yow49`, `86rav-dew58`, `51roj-mit87`, `66meb-him51`, `66jeq-rop67`).
- Verified:
  - `- Item-Dependencies:` in `56yej-vod44` matches `16mer-gug58`'s `## Child IPDs, sequence, and dependencies` row for Order 09 1:1 (`executed:23yug-gek29`, `executed:50daq-yum47`, `executed:25tut-jev33`, `executed:87toy-yow49`, `executed:86rav-dew58`, `executed:51roj-mit87`, `executed:66meb-him51`, `executed:66jeq-rop67`).
  - Zero `- Scope-Paths:` overlap between `56yej-vod44` and any of the eight sibling child plans.
  - `E-05`/`V-05` whole-Set verification commands match `16mer-gug58` (`## Cross-IPD validation`, `## Required tests / validation`) and `CONTRIBUTING.md` verbatim.
  - `56yej-vod44` stays within `16mer-gug58`'s stated child budget (`5` `E-*` items, `8` `Scope-Paths`).

### Step S5

- Checked: `## Open questions` (none), `## Deferred / out of scope (with reason)` (none), and all findings `PR-002`..`PR-007` (all Low Remediation Risk and fixed in place). No blocking or non-blocking open questions remain; three reversible design clarifications resolved from repository evidence are recorded in `### Decisions` below.

### Decisions

| ID | Question | Chosen | Alternatives considered | Basis | Reversible |
|---|---|---|---|---|---|
| D-1 | How should `benchmarks/pull_submissions.py::_retag` surface GitHub edit/comment failures to `report["errors"]` without breaking existing tests? | Keep `_retag`'s parameter signature unchanged, log a payload-free warning to `sys.stderr`, return a `list[str]` of error strings, and have `_process_issue` treat `None` as empty and append to `report.setdefault("errors", [])` while keeping the accepted/rejected entry. | (a) Add a `report=` parameter to `_retag` (breaks monkeypatch lambda in `tests/test_benchmark_intake_bugs.py:615`); (b) raise `PullError` from `_retag` (aborts `_process_issue` after `store_accepted` before `report["accepted"].append`). | `tests/test_benchmark_intake_bugs.py:612-616`, `benchmarks/test_pull_submissions.py:268`, `benchmarks/pull_submissions.py:324-335`. | yes |
| D-2 | What should `scripts/sanitize_paths.py::load_config` do when `rules.enabled` is not a list of strings (e.g. a bare string)? | Raise `ValueError` in `load_config`, caught in `main` to print an error to `sys.stderr` and exit non-zero (fail closed). | Warn and fall back to default rulesets, or coerce a bare string into a one-element list. | `.sanitize-local.toml.example:12-15` documents `enabled` as a list; `scripts/sanitize_paths.py:137` already fails closed via `TOMLDecodeError` (`ValueError` subclass) on invalid TOML. | yes |
| D-3 | How should `benchmarks/test_share_safety.py` load `harness.redact_result` without triggering `pubrun` auto-start or adding a 9th scope path? | Load `benchmarks/harness.py` via `_load_scoped("harness", _HERE / "harness.py")` (which selects `pubrun.minimal` before importing `pubrun._bench.harness`) and place `aggregate.py` tests in `benchmarks/test_pull_submissions.py`. | Import `pubrun._bench.harness` directly (auto-starts `pubrun` outside `tests/conftest.py`), or add `tests/test_benchmark_intake_bugs.py` to `- Scope-Paths:` (exceeds `16mer-gug58`'s 8-path child budget). | `benchmarks/harness.py:64-67`, `tests/conftest.py:10-12`, `16mer-gug58` line 51. | yes |

### Findings

| ID | Severity | Scope | Area | Evidence | Finding | Remediation Risk | Decision | Resolution |
|---|---|---|---|---|---|---|---|---|
| PR-002 | HIGH | IN-SCOPE | R4/D Anti-Regression & R2 Executability | `benchmarks/pull_submissions.py::_retag:254-310`, `tests/test_benchmark_intake_bugs.py:612-616`, `benchmarks/test_pull_submissions.py:268` | `E-02` did not specify how `_retag` reports failures to `report["errors"]`. Changing `_retag`'s signature breaks `test_unexpected_error_isolated_and_batch_continues`'s monkeypatch lambda, indexing `report["errors"]` directly breaks `test_process_issue_reaccepted_drops_needs_fix_without_pending`, and raising `PullError` after `store_accepted` drops the `report["accepted"]` entry. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Specified in `E-02`, `Proposed changes #2`, and `V-02` that `_retag` keeps its parameter signature, warns to `sys.stderr`, and returns `list[str]` of payload-free errors, while `_process_issue` handles `None` and appends to `report.setdefault("errors", [])` without dropping accepted/rejected entries (recommendation strength: `very strong`). |
| PR-003 | HIGH | UNDER-SCOPE | R3 Security & Privacy | `src/pubrun/_bench/share_safety.py::_HOME_PATH_RE:33-36`, `src/pubrun/_bench/share_safety.py::check_share_safe:77-115`, `schemas/benchmark.schema.json#machine:203-207`, `src/pubrun/_bench/harness.py::redact_result:732-755` | Because `schemas/benchmark.schema.json#machine` permits arbitrary sub-blocks, non-dict intermediate containers (`machine`, `machine.host`, `machine.python`, `machine.slurm`) and non-dict `machine.filesystem` bypass `check_share_safe`; matching `[^/\\\"]+` without excluding `\s` false-positives on prose like `"/home/ is unset"`; and `redact_result` lacked trivial root-needle guards (`"/"`, `"\\"`) and POSIX-slash handling for both `home` and `realpath(home)`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Updated `E-01`, `EC-65`, `EC-68`, `Proposed changes #1`, `E-04`, and `V-01` to require `[^/\\\"\s]+`, fail-closed rejection of non-dict intermediate containers and scalar `machine.filesystem` (with `dict`+`list` traversal), POSIX-slash variants for any home needle containing `"\\"`, and exclusion of `""`, `"~"`, `"/"`, `"\\"` needles (recommendation strength: `very strong`). |
| PR-004 | HIGH | IN-SCOPE | R1 References, R2 Executability & R3 Security | `scripts/sanitize_paths.py::load_config:136-146`, `scripts/sanitize_paths.py::build_rules:219-254`, `scripts/sanitize_paths.py::scan_text:279-294`, `scripts/sanitize_paths.py::main:354-414` | Five defects in `E-03`: (1) `E-03` assigned `rules["enabled"]` check to `build_rules` instead of `load_config` and omitted failure behavior; (2) `build_rules:222` calls `Path.home()` before `getpass.getuser()`, crashing in UID-less containers when `HOME` is unset; (3) skipping symlinks only on working-tree reads leaves staged git symlinks able to overwrite targets at `main:407`; (4) `m.expand` silently corrupts `\n`/`\t` in literal Windows replacement paths if not disabled per-rule; (5) `git -z` decoding needs `utf-8` with `surrogateescape` and `OSError` fail-closed handling. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Updated `E-03`, `EC-66`, `EC-67`, `Proposed changes #3`, `E-04`, and `V-03` with `load_config` `ValueError` fail-closed validation, `Path.home()` + `getpass.getuser()` guards, symlink guard at both read and `--fix` write sites, `Rule.expand: bool` with regex fallback, and `utf-8`/`surrogateescape` `-z` decoding (recommendation strength: `very strong`). |
| PR-005 | MEDIUM | IN-SCOPE | R4/A Correctness & Data Integrity | `benchmarks/pull_submissions.py::store_accepted:187-209`, `benchmarks/aggregate.py::build_rows:167-186`, `benchmarks/aggregate.py::write_csv:213-222` | `store_accepted:205` crashes with `AttributeError` if `sources` contains non-dict elements and atomic `os.replace` fails on Windows if the temp file is not closed first; `aggregate.py::write_csv` lacked its canonical 13-column header definition and `build_rows` could raise `OverflowError` on `round()` for extreme finite floats. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Updated `E-02`, `EC-69`, `EC-70`, `Proposed changes #2`, `E-04`, and `V-02` to require dict filtering in `sources`, `(ValueError, OSError)` catch, closed-temp-file `os.replace` with cleanup, canonical `_CSV_FIELDS`, and `math.isfinite` before `round()` (recommendation strength: `strong`). |
| PR-006 | MEDIUM | UNDER-SCOPE | R2 Executability & R4/E Testing | `benchmarks/test_share_safety.py:1-71`, `benchmarks/harness.py:64-67`, `tests/conftest.py:10-12`, `.sanitize-allow.toml:14-27`, `CONTRIBUTING.md:20,38,46-48` | `E-04` did not map `harness.redact_result` and `aggregate.py` tests to files, did not warn that importing `pubrun._bench.harness` directly in `benchmarks/test_share_safety.py` triggers `pubrun` auto-start (creating stray `runs/` outside `tests/conftest.py`) or to use `tmp_path` symlinks to avoid hardcoded paths/pre-commit hits, and `E-05` paraphrased the extra-suites command instead of matching `V-05`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Added explicit per-file test mapping, `_load_scoped("harness", _HERE / "harness.py")` and `tmp_path` symlink requirements in `E-04`/`Project conventions`/`V-04`, and exact five verification commands in `E-05` (recommendation strength: `very strong`). |
| PR-007 | LOW | IN-SCOPE | Check P Technical Writing Standard & R4 Doc Sync | `.aw/records/plans/pending/20261128-a1128-edge-09-56yej-vod44-harden-benchmark-intake-path-sanitizer-and-run-whole-set-ver.ipd.md:19,27-29,74-81,104-106` | Plan omitted a Mermaid diagram required by technical writing standard requirement 12, used parenthetical code references instead of Section 11.1 `path::Symbol` citations, left acronyms unexpanded on first use, and did not substantiate `## Spec / documentation sync` against `.sanitize-local.toml.example` and `benchmarks/data/README.md`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Added Mermaid `flowchart TD` under `## Goal`, converted citations to `path::Symbol`, expanded first-use acronyms, and substantiated `## Spec / documentation sync` against all three checked docs (recommendation strength: `strong`). |
