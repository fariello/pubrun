# IPD: Fix file I/O provenance, filesystem symlink, and subprocess record bugs

- Date: 2026-11-30
- Kind: child
- Concern: bugs
- Scope: whole project (pubrun)
- Scope-Paths: src/pubrun/capture/file_io.py, src/pubrun/tracker.py, src/pubrun/capture/filesystem.py, src/pubrun/capture/subprocesses.py, tests/test_file_io_provenance.py, tests/test_capture_engine_bugs.py, docs/manifest.md
- Item-Dependencies: none
- Status: to-review
- Work-Kind: bug
- Priority: high
- Set: a1130-bugs
- Order: 2
- Highest E allocated: 06
- Author: OpenCode Claude Opus 5.5
- Id: c63js0

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md` (`.agents/workflows/technical-writing/technical-writing.md` in a legacy-layout install), including requirement 12 (diagrams).

## Workflow history

- 2026-12-01 to-review (aw set): status set to to-review
- 2026-11-30 /assess bugs (OpenCode Claude Opus 5.5): assessed; proposed 5 changes

## Goal

`pubrun.open()` returns a `ProvenanceFileProxy` (in `src/pubrun/capture/file_io.py`) that wraps the real file object, counts reads and writes, optionally hashes the bytes as they stream past, and appends a file provenance record to `manifest.json` `data_files` when the file is closed. `get_filesystem` (in `src/pubrun/capture/filesystem.py`) reports which mount backs the run and output directories, and `SubprocessSpy` (in `src/pubrun/capture/subprocesses.py`) records child processes. This plan fixes five defects, each reproduced at HEAD `2d7c8c3`:

1. `BUG-04` (Medium): a file opened with `pubrun.open()` and never explicitly closed leaves no provenance record. Measured: `json.load(pubrun.open(p))` and `pubrun.open(p).read()` gave 0 inputs, and an output handle still open at `stop()` gave 0 outputs; the same files in a `with` block gave 1 record each. The proxy registers only in `ProvenanceFileProxy.close`, has no `__del__`, and run finalization never looks at open proxies.
2. `BUG-05` (Low): `access_observations` is wrong in text mode and for `writelines()`. Measured on a 45-byte CRLF/UTF-8 file read fully with `read()`: `bytes_read: 36` (characters, not bytes) and `eof_reached: False`. `write("ü" * 10)` gave `bytes_written: 10` for a 20-byte file; text-mode and `"ab"` `writelines()` gave `bytes_written: 0`; `"wb"` then `seek()` then `writelines()` wrote 10 bytes and reported 4.
3. `BUG-06` (Low): with the default config, a streamed hash reports `hash_stats.hash_duration_seconds: 0.0` and adds 0 to `hashing_summary.total_hash_seconds`. Measured on 256 MiB: streamed `0.0`, fallback path `0.627392`. `_update_stream_hash` times the hasher only when `max_total_hash_seconds > 0`.
4. `BUG-07` (Low): a run directory reached through a symlink is classified on the symlink's own filesystem. Measured: `shm_link -> /dev/shm` was reported `mount_point: "/"`, `fstype: "ext4"`; `/dev/shm` directly is `tmpfs`. `_classify_path_linux` resolves paths with `posixpath.normpath(posixpath.abspath(path))`, which does not follow symlinks.
5. `BUG-08` (Low): `SubprocessSpy.get_records` returns the live record list, so a manifest serialization on one thread can iterate a record dict while another thread's `_complete_record` adds keys to it. Measured: 1 `RuntimeError: dictionary changed size during iteration` in 11908 serializations under 8 subprocess threads; the failed hardware-refresh manifest write is dropped silently.

```mermaid
flowchart TD
    O["pubrun.open() returns ProvenanceFileProxy"] --> R["read / write / writelines (E-02, E-03 fix counters and hash timing)"]
    R --> C{"How does the proxy end?"}
    C -->|"close() or with-block"| REG["_register_provenance"]
    C -->|"garbage collected while the run is active (E-01: __del__)"| REG
    C -->|"still open at run finalization (E-01: live-proxy WeakSet)"| FIN["register without closing, observation_time at_finalization"]
    REG --> M["manifest.json data_files"]
    FIN --> M
```

## Detailed Implementation Checklist (TODO)

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: write for a modest executor that cannot hold much in its head. Each E-item is one step (one concern, about one file, executable in one focused pass) and its V-item names each unit it covers with its own check; a plan stays at about 5 E-items and 8 work Scope-Paths, else split it into more child plans (guidance, `IPD-Z603`). Accepted execution states: blocked, failed, pending, performed; terminal gate demands 'performed'.

Test rule for every E-item: tests drive `pubrun.open()`, `get_filesystem`, or `SubprocessSpy` and assert on manifest records or returned values. Use the `_run_with_file_io(tmp_path, file_io_cfg, fn)` helper of `tests/test_file_io_provenance.py` for in-process runs. No test may read production source. Each test below states the value HEAD produces, so it must fail before the fix.

### Task group 1: Provenance for files that are never closed (`BUG-04`)

- [ ] E-01 Register provenance for a `ProvenanceFileProxy` that is garbage collected or still open at finalization, in `src/pubrun/capture/file_io.py` and `src/pubrun/tracker.py` (`BUG-04`), with tests in `tests/test_file_io_provenance.py`.
  - Depends on: none
  - Change 1 (`file_io.py`): add a `_provenance_registered` flag to `ProvenanceFileProxy`, set by `_register_provenance` on its first call; later calls return without appending. `close()` still closes the underlying file when the flag is already set.
  - Change 2 (`file_io.py`): add `__del__` that calls `self.close()` inside `try`/`except Exception: pass` when `_closed` is false and the run is still active (`getattr(self._run, "is_active", False)`). When the run is no longer active, `__del__` does nothing, so a late collection after the manifest was written never appends to a finished run. Guard every attribute read with `getattr` defaults, because `__del__` can run on a partly constructed proxy whose `__init__` raised.
  - Change 3 (`file_io.py`): in `ProvenanceFileProxy.__init__`, add the proxy to a per-run `weakref.WeakSet` stored as `run_instance._live_file_proxies` (create it under `_data_files_lock` on first use). Add a module function `finalize_open_proxies(run_instance)` that, for each proxy in a list copy of that set whose `_closed` and `_provenance_registered` are both false: flushes it when its role writes (best-effort), takes `FileIdentity.from_fd(fileno)` as the close identity, and calls `_register_provenance` with the record's `observation_time` set to `"at_finalization"` (an existing enum value). It never closes the user's handle. The streamed digest is not complete at that point, so the record must fall through to the existing at-close hashing path.
  - Change 4 (`tracker.py`, `Run._finalize_state` teardown step 4 "Pending deferred external file registrations"): call `finalize_open_proxies(self)` on finalization even when `_pending_file_registrations` is empty, inside its own `try`/`except` that records a `data_files` capture error like the existing call.
  - Tests to add (new class in `tests/test_file_io_provenance.py`):
    - `json.load(pubrun.open(p))` inside the run, then `gc.collect()`: `data_files.inputs` holds one record for `p`. HEAD: 0 records.
    - `fh = pubrun.open(q, "w")`, `fh.write("x" * 5)`, then stop the run without closing: `data_files.outputs` holds one record for `q` with `observation_time == "at_finalization"` and `size_bytes == 5`; after the test closes `fh`, the manifest on disk still holds exactly one record for `q`. HEAD: 0 outputs.
    - A `with pubrun.open(p) as f: f.read()` block records exactly one input (no double registration from `__del__`).
  - Expected outcome: the new tests pass, and `TestFileIoLevels`, `TestStreamingVsFallback`, and `TestMaxTrackedFilesCapAndSchema` still pass.
  - Execution state: pending

### Task group 2: Access counters and stream hash timing (`BUG-05`, `BUG-06`)

- [ ] E-02 Make text-mode and `writelines()` access counters honest in `src/pubrun/capture/file_io.py` (`BUG-05`), with tests in `tests/test_file_io_provenance.py` and the docs sync.
  - Depends on: E-01
  - Change 1: `ProvenanceFileProxy.writelines` always iterates its argument and routes each chunk through `self.write`, which already handles every mode and stream state.
  - Change 2: in text mode, count characters in new `_chars_read`/`_chars_written` counters instead of adding `len(str)` to `_bytes_read`/`_bytes_written`. The record's `access_observations` then carries `bytes_read: null` and `bytes_written: null` for a text-mode proxy, plus `chars_read` and `chars_written`. A text-mode count cannot be converted to on-disk bytes, because newline translation and the encoding change the length. Binary-mode records keep integer byte counts and gain no new keys. `access_observations` is an open object in `schemas/manifest.schema.json`, so no schema change is needed.
  - Change 3: in text mode, set `_eof_reached` with the same rules the binary branches use: an unbounded `read()`, an empty `read(n)` or `readline()` result with a non-zero size, and `readlines()` with no positive hint.
  - Change 4: update the `access_observations` row of `docs/manifest.md` ("`pubrun.open()` only: `bytes_read`, ...") to list `chars_read`/`chars_written` and say that text-mode opens report characters there and `null` byte counts. Write no em or en dashes.
  - Tests to add (class `TestProxyEdgeMethods`):
    - Write `"a\r\nü\r\n" * 3` with `newline=""` and UTF-8, then read it fully with `pubrun.open(p, "r", encoding="utf-8")` and `read()`: `eof_reached is True`, `bytes_read is None`, `chars_read` equals the length of the decoded text. HEAD: `eof_reached False`, `bytes_read` equal to the character count.
    - `pubrun.open(p, "w").writelines(["ab", "cd"])`: `chars_written == 4`, `bytes_written is None`. HEAD: `bytes_written == 0`.
    - `pubrun.open(p, "ab").writelines([b"abc", b"def"])`: `bytes_written == 6` and `write_calls == 2`. HEAD: `0` and `1`.
    - `"wb"`, `write(b"abcd")`, `seek(0, 2)`, `writelines([b"abc", b"def"])`: `bytes_written == 10`. HEAD: `4`.
  - Expected outcome: the new tests pass, and the existing binary tests `test_read1_stream_hashes_and_sets_eof` and `test_binary_readlines_hint_controls_eof` still pass.
  - Execution state: pending

- [ ] E-03 Time every streamed hash update in `ProvenanceFileProxy._update_stream_hash` (`BUG-06`), with a test in `tests/test_file_io_provenance.py`.
  - Depends on: E-02
  - Change 1: measure `self._stream_hasher.update(data)` with `time.monotonic()` and add the delta to `_stream_elapsed` in all three branches (no budget caps, byte caps only, and time cap). Keep the over-budget comparison conditional on `budget.max_total_hash_seconds > 0.0` exactly as today.
  - Test to add (class `TestStreamingHashFastPath`): at `{"level": "hash"}` with no caps, monkeypatch `pubrun.capture.file_io.time.monotonic` with a counter that advances 0.5 s per call, stream-read a 64 KiB binary file with `pubrun.open(p, "rb")` in a `while f.read(4096)` loop, and assert `hash_stats.hash_duration_seconds > 0` and `hashing_summary.total_hash_seconds == hash_stats.hash_duration_seconds`. HEAD: both `0.0`. Restore the patch before `stop()` if the finalization path needs a real clock.
  - Expected outcome: the new test and `TestHashingBudgets` pass.
  - Execution state: pending

### Task group 3: Filesystem symlinks and subprocess record snapshots (`BUG-07`, `BUG-08`)

- [ ] E-04 Classify the symlink target's filesystem in `src/pubrun/capture/filesystem.py` (`BUG-07`), with a test in `tests/test_capture_engine_bugs.py` and the docs sync.
  - Depends on: none
  - Change 1: give `_classify_path_linux` an optional `resolved: Optional[str] = None` keyword. When given, match `resolved` against the mount table; otherwise keep today's lexical `posixpath.normpath(posixpath.abspath(path))`. The returned `path` stays the caller's original string in both cases.
  - Change 2: in the POSIX loop of `get_filesystem`, pass `resolved=os.path.realpath(path)` (inside `try`/`except OSError`, falling back to no `resolved`). Every caller passes paths pubrun has already touched (the run and output dirs were just created, `tempfile.gettempdir()` has written a probe, and `report/checks.py` `_live_paths` adds the cwd, `sys.base_prefix`, and the pubrun install dir), so resolving them cannot newly block on a hung network mount.
  - Change 3: update the `<label>.mount_point` row of `docs/manifest.md` ("The mount point backing the path (longest-prefix match).") to say symlinks in the path are resolved before matching. Write no em or en dashes.
  - Test to add (class `TestFilesystemCrossPlatformFixes`, skipped on Windows): create `real = tmp_path.resolve() / "real"` and `link = tmp_path / "link"` as a symlink to it; monkeypatch `fs.sys.platform` to `"darwin"` and `fs._mac_mount_table` to return `[("/", "apfs"), (str(real), "nfs")]`, as `test_macos_case_insensitive_mount_prefix_preserves_casing` does; call `get_filesystem({}, {"run_dir": str(link)})`. Expect `mount_point == str(real)`, `fstype == "nfs"`, `is_network is True`, and `path == str(link)`. HEAD: `mount_point == "/"` and `is_network False`.
  - Expected outcome: the new test passes, and `test_posix_leading_double_slash_normalized`, `test_macos_case_insensitive_mount_prefix_preserves_casing`, and `tests/test_env_capture.py` `test_get_filesystem_classifies_local` still pass.
  - Execution state: pending

- [ ] E-05 Return a snapshot from `SubprocessSpy.get_records` in `src/pubrun/capture/subprocesses.py` (`BUG-08`), with tests in `tests/test_capture_engine_bugs.py`.
  - Depends on: none
  - Change 1: `get_records` takes `finalization_lock(cls._lock, 0.25)` and returns `[dict(r, capture_state=dict(r.get("capture_state") or {})) for r in cls._records]`. The copies share no mutable dict with `cls._records`, so `_complete_record` never mutates a dict the serializer holds. Internal code that must mutate live records (`finalize_all`, `_complete_record`) keeps using `cls._records`.
  - Tests to add (class `TestSubprocessSpyConcurrencyAndBounds`):
    - With the spy installed, start `subprocess.Popen([sys.executable, "-c", "pass"])`, take `snap = SubprocessSpy.get_records()`, then `wait()`: `snap[0]` still has `exit_code is None` and no `ended_at_utc`, while a fresh `get_records()[0]` has `exit_code == 0`. HEAD: `snap[0]` is the live dict and shows `exit_code == 0`.
    - Four threads each run `subprocess.run([sys.executable, "-c", "pass"])` in a loop for 2 seconds while the main thread loops `json.dumps(SubprocessSpy.get_records())`: no exception is raised.
  - Expected outcome: the new tests pass, and `tests/test_capture.py` and `tests/test_hook_ownership_rollback.py` (which read `get_records()`) still pass.
  - Execution state: pending

### Task group 4: Child validation

- [ ] E-06 Run the affected test files and three-platform `mypy`.
  - Depends on: E-01, E-02, E-03, E-04, E-05
  - Commands: `python -m pytest tests/test_file_io_provenance.py tests/test_capture_engine_bugs.py tests/test_capture.py tests/test_env_capture.py tests/test_hook_ownership_rollback.py -v --no-cov -p randomly`, then `mypy`, `mypy --platform win32`, and `mypy --platform darwin`.
  - Expected outcome: every command exits `0`.
  - Execution state: pending

## Project conventions discovered (Step 0)

- `pyproject.toml` sets `addopts = "-p no:randomly"`; CI runs `pytest tests/ -v -p randomly --cov=src --cov-report=term-missing --cov-fail-under=82` on Python 3.8 to 3.14 and three operating systems. Targeted commands here add `--no-cov -p randomly`.
- `finalization_lock` (in `src/pubrun/capture/signals.py`) is the bounded lock helper every finalization-path lock acquisition uses; `subprocesses.py` already imports it.
- `_register_provenance` and `finalize_pending_registrations` take `_data_files_lock` only briefly and do disk inspection outside it; E-01 must keep that pattern.
- `AGENTS.md` forbids tests that read production source. Every test here runs code and asserts on records or returned values.
- Cite code by SYMBOL (`module.function`) or by a quoted content string, with a line number only appended to one of those and never alone: an offset expires before this plan executes (advisory `IPD-C801`).

## Findings

| ID | Severity | Remediation Risk (Axis) | Persona | Symbol & Summary |
|---|---|---|---|---|
| BUG-04 | Medium | Medium (Functionality) | Data Integrity | `src/pubrun/capture/file_io.py` (`ProvenanceFileProxy.close`, no `__del__`) and `src/pubrun/tracker.py` (`Run._finalize_state` step 4): an unclosed `pubrun.open()` file leaves no provenance record. Reproduced at HEAD. |
| BUG-05 | Low | Low (Functionality) | QA Engineer | `src/pubrun/capture/file_io.py` (`ProvenanceFileProxy.read`/`readline`/`readlines`/`write`/`writelines`): text mode counts characters as bytes and never sets `eof_reached`; `writelines()` off the binary stream path counts 0 bytes. Reproduced at HEAD. |
| BUG-06 | Low | Low (Functionality) | QA Engineer | `src/pubrun/capture/file_io.py` (`ProvenanceFileProxy._update_stream_hash`): streamed hashes report 0.0 s unless `max_total_hash_seconds` is set. Reproduced at HEAD. |
| BUG-07 | Low | Medium (Functionality) | Software Engineer | `src/pubrun/capture/filesystem.py` (`_classify_path_linux`): lexical normalization ignores symlinks, so a symlinked run dir is reported on the wrong mount. Reproduced at HEAD. |
| BUG-08 | Low | Low (Complexity) | Software Engineer | `src/pubrun/capture/subprocesses.py` (`SubprocessSpy.get_records`): returns live dicts that `_complete_record` mutates during serialization. Reproduced at HEAD. |

## Proposed changes (ordered, validatable)

1. **`src/pubrun/capture/file_io.py` and `src/pubrun/tracker.py` (E-01, Remediation Risk: Medium, Functionality):** register a proxy on `__del__` while the run is active and register still-open proxies at finalization from a per-run `WeakSet`, with a once-only guard.
2. **`src/pubrun/capture/file_io.py` (E-02, Remediation Risk: Low, Functionality):** route `writelines` through `write`, count characters separately in text mode with `null` byte counts, and set `eof_reached` in text mode; update `docs/manifest.md`.
3. **`src/pubrun/capture/file_io.py` (E-03, Remediation Risk: Low, Functionality):** time every streamed hash update.
4. **`src/pubrun/capture/filesystem.py` (E-04, Remediation Risk: Medium, Functionality):** match the `os.path.realpath` of each path against the mount table; update `docs/manifest.md`.
5. **`src/pubrun/capture/subprocesses.py` (E-05, Remediation Risk: Low, Complexity):** return a locked snapshot from `get_records`.

## Deferred / out of scope (with reason)

- `CHANGELOG.md` is not edited here.
  - Carrier-Declined: the release-notes workflow drafts changelog entries from the executed changes at release time.
- Windows junctions and `subst` drives in `_classify_windows_path` are not resolved by E-04.
  - Carrier-Declined: no Windows reproduction was made, and Windows volume classification uses a separate API path.

## Scope check

- Over-scope: none. The `docs/manifest.md` edits describe fields E-02 and E-04 change.
- Under-scope: none. `tests/test_capture.py`, `tests/test_env_capture.py`, and `tests/test_hook_ownership_rollback.py` are run by E-06 but not edited.

## Required tests / validation

- `tests/test_file_io_provenance.py`: the E-01, E-02, and E-03 tests.
- `tests/test_capture_engine_bugs.py`: the E-04 and E-05 tests.
- E-06: the five-file `pytest` run, `mypy`, `mypy --platform win32`, and `mypy --platform darwin`.

## Spec / documentation sync

- `docs/manifest.md` (`access_observations` row): E-02.
- `docs/manifest.md` (`<label>.mount_point` row): E-04.
- No `.spec.md`, schema, CLI option, or config key changes; `access_observations` is an open object in `schemas/manifest.schema.json`.

## Open questions

None.

## Validation and cross-check (verify before reporting done)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'. Runtime-demonstration reachability rule: for each `V-*` item demanding the software be observed acting (such as a run, a dispatch, or a transition), as distinct from items demanding a diff, a file's content, or a test result, which are reachable by construction, name the code path that produces the observation or the sibling `E-*` that creates it, else the demand is UNDER-SCOPE.

- [ ] V-01 validates E-01
  - Required evidence: Paste the `git diff` hunks adding `__del__`, `_provenance_registered`, `_live_file_proxies`, and `finalize_open_proxies` in `src/pubrun/capture/file_io.py` and the step 4 call in `src/pubrun/tracker.py`. Paste `python -m pytest tests/test_file_io_provenance.py -v --no-cov -p randomly` output with exit code `0`, showing the three new unclosed-file tests passing by name.
  - Observed evidence:
  - Result: pending

- [ ] V-02 validates E-02
  - Required evidence: Paste the `git diff` hunks for the text-mode counters, `eof_reached`, and `writelines` in `src/pubrun/capture/file_io.py`, and for the `access_observations` row in `docs/manifest.md`. Paste `pytest` output with exit code `0`, showing the four new counter tests and the two existing binary tests named in E-02 passing.
  - Observed evidence:
  - Result: pending

- [ ] V-03 validates E-03
  - Required evidence: Paste the `git diff` hunk for `_update_stream_hash`. Paste `pytest` output with exit code `0`, showing the new stream-timing test and `TestHashingBudgets` passing.
  - Observed evidence:
  - Result: pending

- [ ] V-04 validates E-04
  - Required evidence: Paste the `git diff` hunks for `_classify_path_linux` and `get_filesystem` in `src/pubrun/capture/filesystem.py` and for the `mount_point` row in `docs/manifest.md`. Paste `pytest` output with exit code `0`, showing the new symlink test and the three existing tests named in E-04 passing.
  - Observed evidence:
  - Result: pending

- [ ] V-05 validates E-05
  - Required evidence: Paste the `git diff` hunk for `SubprocessSpy.get_records`. Paste `pytest` output with exit code `0`, showing the snapshot test and the concurrent serialization test passing by name.
  - Observed evidence:
  - Result: pending

- [ ] V-06 validates E-06
  - Required evidence: Paste the output and exit code of every E-06 command: the five-file `pytest` run (exit `0`) and each `mypy` run (`Success: no issues found`).
  - Observed evidence:
  - Result: pending

## Approval and execution gate

- Size assessment: exception
- Cohesion rationale: the plan has 6 E-items against the 5-item guidance (`IPD-Z603` advisory) and 7 Scope-Paths. Five E-items each fix one reproduced defect and the sixth is the child's validation run. Three of the defects are in `ProvenanceFileProxy` and share its test helper, and the other two are one-function fixes in capture engines tested by the same file; splitting the validation item into its own plan would add a hand-off with no change in risk.

Execution contract (applies once a human approves):
1. **Open questions gate:** All open questions are resolved (zero open questions). This plan has no prerequisite plans.
2. **Scope fence:** Declared scope is the seven paths in `- Scope-Paths:`. If another path must be edited to complete the task correctly, make the edit and justify it with `--scope-reason` at finalization, and acknowledge any declared but unmodified path with `--scope-ack`. If a planned assertion fails because the code behaves differently than this plan states, record the observed behavior in the V-item and report it rather than weakening the test.
3. **Honesty rule:** Paste the actual command output in every `V-*` `Observed evidence:` field. Never claim that tests passed without running them, and report skipped tests as skipped.
4. **Path-scoped commits:** Commit only this plan's changed files with `aw commit c63js0 -- <paths>`. Never use `git add -A`, never commit unrelated files, and never push without an explicit human request.
5. **Lifecycle transition:** After every `E-*` item is `performed`, every `V-*` item is `pass`, and `aw ipd lint --phase pre-transition` passes: in a managed lane, report the completed work and evidence so the runner finalizes the transition; in a direct execution outside a managed lane, run `aw ipd finalize c63js0`.
