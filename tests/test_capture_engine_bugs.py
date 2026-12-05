"""Regression tests for capture-engine correctness bugs (IPD 17yuc-nen55).

Covers BUG-04 (console tee CRLF/locking/paused flush), BUG-05 and BUG-37
(argv/URI redaction and invalid regex), BUG-28 (mount table parsing and live
probe), BUG-35 (thread-child resource accounting), BUG-36 and BUG-62
(liveness), BUG-38 (subprocess wait status and poll reaping), and BUG-61
(GPU capture).
"""
import io
import logging
import os
import subprocess
import sys
import threading
import time
from io import StringIO

import pytest

import pubrun
from pubrun.capture import filesystem as fs
from pubrun.capture import hardware as hw
from pubrun.capture import liveness
from pubrun.capture import redaction
from pubrun.capture import resources
from pubrun.capture.console import ConsoleInterceptor, TqdmSafeTee
from pubrun.capture.subprocesses import SubprocessSpy


# ---------------------------------------------------------------------------
# BUG-04: console tee
# ---------------------------------------------------------------------------

class TestTeeCrlf:
    def _tee(self):
        log = io.StringIO()
        return TqdmSafeTee(io.StringIO(), log), log

    def test_crlf_lines_preserved(self):
        tee, log = self._tee()
        tee.write("hello world\r\nsecond line\r\n")
        assert log.getvalue() == "hello world\nsecond line\n"
        assert tee.line_count == 2

    def test_crlf_split_across_writes(self):
        tee, log = self._tee()
        tee.write("hello\r")
        tee.write("\n")
        assert log.getvalue() == "hello\n"

    def test_bare_cr_at_chunk_end_still_overwrites(self):
        tee, log = self._tee()
        tee.write("50%\r")
        tee.write("100%\n")
        assert log.getvalue() == "100%\n"

    def test_bare_cr_progress_squashed(self):
        tee, log = self._tee()
        tee.write("50%\r100%\n")
        assert log.getvalue() == "100%\n"

    def test_passthrough_unchanged(self):
        orig = io.StringIO()
        tee = TqdmSafeTee(orig, io.StringIO())
        tee.write("a\r\nb\rc\n")
        assert orig.getvalue() == "a\r\nb\rc\n"

    def test_concurrent_writers_keep_lines_whole(self):
        log = io.StringIO()
        tee = TqdmSafeTee(io.StringIO(), log)
        n_threads, n_lines = 8, 300

        def whole_line_worker(k):
            for i in range(n_lines):
                tee.write(f"t{k}-{i}\n")

        threads = [threading.Thread(target=whole_line_worker, args=(k,)) for k in range(n_threads)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        lines = log.getvalue().splitlines()
        assert tee.line_count == n_threads * n_lines
        assert sorted(lines) == sorted(
            f"t{k}-{i}" for k in range(n_threads) for i in range(n_lines)
        )

    def test_paused_flush_does_not_record_buffer(self):
        orig = io.StringIO()
        log = io.StringIO()
        tee = TqdmSafeTee(orig, log)
        with pubrun.paused():
            tee.write("secret-partial")  # no newline: would sit in the buffer
            tee.flush()
        assert "secret-partial" not in log.getvalue()
        assert "secret-partial" in orig.getvalue()

    def test_paused_flush_still_flushes_original(self):
        flushed = []

        class Orig(io.StringIO):
            def flush(self):
                flushed.append(True)
                super().flush()

        tee = TqdmSafeTee(Orig(), io.StringIO())
        with pubrun.paused():
            tee.flush()
        assert flushed

    def test_paused_flush_leaves_earlier_buffer_for_later(self):
        log = io.StringIO()
        tee = TqdmSafeTee(io.StringIO(), log)
        tee.write("recorded-partial")
        with pubrun.paused():
            tee.flush()
        assert log.getvalue() == ""
        tee.flush()
        assert log.getvalue() == "recorded-partial\n"


class TestConsoleResumeAfterMigration:
    def test_single_stream_reopen_failure_marks_partial_and_keeps_sibling(
        self, tmp_path, monkeypatch, caplog
    ):
        dir1 = tmp_path / "d1"
        dir2 = tmp_path / "d2"
        dir1.mkdir()
        dir2.mkdir()

        interceptor = ConsoleInterceptor(dir1, mode="basic")
        assert interceptor.start() is True
        real_open = open

        def fail_stdout_in_dir2(path, *args, **kwargs):
            if str(path) == str(dir2 / "stdout.log"):
                raise PermissionError(
                    "cannot open https://user:topsecret@host/stdout.log"
                )
            return real_open(path, *args, **kwargs)

        try:
            sys.stdout.write("before out\n")
            sys.stderr.write("before err\n")
            was_fh = interceptor.suspend_for_migration()

            monkeypatch.setattr("builtins.open", fail_stdout_in_dir2)
            with caplog.at_level(logging.DEBUG, logger="pubrun"):
                interceptor.resume_after_migration(dir2, reenable_faulthandler=was_fh)
            monkeypatch.undo()

            assert interceptor.run_dir == dir2
            assert interceptor.stdout_log is None
            assert interceptor.stdout_tee is not None
            assert interceptor.stdout_tee.log_file is None
            assert interceptor.stdout_tee._log_write_failed is True

            assert interceptor.stderr_log is not None
            assert interceptor.stderr_tee is not None
            assert interceptor.stderr_tee.log_file is interceptor.stderr_log
            assert interceptor.stderr_tee._log_write_failed is False
            assert interceptor._faulthandler_owned is was_fh

            sys.stdout.write("after out\n")
            sys.stderr.write("after err\n")
        finally:
            monkeypatch.undo()
            result = interceptor.stop()

        assert result["capture_state"]["status"] == "partial"
        assert "after err" in (dir2 / "stderr.log").read_text(encoding="utf-8")
        debug_msgs = [r.getMessage() for r in caplog.records]
        assert any("stdout.log" in msg and "[REDACTED]" in msg for msg in debug_msgs)
        assert all("topsecret" not in msg for msg in debug_msgs)

    def test_both_streams_reopen_failure_marks_partial(self, tmp_path):
        dir1 = tmp_path / "d1"
        dir1.mkdir()
        missing_dir = tmp_path / "missing_dir"

        interceptor = ConsoleInterceptor(dir1, mode="basic")
        assert interceptor.start() is True
        try:
            was_fh = interceptor.suspend_for_migration()
            interceptor.resume_after_migration(
                missing_dir, reenable_faulthandler=was_fh
            )
            assert interceptor.stdout_log is None
            assert interceptor.stderr_log is None
            assert interceptor.stdout_tee is not None
            assert interceptor.stderr_tee is not None
            assert interceptor.stdout_tee.log_file is None
            assert interceptor.stderr_tee.log_file is None
            assert interceptor.stdout_tee._log_write_failed is True
            assert interceptor.stderr_tee._log_write_failed is True
            assert interceptor._faulthandler_owned is False
        finally:
            result = interceptor.stop()

        assert result["capture_state"]["status"] == "partial"

    def test_resume_after_failed_start_opens_no_files_and_stays_failed(self, tmp_path):
        missing_initial = tmp_path / "no_such_initial_dir"
        dir2 = tmp_path / "d2"
        dir2.mkdir()

        interceptor = ConsoleInterceptor(missing_initial, mode="basic")
        assert interceptor.start() is False
        try:
            interceptor.resume_after_migration(dir2, reenable_faulthandler=True)
            assert interceptor.run_dir == dir2
            assert interceptor.stdout_log is None
            assert interceptor.stderr_log is None
            assert not (dir2 / "stdout.log").exists()
            assert not (dir2 / "stderr.log").exists()
            assert interceptor._faulthandler_owned is False
        finally:
            result = interceptor.stop()

        assert result["capture_state"]["status"] == "failed"


# ---------------------------------------------------------------------------
# BUG-05 / BUG-37: redaction
# ---------------------------------------------------------------------------

class TestArgvRedaction:
    def test_boolean_sensitive_flag_before_password(self):
        out = redaction.redact_argv(
            ["train.py", "--use-auth", "--password", "SUPERSECRET"], {}
        )
        assert "SUPERSECRET" not in out
        assert out == ["train.py", "--use-auth", "--password", "[REDACTED]"]

    def test_value_after_sensitive_flag_still_redacted(self):
        out = redaction.redact_argv(["x", "--token", "abc123", "--epochs", "3"], {})
        assert out == ["x", "--token", "[REDACTED]", "--epochs", "3"]

    def test_boolean_flag_followed_by_eq_flag(self):
        out = redaction.redact_argv(["x", "--auth", "--api-key=VALUE"], {})
        assert "VALUE" not in " ".join(out)
        assert out[-1] == "--api-key=[REDACTED]"


class TestSecretPattern:
    def test_invalid_regex_falls_back_without_raising(self, caplog):
        redaction._compile_secret_pattern.cache_clear()
        cfg = {"redaction": {"sensitive_keys_regex": "[unclosed"}}
        with caplog.at_level(logging.WARNING, logger="pubrun"):
            pat = redaction._get_secret_pattern(cfg)
        assert pat.pattern == redaction.DEFAULT_SECRET_REGEX
        # Only DEFAULT_SECRET_REGEX should be cached, never the invalid regex.
        assert redaction._compile_secret_pattern.cache_info().currsize == 1
        assert any("sensitive_keys_regex" in r.getMessage() for r in caplog.records)
        out = redaction.redact_argv(["x", "--password", "S3CRET"], cfg)
        assert "S3CRET" not in out

    def test_pattern_lru_cache_is_bounded_at_64(self):
        redaction._compile_secret_pattern.cache_clear()
        for i in range(80):
            pat = redaction._get_secret_pattern(
                {"redaction": {"sensitive_keys_regex": f"custom_secret_{i}"}}
            )
            assert pat.search(f"custom_secret_{i}") is not None
        info = redaction._compile_secret_pattern.cache_info()
        assert info.maxsize == 64
        assert info.currsize == 64

    def test_iterative_deep_json_and_cycle_redaction(self, monkeypatch):
        import json as _json

        # 1. Direct _redact_any handles 1,500 levels of nesting without RecursionError.
        deep: dict = {"password": "TOP_SECRET_VALUE", "safe": "ok"}
        for _ in range(1500):
            deep = {"nested": deep}
        redacted = redaction._redact_any(deep, {})
        cur = redacted
        for _ in range(1500):
            cur = cur["nested"]
        assert cur["password"] == "[REDACTED]"
        assert cur["safe"] == "ok"

        # 2. Cyclic container references terminate cleanly and still redact secrets.
        cyc: dict = {"api_key": "CYCLE_SECRET"}
        cyc["self"] = cyc
        cyc_out = redaction._redact_any(cyc, {})
        assert cyc_out["api_key"] == "[REDACTED]"
        assert cyc_out["self"] is cyc_out

        # 3. 1,500-level JSON string redacts secrets on every Python version
        # (via iterative _redact_any on Python 3.12+ or RecursionError fallback on <3.12).
        deep_json_str = (
            '{"a":' * 1500
            + '{"password":"DEEP_JSON_PW","credentials":{"raw":"NESTED_OBJ_SECRET"},"ok":"https://u:uri_pw@db/x"}'
            + "}" * 1500
        )
        out_str = redaction._redact_value_string_heuristics(deep_json_str, {})
        assert "DEEP_JSON_PW" not in out_str
        assert "NESTED_OBJ_SECRET" not in out_str
        assert "uri_pw" not in out_str
        assert '"password": "[REDACTED]"' in out_str or '"password":"[REDACTED]"' in out_str
        assert '"credentials": "[REDACTED]"' in out_str or '"credentials":"[REDACTED]"' in out_str

        # 4. Simulated json.loads RecursionError explicitly exercises fallback even on shallow JSON.
        def raise_rec(*a, **k):
            raise RecursionError("simulated recursion limit")

        monkeypatch.setattr(_json, "loads", raise_rec)
        shallow_out = redaction._redact_value_string_heuristics(
            '{"token": "FALLBACK_TOK", "credentials": {"raw": "OBJ_SEC"}, "note": "Bearer MY_BEARER_123"}',
            {},
        )
        assert "FALLBACK_TOK" not in shallow_out
        assert "OBJ_SEC" not in shallow_out
        assert "MY_BEARER_123" not in shallow_out
        assert '"token": "[REDACTED]"' in shallow_out
        assert '"credentials": "[REDACTED]"' in shallow_out

    def test_non_string_regex_falls_back_without_raising(self):
        for bad in (123, ["a"], {"x": 1}):
            cfg = {"redaction": {"sensitive_keys_regex": bad}}
            pat = redaction._get_secret_pattern(cfg)
            assert pat.pattern == redaction.DEFAULT_SECRET_REGEX
            assert redaction.is_secret_key("MY_PASSWORD", cfg) is True

    def test_invalid_regex_does_not_break_popen(self):
        cfg = {"redaction": {"sensitive_keys_regex": "(bad"}}
        SubprocessSpy.install(config=cfg)
        try:
            p = subprocess.Popen([sys.executable, "-c", "pass", "--token", "TKN"])
            assert p.wait() == 0
            rec = SubprocessSpy.get_records()[0]
            assert "TKN" not in rec["argv"]
            assert rec["exit_code"] == 0
        finally:
            SubprocessSpy.uninstall()


class TestUriHeuristics:
    def test_multiple_uri_credentials_all_redacted(self):
        val = "postgres://u:pw1@db1/x git+https://tok2@github.com/r mysql://a:pw3@db3/y"
        out = redaction._redact_value_string_heuristics(val, {})
        for secret in ("pw1", "tok2", "pw3"):
            assert secret not in out
        assert "u:[REDACTED]@db1" in out
        assert "://[REDACTED]@github.com" in out

    def test_userpass_and_token_uri_mixed(self):
        val = "a=https://user:pass@h1/p b=https://ghp_tok@h2/p"
        out = redaction._redact_value_string_heuristics(val, {})
        assert "pass@" not in out and "ghp_tok" not in out

    def test_url_followed_by_email_preserved(self):
        val = "see http://example.com email alice@corp.com"
        assert redaction._redact_value_string_heuristics(val, {}) == val


# ---------------------------------------------------------------------------
# BUG-38: subprocess spy
# ---------------------------------------------------------------------------

class TestSubprocessSpy:
    def teardown_method(self):
        SubprocessSpy.uninstall()

    @pytest.mark.skipif(os.name != "posix", reason="POSIX wait-status semantics")
    def test_os_system_records_exit_code_returns_raw_status(self):
        SubprocessSpy.install()
        ret = os.system("exit 1")
        assert ret == 256  # raw wait status unchanged for the host caller
        rec = SubprocessSpy.get_records()[-1]
        assert rec["exit_code"] == 1
        assert rec["capture_state"]["status"] == "failed"

    @pytest.mark.skipif(os.name != "posix", reason="POSIX wait-status semantics")
    def test_os_system_success(self):
        SubprocessSpy.install()
        assert os.system("exit 0") == 0
        rec = SubprocessSpy.get_records()[-1]
        assert rec["exit_code"] == 0
        assert rec["capture_state"]["status"] == "complete"

    def test_decode_wait_status_fallbacks(self, monkeypatch):
        from pubrun.capture import subprocesses as sp
        if os.name == "posix":
            assert sp._decode_wait_status(256) == 1
            assert sp._decode_wait_status(0) == 0
            # Python 3.8 path (no waitstatus_to_exitcode).
            monkeypatch.delattr(os, "waitstatus_to_exitcode", raising=False)
            assert sp._decode_wait_status(256) == 1
            assert sp._decode_wait_status(9) == -9  # killed by SIGKILL
        assert sp._decode_wait_status(-1) == -1  # undecodable stays as-is
        assert sp._decode_wait_status(None) is None

    def test_poll_reaping_records_exit(self):
        orig_poll = subprocess.Popen.poll
        SubprocessSpy.install()
        assert subprocess.Popen.poll is not orig_poll
        p = subprocess.Popen([sys.executable, "-c", "import sys; sys.exit(3)"])
        deadline = time.time() + 30
        while p.poll() is None and time.time() < deadline:
            time.sleep(0.01)
        assert p.poll() == 3
        rec = SubprocessSpy.get_records()[0]
        assert rec["exit_code"] == 3
        assert rec["capture_state"]["status"] == "failed"
        assert "ended_at_utc" in rec
        assert rec["elapsed_seconds"] >= 0
        assert rec["duration_clock"] == "monotonic"
        ended = rec["ended_at_utc"]
        # Idempotent: later wait()/poll() do not overwrite.
        assert p.wait() == 3
        p.poll()
        assert rec["ended_at_utc"] == ended
        SubprocessSpy.uninstall()
        assert subprocess.Popen.poll is orig_poll

    def test_uninstall_keeps_third_party_poll_wrapper(self):
        orig_poll = subprocess.Popen.poll
        try:
            SubprocessSpy.install(owner="o")
            pubrun_poll = subprocess.Popen.poll

            def tp_poll(self, *a, **kw):
                return pubrun_poll(self, *a, **kw)

            subprocess.Popen.poll = tp_poll
            SubprocessSpy.uninstall(owner="o")
            assert subprocess.Popen.poll is tp_poll
        finally:
            SubprocessSpy.uninstall()
            subprocess.Popen.poll = orig_poll

    def test_install_rollback_restores_poll(self, monkeypatch):
        orig_poll = subprocess.Popen.poll
        real_setattr = setattr

        def failing_setattr(obj, name, val):
            if obj is os and name == "system":
                raise RuntimeError("cannot patch os.system")
            return real_setattr(obj, name, val)

        monkeypatch.setattr("builtins.setattr", failing_setattr)
        with pytest.raises(RuntimeError):
            SubprocessSpy.install()
        monkeypatch.undo()
        assert subprocess.Popen.poll is orig_poll
        assert SubprocessSpy._installed is False


# ---------------------------------------------------------------------------
# BUG-28: filesystem
# ---------------------------------------------------------------------------

class TestMountTable:
    def test_later_mount_on_same_point_wins(self):
        entries = [("/", "ext4"), ("/scratch", "autofs"), ("/scratch", "nfs4")]
        assert fs._longest_prefix_fstype("/scratch/x", entries) == ("/scratch", "nfs4")

    def test_rootfs_shadowed_by_later_root(self):
        entries = [("/", "rootfs"), ("/", "ext4")]
        assert fs._longest_prefix_fstype("/data/u", entries) == ("/", "ext4")

    def test_longer_prefix_still_beats_later_shorter(self):
        entries = [("/scratch", "nfs4"), ("/", "ext4")]
        assert fs._longest_prefix_fstype("/scratch/x", entries) == ("/scratch", "nfs4")

    def test_truncated_octal_escape_preserved(self):
        assert fs._unescape_mount_field("foo\\04") == "foo\\04"

    def test_non_octal_digits_preserved(self):
        assert fs._unescape_mount_field("a\\089b") == "a\\089b"

    def test_valid_escapes_decoded(self):
        assert fs._unescape_mount_field("/mnt/with\\040space") == "/mnt/with space"
        assert fs._unescape_mount_field("\\011y") == "\ty"


class TestLiveProbe:
    def test_thread_start_failure_releases_semaphore(self, monkeypatch, tmp_path):
        def boom(self):
            raise RuntimeError("can't start new thread")

        before = fs._live_probe_sem._value
        monkeypatch.setattr(threading.Thread, "start", boom)
        probe = fs.probe_filesystem_live(str(tmp_path), wait_budget_s=0.1)
        monkeypatch.undo()
        res = probe.result()
        assert res["status"] == "error"
        assert "can't start new thread" in res["detail"]
        assert fs._live_probe_sem._value == before

    def test_repeated_failures_do_not_exhaust_cap(self, monkeypatch, tmp_path):
        monkeypatch.setattr(
            threading.Thread, "start", lambda self: (_ for _ in ()).throw(RuntimeError("x"))
        )
        for _ in range(fs._MAX_LIVE_PROBES + 2):
            assert fs.probe_filesystem_live(str(tmp_path), 0.01).result()["status"] == "error"
        monkeypatch.undo()
        res = fs.probe_filesystem_live(str(tmp_path), 5.0).result()
        assert res["status"] in ("complete", "error")


# ---------------------------------------------------------------------------
# BUG-35: Linux thread-child resource accounting
# ---------------------------------------------------------------------------

def _mock_proc(monkeypatch, files, tasks):
    real_open = open
    real_listdir = os.listdir

    def mock_open(path, *args, **kwargs):
        p = str(path)
        if p in files:
            return StringIO(files[p])
        if p.startswith("/proc/"):
            raise FileNotFoundError(p)
        return real_open(path, *args, **kwargs)

    def mock_listdir(path):
        p = str(path)
        if p in tasks:
            return list(tasks[p])
        if p.startswith("/proc/"):
            raise FileNotFoundError(p)
        return real_listdir(path)

    monkeypatch.setattr("builtins.open", mock_open)
    monkeypatch.setattr(os, "listdir", mock_listdir)


@pytest.mark.skipif(not hasattr(os, "sysconf"), reason="POSIX sysconf required")
class TestThreadChildren:
    def _setup(self, monkeypatch):
        me = 4242
        monkeypatch.setattr(os, "getpid", lambda: me)
        files = {
            f"/proc/{me}/statm": "200 100 0 0 0 0 0",
            f"/proc/5001/statm": "100 40 0 0 0 0 0",
            f"/proc/5002/statm": "100 10 0 0 0 0 0",
            f"/proc/{me}/task/{me}/children": "",
            f"/proc/{me}/task/4243/children": "5001",  # worker thread's child
            f"/proc/5001/task/5001/children": "5002",
            f"/proc/5002/task/5002/children": "",
            f"/proc/{me}/stat": f"{me} (py) S " + " ".join(["0"] * 10) + " 7 3 0",
            "/proc/5001/stat": "5001 (child proc) S " + " ".join(["0"] * 10) + " 20 5 0",
            "/proc/5002/stat": "5002 (g) S " + " ".join(["0"] * 10) + " 1 1 0",
        }
        tasks = {
            f"/proc/{me}/task": [str(me), "4243"],
            "/proc/5001/task": ["5001"],
            "/proc/5002/task": ["5002"],
        }
        _mock_proc(monkeypatch, files, tasks)
        return me

    def test_child_pids_cover_all_threads(self, monkeypatch):
        me = self._setup(monkeypatch)
        assert resources._get_linux_child_pids(me) == [5001]

    def test_tree_rss_includes_worker_thread_children(self, monkeypatch):
        page = os.sysconf("SC_PAGE_SIZE")
        self._setup(monkeypatch)
        assert resources._get_tree_rss_linux() == (100 + 40 + 10) * page

    def test_tree_cpu_includes_worker_thread_children(self, monkeypatch):
        self._setup(monkeypatch)
        assert resources._get_tree_cpu_jiffies_linux() == (7 + 3) + (20 + 5) + (1 + 1)


# ---------------------------------------------------------------------------
# BUG-36 / BUG-62: liveness
# ---------------------------------------------------------------------------

class TestScriptMatch:
    def test_sanitized_stem_matches_path_with_space_split(self):
        assert liveness._match_script_in_tokens("my_train", ["python3", "/x/my", "train.py"]) is True

    def test_sanitized_stem_matches_path_with_space_token(self):
        assert liveness._match_script_in_tokens("my_train", ["python3", "/x/my train.py"]) is True

    def test_stem_matches_py_basename(self):
        assert liveness._match_script_in_tokens("train", ["python3", "/x/train.py"]) is True

    def test_exact_basename(self):
        assert liveness._match_script_in_tokens("train.py", ["/usr/bin/python", "/x/train.py"]) is True

    def test_suffix_lookalike_is_inconclusive(self):
        assert liveness._match_script_in_tokens("train.py", ["/usr/bin/python", "/x/train.py.bak"]) is None
        assert liveness._match_script_in_tokens("train", ["/usr/bin/python", "/x/train.py.bak"]) is None

    def test_absent_is_false(self):
        assert liveness._match_script_in_tokens("train.py", ["/usr/bin/python", "/x/other.py"]) is False
        assert liveness._match_script_in_tokens("train", ["/usr/bin/python", "/x/other.py"]) is False

    def test_special_chars_sanitized(self):
        assert liveness._match_script_in_tokens("run_v2_", ["python", "/a/run(v2).py"]) is True


class TestMacStartTime:
    def test_passes_c_locale_and_parses(self, monkeypatch):
        captured = {}

        class R:
            returncode = 0
            stdout = "Thu May 31 14:02:17 2026\n"

        def fake_run(cmd, **kw):
            captured.update(kw)
            return R()

        monkeypatch.setattr(liveness.subprocess, "run", fake_run)
        ts = liveness._get_start_time_macos(123)
        from datetime import datetime
        assert ts == datetime(2026, 5, 31, 14, 2, 17).timestamp()
        assert captured["env"]["LC_ALL"] == "C"
        assert captured["env"]["LC_TIME"] == "C"

    def test_parse_independent_of_strptime_locale(self, monkeypatch):
        import datetime as dt_mod

        class NoStrptime(dt_mod.datetime):
            @classmethod
            def strptime(cls, *a, **k):
                raise ValueError("locale mismatch")

        monkeypatch.setattr(dt_mod, "datetime", NoStrptime)
        assert liveness._parse_c_locale_lstart("Mon Jan  5 01:02:03 2026") is not None
        assert liveness._parse_c_locale_lstart("lun. janv. 5 01:02:03 2026") is None

    def test_garbage_returns_none(self, monkeypatch):
        class R:
            returncode = 0
            stdout = "not a date"

        monkeypatch.setattr(liveness.subprocess, "run", lambda cmd, **kw: R())
        assert liveness._get_start_time_macos(1) is None


# ---------------------------------------------------------------------------
# BUG-61: GPU capture
# ---------------------------------------------------------------------------

class TestGpuFallback:
    def _run(self, monkeypatch, platform, wmic_out=None, sp_out=None):
        def fake_check_output(cmd, **kw):
            if cmd[0] == "nvidia-smi":
                raise FileNotFoundError("nvidia-smi")
            if cmd[0] == "wmic":
                return wmic_out
            if cmd[0] == "system_profiler":
                return sp_out
            raise AssertionError(cmd)

        monkeypatch.setattr(hw.sys, "platform", platform)
        if platform == "win32":
            monkeypatch.setattr(hw, "_get_windows_gpus_native", lambda: [])
        monkeypatch.setattr(hw.subprocess, "check_output", fake_check_output)
        return hw._get_gpus({}, 1.0)

    def test_windows_negative_adapter_ram(self, monkeypatch):
        out = "Node,AdapterRAM,DriverVersion,Name\nPC,-1048576,31.0,Big GPU\nPC,1073741824,30.0,Small GPU\n"
        gpus = self._run(monkeypatch, "win32", wmic_out=out)
        assert gpus[0]["memory_total_bytes"] == (-1048576) & 0xFFFFFFFF
        assert gpus[0]["model"] == "Big GPU"
        assert gpus[1]["memory_total_bytes"] == 1073741824

    def test_windows_blank_adapter_ram(self, monkeypatch):
        out = "Node,AdapterRAM,DriverVersion,Name\nPC,,31.0,Virtual\n"
        gpus = self._run(monkeypatch, "win32", wmic_out=out)
        assert gpus[0]["memory_total_bytes"] is None

    def test_macos_multi_gpu(self, monkeypatch):
        out = (
            "Graphics/Displays:\n\n"
            "    Intel UHD Graphics 630:\n\n"
            "      Chipset Model: Intel UHD Graphics 630\n"
            "      VRAM (Dynamic, Max): 1536 MB\n\n"
            "    AMD Radeon Pro 5500M:\n\n"
            "      Chipset Model: AMD Radeon Pro 5500M\n"
            "      VRAM (Total): 4 GB\n"
        )
        gpus = self._run(monkeypatch, "darwin", sp_out=out)
        assert [g["model"] for g in gpus] == ["Intel UHD Graphics 630", "AMD Radeon Pro 5500M"]
        assert "memory_total_bytes" not in gpus[0]
        assert gpus[1]["memory_total_bytes"] == 4 * 1024 ** 3


# ---------------------------------------------------------------------------
# ROLL-31 / ROLL-34: liveness caching/locale/guards, iowait clamping, filesystem
# ---------------------------------------------------------------------------

class TestLivenessCrossPlatformHardening:
    def test_win_dll_and_struct_caching_and_fake_precedence(self, monkeypatch):
        import ctypes
        from types import SimpleNamespace

        created = []

        class FakeFunc:
            def __init__(self, fn):
                self._fn = fn
                self.argtypes = None
                self.restype = None

            def __call__(self, *args):
                return self._fn(*args)

        class FakeWinDLL:
            def __init__(self, name, use_last_error=False):
                created.append((name, use_last_error))
                self.name = name
                if name == "kernel32":
                    self.OpenProcess = FakeFunc(lambda access, inherit, pid: 77)
                    self.GetExitCodeProcess = FakeFunc(lambda h, ptr: 1)
                    self.GetProcessTimes = FakeFunc(lambda h, c, e, k, u: 1)
                    self.CloseHandle = FakeFunc(lambda h: 1)
                elif name == "psapi":
                    def _get_mem(handle, counters_ptr, cb):
                        counters_ptr._obj.WorkingSetSize = 987654
                        return 1
                    self.GetProcessMemoryInfo = FakeFunc(_get_mem)

        monkeypatch.setattr(liveness, "_WIN_KERNEL32", None)
        monkeypatch.setattr(liveness, "_WIN_PSAPI", None)
        monkeypatch.setattr(liveness, "_PROCESS_MEMORY_COUNTERS_CLS", None)
        monkeypatch.setattr(ctypes, "WinDLL", FakeWinDLL, raising=False)
        real_sentinel = FakeWinDLL("kernel32")
        created.clear()
        monkeypatch.setattr(
            ctypes, "windll", SimpleNamespace(kernel32=real_sentinel), raising=False
        )

        # Two consecutive polls instantiate kernel32 and psapi once and reuse struct class.
        assert liveness._get_rss_windows(100) == 987654
        cls1 = liveness._PROCESS_MEMORY_COUNTERS_CLS
        k32_1 = liveness._WIN_KERNEL32
        psapi_1 = liveness._WIN_PSAPI
        assert liveness._get_rss_windows(100) == 987654
        assert liveness._PROCESS_MEMORY_COUNTERS_CLS is cls1
        assert liveness._WIN_KERNEL32 is k32_1
        assert liveness._WIN_PSAPI is psapi_1
        assert created == [("kernel32", True), ("psapi", True)]

        # A monkeypatched non-WinDLL fake kernel32 ALWAYS wins over cached _WIN_KERNEL32
        # and never has argtypes/restype mutated on it.
        class PlainFakeKernel32:
            def OpenProcess(self, access, inherit, pid):
                return 88

            def K32GetProcessMemoryInfo(self, handle, counters_ptr, cb):
                counters_ptr._obj.WorkingSetSize = 123456
                return 1

            def CloseHandle(self, handle):
                return 1

        plain_fake = PlainFakeKernel32()
        monkeypatch.setattr(
            ctypes, "windll", SimpleNamespace(kernel32=plain_fake), raising=False
        )
        assert liveness._get_win_kernel32() is plain_fake
        assert liveness._get_rss_windows(100) == 123456
        assert not hasattr(plain_fake.K32GetProcessMemoryInfo, "argtypes")

    def test_macos_cpu_passes_lc_all_c(self, monkeypatch):
        captured = {}

        class R:
            returncode = 0
            stdout = "23.4\n"

        def fake_run(cmd, **kw):
            captured.update(kw)
            return R()

        monkeypatch.setattr(liveness.subprocess, "run", fake_run)
        assert liveness._get_cpu_macos(123) == 23.4
        assert captured["env"]["LC_ALL"] == "C"

    def test_linux_proc_stat_malformed_and_nonpositive_clk_tck(self, monkeypatch):
        stat_text = {"content": "no parens at all 1 2 3\n"}

        def fake_open(path, *a, **k):
            if path == "/proc/99/stat":
                return StringIO(stat_text["content"])
            if path == "/proc/stat":
                return StringIO("btime 1000\n")
            if path == "/proc/uptime":
                return StringIO("500.0 100.0\n")
            raise FileNotFoundError(path)

        monkeypatch.setattr(liveness, "open", fake_open, raising=False)
        monkeypatch.setattr(liveness.os, "sysconf", lambda name: 100, raising=False)

        # Missing right paren -> None (must not slice from index 1)
        assert liveness._get_start_time_linux(99) is None
        assert liveness._get_cpu_linux(99) is None

        # Valid stat line but clock_ticks <= 0 -> None (no ZeroDivisionError)
        stat_text["content"] = "99 (py) S " + " ".join(["0"] * 18) + " 500 0\n"
        monkeypatch.setattr(liveness.os, "sysconf", lambda name: 0, raising=False)
        assert liveness._get_start_time_linux(99) is None
        assert liveness._get_cpu_linux(99) is None

        monkeypatch.setattr(liveness.os, "sysconf", lambda name: -1, raising=False)
        assert liveness._get_start_time_linux(99) is None
        assert liveness._get_cpu_linux(99) is None

        # Missing os.sysconf raises AttributeError -> caught and returns None
        monkeypatch.delattr(liveness.os, "sysconf", raising=False)
        assert liveness._get_start_time_linux(99) is None
        assert liveness._get_cpu_linux(99) is None

    def test_iowait_pct_between_clamped_to_0_100(self):
        from pubrun.capture import system_metrics as sm

        assert sm.iowait_pct_between((50, 100), (40, 200)) == 0.0
        assert sm.iowait_pct_between((10, 100), (200, 200)) == 100.0
        assert sm.iowait_pct_between((10, 100), (35, 200)) == 25.0


class TestFilesystemCrossPlatformFixes:
    def test_windows_dynamic_volume_buffer_for_long_path(self, monkeypatch):
        import ctypes
        from types import SimpleNamespace

        seen_sizes = []

        class FakeKernel32:
            def GetVolumePathNameW(self, path_ptr, buf, size):
                seen_sizes.append(size)
                buf.value = "C:\\"
                return 1

            def GetVolumeInformationW(self, root_ptr, vol_buf, vol_size, s, m, f, fs_buf, fs_size):
                fs_buf.value = "NTFS"
                return 1

            def GetDriveTypeW(self, root_ptr):
                return 3

        monkeypatch.setattr(
            ctypes, "windll", SimpleNamespace(kernel32=FakeKernel32()), raising=False
        )
        long_path = "C:\\" + ("nested_dir\\" * 120) + "file.txt"
        assert len(long_path) > 1024
        res = fs._classify_windows_path(long_path)
        assert res["mount_point"] == "C:\\"
        assert res["fstype"] == "NTFS"
        assert seen_sizes == [len(long_path) + 2]

    def test_posix_leading_double_slash_normalized(self):
        entries = [("/", "ext4"), ("/scratch", "nfs4")]
        assert fs._longest_prefix_fstype("//scratch/run", entries) == ("/scratch", "nfs4")
        classified = fs._classify_path_linux("//scratch/run", entries)
        assert classified["mount_point"] == "/scratch"
        assert classified["fstype"] == "nfs4"
        assert classified["is_network"] is True

    def test_macos_case_insensitive_mount_prefix_preserves_casing(self, monkeypatch):
        entries = [("/", "apfs"), ("/Volumes/DataDrive", "nfs")]
        assert fs._longest_prefix_fstype(
            "/volumes/datadrive/runs/1", entries, case_insensitive=False
        ) == ("/", "apfs")
        assert fs._longest_prefix_fstype(
            "/volumes/datadrive/runs/1", entries, case_insensitive=True
        ) == ("/Volumes/DataDrive", "nfs")

        monkeypatch.setattr(fs.sys, "platform", "darwin")
        monkeypatch.setattr(fs, "_mac_mount_table", lambda: entries)
        res = fs.get_filesystem({}, {"out": "/volumes/datadrive/runs/1"})
        assert res["out"]["mount_point"] == "/Volumes/DataDrive"
        assert res["out"]["fstype"] == "nfs"
        assert res["out"]["is_network"] is True

    @pytest.mark.skipif(os.name != "posix", reason="POSIX symlink resolution")
    def test_posix_symlink_classifies_target_mount_and_keeps_original_path(
        self, tmp_path, monkeypatch
    ):
        real = tmp_path.resolve() / "real"
        real.mkdir()
        link = tmp_path / "link"
        link.symlink_to(real)

        monkeypatch.setattr(fs.sys, "platform", "darwin")
        monkeypatch.setattr(
            fs, "_mac_mount_table", lambda: [("/", "apfs"), (str(real), "nfs")]
        )
        res = fs.get_filesystem({}, {"run_dir": str(link)})
        assert res["run_dir"]["mount_point"] == str(real)
        assert res["run_dir"]["fstype"] == "nfs"
        assert res["run_dir"]["is_network"] is True
        assert res["run_dir"]["path"] == str(link)


# ---------------------------------------------------------------------------
# IPD 67bev-pux26 (BUG-09..BUG-16): file_io, signals, console, resources, liveness
# ---------------------------------------------------------------------------


class TestFileIoChdirAnchoring:
    """BUG-09: deferred registrations and ProvenanceFileProxy anchor relative paths against os.chdir()."""

    def test_deferred_output_hashes_registration_dir_after_chdir(self, tmp_path, monkeypatch):
        import hashlib
        import json
        import pubrun.tracker

        dir_a = tmp_path / "dir_a"
        dir_b = tmp_path / "dir_b"
        out_root = tmp_path / "runs"
        dir_a.mkdir()
        dir_b.mkdir()
        out_root.mkdir()

        payload_a = b"payload from dir A\n"
        payload_b = b"DIFFERENT payload from dir B\n"
        (dir_b / "out.txt").write_bytes(payload_b)

        pubrun.tracker._active_run = None
        monkeypatch.chdir(dir_a)
        run = pubrun.start(
            output_dir=str(out_root),
            console={"capture_mode": "off"},
            capture={
                "hardware": {"depth": "off"},
                "file_io": {"level": "hash"},
            },
        )
        try:
            rec = pubrun.register_output("out.txt", defer=True)
            assert rec is not None
            assert rec["hash_status"] == "pending"

            (dir_a / "out.txt").write_bytes(payload_a)
            monkeypatch.chdir(dir_b)
        finally:
            run.stop()
            pubrun.tracker._active_run = None

        manifest = json.loads((run.run_dir / "manifest.json").read_text(encoding="utf-8"))
        outputs = manifest["data_files"]["outputs"]
        assert len(outputs) == 1
        out_rec = outputs[0]
        assert out_rec["path"] == os.path.normpath(os.path.abspath(str(dir_a / "out.txt")))
        assert out_rec["hash_status"] == "completed"
        assert out_rec["sha256"] == hashlib.sha256(payload_a).hexdigest()
        assert out_rec["realpath"] == os.path.realpath(str(dir_a / "out.txt"))

    def test_deferred_output_level_name_preserves_relative_path_and_verifies_anchored_file(
        self, tmp_path, monkeypatch
    ):
        import hashlib
        import json
        import pubrun.tracker

        dir_a = tmp_path / "dir_a"
        dir_b = tmp_path / "dir_b"
        out_root = tmp_path / "runs"
        dir_a.mkdir()
        dir_b.mkdir()
        out_root.mkdir()

        payload_a = b"anchored name-level content"
        payload_b = b"wrong directory content"
        (dir_b / "out.txt").write_bytes(payload_b)
        expected_sha = hashlib.sha256(payload_a).hexdigest()

        pubrun.tracker._active_run = None
        monkeypatch.chdir(dir_a)
        run = pubrun.start(
            output_dir=str(out_root),
            console={"capture_mode": "off"},
            capture={
                "hardware": {"depth": "off"},
                "file_io": {"level": "name"},
            },
        )
        try:
            pubrun.register_output(
                "out.txt",
                level="name",
                digest=expected_sha,
                verify_digest=True,
                defer=True,
            )
            (dir_a / "out.txt").write_bytes(payload_a)
            monkeypatch.chdir(dir_b)
        finally:
            run.stop()
            pubrun.tracker._active_run = None

        manifest = json.loads((run.run_dir / "manifest.json").read_text(encoding="utf-8"))
        out_rec = manifest["data_files"]["outputs"][0]
        assert out_rec["path"] == "out.txt"
        assert out_rec["hash_status"] == "completed"
        assert out_rec["caller_digest"]["verified"] is True
        assert out_rec["sha256"] == expected_sha

    def test_provenance_file_proxy_anchors_path_across_chdir(self, tmp_path, monkeypatch):
        import hashlib
        import json
        import pubrun.tracker

        dir_a = tmp_path / "dir_a"
        dir_b = tmp_path / "dir_b"
        out_root = tmp_path / "runs"
        dir_a.mkdir()
        dir_b.mkdir()
        out_root.mkdir()

        payload_a = "written in dir A\n"
        payload_b = "decoy in dir B\n"
        (dir_b / "result.txt").write_text(payload_b, encoding="utf-8")

        pubrun.tracker._active_run = None
        monkeypatch.chdir(dir_a)
        run = pubrun.start(
            output_dir=str(out_root),
            console={"capture_mode": "off"},
            capture={
                "hardware": {"depth": "off"},
                "file_io": {"level": "hash"},
            },
        )
        try:
            with pubrun.open("result.txt", "w", encoding="utf-8", newline="\n") as proxy:
                proxy.write(payload_a)
                # Change cwd before close() triggers post-close text-mode hashing.
                monkeypatch.chdir(dir_b)
        finally:
            run.stop()
            pubrun.tracker._active_run = None

        manifest = json.loads((run.run_dir / "manifest.json").read_text(encoding="utf-8"))
        outputs = manifest["data_files"]["outputs"]
        hashed_rec = next(r for r in outputs if r["path"].endswith("result.txt"))
        assert hashed_rec["path"] == os.path.normpath(os.path.abspath(str(dir_a / "result.txt")))
        assert hashed_rec["hash_status"] == "completed"
        assert hashed_rec["sha256"] == hashlib.sha256(payload_a.encode("utf-8")).hexdigest()
        assert hashed_rec["realpath"] == os.path.realpath(str(dir_a / "result.txt"))

        # Verify level="name" preserves raw relative path across os.chdir().
        monkeypatch.chdir(dir_a)
        run_name = pubrun.start(
            output_dir=str(out_root),
            console={"capture_mode": "off"},
            capture={
                "hardware": {"depth": "off"},
                "file_io": {"level": "name"},
            },
        )
        try:
            with pubrun.open("name_only.txt", "w", encoding="utf-8") as name_proxy:
                name_proxy.write("hello")
                monkeypatch.chdir(dir_b)
        finally:
            run_name.stop()
            pubrun.tracker._active_run = None

        manifest_name = json.loads(
            (run_name.run_dir / "manifest.json").read_text(encoding="utf-8")
        )
        name_rec = manifest_name["data_files"]["outputs"][0]
        assert name_rec["path"] == "name_only.txt"
        assert name_rec["hash_status"] == "disabled"

    def test_provenance_file_proxy_symlink_anchored_across_chdir(self, tmp_path, monkeypatch):
        import hashlib
        import json
        import pubrun.tracker

        dir_a = tmp_path / "dir_a"
        dir_b = tmp_path / "dir_b"
        out_root = tmp_path / "runs"
        dir_a.mkdir()
        dir_b.mkdir()
        out_root.mkdir()

        target_a = dir_a / "target_a.txt"
        target_a.write_bytes(b"symlink payload A\n")
        link_a = dir_a / "input_link.txt"
        try:
            os.symlink("target_a.txt", link_a)
        except OSError:
            pytest.skip("symlinks unavailable on this platform/environment")

        (dir_b / "input_link.txt").write_text("regular decoy B\n", encoding="utf-8")

        pubrun.tracker._active_run = None
        monkeypatch.chdir(dir_a)
        run = pubrun.start(
            output_dir=str(out_root),
            console={"capture_mode": "off"},
            capture={
                "hardware": {"depth": "off"},
                "file_io": {"level": "hash"},
            },
        )
        try:
            with pubrun.open("input_link.txt", "r", encoding="utf-8") as proxy:
                assert proxy.read() == "symlink payload A\n"
                monkeypatch.chdir(dir_b)
        finally:
            run.stop()
            pubrun.tracker._active_run = None

        manifest = json.loads((run.run_dir / "manifest.json").read_text(encoding="utf-8"))
        in_rec = manifest["data_files"]["inputs"][0]
        assert in_rec["path"] == os.path.normpath(os.path.abspath(str(link_a)))
        assert in_rec["is_symlink"] is True
        assert in_rec["symlink_target"] == "target_a.txt"
        assert in_rec["realpath"] == os.path.realpath(str(target_a))
        assert in_rec["hash_status"] == "completed"
        assert in_rec["sha256"] == hashlib.sha256(b"symlink payload A\n").hexdigest()


class TestVerifyDigestBudgetAccounting:
    """BUG-13: verify_digest=True records budget outcomes accurately on match and mismatch."""

    def test_verify_digest_mismatch_records_failed_not_hashed(self, tmp_path):
        import json
        import pubrun.tracker

        f = tmp_path / "input.bin"
        f.write_bytes(b"actual file contents")
        wrong_digest = "0" * 64

        pubrun.tracker._active_run = None
        run = pubrun.start(
            output_dir=str(tmp_path / "runs"),
            console={"capture_mode": "off"},
            capture={
                "hardware": {"depth": "off"},
                "file_io": {"level": "hash"},
            },
        )
        try:
            rec = pubrun.register_input(f, digest=wrong_digest, verify_digest=True)
            assert rec is not None
            assert rec["hash_status"] == "failed"
            assert rec["hash_status_detail"] == "caller_digest_mismatch"
            assert rec["caller_digest"]["verified"] is False
        finally:
            run.stop()
            pubrun.tracker._active_run = None

        manifest = json.loads((run.run_dir / "manifest.json").read_text(encoding="utf-8"))
        summary = manifest["data_files"]["hashing_summary"]
        assert summary["files_failed"] == 1
        assert summary["files_hashed"] == 0

    def test_verify_digest_match_records_hashed_not_failed(self, tmp_path):
        import hashlib
        import json
        import pubrun.tracker

        f = tmp_path / "input.bin"
        data = b"verified file contents"
        f.write_bytes(data)
        good_digest = hashlib.sha256(data).hexdigest()

        pubrun.tracker._active_run = None
        run = pubrun.start(
            output_dir=str(tmp_path / "runs"),
            console={"capture_mode": "off"},
            capture={
                "hardware": {"depth": "off"},
                "file_io": {"level": "hash"},
            },
        )
        try:
            rec = pubrun.register_input(f, digest=good_digest, verify_digest=True)
            assert rec is not None
            assert rec["hash_status"] == "completed"
            assert rec["caller_digest"]["verified"] is True
        finally:
            run.stop()
            pubrun.tracker._active_run = None

        manifest = json.loads((run.run_dir / "manifest.json").read_text(encoding="utf-8"))
        summary = manifest["data_files"]["hashing_summary"]
        assert summary["files_hashed"] == 1
        assert summary["files_failed"] == 0

    def test_hash_file_checked_respects_record_budget_outcome_flag(self, tmp_path):
        from pubrun.capture.file_io import FileIoBudgetTracker, hash_file_checked

        f = tmp_path / "sample.bin"
        f.write_bytes(b"hello")
        budget = FileIoBudgetTracker()

        res = hash_file_checked(f, budget=budget, record_budget_outcome=False)
        assert res["hash_status"] == "completed"
        assert budget.files_hashed == 0

        res2 = hash_file_checked(f, budget=budget, record_budget_outcome=True)
        assert res2["hash_status"] == "completed"
        assert budget.files_hashed == 1


class TestNativeCLevelSignalPreservation:
    """BUG-10: SignalExitCapture leaves native C-level handlers (getsignal() is None) untouched."""

    def test_skips_native_c_handler_on_install_and_uninstall(self, monkeypatch, caplog):
        import signal
        from pubrun.capture.signals import SignalExitCapture

        c_sig = signal.SIGINT
        signal_calls = []
        installed_map = {}

        def fake_getsignal(sig):
            if sig == c_sig:
                return None
            return installed_map.get(sig, signal.SIG_DFL)

        def fake_signal(sig, handler):
            signal_calls.append((sig, handler))
            if handler is None:
                raise TypeError("signal handler must be signal.SIG_IGN, signal.SIG_DFL, or a callable object")
            prev = installed_map.get(sig, signal.SIG_DFL)
            installed_map[sig] = handler
            return prev

        monkeypatch.setattr(signal, "getsignal", fake_getsignal)
        monkeypatch.setattr(signal, "signal", fake_signal)

        cap = SignalExitCapture()
        with caplog.at_level(logging.DEBUG, logger="pubrun"):
            cap.install()
            assert c_sig not in cap._previous_handlers
            assert c_sig not in cap._installed_handlers
            assert cap._signals_unavailable is False
            cap.uninstall()

        assert all(sig != c_sig for sig, _ in signal_calls)
        assert any("preserving native C-level handler" in r.getMessage() for r in caplog.records)

    def test_all_c_level_handlers_do_not_set_signals_unavailable(self, monkeypatch, caplog):
        import signal
        from pubrun.capture.signals import SignalExitCapture

        signal_calls = []
        monkeypatch.setattr(signal, "getsignal", lambda sig: None)
        monkeypatch.setattr(signal, "signal", lambda sig, h: signal_calls.append((sig, h)))

        cap = SignalExitCapture()
        with caplog.at_level(logging.WARNING, logger="pubrun"):
            cap.install()
            assert cap._previous_handlers == {}
            assert cap._signals_unavailable is False
            assert cap.get_records()["capture_state"]["status"] == "complete"
            cap.uninstall()

        assert signal_calls == []
        assert not any("not running on the main thread" in r.getMessage() for r in caplog.records)


class TestThreadScopedFinalizationLock:
    """BUG-11: in_signal_finalization() and finalization_lock are scoped to finalizing thread and PID."""

    def test_worker_thread_blocks_normally_during_signal_finalization(self, monkeypatch):
        import pubrun.capture.signals as signals_mod
        import pubrun.tracker as tracker_mod

        worker_lock = threading.Lock()
        finalizer_lock = threading.Lock()
        worker_lock_held = threading.Event()
        finalizer_lock_held = threading.Event()
        release_worker_lock = threading.Event()
        release_finalizer_lock = threading.Event()
        worker_started = threading.Event()
        worker_acquired = threading.Event()
        worker_result = {}
        finalizer_result = {}

        def hold_worker_lock():
            with worker_lock:
                worker_lock_held.set()
                release_worker_lock.wait(timeout=5)

        def hold_finalizer_lock():
            with finalizer_lock:
                finalizer_lock_held.set()
                release_finalizer_lock.wait(timeout=5)

        def worker_fn():
            worker_result["in_finalization"] = signals_mod.in_signal_finalization()
            worker_started.set()
            with signals_mod.finalization_lock(worker_lock, 0.05) as acquired:
                worker_result["acquired"] = acquired
                worker_acquired.set()

        class _DummyWriter:
            def write_artifacts(self):
                finalizer_result["in_finalization"] = signals_mod.in_signal_finalization()
                # Finalizing thread itself still gets bounded timeout on held lock.
                with signals_mod.finalization_lock(finalizer_lock, 0.05) as acq:
                    finalizer_result["acquired"] = acq
                    finalizer_result["finalizer_timed_out"] = (
                        id(finalizer_lock) in signals_mod._timed_out_locks
                    )

                wt = threading.Thread(target=worker_fn, daemon=True)
                wt.start()
                assert worker_started.wait(timeout=5)
                # Worker must NOT time out after 0.05s or poison _timed_out_locks.
                assert worker_acquired.wait(timeout=0.18) is False
                assert id(worker_lock) not in signals_mod._timed_out_locks
                release_worker_lock.set()
                wt.join(timeout=5)
                assert not wt.is_alive()

        class _DummyRun:
            writer = _DummyWriter()

        monkeypatch.setattr(tracker_mod, "_active_run", _DummyRun())
        t_hold_w = threading.Thread(target=hold_worker_lock, daemon=True)
        t_hold_f = threading.Thread(target=hold_finalizer_lock, daemon=True)
        try:
            t_hold_w.start()
            t_hold_f.start()
            assert worker_lock_held.wait(timeout=5)
            assert finalizer_lock_held.wait(timeout=5)

            signals_mod._finalize_active_run()
        finally:
            release_worker_lock.set()
            release_finalizer_lock.set()
            t_hold_w.join(timeout=5)
            t_hold_f.join(timeout=5)

        assert finalizer_result["in_finalization"] is True
        assert finalizer_result["acquired"] is False
        assert finalizer_result["finalizer_timed_out"] is True
        assert worker_result["in_finalization"] is False
        assert worker_result["acquired"] is True
        assert signals_mod._finalizing_active_run is False
        assert signals_mod._finalizing_thread_ident is None
        assert signals_mod._finalizing_pid is None
        assert signals_mod._timed_out_locks == set()

    def test_pid_mismatch_and_fork_reset_clear_finalization_state(self, monkeypatch):
        import pubrun.capture.signals as signals_mod

        orig_active = signals_mod._finalizing_active_run
        orig_tid = signals_mod._finalizing_thread_ident
        orig_pid = signals_mod._finalizing_pid
        real_pid = os.getpid()
        try:
            signals_mod._finalizing_active_run = True
            signals_mod._finalizing_thread_ident = threading.get_ident()
            signals_mod._finalizing_pid = real_pid
            signals_mod._timed_out_locks.add(999999)

            assert signals_mod.in_signal_finalization() is True

            # Simulated forked child PID must NOT see parent's finalization state.
            monkeypatch.setattr(signals_mod.os, "getpid", lambda: real_pid + 12345)
            assert signals_mod.in_signal_finalization() is False
            monkeypatch.undo()

            # Fork reset helper clears all four variables.
            signals_mod._reset_finalization_state_in_child()
            assert signals_mod._finalizing_active_run is False
            assert signals_mod._finalizing_thread_ident is None
            assert signals_mod._finalizing_pid is None
            assert signals_mod._timed_out_locks == set()
            assert signals_mod.in_signal_finalization() is False
        finally:
            signals_mod._timed_out_locks.clear()
            signals_mod._finalizing_active_run = orig_active
            signals_mod._finalizing_thread_ident = orig_tid
            signals_mod._finalizing_pid = orig_pid

    def test_worker_never_sees_torn_finalization_state_on_entry_or_exit(self, monkeypatch):
        import pubrun.capture.signals as signals_mod
        import pubrun.tracker as tracker_mod

        monkeypatch.setattr(tracker_mod, "_active_run", None)
        stop = threading.Event()
        false_positives = [0]

        def poller():
            while not stop.is_set():
                if signals_mod.in_signal_finalization():
                    false_positives[0] += 1

        t = threading.Thread(target=poller, daemon=True)
        t.start()
        try:
            for _ in range(15000):
                signals_mod._finalize_active_run()
        finally:
            stop.set()
            t.join(timeout=5)
            assert not t.is_alive()

        assert false_positives[0] == 0


class TestConsoleNoneStreams:
    """BUG-12: TqdmSafeTee and ConsoleInterceptor handle sys.stdout/sys.stderr == None."""

    def test_console_interceptor_with_none_streams(self, tmp_path, monkeypatch):
        monkeypatch.setattr(sys, "stdout", None)
        monkeypatch.setattr(sys, "stderr", None)

        interceptor = ConsoleInterceptor(tmp_path, mode="basic")
        assert interceptor.start() is True
        try:
            assert sys.stdout is not None
            assert sys.stderr is not None
            assert sys.stdout.isatty() is False
            assert sys.stderr.isatty() is False
            print("hello windowless stdout")
            sys.stdout.flush()
            print("hello windowless stderr", file=sys.stderr)
            sys.stderr.flush()
        finally:
            result = interceptor.stop()

        assert sys.stdout is None
        assert sys.stderr is None
        assert result["capture_state"]["status"] == "complete"
        assert "hello windowless stdout\n" == (tmp_path / "stdout.log").read_text(encoding="utf-8")
        assert "hello windowless stderr\n" == (tmp_path / "stderr.log").read_text(encoding="utf-8")

    def test_tee_with_none_original_stream_returns_len(self):
        log = io.StringIO()
        tee = TqdmSafeTee(None, log)
        assert tee.isatty() is False
        assert tee.write("abc\n") == 4
        tee.flush()
        assert log.getvalue() == "abc\n"


class TestConsoleShutdownTrailingCrFlush:
    """BUG-15: final shutdown flushes trailing \\r-terminated output without breaking mid-run redraw squashing."""

    def test_shutdown_flushes_final_cr_line_while_mid_run_flush_still_squashes(self, tmp_path):
        interceptor = ConsoleInterceptor(tmp_path, mode="basic")
        assert interceptor.start() is True
        try:
            sys.stdout.write("progress 10%\r")
            sys.stdout.flush()
            # Mid-run flush must keep deferred CR redraws out of stdout.log.
            assert (tmp_path / "stdout.log").read_text(encoding="utf-8") == ""

            sys.stdout.write("progress 50%\r")
            sys.stdout.flush()
            assert (tmp_path / "stdout.log").read_text(encoding="utf-8") == ""

            sys.stdout.write("progress 100% done\r")
        finally:
            result = interceptor.stop()

        assert (tmp_path / "stdout.log").read_text(encoding="utf-8") == "progress 100% done\n"
        assert result["stdout"]["lines_captured"] == 1

    def test_shutdown_empty_buffer_with_pending_cr_emits_no_blank_line(self, tmp_path):
        interceptor = ConsoleInterceptor(tmp_path, mode="basic")
        assert interceptor.start() is True
        try:
            sys.stdout.write("\r")
            assert interceptor.stdout_tee is not None
            assert interceptor.stdout_tee._pending_cr is True
            assert interceptor.stdout_tee._current_buffer == ""
        finally:
            result = interceptor.stop()

        assert (tmp_path / "stdout.log").read_text(encoding="utf-8") == ""
        assert result["stdout"]["lines_captured"] == 0

    def test_final_flush_clears_pending_cr_and_works_when_paused(self):
        log = io.StringIO()
        tee = TqdmSafeTee(io.StringIO(), log)
        tee.write("status ok\r")
        with pubrun.paused():
            tee.flush()
            assert log.getvalue() == ""
            tee.flush(final=True)
        assert log.getvalue() == "status ok\n"
        assert tee._pending_cr is False
        assert tee._current_buffer == ""


class TestDarwinCpuPercentLocale:
    """BUG-14: _get_cpu_percent_darwin forces LC_ALL=C for BSD ps output."""

    def test_darwin_cpu_percent_passes_lc_all_c_and_parses_float(self, monkeypatch):
        captured = {}

        def fake_check_output(cmd, **kwargs):
            captured["cmd"] = cmd
            captured["kwargs"] = kwargs
            return " 12.5\n"

        monkeypatch.setenv("LC_ALL", "de_DE.UTF-8")
        monkeypatch.setattr(subprocess, "check_output", fake_check_output)

        val = resources._get_cpu_percent_darwin(12345)
        assert val == 12.5
        assert captured["kwargs"]["env"]["LC_ALL"] == "C"
        assert os.environ["LC_ALL"] == "de_DE.UTF-8"


class TestWindowsWmicCommandQuoting:
    """BUG-16: _check_command_windows tokenizes quoted Win32 paths and extracts Windows basenames."""

    def test_split_windows_cmdline_preserves_backslashes_and_handles_quotes(self):
        assert liveness._split_windows_cmdline(
            'python.exe "C:\\work\\my train.py" --epochs 5'
        ) == ["python.exe", "C:\\work\\my train.py", "--epochs", "5"]
        assert liveness._split_windows_cmdline(
            '"C:\\Program Files\\Python\\python.exe" "C:\\work\\train.py"'
        ) == ["C:\\Program Files\\Python\\python.exe", "C:\\work\\train.py"]
        assert liveness._split_windows_cmdline(
            'python.exe "C:\\work\\my train.py'
        ) == ["python.exe", "C:\\work\\my train.py"]
        assert liveness._split_windows_cmdline(
            'python.exe --script="C:\\work\\train.py"'
        ) == ["python.exe", "--script=C:\\work\\train.py"]

    @pytest.mark.parametrize(
        "cmdline,expected_script,expected_result",
        [
            ('python.exe "C:\\work\\my train.py" --epochs 5', "my train.py", True),
            ('python.exe "C:\\work\\my train.py" --epochs 5', "my_train", True),
            ('"C:\\Program Files\\Python\\python.exe" "C:\\work\\train.py"', "train.py", True),
            ('python.exe "C:\\work\\my train.py', "my train.py", True),
            ('python.exe "C:\\work\\other.py"', "train.py", False),
        ],
    )
    def test_check_command_windows_quoted_paths_cross_platform(
        self, monkeypatch, cmdline, expected_script, expected_result
    ):
        class _Res:
            returncode = 0
            stdout = f"CommandLine\n{cmdline}\n"

        monkeypatch.setattr(liveness.subprocess, "run", lambda cmd, **kw: _Res())
        assert liveness._check_command_windows(4321, expected_script) is expected_result


# ---------------------------------------------------------------------------
# IPD 77cuv-sah50 (MEM-04): SubprocessSpy TOCTOU cap, drain/uninstall race, bounds, config leak
# ---------------------------------------------------------------------------


class TestSubprocessSpyConcurrencyAndBounds:
    """Behavioral regression tests for SubprocessSpy concurrency and retention fixes."""

    def teardown_method(self):
        SubprocessSpy.uninstall()

    def test_concurrent_popen_success_and_failure_never_exceed_max_records(self):
        orig_init = subprocess.Popen.__init__
        n_threads = 12
        max_records = 3
        barrier = threading.Barrier(n_threads)
        created_procs = []
        created_lock = threading.Lock()
        errors = []

        def slow_init(self, args, *a, **kw):
            # Force all threads past the pre-lock check before any appends.
            barrier.wait(timeout=5.0)
            if args == ["fail-cmd"]:
                raise OSError("spawn failed")
            self.returncode = 0

        subprocess.Popen.__init__ = slow_init
        try:
            SubprocessSpy.install(max_records=max_records)

            def worker(idx: int):
                try:
                    cmd = ["fail-cmd"] if idx % 3 == 0 else ["ok-cmd", str(idx)]
                    try:
                        proc = subprocess.Popen(cmd)
                    except OSError:
                        return
                    with created_lock:
                        created_procs.append(proc)
                except Exception as exc:
                    errors.append(exc)

            threads = [threading.Thread(target=worker, args=(i,)) for i in range(n_threads)]
            for t in threads:
                t.start()
            for t in threads:
                t.join(timeout=10.0)
                assert not t.is_alive()

            assert errors == []
            records = SubprocessSpy.get_records()
            assert len(records) == max_records
            assert SubprocessSpy._truncated is True

            # Unrecorded Popen instances must remain unattached to spy state.
            attached = [p for p in created_procs if hasattr(p, "_pubrun_state")]
            unattached = [p for p in created_procs if not hasattr(p, "_pubrun_state")]
            assert len(attached) <= max_records
            assert len(unattached) >= 1
            for proc in unattached:
                assert not hasattr(proc, "_pubrun_rec")
                assert not hasattr(proc, "_pubrun_idx")
        finally:
            SubprocessSpy.uninstall()
            subprocess.Popen.__init__ = orig_init

    def test_concurrent_os_system_never_exceeds_max_records(self):
        orig_system = os.system
        n_threads = 10
        max_records = 3
        barrier = threading.Barrier(n_threads)
        results = []
        results_lock = threading.Lock()
        errors = []

        def fake_system(cmd):
            if cmd == "fail":
                raise OSError("shell failed")
            return 0

        from pubrun.capture import redaction as redaction_mod

        orig_redact = redaction_mod.redact_argv

        def barrier_redact(argv, cfg=None):
            # Synchronize threads between the initial cap check and the locked append.
            barrier.wait(timeout=5.0)
            return orig_redact(argv, cfg)

        os.system = fake_system
        redaction_mod.redact_argv = barrier_redact
        try:
            SubprocessSpy.install(max_records=max_records)

            def worker(idx: int):
                try:
                    cmd = "fail" if idx % 4 == 0 else f"echo {idx}"
                    try:
                        rc = os.system(cmd)
                        with results_lock:
                            results.append(rc)
                    except OSError:
                        with results_lock:
                            results.append("raised")
                except Exception as exc:
                    errors.append(exc)

            threads = [threading.Thread(target=worker, args=(i,)) for i in range(n_threads)]
            for t in threads:
                t.start()
            for t in threads:
                t.join(timeout=10.0)
                assert not t.is_alive()

            assert errors == []
            assert len(results) == n_threads
            records = SubprocessSpy.get_records()
            assert len(records) == max_records
            assert SubprocessSpy._truncated is True
        finally:
            redaction_mod.redact_argv = orig_redact
            SubprocessSpy.uninstall()
            os.system = orig_system

    @pytest.mark.parametrize("bad_max", [True, False, -1, -50, "bad", 1.5])
    def test_invalid_max_records_falls_back_to_default_and_bounds_deques(
        self, bad_max, caplog
    ):
        with caplog.at_level(logging.WARNING, logger="pubrun"):
            assert SubprocessSpy.install(max_records=bad_max) is True
        try:
            assert SubprocessSpy._max_records == 5000
            assert SubprocessSpy._pending_exits.maxlen == 10000
            assert SubprocessSpy._pending_running.maxlen == 10000
            assert any("invalid subprocess max_records" in r.getMessage() for r in caplog.records)
        finally:
            SubprocessSpy.uninstall()

    def test_pending_deques_enforce_floor_and_ceiling_bounds(self):
        SubprocessSpy.install(max_records=2)
        try:
            assert SubprocessSpy._pending_exits.maxlen == 1024
            assert SubprocessSpy._pending_running.maxlen == 1024
            for i in range(1500):
                SubprocessSpy._pending_running.append(i)
            assert len(SubprocessSpy._pending_running) == 1024
        finally:
            SubprocessSpy.uninstall()

        SubprocessSpy.install(max_records=10**7)
        try:
            assert SubprocessSpy._pending_exits.maxlen == 65536
            assert SubprocessSpy._pending_running.maxlen == 65536
        finally:
            SubprocessSpy.uninstall()

    def test_drain_racing_with_uninstall_leaves_pending_running_empty(self):
        orig_poll = subprocess.Popen.poll
        poll_entered = threading.Event()
        uninstall_done = threading.Event()

        def blocking_poll(self):
            poll_entered.set()
            assert uninstall_done.wait(timeout=5.0)
            return None

        subprocess.Popen.poll = blocking_poll
        try:
            SubprocessSpy.install(max_records=10)
            state = SubprocessSpy._active_state
            assert state is not None

            class _FakeProc:
                returncode = None

            state["pending_running"].append(_FakeProc())
            drain_fn = state["drain"]

            t = threading.Thread(target=drain_fn)
            t.start()
            assert poll_entered.wait(timeout=5.0)
            SubprocessSpy.uninstall()
            uninstall_done.set()
            t.join(timeout=5.0)
            assert not t.is_alive()

            assert len(state["pending_running"]) == 0
            assert len(SubprocessSpy._pending_running) == 0
        finally:
            SubprocessSpy.uninstall()
            subprocess.Popen.poll = orig_poll

    def test_drain_skips_reextend_on_finalization_lock_timeout(self):
        import pubrun.capture.signals as signals_mod

        orig_poll = subprocess.Popen.poll
        subprocess.Popen.poll = lambda self: None
        orig_active = signals_mod._finalizing_active_run
        orig_tid = signals_mod._finalizing_thread_ident
        orig_pid = signals_mod._finalizing_pid
        lock_held = threading.Event()
        release_lock = threading.Event()

        def hold_lock():
            with SubprocessSpy._lock:
                lock_held.set()
                release_lock.wait(timeout=5.0)

        try:
            SubprocessSpy.install(max_records=10)
            state = SubprocessSpy._active_state
            assert state is not None

            class _FakeProc:
                returncode = None

            state["pending_running"].append(_FakeProc())
            drain_fn = state["drain"]

            holder = threading.Thread(target=hold_lock, daemon=True)
            holder.start()
            assert lock_held.wait(timeout=5.0)

            signals_mod._finalizing_active_run = True
            signals_mod._finalizing_thread_ident = threading.get_ident()
            signals_mod._finalizing_pid = os.getpid()
            signals_mod._timed_out_locks.clear()

            drain_fn()
            assert len(state["pending_running"]) == 0
        finally:
            release_lock.set()
            signals_mod._finalizing_active_run = orig_active
            signals_mod._finalizing_thread_ident = orig_tid
            signals_mod._finalizing_pid = orig_pid
            signals_mod._timed_out_locks.clear()
            SubprocessSpy.uninstall()
            subprocess.Popen.poll = orig_poll

    def test_config_cleared_on_uninstall_and_install_rollback(self, monkeypatch):
        cfg = {"redaction": {"extra_secret": "value"}}
        SubprocessSpy.install(config=cfg)
        assert SubprocessSpy._config is cfg
        SubprocessSpy.uninstall()
        assert SubprocessSpy._config is None

        real_setattr = setattr

        def fail_os_system(obj, name, val):
            if obj is os and name == "system":
                raise RuntimeError("boom")
            return real_setattr(obj, name, val)

        monkeypatch.setattr("builtins.setattr", fail_os_system)
        with pytest.raises(RuntimeError, match="boom"):
            SubprocessSpy.install(config=cfg)
        monkeypatch.undo()
        assert SubprocessSpy._installed is False
        assert SubprocessSpy._config is None

    def test_get_records_returns_snapshot_isolated_from_completion(self):
        SubprocessSpy.install()
        proc = subprocess.Popen([sys.executable, "-c", "pass"])
        try:
            snap = SubprocessSpy.get_records()
            assert len(snap) == 1
            assert snap[0]["exit_code"] is None
            assert "ended_at_utc" not in snap[0]
            proc.wait(timeout=10.0)
        finally:
            if proc.poll() is None:
                proc.kill()
                proc.wait(timeout=5.0)

        assert snap[0]["exit_code"] is None
        assert "ended_at_utc" not in snap[0]
        fresh = SubprocessSpy.get_records()
        assert len(fresh) == 1
        assert fresh[0]["exit_code"] == 0
        assert "ended_at_utc" in fresh[0]
        assert snap[0] is not fresh[0]
        assert snap[0]["capture_state"] is not fresh[0]["capture_state"]
        assert snap[0]["argv"] is not fresh[0]["argv"]

    def test_concurrent_subprocess_completion_and_json_serialization_never_raises(self):
        import json

        SubprocessSpy.install(max_records=5000)
        stop_at = time.monotonic() + 2.0
        worker_errors: list = []

        def _worker():
            try:
                while time.monotonic() < stop_at:
                    res = subprocess.run(
                        [sys.executable, "-c", "pass"],
                        timeout=15.0,
                        check=False,
                    )
                    assert res.returncode == 0
            except Exception as exc:
                worker_errors.append(exc)

        threads = [threading.Thread(target=_worker) for _ in range(4)]
        for t in threads:
            t.start()
        try:
            serializations = 0
            while any(t.is_alive() for t in threads):
                json.dumps(SubprocessSpy.get_records())
                serializations += 1
            for t in threads:
                t.join(timeout=20.0)
                assert not t.is_alive()
            json.dumps(SubprocessSpy.get_records())
        finally:
            SubprocessSpy.uninstall()

        assert worker_errors == []
        assert serializations > 0
