"""Unit tests for structured read payload and JSONL builders in diagnostics and methods."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

import pytest

from pubrun.report import diagnostics
from pubrun.report.diagnostics import (
    DiagnosticsError,
    MAX_JSON_LOG_BYTES,
    build_lock_only_logs_payload,
    build_resources_payload,
    build_show_payload,
    iter_resources_jsonl,
    iter_show_section_jsonl,
)
from pubrun.report.methods import (
    build_methods_payload,
    generate_report,
    generate_report_multi,
)


def _sample_manifest(
    run_id: str = "20261128-120000-abc123",
    **overrides: Any,
) -> Dict[str, Any]:
    manifest: Dict[str, Any] = {
        "schema_version": "1.0",
        "manifest_type": "pubrun-manifest",
        "run": {
            "run_id": run_id,
            "library_version": "1.4.0",
            "library_commit": "0123456789abcdef",
        },
        "status": {"outcome": "completed"},
        "invocation": {
            "argv": ["train.py", "--epochs", "5"],
            "script": {"basename": "train.py"},
        },
        "timing": {
            "started_at_utc": 1700000000.0,
            "ended_at_utc": 1700000060.0,
            "elapsed_seconds": 60.0,
        },
        "signals": {"exit_code": 0},
        "python": {"version": "3.11.6 final", "implementation": "cpython", "executable": "/usr/bin/python3"},
        "host": {"hostname": "node-a", "os_name": "Ubuntu_Linux", "os_version": "22.04"},
        "hardware": {
            "cpu": {"model": "AMD EPYC 7763"},
            "memory_total_bytes": 64 * 1024**3,
        },
        "git": {"commit": "abcdef1234567890"},
        "environment": {
            "capture_state": {"status": "ok"},
            "variables": [
                {"name": "MODE", "value": {"representation": "plain", "value": "train"}},
                {"name": "SECRET_KEY", "value": {"representation": "redacted"}},
            ],
        },
        "packages": {
            "capture_state": {"status": "ok"},
            "records": [
                {"name": "numpy", "version": "1.26.4"},
                {"name": "torch", "version": "2.2.0"},
            ],
            "unresolved": [
                {"module": "custom_ext", "reason": "no_dist_info", "detail": "local module"}
            ],
        },
        "resources": {
            "scope": "process",
            "peak_rss_bytes": 200 * 1024**2,
            "peak_cpu_percent": 82.5,
            "end_rss_bytes": 150 * 1024**2,
            "system_memory": {
                "start": {"available_bytes": 32 * 1024**3, "total_bytes": 64 * 1024**3},
                "min_available": {"available_bytes": 30 * 1024**3},
            },
            "load_average": {"start": {"1min": 1.25}, "max_1min": 2.5},
            "system_iowait_pct": {"max": 3.4},
            "io_counters": {"delta": {"read_bytes": 4096, "write_bytes": 8192}},
        },
    }
    for key, val in overrides.items():
        if isinstance(val, dict) and isinstance(manifest.get(key), dict):
            manifest[key] = {**manifest[key], **val}
        else:
            manifest[key] = val
    return manifest


def _write_run(
    tmp_path: Path,
    *,
    run_id: str = "20261128-120000-abc123",
    manifest: Optional[Dict[str, Any]] = None,
    events: Optional[List[Any]] = None,
    stdout_text: Optional[str] = None,
    stderr_text: Optional[str] = None,
    resolved_config: Any = None,
) -> Path:
    run_dir = tmp_path / f"pubrun-{run_id}"
    run_dir.mkdir(parents=True, exist_ok=True)
    m = manifest if manifest is not None else _sample_manifest(run_id=run_id)
    manifest_path = run_dir / "manifest.json"
    manifest_path.write_text(json.dumps(m), encoding="utf-8")

    if events is not None:
        lines = [
            ev if isinstance(ev, str) else json.dumps(ev)
            for ev in events
        ]
        (run_dir / "events.jsonl").write_text("\n".join(lines) + ("\n" if lines else ""), encoding="utf-8")

    if stdout_text is not None:
        (run_dir / "stdout.log").write_bytes(stdout_text.encode("utf-8"))
    if stderr_text is not None:
        (run_dir / "stderr.log").write_bytes(stderr_text.encode("utf-8"))
    if resolved_config is not None:
        if isinstance(resolved_config, str):
            (run_dir / "config.resolved.json").write_text(resolved_config, encoding="utf-8")
        else:
            (run_dir / "config.resolved.json").write_text(json.dumps(resolved_config), encoding="utf-8")

    return manifest_path


class TestBuildShowPayload:
    """Behavioral tests for diagnostics.build_show_payload."""

    def test_depths_reproducibility_and_resolved_config(self, tmp_path, monkeypatch, capsys):
        cfg = {"core": {"output_dir": "./runs"}, "capture": {"packages": {"mode": "imported"}}}
        manifest_path = _write_run(tmp_path, resolved_config=cfg)

        # Ensure pubrun.report.checks is not imported by standard/deep depth assessment.
        monkeypatch.delitem(sys.modules, "pubrun.report.checks", raising=False)

        basic_payload, basic_warnings = build_show_payload(str(manifest_path), depth="basic")
        assert basic_payload["mode"] == "run"
        assert basic_payload["depth"] == "basic"
        assert basic_payload["run_id"] == "20261128-120000-abc123"
        assert basic_payload["run_dir"] == str(manifest_path.parent)
        assert basic_payload["manifest_path"] == str(manifest_path)
        assert isinstance(basic_payload["manifest"], dict)
        assert isinstance(basic_payload["parent_metadata"], dict)
        assert basic_payload["parent_metadata"]["status"] == "none"
        assert basic_payload["reproducibility"] is None
        assert basic_payload["resolved_config"] is None
        assert basic_payload["failed_sections"] == []
        assert basic_warnings == []
        assert "pubrun.report.checks" not in sys.modules

        std_payload, std_warnings = build_show_payload(str(manifest_path), depth="standard")
        assert std_payload["depth"] == "standard"
        assert isinstance(std_payload["reproducibility"], dict)
        assert "categories" in std_payload["reproducibility"]
        assert "findings" in std_payload["reproducibility"]
        assert std_payload["resolved_config"] is None
        assert std_warnings == []
        assert "pubrun.report.checks" not in sys.modules

        deep_payload, deep_warnings = build_show_payload(str(manifest_path), depth="deep")
        assert deep_payload["depth"] == "deep"
        assert isinstance(deep_payload["reproducibility"], dict)
        assert deep_payload["resolved_config"] == cfg
        assert deep_warnings == []
        assert "pubrun.report.checks" not in sys.modules
        assert capsys.readouterr().out == ""

    def test_deep_ignores_non_dict_resolved_config(self, tmp_path):
        manifest_path = _write_run(tmp_path, resolved_config="[1, 2, 3]")
        payload, _ = build_show_payload(str(manifest_path), depth="deep")
        assert payload["resolved_config"] is None

    def test_invalid_depth_and_section_raise_exit_code_2(self, tmp_path):
        manifest_path = _write_run(tmp_path)

        with pytest.raises(DiagnosticsError) as depth_exc:
            build_show_payload(str(manifest_path), depth="verbose")
        assert depth_exc.value.exit_code == 2
        assert "verbose" in depth_exc.value.message

        with pytest.raises(DiagnosticsError) as sec_exc:
            build_show_payload(str(manifest_path), section="bogus")
        assert sec_exc.value.exit_code == 2
        assert "bogus" in sec_exc.value.message

    def test_missing_and_corrupt_manifest_raise_exit_code_1(self, tmp_path):
        with pytest.raises(DiagnosticsError) as missing_exc:
            build_show_payload(str(tmp_path / "does-not-exist" / "manifest.json"))
        assert missing_exc.value.exit_code == 1

        bad_path = tmp_path / "bad_manifest.json"
        bad_path.write_text("{not valid json", encoding="utf-8")
        with pytest.raises(DiagnosticsError) as corrupt_exc:
            build_show_payload(str(bad_path))
        assert corrupt_exc.value.exit_code == 1

    def test_events_summary_absent_truncated_corrupt_and_unreadable(self, tmp_path):
        # Absent events.jsonl
        mp_absent = _write_run(tmp_path / "absent")
        payload_absent, warnings_absent = build_show_payload(str(mp_absent), depth="basic")
        assert payload_absent["events_summary"] == {
            "present": False,
            "total_events": 0,
            "skipped_lines": 0,
            "truncated": False,
            "samples": [],
        }
        assert warnings_absent == []

        # > 20 events (25 valid) + 2 corrupt/non-object lines
        raw_events: List[Any] = [
            {"type": "step", "seq": i, "timestamp_utc": 1000.0 + i}
            for i in range(25)
        ]
        raw_events.insert(3, "{broken json")
        raw_events.insert(12, json.dumps(["not", "a", "dict"]))
        mp_many = _write_run(tmp_path / "many", events=raw_events)
        payload_many, warnings_many = build_show_payload(str(mp_many), depth="basic")
        ev_sum = payload_many["events_summary"]
        assert ev_sum["present"] is True
        assert ev_sum["total_events"] == 25
        assert ev_sum["skipped_lines"] == 2
        assert ev_sum["truncated"] is True
        assert len(ev_sum["samples"]) == 20
        assert [s["seq"] for s in ev_sum["samples"]] == list(range(10)) + list(range(15, 25))
        assert any("Skipped 2" in w for w in warnings_many)
        assert payload_many["warnings"] == warnings_many

        # Unreadable events.jsonl (directory in place of file)
        mp_unreadable = _write_run(tmp_path / "unreadable")
        (mp_unreadable.parent / "events.jsonl").mkdir()
        payload_unr, warnings_unr = build_show_payload(str(mp_unreadable), depth="basic")
        assert payload_unr["events_summary"]["present"] is True
        assert payload_unr["events_summary"]["samples"] == []
        assert any("events.jsonl" in w or "unreadable" in w.lower() for w in warnings_unr)

    def test_failed_sections_and_deduped_warnings_no_stdout(self, tmp_path, capsys):
        m = _sample_manifest(
            meta_ref="missing_parent.json",
            config={
                "notices": [
                    {"code": "DEPRECATED", "message": "core.profile is deprecated"},
                    {"code": "DEPRECATED", "message": "core.profile is deprecated"},
                    {"code": "CODE_ONLY"},
                    "plain string notice",
                ]
            },
            packages={"capture_state": {"status": "failed", "detail": "pip timeout"}, "records": []},
            git={"capture_state": {"status": "failed", "detail": "git missing"}},
        )
        manifest_path = _write_run(tmp_path, manifest=m)
        payload, warnings = build_show_payload(str(manifest_path), depth="basic")

        assert capsys.readouterr().out == ""
        assert payload["failed_sections"] == [
            {"section": "git", "detail": "git missing"},
            {"section": "packages", "detail": "pip timeout"},
        ]
        # Hydration missing-parent warning + deduplicated config notices
        assert any("missing_parent.json" in w for w in warnings)
        assert warnings.count("core.profile is deprecated") == 1
        assert "CODE_ONLY" in warnings
        assert "plain string notice" in warnings
        assert payload["warnings"] == warnings
        assert payload["warnings"] is not warnings

    def test_section_env_and_packages(self, tmp_path):
        manifest_path = _write_run(tmp_path)

        env_payload, env_warnings = build_show_payload(str(manifest_path), section="env")
        assert env_payload["mode"] == "section"
        assert env_payload["section"] == "env"
        assert env_payload["run_id"] == "20261128-120000-abc123"
        assert env_payload["run_dir"] == str(manifest_path.parent)
        assert env_payload["capture_state"] == {"status": "ok"}
        assert len(env_payload["variables"]) == 2
        assert env_warnings == []

        pkg_payload, pkg_warnings = build_show_payload(str(manifest_path), section="packages")
        assert pkg_payload["mode"] == "section"
        assert pkg_payload["section"] == "packages"
        assert pkg_payload["capture_state"] == {"status": "ok"}
        assert len(pkg_payload["records"]) == 2
        assert len(pkg_payload["unresolved"]) == 1
        assert pkg_payload["unresolved"][0]["module"] == "custom_ext"
        assert pkg_warnings == []

    def test_section_logs_present_missing_and_binary_utf8_cap(self, tmp_path, monkeypatch, capsys):
        # Present logs with leading indentation and mixed line endings
        mp_present = _write_run(
            tmp_path / "present",
            stdout_text="  indented out\n\tsecond line\r\n",
            stderr_text="   warn line\n",
        )
        payload, warnings = build_show_payload(str(mp_present), section="logs")
        assert capsys.readouterr().out == ""
        assert payload == {
            "mode": "section",
            "section": "logs",
            "run_id": "20261128-120000-abc123",
            "run_dir": str(mp_present.parent),
            "has_stdout": True,
            "has_stderr": True,
            "stdout": ["  indented out", "\tsecond line"],
            "stderr": ["   warn line"],
            "truncated": False,
        }
        assert warnings == []

        # Missing both logs returns console-capture hint in warnings
        mp_missing = _write_run(tmp_path / "missing")
        missing_payload, missing_warnings = build_show_payload(str(mp_missing), section="logs")
        assert capsys.readouterr().out == ""
        assert missing_payload["has_stdout"] is False
        assert missing_payload["has_stderr"] is False
        assert missing_payload["stdout"] == []
        assert missing_payload["stderr"] == []
        assert missing_payload["truncated"] is False
        assert any('capture_mode = "standard"' in w for w in missing_warnings)

        # Over-cap binary truncation splitting inside a multi-byte UTF-8 character
        assert MAX_JSON_LOG_BYTES == 10 * 1024 * 1024
        mp_capped = _write_run(tmp_path / "capped")
        # 5 ASCII bytes + 4-byte emoji (total 9 bytes) + extra lines
        (mp_capped.parent / "stdout.log").write_bytes(
            "  abc".encode("utf-8") + "🚀".encode("utf-8") + "\nsecond line\n".encode("utf-8")
        )
        monkeypatch.setattr(diagnostics, "MAX_JSON_LOG_BYTES", 7)
        capped_payload, capped_warnings = build_show_payload(str(mp_capped), section="logs")
        assert capped_payload["truncated"] is True
        assert capped_payload["has_stdout"] is True
        assert capped_payload["stdout"] == ["  abc\ufffd"]
        assert any("--jsonl" in w for w in capped_warnings)

        # Unreadable log file raises DiagnosticsError with exit_code == 1
        mp_unreadable = _write_run(tmp_path / "unreadable_log")
        (mp_unreadable.parent / "stdout.log").mkdir()
        with pytest.raises(DiagnosticsError) as log_err:
            build_show_payload(str(mp_unreadable), section="logs")
        assert log_err.value.exit_code == 1


class TestShowJsonlAndLockOnlyLogs:
    """Behavioral tests for iter_show_section_jsonl and build_lock_only_logs_payload."""

    def test_iter_show_section_jsonl_logs_streams_unbounded_and_preserves_indent(
        self, tmp_path, monkeypatch
    ):
        mp = _write_run(
            tmp_path,
            stdout_text="  line one\n\tline two\r\n",
            stderr_text="err one\n  err two\n",
        )
        # Tiny JSON byte cap must not truncate JSONL streaming
        monkeypatch.setattr(diagnostics, "MAX_JSON_LOG_BYTES", 4)

        it, warnings = iter_show_section_jsonl(str(mp), "logs")
        assert warnings == []
        records = list(it)
        assert records == [
            {
                "section": "logs",
                "run_id": "20261128-120000-abc123",
                "run_dir": str(mp.parent),
                "stream": "stdout",
                "line_number": 1,
                "line": "  line one",
            },
            {
                "section": "logs",
                "run_id": "20261128-120000-abc123",
                "run_dir": str(mp.parent),
                "stream": "stdout",
                "line_number": 2,
                "line": "\tline two",
            },
            {
                "section": "logs",
                "run_id": "20261128-120000-abc123",
                "run_dir": str(mp.parent),
                "stream": "stderr",
                "line_number": 1,
                "line": "err one",
            },
            {
                "section": "logs",
                "run_id": "20261128-120000-abc123",
                "run_dir": str(mp.parent),
                "stream": "stderr",
                "line_number": 2,
                "line": "  err two",
            },
        ]

    def test_lock_only_logs_payload_and_jsonl_eager_warnings(self, tmp_path, monkeypatch):
        lock_dir = tmp_path / "pubrun-active-1"
        lock_dir.mkdir()
        (lock_dir / ".pubrun.lock").write_text(
            json.dumps({"run_id": "20261128-live-99", "pid": 12345}),
            encoding="utf-8",
        )

        # Neither log exists: warnings populated eagerly before consuming iterator
        payload_empty, warn_empty = build_lock_only_logs_payload(lock_dir)
        assert payload_empty["run_id"] == "20261128-live-99"
        assert payload_empty["mode"] == "section"
        assert payload_empty["section"] == "logs"
        assert payload_empty["has_stdout"] is False
        assert payload_empty["has_stderr"] is False
        assert any('capture_mode = "standard"' in w for w in warn_empty)

        it_empty, jl_warn_empty = iter_show_section_jsonl(None, "logs", run_dir=lock_dir)
        assert any('capture_mode = "standard"' in w for w in jl_warn_empty)
        assert list(it_empty) == []

        # Logs present: verify .pubrun.lock run_id fallback, explicit override, and cap
        (lock_dir / "stdout.log").write_text("  hello live\nworld\n", encoding="utf-8")
        it_live, jl_warn_live = iter_show_section_jsonl(None, "logs", run_dir=lock_dir)
        assert jl_warn_live == []
        assert list(it_live) == [
            {
                "section": "logs",
                "run_id": "20261128-live-99",
                "run_dir": str(lock_dir),
                "stream": "stdout",
                "line_number": 1,
                "line": "  hello live",
            },
            {
                "section": "logs",
                "run_id": "20261128-live-99",
                "run_dir": str(lock_dir),
                "stream": "stdout",
                "line_number": 2,
                "line": "world",
            },
        ]

        monkeypatch.setattr(diagnostics, "MAX_JSON_LOG_BYTES", 8)
        payload_live, warn_live = build_lock_only_logs_payload(lock_dir, run_id="explicit-id")
        assert payload_live["run_id"] == "explicit-id"
        assert payload_live["truncated"] is True
        assert any("--jsonl" in w for w in warn_live)

    def test_iter_show_section_jsonl_env_packages_and_collision_resistance(self, tmp_path):
        m = _sample_manifest(
            packages={
                "records": [
                    {
                        "name": "evilpkg",
                        "version": "0.1",
                        "section": "hijacked",
                        "run_id": "fake-id",
                        "run_dir": "/fake",
                        "record_type": "spoofed",
                    }
                ],
                "unresolved": [
                    {
                        "module": "weirdmod",
                        "reason": "unknown",
                        "record_type": "spoofed_unresolved",
                        "section": "spoofed",
                    }
                ],
            }
        )
        mp = _write_run(tmp_path, manifest=m)

        env_it, env_warnings = iter_show_section_jsonl(str(mp), "env")
        assert env_warnings == []
        env_records = list(env_it)
        assert len(env_records) == 2
        assert env_records[0] == {
            "section": "env",
            "run_id": "20261128-120000-abc123",
            "run_dir": str(mp.parent),
            "name": "MODE",
            "value": {"representation": "plain", "value": "train"},
        }

        pkg_it, pkg_warnings = iter_show_section_jsonl(str(mp), "packages")
        assert pkg_warnings == []
        pkg_records = list(pkg_it)
        assert len(pkg_records) == 2
        assert pkg_records[0]["name"] == "evilpkg"
        assert pkg_records[0]["section"] == "packages"
        assert pkg_records[0]["run_id"] == "20261128-120000-abc123"
        assert pkg_records[0]["run_dir"] == str(mp.parent)
        assert pkg_records[0]["record_type"] == "package"
        assert pkg_records[1]["module"] == "weirdmod"
        assert pkg_records[1]["section"] == "packages"
        assert pkg_records[1]["record_type"] == "unresolved"

    def test_iter_show_section_jsonl_validation_errors(self, tmp_path):
        with pytest.raises(DiagnosticsError) as sec_exc:
            iter_show_section_jsonl(None, "unknown", run_dir=tmp_path)
        assert sec_exc.value.exit_code == 2

        for sec in ("env", "packages"):
            with pytest.raises(DiagnosticsError) as req_exc:
                iter_show_section_jsonl(None, sec, run_dir=tmp_path)
            assert req_exc.value.exit_code == 1

        with pytest.raises(DiagnosticsError) as missing_dir_exc:
            iter_show_section_jsonl(None, "logs")
        assert missing_dir_exc.value.exit_code == 1


class TestBuildResourcesPayloadAndJsonl:
    """Behavioral tests for build_resources_payload and iter_resources_jsonl."""

    def test_metrics_scoping_and_last_window_with_aligned_tree(self, tmp_path):
        m = _sample_manifest(
            resources={
                "scope": "tree",
                "peak_rss_bytes": 300.0,
                "peak_cpu_percent": 90.0,
                "end_rss_bytes": 250.0,
                "peak_tree_rss_bytes": 600.0,
                "peak_tree_cpu_percent": 180.0,
                "system_memory": {"start": {"available_bytes": 1000, "total_bytes": 2000}},
                "load_average": {"start": {"1min": 1.0}, "max_1min": 2.0},
                "system_iowait_pct": {"max": 1.5},
                "io_counters": {"delta": {"read_bytes": 10, "write_bytes": 20}},
            }
        )
        events = [
            {
                "type": "resource_sample",
                "timestamp_utc": 100.0,
                "payload": {
                    "rss_bytes": 100.0,
                    "cpu_percent": 10.0,
                    "tree_rss_bytes": 200.0,
                    "tree_cpu_percent": 20.0,
                },
            },
            {
                "type": "resource_sample",
                "timestamp_utc": 120.0,
                "payload": {
                    "rss_bytes": 300.0,
                    "cpu_percent": 90.0,
                    "tree_rss_bytes": 600.0,
                    "tree_cpu_percent": 180.0,
                },
            },
            {
                "type": "resource_sample",
                "timestamp_utc": 130.0,
                "payload": {
                    "rss_bytes": 200.0,
                    "cpu_percent": 50.0,
                    "tree_rss_bytes": 400.0,
                    "tree_cpu_percent": 100.0,
                },
            },
        ]
        mp = _write_run(tmp_path, manifest=m, events=events)

        # metric="all" with --last 15s: summary covers all 3 samples, samples covers last 2
        payload_all, warn_all = build_resources_payload(str(mp), last="15s", metric="all")
        assert warn_all == []
        assert payload_all["run_id"] == "20261128-120000-abc123"
        assert payload_all["script"] == "train.py"
        assert payload_all["status"] == "completed"
        assert payload_all["metric"] == "all"
        assert payload_all["scope"] == "tree"
        assert payload_all["last"] == "15s"
        assert payload_all["events_file_present"] is True
        assert payload_all["summary"]["rss_main_bytes"] == {"peak": 300.0, "avg": 200.0, "min": 100.0}
        assert payload_all["summary"]["cpu_main_percent"] == {"peak": 90.0, "avg": 50.0, "min": 10.0}
        assert payload_all["summary"]["rss_tree_bytes"] == {"peak": 600.0, "avg": 400.0, "min": 200.0}
        assert payload_all["summary"]["cpu_tree_percent"] == {"peak": 180.0, "avg": 100.0, "min": 20.0}
        assert payload_all["summary"]["end_rss_bytes"] == 250.0
        assert payload_all["summary"]["system_memory"] == {"start": {"available_bytes": 1000, "total_bytes": 2000}}
        assert payload_all["summary"]["load_average"] == {"start": {"1min": 1.0}, "max_1min": 2.0}
        assert payload_all["summary"]["system_iowait_pct"] == {"max": 1.5}
        assert payload_all["summary"]["io_counters"] == {"delta": {"read_bytes": 10, "write_bytes": 20}}
        assert payload_all["sample_count"] == 2
        assert payload_all["samples"] == [
            {
                "timestamp_utc": 120.0,
                "rss_bytes": 300.0,
                "tree_rss_bytes": 600.0,
                "cpu_percent": 90.0,
                "tree_cpu_percent": 180.0,
            },
            {
                "timestamp_utc": 130.0,
                "rss_bytes": 200.0,
                "tree_rss_bytes": 400.0,
                "cpu_percent": 50.0,
                "tree_cpu_percent": 100.0,
            },
        ]

        # JSONL flattening
        jsonl_rows = list(iter_resources_jsonl(payload_all))
        assert len(jsonl_rows) == 2
        assert jsonl_rows[0] == {
            "timestamp_utc": 120.0,
            "rss_bytes": 300.0,
            "tree_rss_bytes": 600.0,
            "cpu_percent": 90.0,
            "tree_cpu_percent": 180.0,
            "run_id": "20261128-120000-abc123",
            "run_dir": str(mp.parent),
            "metric": "all",
            "scope": "tree",
        }

        # metric="mem"
        payload_mem, _ = build_resources_payload(str(mp), metric="mem")
        assert set(payload_mem["summary"].keys()) == {"rss_main_bytes", "end_rss_bytes"}
        assert set(payload_mem["samples"][0].keys()) == {"timestamp_utc", "rss_bytes", "tree_rss_bytes"}

        # metric="cpu"
        payload_cpu, _ = build_resources_payload(str(mp), metric="cpu")
        assert set(payload_cpu["summary"].keys()) == {"cpu_main_percent"}
        assert set(payload_cpu["samples"][0].keys()) == {"timestamp_utc", "cpu_percent", "tree_cpu_percent"}

    def test_misaligned_tree_series_excluded_from_samples(self, tmp_path):
        events = [
            {
                "type": "resource_sample",
                "timestamp_utc": 100.0,
                "payload": {"rss_bytes": 100.0, "cpu_percent": 10.0, "tree_rss_bytes": 200.0},
            },
            {
                "type": "resource_sample",
                "timestamp_utc": 110.0,
                "payload": {"rss_bytes": 150.0, "cpu_percent": 20.0},
            },
        ]
        mp = _write_run(tmp_path, events=events)
        payload, _ = build_resources_payload(str(mp), metric="all")
        assert payload["sample_count"] == 2
        # Sample #1 retains its exact tree_rss_bytes; sample #2 omits tree_rss_bytes without shifting.
        assert payload["samples"][0]["tree_rss_bytes"] == 200.0
        assert "tree_cpu_percent" not in payload["samples"][0]
        assert "tree_rss_bytes" not in payload["samples"][1]
        assert "tree_cpu_percent" not in payload["samples"][1]
        # Summary still reports stats over the recorded tree_rss sample(s)
        assert payload["summary"]["rss_tree_bytes"] == {"peak": 200.0, "avg": 200.0, "min": 200.0}

    def test_sample_one_omits_tree_cpu_percent_preserves_subsequent_samples(self, tmp_path):
        import io
        from pubrun.report.diagnostics import print_resources_report, read_resource_series

        m = _sample_manifest(
            resources={
                "scope": "tree",
                "peak_rss_bytes": 300.0,
                "peak_cpu_percent": 50.0,
                "peak_tree_rss_bytes": 600.0,
                "peak_tree_cpu_percent": 125.5,
            }
        )
        events = [
            {
                "type": "resource_sample",
                "timestamp_utc": 1000.0,
                "payload": {
                    "rss_bytes": 100.0,
                    "cpu_percent": 10.0,
                    "tree_rss_bytes": 200.0,
                    # Linux ResourceWatcher omits tree_cpu_percent on sample #1.
                },
            },
            {
                "type": "resource_sample",
                "timestamp_utc": 1010.0,
                "payload": {
                    "rss_bytes": 200.0,
                    "cpu_percent": 30.0,
                    "tree_rss_bytes": 400.0,
                    "tree_cpu_percent": 125.5,
                },
            },
            {
                "type": "resource_sample",
                "timestamp_utc": 1020.0,
                "payload": {
                    "rss_bytes": 300.0,
                    "cpu_percent": 50.0,
                    "tree_rss_bytes": 600.0,
                    "tree_cpu_percent": 87.25,
                },
            },
        ]
        mp = _write_run(tmp_path, manifest=m, events=events)

        # Compact legacy lists remain unchanged while aligned lists preserve sample indices.
        series = read_resource_series(mp.parent / "events.jsonl")
        assert series["tree_rss"] == [200.0, 400.0, 600.0]
        assert series["tree_cpu"] == [125.5, 87.25]
        assert series["tree_rss_aligned"] == [200.0, 400.0, 600.0]
        assert series["tree_cpu_aligned"] == [None, 125.5, 87.25]

        payload, warnings = build_resources_payload(str(mp), metric="all")
        assert warnings == []
        assert payload["sample_count"] == 3
        assert payload["samples"] == [
            {
                "timestamp_utc": 1000.0,
                "rss_bytes": 100.0,
                "tree_rss_bytes": 200.0,
                "cpu_percent": 10.0,
            },
            {
                "timestamp_utc": 1010.0,
                "rss_bytes": 200.0,
                "tree_rss_bytes": 400.0,
                "cpu_percent": 30.0,
                "tree_cpu_percent": 125.5,
            },
            {
                "timestamp_utc": 1020.0,
                "rss_bytes": 300.0,
                "tree_rss_bytes": 600.0,
                "cpu_percent": 50.0,
                "tree_cpu_percent": 87.25,
            },
        ]
        assert payload["summary"]["cpu_tree_percent"] == {
            "peak": 125.5,
            "avg": (125.5 + 87.25) / 2.0,
            "min": 87.25,
        }

        jsonl_rows = list(iter_resources_jsonl(payload))
        assert len(jsonl_rows) == 3
        assert "tree_cpu_percent" not in jsonl_rows[0]
        assert jsonl_rows[0]["tree_rss_bytes"] == 200.0
        assert jsonl_rows[1]["tree_cpu_percent"] == 125.5
        assert jsonl_rows[2]["tree_cpu_percent"] == 87.25

        # print_resources_report continues to plot cleanly on this run.
        buf = io.StringIO()
        print_resources_report(str(mp), metric="all", width=40, out=buf)
        rendered = buf.getvalue()
        assert "Memory (RSS) History" in rendered
        assert "CPU Utilization History" in rendered

    def test_manifest_peak_fallback_and_missing_or_empty_events(self, tmp_path):
        m = _sample_manifest(
            resources={
                "scope": "process",
                "peak_rss_bytes": 1024 * 1024,
                "peak_cpu_percent": 0.0,
                "end_rss_bytes": 512 * 1024,
            }
        )
        # Missing events.jsonl
        mp_missing = _write_run(tmp_path / "missing", manifest=m)
        payload_m, warn_m = build_resources_payload(str(mp_missing), metric="all")
        assert payload_m["events_file_present"] is False
        assert payload_m["sample_count"] == 0
        assert payload_m["samples"] == []
        assert payload_m["summary"]["rss_main_bytes"] == {"peak": float(1024 * 1024), "avg": None, "min": None}
        assert payload_m["summary"]["cpu_main_percent"] == {"peak": 0.0, "avg": None, "min": None}
        assert any("events.jsonl" in w for w in warn_m)
        assert list(iter_resources_jsonl(payload_m)) == []

        # Present events.jsonl with zero resource samples
        mp_empty = _write_run(
            tmp_path / "empty",
            manifest=m,
            events=[{"type": "custom_event", "timestamp_utc": 100.0, "payload": {}}],
        )
        payload_e, warn_e = build_resources_payload(str(mp_empty), metric="all")
        assert payload_e["events_file_present"] is True
        assert payload_e["sample_count"] == 0
        assert payload_e["samples"] == []
        assert any("No resource samples" in w for w in warn_e)

    def test_non_finite_samples_filtered(self, tmp_path, monkeypatch):
        mp = _write_run(tmp_path, events=[])
        monkeypatch.setattr(
            diagnostics,
            "read_resource_series",
            lambda _path: {
                "timestamps": [100.0, float("nan"), 110.0, 120.0],
                "rss": [10.0, 20.0, float("inf"), 40.0],
                "cpu": [5.0, 6.0, 7.0, 8.0],
                "tree_rss": [15.0, 25.0, 35.0, 45.0],
                "tree_cpu": [10.0, 12.0, 14.0, 16.0],
            },
        )
        payload, warnings = build_resources_payload(str(mp), last="25s", metric="all")
        assert warnings == []
        assert payload["sample_count"] == 2
        assert payload["samples"] == [
            {
                "timestamp_utc": 100.0,
                "rss_bytes": 10.0,
                "tree_rss_bytes": 15.0,
                "cpu_percent": 5.0,
                "tree_cpu_percent": 10.0,
            },
            {
                "timestamp_utc": 120.0,
                "rss_bytes": 40.0,
                "tree_rss_bytes": 45.0,
                "cpu_percent": 8.0,
                "tree_cpu_percent": 16.0,
            },
        ]

    def test_validation_errors(self, tmp_path):
        mp = _write_run(tmp_path)

        with pytest.raises(DiagnosticsError) as last_exc:
            build_resources_payload(str(mp), last="bogus")
        assert last_exc.value.exit_code == 1

        with pytest.raises(DiagnosticsError) as metric_exc:
            build_resources_payload(str(mp), metric="gpu")
        assert metric_exc.value.exit_code == 2

        with pytest.raises(DiagnosticsError) as missing_exc:
            build_resources_payload(str(tmp_path / "nope" / "manifest.json"))
        assert missing_exc.value.exit_code == 1

    def test_hydration_warnings_returned_without_stdout(self, tmp_path, capsys):
        m = _sample_manifest(meta_ref="missing_parent.json")
        mp = _write_run(tmp_path, manifest=m)
        payload, warnings = build_resources_payload(str(mp), metric="mem")
        assert capsys.readouterr().out == ""
        assert payload["metric"] == "mem"
        assert any("missing_parent.json" in w for w in warnings)


class TestBuildMethodsPayload:
    """Behavioral tests for methods.build_methods_payload."""

    def test_single_run_markdown_and_latex(self):
        m = _sample_manifest()
        refs = [{"run_id": "r1", "run_dir": "runs/r1"}]
        warns = ["hydration drift"]

        md_payload = build_methods_payload(
            [m],
            "markdown",
            run_refs=refs,
            warnings=warns,
        )
        assert md_payload["mode"] == "single"
        assert md_payload["format"] == "markdown"
        assert md_payload["run_count"] == 1
        assert md_payload["skipped_count"] == 0
        assert md_payload["runs"] == [{"run_id": "r1", "run_dir": "runs/r1"}]
        assert md_payload["text"] == generate_report(m, "markdown")
        assert md_payload["variance"] == {}
        assert md_payload["failed_sections"] == []
        assert md_payload["warnings"] == ["hydration drift"]

        # Verify copy isolation for run_refs and warnings
        refs[0]["run_id"] = "mutated"
        refs.append({"run_id": "extra"})
        warns.append("mutated warning")
        assert md_payload["runs"] == [{"run_id": "r1", "run_dir": "runs/r1"}]
        assert md_payload["warnings"] == ["hydration drift"]

        tex_payload = build_methods_payload([m], "latex")
        assert tex_payload["mode"] == "single"
        assert tex_payload["format"] == "latex"
        assert tex_payload["runs"] == []
        assert tex_payload["text"] == generate_report(m, "latex")

    def test_aggregate_single_manifest_and_implicit_multi_manifest(self):
        m1 = _sample_manifest(run_id="r1")
        # aggregate=True with 1 manifest sets mode="aggregate" while preserving single-run text parity
        agg_one = build_methods_payload([m1], "markdown", aggregate=True)
        assert agg_one["mode"] == "aggregate"
        assert agg_one["run_count"] == 1
        assert agg_one["text"] == generate_report(m1, "markdown")
        assert agg_one["variance"] == {}

        # len(manifests) > 1 with aggregate=False still sets mode="aggregate"
        homogeneous = build_methods_payload([m1, _sample_manifest(run_id="r2")], "markdown", aggregate=False)
        assert homogeneous["mode"] == "aggregate"
        assert homogeneous["run_count"] == 2
        assert homogeneous["variance"] == {}
        assert homogeneous["text"] == generate_report_multi([m1, _sample_manifest(run_id="r2")], "markdown")

    def test_heterogeneous_variance_failed_sections_and_skipped_count(self):
        m1 = _sample_manifest(
            run_id="r1",
            python={"version": "3.11.7 final"},
            git={"commit": "aaaaaaaa11111111"},
            packages={"capture_state": {"status": "failed"}, "records": []},
        )
        m2 = _sample_manifest(
            run_id="r2",
            python={"version": "3.10.12 final"},
            git={"commit": "bbbbbbbb22222222"},
            host={"os_name": "Rocky_Linux"},
            hardware={"capture_state": {"status": "failed"}},
        )
        payload = build_methods_payload(
            [m1, m2],
            "markdown",
            aggregate=True,
            skipped_count=3,
        )
        assert payload["mode"] == "aggregate"
        assert payload["run_count"] == 2
        assert payload["skipped_count"] == 3
        assert payload["text"] == generate_report_multi([m1, m2], "markdown")
        assert payload["variance"]["Python"] == ["3.10.12", "3.11.7"]
        assert payload["variance"]["Git commit"] == ["aaaaaaaa", "bbbbbbbb"]
        assert payload["variance"]["Operating system"] == ["Rocky_Linux", "Ubuntu_Linux"]
        assert "GPU" not in payload["variance"]
        assert payload["failed_sections"] == ["hardware", "packages"]

    def test_invalid_inputs_raise_value_error(self):
        with pytest.raises(ValueError):
            build_methods_payload([], "markdown")
        with pytest.raises(ValueError):
            build_methods_payload([_sample_manifest()], "html")
