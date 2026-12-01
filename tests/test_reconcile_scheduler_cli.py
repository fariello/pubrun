"""Unit tests for ``pubrun.reconcile._scheduler_cli`` shared helpers."""
from __future__ import annotations

import calendar
import os
import shutil
import signal
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict, List

import pytest

from pubrun.reconcile._scheduler_cli import (
    MAX_WARNINGS_PER_TOOL,
    SCHED_DEFAULT_TIMEOUT_SECONDS,
    SCHED_MAX_BATCH_SIZE,
    START_SKEW_SECONDS,
    STDERR_SNIPPET_LIMIT,
    BoundedWarnings,
    build_scheduler_env,
    chunk_ids,
    parse_duration_seconds,
    parse_memory_bytes,
    parse_scheduler_timestamp_utc,
    resolve_binary,
    resolve_signal_name,
    run_scheduler_cmd,
    sanitize_text,
    scheduler_ids,
    signal_exit_fields,
    start_time_matches,
    truncate_snippet,
    validate_batch_size,
    validate_timeout_seconds,
)
from pubrun.reconcile.base import ReconciliationCandidate


def test_module_constants() -> None:
    """Verify the documented default constants."""
    assert SCHED_MAX_BATCH_SIZE == 200
    assert SCHED_DEFAULT_TIMEOUT_SECONDS == 15.0
    assert MAX_WARNINGS_PER_TOOL == 5
    assert STDERR_SNIPPET_LIMIT == 200
    assert START_SKEW_SECONDS == 300.0


@pytest.mark.parametrize("value", [1, 50, 200])
def test_validate_batch_size_accepts_valid(value: int) -> None:
    assert validate_batch_size(value) == value


@pytest.mark.parametrize("value", [0, -1, 201, True, False, "5", 1.5, None])
def test_validate_batch_size_rejects_invalid(value: Any) -> None:
    with pytest.raises(ValueError):
        validate_batch_size(value)


def test_validate_batch_size_custom_maximum() -> None:
    assert validate_batch_size(10, maximum=10) == 10
    with pytest.raises(ValueError):
        validate_batch_size(11, maximum=10)


@pytest.mark.parametrize(
    ("value", "expected"),
    [(1, 1.0), (0.5, 0.5), (15.0, 15.0)],
)
def test_validate_timeout_seconds_accepts_valid(
    value: Any, expected: float
) -> None:
    result = validate_timeout_seconds(value)
    assert isinstance(result, float)
    assert result == expected


@pytest.mark.parametrize(
    "value",
    [
        0,
        0.0,
        -1.0,
        float("nan"),
        float("inf"),
        float("-inf"),
        True,
        False,
        "5",
        None,
        pytest.param(10 ** 400, id="overflow_int"),
    ],
)
def test_validate_timeout_seconds_rejects_invalid(value: Any) -> None:
    with pytest.raises(ValueError):
        validate_timeout_seconds(value)


def test_chunk_ids_deduplicates_and_splits_in_order() -> None:
    ids = [f"job-{i}" for i in range(450)]
    ids.insert(10, "job-0")
    ids.append("job-250")

    chunks = chunk_ids(ids, 200)
    assert [len(c) for c in chunks] == [200, 200, 50]
    flattened = [item for chunk in chunks for item in chunk]
    assert flattened == [f"job-{i}" for i in range(450)]


def test_chunk_ids_empty_and_invalid_batch_size() -> None:
    assert chunk_ids([], 200) == []
    with pytest.raises(ValueError):
        chunk_ids(["1"], 0)
    with pytest.raises(ValueError):
        chunk_ids(["1"], 201)
    with pytest.raises(ValueError):
        chunk_ids(["1"], True)


def test_resolve_binary_behavior(monkeypatch: pytest.MonkeyPatch) -> None:
    which_calls: List[str] = []

    def fake_which(name: str) -> str:
        which_calls.append(name)
        return f"/usr/bin/{name}"

    monkeypatch.setattr(shutil, "which", fake_which)

    assert resolve_binary(None, "qstat") == "/usr/bin/qstat"
    assert which_calls == ["qstat"]

    assert resolve_binary("", "qstat") is None
    assert resolve_binary("  ", "qstat") is None
    assert resolve_binary(" /opt/pbs/bin/qstat ", "qstat") == "/opt/pbs/bin/qstat"
    # None of the explicit configured values should search PATH.
    assert which_calls == ["qstat"]


def test_build_scheduler_env_strips_and_overrides_without_mutating_environ(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("SCHED_PREFIX_ONE", "drop-1")
    monkeypatch.setenv("SCHED_PREFIX_TWO", "drop-2")
    monkeypatch.setenv("LSB_BJOBS_FORMAT", "custom")
    monkeypatch.setenv("KEEP_ME_VAR", "stay")
    monkeypatch.setenv("TZ", "America/New_York")
    monkeypatch.setenv("LC_ALL", "en_US.UTF-8")

    before = dict(os.environ)
    env = build_scheduler_env(
        strip_prefixes=["", "SCHED_PREFIX_"],
        strip_names=("LSB_BJOBS_FORMAT",),
        overrides={"LSB_DISPLAY_YEAR": "Y", "KEEP_ME_OVERRIDE": "yes"},
    )

    assert "SCHED_PREFIX_ONE" not in env
    assert "SCHED_PREFIX_TWO" not in env
    assert "LSB_BJOBS_FORMAT" not in env
    assert env["KEEP_ME_VAR"] == "stay"
    assert env["TZ"] == "UTC"
    assert env["LC_ALL"] == "C"
    assert env["LSB_DISPLAY_YEAR"] == "Y"
    assert env["KEEP_ME_OVERRIDE"] == "yes"
    assert dict(os.environ) == before


def test_run_scheduler_cmd_passes_safe_arguments_and_propagates_exceptions() -> None:
    captured: Dict[str, Any] = {}

    def fake_runner(cmd: List[str], **kwargs: Any) -> subprocess.CompletedProcess[str]:
        captured["cmd"] = cmd
        captured["kwargs"] = kwargs
        return subprocess.CompletedProcess(cmd, 0, stdout="ok", stderr="")

    result = run_scheduler_cmd(
        fake_runner,
        ["/usr/bin/qstat", "-x"],
        timeout_seconds=12.5,
        env={"TZ": "UTC", "LC_ALL": "C"},
    )
    assert result.returncode == 0
    assert result.stdout == "ok"
    assert captured["cmd"] == ["/usr/bin/qstat", "-x"]
    assert captured["kwargs"] == {
        "shell": False,
        "capture_output": True,
        "text": True,
        "encoding": "utf-8",
        "errors": "replace",
        "timeout": 12.5,
        "env": {"TZ": "UTC", "LC_ALL": "C"},
    }

    def failing_runner(cmd: List[str], **kwargs: Any) -> Any:
        raise subprocess.TimeoutExpired(cmd=cmd, timeout=12.5)

    with pytest.raises(subprocess.TimeoutExpired):
        run_scheduler_cmd(
            failing_runner,
            ["/usr/bin/qstat"],
            timeout_seconds=12.5,
            env={"TZ": "UTC"},
        )


def test_run_scheduler_cmd_does_not_import_subprocesses_when_unloaded(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delitem(sys.modules, "pubrun.capture.subprocesses", raising=False)

    called = False

    def fake_runner(cmd: List[str], **kwargs: Any) -> str:
        nonlocal called
        called = True
        assert "pubrun.capture.subprocesses" not in sys.modules
        return "done"

    assert (
        run_scheduler_cmd(
            fake_runner,
            ["echo", "hi"],
            timeout_seconds=5.0,
            env={"TZ": "UTC"},
        )
        == "done"
    )
    assert called
    assert "pubrun.capture.subprocesses" not in sys.modules


def test_run_scheduler_cmd_activates_disable_spy_when_loaded() -> None:
    import pubrun.capture.subprocesses as subproc_mod

    depth_before = subproc_mod._spy_depth()
    observed_depths: List[int] = []

    def fake_runner(cmd: List[str], **kwargs: Any) -> str:
        observed_depths.append(subproc_mod._spy_depth())
        return "ok"

    assert (
        run_scheduler_cmd(
            fake_runner,
            ["qstat"],
            timeout_seconds=5.0,
            env={"TZ": "UTC"},
        )
        == "ok"
    )
    assert observed_depths == [depth_before + 1]
    assert observed_depths[0] >= 1
    assert subproc_mod._spy_depth() == depth_before


def test_sanitize_text_strips_ansi_controls_and_handles_non_strings() -> None:
    raw = "\x1b[31merror:\x1b[0m\tbad\x07line\x7f\n  next\x1b]0;title\x07  word "
    assert sanitize_text(raw) == "error: bad line next word"
    assert sanitize_text(None) == ""
    assert sanitize_text(123) == ""
    assert sanitize_text(["a"]) == ""


def test_truncate_snippet_bounds_and_edge_limits() -> None:
    long_text = "a" * 300
    truncated = truncate_snippet(long_text)
    assert len(truncated) == 200
    assert truncated == ("a" * 197) + "..."

    assert truncate_snippet("short text") == "short text"
    assert truncate_snippet("b" * 200) == "b" * 200
    assert truncate_snippet("abcdef", limit=3) == "abc"
    assert truncate_snippet("abcdef", limit=2) == "ab"
    assert truncate_snippet("abcdef", limit=1) == "a"
    assert truncate_snippet("abcdef", limit=4) == "a..."
    assert truncate_snippet("abcdef", limit=0) == ""
    assert truncate_snippet("abcdef", limit=-5) == ""
    assert truncate_snippet("\x1b[31mhello\x1b[0m\nworld", limit=20) == "hello world"


def test_bounded_warnings_cap_idempotence_and_validation() -> None:
    bw = BoundedWarnings("qstat")
    for idx in range(7):
        bw.add(f"warn-{idx}")

    first = bw.finish()
    assert first == [
        "warn-0",
        "warn-1",
        "warn-2",
        "warn-3",
        "warn-4",
        "Suppressed 2 additional qstat warning(s).",
    ]
    # Mutating the returned list must not alter internal state.
    first.append("mutated")
    assert bw.finish() == [
        "warn-0",
        "warn-1",
        "warn-2",
        "warn-3",
        "warn-4",
        "Suppressed 2 additional qstat warning(s).",
    ]

    few = BoundedWarnings("bjobs")
    for idx in range(3):
        few.add(f"m-{idx}")
    assert few.finish() == ["m-0", "m-1", "m-2"]

    zero_cap = BoundedWarnings("qacct", limit=0)
    zero_cap.add("dropped")
    assert zero_cap.finish() == ["Suppressed 1 additional qacct warning(s)."]

    for bad_limit in (-1, True, False, "5", 1.5):
        with pytest.raises(ValueError):
            BoundedWarnings("qstat", limit=bad_limit)  # type: ignore[arg-type]


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        (
            "Mon Nov 30 10:00:00 2026",
            float(calendar.timegm((2026, 11, 30, 10, 0, 0, 0, 0, 0))),
        ),
        (
            "Mon Nov  3 09:05:07 2026",
            float(calendar.timegm((2026, 11, 3, 9, 5, 7, 0, 0, 0))),
        ),
        (
            "sun jan 1 00:00:00 2026",
            float(calendar.timegm((2026, 1, 1, 0, 0, 0, 0, 0, 0))),
        ),
        (
            "Nov 30 10:00:00 2026",
            float(calendar.timegm((2026, 11, 30, 10, 0, 0, 0, 0, 0))),
        ),
        (
            "Nov 30 10:00 2026",
            float(calendar.timegm((2026, 11, 30, 10, 0, 0, 0, 0, 0))),
        ),
        (
            "Nov 30 2026 10:00",
            float(calendar.timegm((2026, 11, 30, 10, 0, 0, 0, 0, 0))),
        ),
        (
            "Nov 30 2026 10:00:00",
            float(calendar.timegm((2026, 11, 30, 10, 0, 0, 0, 0, 0))),
        ),
        (
            "11/30/2026 10:00:00",
            float(calendar.timegm((2026, 11, 30, 10, 0, 0, 0, 0, 0))),
        ),
        (
            "11/30/2026 10:00:00.123",
            float(calendar.timegm((2026, 11, 30, 10, 0, 0, 0, 0, 0))) + 0.123,
        ),
        (
            "11/30/2026 10:00:00.5",
            float(calendar.timegm((2026, 11, 30, 10, 0, 0, 0, 0, 0))) + 0.5,
        ),
        (
            "11/30/2026 10:00:00.123456789",
            float(calendar.timegm((2026, 11, 30, 10, 0, 0, 0, 0, 0))) + 0.123456,
        ),
        (1796032800, 1796032800.0),
        (1796032800.25, 1796032800.25),
        (
            "Fri Jan  1 00:00:00 1960",
            float(calendar.timegm((1960, 1, 1, 0, 0, 0, 0, 0, 0))),
        ),
    ],
)
def test_parse_scheduler_timestamp_utc_valid(raw: Any, expected: float) -> None:
    parsed = parse_scheduler_timestamp_utc(raw)
    assert isinstance(parsed, float)
    assert parsed == pytest.approx(expected, abs=1e-6)


@pytest.mark.parametrize(
    "raw",
    [
        None,
        "",
        "   ",
        "-",
        "-/-",
        "N/A",
        "n/a",
        "unknown",
        "UNKNOWN",
        "Nov 30 10:00",
        "Nov 30 10:00:00",
        "Nov 30 2026 10:00 2026",
        "Nov 30 2026 10:00:00 2026",
        "Nov 30 10:00 2026 L",
        "Nov 30 10:00 2026 E",
        "Nov 30 10:00 2026 X",
        "Nov 30 2026 10:00 L",
        "Foo Nov 30 10:00:00 2026",
        "Mon Foo 30 10:00:00 2026",
        "Mon Feb 30 10:00:00 2026",
        "02/30/2026 10:00:00",
        "13/01/2026 10:00:00",
        "11/30/2026 25:00:00",
        "11/30/2026 10:00:00.",
        0,
        0.0,
        -1,
        -100.5,
        True,
        False,
        float("nan"),
        float("inf"),
        float("-inf"),
        pytest.param(10 ** 400, id="overflow_int"),
        [],
        {},
    ],
)
def test_parse_scheduler_timestamp_utc_rejected(raw: Any) -> None:
    assert parse_scheduler_timestamp_utc(raw) is None


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("01:02:03", 3723.0),
        ("100:00:00", 360000.0),
        ("0:00:00", 0.0),
        ("3600 second(s)", 3600.0),
        ("3600SECOND(S)", 3600.0),
        ("3600s", 3600.0),
        ("3600 S", 3600.0),
        ("300", 300.0),
        ("300.5", 300.5),
        ("0", 0.0),
        ("  12.25 s  ", 12.25),
    ],
)
def test_parse_duration_seconds_valid(raw: str, expected: float) -> None:
    result = parse_duration_seconds(raw)
    assert isinstance(result, float)
    assert result == expected


@pytest.mark.parametrize(
    "raw",
    [
        None,
        300,
        300.5,
        True,
        "",
        "   ",
        "-5",
        "-01:00:00",
        "01:99:00",
        "01:00:60",
        "+300",
        "1_000",
        "1e5",
        "nan",
        "inf",
        "300 seconds",
        "300m",
        pytest.param("1" + "0" * 400, id="overflow_str"),
    ],
)
def test_parse_duration_seconds_rejected(raw: Any) -> None:
    assert parse_duration_seconds(raw) is None


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("1048576kb", 1073741824),
        ("123 Mbytes", 128974848),
        ("1.5G", 1610612736),
        ("0.000B", 0),
        ("4096", 4096),
        ("2b", 2),
        ("2K", 2 * 1024),
        ("2KiB", 2 * 1024),
        ("2 kbytes", 2 * 1024),
        ("3m", 3 * 1024 ** 2),
        ("3MB", 3 * 1024 ** 2),
        ("3MiB", 3 * 1024 ** 2),
        ("4gb", 4 * 1024 ** 3),
        ("4GiB", 4 * 1024 ** 3),
        ("4 Gbytes", 4 * 1024 ** 3),
        ("1T", 1024 ** 4),
        ("1TB", 1024 ** 4),
        ("1TiB", 1024 ** 4),
        ("1 tbytes", 1024 ** 4),
    ],
)
def test_parse_memory_bytes_valid(raw: str, expected: int) -> None:
    result = parse_memory_bytes(raw)
    assert isinstance(result, int)
    assert result == expected


@pytest.mark.parametrize(
    "raw",
    [
        None,
        1024,
        True,
        "",
        "   ",
        "-10M",
        "+10M",
        "NaN",
        "inf",
        "10PB",
        "10foo",
        "1e5K",
        pytest.param("1" + "0" * 400 + ".5G", id="overflow_mem"),
    ],
)
def test_parse_memory_bytes_rejected(raw: Any) -> None:
    assert parse_memory_bytes(raw) is None


def test_resolve_signal_name_and_signal_exit_fields(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    assert resolve_signal_name(9) == "SIGKILL"
    assert resolve_signal_name(15) == "SIGTERM"
    assert resolve_signal_name(60) == "SIG60"

    assert signal_exit_fields(9) == (137, 9, "SIGKILL")
    assert signal_exit_fields(15) == (143, 15, "SIGTERM")
    assert signal_exit_fields(60) == (188, 60, "SIG60")
    assert signal_exit_fields(1) == (129, 1, "SIGHUP")
    assert signal_exit_fields(64) is not None
    assert signal_exit_fields(64)[0] == 192
    assert signal_exit_fields(64)[1] == 64

    for invalid in (0, -1, 65, True, False, "9", 9.0, None):
        assert signal_exit_fields(invalid) is None

    # Verify the fallback table when signal.Signals does not recognize a code.
    def raising_signals(_sig: int) -> Any:
        raise ValueError("unsupported")

    monkeypatch.setattr(signal, "Signals", raising_signals)
    assert resolve_signal_name(9) == "SIGKILL"
    assert resolve_signal_name(24) == "SIGXCPU"
    assert resolve_signal_name(25) == "SIGXFSZ"
    assert resolve_signal_name(60) == "SIG60"


def test_start_time_matches_window_unknowns_and_validation() -> None:
    # Inside window and at exact 300s boundaries.
    assert start_time_matches(1000.0, 1000.0, 2000.0) is True
    assert start_time_matches(700.0, 1000.0, 2000.0) is True
    assert start_time_matches(2300.0, 1000.0, 2000.0) is True

    # Outside window by 301 seconds before start or after end.
    assert start_time_matches(699.0, 1000.0, 2000.0) is False
    assert start_time_matches(2301.0, 1000.0, 2000.0) is False

    # Unknown (None or non-finite) values do not reject.
    assert start_time_matches(None, 1000.0, 2000.0) is True
    assert start_time_matches(float("nan"), 1000.0, 2000.0) is True
    assert start_time_matches(float("inf"), 1000.0, 2000.0) is True
    assert start_time_matches(1000.0, None, None) is True
    assert start_time_matches(1000.0, float("nan"), float("inf")) is True
    assert start_time_matches(699.0, None, 2000.0) is True
    assert start_time_matches(2301.0, 1000.0, None) is True

    # Zero skew is valid.
    assert start_time_matches(999.0, 1000.0, 2000.0, skew_seconds=0.0) is False
    assert start_time_matches(1000.0, 1000.0, 2000.0, skew_seconds=0.0) is True

    for bad_skew in (-1, -0.1, float("nan"), float("inf"), True, False, "300"):
        with pytest.raises(ValueError):
            start_time_matches(1000.0, 1000.0, 2000.0, skew_seconds=bad_skew)  # type: ignore[arg-type]


def test_scheduler_ids_extraction() -> None:
    run_dir = Path("/tmp/run-1")

    cand = ReconciliationCandidate(
        run_dir=run_dir,
        scheduler={
            "kind": "pbs",
            "job_id": " 1234[5].srv ",
            "array_job_id": " 1234 ",
            "array_task_id": " 5 ",
        },
    )
    assert scheduler_ids(cand, "pbs") == ("1234[5].srv", "1234", "5")
    assert scheduler_ids(cand, "lsf") is None

    non_dict = ReconciliationCandidate(run_dir=run_dir, scheduler=None)
    assert scheduler_ids(non_dict, "pbs") is None

    bad_type = ReconciliationCandidate(
        run_dir=run_dir,
        scheduler="pbs",  # type: ignore[arg-type]
    )
    assert scheduler_ids(bad_type, "pbs") is None

    blank_job = ReconciliationCandidate(
        run_dir=run_dir,
        scheduler={"kind": "pbs", "job_id": "   "},
    )
    assert scheduler_ids(blank_job, "pbs") is None

    non_str_job = ReconciliationCandidate(
        run_dir=run_dir,
        scheduler={"kind": "pbs", "job_id": 1234},
    )
    assert scheduler_ids(non_str_job, "pbs") is None

    non_str_array = ReconciliationCandidate(
        run_dir=run_dir,
        scheduler={
            "kind": "lsf",
            "job_id": "999",
            "array_job_id": 999,
            "array_task_id": "   ",
        },
    )
    assert scheduler_ids(non_str_array, "lsf") == ("999", None, None)
