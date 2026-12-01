"""Tests for the redaction engine (T1)."""
import json
import sys
from pathlib import Path

import pytest
from pubrun.capture.redaction import (
    is_secret_key,
    redact_value,
    redact_env_vars,
    redact_argv,
    format_safe_error_detail,
    _redact_value_string_heuristics,
    DEFAULT_SECRET_REGEX,
)


class TestIsSecretKey:
    """Validate secret-key detection heuristics."""

    @pytest.mark.parametrize("key", [
        "AWS_SECRET_ACCESS_KEY",
        "API_TOKEN",
        "DB_PASSWORD",
        "GITHUB_AUTH_TOKEN",
        "MY_PRIVATE_KEY",
        "DATABASE_URL",
        "REDIS_DSN",
        "CONN_STR",
        "CONNECTION_STRING",
        "JWT_SIGNING_KEY",
        "BEARER_TOKEN",
        "SSH_KEY",
        "user_credentials",
    ])
    def test_detects_secrets(self, key):
        assert is_secret_key(key) is True

    @pytest.mark.parametrize("key", [
        "PATH",
        "HOME",
        "LANG",
        "TERM",
        "SHELL",
        "USER",
        "HOSTNAME",
        "PWD",
        "DISPLAY",
        "XDG_SESSION_TYPE",
    ])
    def test_ignores_safe_keys(self, key):
        assert is_secret_key(key) is False


class TestRedactValue:
    def test_default_redacted(self):
        result = redact_value("super_secret_123")
        assert result == {"representation": "redacted"}

    def test_hashed_mode(self):
        config = {"redaction": {"representation": "hashed"}}
        result = redact_value("test_password", config)
        assert result["representation"] == "hashed"
        assert result["hash_algorithm"] == "sha256"
        assert len(result["hash_value"]) == 64  # SHA-256 hex length

    def test_hashed_deterministic(self):
        config = {"redaction": {"representation": "hashed"}}
        r1 = redact_value("same_secret", config)
        r2 = redact_value("same_secret", config)
        assert r1["hash_value"] == r2["hash_value"]

    def test_hashed_different_values(self):
        config = {"redaction": {"representation": "hashed"}}
        r1 = redact_value("secret_a", config)
        r2 = redact_value("secret_b", config)
        assert r1["hash_value"] != r2["hash_value"]


class TestRedactEnvVars:
    def test_redacts_secrets_and_preserves_safe(self):
        env = {"PATH": "/usr/bin", "API_TOKEN": "sk-live-xxx", "HOME": "/home/user"}
        result = redact_env_vars(env)
        by_name = {r["name"]: r for r in result}

        assert by_name["PATH"]["value"]["representation"] == "plain"
        assert by_name["PATH"]["value"]["value"] == "/usr/bin"
        assert by_name["API_TOKEN"]["value"]["representation"] == "redacted"
        assert "value" not in by_name["API_TOKEN"]["value"]

    def test_disabled_via_config(self):
        config = {"redaction": {"env_enabled": False}}
        env = {"API_TOKEN": "sk-live-xxx"}
        result = redact_env_vars(env, config)
        assert result[0]["value"]["representation"] == "plain"
        assert result[0]["value"]["value"] == "sk-live-xxx"

    def test_custom_regex(self):
        config = {"redaction": {"sensitive_keys_regex": "(?i)(MY_CUSTOM_VAR)"}}
        env = {"MY_CUSTOM_VAR": "secret", "API_TOKEN": "visible"}
        result = redact_env_vars(env, config)
        by_name = {r["name"]: r for r in result}
        assert by_name["MY_CUSTOM_VAR"]["value"]["representation"] == "redacted"
        assert by_name["API_TOKEN"]["value"]["representation"] == "plain"


class TestRedactArgv:
    def test_flag_equals_value(self):
        argv = ["script.py", "--api-key=sk-live-xxx", "--verbose"]
        result = redact_argv(argv)
        assert result == ["script.py", "--api-key=[REDACTED]", "--verbose"]

    def test_flag_space_value(self):
        argv = ["script.py", "--password", "my_secret", "--epochs", "10"]
        result = redact_argv(argv)
        assert result == ["script.py", "--password", "[REDACTED]", "--epochs", "10"]

    def test_no_secrets(self):
        argv = ["script.py", "--epochs", "10", "data.csv"]
        result = redact_argv(argv)
        assert result == ["script.py", "--epochs", "10", "data.csv"]

    def test_disabled_via_config(self):
        config = {"redaction": {"argv_enabled": False}}
        argv = ["script.py", "--api-key=sk-live-xxx"]
        result = redact_argv(argv, config)
        assert result == ["script.py", "--api-key=sk-live-xxx"]

    def test_returns_new_list(self):
        argv = ["script.py", "--verbose"]
        result = redact_argv(argv)
        assert result is not argv

    def test_bytes_and_bytearray_argv_entries_decoded_and_redacted(self):
        result = redact_argv(["s.py", b"--password=hunter2", b"--token", b"\xff"])
        assert result == ["s.py", "--password=[REDACTED]", "--token", "[REDACTED]"]

        ba_result = redact_argv(["s.py", bytearray(b"--password=hunter2")])
        assert ba_result == ["s.py", "--password=[REDACTED]"]

        disabled = redact_argv(
            ["s.py", b"--password=hunter2"], {"redaction": {"argv_enabled": False}}
        )
        assert disabled == ["s.py", "--password=hunter2"]


def _env_by_name(env, config=None):
    return {entry["name"]: entry["value"] for entry in redact_env_vars(env, config)}


class TestValueHeuristics:
    def test_json_object_in_env_value(self):
        payload = {
            "api_key": "k_secret",
            "nested": {"password": "pw_secret"},
            "items": [{"token": 7}, "plain"],
            "n": 3,
        }
        vals = _env_by_name({"APP_CONFIG": json.dumps(payload)})
        assert vals["APP_CONFIG"]["representation"] == "plain"
        decoded = json.loads(vals["APP_CONFIG"]["value"])
        assert decoded == {
            "api_key": "[REDACTED]",
            "nested": {"password": "[REDACTED]"},
            "items": [{"token": "[REDACTED]"}, "plain"],
            "n": 3,
        }

    def test_json_array_in_argv_value(self):
        raw_array = json.dumps(["sk-" + "a" * 24, {"secret": "s"}, 1.5, None])
        result = redact_argv(["s.py", raw_array])
        assert json.loads(result[1]) == ["[REDACTED]", {"secret": "[REDACTED]"}, 1.5, None]

    def test_invalid_json_falls_back_to_string_heuristics(self):
        raw = "{not json: postgres://u:pw@db/x Bearer abc.def}"
        vals = _env_by_name({"NOTE": raw})
        assert vals["NOTE"]["value"] == (
            "{not json: postgres://u:[REDACTED]@db/x Bearer [REDACTED]}"
        )

    def test_classic_sk_and_bearer_in_env_values(self):
        classic_key = "sk-" + "A1" * 12
        jwt_tok = "eyJhbGciOiJIUzI1NiJ9.payload.sig"
        vals = _env_by_name({
            "MSG": f"use {classic_key} today",
            "HEADER": f"Authorization: Bearer {jwt_tok}",
        })
        assert vals["MSG"]["value"] == "use [REDACTED] today"
        assert vals["HEADER"]["value"].endswith("Bearer [REDACTED]")
        assert jwt_tok not in vals["HEADER"]["value"]

    def test_uri_token_in_argv_positional(self):
        assert redact_argv(["s.py", "https://ghp_abc123@github.com/o/r.git"]) == [
            "s.py",
            "https://[REDACTED]@github.com/o/r.git",
        ]
        note_key = "sk-" + "b" * 22
        assert redact_argv(
            ["s.py", "--db=postgres://u:pw@h/db", f"--note={note_key}"]
        ) == [
            "s.py",
            "--db=postgres://u:[REDACTED]@h/db",
            "--note=[REDACTED]",
        ]

    def test_non_string_argv_entries_are_stringified(self):
        data_path = Path("data") / "x.csv"
        result = redact_argv(["s.py", data_path, 3, "--password", Path("pw.txt")])
        assert result == ["s.py", str(data_path), "3", "--password", "[REDACTED]"]

    def test_hyphenated_prefixed_key_in_values(self):
        key = "sk-" + "proj-abc123_def456-7890xyzABC"
        vals = _env_by_name({"NOTE": f"key {key} end"})
        assert vals["NOTE"]["value"] == "key [REDACTED] end"

        json_arg = json.dumps({"openai": key})
        res_json = redact_argv(["s.py", json_arg])
        assert json.loads(res_json[1]) == {"openai": "[REDACTED]"}

        res_pos = redact_argv(["s.py", key])
        assert res_pos == ["s.py", "[REDACTED]"]

    def test_short_sk_text_is_kept(self):
        text = "task-runner sk-short sk-proj-tiny"
        vals = _env_by_name({"NOTE": text})
        assert vals["NOTE"]["value"] == text
        assert redact_argv(["s.py", text]) == ["s.py", text]

    def test_sk_key_with_underscore_hyphen_tail_is_fully_redacted(self):
        k = "sk-" + "a" * 24
        assert redact_argv(["s.py", "--note=" + k + "_tail-more"]) == [
            "s.py",
            "--note=[REDACTED]",
        ]
        assert _redact_value_string_heuristics("key " + k + "_tail-more end") == (
            "key [REDACTED] end"
        )

    def test_sk_key_left_boundary_preserves_disk_prefixed_text(self):
        benign = "disk-" + "a" * 24
        assert redact_argv(["s.py", benign]) == ["s.py", benign]
        assert _redact_value_string_heuristics(benign) == benign

    def test_empty_password_uri_credentials_redacted(self):
        assert redact_argv(
            [
                "s.py",
                "--db=postgres://u:@db/x",
                "https://deploy99:@git.example.com/o/r",
                "http://example.com:8080/a@b",
                "https://user:pw@host/x",
            ]
        ) == [
            "s.py",
            "--db=postgres://[REDACTED]@db/x",
            "https://[REDACTED]@git.example.com/o/r",
            "http://example.com:8080/a@b",
            "https://user:[REDACTED]@host/x",
        ]

        vals = _env_by_name({"NOTE": "see https://plainsecret99:@git.example.com/x"})
        assert vals["NOTE"] == {
            "representation": "plain",
            "value": "see https://[REDACTED]@git.example.com/x",
        }

        assert (
            format_safe_error_detail(Exception("connect failed postgres://u:@db/x"))
            == "Exception: connect failed postgres://[REDACTED]@db/x"
        )

    @pytest.mark.parametrize("bad_redaction", [True, False, "invalid", 123, ["a"]])
    def test_non_dict_redaction_section_still_redacts_safely(self, bad_redaction):
        cfg = {"redaction": bad_redaction}
        out_argv = redact_argv(["s.py", "--token", "supersecret"], cfg)
        assert out_argv == ["s.py", "--token", "[REDACTED]"]
        out_env = redact_env_vars({"API_KEY": "secret123"}, cfg)
        assert out_env[0]["value"] == {"representation": "redacted"}

    def test_lock_file_argv_redaction_fails_closed(self, tmp_path, monkeypatch):
        from pubrun.tracker import Run
        import pubrun.capture.redaction as red_mod

        run_dir = tmp_path / "run_lock_test"
        run_dir.mkdir()
        monkeypatch.setattr(sys, "argv", ["train.py", "--password", "TopSecret99"])

        # 1. Malformed scalar [redaction] config still redacts lock argv via fallback.
        r1 = Run.__new__(Run)
        r1.run_dir = run_dir
        r1.run_id = "abcd1234"
        r1.pid = 12345
        r1.started_at_utc = 1700000000.0
        r1.script_name = "train.py"
        r1.git_data = {}
        r1.config = {"redaction": True}
        r1._write_lock_file()
        lock1 = json.loads((run_dir / Run.LOCK_FILENAME).read_text(encoding="utf-8"))
        assert "TopSecret99" not in json.dumps(lock1)
        assert "[REDACTED]" in lock1["argv"]

        # 2. If redact_argv raises unconditionally, _write_lock_file fails closed ([]).
        def _boom(*args, **kwargs):
            raise RuntimeError("redaction unavailable")

        monkeypatch.setattr(red_mod, "redact_argv", _boom)
        r1._write_lock_file()
        lock2 = json.loads((run_dir / Run.LOCK_FILENAME).read_text(encoding="utf-8"))
        assert "TopSecret99" not in json.dumps(lock2)
        assert lock2["argv"] == []
        assert lock2["sys_argv"] == []

    def test_after_fork_in_child_resets_module_level_locks(self):
        import pubrun
        import pubrun._bootstrap as boot_mod
        import pubrun.capture.file_io as fio_mod
        import pubrun.capture.packages as pkg_mod
        import pubrun.writer as writer_mod
        from pubrun.tracker import _after_fork_in_child

        old_locks = (
            pkg_mod._CACHE_LOCK,
            boot_mod._lock,
            pubrun._version_lock,
            pubrun._commit_lock,
            pubrun._core_export_lock,
            writer_mod._durability_warn_lock,
            fio_mod._warn_lock,
            fio_mod._fallback_data_files_lock,
        )
        _after_fork_in_child()
        new_locks = (
            pkg_mod._CACHE_LOCK,
            boot_mod._lock,
            pubrun._version_lock,
            pubrun._commit_lock,
            pubrun._core_export_lock,
            writer_mod._durability_warn_lock,
            fio_mod._warn_lock,
            fio_mod._fallback_data_files_lock,
        )
        for old, new in zip(old_locks, new_locks):
            assert new is not old
            assert new.acquire(blocking=False)
            new.release()


class TestRedactionEdgeCases:
    """Regression tests for bytes argv, quoted diagnostic keys, escaped quotes, and linear-time regexes."""

    def test_redact_argv_decodes_bytes_and_bytearray(self):
        out = redact_argv(
            [b"--password", b"hunter2", bytearray(b"TOKEN=abc"), b"--flag=ok"]
        )
        assert out == ["--password", "[REDACTED]", "TOKEN=[REDACTED]", "--flag=ok"]

        disabled = redact_argv(
            [b"--password", b"hunter2", bytearray(b"TOKEN=abc")],
            {"redaction": {"argv_enabled": False}},
        )
        assert disabled == ["--password", "hunter2", "TOKEN=abc"]

    def test_format_safe_error_detail_quoted_keys_and_kv_eq(self):
        py_dict_detail = format_safe_error_detail(ValueError("{'password': 's3cr3t'}"))
        assert py_dict_detail == "ValueError: {'password': [REDACTED]}"
        assert "s3cr3t" not in py_dict_detail

        embedded_json_detail = format_safe_error_detail(
            ValueError('failed: {"api_key": "abc123"}')
        )
        assert embedded_json_detail == 'ValueError: failed: {"api_key": [REDACTED]}'
        assert "abc123" not in embedded_json_detail

        combined_detail = format_safe_error_detail(
            ValueError('failed: {"api_key": "abc123"} password=topsecret')
        )
        assert (
            combined_detail
            == 'ValueError: failed: {"api_key": [REDACTED]} password=[REDACTED]'
        )
        assert "abc123" not in combined_detail
        assert "topsecret" not in combined_detail

    def test_format_safe_error_detail_escaped_quotes_fully_redacted(self):
        single_q = format_safe_error_detail(ValueError(r"password='a\'b c' rest"))
        assert single_q == "ValueError: password=[REDACTED] rest"
        assert "b c" not in single_q

        double_q = format_safe_error_detail(ValueError(r'token="x\"y z" tail'))
        assert double_q == "ValueError: token=[REDACTED] tail"
        assert "y z" not in double_q

    def test_redaction_uri_patterns_run_in_linear_time(self):
        import time

        t0 = time.monotonic()
        diag = format_safe_error_detail(ValueError("{'" + "a" * 40000))
        diag_elapsed = time.monotonic() - t0
        assert diag.startswith("ValueError: {'")
        assert diag_elapsed < 1.0

        t1 = time.monotonic()
        env_out = redact_env_vars({"BIG": "a" * 40000}, None)
        env_elapsed = time.monotonic() - t1
        assert len(env_out) == 1
        assert env_out[0]["name"] == "BIG"
        assert env_elapsed < 1.0

    def test_uri_userinfo_splits_at_last_at_sign(self):
        assert (
            redact_argv(
                ["tool", "--url", "postgres://admin:s3cr@tP4ss@db.example.com:5432/prod"]
            )[2]
            == "postgres://admin:[REDACTED]@db.example.com:5432/prod"
        )
        assert (
            redact_argv(
                [
                    "tool",
                    "--url",
                    "postgres://alice@corp.com:s3cr@tP4ss@db.example.com:5432/prod",
                ]
            )[2]
            == "postgres://alice@corp.com:[REDACTED]@db.example.com:5432/prod"
        )
        assert (
            redact_argv(["tool", "redis://:pa@ss@cache:6379/0"])[1]
            == "redis://:[REDACTED]@cache:6379/0"
        )
        assert (
            redact_argv(["tool", "https://tok@en@host/x"])[1]
            == "https://[REDACTED]@host/x"
        )
        diag = format_safe_error_detail(
            RuntimeError("connect failed for postgres://u:s3cr@tP4ss@h/db")
        )
        assert "tP4ss" not in diag
        assert "postgres://u:[REDACTED]@h/db" in diag

    def test_authorization_header_and_colon_kv_secrets_redacted(self):
        cred = "Zm9v" + "OmJhcg=="
        glpat_tok = "glpat-" + "a" * 24

        assert (
            redact_argv(["curl", "-H", "Authorization: Basic " + cred, "https://x"])[2]
            == "Authorization: Basic [REDACTED]"
        )
        assert (
            redact_argv(["curl", "-H", "X-Api-Key: SECRET123abc"])[2]
            == "X-Api-Key: [REDACTED]"
        )
        assert (
            redact_argv(["curl", "-H", "PRIVATE-TOKEN: " + glpat_tok])[2]
            == "PRIVATE-TOKEN: [REDACTED]"
        )
        assert (
            redact_argv(["tool", "a b password: hunter2"])[1]
            == "a b password: [REDACTED]"
        )
        assert (
            redact_argv(["tool", "msg: password: hunter2"])[1]
            == "msg: password: [REDACTED]"
        )
        assert (
            redact_argv(["tool", 'err: "api_key": "secret123"'])[1]
            == 'err: "api_key": [REDACTED]'
        )
        assert (
            redact_argv(["tool", "authorization:rawtoken123"])[1]
            == "authorization:[REDACTED]"
        )
        assert (
            format_safe_error_detail(RuntimeError("Authorization: Basic " + cred))
            == "RuntimeError: Authorization: Basic [REDACTED]"
        )
        assert (
            format_safe_error_detail(RuntimeError('Authorization: "secret123"'))
            == "RuntimeError: Authorization: [REDACTED]"
        )
        env_vals = _env_by_name({"HDR": "Proxy-Authorization: Basic " + cred})
        assert env_vals["HDR"]["value"] == "Proxy-Authorization: Basic [REDACTED]"
