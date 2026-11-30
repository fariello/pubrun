"""Tests for EventStream: creation, throttling, close idempotency, and event format."""
import json
import logging
import sys
from pathlib import Path

from pubrun import start, annotate, phase
from pubrun.events import EventStream


class TestEventStreamCreation:

    def test_creates_jsonl_file(self):
        t = start(events={"enabled": True}, capture={"resources": {"depth": "off"}})
        annotate("Training started", epoch=1)
        with phase("Data Prep"):
            annotate(records_processed=50, msg="halfway")
        try:
            with phase("Failing Phase"):
                raise ValueError("Something broke")
        except ValueError:
            pass
        t.stop()

        events_path = t.run_dir / "events.jsonl"
        assert events_path.exists()

        lines = events_path.read_text("utf-8").strip().splitlines()
        assert len(lines) == 6

        ev0 = json.loads(lines[0])
        assert ev0["type"] == "annotation"
        assert ev0["name"] == "Training started"
        assert ev0["payload"]["epoch"] == 1

        ev1 = json.loads(lines[1])
        assert ev1["type"] == "phase_start"
        assert ev1["name"] == "Data Prep"

        ev5 = json.loads(lines[5])
        assert ev5["type"] == "phase_end"
        assert ev5["name"] == "Failing Phase"
        assert ev5["payload"]["error"] == "ValueError"


class TestEventStreamInactive:

    def test_annotate_without_events_is_silent(self, caplog):
        caplog.set_level(logging.WARNING, logger="pubrun")
        annotate("Should be silently ignored because default is ignore")
        assert "Annotation dropped" not in caplog.text


class TestEventStreamThrottling:

    def test_max_events_respected(self, tmp_path):
        config = {"events": {"enabled": True, "max_tracked_events": 5}}
        stream = EventStream(tmp_path, config=config)

        # Emit 10 regular events
        for i in range(10):
            stream.emit("metric", name=f"step_{i}", payload={"value": i})
        stream.close()

        lines = (tmp_path / "events.jsonl").read_text("utf-8").strip().splitlines()
        assert len(lines) == 5

    def test_critical_events_bypass_throttle(self, tmp_path):
        config = {"events": {"enabled": True, "max_tracked_events": 3}}
        stream = EventStream(tmp_path, config=config)

        # Fill up with regular events
        for i in range(5):
            stream.emit("metric", name=f"step_{i}")

        # Critical events should still be accepted after budget is exhausted
        stream.emit("annotation", name="important")
        stream.emit("phase_start", name="critical_phase")
        stream.emit("phase_end", name="critical_phase")
        stream.close()

        lines = (tmp_path / "events.jsonl").read_text("utf-8").strip().splitlines()
        # 3 regular + 3 critical = 6
        assert len(lines) == 6

    def test_phase_events_bypass_throttle(self, tmp_path):
        """Regression: phase_start/phase_end must bypass throttle (was broken when
        bypass set used old names phase_started/phase_ended)."""
        config = {"events": {"enabled": True, "max_tracked_events": 0}}
        stream = EventStream(tmp_path, config=config)

        # Budget is 0 — only critical events should be written
        stream.emit("metric", name="blocked")
        stream.emit("phase_start", name="training")
        stream.emit("phase_end", name="training")
        stream.close()

        lines = (tmp_path / "events.jsonl").read_text("utf-8").strip().splitlines()
        assert len(lines) == 2
        assert json.loads(lines[0])["type"] == "phase_start"
        assert json.loads(lines[1])["type"] == "phase_end"

    def test_zero_max_events(self, tmp_path):
        config = {"events": {"enabled": True, "max_tracked_events": 0}}
        stream = EventStream(tmp_path, config=config)
        stream.emit("metric", name="should_not_appear")
        # Critical events still bypass
        stream.emit("annotation", name="but_this_should")
        stream.close()

        lines = (tmp_path / "events.jsonl").read_text("utf-8").strip().splitlines()
        assert len(lines) == 1
        assert json.loads(lines[0])["name"] == "but_this_should"


class TestEventStreamClose:

    def test_close_idempotent(self, tmp_path):
        config = {"events": {"enabled": True, "max_tracked_events": 100}}
        stream = EventStream(tmp_path, config=config)
        stream.emit("metric", name="test")
        stream.close()
        assert stream._file is None
        stream.close()  # Should not crash
        assert stream._file is None
        lines = (tmp_path / "events.jsonl").read_text("utf-8").strip().splitlines()
        assert len(lines) == 1
        assert json.loads(lines[0])["name"] == "test"

    def test_emit_after_close_is_silent(self, tmp_path):
        config = {"events": {"enabled": True, "max_tracked_events": 100}}
        stream = EventStream(tmp_path, config=config)
        stream.close()
        stream.emit("metric", name="orphan")  # Should not crash
        assert stream._file is None
        assert (tmp_path / "events.jsonl").read_text("utf-8") == ""


class TestEventStreamFormat:

    def test_event_has_timestamp(self, tmp_path):
        config = {"events": {"enabled": True, "max_tracked_events": 100}}
        stream = EventStream(tmp_path, config=config)
        stream.emit("annotation", name="checkpoint")
        stream.close()

        lines = (tmp_path / "events.jsonl").read_text("utf-8").strip().splitlines()
        record = json.loads(lines[0])
        assert "timestamp_utc" in record
        assert isinstance(record["timestamp_utc"], float)

    def test_event_payload_optional(self, tmp_path):
        config = {"events": {"enabled": True, "max_tracked_events": 100}}
        stream = EventStream(tmp_path, config=config)
        stream.emit("annotation", name="no_payload")
        stream.close()

        lines = (tmp_path / "events.jsonl").read_text("utf-8").strip().splitlines()
        record = json.loads(lines[0])
        assert "payload" not in record


class TestEventStreamConstructorFailure:
    """Tests for EventStream when file creation fails."""

    def test_open_failure_sets_file_to_none(self, tmp_path, monkeypatch):
        """If open() fails during construction, _file is None."""
        import builtins
        original_open = builtins.open

        def failing_open(path, *args, **kwargs):
            if "events.jsonl" in str(path):
                raise PermissionError("read-only filesystem")
            return original_open(path, *args, **kwargs)

        monkeypatch.setattr(builtins, "open", failing_open)

        config = {"events": {"enabled": True, "max_tracked_events": 100}}
        stream = EventStream(tmp_path, config=config)
        assert stream._file is None

    def test_emit_after_open_failure_is_silent(self, tmp_path, monkeypatch):
        """emit() does not raise when _file is None (failed open)."""
        import builtins
        original_open = builtins.open

        def failing_open(path, *args, **kwargs):
            if "events.jsonl" in str(path):
                raise PermissionError("read-only filesystem")
            return original_open(path, *args, **kwargs)

        monkeypatch.setattr(builtins, "open", failing_open)

        config = {"events": {"enabled": True, "max_tracked_events": 100}}
        stream = EventStream(tmp_path, config=config)
        # Should not raise
        stream.emit("annotation", name="lost_event", payload={"key": "value"})
        stream.close()  # Also should not raise
        assert stream._file is None
        assert not (tmp_path / "events.jsonl").exists()


class TestEventStreamMigration:
    """Tests for event stream directory migration."""

    def test_migrate_directory_directly(self, tmp_path):
        dir1 = tmp_path / "dir1"
        dir1.mkdir()
        dir2 = tmp_path / "dir2"
        dir2.mkdir()

        config = {"events": {"enabled": True}}
        stream = EventStream(dir1, config=config)
        stream.emit("annotation", name="event1")

        # Migrate
        stream.migrate_directory(dir2)
        stream.emit("annotation", name="event2")
        stream.close()

        # Check dir1
        assert (dir1 / "events.jsonl").exists()
        lines1 = (dir1 / "events.jsonl").read_text().splitlines()
        assert len(lines1) == 1
        assert json.loads(lines1[0])["name"] == "event1"

        # Check dir2
        assert (dir2 / "events.jsonl").exists()
        lines2 = (dir2 / "events.jsonl").read_text().splitlines()
        assert len(lines2) == 1
        assert json.loads(lines2[0])["name"] == "event2"

    def test_tracker_merge_and_migrate(self, tmp_path, monkeypatch):
        from pubrun.tracker import Run
        dir1 = tmp_path / "dir1"
        dir2 = tmp_path / "dir2"

        monkeypatch.setattr("pathlib.Path.cwd", lambda: dir1)
        run = Run(overrides={"events": {"enabled": True}})
        run.event_stream.emit("annotation", name="before_migration")

        # Trigger directory migration via config overrides
        run._merge_and_migrate({"core": {"output_dir": str(dir2)}})
        run.event_stream.emit("annotation", name="after_migration")
        run.stop()

        # The run directory ends up in EXACTLY ONE place with both events. On POSIX the move
        # succeeds (dir2); on Windows a directory cannot be moved while a file inside it is
        # open, so migration may gracefully abort and stay in dir1 (see _merge_and_migrate,
        # which now waits for the hardware thread first to minimize this). Either way, the
        # invariant is: one events.jsonl total, containing both events, never split/lost.
        orig_events = list(dir1.rglob("events.jsonl"))
        new_events = list(dir2.rglob("events.jsonl"))
        all_events = orig_events + new_events
        assert len(all_events) == 1, f"expected exactly one events.jsonl, found {len(all_events)}"
        content = all_events[0].read_text()
        assert "before_migration" in content
        assert "after_migration" in content
        # On POSIX we additionally expect the move to have actually relocated to dir2.
        if sys.platform != "win32":
            assert len(new_events) == 1 and len(orig_events) == 0


class TestEventStreamCriticalCap:
    """Tests for critical event stream capping."""

    def test_critical_event_cap(self, tmp_path):
        config = {"events": {"enabled": True, "max_tracked_events": 1}}
        stream = EventStream(tmp_path, config=config)
        # Mock max_critical_events to a small number
        stream._max_critical_events = 3

        # Emit 5 critical events
        for i in range(5):
            stream.emit("annotation", name=f"critical_{i}")
        stream.close()

        lines = (tmp_path / "events.jsonl").read_text().splitlines()
        assert len(lines) == 3
        assert json.loads(lines[0])["name"] == "critical_0"
        assert json.loads(lines[1])["name"] == "critical_1"
        assert json.loads(lines[2])["name"] == "critical_2"

    def test_critical_event_cap_with_max_events_zero(self, tmp_path):
        """P3-R4: Verify critical event cap is correctly set to 10,000 when max_tracked_events is 0."""
        config = {"events": {"enabled": True, "max_tracked_events": 0}}
        stream = EventStream(tmp_path, config=config)
        assert stream._max_critical_events == 10000
        stream.close()


class _FakeClock:
    """Thread-safe deterministic wall and monotonic clock for phase timing tests."""

    def __init__(self, wall: float = 1_750_000_000.0, mono: float = 987654.321) -> None:
        import threading
        import time as _real_time

        self._lock = threading.Lock()
        self._real_time = _real_time
        self._wall = float(wall)
        self._mono = float(mono)

    def time(self) -> float:
        with self._lock:
            return self._wall

    def perf_counter(self) -> float:
        with self._lock:
            return self._mono

    def advance(self, seconds: float) -> None:
        with self._lock:
            self._mono += seconds
            self._wall += seconds

    def jump_wall(self, delta: float) -> None:
        with self._lock:
            self._wall += delta

    def __getattr__(self, name: str):
        return getattr(self._real_time, name)


class TestPhaseMonotonicTiming:
    """Deterministic tests for monotonic phase durations and profiler boundary exclusion."""

    def test_phase_monotonic_duration_survives_forward_and_backward_wall_jumps(
        self, tmp_path, monkeypatch
    ):
        import pytest
        import pubrun.core as core_mod
        import pubrun.events as events_mod

        clock = _FakeClock(wall=1_750_000_000.0, mono=987654.321)
        monkeypatch.setattr(core_mod, "time", clock)
        monkeypatch.setattr(events_mod, "time", clock)
        monkeypatch.setattr(Path, "cwd", lambda: tmp_path)

        t = start(events={"enabled": True}, capture={"resources": {"depth": "off"}})
        try:
            with phase("forward_jump"):
                clock.advance(0.35)
                clock.jump_wall(7200.0)

            with phase("backward_jump"):
                clock.advance(0.20)
                clock.jump_wall(-7200.0)
        finally:
            t.stop()

        raw_text = (t.run_dir / "events.jsonl").read_text("utf-8")
        assert "987654" not in raw_text
        events = [json.loads(line) for line in raw_text.strip().splitlines()]

        fwd_start = next(
            ev for ev in events if ev["type"] == "phase_start" and ev["name"] == "forward_jump"
        )
        fwd_end = next(
            ev for ev in events if ev["type"] == "phase_end" and ev["name"] == "forward_jump"
        )
        assert fwd_end["timestamp_utc"] - fwd_start["timestamp_utc"] == pytest.approx(
            7200.35, abs=1e-5
        )
        assert fwd_end["payload"]["elapsed_seconds"] == pytest.approx(0.35, abs=1e-9)
        assert fwd_end["payload"]["duration_clock"] == "monotonic"

        bwd_start = next(
            ev for ev in events if ev["type"] == "phase_start" and ev["name"] == "backward_jump"
        )
        bwd_end = next(
            ev for ev in events if ev["type"] == "phase_end" and ev["name"] == "backward_jump"
        )
        assert bwd_end["timestamp_utc"] < bwd_start["timestamp_utc"]
        assert bwd_end["payload"]["elapsed_seconds"] == pytest.approx(0.20, abs=1e-9)
        assert bwd_end["payload"]["duration_clock"] == "monotonic"

        for ev in events:
            for key in ev.get("payload", {}).keys():
                assert not key.endswith("_mono")

    def test_phase_exception_records_monotonic_duration_and_error(
        self, tmp_path, monkeypatch
    ):
        import pytest
        import pubrun.core as core_mod
        import pubrun.events as events_mod

        clock = _FakeClock(wall=1_750_000_000.0, mono=987654.321)
        monkeypatch.setattr(core_mod, "time", clock)
        monkeypatch.setattr(events_mod, "time", clock)
        monkeypatch.setattr(Path, "cwd", lambda: tmp_path)

        t = start(events={"enabled": True}, capture={"resources": {"depth": "off"}})
        try:
            with pytest.raises(RuntimeError, match="phase failure"):
                with phase("failing_phase"):
                    clock.advance(0.15)
                    clock.jump_wall(-7200.0)
                    raise RuntimeError("phase failure")
        finally:
            t.stop()

        raw_text = (t.run_dir / "events.jsonl").read_text("utf-8")
        assert "987654" not in raw_text
        events = [json.loads(line) for line in raw_text.strip().splitlines()]

        end_ev = next(
            ev for ev in events if ev["type"] == "phase_end" and ev["name"] == "failing_phase"
        )
        assert end_ev["payload"]["error"] == "RuntimeError"
        assert end_ev["payload"]["elapsed_seconds"] == pytest.approx(0.15, abs=1e-9)
        assert end_ev["payload"]["duration_clock"] == "monotonic"

    def test_phase_cprofile_excludes_profiler_startup_and_dump_stats(
        self, tmp_path, monkeypatch
    ):
        import cProfile
        import pytest
        import pubrun.core as core_mod
        import pubrun.events as events_mod

        clock = _FakeClock(wall=1_750_000_000.0, mono=987654.321)
        monkeypatch.setattr(core_mod, "time", clock)
        monkeypatch.setattr(events_mod, "time", clock)
        monkeypatch.setattr(Path, "cwd", lambda: tmp_path)

        real_enable = cProfile.Profile.enable
        real_dump_stats = cProfile.Profile.dump_stats

        def slow_enable(self, *args, **kwargs):
            clock.advance(2.0)
            return real_enable(self, *args, **kwargs)

        def slow_dump_stats(self, file):
            clock.advance(5.0)
            return real_dump_stats(self, file)

        monkeypatch.setattr(cProfile.Profile, "enable", slow_enable)
        monkeypatch.setattr(cProfile.Profile, "dump_stats", slow_dump_stats)

        t = start(
            events={"enabled": True},
            capture={
                "resources": {"depth": "off"},
                "profiling": {"enabled": True, "backend": "cprofile"},
            },
        )
        try:
            with phase("profiled_phase"):
                clock.advance(0.25)
                clock.jump_wall(-7200.0)
                _ = sum(range(100))
        finally:
            t.stop()

        raw_text = (t.run_dir / "events.jsonl").read_text("utf-8")
        assert "987654" not in raw_text
        events = [json.loads(line) for line in raw_text.strip().splitlines()]

        assert any(
            ev["type"] == "profile_saved" and ev["name"] == "profiled_phase"
            for ev in events
        )
        end_ev = next(
            ev for ev in events if ev["type"] == "phase_end" and ev["name"] == "profiled_phase"
        )
        assert end_ev["payload"]["elapsed_seconds"] == pytest.approx(0.25, abs=1e-9)
        assert end_ev["payload"]["duration_clock"] == "monotonic"


class TestEventStreamStrictEncoderFastPath:
    """Tests for E-03 (PERF-05) guarded strict-JSON fast path and sanitizer fallbacks."""

    def test_shallow_record_byte_identical_to_sanitizer_path(self, tmp_path, monkeypatch):
        import pubrun.events as events_mod
        from pubrun.writer import _sanitize_json_value

        clock = _FakeClock(wall=1_750_000_123.5, mono=1.0)
        monkeypatch.setattr(events_mod, "time", clock)

        payload = {
            "s": "hello",
            "i": 42,
            "f": 3.14159,
            "n": None,
            "bt": True,
            "bf": False,
            "flat_list": [1, "two", 3.5, None, True],
            "flat_dict": {"k": "v", "num": 7},
        }
        stream = EventStream(tmp_path, config={"events": {"enabled": True}})
        stream.emit("metric", name="shallow", payload=payload)
        stream.close()

        fast_bytes = (tmp_path / "events.jsonl").read_bytes()
        expected_record = {
            "timestamp_utc": 1_750_000_123.5,
            "type": "metric",
            "name": "shallow",
            "payload": payload,
        }
        expected_bytes = (
            json.dumps(_sanitize_json_value(expected_record), allow_nan=False) + "\n"
        ).encode("utf-8")
        assert fast_bytes == expected_bytes

    def test_nan_and_infinity_fallback_to_null(self, tmp_path):
        stream = EventStream(tmp_path, config={"events": {"enabled": True}})
        stream.emit(
            "metric",
            name="nonfinite",
            payload={
                "nan_val": float("nan"),
                "pos_inf": float("inf"),
                "neg_inf": float("-inf"),
                "ok": 1.25,
            },
        )
        stream.close()

        lines = (tmp_path / "events.jsonl").read_text("utf-8").splitlines()
        assert len(lines) == 1
        rec = json.loads(lines[0])
        assert rec["payload"] == {
            "nan_val": None,
            "pos_inf": None,
            "neg_inf": None,
            "ok": 1.25,
        }

    def test_circular_payload_logs_warning_and_is_dropped(self, tmp_path, caplog):
        stream = EventStream(tmp_path, config={"events": {"enabled": True}})
        cyc: dict = {"a": 1}
        cyc["self"] = cyc
        with caplog.at_level(logging.WARNING, logger="pubrun"):
            stream.emit("metric", name="cyc", payload=cyc)
        stream.close()

        assert (tmp_path / "events.jsonl").read_text("utf-8") == ""
        assert any("Circular reference detected" in r.getMessage() for r in caplog.records)

    def test_non_dict_payload_falls_back_cleanly(self, tmp_path):
        stream = EventStream(tmp_path, config={"events": {"enabled": True}})
        stream.emit("metric", name="list_payload", payload=[[1, float("nan")], [2, 3]])  # type: ignore[arg-type]
        stream.close()

        lines = (tmp_path / "events.jsonl").read_text("utf-8").splitlines()
        assert len(lines) == 1
        rec = json.loads(lines[0])
        assert rec["payload"] == [[1, None], [2, 3]]

    def test_deep_2000_level_payload_drops_with_warning_and_writes_zero_lines(
        self, tmp_path, caplog
    ):
        stream = EventStream(tmp_path, config={"events": {"enabled": True}})
        deep: dict = {}
        cur = deep
        for _ in range(2000):
            nxt: dict = {}
            cur["n"] = nxt
            cur = nxt

        with caplog.at_level(logging.WARNING, logger="pubrun"):
            stream.emit("metric", name="too_deep", payload=deep)
        stream.close()

        assert (tmp_path / "events.jsonl").read_text("utf-8") == ""
        assert any("not JSON-serializable" in r.getMessage() for r in caplog.records)
