"""Regression tests for core lifecycle, exit recording, signal, writer, and API bugs.

Covers the bug-audit findings BUG-03, BUG-06, BUG-07, BUG-08, BUG-09, BUG-10,
BUG-29, BUG-30, BUG-31, BUG-32, BUG-33, BUG-34, and BUG-60a. Process-exit
behavior is exercised in real child interpreters so atexit, sys.excepthook,
and sys.exit run exactly as they do for a user script.
"""
import datetime
import json
import os
import signal
import subprocess
import sys
import textwrap
import threading
from pathlib import Path

import pytest

import pubrun
import pubrun.tracker as tracker_mod
from pubrun.capture import signals as signals_mod
from pubrun.capture.signals import SignalExitCapture
from pubrun.events import EventStream

PYTHON = sys.executable
SRC_DIR = str(Path(__file__).resolve().parent.parent / "src")


def _child_env(tmp_path):
    env = dict(os.environ)
    env["PYTHONPATH"] = SRC_DIR + os.pathsep + env.get("PYTHONPATH", "")
    # Keep user-level config out of the child.
    env["HOME"] = str(tmp_path)
    env["USERPROFILE"] = str(tmp_path)
    env["XDG_CONFIG_HOME"] = str(tmp_path / ".xdg")
    for key in ("PUBRUN_IMPORT_MODE", "PUBRUN_PROFILE", "PUBRUN_META_REF"):
        env.pop(key, None)
    return env


def _run_script(tmp_path, body, args=(), timeout=60):
    script = tmp_path / "child_script.py"
    script.write_text(textwrap.dedent(body), encoding="utf-8")
    return subprocess.run(
        [PYTHON, str(script), *args],
        cwd=str(tmp_path),
        env=_child_env(tmp_path),
        capture_output=True,
        text=True,
        timeout=timeout,
    )


def _only_manifest(base):
    manifests = sorted(Path(base).glob("*/manifest.json"))
    assert len(manifests) == 1, f"expected one run under {base}, found {manifests}"
    return json.loads(manifests[0].read_text(encoding="utf-8"))


# =============================================================================
# BUG-03: exception and sys.exit outcome recording
# =============================================================================

class TestExitOutcomeRecording:
    def test_unhandled_exception_records_failed_and_exit_code_1(self, tmp_path):
        res = _run_script(tmp_path, """
            import pubrun
            raise RuntimeError("boom")
        """)
        assert res.returncode == 1
        assert "RuntimeError: boom" in res.stderr
        m = _only_manifest(tmp_path / "runs")
        assert m["status"]["outcome"] == "failed"
        assert m["signals"]["exit_code"] == 1
        assert "RuntimeError" in m["signals"]["exit_exception"]

    def test_sys_exit_nonzero_records_failed_and_code(self, tmp_path):
        res = _run_script(tmp_path, """
            import sys, pubrun
            sys.exit(42)
        """)
        assert res.returncode == 42
        m = _only_manifest(tmp_path / "runs")
        assert m["status"]["outcome"] == "failed"
        assert m["signals"]["exit_code"] == 42

    def test_sys_exit_zero_records_completed(self, tmp_path):
        res = _run_script(tmp_path, """
            import sys, pubrun
            sys.exit(0)
        """)
        assert res.returncode == 0
        m = _only_manifest(tmp_path / "runs")
        assert m["status"]["outcome"] == "completed"
        assert m["signals"]["exit_code"] == 0

    def test_later_sys_exit_overwrites_caught_earlier_one(self, tmp_path):
        res = _run_script(tmp_path, """
            import sys, pubrun
            try:
                sys.exit(5)
            except SystemExit:
                pass
            sys.exit(0)
        """)
        assert res.returncode == 0
        m = _only_manifest(tmp_path / "runs")
        assert m["signals"]["exit_code"] == 0
        assert m["status"]["outcome"] == "completed"

    def test_sys_exit_string_message_is_redacted_and_code_1(self, tmp_path):
        res = _run_script(tmp_path, """
            import sys, pubrun
            sys.exit("fatal: password=hunter2")
        """)
        assert res.returncode == 1
        m = _only_manifest(tmp_path / "runs")
        assert m["signals"]["exit_code"] == 1
        assert m["status"]["outcome"] == "failed"
        assert "hunter2" not in json.dumps(m["signals"])

    def test_keyboard_interrupt_records_interrupted(self, tmp_path):
        res = _run_script(tmp_path, """
            import pubrun
            raise KeyboardInterrupt
        """)
        assert res.returncode != 0
        m = _only_manifest(tmp_path / "runs")
        assert m["status"]["outcome"] == "interrupted"

    def test_normal_return_records_completed(self, tmp_path):
        res = _run_script(tmp_path, """
            import pubrun
            x = 1 + 1
        """)
        assert res.returncode == 0
        m = _only_manifest(tmp_path / "runs")
        assert m["status"]["outcome"] == "completed"
        assert m["signals"]["exit_code"] == 0

    def test_builtin_exit_nonzero_records_failed_and_code(self, tmp_path):
        res = _run_script(tmp_path, """
            import pubrun
            exit(4)
        """)
        assert res.returncode == 4
        m = _only_manifest(tmp_path / "runs")
        assert m["status"]["outcome"] == "failed"
        assert m["signals"]["exit_code"] == 4

    def test_builtin_exit_keyword_code_records_failed_and_code(self, tmp_path):
        res = _run_script(tmp_path, """
            import pubrun
            exit(code=4)
        """)
        assert res.returncode == 4
        m = _only_manifest(tmp_path / "runs")
        assert m["status"]["outcome"] == "failed"
        assert m["signals"]["exit_code"] == 4

    def test_builtin_quit_nonzero_records_failed_and_code(self, tmp_path):
        res = _run_script(tmp_path, """
            import pubrun
            quit(6)
        """)
        assert res.returncode == 6
        m = _only_manifest(tmp_path / "runs")
        assert m["status"]["outcome"] == "failed"
        assert m["signals"]["exit_code"] == 6

    def test_builtin_exit_no_arg_records_completed_and_zero(self, tmp_path):
        res = _run_script(tmp_path, """
            import pubrun
            exit()
        """)
        assert res.returncode == 0
        m = _only_manifest(tmp_path / "runs")
        assert m["status"]["outcome"] == "completed"
        assert m["signals"]["exit_code"] == 0

    def test_builtin_exit_after_two_stopped_runs_exits_and_preserves_repr(self, tmp_path):
        res = _run_script(tmp_path, """
            import builtins
            import pubrun.noauto as pubrun

            for i in range(2):
                run = pubrun.start(capture={"hardware": {"depth": "off"}})
                pubrun.stop()

            print(repr(builtins.exit), flush=True)
            exit(3)
        """)
        assert res.returncode == 3
        assert "exit" in res.stdout.lower()
        manifests = sorted((tmp_path / "runs").glob("*/manifest.json"))
        assert len(manifests) == 2
        for mf in manifests:
            m = json.loads(mf.read_text(encoding="utf-8"))
            assert m["status"]["outcome"] == "completed"
            assert m["signals"]["exit_code"] == 0

    def test_raise_system_exit_nonzero_in_main_module(self, tmp_path):
        res = _run_script(tmp_path, """
            import pubrun
            raise SystemExit(3)
        """)
        assert res.returncode == 3
        m = _only_manifest(tmp_path / "runs")
        if sys.version_info >= (3, 12):
            assert m["signals"]["exit_code"] == 3
            assert m["status"]["outcome"] == "failed"
        else:
            assert m["signals"]["exit_code"] is None

    def test_raise_system_exit_main_idiom(self, tmp_path):
        res = _run_script(tmp_path, """
            import pubrun

            def main():
                return 2

            raise SystemExit(main())
        """)
        assert res.returncode == 2
        m = _only_manifest(tmp_path / "runs")
        if sys.version_info >= (3, 12):
            assert m["signals"]["exit_code"] == 2
            assert m["status"]["outcome"] == "failed"
        else:
            assert m["signals"]["exit_code"] is None

    def test_raise_system_exit_zero_in_main_module(self, tmp_path):
        res = _run_script(tmp_path, """
            import pubrun
            raise SystemExit(0)
        """)
        assert res.returncode == 0
        m = _only_manifest(tmp_path / "runs")
        assert m["status"]["outcome"] == "completed"
        if sys.version_info >= (3, 12):
            assert m["signals"]["exit_code"] == 0
        else:
            assert m["signals"]["exit_code"] is None

    def test_caught_raise_system_exit_then_normal_end_records_zero(self, tmp_path):
        res = _run_script(tmp_path, """
            import pubrun
            try:
                raise SystemExit(5)
            except SystemExit:
                pass
            x = 1 + 1
        """)
        assert res.returncode == 0
        m = _only_manifest(tmp_path / "runs")
        assert m["signals"]["exit_code"] == 0
        assert m["status"]["outcome"] == "completed"

    def test_caught_raise_system_exit_then_sys_exit_zero_records_zero(self, tmp_path):
        res = _run_script(tmp_path, """
            import sys, pubrun
            try:
                raise SystemExit(5)
            except SystemExit:
                pass
            sys.exit(0)
        """)
        assert res.returncode == 0
        m = _only_manifest(tmp_path / "runs")
        assert m["signals"]["exit_code"] == 0
        assert m["status"]["outcome"] == "completed"

    def test_caught_raise_system_exit_then_deep_raise_records_none(self, tmp_path):
        res = _run_script(tmp_path, """
            import pubrun

            def deep():
                raise SystemExit(7)

            try:
                raise SystemExit(5)
            except SystemExit:
                pass
            deep()
        """)
        assert res.returncode == 7
        m = _only_manifest(tmp_path / "runs")
        assert m["signals"]["exit_code"] is None

    def test_deep_helper_raise_system_exit_records_none(self, tmp_path):
        res = _run_script(tmp_path, """
            import pubrun

            def deep():
                raise SystemExit(7)

            deep()
        """)
        assert res.returncode == 7
        m = _only_manifest(tmp_path / "runs")
        assert m["signals"]["exit_code"] is None

    def test_python_m_module_normal_end_records_zero(self, tmp_path):
        mod_file = tmp_path / "child_mod.py"
        mod_file.write_text(
            textwrap.dedent("""
                import pubrun
                x = 1 + 1
            """),
            encoding="utf-8",
        )
        res = subprocess.run(
            [PYTHON, "-m", "child_mod"],
            cwd=str(tmp_path),
            env=_child_env(tmp_path),
            capture_output=True,
            text=True,
            timeout=60,
        )
        assert res.returncode == 0, f"stderr: {res.stderr}"
        m = _only_manifest(tmp_path / "runs")
        assert m["signals"]["exit_code"] == 0
        assert m["status"]["outcome"] == "completed"


class TestSysExitWrapperContract:
    def test_install_wraps_and_uninstall_restores_sys_exit(self):
        original = sys.exit
        cap = SignalExitCapture()
        cap.install()
        try:
            assert sys.exit is not original
            with pytest.raises(SystemExit) as info:
                sys.exit(7)
            assert info.value.code == 7
            assert cap.get_records()["exit_code"] == 7
        finally:
            cap.uninstall()
        assert sys.exit is original

    def test_uninstall_keeps_third_party_sys_exit(self):
        original = sys.exit
        cap = SignalExitCapture()
        cap.install()

        def third_party_exit(*args):
            raise SystemExit(*args)

        sys.exit = third_party_exit
        try:
            cap.uninstall()
            assert sys.exit is third_party_exit
        finally:
            sys.exit = original

    def test_inactive_wrapper_passes_through_without_recording(self):
        original = sys.exit
        cap = SignalExitCapture()
        cap.install()
        wrapper = sys.exit
        cap.uninstall()
        try:
            with pytest.raises(SystemExit) as info:
                wrapper(9)
            assert info.value.code == 9
            assert cap.get_records()["exit_code"] is None
        finally:
            sys.exit = original

    def test_install_failure_rolls_back_sys_exit_and_excepthook(self, monkeypatch):
        original_exit = sys.exit
        original_hook = sys.excepthook
        cap = SignalExitCapture()

        def failing_install():
            raise RuntimeError("install failed")

        monkeypatch.setattr(cap, "_install_sys_exit", failing_install)
        with pytest.raises(RuntimeError):
            cap.install()
        assert sys.exit is original_exit
        assert sys.excepthook is original_hook
        assert cap.get_records()["capture_state"]["status"] == "failed"

    def test_sys_exit_on_worker_thread_is_not_recorded(self):
        cap = SignalExitCapture()
        cap.install()
        try:
            def worker():
                try:
                    sys.exit(3)
                except SystemExit:
                    pass

            t = threading.Thread(target=worker)
            t.start()
            t.join()
            assert cap.get_records()["exit_code"] is None
        finally:
            cap.uninstall()


# =============================================================================
# BUG-08: signal handler deadlock and re-entrant finalization
# =============================================================================

@pytest.mark.skipif(not hasattr(signal, "SIGUSR1"), reason="POSIX signals required")
class TestSignalSafety:
    def test_signal_recorded_while_capture_lock_is_held(self):
        received = []
        previous = signal.signal(signal.SIGUSR1, lambda s, f: received.append(s))
        cap = SignalExitCapture()
        try:
            cap.install()
            done = threading.Event()

            def deliver():
                with cap._lock:
                    os.kill(os.getpid(), signal.SIGUSR1)
                done.set()

            worker = threading.Thread(target=deliver, daemon=True)
            worker.start()
            worker.join(timeout=10)
            assert done.is_set(), "signal delivery deadlocked against capture lock"
            names = [r["signal_name"] for r in cap.get_records()["signals_received"]]
            assert "SIGUSR1" in names
            assert received == [signal.SIGUSR1]
        finally:
            cap.uninstall()
            signal.signal(signal.SIGUSR1, previous)

    def test_sigterm_while_main_thread_holds_lock_finalizes(self, tmp_path):
        res = _run_script(tmp_path, """
            import os, signal, pubrun
            run = pubrun.get_current_run()
            with run.signal_capture._lock:
                os.kill(os.getpid(), signal.SIGTERM)
        """, timeout=30)
        assert res.returncode == -signal.SIGTERM
        m = _only_manifest(tmp_path / "runs")
        names = [r["signal_name"] for r in m["signals"]["signals_received"]]
        assert "SIGTERM" in names
        assert m["status"]["outcome"] == "interrupted"

    def test_nested_finalize_does_not_reenter_write_artifacts(self, monkeypatch):
        calls = []

        class FakeWriter:
            def write_artifacts(self):
                calls.append("write")
                signals_mod._finalize_active_run()

        class FakeRun:
            writer = FakeWriter()

        monkeypatch.setattr(tracker_mod, "_active_run", FakeRun())
        signals_mod._finalize_active_run()
        assert calls == ["write"]
        # The latch is released afterwards, so a later finalization still runs.
        signals_mod._finalize_active_run()
        assert calls == ["write", "write"]


# =============================================================================
# BUG-29 and BUG-10: output_base_dir, stop() ordering, override accumulation
# =============================================================================

class TestRunLifecycle:
    def test_filesystem_output_dir_present_in_manifest(self, tmp_path):
        out = tmp_path / "out"
        run = pubrun.start(output_dir=str(out))
        hw = run._hardware_future_done
        if hw is not None:
            hw.wait(timeout=10)
        run.stop()
        m = json.loads((run.run_dir / "manifest.json").read_text(encoding="utf-8"))
        assert "output_dir" in m["filesystem"]
        assert m["filesystem"]["output_dir"]["path"] == str(out)

    def test_stop_unpublishes_active_run_before_finalization(self, tmp_path, monkeypatch):
        run = pubrun.start(output_dir=str(tmp_path / "out"))
        seen = []
        original = run._finalize_state

        def spy():
            seen.append(pubrun.get_current_run())
            original()

        monkeypatch.setattr(run, "_finalize_state", spy)
        run.stop()
        assert seen and seen[0] is None
        assert pubrun.get_current_run() is None

    def test_repeated_start_preserves_prior_api_overrides(self, tmp_path):
        out = tmp_path / "out"
        overrides = {"events": {"flush_interval_events": 7}}
        run = pubrun.start(output_dir=str(out), **overrides)
        try:
            again = pubrun.start(methods={"format": "latex"})
            assert again is run
            assert run.config["events"]["flush_interval_events"] == 7
            assert run.config["methods"]["format"] == "latex"
            assert run.config["core"]["output_dir"] == str(out)
            # The caller's dict is not mutated by normalization.
            assert overrides == {"events": {"flush_interval_events": 7}}
            run.stop()
        finally:
            run.stop()
        assert (run.run_dir / "methods.tex").exists()

    def test_migration_updates_output_base_dir(self, tmp_path):
        first = tmp_path / "first"
        second = tmp_path / "second"
        run = pubrun.start(output_dir=str(first))
        try:
            pubrun.start(output_dir=str(second))
            assert run.run_dir.parent == second
            assert Path(run.output_base_dir) == second
            run.stop()
        finally:
            run.stop()
        assert (second / run.run_dir.name / "manifest.json").exists()

    def test_core_start_active_branch_forwards_overrides(self, tmp_path):
        run = pubrun.start(output_dir=str(tmp_path / "out"))
        try:
            again = pubrun.start(events={"flush_interval_events": 3})
            assert again is run
            assert run.ref_count == 2
            assert run.config["events"]["flush_interval_events"] == 3
            run.stop()
        finally:
            run.stop()


# =============================================================================
# BUG-09: writer serialization and startup isolation
# =============================================================================

class TestWriterSerialization:
    def test_path_and_date_config_values_write_all_artifacts(self, tmp_path):
        out = tmp_path / "out"
        run = pubrun.start(
            output_dir=out,  # a pathlib.Path, not a str
            notes={"day": datetime.date(2026, 1, 2), "at": datetime.datetime(2026, 1, 2, 3, 4, 5)},
        )
        assert run._outcome != "ghost"
        assert run.run_dir.parent == out
        run.stop()
        cfg = json.loads((run.run_dir / "config.resolved.json").read_text(encoding="utf-8"))
        assert cfg["core"]["output_dir"] == str(out)
        assert cfg["notes"]["day"] == "2026-01-02"
        assert cfg["notes"]["at"] == "2026-01-02 03:04:05"
        m = json.loads((run.run_dir / "manifest.json").read_text(encoding="utf-8"))
        assert m["status"]["outcome"] == "completed"
        assert (run.run_dir / "methods.md").exists()

    def test_startup_config_write_failure_keeps_run_out_of_ghost_mode(self, tmp_path, monkeypatch):
        from pubrun import writer as writer_mod

        def failing_config_write(self, out_dir, *, stage):
            raise OSError("disk full for config")

        monkeypatch.setattr(writer_mod.ArtifactWriter, "_write_config_if_needed", failing_config_write)
        run = pubrun.start(output_dir=str(tmp_path / "out"))
        assert run._outcome != "ghost"
        assert pubrun.get_current_run() is run
        assert (run.run_dir / "manifest.json").exists()
        assert "disk full" in (run.writer.last_error or "")
        run.stop()
        m = json.loads((run.run_dir / "manifest.json").read_text(encoding="utf-8"))
        assert m["status"]["outcome"] == "completed"

    def test_finalize_config_write_failure_still_writes_manifest(self, tmp_path, monkeypatch):
        from pubrun import writer as writer_mod
        run = pubrun.start(output_dir=str(tmp_path / "out"))

        def failing_config_write(self, out_dir, *, stage):
            raise OSError("config unwritable")

        monkeypatch.setattr(writer_mod.ArtifactWriter, "_write_config_if_needed", failing_config_write)
        run.stop()
        m = json.loads((run.run_dir / "manifest.json").read_text(encoding="utf-8"))
        assert m["status"]["outcome"] == "completed"
        assert (run.run_dir / "methods.md").exists()


# =============================================================================
# BUG-60a: EventStream close safety
# =============================================================================

class _FlushFailingFile:
    def __init__(self, exc):
        self.exc = exc
        self.closed = False

    def writelines(self, lines):
        pass

    def write(self, line):
        pass

    def flush(self):
        raise self.exc

    def close(self):
        self.closed = True


class TestEventStreamClose:
    def test_close_releases_descriptor_when_flush_raises_oserror(self, tmp_path):
        es = EventStream(tmp_path, config={"events": {}})
        fake = _FlushFailingFile(OSError("disk gone"))
        es._file = fake
        es.close()
        assert fake.closed is True
        assert es._file is None

    def test_close_releases_descriptor_when_flush_raises_baseexception(self, tmp_path):
        es = EventStream(tmp_path, config={"events": {}})
        fake = _FlushFailingFile(KeyboardInterrupt())
        es._file = fake
        with pytest.raises(KeyboardInterrupt):
            es.close()
        assert fake.closed is True
        assert es._file is None

    def test_migrate_releases_old_descriptor_when_flush_raises(self, tmp_path):
        es = EventStream(tmp_path, config={"events": {}})
        fake = _FlushFailingFile(OSError("disk gone"))
        es._file = fake
        new_dir = tmp_path / "moved"
        new_dir.mkdir()
        es.migrate_directory(new_dir)
        try:
            assert fake.closed is True
            assert es.stream_path == new_dir / "events.jsonl"
            assert es._file is not None
        finally:
            es.close()

    def test_concurrent_emit_and_close_is_safe(self, tmp_path):
        es = EventStream(tmp_path, config={"events": {"flush_interval_events": 5}})
        errors = []
        stop = threading.Event()

        def emitter():
            try:
                while not stop.is_set():
                    es.emit("annotation", name="x")
                    es.emit("resource_sample", payload={"n": 1})
            except Exception as exc:
                errors.append(exc)

        threads = [threading.Thread(target=emitter) for _ in range(4)]
        for t in threads:
            t.start()
        es.close()
        stop.set()
        for t in threads:
            t.join(timeout=10)
        assert errors == []
        assert es._file is None
        for line in (tmp_path / "events.jsonl").read_text(encoding="utf-8").splitlines():
            json.loads(line)


# =============================================================================
# BUG-07: auto-start under python -m
# =============================================================================

class TestPythonDashMBoot:
    def _make_pkg(self, root, name, init_body, main_body):
        pkg = root / name
        pkg.mkdir()
        (pkg / "__init__.py").write_text(textwrap.dedent(init_body), encoding="utf-8")
        (pkg / "__main__.py").write_text(textwrap.dedent(main_body), encoding="utf-8")

    def _run_module(self, tmp_path, *args):
        env = _child_env(tmp_path)
        env["PYTHONPATH"] = SRC_DIR + os.pathsep + str(tmp_path)
        return subprocess.run(
            [PYTHON, "-m", *args], cwd=str(tmp_path), env=env,
            capture_output=True, text=True, timeout=60,
        )

    def test_user_package_importing_pubrun_in_init_autostarts(self, tmp_path):
        self._make_pkg(
            tmp_path, "userpkg_init",
            "import pubrun\nRUN = pubrun.get_current_run()\n",
            "from userpkg_init import RUN\nprint('ACTIVE', RUN is not None)\n",
        )
        res = self._run_module(tmp_path, "userpkg_init")
        assert res.returncode == 0, res.stderr
        assert "ACTIVE True" in res.stdout
        assert len(list((tmp_path / "runs").glob("*/manifest.json"))) == 1

    def test_user_package_importing_pubrun_in_main_autostarts(self, tmp_path):
        self._make_pkg(
            tmp_path, "userpkg_main", "",
            "import pubrun\nprint('ACTIVE', pubrun.get_current_run() is not None)\n",
        )
        res = self._run_module(tmp_path, "userpkg_main")
        assert res.returncode == 0, res.stderr
        assert "ACTIVE True" in res.stdout

    def test_python_dash_m_pubrun_does_not_autostart(self, tmp_path):
        empty = tmp_path / "empty"
        empty.mkdir()
        res = self._run_module(tmp_path, "pubrun", "status", "--dir", str(empty))
        assert res.returncode == 0, res.stderr
        assert not (tmp_path / "runs").exists()
        assert list(empty.iterdir()) == []


# =============================================================================
# BUG-30: diff default ignores
# =============================================================================

class TestDiffIgnores:
    def _write_manifest(self, d, run_id, pid, extra):
        d.mkdir()
        manifest = {"schema_version": "1", "run": {"run_id": run_id}, "process": {"pid": pid}}
        manifest.update(extra)
        (d / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")

    def test_diff_default_uses_ignore_standard(self, tmp_path):
        a, b = tmp_path / "a", tmp_path / "b"
        self._write_manifest(a, "aaaa", 1, {"user": {"value": 1}})
        self._write_manifest(b, "bbbb", 2, {"user": {"value": 2}})
        delta = pubrun.diff(str(a), str(b))
        changed = set(delta["modified"]) | set(delta["added"]) | set(delta["removed"])
        assert not any(k.startswith("run.run_id") for k in changed)
        assert not any(k.startswith("process.pid") for k in changed)
        assert any(k.startswith("user.value") for k in changed)

    def test_explicit_ignores_override_default(self, tmp_path):
        a, b = tmp_path / "a", tmp_path / "b"
        self._write_manifest(a, "aaaa", 1, {})
        self._write_manifest(b, "bbbb", 2, {})
        delta = pubrun.diff(str(a), str(b), ignores=[])
        assert any(k.startswith("run.run_id") for k in delta["modified"])


# =============================================================================
# BUG-31: audit_run and tracked_run outcome classification
# =============================================================================

class TestDecoratorAndContextOutcomes:
    def _stop_outcomes(self, monkeypatch):
        outcomes = []
        original = tracker_mod.Run.stop

        def spy(self, outcome="completed"):
            outcomes.append(outcome)
            return original(self, outcome=outcome)

        monkeypatch.setattr(tracker_mod.Run, "stop", spy)
        return outcomes

    @pytest.mark.parametrize("exc, expected", [
        (KeyboardInterrupt(), "interrupted"),
        (SystemExit(0), "completed"),
        (SystemExit(None), "completed"),
        (SystemExit(2), "failed"),
        (SystemExit(True), "failed"),
        (ValueError("bad"), "failed"),
    ])
    def test_audit_run_stops_and_classifies(self, tmp_path, monkeypatch, exc, expected):
        outcomes = self._stop_outcomes(monkeypatch)

        @pubrun.audit_run(output_dir=str(tmp_path / "out"))
        def work():
            raise exc

        with pytest.raises(type(exc)):
            work()
        assert outcomes == [expected]
        assert pubrun.get_current_run() is None
        m = _only_manifest(tmp_path / "out")
        assert m["status"]["outcome"] == expected

    def test_audit_run_releases_ref_count_on_keyboard_interrupt(self, tmp_path):
        outer = pubrun.start(output_dir=str(tmp_path / "out"))
        try:
            @pubrun.audit_run()
            def work():
                raise KeyboardInterrupt

            with pytest.raises(KeyboardInterrupt):
                work()
            assert outer.ref_count == 1
        finally:
            outer.stop()

    def test_audit_run_success_completes(self, tmp_path):
        @pubrun.audit_run(output_dir=str(tmp_path / "out"))
        def work():
            return 5

        assert work() == 5
        assert _only_manifest(tmp_path / "out")["status"]["outcome"] == "completed"

    @pytest.mark.parametrize("exc, expected", [
        (KeyboardInterrupt(), "interrupted"),
        (SystemExit(0), "completed"),
        (SystemExit(4), "failed"),
        (RuntimeError("x"), "failed"),
    ])
    def test_tracked_run_classifies(self, tmp_path, exc, expected):
        with pytest.raises(type(exc)):
            with pubrun.tracked_run(output_dir=str(tmp_path / "out")):
                raise exc
        m = _only_manifest(tmp_path / "out")
        assert m["status"]["outcome"] == expected

    def test_tracked_run_records_system_exit_code(self, tmp_path):
        with pytest.raises(SystemExit):
            with pubrun.tracked_run(output_dir=str(tmp_path / "out")):
                raise SystemExit(4)
        m = _only_manifest(tmp_path / "out")
        assert m["signals"]["exit_code"] == 4


# =============================================================================
# BUG-06 and BUG-33: explicit subprocess wrappers and popen iteration
# =============================================================================

def _manual_records(run):
    return list(getattr(run, "manual_subprocess_records", []))


class TestExplicitSubprocessWrappers:
    def test_run_splits_string_command_and_redacts_argv(self, tmp_path):
        run = pubrun.start(output_dir=str(tmp_path / "out"))
        try:
            res = pubrun.subprocess.run("echo hello --password=hunter2", shell=True,
                                        capture_output=True, text=True)
            assert res.returncode == 0
            rec = _manual_records(run)[-1]
            assert rec["argv"][0] == "echo"
            assert rec["argv"][1] == "hello"
            assert "--password=[REDACTED]" in rec["argv"]
            assert "hunter2" not in json.dumps(rec)
        finally:
            run.stop()

    def test_run_called_process_error_records_returncode_and_redacts(self, tmp_path):
        run = pubrun.start(output_dir=str(tmp_path / "out"))
        try:
            with pytest.raises(subprocess.CalledProcessError):
                pubrun.subprocess.run(
                    [PYTHON, "-c", "import sys; sys.exit(6)", "--token", "s3cr3t"], check=True
                )
            rec = _manual_records(run)[-1]
            assert rec["exit_code"] == 6
            assert "CalledProcessError" in rec["error"]
            dumped = json.dumps(rec)
            assert "s3cr3t" not in dumped
        finally:
            run.stop()

    def test_popen_string_command_split_and_redacted(self, tmp_path):
        run = pubrun.start(output_dir=str(tmp_path / "out"))
        try:
            proc = pubrun.subprocess.Popen("echo hi --api-key=abc123", shell=True,
                                           stdout=subprocess.PIPE)
            proc.communicate()
            rec = _manual_records(run)[-1]
            assert rec["argv"][:2] == ["echo", "hi"]
            assert "abc123" not in json.dumps(rec)
            assert rec["exit_code"] == 0
        finally:
            run.stop()

    def test_popen_launch_failure_redacted(self, tmp_path):
        run = pubrun.start(output_dir=str(tmp_path / "out"))
        try:
            with pytest.raises(OSError):
                pubrun.subprocess.Popen(["/nonexistent/binary-xyz", "--password=hunter2"])
            rec = _manual_records(run)[-1]
            assert rec["exit_code"] is None
            assert "hunter2" not in json.dumps(rec)
        finally:
            run.stop()

    @pytest.mark.skipif(sys.platform == "win32", reason="POSIX shell command")
    def test_os_popen_wrapper_iterates_and_redacts(self, tmp_path):
        run = pubrun.start(output_dir=str(tmp_path / "out"))
        try:
            with pubrun.popen("printf 'a\\nb\\nc\\n'; true --password=hunter2") as pipe:
                first = next(pipe)
                rest = [line for line in pipe]
            assert first == "a\n"
            assert rest == ["b\n", "c\n"]
            rec = _manual_records(run)[-1]
            assert rec["argv"][0] == "printf"
            assert "hunter2" not in json.dumps(rec)
            assert rec["exit_code"] == 0
        finally:
            run.stop()

    @pytest.mark.skipif(sys.platform == "win32", reason="POSIX shell command")
    def test_os_popen_for_loop(self, tmp_path):
        run = pubrun.start(output_dir=str(tmp_path / "out"))
        try:
            pipe = pubrun.popen("printf 'x\\ny\\n'")
            lines = [line.strip() for line in pipe]
            pipe.close()
            assert lines == ["x", "y"]
        finally:
            run.stop()


# =============================================================================
# BUG-32: pubrun.print logging targets
# =============================================================================

class TestPubrunPrint:
    def _log(self, run):
        p = run.run_dir / "stdout.log"
        return p.read_text(encoding="utf-8") if p.exists() else ""

    def test_print_to_other_stream_is_not_logged(self, tmp_path, capsys):
        import io
        run = pubrun.start(output_dir=str(tmp_path / "out"))
        try:
            buf = io.StringIO()
            pubrun.print("to-buffer", file=buf)
            pubrun.print("to-stderr", file=sys.stderr)
            pubrun.print("to-stdout")
            assert buf.getvalue() == "to-buffer\n"
            log = self._log(run)
            assert "to-buffer" not in log
            assert "to-stderr" not in log
            assert "to-stdout" in log
        finally:
            run.stop()

    def test_print_inside_paused_is_not_logged(self, tmp_path, capsys):
        run = pubrun.start(output_dir=str(tmp_path / "out"))
        try:
            with pubrun.paused():
                pubrun.print("hidden-line")
            pubrun.print("visible-line")
            log = self._log(run)
            assert "hidden-line" not in log
            assert "visible-line" in log
        finally:
            run.stop()

    def test_print_with_active_console_tee_is_logged_once(self, tmp_path):
        # The child auto-starts at import, so console capture is configured
        # through the project config file rather than a later start() call.
        (tmp_path / ".pubrun.toml").write_text(
            '[console]\ncapture_mode = "basic"\nnon_tty_mode = "basic"\n', encoding="utf-8"
        )
        res = _run_script(tmp_path, """
            import pubrun
            run = pubrun.get_current_run()
            assert run.console_interceptor.stdout_tee is not None
            pubrun.print("dup-marker")
        """)
        assert res.returncode == 0, res.stderr
        assert res.stdout.count("dup-marker") == 1
        _only_manifest(tmp_path / "runs")
        run_dir = next((tmp_path / "runs").iterdir())
        log = (run_dir / "stdout.log").read_text(encoding="utf-8")
        assert log.count("dup-marker") == 1


# =============================================================================
# BUG-34: phase lazy binding, filename sanitization, profiler cleanup
# =============================================================================

class TestPhase:
    def test_phase_binds_run_lazily_in_enter(self, tmp_path):
        ph = pubrun.phase("late")
        assert pubrun.get_current_run() is None
        run = pubrun.start(output_dir=str(tmp_path / "out"))
        try:
            with ph:
                assert ph.run_tracker is run
        finally:
            run.stop()
        events = (run.run_dir / "events.jsonl").read_text(encoding="utf-8")
        assert '"phase_start"' in events and '"late"' in events

    def test_phase_profile_filename_is_sanitized(self, tmp_path):
        out = tmp_path / "out"
        run = pubrun.start(output_dir=str(out), capture={"profiling": {"enabled": True, "backend": "cprofile"}})
        try:
            with pubrun.phase("../../bad:name"):
                sum(range(100))
        finally:
            run.stop()
        profiles = list(run.run_dir.glob("profile-*.prof"))
        assert len(profiles) == 1
        assert profiles[0].parent == run.run_dir
        assert "/" not in profiles[0].name[len("profile-"):]
        assert ".." not in profiles[0].name
        assert ":" not in profiles[0].name
        assert not list(tmp_path.rglob("bad*name*.prof")) or all(
            p.parent == run.run_dir for p in tmp_path.rglob("*.prof")
        )
        events = [json.loads(line) for line in
                  (run.run_dir / "events.jsonl").read_text(encoding="utf-8").splitlines()]
        saved = [e for e in events if e["type"] == "profile_saved"]
        assert saved and saved[0]["name"] == "../../bad:name"
        assert saved[0]["payload"]["path"] == profiles[0].name

    def test_phase_name_with_no_safe_characters_falls_back(self, tmp_path):
        run = pubrun.start(output_dir=str(tmp_path / "out"),
                           capture={"profiling": {"enabled": True, "backend": "cprofile"}})
        try:
            with pubrun.phase("..."):
                pass
        finally:
            run.stop()
        assert [p.name for p in run.run_dir.glob("profile-*.prof")] == ["profile-phase.prof"]

    def test_yappi_released_when_run_stops_inside_phase(self, tmp_path, monkeypatch):
        import types
        state = {"running": False, "stops": 0}
        fake = types.ModuleType("yappi")

        def start():
            state["running"] = True

        def stop():
            state["running"] = False
            state["stops"] += 1

        fake.start = start
        fake.stop = stop
        fake.get_func_stats = lambda: types.SimpleNamespace(save=lambda *a, **k: None)
        fake.clear_stats = lambda: None
        monkeypatch.setitem(sys.modules, "yappi", fake)
        monkeypatch.setattr(pubrun.phase, "_yappi_active", False, raising=False)

        run = pubrun.start(output_dir=str(tmp_path / "out"),
                           capture={"profiling": {"enabled": True, "backend": "yappi"}})
        with pubrun.phase("inner"):
            assert state["running"] is True
            run.stop()
        assert state["running"] is False
        assert state["stops"] == 1
        assert pubrun.phase._yappi_active is False


# =============================================================================
# BUG-C1: non-dict config overrides and unexpected bootstrap rollback
# =============================================================================

class TestNonDictConfigAndBootstrapRollback:
    def test_non_dict_events_and_capture_overrides_do_not_crash_or_leak_hooks(self, tmp_path):
        from pubrun.capture.subprocesses import SubprocessSpy

        run1 = pubrun.start(
            output_dir=str(tmp_path / "out1"),
            capture={"subprocesses": {"enabled": True}},
            events="bad",
        )
        try:
            assert run1._outcome != "ghost"
            assert run1.is_active is True
            assert SubprocessSpy._installed is True
        finally:
            run1.stop()
        assert SubprocessSpy._installed is False
        assert not (run1.run_dir / tracker_mod.Run.LOCK_FILENAME).exists()

        run2 = pubrun.start(output_dir=str(tmp_path / "out2"), capture="bad")
        try:
            assert run2._outcome != "ghost"
            assert run2.is_active is True
        finally:
            run2.stop()
        assert SubprocessSpy._installed is False
        assert not (run2.run_dir / tracker_mod.Run.LOCK_FILENAME).exists()

        run3 = pubrun.start(
            output_dir=str(tmp_path / "out3"),
            capture={
                "hardware": "bad",
                "packages": "bad",
                "subprocesses": "bad",
                "resources": "bad",
                "signals": "bad",
            },
        )
        try:
            assert run3._outcome != "ghost"
        finally:
            run3.stop()
        assert SubprocessSpy._installed is False

    def test_unexpected_bootstrap_exception_rolls_back_hooks_lock_and_enters_ghost_mode(
        self, tmp_path, monkeypatch
    ):
        from pubrun.capture.subprocesses import SubprocessSpy

        def broken_bootstrap(self):
            self._write_lock_file()
            assert (self.run_dir / self.LOCK_FILENAME).exists()
            installed = SubprocessSpy.install(100, config=self.config, owner=self._spy_owner_token)
            self._spying_subprocesses = bool(installed)
            assert SubprocessSpy._installed is True
            raise RuntimeError("unexpected bootstrap failure")

        monkeypatch.setattr(tracker_mod.Run, "_bootstrap_engines", broken_bootstrap)
        run = tracker_mod.Run(overrides={"core": {"output_dir": str(tmp_path / "out")}})
        try:
            assert run._outcome == "ghost"
            assert run.is_active is False
            assert run._finalized is True
            assert run._hardware_write_closed is True
            assert SubprocessSpy._installed is False
            assert not (run.run_dir / tracker_mod.Run.LOCK_FILENAME).exists()
        finally:
            if tracker_mod._active_run is run:
                tracker_mod._active_run = None


# =============================================================================
# BUG-C2: .pubrun.lock removal strictly after atomic manifest.json write
# =============================================================================

class TestLockRemovalOrdering:
    def test_lock_persists_during_package_refresh_and_manifest_write_then_removed(
        self, tmp_path, monkeypatch
    ):
        from pubrun import writer as writer_mod
        from pubrun.capture import packages as packages_mod

        run = pubrun.start(output_dir=str(tmp_path / "out"))
        lock_path = run.run_dir / tracker_mod.Run.LOCK_FILENAME
        assert lock_path.exists()

        observed = {"during_pkg_merge": None, "during_manifest_write": None}

        orig_merge = packages_mod.merge_package_snapshots

        def spy_merge(startup, final, *, config=None):
            observed["during_pkg_merge"] = lock_path.exists()
            return orig_merge(startup, final, config=config)

        orig_atomic_write = writer_mod._atomic_json_write

        def spy_atomic_write(path, data, *, durability="fsync", pre_serialized=None):
            if Path(path).name == "manifest.json":
                observed["during_manifest_write"] = lock_path.exists()
            return orig_atomic_write(
                path, data, durability=durability, pre_serialized=pre_serialized
            )

        monkeypatch.setattr(tracker_mod, "merge_package_snapshots", spy_merge)
        monkeypatch.setattr(writer_mod, "_atomic_json_write", spy_atomic_write)

        run.stop()

        assert observed["during_pkg_merge"] is True
        assert observed["during_manifest_write"] is True
        assert not lock_path.exists()
        assert (run.run_dir / "manifest.json").exists()

    def test_lock_preserved_when_final_manifest_write_raises_oserror(
        self, tmp_path, monkeypatch
    ):
        from pubrun import writer as writer_mod

        run = pubrun.start(output_dir=str(tmp_path / "out"))
        lock_path = run.run_dir / tracker_mod.Run.LOCK_FILENAME
        assert lock_path.exists()

        orig_atomic_write = writer_mod._atomic_json_write

        def failing_manifest_write(path, data, *, durability="fsync", pre_serialized=None):
            if Path(path).name == "manifest.json":
                raise OSError("disk full during final manifest")
            return orig_atomic_write(
                path, data, durability=durability, pre_serialized=pre_serialized
            )

        monkeypatch.setattr(writer_mod, "_atomic_json_write", failing_manifest_write)
        run.stop()

        assert run.writer._artifacts_written is False
        assert lock_path.exists()

    def test_lock_removed_on_stop_when_writer_is_none(self, tmp_path):
        run = pubrun.start(output_dir=str(tmp_path / "out"))
        lock_path = run.run_dir / tracker_mod.Run.LOCK_FILENAME
        assert lock_path.exists()
        if run.writer is not None:
            run.writer.unregister_atexit()
        run.writer = None
        run.stop()
        assert not lock_path.exists()


# =============================================================================
# BUG-C4: _finalize_state SystemExit classification and bool exit-code coercion
# =============================================================================

class TestFinalizeStateSystemExit:
    @pytest.mark.parametrize(
        "code, expected_outcome, expected_exit_code",
        [
            (0, "completed", 0),
            (None, "completed", 0),
            (True, "failed", 1),
            (False, "completed", 0),
        ],
    )
    def test_finalize_state_classifies_system_exit_and_coerces_bool_codes(
        self, tmp_path, code, expected_outcome, expected_exit_code
    ):
        run = pubrun.start(output_dir=str(tmp_path / "out"))
        try:
            try:
                raise SystemExit(code)
            except SystemExit:
                run._finalize_state()
            assert run._outcome == expected_outcome
            assert run.signals_data is not None
            assert run.signals_data["exit_code"] == expected_exit_code
            assert type(run.signals_data["exit_code"]) is int
        finally:
            run.stop()
        manifest = json.loads((run.run_dir / "manifest.json").read_text(encoding="utf-8"))
        assert manifest["status"]["outcome"] == expected_outcome
        assert manifest["signals"]["exit_code"] == expected_exit_code
        assert type(manifest["signals"]["exit_code"]) is int


# =============================================================================
# BUG-C7: _merge_and_migrate config_notices, spy-install race, concurrent merges
# =============================================================================

class TestMergeAndMigrateHardening:
    def test_merge_and_migrate_refreshes_config_notices_on_profile_override(self, tmp_path):
        run = pubrun.start(output_dir=str(tmp_path / "out"))
        try:
            assert run.config_notices == []
            pubrun.start(profile="deep")
            try:
                assert len(run.config_notices) == 1
                assert run.config_notices[0]["code"] == "profile_deprecated"
                assert run.config_notices[0]["value"] == "deep"
            finally:
                run.stop()
        finally:
            run.stop()
        manifest = json.loads((run.run_dir / "manifest.json").read_text(encoding="utf-8"))
        notices = manifest["config"]["notices"]
        assert any(
            n.get("code") == "profile_deprecated" and n.get("value") == "deep"
            for n in notices
        )

    def test_merge_and_migrate_spy_install_race_with_stop_does_not_deadlock_or_leak(
        self, tmp_path, monkeypatch
    ):
        from pubrun.capture.subprocesses import SubprocessSpy

        run = pubrun.start(
            output_dir=str(tmp_path / "out"),
            capture={"subprocesses": {"enabled": False}},
        )
        entered_install = threading.Event()
        stop_finished = threading.Event()
        orig_install = SubprocessSpy.install

        @classmethod
        def racing_install(cls, max_records=5000, config=None, owner=None):
            res = orig_install(max_records=max_records, config=config, owner=owner)
            entered_install.set()
            stop_finished.wait(timeout=5.0)
            return res

        monkeypatch.setattr(SubprocessSpy, "install", racing_install)

        errors = []

        def worker():
            try:
                run._merge_and_migrate({"capture": {"subprocesses": {"enabled": True}}})
            except Exception as exc:
                errors.append(exc)

        t = threading.Thread(target=worker, daemon=True)
        t.start()
        assert entered_install.wait(timeout=5.0), "worker did not reach SubprocessSpy.install"
        run.stop()
        stop_finished.set()
        t.join(timeout=5.0)

        assert not t.is_alive(), "_merge_and_migrate deadlocked against stop()"
        assert errors == []
        assert SubprocessSpy._installed is False
        assert run._spying_subprocesses is False

    def test_concurrent_start_overrides_are_not_lost(self, tmp_path):
        run = pubrun.start(output_dir=str(tmp_path / "out"))
        n_threads = 6
        barrier = threading.Barrier(n_threads)
        errors = []

        def worker(idx):
            try:
                barrier.wait(timeout=5.0)
                pubrun.start(events={f"key_{idx}": idx})
            except Exception as exc:
                errors.append(exc)

        threads = [threading.Thread(target=worker, args=(i,)) for i in range(n_threads)]
        try:
            for t in threads:
                t.start()
            for t in threads:
                t.join(timeout=10.0)
            assert errors == []
            for idx in range(n_threads):
                assert run.config["events"].get(f"key_{idx}") == idx
                assert run._api_overrides["events"].get(f"key_{idx}") == idx
        finally:
            for _ in range(n_threads + 1):
                run.stop()


# =============================================================================
# BUG-C8 and BUG-C9: shadowed open in __init__ and _deep_merge non-aliasing
# =============================================================================

class TestPackageOpenAndDeepMerge:
    def test_accessing_dunder_commit_during_active_run_does_not_pollute_inputs(
        self, tmp_path, monkeypatch
    ):
        pubrun._reset_commit_cache()
        run = pubrun.start(output_dir=str(tmp_path / "out"))
        try:
            _ = pubrun.__commit__
            assert run.data_files["inputs"] == []
            assert "builtins" not in dir(pubrun)

            # Also exercise the fallback text-parser branch when tomllib/tomli are absent.
            pyproject = Path(__file__).resolve().parent.parent / "pyproject.toml"
            monkeypatch.setitem(sys.modules, "tomllib", None)
            monkeypatch.setitem(sys.modules, "tomli", None)
            name, ver = pubrun._read_pyproject_project_meta(pyproject)
            assert name == "pubrun"
            assert ver is not None
            assert run.data_files["inputs"] == []
        finally:
            run.stop()

    def test_deep_merge_does_not_alias_mutable_values_from_dict2(self):
        from pubrun.config import _deep_merge

        d1 = {"a": 1}
        d2 = {"items": [1, 2], "nested": {"vals": [3, 4]}}
        merged = _deep_merge(d1, d2)
        merged["items"].append(99)
        merged["nested"]["vals"].append(88)
        assert d2 == {"items": [1, 2], "nested": {"vals": [3, 4]}}


# =============================================================================
# BUG-02 (69qas-zes57): Finalization barrier, signal re-entry, and timing freeze
# =============================================================================

class TestFinalizationSynchronizationAndSignalReentry:
    def test_concurrent_write_artifacts_waits_for_finalization_done(self, tmp_path):
        import time

        run = pubrun.start(
            output_dir=str(tmp_path / "out"),
            capture={"hardware": {"depth": "off"}},
        )
        hw_block = threading.Event()
        run._hardware_future_done = hw_block

        t1_errors = []
        t2_errors = []
        t2_finished = threading.Event()

        def stop_worker():
            try:
                run.stop(outcome="completed")
            except Exception as exc:
                t1_errors.append(exc)

        def writer_worker():
            try:
                run.writer.write_artifacts()
            except Exception as exc:
                t2_errors.append(exc)
            finally:
                t2_finished.set()

        t1 = threading.Thread(target=stop_worker, daemon=True)
        t1.start()

        deadline = time.monotonic() + 3.0
        while not run._finalization_started and time.monotonic() < deadline:
            time.sleep(0.01)
        assert run._finalization_started is True
        assert run._finalized is False

        t2 = threading.Thread(target=writer_worker, daemon=True)
        t2.start()

        # Secondary writer must block on _finalization_done rather than writing
        # a pre-teardown manifest with outcome == "running".
        assert not t2_finished.wait(timeout=0.15)
        assert run._finalized is False
        assert run._frozen_timing_dict is None

        hw_block.set()
        t1.join(timeout=5.0)
        t2.join(timeout=5.0)
        assert not t1.is_alive()
        assert not t2.is_alive()
        assert t1_errors == []
        assert t2_errors == []

        manifest = json.loads((run.run_dir / "manifest.json").read_text(encoding="utf-8"))
        assert manifest["status"]["outcome"] == "completed"
        assert manifest["timing"]["capture_state"]["status"] == "complete"
        assert manifest["timing"]["elapsed_seconds"] is not None
        assert run._finalized is True
        assert run.writer._artifacts_written is True

    def test_same_thread_signal_reentry_classifies_interrupted_and_allows_surviving_full_write(
        self, tmp_path
    ):
        run = pubrun.start(
            output_dir=str(tmp_path / "out"),
            events={"enabled": True},
            console={"capture_mode": "standard"},
            capture={"hardware": {"depth": "off"}, "signals": {"enabled": True}},
        )
        pubrun.annotate("before_signal", step=1)
        print("console line before signal")

        emergency_snapshot = {}

        class _SignalInjectingEvent:
            def wait(self, timeout=None):
                assert run.signal_capture is not None
                run.signal_capture._fatal_signal = "SIGTERM"
                signals_mod._finalizing_active_run = True
                try:
                    ok = run.writer.write_artifacts()
                finally:
                    signals_mod._finalizing_active_run = False
                emergency_snapshot["write_ok"] = ok
                emergency_snapshot["manifest"] = json.loads(
                    (run.run_dir / "manifest.json").read_text(encoding="utf-8")
                )
                emergency_snapshot["frozen_timing"] = run._frozen_timing_dict
                emergency_snapshot["artifacts_written"] = run.writer._artifacts_written
                emergency_snapshot["finalized"] = run._finalized
                emergency_snapshot["event_file_closed"] = (
                    run.event_stream._file is None if run.event_stream is not None else True
                )
                return True

        run._hardware_future_done = _SignalInjectingEvent()

        # Simulate outer finalization (e.g. atexit or stop) that survives the signal.
        assert run.writer.write_artifacts() is True

        assert emergency_snapshot["write_ok"] is True
        assert emergency_snapshot["manifest"]["status"]["outcome"] == "interrupted"
        assert emergency_snapshot["manifest"]["timing"]["capture_state"]["status"] == "partial"
        assert emergency_snapshot["frozen_timing"] is None
        assert emergency_snapshot["artifacts_written"] is False
        assert emergency_snapshot["finalized"] is False
        assert emergency_snapshot["event_file_closed"] is True

        # Surviving process completes full finalization and overwrites with finalized manifest.
        final_manifest = json.loads((run.run_dir / "manifest.json").read_text(encoding="utf-8"))
        assert final_manifest["status"]["outcome"] == "interrupted"
        assert final_manifest["timing"]["capture_state"]["status"] == "complete"
        assert final_manifest["timing"]["elapsed_seconds"] is not None
        assert run._finalized is True
        assert run._frozen_timing_dict is not None
        assert run.writer._artifacts_written is True
        assert "console line before signal" in (run.run_dir / "stdout.log").read_text(encoding="utf-8")
        assert "before_signal" in (run.run_dir / "events.jsonl").read_text(encoding="utf-8")

    def test_stop_does_not_overwrite_outcome_while_finalization_started(self, tmp_path):
        import time

        run = pubrun.start(
            output_dir=str(tmp_path / "out"),
            capture={"hardware": {"depth": "off"}},
        )
        hw_block = threading.Event()
        run._hardware_future_done = hw_block

        t1 = threading.Thread(target=lambda: run.stop(outcome="interrupted"), daemon=True)
        t1.start()

        deadline = time.monotonic() + 3.0
        while not run._finalization_started and time.monotonic() < deadline:
            time.sleep(0.01)
        assert run._finalization_started is True
        assert run._finalized is False

        t2 = threading.Thread(target=lambda: run.stop(outcome="completed"), daemon=True)
        t2.start()
        time.sleep(0.05)
        hw_block.set()

        t1.join(timeout=5.0)
        t2.join(timeout=5.0)
        assert run._outcome == "interrupted"
        manifest = json.loads((run.run_dir / "manifest.json").read_text(encoding="utf-8"))
        assert manifest["status"]["outcome"] == "interrupted"

    def test_signal_wait_timeout_classifies_fatal_signal_outcome(self, tmp_path):
        run = pubrun.start(
            output_dir=str(tmp_path / "out"),
            capture={"hardware": {"depth": "off"}, "signals": {"enabled": True}},
        )
        try:
            # Simulate another thread holding _finalization_started while a lethal
            # signal times out waiting on _finalization_done.
            run._finalization_started = True
            run._finalization_thread_id = threading.get_ident() + 99999
            run._finalized = False
            run._outcome = "running"

            class _ImmediateTimeoutEvent:
                def wait(self, timeout=None):
                    return False

                def set(self):
                    pass

            run._finalization_done = _ImmediateTimeoutEvent()
            assert run.signal_capture is not None
            run.signal_capture._fatal_signal = "SIGTERM"

            signals_mod._finalizing_active_run = True
            try:
                assert run.writer.write_artifacts() is True
            finally:
                signals_mod._finalizing_active_run = False

            manifest = json.loads((run.run_dir / "manifest.json").read_text(encoding="utf-8"))
            assert manifest["status"]["outcome"] == "interrupted"
            assert run._frozen_timing_dict is None
            assert run.writer._artifacts_written is False
        finally:
            run._finalization_started = False
            run._finalization_thread_id = None
            run._finalization_done = threading.Event()
            run.stop()


# =============================================================================
# BUG-06 (69qas-zes57): Atomic writer BaseException cleanup & atomic methods report
# =============================================================================

class TestAtomicWriterAndMethodsCleanup:
    def test_atomic_json_write_unlinks_tmp_on_keyboard_interrupt(self, tmp_path, monkeypatch):
        import pubrun.writer as writer_mod

        target = tmp_path / "manifest.json"
        monkeypatch.setattr(
            os,
            "replace",
            lambda _src, _dst: (_ for _ in ()).throw(KeyboardInterrupt("ctrl-c")),
        )

        with pytest.raises(KeyboardInterrupt):
            writer_mod._atomic_json_write(target, {"status": "ok"})

        assert not target.exists()
        assert list(tmp_path.glob("*.tmp")) == []

    @pytest.mark.parametrize(("fmt", "ext"), [("markdown", "md"), ("latex", "tex")])
    def test_generate_report_failure_leaves_no_zero_byte_or_tmp_methods_file(
        self, fmt, ext, tmp_path, monkeypatch
    ):
        import pubrun.report.methods as methods_mod

        monkeypatch.setattr(
            methods_mod,
            "generate_report",
            lambda *_a, **_kw: (_ for _ in ()).throw(RuntimeError("render boom")),
        )

        run = pubrun.start(
            output_dir=str(tmp_path / "out"),
            methods={"format": fmt},
            capture={"hardware": {"depth": "off"}},
        )
        run_dir = run.run_dir
        assert run.writer.write_artifacts() is True
        assert (run_dir / "manifest.json").exists()
        assert not (run_dir / f"methods.{ext}").exists()
        assert [p for p in run_dir.iterdir() if p.name.endswith(".tmp")] == []


# =============================================================================
# BUG-04 (69qas-zes57): Active-run annotate/phase checks & atexit _active_run clear
# =============================================================================

class TestActiveRunAnnotatePhaseAndAtexitClear:
    def test_annotate_phase_report_artifact_succeed_with_events_disabled_and_error_policy(
        self, tmp_path, caplog
    ):
        import logging

        (tmp_path / ".pubrun.toml").write_text(
            '[events]\nenabled = false\non_inactive_annotate = "error"\n',
            encoding="utf-8",
        )
        run = pubrun.start(
            output_dir=str(tmp_path / "out"),
            capture={"hardware": {"depth": "off"}},
        )
        try:
            assert run.is_active is True
            assert run.event_stream is None
            with caplog.at_level(logging.WARNING, logger="pubrun"):
                pubrun.annotate("step_ok", count=1)
                with pubrun.phase("train"):
                    pass
                pubrun.report("metrics", {"acc": 0.99})
                pubrun.artifact("notes.txt", "hello")
            assert caplog.records == []
            assert (run.run_dir / "metrics.json").exists()
            assert (run.run_dir / "notes.txt").exists()
        finally:
            run.stop()

        with pytest.raises(RuntimeError):
            pubrun.annotate("after_stop")
        with pytest.raises(RuntimeError):
            with pubrun.phase("after_stop"):
                pass

    def test_phase_exit_after_mid_phase_finalization_skips_closed_stream(self, tmp_path):
        run = pubrun.start(
            output_dir=str(tmp_path / "out"),
            events={"enabled": True},
            capture={"hardware": {"depth": "off"}, "resources": {"depth": "off"}},
        )
        run_dir = run.run_dir
        emit_calls = []
        orig_emit = run.event_stream.emit

        def spy_emit(event_type, *args, **kwargs):
            emit_calls.append((event_type, run.is_active))
            return orig_emit(event_type, *args, **kwargs)

        run.event_stream.emit = spy_emit

        with pubrun.phase("mid_stop"):
            pubrun.stop()

        assert emit_calls == [("phase_start", True)]
        lines = [
            json.loads(line)
            for line in (run_dir / "events.jsonl").read_text(encoding="utf-8").splitlines()
            if line.strip()
        ]
        assert [ev["type"] for ev in lines if ev["type"].startswith("phase_")] == ["phase_start"]

    def test_annotate_and_phase_after_atexit_write_artifacts_trigger_inactive_policy(
        self, tmp_path
    ):
        (tmp_path / ".pubrun.toml").write_text(
            '[events]\nenabled = true\non_inactive_annotate = "error"\n',
            encoding="utf-8",
        )
        run = pubrun.start(
            output_dir=str(tmp_path / "out"),
            capture={"hardware": {"depth": "off"}},
        )
        assert pubrun.get_current_run() is run

        # Simulate interpreter atexit calling ArtifactWriter.write_artifacts() directly.
        assert run.writer.write_artifacts() is True
        assert pubrun.get_current_run() is None
        assert tracker_mod._active_run is None

        with pytest.raises(RuntimeError):
            pubrun.annotate("post_atexit")
        with pytest.raises(RuntimeError):
            with pubrun.phase("post_atexit"):
                pass


# =============================================================================
# BUG-05 (69qas-zes57): paused() suppresses explicit subprocess / popen wrappers
# =============================================================================

class TestPausedManualSubprocessWrappers:
    def test_paused_skips_manual_subprocess_wrappers_on_success_and_error(
        self, tmp_path, monkeypatch
    ):
        run = pubrun.start(
            output_dir=str(tmp_path / "out"),
            capture={"hardware": {"depth": "off"}},
        )
        try:
            with pubrun.paused():
                res = pubrun.subprocess.run([PYTHON, "-c", "pass"], check=True)
                assert res.returncode == 0

                with pytest.raises(subprocess.CalledProcessError):
                    pubrun.subprocess.run([PYTHON, "-c", "import sys; sys.exit(3)"], check=True)

                with pytest.raises(FileNotFoundError):
                    pubrun.subprocess.run(["pubrun_nonexistent_binary_t2hiym_12345"])

                proc_paused = pubrun.subprocess.Popen([PYTHON, "-c", "pass"])

                with pytest.raises(FileNotFoundError):
                    pubrun.subprocess.Popen(["pubrun_nonexistent_binary_t2hiym_12345"])

                with pubrun.popen(f'"{PYTHON}" -c "print(42)"') as pipe:
                    assert pipe.read().strip() == "42"

                orig_os_popen = os.popen
                monkeypatch.setattr(
                    os,
                    "popen",
                    lambda *_a, **_kw: (_ for _ in ()).throw(OSError("popen boom")),
                )
                try:
                    with pytest.raises(OSError, match="popen boom"):
                        pubrun.popen("echo hi")
                finally:
                    monkeypatch.setattr(os, "popen", orig_os_popen)

            # Popen launched inside paused() and waited outside must stay skipped.
            assert proc_paused.wait() == 0
            assert run.manual_subprocess_records == []

            # Recording resumes normally outside paused().
            assert pubrun.subprocess.run([PYTHON, "-c", "pass"], check=True).returncode == 0
            proc_live = pubrun.subprocess.Popen([PYTHON, "-c", "pass"])
            assert proc_live.wait() == 0
            with pubrun.popen(f'"{PYTHON}" -c "print(7)"') as pipe2:
                assert pipe2.read().strip() == "7"

            assert len(run.manual_subprocess_records) == 3
        finally:
            run.stop()


# =============================================================================
# BUG-07 (69qas-zes57): output_dir migration rollback & _print_log_lock safety
# =============================================================================

class TestMigrationRollbackAndPrintLogLock:
    def test_refused_descendant_migration_rolls_back_without_prior_api_override(
        self, tmp_path, caplog
    ):
        import logging

        toml_out = tmp_path / "toml_runs"
        (tmp_path / ".pubrun.toml").write_text(
            f'[core]\noutput_dir = "{toml_out.as_posix()}"\n',
            encoding="utf-8",
        )
        run = pubrun.start(capture={"hardware": {"depth": "off"}})
        try:
            assert "output_dir" not in run._api_overrides.get("core", {})
            original_run_dir = run.run_dir
            assert original_run_dir.parent == toml_out

            with caplog.at_level(logging.WARNING, logger="pubrun"):
                pubrun.start(
                    output_dir=str(original_run_dir / "nested"),
                    events={"on_inactive_annotate": "warn"},
                )
            assert any("descendant" in rec.message for rec in caplog.records)
            assert run.run_dir == original_run_dir
            assert run.config["core"]["output_dir"] == toml_out.as_posix()
            assert "output_dir" not in run._api_overrides.get("core", {})
            assert "core" not in run._api_overrides
            assert run.config["events"]["on_inactive_annotate"] == "warn"

            resolved = json.loads(
                (run.run_dir / "config.resolved.json").read_text(encoding="utf-8")
            )
            assert resolved["core"]["output_dir"] == toml_out.as_posix()
            assert resolved["events"]["on_inactive_annotate"] == "warn"

            # Subsequent start() must not retry the refused descendant migration.
            caplog.clear()
            with caplog.at_level(logging.WARNING, logger="pubrun"):
                pubrun.start(core={"group": "grp1"})
            assert not any("descendant" in rec.message for rec in caplog.records)
            assert run.group_id == "grp1"
        finally:
            run.ref_count = 1
            run.stop()

    def test_failed_migration_rolls_back_prior_api_override_and_skips_retry(
        self, tmp_path, monkeypatch
    ):
        import shutil

        dir_a = tmp_path / "runs_a"
        dir_b = tmp_path / "runs_b"
        run = pubrun.start(
            output_dir=str(dir_a),
            capture={"hardware": {"depth": "off"}},
        )
        try:
            original_run_dir = run.run_dir
            monkeypatch.setattr(
                shutil,
                "move",
                lambda _s, _d: (_ for _ in ()).throw(OSError("EXDEV simulated")),
            )

            pubrun.start(output_dir=str(dir_b), meta_ref="exp-42")

            assert run.run_dir == original_run_dir
            assert run.config["core"]["output_dir"] == str(dir_a)
            assert run._api_overrides["core"]["output_dir"] == str(dir_a)
            assert run.config["core"]["meta_ref"] == "exp-42"

            resolved = json.loads(
                (run.run_dir / "config.resolved.json").read_text(encoding="utf-8")
            )
            assert resolved["core"]["output_dir"] == str(dir_a)
            assert resolved["core"]["meta_ref"] == "exp-42"

            move_calls = []
            monkeypatch.setattr(shutil, "move", lambda s, d: move_calls.append((s, d)))
            pubrun.start(events={"on_inactive_annotate": "warn"})
            assert move_calls == []
        finally:
            run.ref_count = 1
            run.stop()

    def test_concurrent_pubrun_print_during_migration_no_old_dir_reopen_or_deadlock(
        self, tmp_path, monkeypatch
    ):
        import logging
        import shutil
        import time

        dir_a = tmp_path / "runs_a"
        dir_b = tmp_path / "runs_b"
        run = pubrun.start(
            output_dir=str(dir_a),
            capture={"hardware": {"depth": "off"}},
        )
        orig_move = shutil.move
        in_move = threading.Event()
        old_run_dir = run.run_dir
        print_errors = []

        class _ReenteringLogHandler(logging.Handler):
            def emit(self, record):
                # Exercises non-reentrant _print_log_lock safety when logging runs
                # during migration warning/failure paths.
                pubrun.print("log_hook", record.getMessage())

        handler = _ReenteringLogHandler()
        pubrun_logger = logging.getLogger("pubrun")
        pubrun_logger.addHandler(handler)
        try:
            pubrun.print("before_move_line")
            assert (old_run_dir / "stdout.log").exists()

            def delayed_move(src, dst):
                in_move.set()
                time.sleep(0.15)
                return orig_move(src, dst)

            monkeypatch.setattr(shutil, "move", delayed_move)

            def printer_worker():
                try:
                    assert in_move.wait(timeout=3.0)
                    pubrun.print("during_move_line")
                except Exception as exc:
                    print_errors.append(exc)

            worker = threading.Thread(target=printer_worker, daemon=True)
            worker.start()

            pubrun.start(output_dir=str(dir_b))
            worker.join(timeout=5.0)

            assert not worker.is_alive(), "pubrun.print deadlocked against migration"
            assert print_errors == []
            assert not old_run_dir.exists()
            new_log = (run.run_dir / "stdout.log").read_text(encoding="utf-8")
            assert "before_move_line" in new_log
            assert "during_move_line" in new_log

            # Also verify a failed migration warning does not self-deadlock when a
            # log handler invokes pubrun.print().
            monkeypatch.setattr(
                shutil,
                "move",
                lambda _s, _d: (_ for _ in ()).throw(OSError("move fail")),
            )
            pubrun.start(output_dir=str(tmp_path / "runs_c"))
        finally:
            pubrun_logger.removeHandler(handler)
            run.ref_count = 1
            run.stop()


# =============================================================================
# BUG-08 (69qas-zes57): roots._is_auto_registration_enabled boolean string parsing
# =============================================================================

class TestRootsBooleanStringParsing:
    def test_register_root_auto_config_boolean_strings_and_fallthrough(
        self, tmp_path, monkeypatch
    ):
        from pubrun import roots

        state_dir = tmp_path / "state"
        monkeypatch.setenv("PUBRUN_STATE_DIR", str(state_dir))
        monkeypatch.delenv("PYTEST_CURRENT_TEST", raising=False)
        monkeypatch.delenv("PUBRUN_REGISTER_ROOT", raising=False)
        monkeypatch.setattr(roots, "is_ephemeral_root", lambda _p: False)

        # Positive control: "true" registers a marker.
        pos_root = tmp_path / "pos_true"
        pos_root.mkdir()
        assert (
            roots.register_root(
                pos_root, source="auto", config={"registry": {"enabled": "true"}}
            )
            is True
        )
        assert len(roots.list_roots()) == 1

        # False string spellings and int 0 must skip registration.
        for idx, raw_false in enumerate(["false", "0", "no", "off", " FALSE ", 0]):
            r = tmp_path / f"disabled_{idx}"
            r.mkdir()
            assert (
                roots.register_root(
                    r, source="auto", config={"registry": {"enabled": raw_false}}
                )
                is False
            )
        assert len(roots.list_roots()) == 1

        # Truthy string spellings and int 1 register cleanly.
        for idx, raw_true in enumerate(["1", "yes", "on", 1]):
            r = tmp_path / f"enabled_{idx}"
            r.mkdir()
            assert (
                roots.register_root(
                    r, source="auto", config={"registry": {"enabled": raw_true}}
                )
                is True
            )
        assert len(roots.list_roots()) == 5

        # Unrecognized string ("maybe") and None fall through to PUBRUN_REGISTER_ROOT / default True.
        maybe_default = tmp_path / "maybe_default"
        maybe_default.mkdir()
        assert (
            roots.register_root(
                maybe_default, source="auto", config={"registry": {"enabled": "maybe"}}
            )
            is True
        )

        monkeypatch.setenv("PUBRUN_REGISTER_ROOT", "0")
        maybe_env_off = tmp_path / "maybe_env_off"
        maybe_env_off.mkdir()
        assert (
            roots.register_root(
                maybe_env_off, source="auto", config={"registry": {"enabled": "maybe"}}
            )
            is False
        )
        none_env_off = tmp_path / "none_env_off"
        none_env_off.mkdir()
        assert (
            roots.register_root(
                none_env_off, source="auto", config={"registry": {"enabled": None}}
            )
            is False
        )


# =============================================================================
# Edge-case hardening (23yug-gek29): E-01, E-02, E-03, E-06, E-07
# =============================================================================


class TestLethalSignalFinalizationEdgeCases:
    """E-01: SIG_DFL SIGINT/SIGPIPE finalization and nested lethal signals."""

    @pytest.mark.skipif(
        sys.platform == "win32" or not hasattr(signal, "SIGINT"),
        reason="POSIX SIG_DFL SIGINT termination required",
    )
    def test_sig_dfl_sigint_finalizes_interrupted(self, tmp_path):
        res = _run_script(
            tmp_path,
            """
            import os, signal
            import pubrun.noauto as pubrun

            signal.signal(signal.SIGINT, signal.SIG_DFL)
            pubrun.start()
            os.kill(os.getpid(), signal.SIGINT)
            """,
            timeout=30,
        )
        assert res.returncode == -signal.SIGINT
        m = _only_manifest(tmp_path / "runs")
        assert m["status"]["outcome"] == "interrupted"
        assert m["signals"]["exit_code"] is None
        names = [r["signal_name"] for r in m["signals"]["signals_received"]]
        assert "SIGINT" in names

    @pytest.mark.skipif(
        sys.platform == "win32" or not hasattr(signal, "SIGPIPE"),
        reason="POSIX SIG_DFL SIGPIPE termination required",
    )
    def test_sig_dfl_sigpipe_finalizes_completed_with_null_exit_code(self, tmp_path):
        res = _run_script(
            tmp_path,
            """
            import os, signal
            import pubrun.noauto as pubrun

            signal.signal(signal.SIGPIPE, signal.SIG_DFL)
            pubrun.start()
            os.kill(os.getpid(), signal.SIGPIPE)
            """,
            timeout=30,
        )
        assert res.returncode == -signal.SIGPIPE
        m = _only_manifest(tmp_path / "runs")
        assert m["status"]["outcome"] == "completed"
        assert m["signals"]["exit_code"] is None
        names = [r["signal_name"] for r in m["signals"]["signals_received"]]
        assert "SIGPIPE" in names

    @pytest.mark.skipif(
        sys.platform == "win32"
        or not hasattr(signal, "SIGTERM")
        or not hasattr(signal, "SIGHUP"),
        reason="POSIX SIGTERM and SIGHUP required",
    )
    def test_nested_sighup_early_in_write_artifacts_during_sigterm(self, tmp_path):
        res = _run_script(
            tmp_path,
            """
            import os, signal
            import pubrun.noauto as pubrun

            signal.signal(signal.SIGTERM, signal.SIG_DFL)
            signal.signal(signal.SIGHUP, signal.SIG_DFL)
            run = pubrun.start()
            orig_write = run.writer.write_artifacts
            sent = [False]

            def wrapped_write():
                if not sent[0]:
                    sent[0] = True
                    os.kill(os.getpid(), signal.SIGHUP)
                return orig_write()

            run.writer.write_artifacts = wrapped_write
            os.kill(os.getpid(), signal.SIGTERM)
            """,
            timeout=30,
        )
        assert res.returncode == -signal.SIGTERM
        m = _only_manifest(tmp_path / "runs")
        assert m["status"]["outcome"] == "interrupted"
        assert m["signals"]["exit_code"] is None
        names = [r["signal_name"] for r in m["signals"]["signals_received"]]
        assert "SIGTERM" in names
        assert "SIGHUP" in names

    @pytest.mark.skipif(
        sys.platform == "win32"
        or not hasattr(signal, "SIGTERM")
        or not hasattr(signal, "SIGHUP"),
        reason="POSIX SIGTERM and SIGHUP required",
    )
    def test_nested_sighup_late_in_atomic_json_write_after_uninstall_during_sigterm(
        self, tmp_path
    ):
        marker = tmp_path / "late_sighup_survived.txt"
        res = _run_script(
            tmp_path,
            f"""
            import os, signal
            from pathlib import Path
            import pubrun.noauto as pubrun
            import pubrun.capture.signals as sig_mod
            import pubrun.writer as writer_mod

            signal.signal(signal.SIGTERM, signal.SIG_DFL)
            signal.signal(signal.SIGHUP, signal.SIG_DFL)
            run = pubrun.start()
            orig_atomic = writer_mod._atomic_json_write
            sent = [False]

            def wrapped_atomic(path, data, *args, **kwargs):
                if (
                    not sent[0]
                    and sig_mod.in_signal_finalization()
                    and str(path).endswith("manifest.json")
                ):
                    sent[0] = True
                    assert not run.signal_capture._installed
                    os.kill(os.getpid(), signal.SIGHUP)
                    Path({str(marker)!r}).write_text("survived", encoding="utf-8")
                return orig_atomic(path, data, *args, **kwargs)

            writer_mod._atomic_json_write = wrapped_atomic
            os.kill(os.getpid(), signal.SIGTERM)
            """,
            timeout=30,
        )
        assert res.returncode == -signal.SIGTERM
        assert marker.read_text(encoding="utf-8") == "survived"
        m = _only_manifest(tmp_path / "runs")
        assert m["status"]["outcome"] == "interrupted"
        assert m["signals"]["exit_code"] is None
        names = [r["signal_name"] for r in m["signals"]["signals_received"]]
        assert "SIGTERM" in names


class TestNestedStopOutcomeEscalation:
    """E-02: Run.stop and Run._finalize_state outcome escalation rules."""

    def test_outer_start_completed_inner_tracked_run_then_outer_crash_records_failed(
        self, tmp_path
    ):
        res = _run_script(
            tmp_path,
            """
            import pubrun.noauto as pubrun

            pubrun.start()
            with pubrun.tracked_run():
                pass
            raise RuntimeError("outer crash after inner completion")
            """,
            timeout=30,
        )
        assert res.returncode == 1
        m = _only_manifest(tmp_path / "runs")
        assert m["status"]["outcome"] == "failed"

    def test_inner_caught_keyboard_interrupt_then_outer_stop_records_interrupted(
        self, tmp_path
    ):
        run = pubrun.start(output_dir=str(tmp_path / "runs"))
        try:
            try:
                with pubrun.tracked_run():
                    raise KeyboardInterrupt()
            except KeyboardInterrupt:
                pass
        finally:
            pubrun.stop()
        m = json.loads((run.run_dir / "manifest.json").read_text(encoding="utf-8"))
        assert m["status"]["outcome"] == "interrupted"

    def test_inner_interrupted_then_outer_tracked_run_failure_records_failed(
        self, tmp_path
    ):
        run = None
        with pytest.raises(RuntimeError, match="outer failure"):
            with pubrun.tracked_run(output_dir=str(tmp_path / "runs")) as active_run:
                run = active_run
                try:
                    with pubrun.tracked_run():
                        raise KeyboardInterrupt()
                except KeyboardInterrupt:
                    pass
                raise RuntimeError("outer failure")
        assert run is not None
        m = json.loads((run.run_dir / "manifest.json").read_text(encoding="utf-8"))
        assert m["status"]["outcome"] == "failed"

    def test_inner_interrupted_then_unhandled_outer_crash_via_atexit_records_failed(
        self, tmp_path
    ):
        res = _run_script(
            tmp_path,
            """
            import pubrun.noauto as pubrun

            pubrun.start()
            try:
                with pubrun.tracked_run():
                    raise KeyboardInterrupt()
            except KeyboardInterrupt:
                pass
            raise RuntimeError("unhandled outer crash")
            """,
            timeout=30,
        )
        assert res.returncode == 1
        m = _only_manifest(tmp_path / "runs")
        assert m["status"]["outcome"] == "failed"

    def test_plain_nested_start_stop_no_error_records_completed(self, tmp_path):
        run = pubrun.start(output_dir=str(tmp_path / "runs"))
        with pubrun.tracked_run():
            pass
        pubrun.stop()
        m = json.loads((run.run_dir / "manifest.json").read_text(encoding="utf-8"))
        assert m["status"]["outcome"] == "completed"


class TestWhitespaceOutputDirConfig:
    """E-06: Whitespace-only [core].output_dir normalization and provenance sync."""

    def test_whitespace_output_dir_normalizes_and_defaults_to_runs(
        self, tmp_path, monkeypatch
    ):
        from pubrun.config import resolve_config, resolve_config_with_provenance

        monkeypatch.chdir(tmp_path)
        monkeypatch.delenv("PUBRUN_OUTPUT_DIR", raising=False)
        monkeypatch.setenv("PUBRUN_NO_CONFIG_WALK", "1")
        monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / ".xdg"))

        assert resolve_config({"core": {"output_dir": "   "}})["core"]["output_dir"] == ""

        cfg, prov = resolve_config_with_provenance({"core": {"output_dir": "   "}})
        assert cfg["core"]["output_dir"] == ""
        assert prov["core.output_dir"]["value"] == ""

        monkeypatch.setenv("SPACE_VAR", "   ")
        assert (
            resolve_config({"core": {"output_dir": "${SPACE_VAR}"}})["core"][
                "output_dir"
            ]
            == ""
        )
        cfg_env, prov_env = resolve_config_with_provenance(
            {"core": {"output_dir": "${SPACE_VAR}"}}
        )
        assert cfg_env["core"]["output_dir"] == ""
        assert prov_env["core.output_dir"]["value"] == ""

        # Non-string value stays unchanged.
        assert resolve_config({"core": {"output_dir": 5}})["core"]["output_dir"] == 5

        run = pubrun.start(output_dir="   ")
        try:
            assert run.run_dir.parent == tmp_path / "runs"
            assert "   " not in {p.name for p in tmp_path.iterdir()}
        finally:
            run.stop()


class TestEventStreamDeepNesting:
    """E-03: EventStream.emit catches RecursionError on deeply nested payloads."""

    def test_deeply_nested_payload_dropped_and_subsequent_event_written(
        self, tmp_path, caplog
    ):
        import logging

        stream = EventStream(tmp_path)
        deep: dict = {}
        cursor = deep
        for _ in range(5000):
            nxt: dict = {}
            cursor["nested"] = nxt
            cursor = nxt

        try:
            with caplog.at_level(logging.WARNING, logger="pubrun"):
                stream.emit("annotation", name="too_deep", payload=deep)
                stream.emit("annotation", name="healthy", payload={"ok": True})
        finally:
            stream.close()

        assert any(
            "pubrun: event 'annotation' dropped (payload not JSON-serializable):"
            in rec.message
            for rec in caplog.records
        )
        lines = [
            json.loads(line)
            for line in (tmp_path / "events.jsonl")
            .read_text(encoding="utf-8")
            .splitlines()
            if line.strip()
        ]
        assert len(lines) == 1
        assert lines[0]["name"] == "healthy"
        assert lines[0]["payload"] == {"ok": True}


class TestReservedReconciliationFile:
    """E-07: reconciliation.json is reserved in pubrun.report and pubrun.artifact."""

    def test_report_and_artifact_reject_reconciliation_json_case_insensitively(
        self, tmp_path, caplog
    ):
        import logging

        run = pubrun.start(output_dir=str(tmp_path / "runs"))
        try:
            with caplog.at_level(logging.WARNING, logger="pubrun"):
                pubrun.report("reconciliation", {"status": "forged"})
                pubrun.report("RECONCILIATION", {"status": "forged"})
                pubrun.artifact("reconciliation.json", '{"status": "forged"}')
                pubrun.artifact("RECONCILIATION.json", '{"status": "forged"}')

            messages = [rec.message for rec in caplog.records]
            assert any(
                "pubrun: failed to write report 'reconciliation':" in msg
                for msg in messages
            )
            assert any(
                "pubrun: failed to write report 'RECONCILIATION':" in msg
                for msg in messages
            )
            assert any(
                "pubrun: failed to write artifact 'reconciliation.json':" in msg
                for msg in messages
            )
            assert any(
                "pubrun: failed to write artifact 'RECONCILIATION.json':" in msg
                for msg in messages
            )
            assert not (run.run_dir / "reconciliation.json").exists()
            assert not any(
                p.name.lower() == "reconciliation.json" for p in run.run_dir.iterdir()
            )
        finally:
            run.stop()
