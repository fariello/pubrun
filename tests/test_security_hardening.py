"""Behavioral regression tests for redaction, meta_ref sandbox, TUI safety, and benchmarks."""

import csv
import importlib.util
import json
import sys
import zipfile
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

import pytest

from pubrun.capture.redaction import format_safe_error_detail, redact_argv
from pubrun.capture.subprocesses import SubprocessSpy
from pubrun.report.utils import _is_meta_ref_allowed
from pubrun.__main__ import _format_rerun_cmd_for_platform


def _load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_empty_username_uri_credentials_are_redacted() -> None:
    """Empty-username URIs like https://:pat@host and redis://:pass@host must be redacted."""
    argv = [
        "git",
        "clone",
        "https://:ghp_SuperSecretToken123@github.com/org/repo.git",
        "redis://:redispass99@cache.internal:6379/0",
    ]
    out = redact_argv(argv)
    assert "ghp_SuperSecretToken123" not in " ".join(out)
    assert "redispass99" not in " ".join(out)
    assert "https://:[REDACTED]@github.com/org/repo.git" in out
    assert "redis://:[REDACTED]@cache.internal:6379/0" in out

    err = format_safe_error_detail(RuntimeError("connect redis://:topsecret@host:6379"))
    assert "topsecret" not in err
    assert ":[REDACTED]@host:6379" in err


def test_redact_argv_handles_non_flag_kv_and_unsplit_command_strings() -> None:
    """Non-flag KEY=VALUE (env/Hydra) and unsplit shell command strings must be redacted."""
    argv = [
        "env",
        "DB_PASSWORD=hunter2",
        "api_key=my_hydra_secret",
        "NORMAL_VAR=hello",
        "API_TOKEN=tok123 --password=pw456 python train.py",
    ]
    out = redact_argv(argv)
    joined = " ".join(out)
    assert "hunter2" not in joined
    assert "my_hydra_secret" not in joined
    assert "tok123" not in joined
    assert "pw456" not in joined
    assert "DB_PASSWORD=[REDACTED]" in out
    assert "api_key=[REDACTED]" in out
    assert "NORMAL_VAR=hello" in out


def test_meta_ref_allowed_dirs_fails_closed_on_string_and_empty_entries(
    tmp_path: Path, monkeypatch
) -> None:
    """A string meta_ref_allowed_dirs typo must not iterate '/' and disable the sandbox."""
    manifest_dir = tmp_path / "run_a"
    manifest_dir.mkdir()
    outside = tmp_path / "secret" / "meta.json"
    outside.parent.mkdir()
    outside.write_text("{}", encoding="utf-8")

    monkeypatch.setattr(
        "pubrun.config.resolve_config",
        lambda: {"report": {"allow_external_meta_ref": False, "meta_ref_allowed_dirs": "/scratch/meta"}},
    )
    assert _is_meta_ref_allowed(manifest_dir, outside) is False

    monkeypatch.setattr(
        "pubrun.config.resolve_config",
        lambda: {"report": {"allow_external_meta_ref": False, "meta_ref_allowed_dirs": ["", "   "]}},
    )
    assert _is_meta_ref_allowed(manifest_dir, outside) is False


def test_windows_rerun_cmd_formatting_uses_proper_quoting(monkeypatch) -> None:
    """Windows rerun command formatting must handle apostrophes, spaces, and backslashes safely."""
    monkeypatch.setattr(sys, "platform", "win32")
    cmd = "cd '/tmp/it'\\''s a dir' && python train.py --msg 'hello world'"
    formatted = _format_rerun_cmd_for_platform(cmd)
    assert "\n" in formatted
    cd_line, py_line = formatted.split("\n", 1)
    assert cd_line.startswith("cd ")
    assert "it's a dir" in cd_line
    assert '"hello world"' in py_line

    # Unquoted Windows backslash paths must keep all backslashes intact
    win_cmd = r"cd C:\work\project\runs && python C:\work\project\train.py --epochs 3"
    win_fmt = _format_rerun_cmd_for_platform(win_cmd)
    assert win_fmt == r"cd C:\work\project\runs" + "\n" + r"python C:\work\project\train.py --epochs 3"


def test_share_safety_catches_sys_path_filesystem_and_forward_slash_windows() -> None:
    """share_safety catches unredacted sys_path, filesystem path/mount_point, and C:/Users/."""
    from pubrun._bench import share_safety as ss

    bad_sys = {"machine": {"python": {"sys_path": ["/opt/venv/lib"]}}}
    ok, reasons = ss.check_share_safe(bad_sys)
    assert not ok and any("sys_path" in r for r in reasons)

    bad_fs = {"machine": {"filesystem": {"cwd": {"path": "/scratch/lab", "mount_point": "/scratch"}}}}
    ok, reasons = ss.check_share_safe(bad_fs)
    assert not ok and any("filesystem.cwd.path" in r for r in reasons)

    bad_win = {"notes": "ran in C:/Users/carol/project"}
    ok, reasons = ss.check_share_safe(bad_win)
    assert not ok

    good = {
        "machine": {
            "python": {"sys_path": ["<redacted>", "<redacted>"]},
            "filesystem": {"cwd": {"path": "<redacted>", "mount_point": "<redacted>"}},
        }
    }
    ok, reasons = ss.check_share_safe(good)
    assert ok and reasons == []


def test_aggregate_sanitizes_markdown_and_csv_formula_injection(tmp_path: Path) -> None:
    """benchmarks/aggregate.py neutralizes CSV formula prefixes and escapes Markdown cells."""
    repo_root = Path(__file__).resolve().parent.parent
    agg_path = repo_root / "benchmarks" / "aggregate.py"
    if not agg_path.is_file():
        pytest.skip("checkout-only benchmarks/aggregate.py not present")
    agg = _load_module("aggregate_test_mod", agg_path)

    rows = [
        {
            "machine": "=cmd|' /C calc'!A0\n<script>alert(1)</script>[x](http://evil)",
            "pubrun_version": "+1.4.0",
            "pubrun_commit": "-deadbeef|evil`tick`",
            "generated_utc": "@2026-12-04T00:00:00+00:00",
            "group": "startup",
            "scenario": "@evil_scenario|pipe`tick`",
            "mode": "minimal",
            "workload": "noop",
            "median_ms": 12.5,
            "p95_ms": 15.0,
            "stdev_ms": 1.1,
            "n": 10,
            "vs_baseline": "",
            "overhead_ms": -0.5,
            "overhead_pct": -1.2,
        }
    ]
    csv_path = tmp_path / "summary.csv"
    md_path = tmp_path / "summary.md"
    agg.write_csv(rows, csv_path)
    agg.write_markdown(rows, md_path)

    with open(csv_path, newline="", encoding="utf-8") as f:
        parsed = list(csv.DictReader(f))
    assert parsed[0]["machine"].startswith("'=")
    assert parsed[0]["pubrun_version"].startswith("'+")
    assert parsed[0]["pubrun_commit"].startswith("'-")
    assert parsed[0]["generated_utc"].startswith("'@")
    assert parsed[0]["scenario"].startswith("'@")
    # Numeric negative values remain numeric (not quoted)
    assert parsed[0]["overhead_ms"] == "-0.5"

    md_text = md_path.read_text(encoding="utf-8")
    assert "<script>" not in md_text
    assert "&lt;script&gt;" in md_text
    assert "\\|" in md_text
    assert "\\`" in md_text
    # No injected newline breaking the table row
    table_rows = [ln for ln in md_text.splitlines() if ln.startswith("| ") and "Machine" not in ln]
    assert len(table_rows) == 1


def test_boolean_sensitive_flags_subcommands_and_redacted_marker_preservation() -> None:
    """Boolean sensitive flags and subcommands must not leak following secrets or corrupt [REDACTED]."""
    cases = [
        ("--use-auth --password supersecret", "--use-auth --password [REDACTED]"),
        ("--use-key --password supersecret", "--use-key --password [REDACTED]"),
        ("--token --secret supersecret", "--token --secret [REDACTED]"),
        ("auth --password supersecret", "auth --password [REDACTED]"),
    ]
    for raw_cmd, expected_cmd in cases:
        unsplit_out = redact_argv([raw_cmd])
        assert unsplit_out == [expected_cmd]
        assert "supersecret" not in unsplit_out[0]

        tokenized_out = redact_argv(raw_cmd.split())
        assert " ".join(tokenized_out) == expected_cmd
        assert "supersecret" not in " ".join(tokenized_out)

        err_out = format_safe_error_detail(RuntimeError(raw_cmd))
        assert err_out == f"RuntimeError: {expected_cmd}"
        assert "supersecret" not in err_out

    assert redact_argv(["curl", "-H", "Bearer tok123"]) == ["curl", "-H", "Bearer [REDACTED]"]
    bearer_err = format_safe_error_detail(RuntimeError("Bearer tok123"))
    assert bearer_err == "RuntimeError: Bearer [REDACTED]"
    assert "tok123" not in bearer_err

    for already_redacted in (
        "--password [REDACTED]",
        "--password=[REDACTED]",
        "password: [REDACTED]",
    ):
        argv_out = redact_argv([f"cmd {already_redacted}"])
        assert "[REDACTED]]" not in argv_out[0]
        assert already_redacted in argv_out[0]

        err_out = format_safe_error_detail(RuntimeError(already_redacted))
        assert err_out == f"RuntimeError: {already_redacted}"
        assert "[REDACTED]]" not in err_out


def test_windows_mid_token_quote_splitting_and_redaction() -> None:
    """Windows non-POSIX splitting keeps mid-token quoted values intact so redact_argv hides full secrets."""
    assert SubprocessSpy._safe_shlex_split("", posix=False) == []
    assert SubprocessSpy._safe_shlex_split("   \t\n  ", posix=False) == []

    # Empty quoted tokens
    assert SubprocessSpy._safe_shlex_split('""', posix=False) == [""]
    assert SubprocessSpy._safe_shlex_split('a "" b', posix=False) == ["a", "", "b"]
    empty_pw_tokens = SubprocessSpy._safe_shlex_split('--password=""', posix=False)
    assert empty_pw_tokens == ["--password="]
    assert redact_argv(empty_pw_tokens) == ["--password=[REDACTED]"]

    # Trailing backslash before closing quote stays verbatim and closes cleanly
    assert SubprocessSpy._safe_shlex_split('"C:\\dir\\"', posix=False) == ["C:\\dir\\"]

    # Mid-token double and single quotes, nested opposite quotes, backslashes, and KEY="val"
    cmd = (
        r'tool.exe --password="my secret" '
        "--token='my other secret' "
        r'--data="C:\Program Files\a.csv" KEY="top secret" '
        '''--api-key="it's secret" --secret='a "b" c' '''
        r"C:\work\O'Brien\train.py --password supersecret"
    )
    tokens = SubprocessSpy._safe_shlex_split(cmd, posix=False)
    assert tokens == [
        "tool.exe",
        "--password=my secret",
        "--token=my other secret",
        r"--data=C:\Program Files\a.csv",
        "KEY=top secret",
        "--api-key=it's secret",
        '--secret=a "b" c',
        r"C:\work\O'Brien\train.py",
        "--password",
        "supersecret",
    ]

    redacted = redact_argv(tokens)
    assert redacted == [
        "tool.exe",
        "--password=[REDACTED]",
        "--token=[REDACTED]",
        r"--data=C:\Program Files\a.csv",
        "KEY=[REDACTED]",
        "--api-key=[REDACTED]",
        "--secret=[REDACTED]",
        r"C:\work\O'Brien\train.py",
        "--password",
        "[REDACTED]",
    ]
    joined = " ".join(redacted)
    for leaked in ("my secret", "my other secret", "top secret", "it's secret", 'a "b" c', "supersecret"):
        assert leaked not in joined

    # Unterminated quotes fall back to [args]
    unterminated = r'app.exe --password="unterminated secret'
    assert SubprocessSpy._safe_shlex_split(unterminated, posix=False) == [unterminated]
