"""Behavioral regression tests for runtime, fork, lock, console, clean, and path safety."""

import io
import json
import os
import signal
import subprocess
import sys
import time
from pathlib import Path
from unittest import mock

import pytest

import pubrun
from pubrun.capture.console import ConsoleInterceptor, TqdmSafeTee
from pubrun.capture.liveness import (
    _check_command_linux,
    _get_cpu_windows,
    _get_rss_windows,
    _get_start_time_windows,
    _is_pid_alive_windows,
)
from pubrun.capture.redaction import redact_value
from pubrun.capture.signals import SignalExitCapture
from pubrun.status import (
    can_safely_auto_close_crashed_run,
    clean_runs,
    close_out_crashed_run,
    scan_runs,
)


@pytest.mark.skipif(not hasattr(os, "fork"), reason="POSIX fork() only")
def test_forked_child_exit_does_not_clobber_parent_lock_or_manifest(tmp_path: Path) -> None:
    """A forked child exiting cleanly or via SIGTERM must not touch parent lock/manifest."""
    script = tmp_path / "fork_parent.py"
    out_dir = tmp_path / "runs"
    script.write_text(
        f"""
import json, os, signal, sys, time
import pubrun.noauto as pubrun
pubrun.start(output_dir={str(out_dir)!r})
run = pubrun.get_current_run()
run_dir = run.run_dir
lock_path = run_dir / ".pubrun.lock"
assert lock_path.exists(), "parent lock missing before fork"

# Child 1: normal sys.exit(0) (runs atexit)
pid1 = os.fork()
if pid1 == 0:
    sys.exit(0)
_, st1 = os.waitpid(pid1, 0)
assert os.WIFEXITED(st1) and os.WEXITSTATUS(st1) == 0
assert lock_path.exists(), "child1 atexit removed parent lock"

# Child 2: killed by SIGTERM (hits signal handler)
pid2 = os.fork()
if pid2 == 0:
    os.kill(os.getpid(), signal.SIGTERM)
    os._exit(99)
_, st2 = os.waitpid(pid2, 0)
assert os.WIFSIGNALED(st2) and os.WTERMSIG(st2) == signal.SIGTERM
assert lock_path.exists(), "child2 SIGTERM removed parent lock"

manifest_during = json.loads((run_dir / "manifest.json").read_text(encoding="utf-8"))
assert manifest_during["status"]["outcome"] == "running"

pubrun.stop()
assert not lock_path.exists(), "parent stop did not remove its own lock"
manifest_final = json.loads((run_dir / "manifest.json").read_text(encoding="utf-8"))
assert manifest_final["status"]["outcome"] == "completed"
""",
        encoding="utf-8",
    )
    proc = subprocess.run(
        [sys.executable, str(script)],
        capture_output=True,
        text=True,
        timeout=30,
    )
    assert proc.returncode == 0, f"stdout={proc.stdout}\nstderr={proc.stderr}"


def test_auto_close_refuses_unreadable_and_remote_locks(tmp_path: Path) -> None:
    """Unreadable/empty locks and >48h remote-host locks must never be auto-closed."""
    runs_dir = tmp_path / "runs"

    # 1. Empty/truncated lock (simulating startup race)
    empty_dir = runs_dir / "pubrun-train-20261126T000000Z-999999-empty001"
    empty_dir.mkdir(parents=True)
    (empty_dir / ".pubrun.lock").write_text("", encoding="utf-8")
    assert can_safely_auto_close_crashed_run(empty_dir, None) is False

    # 2. Remote-host lock >48h old (long HPC compute job)
    remote_dir = runs_dir / "pubrun-hpc-20261120T000000Z-424242-rem00001"
    remote_dir.mkdir(parents=True)
    remote_lock = {
        "pid": 424242,
        "started_at_utc": time.time() - 200000,
        "script": "hpc.py",
        "run_id": "rem00001",
        "hostname": "compute-node-999.cluster.invalid",
    }
    (remote_dir / ".pubrun.lock").write_text(json.dumps(remote_lock), encoding="utf-8")
    assert can_safely_auto_close_crashed_run(remote_dir, remote_lock) is False

    # 3. Close-out also refuses to overwrite an already-finalized run when lock vanished
    done_dir = runs_dir / "pubrun-done-20261126T000000Z-12345-done0001"
    done_dir.mkdir(parents=True)
    final_manifest = {
        "schema_version": "1.0",
        "manifest_type": "pubrun-manifest",
        "status": {"outcome": "completed", "capture_state": {"status": "complete"}},
    }
    (done_dir / "manifest.json").write_text(json.dumps(final_manifest), encoding="utf-8")
    close_out_crashed_run(done_dir, {"run_id": "done0001", "started_at_utc": time.time() - 10})
    after = json.loads((done_dir / "manifest.json").read_text(encoding="utf-8"))
    assert after["status"]["outcome"] == "completed"


def test_clean_skips_symlinks_and_remote_host_locks(tmp_path: Path) -> None:
    """scan_runs and clean_runs must skip symlinks and refuse deleting remote-host locked runs."""
    runs_dir = tmp_path / "runs"
    runs_dir.mkdir()
    outside = tmp_path / "outside_important_dir"
    outside.mkdir()
    (outside / "keep.txt").write_text("do not delete", encoding="utf-8")

    # Symlink disguised as a pubrun directory
    sym = runs_dir / "pubrun-evil-20261126T000000Z-1-evil0001"
    sym.symlink_to(outside, target_is_directory=True)
    assert scan_runs(str(runs_dir)) == []
    assert (outside / "keep.txt").exists()

    # Remote-host >48h locked run (classified crashed by age, must not be deleted by clean)
    remote_dir = runs_dir / "pubrun-hpc-20261120T000000Z-424242-rem00002"
    remote_dir.mkdir()
    remote_lock = {
        "pid": 424242,
        "started_at_utc": time.time() - 200000,
        "script": "hpc.py",
        "run_id": "rem00002",
        "hostname": "remote-hpc-node.invalid",
    }
    (remote_dir / ".pubrun.lock").write_text(json.dumps(remote_lock), encoding="utf-8")

    deleted = clean_runs(output_dir=str(runs_dir), status_filter="crashed", yes=True)
    assert deleted == 0
    assert remote_dir.exists()
    assert (outside / "keep.txt").exists()


def test_console_migration_updates_run_dir_and_handles_faulthandler(tmp_path: Path) -> None:
    """ConsoleInterceptor.suspend/resume safely detaches, updates run_dir, and preserves logs."""
    dir1 = tmp_path / "d1"
    dir2 = tmp_path / "d2"
    dir1.mkdir()
    dir2.mkdir()
    interceptor = ConsoleInterceptor(dir1, mode="basic")
    assert interceptor.start() is True
    try:
        sys.stdout.write("before\n")
        was_fh = interceptor.suspend_for_migration()
        assert interceptor.stdout_log is None
        assert interceptor.stderr_log is None
        assert interceptor.stdout_tee is not None and interceptor.stdout_tee.log_file is None
        interceptor.resume_after_migration(dir2, reenable_faulthandler=was_fh)
        assert interceptor.run_dir == dir2
        sys.stdout.write("after\n")
    finally:
        interceptor.stop()

    assert "before" in (dir1 / "stdout.log").read_text(encoding="utf-8")
    assert "after" in (dir2 / "stdout.log").read_text(encoding="utf-8")


def test_tqdm_safe_tee_caps_unbounded_buffer_and_handles_surrogates(tmp_path: Path) -> None:
    """TqdmSafeTee flushes newline-free bursts at cap and survives surrogateescape strings."""
    log_path = tmp_path / "out.log"
    orig = io.StringIO()
    with open(log_path, "w", encoding="utf-8", errors="backslashreplace") as lf:
        tee = TqdmSafeTee(orig, lf, timestamped=False)
        tee.write("x" * (TqdmSafeTee._MAX_BUFFER_CHARS + 100))
        assert len(tee._current_buffer) < TqdmSafeTee._MAX_BUFFER_CHARS
        assert tee.line_count >= 1
        # Surrogateescape character must not raise UnicodeEncodeError
        tee.write("bad\udce9bytes\n")
        tee.flush()
    text = log_path.read_text(encoding="utf-8")
    assert "\\udce9" in text


def test_redaction_hash_and_liveness_surrogate_safety() -> None:
    """Hashing surrogateescape strings and invalid /proc bytes must not crash."""
    res = redact_value("sec\udce9ret", {"redaction": {"representation": "hashed"}})
    assert res["representation"] == "hashed"
    assert len(res["hash_value"]) == 64

    with mock.patch("builtins.open", side_effect=ValueError("invalid")):
        assert _check_command_linux(1, "train.py") is None


def test_sys_exit_multi_arg_raises_type_error_without_recording() -> None:
    """Calling sys.exit with >1 argument raises TypeError and records no bogus exit code."""
    cap = SignalExitCapture()
    cap.install()
    try:
        with pytest.raises(TypeError):
            sys.exit(1, 2)  # type: ignore[call-arg]
        records = cap.get_records()
        assert records.get("exit_code") is None
    finally:
        cap.uninstall()


def test_report_and_artifact_reject_path_traversal(tmp_path: Path) -> None:
    """pubrun.report() and pubrun.artifact() refuse writing outside run_dir."""
    out_dir = tmp_path / "runs"
    escaped = tmp_path / "escaped.txt"
    with pubrun.tracked_run(output_dir=str(out_dir)):
        run = pubrun.get_current_run()
        assert run is not None
        pubrun.artifact("../escaped.txt", "nope")
        pubrun.artifact(str(escaped), "nope")
        pubrun.report("../escape_report", {"a": 1})
        pubrun.artifact("sub/ok.txt", "ok")
        assert (run.run_dir / "sub" / "ok.txt").read_text(encoding="utf-8") == "ok"
    assert not escaped.exists()
    assert not (tmp_path / "escape_report.json").exists()


def test_artifact_rejects_dot_targets(tmp_path: Path, caplog: pytest.LogCaptureFixture) -> None:
    """pubrun.artifact() refuses '.' and './' targets pointing to the run directory itself."""
    import logging

    out_dir = tmp_path / "runs"
    with pubrun.tracked_run(
        output_dir=str(out_dir),
        console={"capture_mode": "off"},
        capture={"hardware": {"depth": "off"}},
    ) as ctx:
        assert ctx.run_dir is not None
        orig_manifest = (ctx.run_dir / "manifest.json").read_text(encoding="utf-8")
        with caplog.at_level(logging.WARNING, logger="pubrun"):
            pubrun.artifact(".", "nope")
            pubrun.artifact("./", "nope")
        assert (ctx.run_dir / "manifest.json").read_text(encoding="utf-8") == orig_manifest

    warn_msgs = [r.getMessage() for r in caplog.records if r.levelno == logging.WARNING]
    assert any("failed to write artifact '.'" in m for m in warn_msgs)
    assert any("failed to write artifact './'" in m for m in warn_msgs)


def test_artifact_and_report_reject_symlink_escapes_and_reserved_target(
    tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    """pubrun.artifact() and pubrun.report() reject symlinks escaping run_dir or targeting manifest.json."""
    import logging

    outside_dir = tmp_path / "outside_dir"
    outside_dir.mkdir()
    out_dir = tmp_path / "runs"

    with pubrun.tracked_run(
        output_dir=str(out_dir),
        console={"capture_mode": "off"},
        capture={"hardware": {"depth": "off"}},
    ) as ctx:
        assert ctx.run_dir is not None
        manifest_path = ctx.run_dir / "manifest.json"
        orig_manifest = manifest_path.read_text(encoding="utf-8")

        escape_link = ctx.run_dir / "escape_dir"
        manifest_art_link = ctx.run_dir / "manifest_alias.txt"
        manifest_rep_link = ctx.run_dir / "manifest_alias_rep.json"
        try:
            os.symlink(outside_dir, escape_link, target_is_directory=True)
            os.symlink(manifest_path, manifest_art_link)
            os.symlink(manifest_path, manifest_rep_link)
        except (OSError, NotImplementedError) as exc:
            pytest.skip(f"symlinks unavailable on this platform: {exc}")

        with caplog.at_level(logging.WARNING, logger="pubrun"):
            pubrun.artifact("escape_dir/escaped.txt", "evil")
            pubrun.report("escape_dir/escaped_report", {"evil": True})
            pubrun.artifact("manifest_alias.txt", "tampered")
            pubrun.report("manifest_alias_rep", {"tampered": True})

        assert not (outside_dir / "escaped.txt").exists()
        assert not (outside_dir / "escaped_report.json").exists()
        assert manifest_path.read_text(encoding="utf-8") == orig_manifest

    warn_msgs = [r.getMessage() for r in caplog.records if r.levelno == logging.WARNING]
    assert any("failed to write artifact 'escape_dir/escaped.txt'" in m for m in warn_msgs)
    assert any("failed to write report 'escape_dir/escaped_report'" in m for m in warn_msgs)
    assert any("failed to write artifact 'manifest_alias.txt'" in m for m in warn_msgs)
    assert any("failed to write report 'manifest_alias_rep'" in m for m in warn_msgs)


def test_pubrun_run_directory_target_clean_error(tmp_path: Path) -> None:
    """pubrun run exits cleanly without traceback when target is a directory."""
    proc = subprocess.run(
        [sys.executable, "-m", "pubrun", "run", "--", str(tmp_path)],
        capture_output=True,
        text=True,
        timeout=20,
    )
    assert proc.returncode in (126, 127)
    assert "Cannot execute command" in proc.stderr
    assert "Traceback" not in proc.stderr


def test_windows_liveness_helpers_reject_out_of_range_pids() -> None:
    """Windows liveness helpers reject <=0 or >0xFFFFFFFF PIDs safely on any OS."""
    for bad_pid in (0, -1, 0x1_0000_0000):
        assert _is_pid_alive_windows(bad_pid) is False
        assert _get_start_time_windows(bad_pid) is None
        assert _get_rss_windows(bad_pid) is None
        assert _get_cpu_windows(bad_pid) is None


# ==========================================================================
# IPD 13kah-fuf10: Fork/spawn, migration, console, subprocess, and resource safety
# ==========================================================================


def test_deleted_cwd_enters_ghost_mode_and_produces_valid_manifest(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """Deleted CWD degrades to Ghost Mode with valid to_manifest_dict() and hint."""
    import pubrun.tracker as tracker_mod
    from pubrun.tracker import Run

    orig_active = tracker_mod._active_run

    def _raise_enoent() -> Path:
        raise FileNotFoundError(2, "No such file or directory")

    monkeypatch.setattr(Path, "cwd", staticmethod(_raise_enoent))
    try:
        run = Run()
        assert run._outcome == "ghost"
        assert run.is_active is False
        assert run.output_base_dir == Path("runs")
        assert run.run_dir.parent == Path("runs")

        manifest = run.to_manifest_dict()
        assert manifest["status"]["outcome"] == "ghost"
        assert manifest["capture"]["output_base_dir"] == "runs"

        stderr = capsys.readouterr().err
        assert "Ghost Mode" in stderr
        assert "[core].output_dir" in stderr
        assert "output_dir=" in stderr
    finally:
        tracker_mod._active_run = orig_active


def test_write_lock_file_survives_deleted_cwd(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Run._write_lock_file falls back to empty cwd string when Path.cwd() raises OSError."""
    from pubrun.tracker import Run

    run = Run(overrides={"output_dir": str(tmp_path), "capture": {"hardware": {"depth": "off"}}})
    try:
        monkeypatch.setattr(
            Path, "cwd", staticmethod(lambda: (_ for _ in ()).throw(OSError("gone")))
        )
        run._write_lock_file()
        lock_data = json.loads((run.run_dir / ".pubrun.lock").read_text(encoding="utf-8"))
        assert lock_data["cwd"] == ""
    finally:
        run.stop()


def _make_minimal_run(run_dir: Path, run_id: str = "min00001") -> object:
    """Create a minimal Run instance with only required lock-file identity fields."""
    from pubrun.tracker import Run

    run_dir.mkdir(parents=True, exist_ok=True)
    run = Run.__new__(Run)
    run.run_dir = run_dir
    run.run_id = run_id
    run.pid = os.getpid()
    run.started_at_utc = 1700000000.0
    return run


def test_write_lock_file_handles_unset_optional_attributes(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Run._write_lock_file writes a redacted lock file when all optional attributes are unset."""
    from pubrun.tracker import Run

    run_dir = tmp_path / "unset_optional"
    run = _make_minimal_run(run_dir)
    assert isinstance(run, Run)
    run._lock_script_name = "train_custom"
    monkeypatch.setattr(sys, "argv", ["train.py", "--token", "SecretLockVal123"])

    run._write_lock_file()

    lock_path = run_dir / Run.LOCK_FILENAME
    assert lock_path.exists()
    raw_text = lock_path.read_text(encoding="utf-8")
    lock_data = json.loads(raw_text)
    assert lock_data["script"] == "train_custom"
    assert lock_data["git_commit"] is None
    assert "SecretLockVal123" not in raw_text
    assert lock_data["argv"] == ["--token", "[REDACTED]"]
    assert lock_data["sys_argv"] == ["train.py", "--token", "[REDACTED]"]
    for optional_key in ("module_name", "inline_code", "scheduler", "group_id", "parent_run_id"):
        assert optional_key not in lock_data


def test_write_lock_file_script_name_fallback_matrix(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Run._write_lock_file falls back from _lock_script_name to script_name and then to None."""
    from pubrun.tracker import Run

    monkeypatch.setattr(sys, "argv", ["train.py"])

    fallback_dir = tmp_path / "script_name_only"
    run_with_script = _make_minimal_run(fallback_dir, run_id="scr00001")
    assert isinstance(run_with_script, Run)
    run_with_script.script_name = "fallback_script"
    run_with_script._write_lock_file()
    lock_with_script = json.loads((fallback_dir / Run.LOCK_FILENAME).read_text(encoding="utf-8"))
    assert lock_with_script["script"] == "fallback_script"

    unset_dir = tmp_path / "no_script_name"
    run_without_script = _make_minimal_run(unset_dir, run_id="scr00002")
    assert isinstance(run_without_script, Run)
    run_without_script._write_lock_file()
    lock_without_script = json.loads((unset_dir / Run.LOCK_FILENAME).read_text(encoding="utf-8"))
    assert lock_without_script["script"] is None


def test_write_lock_file_handles_malformed_optional_attributes(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Run._write_lock_file ignores malformed optional attribute values and raising config reads."""
    from pubrun.tracker import Run

    run_dir = tmp_path / "malformed_optional"
    run = _make_minimal_run(run_dir, run_id="mal00001")
    assert isinstance(run, Run)
    run.git_data = "not-a-dict"  # type: ignore[assignment]
    run.config = "not-a-dict"  # type: ignore[assignment]
    run.invocation_data = ["not-a-dict"]  # type: ignore[assignment]
    run.scheduler_data = 123  # type: ignore[assignment]
    run.group_id = 42  # type: ignore[assignment]
    run.parent_run_id = ""
    monkeypatch.setattr(sys, "argv", ["train.py", "--token", "SecretLockVal123"])

    run._write_lock_file()

    lock_path = run_dir / Run.LOCK_FILENAME
    assert lock_path.exists()
    raw_text = lock_path.read_text(encoding="utf-8")
    lock_data = json.loads(raw_text)
    assert lock_data["git_commit"] is None
    assert "SecretLockVal123" not in raw_text
    assert lock_data["argv"] == ["--token", "[REDACTED]"]
    assert lock_data["sys_argv"] == ["train.py", "--token", "[REDACTED]"]
    for optional_key in ("module_name", "inline_code", "scheduler", "group_id", "parent_run_id"):
        assert optional_key not in lock_data

    class _RaisingConfigRun(Run):
        @property
        def config(self):  # type: ignore[override]
            raise RuntimeError("broken config descriptor")

    raising_dir = tmp_path / "raising_config"
    raising_dir.mkdir(parents=True, exist_ok=True)
    raising_run = _RaisingConfigRun.__new__(_RaisingConfigRun)
    raising_run.run_dir = raising_dir
    raising_run.run_id = "mal00002"
    raising_run.pid = os.getpid()
    raising_run.started_at_utc = 1700000000.0
    raising_run._write_lock_file()

    raising_path = raising_dir / Run.LOCK_FILENAME
    assert raising_path.exists()
    raising_raw = raising_path.read_text(encoding="utf-8")
    raising_lock = json.loads(raising_raw)
    assert "SecretLockVal123" not in raising_raw
    assert raising_lock["argv"] == ["--token", "[REDACTED]"]
    assert raising_lock["sys_argv"] == ["train.py", "--token", "[REDACTED]"]


def test_write_lock_file_records_populated_optional_attributes(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Run._write_lock_file forwards populated optional attributes and custom config redaction."""
    from pubrun.tracker import Run

    run_dir = tmp_path / "populated_optional"
    run = _make_minimal_run(run_dir, run_id="pop00001")
    assert isinstance(run, Run)
    run.git_data = {"commit": "deadbeef"}
    run.config = {"redaction": {"sensitive_keys_regex": "(?i)(my_custom_flag)"}}
    run.invocation_data = {"module_name": "pkg.worker", "inline_code": "print(1)"}
    run.scheduler_data = {
        "kind": "slurm",
        "job_id": "9001",
        "array_job_id": "",
        "job_name": 99,
    }
    run.group_id = "grp-alpha"
    run.parent_run_id = "parent01"
    monkeypatch.setattr(sys, "argv", ["train.py", "--my_custom_flag", "CustomSecretVal456"])

    run._write_lock_file()

    lock_path = run_dir / Run.LOCK_FILENAME
    assert lock_path.exists()
    raw_text = lock_path.read_text(encoding="utf-8")
    lock_data = json.loads(raw_text)
    assert lock_data["git_commit"] == "deadbeef"
    assert "CustomSecretVal456" not in raw_text
    assert lock_data["argv"] == ["--my_custom_flag", "[REDACTED]"]
    assert lock_data["sys_argv"] == ["train.py", "--my_custom_flag", "[REDACTED]"]
    assert lock_data["module_name"] == "pkg.worker"
    assert lock_data["inline_code"] == "print(1)"
    assert lock_data["scheduler"] == {"kind": "slurm", "job_id": "9001"}
    assert lock_data["group_id"] == "grp-alpha"
    assert lock_data["parent_run_id"] == "parent01"


def test_script_name_normalization_cap_and_unhashed_lock_matching(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Dot/punctuation-only names normalize to interactive; >80-char names cap dir_name while keeping unhashed lock script."""
    import hashlib
    from pubrun.capture.liveness import _match_script_in_tokens
    from pubrun.tracker import Run

    for bad_arg in ("", ".", "..", "...", "!@#$.py"):
        monkeypatch.setattr(sys, "argv", [bad_arg])
        run = Run(overrides={"output_dir": str(tmp_path), "capture": {"hardware": {"depth": "off"}}})
        try:
            assert run.script_name == "interactive"
            assert run._lock_script_name == "interactive"
        finally:
            run.stop()

    long_stem = "long_training_script_" + "x" * 95
    monkeypatch.setattr(sys, "argv", [f"/work/{long_stem}.py"])
    run = Run(overrides={"output_dir": str(tmp_path), "capture": {"hardware": {"depth": "off"}}})
    try:
        expected_digest = hashlib.sha256(long_stem.encode("utf-8")).hexdigest()[:8]
        assert len(run.script_name) == 80
        assert run.script_name == f"{long_stem[:71]}-{expected_digest}"
        assert run._lock_script_name == long_stem
        lock_data = json.loads((run.run_dir / ".pubrun.lock").read_text(encoding="utf-8"))
        assert lock_data["script"] == long_stem
        assert _match_script_in_tokens(lock_data["script"], ["python", f"/work/{long_stem}.py"]) is True
    finally:
        run.stop()


def test_hardware_semaphore_saturation_and_start_failure_release(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """pubrun-hw concurrency is bounded to 4 and semaphore slots release when Thread.start() fails."""
    import threading
    import pubrun.tracker as tracker_mod
    from pubrun.tracker import Run

    # 1. Saturate all 4 slots.
    acquired = 0
    try:
        for _ in range(4):
            assert tracker_mod._HARDWARE_SEMAPHORE.acquire(blocking=False) is True
            acquired += 1
        assert tracker_mod._HARDWARE_SEMAPHORE.acquire(blocking=False) is False

        run = Run(overrides={"output_dir": str(tmp_path), "capture": {"hardware": {"depth": "basic"}}})
        try:
            assert run._hardware_thread is None
            assert run._hardware_future_done is not None and run._hardware_future_done.is_set()
            assert run._background_hardware_seconds == 0.0
            expected = {
                "status": "unavailable",
                "detail": "hardware capture skipped: concurrent thread limit reached",
            }
            assert run.hardware_data["capture_state"] == expected
            assert run.host_data["capture_state"] == expected
            assert run.filesystem_data["capture_state"] == expected
        finally:
            run.stop()
    finally:
        for _ in range(acquired):
            tracker_mod._HARDWARE_SEMAPHORE.release()

    # 2. Thread.start() failure must release the acquired semaphore slot.
    orig_start = threading.Thread.start

    def _fail_hw_start(self: threading.Thread) -> None:
        if self.name == "pubrun-hw":
            raise RuntimeError("simulated thread start failure")
        return orig_start(self)

    monkeypatch.setattr(threading.Thread, "start", _fail_hw_start)
    run2 = Run(overrides={"output_dir": str(tmp_path), "capture": {"hardware": {"depth": "basic"}}})
    try:
        assert run2._hardware_thread is None
        assert run2.hardware_data["capture_state"]["status"] == "failed"
    finally:
        run2.stop()

    # Verify all 4 semaphore slots are still available (zero leak).
    reacquired = 0
    try:
        for _ in range(4):
            assert tracker_mod._HARDWARE_SEMAPHORE.acquire(blocking=False) is True
            reacquired += 1
    finally:
        for _ in range(reacquired):
            tracker_mod._HARDWARE_SEMAPHORE.release()


def test_merge_and_migrate_noop_descendant_print_handle_and_locking(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """_merge_and_migrate handles identical resolved paths, rejects descendants, closes print handle, and avoids lock deadlock."""
    import shutil
    import threading
    import pubrun.core as core_mod
    from pubrun.tracker import Run

    out_a = tmp_path / "runs_a"
    out_b = tmp_path / "runs_b"
    out_a.mkdir()

    run = Run(
        overrides={
            "output_dir": str(out_a),
            "console": {"capture_mode": "off"},
            "capture": {"hardware": {"depth": "off"}},
        }
    )
    try:
        orig_dir = run.run_dir

        # 1. Identical resolved path (via non-normalized ".." segment) is a no-op.
        move_calls = []
        real_move = shutil.move

        def _spy_move(src: str, dst: str) -> str:
            move_calls.append((src, dst, getattr(run, "_print_log_file", None)))
            return real_move(src, dst)

        monkeypatch.setattr(shutil, "move", _spy_move)
        run._merge_and_migrate({"output_dir": str(out_a / "." / ".." / "runs_a")})
        assert run.run_dir == orig_dir
        assert move_calls == []

        # 2. Descendant target (inside run_dir) is rejected without moving.
        run._merge_and_migrate({"output_dir": str(orig_dir / "nested_child")})
        assert run.run_dir == orig_dir
        assert move_calls == []

        # 3. Cached pubrun.print() handle is closed BEFORE shutil.move and reopens in new dir.
        pubrun.print("before-migrate")
        assert getattr(run, "_print_log_file", None) is not None
        run._merge_and_migrate({"output_dir": str(out_b)})
        assert len(move_calls) == 1
        assert move_calls[0][2] is None, "cached print handle must be closed before shutil.move"
        assert run.run_dir.parent == out_b
        pubrun.print("after-migrate")
        log_text = (run.run_dir / "stdout.log").read_text(encoding="utf-8")
        assert "before-migrate" in log_text
        assert "after-migrate" in log_text
    finally:
        run.stop()

    # 4. Joining pubrun-hw outside _run_lock prevents deadlock when pubrun-hw acquires _run_lock.
    out_c = tmp_path / "runs_c"
    out_d = tmp_path / "runs_d"
    run2 = Run(
        overrides={
            "output_dir": str(out_c),
            "capture": {"hardware": {"depth": "off"}},
        }
    )
    try:
        hw_entered = threading.Event()
        hw_release = threading.Event()
        hw_done = threading.Event()

        def _fake_hw_worker() -> None:
            hw_entered.set()
            assert hw_release.wait(timeout=5.0)
            with core_mod._run_lock:
                run2.hardware_data = {"capture_state": {"status": "complete"}}
            hw_done.set()

        t_hw = threading.Thread(target=_fake_hw_worker, daemon=True)
        real_hw_join = t_hw.join

        def _signal_join(timeout=None) -> None:
            hw_release.set()
            real_hw_join(timeout=timeout)

        t_hw.join = _signal_join  # type: ignore[method-assign]
        run2._hardware_thread = t_hw
        run2._hardware_future_done = hw_done
        t_hw.start()
        assert hw_entered.wait(timeout=2.0)

        mig_done = threading.Event()

        def _do_migrate() -> None:
            run2._merge_and_migrate({"output_dir": str(out_d)})
            mig_done.set()

        t_mig = threading.Thread(target=_do_migrate, daemon=True)
        t_mig.start()
        assert mig_done.wait(timeout=5.0), "_merge_and_migrate deadlocked joining pubrun-hw"
        assert hw_release.is_set()
        assert run2.run_dir.parent == out_d
    finally:
        hw_release.set()
        run2.stop()

    # 5. Concurrent stop() racing with _merge_and_migrate() does not deadlock or reopen closed streams.
    out_e = tmp_path / "runs_e"
    out_f = tmp_path / "runs_f"
    run3 = Run(
        overrides={
            "output_dir": str(out_e),
            "events": {"enabled": True},
            "capture": {"hardware": {"depth": "off"}},
        }
    )
    barrier = threading.Barrier(2)

    def _race_migrate() -> None:
        barrier.wait(timeout=5.0)
        run3._merge_and_migrate({"output_dir": str(out_f)})

    def _race_stop() -> None:
        barrier.wait(timeout=5.0)
        run3.stop()

    t1 = threading.Thread(target=_race_migrate, daemon=True)
    t2 = threading.Thread(target=_race_stop, daemon=True)
    t1.start()
    t2.start()
    t1.join(timeout=10.0)
    t2.join(timeout=10.0)
    assert not t1.is_alive() and not t2.is_alive()
    assert run3._finalized is True
    assert run3.is_active is False


def test_rollback_owned_hooks_closes_print_handle_and_releases_yappi_once(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """_rollback_owned_hooks closes cached print handle, disables cProfile under lock, and stops yappi at most once."""
    import types
    import pubrun.core as core_mod

    stop_calls = []

    fake_yappi = types.SimpleNamespace(
        start=lambda: None,
        stop=lambda: stop_calls.append("stop"),
        clear_stats=lambda: None,
        get_func_stats=lambda: types.SimpleNamespace(save=lambda *a, **k: None),
    )
    monkeypatch.setitem(sys.modules, "yappi", fake_yappi)
    core_mod.phase._yappi_active = False

    run = pubrun.start(
        output_dir=str(tmp_path),
        console={"capture_mode": "off"},
        capture={"hardware": {"depth": "off"}, "profiling": {"enabled": True, "backend": "yappi"}},
    )
    try:
        pubrun.print("cached-line")
        print_fh = getattr(run, "_print_log_file", None)
        assert print_fh is not None

        with pubrun.phase("inner_yappi"):
            assert core_mod.phase._yappi_active is True
            assert getattr(run, "_yappi_owned", False) is True
            run.stop()
            assert getattr(run, "_print_log_file", None) is None
            assert print_fh.closed is True
            assert len(stop_calls) == 1

        # phase.__exit__ must not invoke yappi.stop() a second time.
        assert len(stop_calls) == 1
        assert core_mod.phase._yappi_active is False
    finally:
        core_mod.phase._yappi_active = False
        if run.is_active:
            run.stop()


def test_multiprocessing_spawn_suppresses_worker_auto_start_while_subprocess_auto_starts(
    tmp_path: Path,
) -> None:
    """multiprocessing spawn workers do not create run storms, while subprocess.run child scripts still auto-start."""
    src_dir = str(Path(__file__).resolve().parent.parent / "src")
    env = dict(os.environ)
    env["PYTHONPATH"] = src_dir + os.pathsep + env.get("PYTHONPATH", "")
    env["HOME"] = str(tmp_path)
    env["USERPROFILE"] = str(tmp_path)
    env["XDG_CONFIG_HOME"] = str(tmp_path / ".xdg")
    for key in (
        "PUBRUN_DISABLE",
        "PUBRUN_AUTO_START",
        "PUBRUN_IMPORT_MODE",
        "PUBRUN_PROFILE",
        "PUBRUN_META_REF",
    ):
        env.pop(key, None)

    # 1. multiprocessing spawn Pool(2): top-level import pubrun must produce exactly 1 run dir.
    mp_runs = tmp_path / "mp_runs"
    mp_runs.mkdir()
    (tmp_path / ".pubrun.toml").write_text(
        f'[core]\noutput_dir = "{mp_runs.as_posix()}"\n[capture.hardware]\ndepth = "off"\n',
        encoding="utf-8",
    )
    mp_script = tmp_path / "mp_spawn_job.py"
    mp_script.write_text(
        """
import multiprocessing
import pubrun


def worker(x):
    return (x * 2, pubrun.get_current_run() is None)


if __name__ == "__main__":
    ctx = multiprocessing.get_context("spawn")
    with ctx.Pool(2) as pool:
        results = pool.map(worker, [1, 2, 3, 4])
    assert results == [(2, True), (4, True), (6, True), (8, True)], results
""",
        encoding="utf-8",
    )
    proc = subprocess.run(
        [sys.executable, str(mp_script)],
        cwd=tmp_path,
        env=env,
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert proc.returncode == 0, f"stdout={proc.stdout}\nstderr={proc.stderr}"
    created = [p for p in mp_runs.iterdir() if p.is_dir() and p.name.startswith("pubrun-")]
    assert len(created) == 1, f"Expected 1 run dir from spawn Pool(2), found {created}"

    # 2. subprocess.run([sys.executable, child_script]) from tracked parent MUST still auto-start.
    sub_runs = tmp_path / "sub_runs"
    sub_runs.mkdir()
    (tmp_path / ".pubrun.toml").write_text(
        f'[core]\noutput_dir = "{sub_runs.as_posix()}"\n[capture.hardware]\ndepth = "off"\n',
        encoding="utf-8",
    )
    child_script = tmp_path / "child_job.py"
    child_script.write_text(
        """
import pubrun
assert pubrun.get_current_run() is not None, "child script did not auto-start"
""",
        encoding="utf-8",
    )
    parent_script = tmp_path / "parent_job.py"
    parent_script.write_text(
        f"""
import subprocess, sys
import pubrun
assert pubrun.get_current_run() is not None
res = subprocess.run([sys.executable, {str(child_script)!r}], check=True)
assert res.returncode == 0
""",
        encoding="utf-8",
    )
    proc2 = subprocess.run(
        [sys.executable, str(parent_script)],
        cwd=tmp_path,
        env=env,
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert proc2.returncode == 0, f"stdout={proc2.stdout}\nstderr={proc2.stderr}"
    created_sub = [p for p in sub_runs.iterdir() if p.is_dir() and p.name.startswith("pubrun-")]
    assert len(created_sub) == 2, f"Expected 2 run dirs (parent + child), found {created_sub}"


@pytest.mark.skipif(not hasattr(os, "fork"), reason="POSIX fork() only")
def test_posix_fork_no_duplicate_buffers_no_fd_reuse_corruption_and_no_lock_deadlock(
    tmp_path: Path,
) -> None:
    """POSIX fork() child drops parent buffers without duplicating, avoids reused-FD corruption, and resets held locks."""
    src_dir = str(Path(__file__).resolve().parent.parent / "src")
    env = dict(os.environ)
    env["PYTHONPATH"] = src_dir + os.pathsep + env.get("PYTHONPATH", "")

    out_dir = tmp_path / "fork_runs"
    child_file = tmp_path / "child_reused_fd.txt"
    script = tmp_path / "fork_safety.py"
    script.write_text(
        f"""
import gc, json, os, subprocess, sys, threading
import pubrun.noauto as pubrun
import pubrun.core as core_mod
from pubrun.capture.subprocesses import SubprocessSpy

run = pubrun.start(
    output_dir={str(out_dir)!r},
    console={{"capture_mode": "basic", "non_tty_mode": "basic"}},
    events={{"enabled": True, "flush_interval_events": 1000}},
    capture={{"hardware": {{"depth": "off"}}, "subprocesses": {{"enabled": True}}}},
)

# 1. Create unflushed buffered bytes in stdout.log, events.jsonl, and _print_log_file.
sys.stdout.write("parent-stdout-unique-line\\n")
run.event_stream.emit("annotation", name="parent-event-unique")
# Open a separate buffered _print_log_file handle to verify raw-FD close without flush.
pf = open(run.run_dir / "print_buf.log", "w", encoding="utf-8", buffering=8192)
pf.write("parent-print-unique-line\\n")
run._print_log_file = pf

# Hold TqdmSafeTee._lock, SubprocessSpy._lock, and core._run_lock in a background
# thread while forking to prove the child resets locks and disarms SubprocessSpy lock-free.
locks_held = threading.Event()
release_locks = threading.Event()

def _hold_locks():
    with core_mod._run_lock:
        with SubprocessSpy._lock:
            with run.console_interceptor.stdout_tee._lock:
                locks_held.set()
                release_locks.wait(timeout=10)

holder = threading.Thread(target=_hold_locks, daemon=True)
holder.start()
assert locks_held.wait(timeout=5)

pid = os.fork()
if pid == 0:
    # Child: inherited locks must be reset, SubprocessSpy disarmed, streams restored.
    assert pubrun.get_current_run() is None
    assert SubprocessSpy._installed is False
    assert sys.stdout is run.console_interceptor.original_stdout

    # Open a brand-new file (kernel reuses lowest closed FDs), write to it,
    # trigger GC so any inherited wrappers cannot flush into or close this reused FD.
    with open({str(child_file)!r}, "w", encoding="utf-8") as cf:
        cf.write("child-clean-line\\n")
        gc.collect()
        cf.write("child-after-gc\\n")

    # Run a subprocess and start/stop a child run to prove locks and hooks work cleanly.
    res = subprocess.run([sys.executable, "-c", "pass"], check=True)
    assert res.returncode == 0
    child_run = pubrun.start(
        output_dir={str(tmp_path / "child_runs")!r},
        capture={{"hardware": {{"depth": "off"}}}},
    )
    child_run.stop()
    sys.exit(0)

release_locks.set()
holder.join(timeout=5)
_, st = os.waitpid(pid, 0)
assert os.WIFEXITED(st) and os.WEXITSTATUS(st) == 0, f"child exited abnormally: {{st}}"

# Flush parent's print_buf.log before stopping so parent writes its line exactly once.
pf.flush()
pf.close()
run._print_log_file = None
run.stop()

stdout_text = (run.run_dir / "stdout.log").read_text(encoding="utf-8")
assert stdout_text.count("parent-stdout-unique-line") == 1, stdout_text

events_text = (run.run_dir / "events.jsonl").read_text(encoding="utf-8")
assert events_text.count("parent-event-unique") == 1, events_text

print_buf_text = (run.run_dir / "print_buf.log").read_text(encoding="utf-8")
assert print_buf_text.count("parent-print-unique-line") == 1, print_buf_text

child_text = open({str(child_file)!r}, encoding="utf-8").read()
assert child_text == "child-clean-line\\nchild-after-gc\\n", repr(child_text)
""",
        encoding="utf-8",
    )
    proc = subprocess.run(
        [sys.executable, str(script)],
        env=env,
        capture_output=True,
        text=True,
        timeout=45,
    )
    assert proc.returncode == 0, f"stdout={proc.stdout}\nstderr={proc.stderr}"


def test_subprocess_spy_windows_shlex_and_drain_reaping() -> None:
    """SubprocessSpy._safe_shlex_split preserves Windows backslashes and _drain reaps exited unwaited children."""
    from pubrun.capture.subprocesses import SubprocessSpy

    cmd = r"""C:\work\app.exe "C:\my dir\file.txt" 'D:\a\b'"""
    assert SubprocessSpy._safe_shlex_split(cmd, posix=False) == [
        r"C:\work\app.exe",
        r"C:\my dir\file.txt",
        r"D:\a\b",
    ]
    assert SubprocessSpy._safe_shlex_split('echo "hello world"', posix=True) == [
        "echo",
        "hello world",
    ]

    SubprocessSpy.uninstall()
    assert SubprocessSpy.install(owner="drain_test") is True
    try:
        # Launch a short-lived child and simulate an unwaited Popen resurrected in pending_running
        # whose returncode is still None until prev_poll(proc) reaps it.
        p = subprocess.Popen([sys.executable, "-c", "import sys; sys.exit(7)"])
        # Wait on OS side via os.waitpid? Better: wait briefly for exit without calling p.wait()/p.poll()
        # by polling the process state via /proc or letting the tiny child finish, then invoking _drain().
        state = SubprocessSpy._active_state
        assert state is not None
        state["pending_running"].append(p)
        deadline = time.monotonic() + 5.0
        while time.monotonic() < deadline:
            state["drain"]()
            if not state["pending_running"]:
                break
            time.sleep(0.02)
        assert len(state["pending_running"]) == 0
        recs = SubprocessSpy.get_records()
        assert len(recs) == 1
        assert recs[0]["exit_code"] == 7
        assert recs[0]["capture_state"]["status"] == "failed"
    finally:
        SubprocessSpy.uninstall(owner="drain_test")


def test_tqdm_safe_tee_writelines_flush_fast_path_and_cleanup_safety(tmp_path: Path) -> None:
    """TqdmSafeTee supports writelines, lock-free closed flush, fast-path/CR parity, and FD-safe migration/cleanup."""
    import threading

    # 1. writelines() captures all lines.
    orig = io.StringIO()
    log = io.StringIO()
    tee = TqdmSafeTee(orig, log, timestamped=False)
    tee.writelines(["alpha\n", "beta\n", "gamma"])
    tee.flush()
    assert orig.getvalue() == "alpha\nbeta\ngamma"
    assert log.getvalue() == "alpha\nbeta\ngamma\n"
    assert tee.line_count == 3

    # 2. flush() checks closed/None log_file BEFORE acquiring _lock.
    disarmed = TqdmSafeTee(io.StringIO(), None, timestamped=False)
    locked = threading.Event()
    release = threading.Event()

    def _hold() -> None:
        with disarmed._lock:
            locked.set()
            release.wait(timeout=5)

    t = threading.Thread(target=_hold, daemon=True)
    t.start()
    try:
        assert locked.wait(timeout=2)
        done = threading.Event()

        def _flush() -> None:
            disarmed.flush()
            done.set()

        tf = threading.Thread(target=_flush, daemon=True)
        tf.start()
        assert done.wait(timeout=2.0), "flush() blocked on _lock when log_file was None"
    finally:
        release.set()
        t.join(timeout=2)

    # 3. Fast path (no CR) and CRLF / split-CR / bare-CR parity.
    log2 = io.StringIO()
    tee2 = TqdmSafeTee(io.StringIO(), log2, timestamped=True)
    tee2.write("part1 ")
    tee2.write("part2\nline2\nline3")
    tee2.write("\r\n")
    tee2.write("progress 10%\rprogress 100%\r")
    tee2.write("\n")
    tee2.flush()
    out_lines = log2.getvalue().splitlines()
    assert len(out_lines) == 4
    assert out_lines[0].endswith("Z] part1 part2")
    assert out_lines[1].endswith("Z] line2")
    assert out_lines[2].endswith("Z] line3")
    assert out_lines[3].endswith("Z] progress 100%")
    assert tee2.line_count == 4

    # 4. suspend_for_migration closes handle even when flush() raises.
    class _FlushFailHandle:
        def __init__(self) -> None:
            self.closed = False

        def flush(self) -> None:
            raise OSError("flush failed")

        def close(self) -> None:
            self.closed = True

    interceptor = ConsoleInterceptor(tmp_path, mode="basic")
    fh_out = _FlushFailHandle()
    fh_err = _FlushFailHandle()
    interceptor.stdout_log = fh_out  # type: ignore[assignment]
    interceptor.stderr_log = fh_err  # type: ignore[assignment]
    interceptor.suspend_for_migration()
    assert fh_out.closed is True
    assert fh_err.closed is True
    assert interceptor.stdout_log is None
    assert interceptor.stderr_log is None

    # 5. _cleanup_resources under concurrent writers completes cleanly.
    cdir = tmp_path / "concurrent_console"
    cdir.mkdir()
    ci = ConsoleInterceptor(cdir, mode="basic")
    assert ci.start() is True
    wrote_first = threading.Event()
    stop_flag = threading.Event()
    errors: list = []

    def _writer() -> None:
        while not stop_flag.is_set():
            try:
                if ci.stdout_tee is not None:
                    ci.stdout_tee.write("concurrent line\n")
                    wrote_first.set()
            except Exception as exc:
                errors.append(exc)

    wt = threading.Thread(target=_writer, daemon=True)
    wt.start()
    try:
        assert wrote_first.wait(timeout=5.0)
        res = ci.stop()
        assert res["capture_state"]["status"] in ("complete", "partial")
    finally:
        stop_flag.set()
        wt.join(timeout=5)
    assert errors == []


def test_resource_watcher_bounds_linux_rparen_and_windows_ctypes_cache(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """ResourceWatcher validates numeric bounds, skips malformed /proc stat, and caches Windows ctypes/WinDLL."""
    import ctypes
    from types import SimpleNamespace
    import pubrun.capture.resources as resources_mod
    from pubrun.capture.resources import ResourceWatcher, set_poll_timeout

    class _FakeTracker:
        event_stream = None

    # 1. interval_seconds validation and clamping.
    for low in (0, -1, -5.5, 0.001):
        w = ResourceWatcher(_FakeTracker(), interval_seconds=low, system_metrics=False)
        assert w.interval == 0.05

    for invalid in (float("nan"), float("inf"), float("-inf"), True, False, "bad"):
        w = ResourceWatcher(_FakeTracker(), interval_seconds=invalid, system_metrics=False)  # type: ignore[arg-type]
        assert w.interval == 15.0

    # 2. max_failures validation.
    for bad_mf in (0, -3, True, False, "3"):
        w = ResourceWatcher(_FakeTracker(), interval_seconds=1.0, max_failures=bad_mf, system_metrics=False)  # type: ignore[arg-type]
        assert w.max_failures == 3

    # 3. set_poll_timeout validation.
    orig_timeout = resources_mod._poll_timeout
    try:
        for bad_t in (0, -2, float("nan"), float("inf"), True, "nope"):
            set_poll_timeout(bad_t)  # type: ignore[arg-type]
            assert resources_mod._poll_timeout == 3.0
        set_poll_timeout(7.5)
        assert resources_mod._poll_timeout == 7.5
    finally:
        resources_mod._poll_timeout = orig_timeout

    # 4. Linux _get_tree_cpu_jiffies_linux skips malformed /proc/<pid>/stat with rparen == -1.
    def _fake_open(path: str, *a, **kw):
        if str(path).endswith("/stat"):
            return io.StringIO("1234 broken_no_paren 1 2 3 4 5 6 7 8 9 10 999 888 777")
        raise OSError("not found")

    monkeypatch.setattr("builtins.open", _fake_open)
    monkeypatch.setattr(resources_mod, "_get_linux_child_pids", lambda pid: [])
    assert resources_mod._get_tree_cpu_jiffies_linux() == -1

    # 5. Windows _PROCESS_MEMORY_COUNTERS single-class reuse and cached private WinDLL.
    monkeypatch.setattr(resources_mod.sys, "platform", "win32")
    monkeypatch.setattr(resources_mod, "_WIN_RSS_API", None)
    # Remove any non-LibraryLoader ctypes.windll if present (on Windows it's a LibraryLoader).
    if hasattr(ctypes, "windll") and not isinstance(ctypes.windll, ctypes.LibraryLoader):
        monkeypatch.delattr(ctypes, "windll", raising=False)

    windll_calls = []
    seen_struct_types = []

    def _fake_get_current_process() -> int:
        return 42

    def _fake_k32_mem(handle: int, counters_ptr, size: int) -> int:
        seen_struct_types.append(type(counters_ptr._obj))
        counters_ptr._obj.WorkingSetSize = 123456
        return 1

    def _fake_windll(name: str, use_last_error: bool = False):
        windll_calls.append((name, use_last_error))
        return SimpleNamespace(
            GetCurrentProcess=_fake_get_current_process,
            K32GetProcessMemoryInfo=_fake_k32_mem,
        )

    monkeypatch.setattr(ctypes, "WinDLL", _fake_windll, raising=False)
    try:
        for _ in range(6):
            assert resources_mod._get_rss_windows() == 123456
        assert windll_calls == [("kernel32", True)]
        assert len(seen_struct_types) == 6
        assert all(t is resources_mod._PROCESS_MEMORY_COUNTERS for t in seen_struct_types)
    finally:
        resources_mod._WIN_RSS_API = None


def test_after_fork_in_child_resets_packages_filesystem_watcher_budget_and_reconcile_locks(
    tmp_path: Path,
) -> None:
    """_after_fork_in_child resets held locks/permits/events and never imports pubrun.reconcile."""
    import threading
    from types import SimpleNamespace

    import pubrun.capture.file_io as file_io_mod
    import pubrun.capture.filesystem as fs_mod
    import pubrun.capture.packages as pkg_mod
    import pubrun.tracker as tracker_mod

    # 1. Verify _after_fork_in_child never imports pubrun.reconcile when unloaded.
    src_dir = str(Path(__file__).resolve().parent.parent / "src")
    env = dict(os.environ)
    env["PYTHONPATH"] = src_dir + os.pathsep + env.get("PYTHONPATH", "")
    sub = subprocess.run(
        [
            sys.executable,
            "-c",
            (
                "import sys; import pubrun.tracker as t; "
                "assert 'pubrun.reconcile' not in sys.modules; "
                "assert 'pubrun.reconcile.base' not in sys.modules; "
                "t._after_fork_in_child(); "
                "assert 'pubrun.reconcile' not in sys.modules; "
                "assert 'pubrun.reconcile.base' not in sys.modules"
            ),
        ],
        env=env,
        capture_output=True,
        text=True,
        timeout=30,
    )
    assert sub.returncode == 0, f"stdout={sub.stdout}\nstderr={sub.stderr}"

    # 2. Simulate held locks/semaphores/events across packages, filesystem, run, and reconcile.base.
    import pubrun.reconcile.base as reconcile_base_mod

    saved_active = tracker_mod._active_run
    saved_pkg_index = pkg_mod._CACHED_INDEX
    saved_pkg_fp = pkg_mod._CACHED_FINGERPRINT
    saved_pkg_prov = pkg_mod._CACHED_PROVIDER
    saved_rec_lock = reconcile_base_mod._DEFAULT_REGISTRY_LOCK
    saved_reg_lock = reconcile_base_mod._DEFAULT_REGISTRY._lock

    held_ready = threading.Event()
    release_held = threading.Event()

    old_index = pkg_mod._DistributionIndex(
        fingerprint=("fake",),
        by_normalized_name={},
        module_to_dists={},
        metadata_errors=(),
    )
    old_stop_event = threading.Event()
    old_watcher = SimpleNamespace(
        _stop_event=old_stop_event,
        _lock=threading.Lock(),
    )
    old_hw_event = threading.Event()
    budget = file_io_mod.FileIoBudgetTracker()
    fake_run = SimpleNamespace(
        resource_watcher=old_watcher,
        _hardware_future_done=old_hw_event,
        _hardware_thread=object(),
        _file_io_budget=budget,
    )

    def _hold_all() -> None:
        # Hold RLocks and Event internal condition locks in a background thread so
        # any attempt on the calling thread to acquire or call .set() on the old
        # objects would deadlock.
        with reconcile_base_mod._DEFAULT_REGISTRY_LOCK:
            with reconcile_base_mod._DEFAULT_REGISTRY._lock:
                with old_stop_event._cond:
                    with old_hw_event._cond:
                        held_ready.set()
                        release_held.wait(timeout=10.0)

    holder = threading.Thread(target=_hold_all, daemon=True)
    try:
        pkg_mod._CACHED_INDEX = old_index
        pkg_mod._CACHED_FINGERPRINT = ("fake",)
        pkg_mod._CACHED_PROVIDER = object()
        assert old_index._files_lock.acquire(blocking=False)
        assert pkg_mod._CACHE_LOCK.acquire(blocking=False)

        # Exhaust all permits from _live_probe_sem.
        for _ in range(fs_mod._MAX_LIVE_PROBES):
            assert fs_mod._live_probe_sem.acquire(blocking=False)
        assert fs_mod._live_probe_sem.acquire(blocking=False) is False

        assert old_watcher._lock.acquire(blocking=False)
        assert budget._lock.acquire(blocking=False)

        holder.start()
        assert held_ready.wait(timeout=5.0)

        tracker_mod._active_run = fake_run  # type: ignore[assignment]
        tracker_mod._after_fork_in_child()

        # Packages cache cleared and both locks replaced and immediately usable.
        assert pkg_mod._CACHED_INDEX is None
        assert pkg_mod._CACHED_FINGERPRINT is None
        assert pkg_mod._CACHED_PROVIDER is None
        assert pkg_mod._CACHE_LOCK.acquire(blocking=False)
        pkg_mod._CACHE_LOCK.release()
        assert old_index._files_lock.acquire(blocking=False)
        old_index._files_lock.release()

        # Filesystem live-probe semaphore restored to full capacity.
        for _ in range(fs_mod._MAX_LIVE_PROBES):
            assert fs_mod._live_probe_sem.acquire(blocking=False)
        assert fs_mod._live_probe_sem.acquire(blocking=False) is False
        for _ in range(fs_mod._MAX_LIVE_PROBES):
            fs_mod._live_probe_sem.release()

        # ResourceWatcher disarmed with fresh set Event (old held Event untouched) and fresh lock.
        assert fake_run.resource_watcher is None
        assert old_watcher._stop_event is not old_stop_event
        assert old_watcher._stop_event.is_set()
        assert old_watcher._lock.acquire(blocking=False)
        old_watcher._lock.release()

        # Hardware future Event replaced and set; thread ref cleared.
        assert fake_run._hardware_future_done is not old_hw_event
        assert fake_run._hardware_future_done.is_set()
        assert fake_run._hardware_thread is None

        # FileIoBudgetTracker lock replaced and usable.
        assert budget._lock.acquire(blocking=False)
        budget._lock.release()

        # Reconcile base locks replaced and immediately acquirable while old ones are held.
        assert reconcile_base_mod._DEFAULT_REGISTRY_LOCK.acquire(blocking=False)
        reconcile_base_mod._DEFAULT_REGISTRY_LOCK.release()
        assert reconcile_base_mod._DEFAULT_REGISTRY._lock.acquire(blocking=False)
        reconcile_base_mod._DEFAULT_REGISTRY._lock.release()
    finally:
        release_held.set()
        holder.join(timeout=5.0)
        tracker_mod._active_run = saved_active
        pkg_mod._CACHED_INDEX = saved_pkg_index
        pkg_mod._CACHED_FINGERPRINT = saved_pkg_fp
        pkg_mod._CACHED_PROVIDER = saved_pkg_prov
        pkg_mod._CACHE_LOCK = threading.Lock()
        fs_mod._live_probe_sem = threading.BoundedSemaphore(fs_mod._MAX_LIVE_PROBES)
        reconcile_base_mod._DEFAULT_REGISTRY_LOCK = saved_rec_lock
        reconcile_base_mod._DEFAULT_REGISTRY._lock = saved_reg_lock


def test_console_interceptor_start_keyboard_interrupt_cleans_up_streams_and_fds(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """KeyboardInterrupt inside ConsoleInterceptor.start restores streams and closes log FDs."""
    import faulthandler
    from pubrun.capture.console import ConsoleInterceptor

    orig_stdout = sys.stdout
    orig_stderr = sys.stderr

    # Case 1: KeyboardInterrupt while opening stderr.log (after stdout.log opened).
    opened_logs = []
    real_open = open

    def _interrupt_on_stderr_open(file, mode="r", *args, **kwargs):
        if str(file).endswith("stderr.log"):
            raise KeyboardInterrupt("interrupt on stderr.log open")
        fh = real_open(file, mode, *args, **kwargs)
        if str(file).endswith("stdout.log"):
            opened_logs.append(fh)
        return fh

    monkeypatch.setattr("builtins.open", _interrupt_on_stderr_open)
    ci1 = ConsoleInterceptor(tmp_path, "basic")
    with pytest.raises(KeyboardInterrupt, match="interrupt on stderr.log open"):
        ci1.start()
    assert ci1._started is False
    assert ci1.stdout_log is None
    assert ci1.stderr_log is None
    assert len(opened_logs) == 1 and opened_logs[0].closed
    assert sys.stdout is orig_stdout
    assert sys.stderr is orig_stderr

    # Case 2: KeyboardInterrupt during faulthandler.enable (after both streams replaced).
    opened_logs_2 = []

    def _track_both_opens(file, mode="r", *args, **kwargs):
        fh = real_open(file, mode, *args, **kwargs)
        if str(file).endswith(("stdout.log", "stderr.log")):
            opened_logs_2.append(fh)
        return fh

    monkeypatch.setattr("builtins.open", _track_both_opens)
    monkeypatch.setattr(faulthandler, "is_enabled", lambda: False)

    def _interrupt_faulthandler(*args, **kwargs):
        raise KeyboardInterrupt("interrupt during faulthandler.enable")

    monkeypatch.setattr(faulthandler, "enable", _interrupt_faulthandler)
    ci2 = ConsoleInterceptor(tmp_path, "standard")
    with pytest.raises(KeyboardInterrupt, match="interrupt during faulthandler.enable"):
        ci2.start()

    assert ci2._started is False
    assert ci2.stdout_log is None
    assert ci2.stderr_log is None
    assert len(opened_logs_2) == 2 and all(fh.closed for fh in opened_logs_2)
    assert sys.stdout is orig_stdout
    assert sys.stderr is orig_stderr


@pytest.mark.parametrize("stage", ["bootstrap", "startup_manifest", "register_root"])
def test_run_init_keyboard_interrupt_rolls_back_hooks_fds_lock_and_atexit(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, stage: str
) -> None:
    """KeyboardInterrupt in Run.__init__ rolls back hooks, closes FDs, removes lock, and unregisters atexit."""
    import atexit
    import pubrun.roots as roots_mod
    import pubrun.tracker as tracker_mod
    from pubrun.capture.subprocesses import SubprocessSpy
    from pubrun.writer import ArtifactWriter

    orig_stdout = sys.stdout
    orig_stderr = sys.stderr
    saved_active = tracker_mod._active_run
    tracker_mod._active_run = None

    registered_atexit: list = []
    unregistered_atexit: list = []
    real_atexit_reg = atexit.register
    real_atexit_unreg = atexit.unregister

    def _spy_register(fn, *args, **kwargs):
        registered_atexit.append(fn)
        return real_atexit_reg(fn, *args, **kwargs)

    def _spy_unregister(fn):
        unregistered_atexit.append(fn)
        return real_atexit_unreg(fn)

    monkeypatch.setattr(atexit, "register", _spy_register)
    monkeypatch.setattr(atexit, "unregister", _spy_unregister)

    opened_log_fhs = []
    real_open = open

    def _track_log_open(file, mode="r", *args, **kwargs):
        fh = real_open(file, mode, *args, **kwargs)
        if str(file).endswith(("stdout.log", "stderr.log", "events.jsonl")):
            opened_log_fhs.append(fh)
        return fh

    monkeypatch.setattr("builtins.open", _track_log_open)

    if stage == "bootstrap":
        from pubrun.capture.signals import SignalExitCapture

        def _interrupt_sig_install(self_sig):
            raise KeyboardInterrupt("interrupt in _bootstrap_engines")

        monkeypatch.setattr(SignalExitCapture, "install", _interrupt_sig_install)
    elif stage == "startup_manifest":

        def _interrupt_startup(self_writer, *args, **kwargs):
            raise KeyboardInterrupt("interrupt in write_startup_manifest")

        monkeypatch.setattr(ArtifactWriter, "write_startup_manifest", _interrupt_startup)
    elif stage == "register_root":

        def _interrupt_register_root(*args, **kwargs):
            raise KeyboardInterrupt("interrupt in register_root")

        monkeypatch.setattr(roots_mod, "register_root", _interrupt_register_root)

    out_dir = tmp_path / f"runs_{stage}"
    try:
        with pytest.raises(KeyboardInterrupt):
            tracker_mod.Run(
                overrides={
                    "core": {"output_dir": str(out_dir)},
                    "console": {"capture_mode": "basic", "non_tty_mode": "basic"},
                    "events": {"enabled": True},
                    "capture": {
                        "hardware": {"depth": "off"},
                        "subprocesses": {"enabled": True},
                        "resources": {"depth": "off"},
                    },
                }
            )

        assert tracker_mod._active_run is None
        assert sys.stdout is orig_stdout
        assert sys.stderr is orig_stderr
        assert SubprocessSpy._installed is False
        assert len(opened_log_fhs) >= 2
        assert all(fh.closed for fh in opened_log_fhs)

        run_dirs = [p for p in out_dir.iterdir() if p.is_dir() and p.name.startswith("pubrun-")]
        assert len(run_dirs) == 1
        assert not (run_dirs[0] / ".pubrun.lock").exists()

        if stage == "register_root":
            assert len(registered_atexit) == 1
            assert registered_atexit[0] in unregistered_atexit
        else:
            assert registered_atexit == []
    finally:
        # Ensure clean global state for subsequent tests.
        for fn in registered_atexit:
            real_atexit_unreg(fn)
        tracker_mod._active_run = saved_active
        sys.stdout = orig_stdout
        sys.stderr = orig_stderr
