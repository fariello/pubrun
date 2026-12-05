"""Regression tests for status.py cleanup, age-filter, closeout, and display bugs.

Covers BUG-01 (empty status filter widening cleanup), BUG-02 (invalid age
silently disabling the age filter), BUG-41 (crashed-run closeout schema),
BUG-60 (selection parsing), and BUG-67 (status column and directory names).
"""
import json
import re
import time
from pathlib import Path

import pytest

from pubrun.status import (
    STATUS_COMPLETED,
    STATUS_RUNNING,
    RunInfo,
    _parse_selection,
    clean_runs,
    close_out_crashed_run,
    filter_runs,
    render_short_list,
    scan_runs,
)

ANSI_RE = re.compile(r"\x1b\[[0-9;]*m")


def _make_completed(base: Path, run_id: str, age_seconds: float, script: str = "train") -> Path:
    run_dir = base / f"pubrun-{script}-20260101T000000Z-1234-{run_id}"
    run_dir.mkdir(parents=True)
    started = time.time() - age_seconds
    manifest = {
        "schema_version": "1.0",
        "run": {"run_id": run_id},
        "status": {"outcome": "completed"},
        "timing": {"started_at_utc": started, "ended_at_utc": started + 1.0, "elapsed_seconds": 1.0},
        "invocation": {"script": {"basename": f"{script}.py"}, "argv": [f"{script}.py", "--epochs=3"]},
        "signals": {"exit_code": 0},
        "host": {"hostname": "node-a"},
        "process": {"pid": 1234},
    }
    (run_dir / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    return run_dir


def _make_running(base: Path, run_id: str) -> Path:
    """A lock on a foreign host started recently is classified as running."""
    run_dir = base / f"pubrun-live-20260101T000000Z-4321-{run_id}"
    run_dir.mkdir(parents=True)
    lock = {
        "pid": 4321,
        # Inside the 48-hour window in which a foreign-host lock counts as running.
        "started_at_utc": time.time() - 3600,
        "script": "live",
        "run_id": run_id,
        "hostname": "some-other-host-that-is-not-this-one.invalid",
        "argv": [],
    }
    (run_dir / ".pubrun.lock").write_text(json.dumps(lock), encoding="utf-8")
    return run_dir


@pytest.fixture
def runs_base(tmp_path):
    base = tmp_path / "runs"
    base.mkdir()
    return base


# --------------------------------------------------------------------------
# BUG-01: status filter that normalizes to nothing must delete nothing
# --------------------------------------------------------------------------

class TestBug01EmptyStatusFilter:
    @pytest.mark.parametrize(
        "status_filter",
        ["running", ["running"], ("running",), {"running"}, "", "   ", ",,,", " , ", [], ["", " "]],
    )
    def test_empty_or_running_only_filter_deletes_nothing(self, runs_base, status_filter, capsys):
        done = _make_completed(runs_base, "done0001", age_seconds=10 * 86400)
        live = _make_running(runs_base, "live0001")
        statuses = {r.run_id: r.status for r in scan_runs(str(runs_base))}
        assert statuses == {"done0001": STATUS_COMPLETED, "live0001": STATUS_RUNNING}

        deleted = clean_runs(output_dir=str(runs_base), status_filter=status_filter, yes=True)

        assert deleted == 0
        assert done.exists()
        assert live.exists()
        assert "Nothing to clean" in capsys.readouterr().out

    def test_tuple_and_set_filters_normalize(self, runs_base):
        done = _make_completed(runs_base, "done0002", age_seconds=10)
        live = _make_running(runs_base, "live0002")
        deleted = clean_runs(output_dir=str(runs_base), status_filter=("Completed ", "running"), yes=True)
        assert deleted == 1
        assert not done.exists()
        assert live.exists()

    def test_running_never_deleted_with_mixed_filter(self, runs_base):
        done = _make_completed(runs_base, "done0003", age_seconds=10)
        live = _make_running(runs_base, "live0003")
        deleted = clean_runs(output_dir=str(runs_base), status_filter="running,completed", yes=True)
        assert deleted == 1
        assert not done.exists()
        assert live.exists()

    def test_running_never_deleted_by_default(self, runs_base):
        done = _make_completed(runs_base, "done0004", age_seconds=10)
        live = _make_running(runs_base, "live0004")
        deleted = clean_runs(output_dir=str(runs_base), yes=True)
        assert deleted == 1
        assert not done.exists()
        assert live.exists()


# --------------------------------------------------------------------------
# BUG-02: invalid age values must fail closed
# --------------------------------------------------------------------------

class TestBug02AgeFilter:
    def _runs(self, base):
        _make_completed(base, "old00001", age_seconds=2 * 3600)   # 2 hours old
        _make_completed(base, "mid00001", age_seconds=45 * 60)    # 45 minutes old
        _make_completed(base, "new00001", age_seconds=10)         # 10 seconds old
        return scan_runs(str(base))

    @pytest.mark.parametrize(
        "older_than,expected",
        [
            ("30m", {"old00001", "mid00001"}),
            ("90s", {"old00001", "mid00001"}),
            ("90m", {"old00001"}),
            ("1h", {"old00001"}),
            ("1d", set()),
            ("0", {"old00001", "mid00001", "new00001"}),
            (" 30M ", {"old00001", "mid00001"}),
        ],
    )
    def test_valid_units_filter_by_age(self, runs_base, older_than, expected):
        runs = self._runs(runs_base)
        got = {r.run_id for r in filter_runs(runs, older_than=older_than)}
        assert got == expected

    @pytest.mark.parametrize(
        "older_than", ["", "   ", "2w", "abc", "-5d", "-1", "nan", "inf", "-inf", "d", 5, 1.5],
    )
    def test_invalid_older_than_raises(self, runs_base, older_than):
        runs = self._runs(runs_base)
        with pytest.raises(ValueError):
            filter_runs(runs, older_than=older_than)

    @pytest.mark.parametrize("older_than_days", [-1.0, float("nan"), float("inf"), True, "3"])
    def test_invalid_older_than_days_raises_and_deletes_nothing(self, runs_base, older_than_days):
        dirs = [_make_completed(runs_base, "x0000001", age_seconds=10 * 86400)]
        with pytest.raises(ValueError):
            clean_runs(output_dir=str(runs_base), older_than_days=older_than_days, yes=True)
        assert all(d.exists() for d in dirs)

    def test_invalid_older_than_in_clean_deletes_nothing(self, runs_base):
        old = _make_completed(runs_base, "old00002", age_seconds=10 * 86400)
        new = _make_completed(runs_base, "new00002", age_seconds=10)
        with pytest.raises(ValueError):
            clean_runs(output_dir=str(runs_base), older_than="abc", yes=True)
        assert old.exists()
        assert new.exists()

    def test_valid_older_than_days_still_works(self, runs_base):
        old = _make_completed(runs_base, "old00003", age_seconds=3 * 86400)
        new = _make_completed(runs_base, "new00003", age_seconds=10)
        deleted = clean_runs(output_dir=str(runs_base), older_than_days=1, yes=True)
        assert deleted == 1
        assert not old.exists()
        assert new.exists()


# --------------------------------------------------------------------------
# BUG-41: crashed-run closeout manifest schema
# --------------------------------------------------------------------------

class TestBug41CrashCloseout:
    def _lock_only(self, base, lock):
        run_dir = base / f"pubrun-train-20260101T000000Z-999999-{lock['run_id']}"
        run_dir.mkdir(parents=True)
        (run_dir / ".pubrun.lock").write_text(json.dumps(lock), encoding="utf-8")
        return run_dir

    def test_fallback_hostname_is_plain_string_and_argv_full(self, runs_base):
        lock = {
            "run_id": "crash001", "pid": 999999, "started_at_utc": 1700000000.0,
            "script": "train", "hostname": "node-7",
            "argv": ["--lr=0.1", "--epochs=3"],
            "sys_argv": ["train.py", "--lr=0.1", "--epochs=3"],
        }
        run_dir = self._lock_only(runs_base, lock)
        close_out_crashed_run(run_dir, lock)

        manifest = json.loads((run_dir / "manifest.json").read_text(encoding="utf-8"))
        assert manifest["host"]["hostname"] == "node-7"
        assert manifest["invocation"]["argv"] == ["train.py", "--lr=0.1", "--epochs=3"]
        assert "argv" not in manifest["process"]
        assert not (run_dir / ".pubrun.lock").exists()

        info = RunInfo(run_dir)
        assert info.hostname == "node-7"
        assert info.args == "--lr=0.1 --epochs=3"

    def test_fallback_hostname_none_when_absent(self, runs_base):
        lock = {"run_id": "crash002", "pid": 999999, "started_at_utc": 1700000000.0}
        run_dir = self._lock_only(runs_base, lock)
        close_out_crashed_run(run_dir, lock)
        manifest = json.loads((run_dir / "manifest.json").read_text(encoding="utf-8"))
        assert manifest["host"]["hostname"] is None
        assert manifest["invocation"]["argv"] == []
        assert RunInfo(run_dir).hostname is None

    def test_legacy_lock_without_sys_argv_prepends_script(self, runs_base):
        lock = {
            "run_id": "crash003", "pid": 999999, "started_at_utc": 1700000000.0,
            "script": "train", "hostname": "node-7", "argv": ["--lr=0.1", "--epochs=3"],
        }
        run_dir = self._lock_only(runs_base, lock)
        close_out_crashed_run(run_dir, lock)
        manifest = json.loads((run_dir / "manifest.json").read_text(encoding="utf-8"))
        assert manifest["invocation"]["argv"] == ["train", "--lr=0.1", "--epochs=3"]
        assert RunInfo(run_dir).args == "--lr=0.1 --epochs=3"

    def test_legacy_lock_argv_already_starting_with_script_not_duplicated(self, runs_base):
        lock = {
            "run_id": "crash004", "pid": 999999, "started_at_utc": 1700000000.0,
            "script": "train", "argv": ["train.py", "--lr=0.1"],
        }
        run_dir = self._lock_only(runs_base, lock)
        close_out_crashed_run(run_dir, lock)
        manifest = json.loads((run_dir / "manifest.json").read_text(encoding="utf-8"))
        assert manifest["invocation"]["argv"] == ["train.py", "--lr=0.1"]

    def test_existing_manifest_host_untouched(self, runs_base):
        run_dir = runs_base / "pubrun-train-20260101T000000Z-999999-crash005"
        run_dir.mkdir()
        host = {"hostname": "orig-host", "os": "linux", "capture_state": {"status": "complete"}}
        manifest = {
            "schema_version": "1.0", "run": {"run_id": "crash005"},
            "status": {"outcome": "running"}, "timing": {"started_at_utc": 1000.0},
            "host": host,
        }
        (run_dir / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
        lock = {"run_id": "crash005", "pid": 999999, "started_at_utc": 1000.0, "hostname": "lock-host"}
        (run_dir / ".pubrun.lock").write_text(json.dumps(lock), encoding="utf-8")
        close_out_crashed_run(run_dir, lock)
        updated = json.loads((run_dir / "manifest.json").read_text(encoding="utf-8"))
        assert updated["host"] == host
        assert updated["status"]["outcome"] == "crashed"

    def test_legacy_dict_hostname_unwrapped_on_load(self, runs_base):
        run_dir = runs_base / "pubrun-train-20260101T000000Z-999999-crash006"
        run_dir.mkdir()
        manifest = {
            "run": {"run_id": "crash006"}, "status": {"outcome": "crashed"},
            "timing": {"started_at_utc": 1000.0},
            "host": {"hostname": {"representation": "plain", "value": "legacy-host"}},
            "invocation": {"argv": ["train.py"]},
        }
        (run_dir / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
        info = RunInfo(run_dir)
        assert info.hostname == "legacy-host"

    def test_legacy_unavailable_dict_hostname_becomes_none(self, runs_base):
        run_dir = runs_base / "pubrun-train-20260101T000000Z-999999-crash007"
        run_dir.mkdir()
        manifest = {
            "run": {"run_id": "crash007"}, "status": {"outcome": "crashed"},
            "host": {"hostname": {"representation": "unavailable", "value": None}},
        }
        (run_dir / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
        assert RunInfo(run_dir).hostname is None


# --------------------------------------------------------------------------
# BUG-60: selection parsing
# --------------------------------------------------------------------------

class TestBug60ParseSelection:
    def test_deduplicates_preserving_order(self):
        items = ["a", "b", "c", "d"]
        assert _parse_selection("3,1,3,1-2,2", items) == ["c", "a", "b"]

    def test_out_of_range_skipped(self):
        items = ["a", "b", "c"]
        assert _parse_selection("0,1,99,2", items) == ["a", "b"]
        assert _parse_selection("5-9", items) == []

    def test_huge_range_is_clamped_and_fast(self):
        items = ["a", "b", "c"]
        t0 = time.monotonic()
        assert _parse_selection("1-999999999", items) == ["a", "b", "c"]
        assert _parse_selection("2-999999999999999", items) == ["b", "c"]
        assert time.monotonic() - t0 < 1.0

    def test_empty_candidates(self):
        assert _parse_selection("1-5", []) == []


# --------------------------------------------------------------------------
# BUG-67: status column alignment and hyphenated script names
# --------------------------------------------------------------------------

class TestBug67Display:
    def _col_offsets(self, output):
        lines = [ANSI_RE.sub("", ln) for ln in output.splitlines()]
        header = lines[0]
        rows = [ln for ln in lines[2:] if ln.strip()][:2]
        return header, rows

    @pytest.mark.parametrize("no_color", [True, False])
    def test_exit_and_elapsed_align_with_header(self, runs_base, monkeypatch, no_color):
        if no_color:
            monkeypatch.setenv("NO_COLOR", "1")
            monkeypatch.delenv("FORCE_COLOR", raising=False)
        else:
            monkeypatch.delenv("NO_COLOR", raising=False)
            monkeypatch.setenv("FORCE_COLOR", "1")
        _make_completed(runs_base, "algn0001", age_seconds=100)
        _make_running(runs_base, "algn0002")
        runs = scan_runs(str(runs_base))
        output = render_short_list(runs)
        if not no_color:
            assert "\x1b[" in output
            assert "\x1b[2m" not in output
        else:
            assert "\x1b[" not in output
        header, rows = self._col_offsets(output)
        exit_end = header.index("EXIT") + len("EXIT")
        exit_start = header.index("EXIT")
        elapsed_start = header.index("ELAPSED")
        elapsed_end = elapsed_start + len("ELAPSED")
        status_col = header.index("STATUS")
        assert len(rows) == 2
        for row in rows:
            status_text = row[status_col:exit_start].strip()
            # Status may carry an optional leading icon glyph when color is forced
            assert any(status_text.endswith(s) for s in (STATUS_COMPLETED, STATUS_RUNNING))
            assert row[exit_start - 1] == " "
            # EXIT is right-aligned within its 4-char column
            assert row[exit_start:exit_end].strip() in ("0", "-")
            assert row[exit_end - 1] != " "
            # ELAPSED is right-aligned in an >=8-char column (header ' ELAPSED' has 1 leading space)
            assert row[exit_end:exit_end + 2] == "  "
            assert row[exit_end + 2:elapsed_end].strip() != ""
            assert row[elapsed_end - 1] != " "

    def test_non_tty_piped_status_emits_no_ansi(self, runs_base, monkeypatch):
        import sys as _sys

        monkeypatch.delenv("NO_COLOR", raising=False)
        monkeypatch.delenv("FORCE_COLOR", raising=False)
        monkeypatch.setattr(_sys.stdout, "isatty", lambda: False)
        _make_completed(runs_base, "pipe0001", age_seconds=60)
        runs = scan_runs(str(runs_base))
        output = render_short_list(runs)
        assert "\x1b[" not in output

    def test_parse_dir_name_preserves_hyphenated_script(self, runs_base):
        run_dir = runs_base / "pubrun-my-train-script-20260101T000000Z-4242-abcd1234"
        run_dir.mkdir()
        info = RunInfo(run_dir)
        assert info.script == "my-train-script"
        assert info.run_id == "abcd1234"
        assert info.pid == 4242

    def test_parse_dir_name_simple_script(self, runs_base):
        run_dir = runs_base / "pubrun-train-20260101T000000Z-4242-abcd1234"
        run_dir.mkdir()
        info = RunInfo(run_dir)
        assert info.script == "train"
        assert info.run_id == "abcd1234"


# --------------------------------------------------------------------------
# BUG-C1 & BUG-U5: _resolve_output_dir non-dict/non-string safety and $VAR expansion
# --------------------------------------------------------------------------

class TestResolveOutputDirHardening:
    def test_scan_runs_tolerates_non_dict_core_section(self, tmp_path, monkeypatch):
        monkeypatch.chdir(tmp_path)
        (tmp_path / ".pubrun.toml").write_text('core = "bad"\n', encoding="utf-8")
        default_runs = tmp_path / "runs"
        default_runs.mkdir()
        _make_completed(default_runs, "nondict1", age_seconds=10)
        runs = scan_runs()
        assert [r.run_id for r in runs] == ["nondict1"]

    def test_scan_runs_tolerates_non_string_output_dir(self, tmp_path, monkeypatch):
        monkeypatch.chdir(tmp_path)
        (tmp_path / ".pubrun.toml").write_text("[core]\noutput_dir = 123\n", encoding="utf-8")
        default_runs = tmp_path / "runs"
        default_runs.mkdir()
        _make_completed(default_runs, "badtype1", age_seconds=10)
        runs = scan_runs()
        assert [r.run_id for r in runs] == ["badtype1"]

    def test_scan_runs_expands_env_vars_in_config_and_explicit_output_dir(
        self, tmp_path, monkeypatch
    ):
        target = tmp_path / "expanded_base" / "sub"
        target.mkdir(parents=True)
        _make_completed(target, "envexp01", age_seconds=10)
        monkeypatch.setenv("PUBRUN_TEST_STATUS_BASE", str(tmp_path / "expanded_base"))

        # Explicit str and Path with $VAR
        assert [r.run_id for r in scan_runs("$PUBRUN_TEST_STATUS_BASE/sub")] == ["envexp01"]
        assert [r.run_id for r in scan_runs(Path("$PUBRUN_TEST_STATUS_BASE/sub"))] == ["envexp01"]

        # Config-derived output_dir with $VAR
        monkeypatch.chdir(tmp_path)
        (tmp_path / ".pubrun.toml").write_text(
            '[core]\noutput_dir = "$PUBRUN_TEST_STATUS_BASE/sub"\n',
            encoding="utf-8",
        )
        assert [r.run_id for r in scan_runs()] == ["envexp01"]


# --------------------------------------------------------------------------
# BUG-C3: lockless startup manifest with outcome == "running"
# --------------------------------------------------------------------------

class TestLocklessRunningManifestClassification:
    def _write_lockless_running(
        self,
        base: Path,
        run_id: str,
        *,
        pid=None,
        hostname=None,
        started_at_utc=None,
    ) -> Path:
        run_dir = base / f"pubrun-worker-20260101T000000Z-1111-{run_id}"
        run_dir.mkdir(parents=True)
        manifest = {
            "schema_version": "1.0",
            "run": {"run_id": run_id},
            "status": {"outcome": "running"},
            "timing": {"started_at_utc": started_at_utc},
            "process": {"pid": pid} if pid is not None else {},
            "host": {"hostname": hostname} if hostname is not None else {},
        }
        (run_dir / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
        return run_dir

    def test_lockless_running_manifest_dead_pid_classifies_as_crashed(self, runs_base):
        from pubrun.capture.liveness import get_hostname
        from pubrun.status import STATUS_CRASHED

        run_dir = self._write_lockless_running(
            runs_base,
            "deadpid1",
            pid=99999999,
            hostname=get_hostname(),
            started_at_utc=time.time() - 60.0,
        )
        info = RunInfo(run_dir)
        assert info.status == STATUS_CRASHED

    def test_lockless_running_manifest_missing_pid_classifies_as_crashed(self, runs_base):
        from pubrun.capture.liveness import get_hostname
        from pubrun.status import STATUS_CRASHED

        run_dir = self._write_lockless_running(
            runs_base,
            "nopid001",
            pid=None,
            hostname=get_hostname(),
            started_at_utc=time.time() - 60.0,
        )
        info = RunInfo(run_dir)
        assert info.status == STATUS_CRASHED

    def test_lockless_running_manifest_remote_hostname_classifies_as_crashed(self, runs_base):
        import os
        from pubrun.capture.liveness import get_process_start_time
        from pubrun.status import STATUS_CRASHED

        pid = os.getpid()
        started = get_process_start_time(pid) or time.time()
        run_dir = self._write_lockless_running(
            runs_base,
            "remhost1",
            pid=pid,
            hostname="remote-host-that-is-not-this-one.invalid",
            started_at_utc=started,
        )
        info = RunInfo(run_dir)
        assert info.status == STATUS_CRASHED

    def test_lockless_running_manifest_live_local_pid_classifies_as_running(self, runs_base):
        import os
        from pubrun.capture.liveness import get_hostname, get_process_start_time

        pid = os.getpid()
        started = get_process_start_time(pid) or time.time()
        run_dir = self._write_lockless_running(
            runs_base,
            "livepid1",
            pid=pid,
            hostname=get_hostname(),
            started_at_utc=started,
        )
        info = RunInfo(run_dir)
        assert info.status == STATUS_RUNNING
        assert info.elapsed is not None and info.elapsed >= 0.0


# --------------------------------------------------------------------------
# BUG-C6: find_run whitespace stripping and multi-collision recency ambiguity
# --------------------------------------------------------------------------

class TestFindRunStrippingAndMultiCollision:
    def test_find_run_strips_whitespace_for_prefix_and_substring(self, runs_base):
        from pubrun.status import find_run

        _make_completed(runs_base, "abcd9999", age_seconds=20, script="train")
        _make_completed(runs_base, "zzzz1111", age_seconds=10, script="eval")

        by_prefix = find_run(" abcd ", str(runs_base))
        assert by_prefix is not None
        assert by_prefix.run_id == "abcd9999"

        by_substr = find_run(" train ", str(runs_base))
        assert by_substr is not None
        assert by_substr.run_id == "abcd9999"

    def test_find_run_raises_ambiguous_with_all_candidates_on_multi_id_recency_collision(
        self, runs_base
    ):
        from pubrun.status import AmbiguousRunSelectorError, find_run

        # Two older runs sharing run_id="1" plus a newer run at recency index 1.
        _make_completed(runs_base, "1", age_seconds=300, script="older_a")
        _make_completed(runs_base, "1", age_seconds=200, script="older_b")
        _make_completed(runs_base, "newest99", age_seconds=10, script="newest")

        with pytest.raises(AmbiguousRunSelectorError) as exc_info:
            find_run("1", str(runs_base))

        err = exc_info.value
        assert err.by_recency is not None
        assert err.by_recency.run_id == "newest99"
        assert err.by_id is not None
        assert err.by_id.run_id == "1"
        assert len(err.candidates) == 3
        candidate_dirs = {c.run_dir.name for c in err.candidates}
        assert len(candidate_dirs) == 3


# --------------------------------------------------------------------------
# BUG-C10: _dir_size symlinks/OSError and RunInfo non-dict JSON degradation
# --------------------------------------------------------------------------

class TestDirSizeAndNonDictJsonResilience:
    def test_dir_size_skips_symlinks_and_tolerates_per_entry_oserror(
        self, tmp_path, monkeypatch
    ):
        import os
        from pubrun.status import _dir_size

        external = tmp_path / "external_big.bin"
        external.write_bytes(b"x" * 10000)

        run_dir = tmp_path / "run_sizing"
        run_dir.mkdir()
        keep = run_dir / "keep.bin"
        keep.write_bytes(b"a" * 120)
        unreadable = run_dir / "vanishing.bin"
        unreadable.write_bytes(b"b" * 50)

        symlink_created = False
        try:
            os.symlink(external, run_dir / "link_to_external.bin")
            os.symlink(tmp_path / "missing_target.bin", run_dir / "broken_link.bin")
            symlink_created = True
        except OSError:
            symlink_created = False

        # First verify symlinks are excluded (only keep + unreadable = 170 bytes).
        assert _dir_size(run_dir) == 170
        if symlink_created:
            assert (run_dir / "link_to_external.bin").is_symlink()

        # Now simulate a per-entry OSError on one file; the other file is still counted.
        orig_stat = Path.stat

        def flaky_stat(self, *args, **kwargs):
            if self.name == "vanishing.bin":
                raise OSError("entry vanished")
            return orig_stat(self, *args, **kwargs)

        monkeypatch.setattr(Path, "stat", flaky_stat)
        assert _dir_size(run_dir) == 120

    @pytest.mark.parametrize(
        "payload",
        [
            "[]",
            "null",
            '{"run": null, "status": null, "git": [], "invocation": {"script": "bad", "argv": 123}, "signals": "bad", "process": 42}',
        ],
    )
    def test_run_info_degrades_safely_on_non_dict_manifest_and_malformed_sections(
        self, runs_base, payload
    ):
        from pubrun.status import STATUS_CRASHED

        run_dir = runs_base / "pubrun-badjson-20260101T000000Z-1234-badj0001"
        run_dir.mkdir()
        (run_dir / "manifest.json").write_text(payload, encoding="utf-8")

        info = RunInfo(run_dir)
        if payload in ("[]", "null"):
            assert info.status == STATUS_CRASHED
            assert info.manifest is None
            assert info.run_id == "badj0001"
        else:
            assert info.run_id is None
            assert info.script is None
            assert info.args is None
            assert info.pid is None

    @pytest.mark.parametrize("payload", ["[]", "null"])
    def test_run_info_degrades_to_crashed_on_non_dict_lock_and_enrich_manifest(
        self, runs_base, payload
    ):
        from pubrun.status import STATUS_CRASHED

        lock_dir = runs_base / "pubrun-badlock-20260101T000000Z-1234-badl0001"
        lock_dir.mkdir()
        (lock_dir / ".pubrun.lock").write_text(payload, encoding="utf-8")
        info = RunInfo(lock_dir)
        assert info.status == STATUS_CRASHED
        assert info.lock_data is None
        assert info.run_id == "badl0001"

        enrich_dir = runs_base / "pubrun-enrich-20260101T000000Z-999999-enr00001"
        enrich_dir.mkdir()
        (enrich_dir / ".pubrun.lock").write_text(
            json.dumps({"run_id": "enr00001", "pid": 999999, "started_at_utc": 1700000000.0}),
            encoding="utf-8",
        )
        (enrich_dir / "manifest.json").write_text(payload, encoding="utf-8")
        enriched = RunInfo(enrich_dir)
        assert enriched.status == STATUS_CRASHED
        assert enriched.manifest is None


# --------------------------------------------------------------------------
# TEST-U11: close_out_crashed_run TOCTOU refusal and empty-lock fallback
# --------------------------------------------------------------------------

class TestCrashCloseoutToctouAndEmptyLockFallback:
    def test_close_out_crashed_run_refuses_live_local_pid_toctou(self, runs_base):
        import os
        from pubrun.capture.liveness import get_hostname, get_process_start_time

        pid = os.getpid()
        started = get_process_start_time(pid) or time.time()
        run_dir = runs_base / f"pubrun-live-20260101T000000Z-{pid}-toctou01"
        run_dir.mkdir()
        lock = {
            "run_id": "toctou01",
            "pid": pid,
            "started_at_utc": started,
            "hostname": get_hostname(),
        }
        (run_dir / ".pubrun.lock").write_text(json.dumps(lock), encoding="utf-8")
        startup_manifest = {
            "schema_version": "1.0",
            "run": {"run_id": "toctou01"},
            "status": {"outcome": "running"},
            "timing": {"started_at_utc": started},
        }
        (run_dir / "manifest.json").write_text(json.dumps(startup_manifest), encoding="utf-8")

        close_out_crashed_run(run_dir, lock)

        assert (run_dir / ".pubrun.lock").exists()
        after = json.loads((run_dir / "manifest.json").read_text(encoding="utf-8"))
        assert after["status"]["outcome"] == "running"

    def test_close_out_crashed_run_reconstructs_run_id_and_mtime_from_empty_lock(
        self, runs_base
    ):
        import os

        run_dir = runs_base / "pubrun-train-20260101T000000Z-999999-deadbeef"
        run_dir.mkdir()
        lock_path = run_dir / ".pubrun.lock"
        lock_path.write_text("{}", encoding="utf-8")
        fixed_mtime = 1700001234.0
        os.utime(lock_path, (fixed_mtime, fixed_mtime))

        close_out_crashed_run(run_dir, {})

        assert not lock_path.exists()
        manifest = json.loads((run_dir / "manifest.json").read_text(encoding="utf-8"))
        assert manifest["run"]["run_id"] == "deadbeef"
        assert manifest["status"]["outcome"] == "crashed"
        assert abs(manifest["timing"]["started_at_utc"] - fixed_mtime) < 2.0


# --------------------------------------------------------------------------
# IPD 86rav-dew58 (E-02): UTF-8, RunInfo field types, Unicode/huge digits,
# display_limit, timestamp/elapsed boundaries, and UTC epoch 0.0
# --------------------------------------------------------------------------

class TestStatusEdgeCaseHardening:
    def test_invalid_utf8_manifest_and_lock_degrade_cleanly(self, runs_base):
        from pubrun.status import (
            STATUS_CRASHED,
            _inspect_run_lock,
            can_safely_auto_close_crashed_run,
        )

        bad_manifest_dir = runs_base / "pubrun-badutf8m-20260101T000000Z-1234-utf8m001"
        bad_manifest_dir.mkdir()
        (bad_manifest_dir / "manifest.json").write_bytes(b"\xff\xfe\xfd")

        bad_lock_dir = runs_base / "pubrun-badutf8l-20260101T000000Z-1235-utf8l001"
        bad_lock_dir.mkdir()
        (bad_lock_dir / ".pubrun.lock").write_bytes(b"\xff\xfe\xfd")

        info_m = RunInfo(bad_manifest_dir)
        assert info_m.status == STATUS_CRASHED
        assert info_m.load_manifest() is None

        info_l = RunInfo(bad_lock_dir)
        assert info_l.status == STATUS_CRASHED

        scanned = scan_runs(str(runs_base))
        assert len(scanned) == 2

        assert can_safely_auto_close_crashed_run(bad_lock_dir, None) is False
        assert _inspect_run_lock(bad_lock_dir) == ("unreadable", None)

        # close_out_crashed_run must not raise when lock or manifest has invalid UTF-8.
        close_out_crashed_run(bad_lock_dir, {})
        assert (bad_lock_dir / "manifest.json").exists()

    def test_non_string_run_info_fields_coerced_across_operations(self, runs_base, capsys, monkeypatch):
        from pubrun.status import (
            ArrayGroup,
            find_run,
            render_verbose_list,
        )

        monkeypatch.setenv("NO_COLOR", "1")

        # Corrupt manifest with non-string run_id, git_commit, hostname, outcome
        m_dir = runs_base / "pubrun-corruptm-20260101T000000Z-1234-corrupt1"
        m_dir.mkdir()
        (m_dir / "manifest.json").write_text(
            json.dumps(
                {
                    "schema_version": "1.0",
                    "run": {"run_id": 12345, "group_id": "grp1"},
                    "status": {"outcome": ["bad"]},
                    "timing": {"started_at_utc": 1700000000.0, "elapsed_seconds": 1.0},
                    "git": {"commit": {"sha": "abc"}},
                    "host": {"hostname": 999},
                    "invocation": {"script": {"basename": "train.py"}},
                }
            ),
            encoding="utf-8",
        )

        # Corrupt lock + enrich manifest with non-string fields
        l_dir = runs_base / "pubrun-corruptl-20260101T000000Z-999999-corrupt2"
        l_dir.mkdir()
        (l_dir / ".pubrun.lock").write_text(
            json.dumps(
                {
                    "run_id": ["bad"],
                    "pid": 999999,
                    "started_at_utc": 1700000001.0,
                    "hostname": 42,
                    "git_commit": ["not-a-str"],
                    "cwd": {"dir": "/tmp"},
                    "group_id": "grp1",
                }
            ),
            encoding="utf-8",
        )
        (l_dir / "manifest.json").write_text(
            json.dumps(
                {
                    "git": {"commit": 777},
                    "host": {"hostname": {"representation": "redacted", "value": "secret"}},
                }
            ),
            encoding="utf-8",
        )

        runs = scan_runs(str(runs_base))
        assert len(runs) == 2
        by_name = {r.run_dir.name: r for r in runs}

        rm = by_name[m_dir.name]
        assert rm.run_id is None
        assert rm.git_commit is None
        assert rm.hostname is None
        assert rm.outcome == "unknown"

        rl = by_name[l_dir.name]
        assert rl.run_id is None
        assert rl.git_commit is None
        assert rl.hostname is None
        assert rl.cwd is None

        # Exercise all downstream consumers safely
        assert len(filter_runs(runs, filter_str="train")) == 1
        assert len(filter_runs(runs, not_filter_str="nope")) == 2
        assert find_run("corrupt1", str(runs_base), runs=runs) is rm
        assert "corrupt" in render_verbose_list(runs)
        assert render_short_list(runs)
        grp = ArrayGroup("group", "grp1", runs)
        assert grp.commits == []
        assert clean_runs(str(runs_base), dry_run=True) == 0
        capsys.readouterr()

    def test_unicode_superscript_and_huge_digit_selectors_and_task_ids(self, runs_base):
        from pubrun.status import find_run, sort_job_tasks

        d1 = _make_completed(runs_base, "task0001", age_seconds=100)
        d2 = _make_completed(runs_base, "task0002", age_seconds=90)
        d3 = _make_completed(runs_base, "task0003", age_seconds=80)
        d4 = _make_completed(runs_base, "task0004", age_seconds=70)

        runs = scan_runs(str(runs_base))
        big_digits = "1" * 4301

        # find_run both fast-path (runs=None) and pre-scanned (runs=runs)
        assert find_run("\u00b2", str(runs_base)) is None
        assert find_run("\u00b2", str(runs_base), runs=runs) is None
        assert find_run(big_digits, str(runs_base)) is None
        assert find_run(big_digits, str(runs_base), runs=runs) is None

        # sort_job_tasks with superscript and 4301-digit array_task_id
        by_id = {r.run_id: r for r in runs}
        by_id["task0001"].array_task_id = "10"
        by_id["task0002"].array_task_id = "2"
        by_id["task0003"].array_task_id = "\u00b2"
        by_id["task0004"].array_task_id = big_digits

        ordered = sort_job_tasks(list(by_id.values()))
        assert [r.run_id for r in ordered[:2]] == ["task0002", "task0001"]
        assert {r.run_id for r in ordered[2:]} == {"task0003", "task0004"}

    def test_render_short_list_rejects_negative_or_bool_display_limit(self, runs_base):
        _make_completed(runs_base, "lim00001", age_seconds=10)
        runs = scan_runs(str(runs_base))
        with pytest.raises(ValueError, match="non-negative integer"):
            render_short_list(runs, display_limit=-1)
        with pytest.raises(ValueError, match="non-negative integer"):
            render_short_list([], display_limit=-1)
        with pytest.raises(ValueError, match="non-negative integer"):
            render_short_list(runs, display_limit=True)

    def test_format_timestamp_and_elapsed_reject_bool_and_non_finite(self):
        from pubrun.status import _format_elapsed, _format_timestamp

        assert _format_timestamp(True) == "-"
        assert _format_timestamp(False) == "-"
        assert _format_timestamp(float("nan")) == "-"
        assert _format_timestamp(float("inf")) == "-"
        assert _format_timestamp(float("-inf")) == "-"

        assert _format_elapsed(True) == "unknown"
        assert _format_elapsed(False) == "unknown"
        assert _format_elapsed(float("inf")) == "unknown"
        assert _format_elapsed(float("-inf")) == "unknown"
        assert _format_elapsed(float("nan")) == "unknown"

    def test_utc_epoch_zero_preserved_in_summary_and_clean_runs(
        self, runs_base, monkeypatch, capsys
    ):
        from pubrun.status import _render_summary, set_display_utc

        monkeypatch.setenv("NO_COLOR", "1")
        run_dir = runs_base / "pubrun-epoch0-19700101T000000Z-1234-epoch000"
        run_dir.mkdir()
        manifest = {
            "schema_version": "1.0",
            "run": {"run_id": "epoch000"},
            "status": {"outcome": "completed"},
            "timing": {
                "started_at_utc": 0.0,
                "ended_at_utc": 1.0,
                "elapsed_seconds": 1.0,
            },
            "invocation": {"script": {"basename": "epoch.py"}},
            "signals": {"exit_code": 0},
        }
        (run_dir / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")

        runs = scan_runs(str(runs_base))
        assert len(runs) == 1
        assert runs[0].started_at_utc == 0.0

        set_display_utc(True)
        try:
            summary = _render_summary(runs, color=False)
        finally:
            set_display_utc(False)
        assert "1970-01-01 00:00Z to 1970-01-01 00:00Z" in summary

        # Verify both clean_runs candidate table and interactive confirmation table
        # preserve epoch 0.0 age (never "unknown").
        responses = iter(["1", "n"])
        monkeypatch.setattr("builtins.input", lambda _prompt="": next(responses))
        deleted = clean_runs(str(runs_base), yes=False, dry_run=False)
        assert deleted == 0
        out = capsys.readouterr().out
        assert "unknown" not in out
        assert out.count("days ago") >= 2


# --------------------------------------------------------------------------
# BUG-18: exec wrapper liveness fallback to wrapper_pid
# --------------------------------------------------------------------------

class TestBug18ExecWrapperLiveness:
    def test_exec_wrapper_alive_via_wrapper_pid_protects_status_and_closeout(
        self, runs_base, monkeypatch
    ):
        from pubrun.status import (
            STATUS_CRASHED,
            _inspect_run_lock,
            can_safely_auto_close_crashed_run,
        )

        monkeypatch.setattr("pubrun.status.get_hostname", lambda: "local-host")
        probed_pids = []

        def fake_is_same(pid, started_at, expected_script=None):
            probed_pids.append(pid)
            return pid == 8887

        monkeypatch.setattr("pubrun.status.is_same_process", fake_is_same)

        run_dir = runs_base / "pubrun-run_model.sh-20261130T000000Z-8888-wrap0001"
        run_dir.mkdir()
        lock = {
            "pid": 8888,
            "wrapper_pid": 8887,
            "exec_wrapper": True,
            "hostname": "local-host",
            "started_at_utc": time.time() - 5.0,
            "script": "run_model.sh",
            "run_id": "wrap0001",
        }
        (run_dir / ".pubrun.lock").write_text(json.dumps(lock), encoding="utf-8")

        assert RunInfo(run_dir).status == STATUS_RUNNING
        assert can_safely_auto_close_crashed_run(run_dir, lock) is False
        assert _inspect_run_lock(run_dir) == ("active_local", None)

        close_out_crashed_run(run_dir, lock)
        assert (run_dir / ".pubrun.lock").exists()
        assert not (run_dir / "manifest.json").exists()

        # Negative guard 1: lock without exec_wrapper=True stays crashed.
        non_exec_dir = runs_base / "pubrun-run_model.sh-20261130T000000Z-8888-wrap0002"
        non_exec_dir.mkdir()
        non_exec_lock = dict(lock)
        non_exec_lock["run_id"] = "wrap0002"
        del non_exec_lock["exec_wrapper"]
        (non_exec_dir / ".pubrun.lock").write_text(json.dumps(non_exec_lock), encoding="utf-8")
        assert RunInfo(non_exec_dir).status == STATUS_CRASHED

        # Negative guard 2: bool wrapper_pid=True must not probe PID 1 and stays crashed.
        probed_pids.clear()
        bool_dir = runs_base / "pubrun-run_model.sh-20261130T000000Z-8888-wrap0003"
        bool_dir.mkdir()
        bool_lock = dict(lock)
        bool_lock["run_id"] = "wrap0003"
        bool_lock["wrapper_pid"] = True
        (bool_dir / ".pubrun.lock").write_text(json.dumps(bool_lock), encoding="utf-8")
        assert RunInfo(bool_dir).status == STATUS_CRASHED
        assert 1 not in probed_pids
        assert probed_pids == [8888]


# --------------------------------------------------------------------------
# BUG-19: terminal manifest beats any lock; remote lock without start ages by mtime
# --------------------------------------------------------------------------

class TestBug19RemoteLockAndTerminalManifest:
    def test_finalized_manifest_wins_over_fresh_remote_lock_and_sidecar(
        self, runs_base, capsys
    ):
        now = time.time()
        run_dir = runs_base / "pubrun-train-20261130T000000Z-4321-remfin01"
        run_dir.mkdir()
        lock = {
            "pid": 4321,
            "hostname": "other-node.invalid",
            "started_at_utc": now - 60.0,
            "script": "train.py",
            "run_id": "remfin01",
        }
        (run_dir / ".pubrun.lock").write_text(json.dumps(lock), encoding="utf-8")
        manifest = {
            "schema_version": "1.0",
            "run": {"run_id": "remfin01"},
            "status": {"outcome": "completed"},
            "timing": {
                "started_at_utc": now - 60.0,
                "ended_at_utc": now - 10.0,
                "elapsed_seconds": 50.0,
            },
            "invocation": {"script": {"basename": "train.py"}, "argv": ["train.py"]},
            "signals": {"exit_code": 0},
            "host": {"hostname": "other-node.invalid"},
            "process": {"pid": 4321},
        }
        (run_dir / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")

        info = RunInfo(run_dir)
        assert info.status == STATUS_COMPLETED
        assert info.outcome == "completed"
        assert info.exit_code == 0

        assert (
            clean_runs(
                output_dir=str(runs_base),
                dry_run=True,
                force_remote_locks=True,
            )
            == 0
        )
        out = capsys.readouterr().out
        assert "1 run(s) eligible for removal." in out

        # Same finalized manifest beside a reconciliation sidecar with status="failed"
        # keeps STATUS_COMPLETED and reconciled is False.
        sidecar = {
            "schema_version": "1.0",
            "record_type": "pubrun-reconciliation",
            "run_id": "remfin01",
            "final": True,
            "status": "failed",
            "adapter": "slurm",
            "reason": "job_failed",
            "confidence": "high",
            "reconciled_at_utc": now,
        }
        (run_dir / "reconciliation.json").write_text(
            json.dumps(sidecar), encoding="utf-8"
        )
        info_with_sidecar = RunInfo(run_dir)
        assert info_with_sidecar.status == STATUS_COMPLETED
        assert info_with_sidecar.reconciled is False

    def test_remote_lock_without_started_at_ages_by_mtime(self, runs_base):
        import os
        from pubrun.status import STATUS_CRASHED

        run_dir = runs_base / "pubrun-train-20261130T000000Z-4321-remage01"
        run_dir.mkdir()
        lock_path = run_dir / ".pubrun.lock"
        lock = {
            "pid": 4321,
            "hostname": "other-node.invalid",
            "script": "train.py",
            "run_id": "remage01",
        }
        lock_path.write_text(json.dumps(lock), encoding="utf-8")
        old_mtime = time.time() - 400 * 86400
        os.utime(lock_path, (old_mtime, old_mtime))

        assert RunInfo(run_dir).status == STATUS_CRASHED


# --------------------------------------------------------------------------
# BUG-20: crashed-run close-out end time from latest regular artifact mtime
# --------------------------------------------------------------------------

class TestBug20CrashedCloseoutArtifactMtime:
    def test_close_out_uses_latest_artifact_mtime_instead_of_startup_lock(self, runs_base):
        import os

        t_start = 1_700_000_000.0
        run_dir = runs_base / "pubrun-train-20261130T000000Z-999999-mtime001"
        run_dir.mkdir()
        manifest_path = run_dir / "manifest.json"
        lock_path = run_dir / ".pubrun.lock"
        stdout_path = run_dir / "stdout.log"
        events_path = run_dir / "events.jsonl"

        manifest = {
            "schema_version": "1.0",
            "run": {"run_id": "mtime001"},
            "status": {"outcome": "running"},
            "timing": {"started_at_utc": t_start},
        }
        lock = {"run_id": "mtime001", "pid": 999999, "started_at_utc": t_start}
        manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
        lock_path.write_text(json.dumps(lock), encoding="utf-8")
        stdout_path.write_text("line 1\n", encoding="utf-8")
        events_path.write_text('{"type": "heartbeat"}\n', encoding="utf-8")

        os.utime(manifest_path, (t_start, t_start))
        os.utime(lock_path, (t_start, t_start))
        os.utime(stdout_path, (t_start + 600.0, t_start + 600.0))
        os.utime(events_path, (t_start + 600.0, t_start + 600.0))

        close_out_crashed_run(run_dir, lock)
        updated = json.loads(manifest_path.read_text(encoding="utf-8"))
        timing = updated["timing"]
        assert timing["ended_at_utc"] == pytest.approx(t_start + 600.0)
        assert timing["elapsed_seconds"] == pytest.approx(600.0)
        assert timing["duration_clock"] == "wall_clock_estimated"
        assert timing["elapsed_basis"] == "crashed_estimate"
