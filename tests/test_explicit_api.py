import os
import sys
import json
import pytest
from pathlib import Path
import pubrun

def test_report_and_artifact(tmp_path):
    import pubrun.tracker
    pubrun.tracker._active_run = None

    try:
        tracker = pubrun.start(console={"capture_mode": "off"})

        # Test report
        pubrun.report("eval_metrics", {"accuracy": 0.985})
        report_file = tracker.run_dir / "eval_metrics.json"
        assert report_file.exists()
        with open(report_file, "r") as f:
            data = json.load(f)
        assert data["accuracy"] == 0.985

        # Test string report
        pubrun.report("raw_text", "some plain text")
        txt_file = tracker.run_dir / "raw_text.txt"
        assert txt_file.exists()
        assert txt_file.read_text().strip() == "some plain text"

        # Test artifact
        pubrun.artifact("output.bin", b"\x00\x01\x02")
        bin_file = tracker.run_dir / "output.bin"
        assert bin_file.exists()
        assert bin_file.read_bytes() == b"\x00\x01\x02"

        # Test text artifact
        pubrun.artifact("output.txt", "hello")
        artifact_txt = tracker.run_dir / "output.txt"
        assert artifact_txt.exists()
        assert artifact_txt.read_text().strip() == "hello"

        tracker.stop()
    finally:
        pubrun.tracker._active_run = None


def test_pubrun_print(tmp_path):
    import pubrun.tracker
    pubrun.tracker._active_run = None
    try:
        tracker = pubrun.start(console={"capture_mode": "off"})

        pubrun.print("hello", "world", sep="-")

        log_file = tracker.run_dir / "stdout.log"
        assert log_file.exists()
        content = log_file.read_text()
        assert "hello-world" in content

        tracker.stop()
    finally:
        pubrun.tracker._active_run = None


def test_pubrun_open_provenance(tmp_path):
    import pubrun.tracker
    pubrun.tracker._active_run = None
    try:
        input_file = tmp_path / "dataset.txt"
        input_file.write_text("dataset content line 1\nline 2", encoding="utf-8")

        # level="hash" to exercise content hashing (the default is now "stat").
        tracker = pubrun.start(console={"capture_mode": "off"},
                               capture={"file_io": {"level": "hash"}})

        with pubrun.open(input_file, "r") as f:
            lines = f.readlines()
        assert len(lines) == 2

        output_file = tmp_path / "output_data.bin"
        with pubrun.open(output_file, "wb") as f:
            f.write(b"output data content")

        tracker.stop()

        manifest_path = tracker.run_dir / "manifest.json"
        assert manifest_path.exists()
        with open(manifest_path, "r") as f:
            manifest = json.load(f)

        assert "data_files" in manifest
        inputs = manifest["data_files"]["inputs"]
        outputs = manifest["data_files"]["outputs"]

        assert len(inputs) == 1
        assert inputs[0]["path"] == str(input_file.resolve())
        assert inputs[0]["size_bytes"] == os.path.getsize(input_file)
        import hashlib
        expected_sha = hashlib.sha256(input_file.read_bytes()).hexdigest()
        assert inputs[0]["sha256"] == expected_sha

        assert len(outputs) == 1
        assert outputs[0]["path"] == str(output_file.resolve())
        assert outputs[0]["size_bytes"] == len(b"output data content")
        expected_out_sha = hashlib.sha256(b"output data content").hexdigest()
        assert outputs[0]["sha256"] == expected_out_sha

    finally:
        pubrun.tracker._active_run = None


def test_explicit_subprocess_and_popen(tmp_path):
    import pubrun.tracker
    pubrun.tracker._active_run = None
    try:
        tracker = pubrun.start(console={"capture_mode": "off"})

        res = pubrun.subprocess.run([sys.executable, "-c", "print('explicit subprocess')"], capture_output=True, text=True)
        assert res.returncode == 0
        assert "explicit subprocess" in res.stdout

        with pubrun.popen(f"{sys.executable} -c \"print('explicit popen')\"") as pipe:
            out = pipe.read()
        assert "explicit popen" in out

        tracker.stop()

        manifest_path = tracker.run_dir / "manifest.json"
        assert manifest_path.exists()
        with open(manifest_path, "r") as f:
            manifest = json.load(f)

        subprocs = manifest.get("subprocesses", [])
        assert len(subprocs) == 2
        cmd_argvs = [s["argv"] for s in subprocs]
        assert any("explicit subprocess" in str(arg) for arg in cmd_argvs)
        assert any("explicit popen" in str(arg) for arg in cmd_argvs)

    finally:
        pubrun.tracker._active_run = None


class _FakeClock:
    """Thread-safe deterministic wall and monotonic clock for explicit API tests."""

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


def _validate_manifest_against_schema(manifest: dict) -> None:
    jsonschema = pytest.importorskip("jsonschema")
    schema_path = Path(__file__).resolve().parents[1] / "schemas" / "manifest.schema.json"
    schema = json.loads(schema_path.read_text(encoding="utf-8"))
    jsonschema.validate(manifest, schema)


def test_explicit_subprocess_run_monotonic_and_schema(tmp_path, monkeypatch):
    import subprocess as std_subprocess
    import pubrun.core as core_mod
    import pubrun.tracker as tracker_mod
    import pubrun.writer as writer_mod

    clock = _FakeClock(wall=1_750_000_000.0, mono=987654.321)
    monkeypatch.setattr(core_mod, "time", clock)
    monkeypatch.setattr(tracker_mod, "time", clock)
    monkeypatch.setattr(writer_mod, "time", clock)
    monkeypatch.setattr(Path, "cwd", lambda: tmp_path)

    tracker = pubrun.start(
        console={"capture_mode": "off"},
        capture={"hardware": {"depth": "off"}, "resources": {"depth": "off"}},
    )
    if tracker._hardware_future_done is not None:
        tracker._hardware_future_done.wait(timeout=5.0)

    real_run = core_mod._subprocess.run
    call_steps = iter([
        (0.45, -7200.0),
        (0.22, -7200.0),
        (0.11, -7200.0),
    ])

    def wrapped_run(*args, **kwargs):
        cmd = args[0] if args else kwargs.get("args")
        if isinstance(cmd, list) and cmd and cmd[0] == sys.executable:
            mono_step, wall_jump = next(call_steps)
            clock.advance(mono_step)
            clock.jump_wall(wall_jump)
        return real_run(*args, **kwargs)

    monkeypatch.setattr(core_mod._subprocess, "run", wrapped_run)
    try:
        res_ok = pubrun.subprocess.run(
            [sys.executable, "-c", "print('ok')"], capture_output=True, text=True
        )
        assert res_ok.returncode == 0

        res_nonzero = pubrun.subprocess.run(
            [sys.executable, "-c", "import sys; sys.exit(2)"], capture_output=True, text=True
        )
        assert res_nonzero.returncode == 2

        with pytest.raises(std_subprocess.CalledProcessError):
            pubrun.subprocess.run(
                [sys.executable, "-c", "import sys; sys.exit(3)"], check=True
            )
    finally:
        tracker.stop()

    raw_text = (tracker.run_dir / "manifest.json").read_text(encoding="utf-8")
    assert "987654" not in raw_text
    manifest = json.loads(raw_text)
    _validate_manifest_against_schema(manifest)

    subs = manifest["subprocesses"]
    assert len(subs) == 3

    ok_rec, nz_rec, err_rec = subs
    assert ok_rec["exit_code"] == 0
    assert ok_rec["ended_at_utc"] < ok_rec["started_at_utc"]
    assert ok_rec["elapsed_seconds"] == pytest.approx(0.45, abs=1e-9)
    assert ok_rec["duration_clock"] == "monotonic"
    assert ok_rec["capture_state"] == {"status": "complete"}

    assert nz_rec["exit_code"] == 2
    assert nz_rec["ended_at_utc"] < nz_rec["started_at_utc"]
    assert nz_rec["elapsed_seconds"] == pytest.approx(0.22, abs=1e-9)
    assert nz_rec["duration_clock"] == "monotonic"
    assert nz_rec["capture_state"] == {"status": "failed"}

    assert err_rec["exit_code"] == 3
    assert err_rec["pid"] is None
    assert err_rec["ended_at_utc"] < err_rec["started_at_utc"]
    assert err_rec["elapsed_seconds"] == pytest.approx(0.11, abs=1e-9)
    assert err_rec["duration_clock"] == "monotonic"
    assert "CalledProcessError" in err_rec["error"]
    assert err_rec["capture_state"]["status"] == "failed"
    assert "CalledProcessError" in err_rec["capture_state"]["detail"]


def test_explicit_subprocess_popen_wait_communicate_poll_timeout_and_failure(
    tmp_path, monkeypatch
):
    import subprocess as std_subprocess
    import time as real_time
    import pubrun.core as core_mod
    import pubrun.tracker as tracker_mod
    import pubrun.writer as writer_mod

    clock = _FakeClock(wall=1_750_000_000.0, mono=987654.321)
    monkeypatch.setattr(core_mod, "time", clock)
    monkeypatch.setattr(tracker_mod, "time", clock)
    monkeypatch.setattr(writer_mod, "time", clock)
    monkeypatch.setattr(Path, "cwd", lambda: tmp_path)

    tracker = pubrun.start(
        console={"capture_mode": "off"},
        capture={"hardware": {"depth": "off"}, "resources": {"depth": "off"}},
    )
    try:
        # 1. wait(timeout) raising TimeoutExpired must not log prematurely; final wait logs once.
        p_wait = pubrun.subprocess.Popen([sys.executable, "-c", "import time; time.sleep(0.5)"])
        try:
            with pytest.raises(std_subprocess.TimeoutExpired):
                p_wait.wait(timeout=0.01)
            assert len(getattr(tracker, "manual_subprocess_records", [])) == 0

            clock.advance(0.40)
            clock.jump_wall(-7200.0)
            assert p_wait.wait(timeout=10) == 0
            assert len(tracker.manual_subprocess_records) == 1
        finally:
            if p_wait.poll() is None:
                p_wait.kill()
                p_wait.wait()

        # 2. communicate(timeout) raising TimeoutExpired must not log prematurely.
        p_comm = pubrun.subprocess.Popen(
            [sys.executable, "-c", "import time; time.sleep(0.5); print('comm_done')"],
            stdout=std_subprocess.PIPE,
            text=True,
        )
        try:
            with pytest.raises(std_subprocess.TimeoutExpired):
                p_comm.communicate(timeout=0.01)
            assert len(tracker.manual_subprocess_records) == 1

            clock.advance(0.25)
            clock.jump_wall(-7200.0)
            stdout, _ = p_comm.communicate(timeout=10)
            assert "comm_done" in stdout
            assert len(tracker.manual_subprocess_records) == 2
        finally:
            if p_comm.poll() is None:
                p_comm.kill()
                p_comm.wait()

        # 3. poll() logs once when process completes.
        p_poll = pubrun.subprocess.Popen([sys.executable, "-c", "pass"])
        clock.advance(0.15)
        clock.jump_wall(-7200.0)
        deadline = real_time.monotonic() + 5.0
        rc = p_poll.poll()
        while rc is None and real_time.monotonic() < deadline:
            real_time.sleep(0.01)
            rc = p_poll.poll()
        assert rc == 0
        # Extra poll/wait calls must not duplicate the record.
        assert p_poll.poll() == 0
        assert p_poll.wait() == 0
        assert len(tracker.manual_subprocess_records) == 3

        # 4. Launch failure in Popen.__init__ records failed invocation before re-raising.
        real_popen_init = std_subprocess.Popen.__init__

        def failing_init(self, *args, **kwargs):
            clock.advance(0.08)
            clock.jump_wall(-7200.0)
            raise FileNotFoundError("missing executable")

        monkeypatch.setattr(std_subprocess.Popen, "__init__", failing_init)
        try:
            with pytest.raises(FileNotFoundError, match="missing executable"):
                pubrun.subprocess.Popen(["__missing_explicit_popen__"])
        finally:
            monkeypatch.setattr(std_subprocess.Popen, "__init__", real_popen_init)
    finally:
        tracker.stop()

    raw_text = (tracker.run_dir / "manifest.json").read_text(encoding="utf-8")
    assert "987654" not in raw_text
    manifest = json.loads(raw_text)
    _validate_manifest_against_schema(manifest)

    subs = manifest["subprocesses"]
    assert len(subs) == 4

    r_wait, r_comm, r_poll, r_fail = subs
    assert r_wait["elapsed_seconds"] == pytest.approx(0.40, abs=1e-9)
    assert r_wait["duration_clock"] == "monotonic"
    assert r_wait["ended_at_utc"] < r_wait["started_at_utc"]
    assert r_wait["capture_state"] == {"status": "complete"}
    assert isinstance(r_wait["pid"], int) and r_wait["pid"] >= 0

    assert r_comm["elapsed_seconds"] == pytest.approx(0.25, abs=1e-9)
    assert r_comm["duration_clock"] == "monotonic"
    assert r_comm["ended_at_utc"] < r_comm["started_at_utc"]
    assert r_comm["capture_state"] == {"status": "complete"}

    assert r_poll["elapsed_seconds"] == pytest.approx(0.15, abs=1e-9)
    assert r_poll["duration_clock"] == "monotonic"
    assert r_poll["ended_at_utc"] < r_poll["started_at_utc"]
    assert r_poll["capture_state"] == {"status": "complete"}

    assert r_fail["exit_code"] is None
    assert r_fail["pid"] is None
    assert r_fail["ended_at_utc"] < r_fail["started_at_utc"]
    assert r_fail["elapsed_seconds"] == pytest.approx(0.08, abs=1e-9)
    assert r_fail["duration_clock"] == "monotonic"
    assert "FileNotFoundError" in r_fail["error"]
    assert r_fail["capture_state"]["status"] == "failed"
    assert "FileNotFoundError" in r_fail["capture_state"]["detail"]


def test_explicit_popen_monotonic_and_launch_failure_schema(tmp_path, monkeypatch):
    import pubrun.core as core_mod
    import pubrun.tracker as tracker_mod
    import pubrun.writer as writer_mod

    clock = _FakeClock(wall=1_750_000_000.0, mono=987654.321)
    monkeypatch.setattr(core_mod, "time", clock)
    monkeypatch.setattr(tracker_mod, "time", clock)
    monkeypatch.setattr(writer_mod, "time", clock)
    monkeypatch.setattr(Path, "cwd", lambda: tmp_path)

    tracker = pubrun.start(
        console={"capture_mode": "off"},
        capture={"hardware": {"depth": "off"}, "resources": {"depth": "off"}},
    )
    try:
        with pubrun.popen(f"{sys.executable} -c \"print('popen_ok')\"") as pipe:
            out = pipe.read()
            assert "popen_ok" in out
            clock.advance(0.33)
            clock.jump_wall(-7200.0)

        def failing_os_popen(cmd, mode="r", bufsize=-1):
            clock.advance(0.09)
            clock.jump_wall(-7200.0)
            raise OSError("popen launch failed")

        monkeypatch.setattr(os, "popen", failing_os_popen)
        with pytest.raises(OSError, match="popen launch failed"):
            pubrun.popen("bad_popen_cmd")
    finally:
        tracker.stop()

    raw_text = (tracker.run_dir / "manifest.json").read_text(encoding="utf-8")
    assert "987654" not in raw_text
    manifest = json.loads(raw_text)
    _validate_manifest_against_schema(manifest)

    subs = manifest["subprocesses"]
    assert len(subs) == 2

    ok_rec, fail_rec = subs
    assert ok_rec["exit_code"] == 0
    assert ok_rec["ended_at_utc"] < ok_rec["started_at_utc"]
    assert ok_rec["elapsed_seconds"] == pytest.approx(0.33, abs=1e-9)
    assert ok_rec["duration_clock"] == "monotonic"
    assert ok_rec["capture_state"] == {"status": "complete"}

    assert fail_rec["exit_code"] is None
    assert fail_rec["pid"] is None
    assert fail_rec["ended_at_utc"] < fail_rec["started_at_utc"]
    assert fail_rec["elapsed_seconds"] == pytest.approx(0.09, abs=1e-9)
    assert fail_rec["duration_clock"] == "monotonic"
    assert "OSError" in fail_rec["error"]
    assert fail_rec["capture_state"]["status"] == "failed"
    assert "OSError" in fail_rec["capture_state"]["detail"]


@pytest.fixture
def active_run(monkeypatch):
    """Manage active run lifecycle and yappi class latch without patching Path.cwd."""
    import pubrun.tracker

    pubrun.tracker._active_run = None
    monkeypatch.setattr(pubrun.phase, "_yappi_active", False, raising=False)

    def _start(**kwargs):
        opts = {"console": {"capture_mode": "off"}}
        opts.update(kwargs)
        return pubrun.start(**opts)

    yield _start

    active = pubrun.tracker._active_run
    if active is not None:
        try:
            active.stop()
        except Exception:
            pass
        pubrun.tracker._active_run = None


def test_report_and_artifact_inactive_error(tmp_path, active_run):
    (tmp_path / ".pubrun.toml").write_text(
        '[events]\non_inactive_annotate = "error"\n', encoding="utf-8"
    )
    with pytest.raises(RuntimeError, match="no run is active"):
        pubrun.report("r", {"a": 1})
    with pytest.raises(RuntimeError, match="no run is active"):
        pubrun.artifact("a.txt", "x")


def test_list_report_summarizes_item_count(active_run):
    tracker = active_run()
    pubrun.report("rows", [1, 2, 3])
    tracker.stop()

    report_path = tracker.run_dir / "rows.json"
    assert report_path.exists()
    assert json.loads(report_path.read_text(encoding="utf-8")) == [1, 2, 3]

    events = [
        json.loads(line)
        for line in (tracker.run_dir / "events.jsonl").read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    report_events = [
        e for e in events if e.get("type") == "annotation" and e.get("name") == "report: rows"
    ]
    assert len(report_events) == 1
    assert report_events[0]["payload"] == {
        "filename": "rows.json",
        "summary": {"items": 3},
    }


def test_report_and_artifact_write_error_logs_warning(active_run, monkeypatch, caplog):
    import logging

    active_run()

    def _disk_full(self, *args, **kwargs):
        raise OSError("disk full")

    with caplog.at_level(logging.WARNING, logger="pubrun"):
        with monkeypatch.context() as mp:
            mp.setattr(Path, "write_text", _disk_full)
            pubrun.report("r", {"a": 1})
            pubrun.artifact("a.txt", "x")

    messages = [r.getMessage() for r in caplog.records if r.levelno == logging.WARNING]
    assert "pubrun: failed to write report 'r': disk full" in messages
    assert "pubrun: failed to write artifact 'a.txt': disk full" in messages


def test_nested_yappi_phase_is_skipped_with_warning(active_run, monkeypatch, caplog):
    import logging
    import types

    calls = []

    class _FakeStats:
        def save(self, path, type="pstat"):
            calls.append("save")
            Path(path).write_text("yappi-profile", encoding="utf-8")

    fake_yappi = types.ModuleType("yappi")
    fake_yappi.start = lambda: calls.append("start")
    fake_yappi.stop = lambda: calls.append("stop")
    fake_yappi.clear_stats = lambda: calls.append("clear")
    fake_yappi.get_func_stats = lambda: _FakeStats()
    monkeypatch.setitem(sys.modules, "yappi", fake_yappi)

    tracker = active_run(capture={"profiling": {"enabled": True, "backend": "yappi"}})
    with caplog.at_level(logging.WARNING, logger="pubrun"):
        with pubrun.phase("outer"):
            assert pubrun.phase._yappi_active is True
            with pubrun.phase("inner"):
                assert pubrun.phase._yappi_active is True

    assert pubrun.phase._yappi_active is False
    assert calls == ["start", "stop", "save", "clear"]
    assert (tracker.run_dir / "profile-outer.prof").exists()
    assert not (tracker.run_dir / "profile-inner.prof").exists()
    messages = [r.getMessage() for r in caplog.records if r.levelno == logging.WARNING]
    assert (
        "pubrun: yappi already active (nested/concurrent phase); "
        "skipping profiling for phase 'inner'"
    ) in messages


def test_yappi_import_error_warns_and_skips(active_run, monkeypatch, caplog):
    import logging

    monkeypatch.setitem(sys.modules, "yappi", None)
    tracker = active_run(capture={"profiling": {"enabled": True, "backend": "yappi"}})
    with caplog.at_level(logging.WARNING, logger="pubrun"):
        with pubrun.phase("train"):
            pass

    messages = [r.getMessage() for r in caplog.records if r.levelno == logging.WARNING]
    assert any(
        msg.startswith("pubrun: profiling backend 'yappi' unavailable:") for msg in messages
    )
    assert list(tracker.run_dir.glob("profile-*.prof")) == []


def test_unknown_backend_warns_and_skips(active_run, caplog):
    import logging

    tracker = active_run(capture={"profiling": {"enabled": True, "backend": "pyinstrument"}})
    with caplog.at_level(logging.WARNING, logger="pubrun"):
        with pubrun.phase("train"):
            pass

    messages = [r.getMessage() for r in caplog.records if r.levelno == logging.WARNING]
    assert len(messages) == 1
    assert messages[0].startswith("pubrun: profiling backend 'pyinstrument' unavailable:")
    assert "'cprofile'" in messages[0] and "'yappi'" in messages[0]
    assert list(tracker.run_dir.glob("profile-*.prof")) == []


def test_report_and_artifact_reject_blank_and_reserved_names_case_insensitively(
    active_run, caplog
):
    import logging

    # Disable background pubrun-hw hardware capture to prevent an asynchronous write_startup_manifest(is_refresh=True) overwrite of manifest.json before the equality check.
    tracker = active_run(capture={"hardware": {"depth": "off"}})
    orig_manifest = (tracker.run_dir / "manifest.json").read_text(encoding="utf-8")
    assert json.loads(orig_manifest)["hardware"]["capture_state"]["status"] == "suppressed"

    with caplog.at_level(logging.WARNING, logger="pubrun"):
        for bad_name in ("", "   ", "manifest", "MANIFEST", "config.resolved", "./manifest"):
            pubrun.report(bad_name, {"tamper": True})
        for bad_file in (
            "",
            "   ",
            "manifest.json",
            "MANIFEST.JSON",
            "config.resolved.json",
            ".pubrun.lock",
            "events.jsonl",
            "STDOUT.LOG",
            "Stderr.Log",
            "./manifest.json",
        ):
            pubrun.artifact(bad_file, "tamper")

    # Existing manifest untouched; warnings logged with expected prefixes.
    assert (tracker.run_dir / "manifest.json").read_text(encoding="utf-8") == orig_manifest
    warn_msgs = [r.getMessage() for r in caplog.records if r.levelno == logging.WARNING]
    assert any(m.startswith("pubrun: failed to write report 'manifest':") for m in warn_msgs)
    assert any(m.startswith("pubrun: failed to write report 'MANIFEST':") for m in warn_msgs)
    assert any(m.startswith("pubrun: failed to write report '':") for m in warn_msgs)
    assert any(m.startswith("pubrun: failed to write artifact 'MANIFEST.JSON':") for m in warn_msgs)
    assert any(m.startswith("pubrun: failed to write artifact 'STDOUT.LOG':") for m in warn_msgs)

    # Nested subdirectories using the same basename remain allowed.
    pubrun.report("sub/manifest", {"nested": True})
    pubrun.artifact("sub/events.jsonl", "ok\n")
    assert json.loads((tracker.run_dir / "sub" / "manifest.json").read_text(encoding="utf-8")) == {
        "nested": True
    }
    assert (tracker.run_dir / "sub" / "events.jsonl").read_text(encoding="utf-8") == "ok\n"


def test_artifact_rejects_reserved_methods_filenames_case_insensitively(
    tmp_path, caplog
):
    import logging

    run = pubrun.start(
        output_dir=str(tmp_path / "runs"),
        capture={"hardware": {"depth": "off"}},
    )
    try:
        with caplog.at_level(logging.WARNING, logger="pubrun"):
            pubrun.artifact("methods.md", "USER-A")
            pubrun.artifact("METHODS.TEX", "USER-B")
            pubrun.artifact("notes/methods.md", "USER-C")
    finally:
        pubrun.stop()

    warn_msgs = [r.getMessage() for r in caplog.records if r.levelno == logging.WARNING]
    assert any("methods.md" in m for m in warn_msgs)
    assert any("METHODS.TEX" in m for m in warn_msgs)

    methods_md = run.run_dir / "methods.md"
    assert methods_md.exists()
    assert "USER-A" not in methods_md.read_text(encoding="utf-8")

    for entry in run.run_dir.iterdir():
        if entry.is_file() and entry.name.lower() == "methods.tex":
            assert "USER-B" not in entry.read_text(encoding="utf-8")
    assert not (run.run_dir / "METHODS.TEX").exists()
    assert not (run.run_dir / "methods.tex").exists()

    assert (run.run_dir / "notes" / "methods.md").read_text(encoding="utf-8") == "USER-C"


def test_report_sanitizes_non_finite_floats_and_non_json_types(active_run, tmp_path, caplog):
    import logging

    def _reject_constant(token):
        raise AssertionError(f"Non-standard JSON constant: {token}")

    tracker = active_run()
    pubrun.report(
        "metrics_nan",
        {"loss": float("nan"), "inf": float("inf"), "dir": tmp_path},
    )
    cyc: dict = {}
    cyc["self"] = cyc
    with caplog.at_level(logging.WARNING, logger="pubrun"):
        pubrun.report("cyclic", cyc)
    tracker.stop()

    report_data = json.loads(
        (tracker.run_dir / "metrics_nan.json").read_text(encoding="utf-8"),
        parse_constant=_reject_constant,
    )
    assert report_data == {"loss": None, "inf": None, "dir": str(tmp_path)}

    events = [
        json.loads(line, parse_constant=_reject_constant)
        for line in (tracker.run_dir / "events.jsonl").read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    rep_events = [e for e in events if e.get("name") == "report: metrics_nan"]
    assert len(rep_events) == 1
    assert rep_events[0]["payload"]["summary"] == {
        "loss": None,
        "inf": None,
        "dir": str(tmp_path),
    }
    assert any("failed to write report 'cyclic'" in r.getMessage() for r in caplog.records)


def test_manual_subprocess_provenance_isolation_cap_zero_bool_and_concurrency(
    active_run, monkeypatch
):
    import subprocess as std_subprocess
    import threading
    import pubrun.core as core_mod

    # 1. cap <= 0 disables recording; bool cap falls back to 5000.
    class _FakeRun:
        def __init__(self, cap):
            self.config = {"capture": {"subprocesses": {"max_tracked_commands": cap}}}

    r_zero = _FakeRun(0)
    core_mod._append_manual_subprocess_record(r_zero, {"argv": ["a"]})
    assert r_zero.manual_subprocess_records == []

    r_neg = _FakeRun(-3)
    core_mod._append_manual_subprocess_record(r_neg, {"argv": ["a"]})
    assert r_neg.manual_subprocess_records == []

    r_bool_false = _FakeRun(False)
    core_mod._append_manual_subprocess_record(r_bool_false, {"argv": ["a"]})
    assert len(r_bool_false.manual_subprocess_records) == 1

    r_bool_true = _FakeRun(True)
    for idx in range(5):
        core_mod._append_manual_subprocess_record(r_bool_true, {"argv": [str(idx)]})
    assert len(r_bool_true.manual_subprocess_records) == 5

    # 2. Concurrent appends strictly honor cap without over-appending.
    r_conc = _FakeRun(25)
    barrier = threading.Barrier(8)

    def _worker(tid):
        barrier.wait()
        for i in range(20):
            core_mod._append_manual_subprocess_record(r_conc, {"argv": [f"{tid}-{i}"]})

    threads = [threading.Thread(target=_worker, args=(t,)) for t in range(8)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert len(r_conc.manual_subprocess_records) == 25

    # 3. Provenance errors never replace host return values or host exceptions.
    active_run(capture={"hardware": {"depth": "off"}, "resources": {"depth": "off"}})

    def _boom(*args, **kwargs):
        raise RuntimeError("provenance recorder exploded")

    monkeypatch.setattr(core_mod, "_append_manual_subprocess_record", _boom)

    res = pubrun.subprocess.run(
        [sys.executable, "-c", "print('ok')"], capture_output=True, text=True
    )
    assert res.returncode == 0
    assert "ok" in res.stdout

    with pytest.raises(std_subprocess.CalledProcessError):
        pubrun.subprocess.run([sys.executable, "-c", "import sys; sys.exit(4)"], check=True)

    proc = pubrun.subprocess.Popen([sys.executable, "-c", "pass"])
    assert proc.wait(timeout=10) == 0

    real_popen_init = std_subprocess.Popen.__init__
    monkeypatch.setattr(
        std_subprocess.Popen,
        "__init__",
        lambda self, *a, **kw: (_ for _ in ()).throw(FileNotFoundError("no binary")),
    )
    try:
        with pytest.raises(FileNotFoundError, match="no binary"):
            pubrun.subprocess.Popen(["__no_such_bin__"])
    finally:
        monkeypatch.setattr(std_subprocess.Popen, "__init__", real_popen_init)

    with pubrun.popen(f"{sys.executable} -c \"print('pipe_ok')\"") as pipe:
        assert "pipe_ok" in pipe.read()

    monkeypatch.setattr(
        os,
        "popen",
        lambda *a, **kw: (_ for _ in ()).throw(OSError("host popen failed")),
    )
    with pytest.raises(OSError, match="host popen failed"):
        pubrun.popen("bad")


def test_phase_profiling_hardening_cprofile_yappi_names_and_collisions(
    active_run, monkeypatch
):
    import cProfile
    import threading
    import types
    import pubrun.core as core_mod

    # 1. >80-char phase name hash cap and distinctness
    long_a = "stage_" + "x" * 90 + "_a"
    long_b = "stage_" + "x" * 90 + "_b"
    safe_a = core_mod._safe_phase_filename(long_a)
    safe_b = core_mod._safe_phase_filename(long_b)
    assert len(safe_a) == 80
    assert len(safe_b) == 80
    assert safe_a != safe_b
    assert safe_a[71] == "-"

    # 2. cProfile.enable failure leaves _profiler None and _active_profilers empty
    tracker = active_run(capture={"profiling": {"enabled": True, "backend": "cprofile"}})
    monkeypatch.setattr(
        cProfile.Profile,
        "enable",
        lambda self: (_ for _ in ()).throw(RuntimeError("profiler busy")),
    )
    with pubrun.phase("enable_fails") as p:
        assert p._profiler is None
        assert getattr(tracker, "_active_profilers", []) == []
    monkeypatch.undo()
    tracker.stop()

    # 3. Repeated and concurrent cProfile phases allocate collision-free filenames
    tracker2 = active_run(capture={"profiling": {"enabled": True, "backend": "cprofile"}})
    with pubrun.phase("train"):
        sum(range(100))
    with pubrun.phase("train"):
        sum(range(100))

    # Concurrent filename allocation directly under contention
    alloc_barrier = threading.Barrier(6)
    allocated = []
    alloc_lock = threading.Lock()

    def _alloc():
        alloc_barrier.wait()
        fname = core_mod._allocate_profile_filename(tracker2.run_dir, "concurrent")
        with alloc_lock:
            allocated.append(fname)

    threads = [threading.Thread(target=_alloc) for _ in range(6)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()

    assert len(set(allocated)) == 6
    assert "profile-concurrent.prof" in allocated
    assert "profile-concurrent-2.prof" in allocated

    tracker2.stop()
    assert (tracker2.run_dir / "profile-train.prof").exists()
    assert (tracker2.run_dir / "profile-train-2.prof").exists()
    events = [
        json.loads(line)
        for line in (tracker2.run_dir / "events.jsonl").read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    saved_paths = [
        e["payload"]["path"] for e in events if e.get("type") == "profile_saved"
    ]
    assert "profile-train.prof" in saved_paths
    assert "profile-train-2.prof" in saved_paths

    # 4. Yappi single-stop guard when _release_yappi_for_run runs inside an active phase
    yappi_calls = []

    class _FakeStats:
        def save(self, path, type="pstat"):
            yappi_calls.append("save")
            Path(path).write_text("yappi", encoding="utf-8")

    fake_yappi = types.ModuleType("yappi")
    fake_yappi.start = lambda: yappi_calls.append("start")
    fake_yappi.stop = lambda: yappi_calls.append("stop")
    fake_yappi.clear_stats = lambda: yappi_calls.append("clear")
    fake_yappi.get_func_stats = lambda: _FakeStats()
    monkeypatch.setitem(sys.modules, "yappi", fake_yappi)

    tracker3 = active_run(capture={"profiling": {"enabled": True, "backend": "yappi"}})
    with pubrun.phase("stopped_inside"):
        assert pubrun.phase._yappi_active is True
        assert getattr(tracker3, "_yappi_owned", False) is True
        # Simulate Run._rollback_owned_hooks releasing yappi mid-phase
        assert pubrun.phase._release_yappi_for_run(tracker3) is True
        assert pubrun.phase._release_yappi_for_run(tracker3) is False
    assert pubrun.phase._yappi_active is False
    assert getattr(tracker3, "_yappi_owned", False) is False
    assert yappi_calls.count("stop") == 1
    tracker3.stop()


def test_cached_pubrun_print_handle_reuse_migration_fork_and_no_resource_warning(
    active_run, tmp_path, capsys
):
    import gc
    import warnings

    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always", ResourceWarning)

        tracker = active_run()
        pubrun.print("line one")
        fh1 = getattr(tracker, "_print_log_file", None)
        assert fh1 is not None and not fh1.closed
        # Immediately flushed before stop()
        assert "line one" in (tracker.run_dir / "stdout.log").read_text(encoding="utf-8")

        # Second call reuses the exact same handle
        pubrun.print("line two")
        assert getattr(tracker, "_print_log_file", None) is fh1
        assert "line two" in (tracker.run_dir / "stdout.log").read_text(encoding="utf-8")

        # Fork PID mismatch skips logging to parent's stdout.log
        orig_pid = tracker.pid
        tracker.pid = orig_pid + 99999
        try:
            pubrun.print("child only")
        finally:
            tracker.pid = orig_pid
        assert "child only" not in (tracker.run_dir / "stdout.log").read_text(encoding="utf-8")

        # Directory migration closes old handle and reopens at new run_dir
        new_dir = tmp_path / "migrated_run"
        new_dir.mkdir()
        tracker.run_dir = new_dir
        pubrun.print("after migrate")
        fh2 = getattr(tracker, "_print_log_file", None)
        assert fh1.closed
        assert fh2 is not None and fh2 is not fh1
        assert "after migrate" in (new_dir / "stdout.log").read_text(encoding="utf-8")

        # tracker.stop() closes handle via writer.write_artifacts()
        tracker.stop()
        assert fh2.closed
        assert getattr(tracker, "_print_log_file", None) is None

        # Also verify pubrun.stop() closes cached handle cleanly
        tracker_b = active_run()
        pubrun.print("via pubrun.stop")
        fh_b = getattr(tracker_b, "_print_log_file", None)
        assert fh_b is not None and not fh_b.closed
        pubrun.stop()
        assert fh_b.closed
        assert getattr(tracker_b, "_print_log_file", None) is None

        gc.collect()

    capsys.readouterr()
    resource_warnings = [w for w in caught if issubclass(w.category, ResourceWarning)]
    assert resource_warnings == []


def test_core_api_ergonomics_callable_module_tracked_run_start_kwargs_and_diff(
    active_run, tmp_path, caplog
):
    import inspect
    import logging

    # 1. CallableModule docstring & signature
    assert pubrun.report.__doc__ and "pubrun.report" in pubrun.report.__doc__
    sig = inspect.signature(pubrun.report)
    assert list(sig.parameters.keys()) == ["name", "data"]

    # 2. tracked_run pass-through properties before, during, and after entry
    ctx = pubrun.tracked_run(console={"capture_mode": "off"})
    assert ctx.run_dir is None
    assert ctx.run_id is None
    assert ctx.config is None
    assert ctx.started_at_utc is None
    assert ctx.is_active is False

    with ctx as entered:
        assert entered is ctx
        assert ctx.is_active is True
        assert ctx.run_dir == ctx.run_tracker.run_dir
        assert ctx.run_id == ctx.run_tracker.run_id
        assert ctx.config == ctx.run_tracker.config
        assert ctx.started_at_utc == ctx.run_tracker.started_at_utc
    assert ctx.is_active is False
    assert ctx.run_dir is not None

    # 3. Unknown start() kwargs warn with suggestion while passing through
    caplog.clear()
    with caplog.at_level(logging.WARNING, logger="pubrun"):
        tracker = active_run(output_dr=str(tmp_path), notes={"tag": "exp1"})
    try:
        warn_msgs = [r.getMessage() for r in caplog.records if r.levelno == logging.WARNING]
        assert any("output_dr" in m and "output_dir" in m for m in warn_msgs)
        assert any("notes" in m for m in warn_msgs)
        assert tracker.config["notes"] == {"tag": "exp1"}
    finally:
        tracker.stop()

    # 4. pubrun.diff depth & show_same & actionable FileNotFoundError
    run_a = tmp_path / "run_a"
    run_b = tmp_path / "run_b"
    run_a.mkdir()
    run_b.mkdir()
    (run_a / "manifest.json").write_text(
        json.dumps(
            {
                "run": {"run_id": "aaaa1111"},
                "invocation": {"argv": ["train.py", "--lr", "0.01"]},
                "environment": {"variables": [{"name": "FOO", "value": "1"}]},
                "packages": {"records": [{"name": "pkg", "version": "1.0"}]},
            }
        ),
        encoding="utf-8",
    )
    (run_b / "manifest.json").write_text(
        json.dumps(
            {
                "run": {"run_id": "bbbb2222"},
                "invocation": {"argv": ["train.py", "--lr", "0.01"]},
                "environment": {"variables": [{"name": "FOO", "value": "2"}]},
                "packages": {"records": [{"name": "pkg", "version": "1.0"}]},
            }
        ),
        encoding="utf-8",
    )

    basic = pubrun.diff(str(run_a), str(run_b), depth="basic", show_same=True)
    assert "environment.FOO" not in basic["modified"]
    assert "invocation.argv" in basic["same"]

    standard = pubrun.diff(str(run_a), str(run_b), depth="standard", show_same=False)
    assert "environment.FOO" in standard["modified"]
    assert standard["same"] == {}

    deep = pubrun.diff(str(run_a), str(run_b), depth="deep")
    assert "run.run_id" in deep["modified"]
    assert "environment.FOO" in deep["modified"]

    with pytest.raises(ValueError, match="Invalid diff depth"):
        pubrun.diff(str(run_a), str(run_b), depth="invalid")

    with pytest.raises(FileNotFoundError, match="pubrun status"):
        pubrun.diff(str(tmp_path / "missing_run"), str(run_b))


def test_diff_accepts_pathlike_and_direct_manifest_paths(tmp_path):
    """pubrun.diff accepts os.PathLike objects and direct manifest.json paths."""
    run_a = tmp_path / "run_a"
    run_b = tmp_path / "run_b"
    run_a.mkdir()
    run_b.mkdir()
    (run_a / "manifest.json").write_text(
        json.dumps(
            {
                "run": {"run_id": "aaaa1111"},
                "invocation": {"argv": ["train.py", "--lr", "0.01"]},
                "environment": {"variables": [{"name": "FOO", "value": "1"}]},
            }
        ),
        encoding="utf-8",
    )
    (run_b / "manifest.json").write_text(
        json.dumps(
            {
                "run": {"run_id": "bbbb2222"},
                "invocation": {"argv": ["train.py", "--lr", "0.02"]},
                "environment": {"variables": [{"name": "FOO", "value": "2"}]},
            }
        ),
        encoding="utf-8",
    )

    class _CustomPathLike:
        def __init__(self, target: Path) -> None:
            self._target = target

        def __fspath__(self) -> str:
            return str(self._target)

    expected = pubrun.diff(str(run_a), str(run_b), depth="standard", show_same=True)
    via_paths = pubrun.diff(run_a, run_b, depth="standard", show_same=True)
    via_manifests = pubrun.diff(
        run_a / "manifest.json",
        run_b / "manifest.json",
        depth="standard",
        show_same=True,
    )
    via_custom = pubrun.diff(
        _CustomPathLike(run_a),
        _CustomPathLike(run_b / "manifest.json"),
        depth="standard",
        show_same=True,
    )
    assert via_paths == expected
    assert via_manifests == expected
    assert via_custom == expected
    assert "invocation.argv" in via_manifests["modified"]

    missing_manifest = tmp_path / "missing_dir" / "manifest.json"
    with pytest.raises(FileNotFoundError) as exc_info:
        pubrun.diff(missing_manifest, run_b)
    msg = str(exc_info.value)
    assert f"Missing: {missing_manifest}" in msg
    assert "manifest.json/manifest.json" not in msg
    assert "manifest.json\\manifest.json" not in msg


@pytest.mark.skipif(sys.platform == "win32", reason="POSIX signal exit semantics")
def test_explicit_popen_posix_signal_exit_codes(active_run, monkeypatch):
    """pubrun.popen decodes POSIX signal-terminated exit statuses to -signum and preserves unusual negative ints."""
    tracker = active_run(capture={"hardware": {"depth": "off"}, "resources": {"depth": "off"}})

    with pubrun.popen("kill -TERM $$") as pipe:
        pipe.read()

    with pubrun.popen("kill -9 $$") as pipe:
        pipe.read()

    # Raw waitpid signaled status (e.g. 15 -> WIFSIGNALED -> -15) and an unusual
    # negative integer without a zero low byte (e.g. -3 -> preserved verbatim).
    class _FakePipe:
        def __init__(self, status):
            self._status = status

        def read(self):
            return ""

        def close(self):
            return self._status

    with monkeypatch.context() as mp:
        mp.setattr(os, "popen", lambda cmd, mode="r", bufsize=-1: _FakePipe(15))
        with pubrun.popen("raw_waitpid_sigterm") as pipe:
            pipe.read()

        mp.setattr(os, "popen", lambda cmd, mode="r", bufsize=-1: _FakePipe(-3))
        with pubrun.popen("unusual_negative_status") as pipe:
            pipe.read()

    tracker.stop()
    manifest = json.loads((tracker.run_dir / "manifest.json").read_text(encoding="utf-8"))
    _validate_manifest_against_schema(manifest)

    subs = manifest["subprocesses"]
    assert len(subs) == 4

    assert subs[0]["exit_code"] == -15
    assert subs[0]["capture_state"] == {"status": "failed"}

    assert subs[1]["exit_code"] == -9
    assert subs[1]["capture_state"] == {"status": "failed"}

    assert subs[2]["exit_code"] == -15
    assert subs[2]["capture_state"] == {"status": "failed"}

    assert subs[3]["exit_code"] == -3
    assert subs[3]["capture_state"] == {"status": "failed"}


def test_explicit_popen_nonzero_exit_and_double_close_idempotency(active_run):
    """pubrun.popen decodes non-zero exits cleanly and treats a second close() as a no-op."""
    tracker = active_run(capture={"hardware": {"depth": "off"}, "resources": {"depth": "off"}})

    pipe = pubrun.popen(f'{sys.executable} -c "import sys; sys.exit(5)"')
    pipe.read()
    first_close = pipe.close()
    assert first_close is not None
    second_close = pipe.close()
    assert second_close is None

    tracker.stop()
    manifest = json.loads((tracker.run_dir / "manifest.json").read_text(encoding="utf-8"))
    _validate_manifest_against_schema(manifest)

    subs = manifest["subprocesses"]
    assert len(subs) == 1
    assert subs[0]["exit_code"] == 5
    assert subs[0]["capture_state"] == {"status": "failed"}


def test_pubrun_print_timestamped_multiline_oserror_recovery_and_concurrency(
    active_run, monkeypatch, caplog, capsys
):
    """pubrun.print timestamps multiline output directly, recovers after write OSError, and handles threads."""
    import builtins
    import logging
    import re
    import threading
    import pubrun.core as core_mod

    ts_re = re.compile(r"^\[\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\.\d{3}Z\] ")

    # 1. Timestamped multi-line output directly through core.py's timestamping branch.
    tracker = active_run(
        console={"capture_mode": "standard", "non_tty_mode": "off"},
        capture={"hardware": {"depth": "off"}, "resources": {"depth": "off"}},
    )
    assert core_mod._should_log_pubrun_print(tracker, None) is True

    pubrun.print("line-one\nline-two")
    pubrun.print("no-trailing-nl", end="")

    log_path = tracker.run_dir / "stdout.log"
    lines = log_path.read_text(encoding="utf-8").splitlines()
    assert len(lines) == 3
    assert ts_re.match(lines[0]) and lines[0].endswith("] line-one")
    assert ts_re.match(lines[1]) and lines[1].endswith("] line-two")
    assert ts_re.match(lines[2]) and lines[2].endswith("] no-trailing-nl")

    tracker.stop()

    # 2. Simulated write OSError logs warning, clears cached handle, and recovers cleanly.
    tracker_err = active_run(
        console={"capture_mode": "off"},
        capture={"hardware": {"depth": "off"}, "resources": {"depth": "off"}},
    )
    orig_open = builtins.open
    open_calls = []

    class _FailOnceHandle:
        def __init__(self, real_fh):
            self._real_fh = real_fh
            self.closed = False

        def write(self, data):
            raise OSError("simulated disk write failure")

        def flush(self):
            return self._real_fh.flush()

        def close(self):
            self.closed = True
            return self._real_fh.close()

    wrapped_handles = []

    def _intercept_open(file, *args, **kwargs):
        fh = orig_open(file, *args, **kwargs)
        if Path(str(file)) == tracker_err.run_dir / "stdout.log":
            open_calls.append(len(open_calls) + 1)
            if len(open_calls) == 1:
                wrapped = _FailOnceHandle(fh)
                wrapped_handles.append(wrapped)
                return wrapped
        return fh

    caplog.clear()
    with caplog.at_level(logging.WARNING, logger="pubrun"):
        with monkeypatch.context() as mp:
            mp.setattr(builtins, "open", _intercept_open)
            pubrun.print("fails-first-write")
            assert len(wrapped_handles) == 1
            assert wrapped_handles[0].closed is True
            assert getattr(tracker_err, "_print_log_file", None) is None
            pubrun.print("recovered-second-write")

    warn_msgs = [r.getMessage() for r in caplog.records if r.levelno == logging.WARNING]
    assert any("pubrun.print: failed to write to stdout.log:" in m and "simulated disk write failure" in m for m in warn_msgs)
    assert len(open_calls) == 2
    err_log_text = (tracker_err.run_dir / "stdout.log").read_text(encoding="utf-8")
    assert "fails-first-write" not in err_log_text
    assert "recovered-second-write" in err_log_text
    tracker_err.stop()

    # 3. Concurrent multi-threaded pubrun.print calls lose zero messages and raise no errors.
    tracker_mt = active_run(
        console={"capture_mode": "standard", "non_tty_mode": "off"},
        capture={"hardware": {"depth": "off"}, "resources": {"depth": "off"}},
    )
    num_threads = 6
    msgs_per_thread = 10
    barrier = threading.Barrier(num_threads)
    thread_errors = []

    def _print_worker(tid):
        try:
            barrier.wait(timeout=5.0)
            for idx in range(msgs_per_thread):
                pubrun.print(f"mt-worker-{tid}-item-{idx}")
        except Exception as exc:
            thread_errors.append(exc)

    threads = [threading.Thread(target=_print_worker, args=(tid,)) for tid in range(num_threads)]
    for t in threads:
        t.start()
    for t in threads:
        t.join(timeout=10.0)
    assert thread_errors == []

    tracker_mt.stop()
    mt_lines = (tracker_mt.run_dir / "stdout.log").read_text(encoding="utf-8").splitlines()
    assert len(mt_lines) == num_threads * msgs_per_thread
    for line in mt_lines:
        assert ts_re.match(line)
    expected_tokens = {
        f"mt-worker-{tid}-item-{idx}"
        for tid in range(num_threads)
        for idx in range(msgs_per_thread)
    }
    observed_tokens = {line.split("] ", 1)[1] for line in mt_lines}
    assert observed_tokens == expected_tokens
    capsys.readouterr()


def test_phase_profile_save_oserror_unlinks_sentinel_and_skips_event(active_run, monkeypatch):
    """Failing cProfile.dump_stats and yappi save() unlink the 0-byte sentinel and emit no profile_saved event."""
    import cProfile
    import types

    # 1. cProfile.Profile.dump_stats raising OSError
    tracker_cp = active_run(
        capture={
            "profiling": {"enabled": True, "backend": "cprofile"},
            "hardware": {"depth": "off"},
            "resources": {"depth": "off"},
        }
    )

    def _fail_dump_stats(self, filename):
        raise OSError("cprofile disk full")

    with monkeypatch.context() as mp:
        mp.setattr(cProfile.Profile, "dump_stats", _fail_dump_stats)
        with pubrun.phase("cprof_fail"):
            sum(range(50))

    assert getattr(tracker_cp, "_active_profilers", []) == []
    assert list(tracker_cp.run_dir.glob("profile-*.prof")) == []
    tracker_cp.stop()

    cp_events = [
        json.loads(line)
        for line in (tracker_cp.run_dir / "events.jsonl").read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    assert not any(e.get("type") == "profile_saved" for e in cp_events)
    assert any(e.get("type") == "phase_end" and e.get("name") == "cprof_fail" for e in cp_events)

    # 2. Fake yappi stats.save() raising OSError
    yappi_calls = []

    class _FailingYappiStats:
        def save(self, path, type="pstat"):
            yappi_calls.append("save")
            raise OSError("yappi disk full")

    fake_yappi = types.ModuleType("yappi")
    fake_yappi.start = lambda: yappi_calls.append("start")
    fake_yappi.stop = lambda: yappi_calls.append("stop")
    fake_yappi.clear_stats = lambda: yappi_calls.append("clear")
    fake_yappi.get_func_stats = lambda: _FailingYappiStats()

    with monkeypatch.context() as mp:
        mp.setitem(sys.modules, "yappi", fake_yappi)
        tracker_yp = active_run(
            capture={
                "profiling": {"enabled": True, "backend": "yappi"},
                "hardware": {"depth": "off"},
                "resources": {"depth": "off"},
            }
        )
        with pubrun.phase("yappi_fail"):
            pass

    assert pubrun.phase._yappi_active is False
    assert yappi_calls == ["start", "stop", "save", "clear"]
    assert list(tracker_yp.run_dir.glob("profile-*.prof")) == []
    tracker_yp.stop()

    yp_events = [
        json.loads(line)
        for line in (tracker_yp.run_dir / "events.jsonl").read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    assert not any(e.get("type") == "profile_saved" for e in yp_events)
    assert any(e.get("type") == "phase_end" and e.get("name") == "yappi_fail" for e in yp_events)


def test_report_bounds_large_dict_summary_and_caps_keys(active_run, tmp_path):
    tracker = active_run()

    # 1. Small dict (<= 8 KiB) preserves full summary with Path -> str coercion.
    small_payload = {"accuracy": 0.95, "artifact_dir": tmp_path}
    pubrun.report("small_metrics", small_payload)

    # 2. Large dict (> 8 KiB) with > 20 keys and an oversized key (> 120 chars).
    long_key = "k" * 300
    large_payload = {long_key: "x" * 9000}
    for idx in range(25):
        large_payload[f"metric_{idx:02d}"] = idx
    pubrun.report("large_metrics", large_payload)

    tracker.stop()

    # Full JSON file on disk retains the complete large dict without truncation.
    large_file_text = (tracker.run_dir / "large_metrics.json").read_text(encoding="utf-8")
    large_on_disk = json.loads(large_file_text)
    assert len(large_on_disk) == 26
    assert large_on_disk[long_key] == "x" * 9000

    events = [
        json.loads(line)
        for line in (tracker.run_dir / "events.jsonl").read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    small_ev = [e for e in events if e.get("name") == "report: small_metrics"]
    large_ev = [e for e in events if e.get("name") == "report: large_metrics"]
    assert len(small_ev) == 1
    assert len(large_ev) == 1

    assert small_ev[0]["payload"]["summary"] == {
        "accuracy": 0.95,
        "artifact_dir": str(tmp_path),
    }

    summary = large_ev[0]["payload"]["summary"]
    assert summary["truncated"] is True
    assert summary["key_count"] == 26
    assert summary["size_bytes"] == len(large_file_text.encode("utf-8"))
    assert summary["size_bytes"] > 8192
    assert len(summary["keys"]) == 20
    assert all(len(k) <= 120 for k in summary["keys"])
    assert summary["keys"][0] == "k" * 120
