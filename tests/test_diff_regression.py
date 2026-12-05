"""Unit, security-hygiene, normalization, and renderer tests for diff regression extensions (IPD 14reb-fem88)."""
import json
import os
import subprocess
from pathlib import Path
from typing import Any, Dict, List

import pytest

from pubrun.analysis.diff import _normalize_manifest, compare_manifests
from pubrun.analysis.regression import (
    build_regression_deltas,
    compute_git_diff,
    diff_contention,
    diff_data_files,
    diff_phase_timings,
    read_phase_timings,
)
from pubrun.analysis.render import _render_inline, _render_table, print_diff
from pubrun.config import resolve_config


def _write_events(run_dir: Path, records: List[Any]) -> Path:
    run_dir.mkdir(parents=True, exist_ok=True)
    path = run_dir / "events.jsonl"
    lines: List[str] = []
    for rec in records:
        if isinstance(rec, str):
            lines.append(rec)
        else:
            lines.append(json.dumps(rec))
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path


def _ignores(depth: str) -> List[str]:
    conf = resolve_config().get("diff", {})
    key = {"basic": "ignore_basic", "standard": "ignore_standard", "deep": "ignore_deep"}[depth]
    return list(conf.get(key, []))


def _git(repo: Path, *args: str) -> str:
    env = dict(os.environ)
    for k in ("GIT_DIR", "GIT_WORK_TREE", "GIT_COMMON_DIR", "GIT_INDEX_FILE"):
        env.pop(k, None)
    env["GIT_AUTHOR_NAME"] = "Test Author"
    env["GIT_AUTHOR_EMAIL"] = "test@example.com"
    env["GIT_COMMITTER_NAME"] = "Test Author"
    env["GIT_COMMITTER_EMAIL"] = "test@example.com"
    env["LC_ALL"] = "C"
    res = subprocess.run(
        ["git", "-C", str(repo), *args],
        check=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        env=env,
        timeout=15,
    )
    return res.stdout.strip()


# ---------------------------------------------------------------------------
# 1. Phase timing analyzer tests
# ---------------------------------------------------------------------------

class TestPhaseTimingDeltas:
    def test_monotonic_elapsed_deltas_and_unchanged(self, tmp_path: Path):
        run_a = tmp_path / "run_a"
        run_b = tmp_path / "run_b"
        _write_events(
            run_a,
            [
                {"timestamp_utc": 100.0, "type": "phase_start", "name": "load"},
                {
                    "timestamp_utc": 102.0,
                    "type": "phase_end",
                    "name": "load",
                    "payload": {"elapsed_seconds": 2.0, "duration_clock": "monotonic"},
                },
                {"timestamp_utc": 102.0, "type": "phase_start", "name": "train"},
                {
                    "timestamp_utc": 112.0,
                    "type": "phase_end",
                    "name": "train",
                    "payload": {"elapsed_seconds": 10.0, "duration_clock": "monotonic"},
                },
            ],
        )
        _write_events(
            run_b,
            [
                {"timestamp_utc": 200.0, "type": "phase_start", "name": "load"},
                {
                    "timestamp_utc": 202.0,
                    "type": "phase_end",
                    "name": "load",
                    "payload": {"elapsed_seconds": 2.0, "duration_clock": "monotonic"},
                },
                {"timestamp_utc": 202.0, "type": "phase_start", "name": "train"},
                {
                    "timestamp_utc": 217.0,
                    "type": "phase_end",
                    "name": "train",
                    "payload": {"elapsed_seconds": 15.0, "duration_clock": "monotonic"},
                },
            ],
        )

        res = diff_phase_timings(run_a, run_b)
        assert res["available"] is True
        assert res["has_changes"] is True
        by_name = {p["name"]: p for p in res["phases"]}

        assert by_name["load"]["status"] == "unchanged"
        assert by_name["load"]["delta_seconds"] == pytest.approx(0.0)
        assert by_name["load"]["pct_change"] == pytest.approx(0.0)

        train = by_name["train"]
        assert train["status"] == "changed"
        assert train["old_seconds"] == pytest.approx(10.0)
        assert train["new_seconds"] == pytest.approx(15.0)
        assert train["delta_seconds"] == pytest.approx(5.0)
        assert train["pct_change"] == pytest.approx(50.0)
        assert train["clock_changed"] is False

    def test_legacy_wall_clock_fallback_and_mixed_clock_detection(self, tmp_path: Path):
        run_a = tmp_path / "run_a"
        run_b = tmp_path / "run_b"
        # Run A: legacy wall-clock events without payload.elapsed_seconds
        _write_events(
            run_a,
            [
                {"timestamp_utc": 1000.0, "type": "phase_start", "name": "etl"},
                {"timestamp_utc": 1004.5, "type": "phase_end", "name": "etl"},
                {"timestamp_utc": 1010.0, "type": "phase_start", "name": "backjump"},
                {"timestamp_utc": 1005.0, "type": "phase_end", "name": "backjump"},
            ],
        )
        # Run B: mixed monotonic + wall-clock completions in "etl"
        _write_events(
            run_b,
            [
                {"timestamp_utc": 2000.0, "type": "phase_start", "name": "etl"},
                {
                    "timestamp_utc": 2002.0,
                    "type": "phase_end",
                    "name": "etl",
                    "payload": {"elapsed_seconds": 2.0},
                },
                {"timestamp_utc": 2003.0, "type": "phase_start", "name": "etl"},
                {"timestamp_utc": 2005.5, "type": "phase_end", "name": "etl"},
                {"timestamp_utc": 2010.0, "type": "phase_start", "name": "backjump"},
                {
                    "timestamp_utc": 2010.0,
                    "type": "phase_end",
                    "name": "backjump",
                    "payload": {"elapsed_seconds": 0.0, "duration_clock": "monotonic"},
                },
            ],
        )

        timings_a = read_phase_timings(run_a / "events.jsonl")
        assert timings_a["etl"]["duration_clock"] == "wall_clock"
        assert timings_a["etl"]["total_seconds"] == pytest.approx(4.5)
        assert timings_a["backjump"]["total_seconds"] == pytest.approx(0.0)

        timings_b = read_phase_timings(run_b / "events.jsonl")
        assert timings_b["etl"]["duration_clock"] == "mixed"
        assert timings_b["etl"]["count"] == 2
        assert timings_b["etl"]["total_seconds"] == pytest.approx(4.5)

        diff = diff_phase_timings(run_a, run_b)
        by_name = {p["name"]: p for p in diff["phases"]}
        assert by_name["etl"]["status"] == "changed"
        assert by_name["etl"]["clock_changed"] is True
        assert by_name["etl"]["note"] and "wall_clock -> mixed" in by_name["etl"]["note"]
        assert by_name["backjump"]["pct_change"] is None  # old_seconds == 0

    def test_added_removed_unclosed_and_error_count_change(self, tmp_path: Path):
        run_a = tmp_path / "run_a"
        run_b = tmp_path / "run_b"
        _write_events(
            run_a,
            [
                {"timestamp_utc": 10.0, "type": "phase_start", "name": "old_only"},
                {
                    "timestamp_utc": 11.0,
                    "type": "phase_end",
                    "name": "old_only",
                    "payload": {"elapsed_seconds": 1.0},
                },
                {"timestamp_utc": 12.0, "type": "phase_start", "name": "step"},
                {
                    "timestamp_utc": 15.0,
                    "type": "phase_end",
                    "name": "step",
                    "payload": {"elapsed_seconds": 3.0},
                },
                {"timestamp_utc": 20.0, "type": "phase_start", "name": "crashed"},
            ],
        )
        _write_events(
            run_b,
            [
                {"timestamp_utc": 12.0, "type": "phase_start", "name": "step"},
                {
                    "timestamp_utc": 15.0,
                    "type": "phase_end",
                    "name": "step",
                    "payload": {"elapsed_seconds": 3.0, "error": "RuntimeError"},
                },
                {"timestamp_utc": 20.0, "type": "phase_start", "name": "crashed"},
                {"timestamp_utc": 30.0, "type": "phase_start", "name": "new_only"},
                {
                    "timestamp_utc": 34.0,
                    "type": "phase_end",
                    "name": "new_only",
                    "payload": {"elapsed_seconds": 4.0},
                },
            ],
        )

        diff = diff_phase_timings(run_a, run_b)
        by_name = {p["name"]: p for p in diff["phases"]}

        assert by_name["old_only"]["status"] == "removed"
        assert by_name["new_only"]["status"] == "added"

        # Same duration (3.0s) but error_count rose 0 -> 1 => must be "changed"
        assert by_name["step"]["status"] == "changed"
        assert by_name["step"]["old_error_count"] == 0
        assert by_name["step"]["new_error_count"] == 1

        # Unclosed crashed phase must NEVER fabricate 0.0
        crashed = by_name["crashed"]
        assert crashed["old_seconds"] is None
        assert crashed["new_seconds"] is None
        assert crashed["delta_seconds"] is None
        assert crashed["pct_change"] is None
        assert crashed["old_unclosed"] == 1
        assert crashed["new_unclosed"] == 1

    def test_symlink_rejected_and_corrupt_oversized_lines_tolerated(self, tmp_path: Path):
        real_events = _write_events(
            tmp_path / "target",
            [
                {"timestamp_utc": 1.0, "type": "phase_start", "name": "secret"},
                {
                    "timestamp_utc": 2.0,
                    "type": "phase_end",
                    "name": "secret",
                    "payload": {"elapsed_seconds": 1.0},
                },
            ],
        )
        sym_dir = tmp_path / "sym_run"
        sym_dir.mkdir()
        sym_path = sym_dir / "events.jsonl"
        os.symlink(real_events, sym_path)
        assert read_phase_timings(sym_path) == {}

        # Missing events.jsonl
        missing_diff = diff_phase_timings(tmp_path / "missing_a", tmp_path / "missing_b")
        assert missing_diff == {"available": False, "has_changes": False, "phases": []}

        # Corrupt JSON, non-dict JSON, bool/NaN values, oversized line (>262,144 bytes), and stack cap
        messy_dir = tmp_path / "messy"
        huge_line = '{"type":"phase_start","name":"huge","pad":"' + ("x" * 270_000) + '"}'
        records: List[Any] = [
            "not valid json {{{",
            "[1, 2, 3]",
            huge_line,
            {"timestamp_utc": True, "type": "phase_start", "name": "bool_ts"},
            {
                "timestamp_utc": 10.0,
                "type": "phase_end",
                "name": "bool_ts",
                "payload": {"elapsed_seconds": True},
            },
            {"timestamp_utc": 10.0, "type": "phase_start", "name": "good"},
            {
                "timestamp_utc": 12.5,
                "type": "phase_end",
                "name": "good",
                "payload": {"elapsed_seconds": 2.5},
            },
        ]
        # Push 300 unclosed starts for stack cap test (must cap at 256)
        for i in range(300):
            records.append({"timestamp_utc": float(i), "type": "phase_start", "name": "leaked"})
        _write_events(messy_dir, records)

        parsed = read_phase_timings(messy_dir / "events.jsonl")
        assert "huge" not in parsed
        assert "bool_ts" not in parsed
        assert parsed["good"]["total_seconds"] == pytest.approx(2.5)
        assert parsed["leaked"]["unclosed_count"] == 256
        assert parsed["leaked"]["total_seconds"] is None

    def test_nested_and_repeated_phases_aggregate_accurately(self, tmp_path: Path):
        run_a = tmp_path / "nested_a"
        _write_events(
            run_a,
            [
                {"timestamp_utc": 10.0, "type": "phase_start", "name": "epoch"},
                {"timestamp_utc": 10.5, "type": "phase_start", "name": "batch"},
                {"timestamp_utc": 11.5, "type": "phase_end", "name": "batch"},
                {"timestamp_utc": 12.0, "type": "phase_start", "name": "batch"},
                {"timestamp_utc": 14.0, "type": "phase_end", "name": "batch"},
                {"timestamp_utc": 15.0, "type": "phase_end", "name": "epoch"},
            ],
        )
        timings = read_phase_timings(run_a / "events.jsonl")
        assert timings["batch"]["count"] == 2
        assert timings["batch"]["total_seconds"] == pytest.approx(3.0)
        assert timings["epoch"]["count"] == 1
        assert timings["epoch"]["total_seconds"] == pytest.approx(5.0)

    def test_nul_byte_paths_return_none_and_empty_timings(self, monkeypatch):
        import stat as stat_mod
        from types import SimpleNamespace
        from pubrun.analysis.regression import _open_regular_file_binary

        nul_path = Path("bad\x00events.jsonl")
        assert _open_regular_file_binary(nul_path) is None
        assert read_phase_timings("bad\x00events.jsonl") == {}
        assert diff_phase_timings("bad\x00dir_a", "bad\x00dir_b") == {
            "available": False,
            "has_changes": False,
            "phases": [],
        }

        # Also verify the os.open ValueError guard when os.lstat passes.
        monkeypatch.setattr(
            os,
            "lstat",
            lambda _p: SimpleNamespace(st_mode=stat_mod.S_IFREG | 0o644),
        )
        assert _open_regular_file_binary(nul_path) is None

    def test_empty_and_whitespace_run_dir_ignore_cwd_events_jsonl(self, tmp_path: Path, monkeypatch):
        _write_events(
            tmp_path,
            [
                {"timestamp_utc": 1.0, "type": "phase_start", "name": "cwd_leak"},
                {
                    "timestamp_utc": 3.0,
                    "type": "phase_end",
                    "name": "cwd_leak",
                    "payload": {"elapsed_seconds": 2.0},
                },
            ],
        )
        monkeypatch.chdir(tmp_path)

        assert read_phase_timings("") == {}
        assert read_phase_timings("   \t\n  ") == {}
        for blank_a, blank_b in (("", ""), ("   ", "\t\n"), ("", None), (None, "  ")):
            res = diff_phase_timings(blank_a, blank_b)
            assert res == {"available": False, "has_changes": False, "phases": []}


# ---------------------------------------------------------------------------
# 2. Semantic data_files analyzer & diff.py normalization tests
# ---------------------------------------------------------------------------

class TestDataFilesDeltasAndNormalization:
    def test_reordered_inputs_produce_zero_false_diffs(self):
        f1 = {
            "path": "/data/a.csv",
            "size_bytes": 100,
            "hash_status": "completed",
            "digest": {"algorithm": "sha256", "value": "1111111111111111"},
        }
        f2 = {
            "path": "/data/b.csv",
            "size_bytes": 200,
            "hash_status": "completed",
            "digest": {"algorithm": "sha256", "value": "2222222222222222"},
        }
        m_a = {"data_files": {"inputs": [f1, f2], "outputs": [], "mixed": []}}
        m_b = {"data_files": {"inputs": [f2, f1], "outputs": [], "mixed": []}}

        res = diff_data_files(m_a, m_b)
        assert res["available"] is True
        assert res["has_changes"] is False
        assert res["content_changed"] == []
        assert res["evidence_changed"] == []
        assert res["metadata_only_changed"] == []

    def test_content_vs_evidence_vs_metadata_classification(self):
        m_a = {
            "data_files": {
                "inputs": [
                    # Same algorithm, differing digest -> content_changed
                    {
                        "path": "/data/changed.csv",
                        "size_bytes": 100,
                        "hash_status": "completed",
                        "digest": {"algorithm": "sha256", "value": "aaaa111111111111"},
                    },
                    # Coverage drop verified -> over_budget with same size -> evidence_changed ONLY
                    {
                        "path": "/data/budget.bin",
                        "size_bytes": 50_000_000,
                        "hash_status": "completed",
                        "digest": {"algorithm": "sha256", "value": "bbbb222222222222"},
                    },
                    # Algorithm switch sha256 -> sha512 with same size -> evidence_changed ONLY
                    {
                        "path": "/data/algswitch.parquet",
                        "size_bytes": 4096,
                        "hash_status": "completed",
                        "digest": {"algorithm": "sha256", "value": "cccc333333333333"},
                    },
                    # Metadata-only change (mtime_ns + inode)
                    {
                        "path": "/data/meta.txt",
                        "size_bytes": 64,
                        "mtime_ns": 1000,
                        "inode": 42,
                        "hash_status": "completed",
                        "sha256": "dddd444444444444",
                    },
                    # Removed input
                    {
                        "path": "/data/removed.csv",
                        "size_bytes": 10,
                        "hash_status": "completed",
                        "sha256": "eeee555555555555",
                    },
                ],
                "outputs": [],
                "mixed": [
                    {
                        "path": "/data/state.db",
                        "role": "input_output",
                        "size_bytes": 512,
                        "hash_status": "disabled",
                    }
                ],
                "records_truncated": 0,
            }
        }
        m_b = {
            "data_files": {
                "inputs": [
                    {
                        "path": "/data/changed.csv",
                        "size_bytes": 100,
                        "hash_status": "completed",
                        "digest": {"algorithm": "sha256", "value": "ffff999999999999"},
                    },
                    {
                        "path": "/data/budget.bin",
                        "size_bytes": 50_000_000,
                        "hash_status": "over_budget",
                        "digest": None,
                    },
                    {
                        "path": "/data/algswitch.parquet",
                        "size_bytes": 4096,
                        "hash_status": "completed",
                        "digest": {"algorithm": "sha512", "value": "9999888877776666"},
                    },
                    {
                        "path": "/data/meta.txt",
                        "size_bytes": 64,
                        "mtime_ns": 2000,
                        "inode": 99,
                        "hash_status": "completed",
                        "sha256": "dddd444444444444",
                    },
                ],
                "outputs": [
                    {
                        "path": "/out/model.pt",
                        "size_bytes": 1024,
                        "hash_status": "completed",
                        "sha256": "abcd1234abcd1234",
                        "label": "final_weights",
                    }
                ],
                "mixed": [
                    {
                        "path": "/data/state.db",
                        "role": "input_output",
                        "size_bytes": 1024,
                        "hash_status": "disabled",
                    }
                ],
                "records_truncated": 5,
            }
        }

        res = diff_data_files(m_a, m_b)
        assert res["has_changes"] is True
        assert res["records_truncated"] == {"old": 0, "new": 5}

        added_paths = [(x["role"], x["path"]) for x in res["added"]]
        assert added_paths == [("output", "/out/model.pt")]
        assert res["added"][0]["label"] == "final_weights"

        removed_paths = [(x["role"], x["path"]) for x in res["removed"]]
        assert removed_paths == [("input", "/data/removed.csv")]

        content_paths = [(x["role"], x["path"]) for x in res["content_changed"]]
        # changed.csv (same alg digest diff) + state.db (normalized to "mixed", size diff with no digest)
        assert content_paths == [("input", "/data/changed.csv"), ("mixed", "/data/state.db")]

        evidence_paths = [(x["role"], x["path"]) for x in res["evidence_changed"]]
        assert evidence_paths == [("input", "/data/algswitch.parquet"), ("input", "/data/budget.bin")]
        # Verify coverage drop & algorithm switch were NOT misclassified as content_changed
        assert ("input", "/data/budget.bin") not in content_paths
        assert ("input", "/data/algswitch.parquet") not in content_paths

        meta_paths = [(x["role"], x["path"], x["changed_fields"]) for x in res["metadata_only_changed"]]
        assert meta_paths == [("input", "/data/meta.txt", ["mtime_ns", "inode"])]

    def test_verified_to_failed_and_identified_only_and_caller_digest(self):
        m_a = {
            "data_files": {
                "inputs": [
                    {
                        "path": "/data/fail_drop.csv",
                        "size_bytes": 500,
                        "hash_status": "completed",
                        "digest": {"algorithm": "sha256", "value": "1111222233334444"},
                    },
                    {
                        "path": "/data/id_only.csv",
                        "size_bytes": 600,
                        "hash_status": "completed",
                        "digest": {"algorithm": "sha256", "value": "5555666677778888"},
                    },
                    # Duplicate path: last-wins should pick the second record
                    {
                        "path": "/data/dup.csv",
                        "size_bytes": 100,
                        "hash_status": "asserted",
                        "caller_digest": {"algorithm": "sha256", "value": "0000000000000000"},
                    },
                    {
                        "path": "/data/dup.csv",
                        "size_bytes": 100,
                        "hash_status": "asserted",
                        "caller_digest": {"algorithm": "sha256", "value": "aaaa1111aaaa1111"},
                    },
                ],
                "outputs": [],
                "mixed": [],
            }
        }
        m_b = {
            "data_files": {
                "inputs": [
                    {
                        "path": "/data/fail_drop.csv",
                        "size_bytes": 500,
                        "hash_status": "failed",
                        "digest": None,
                    },
                    {
                        "path": "/data/id_only.csv",
                        "size_bytes": 600,
                        "hash_status": "disabled",
                        "digest": None,
                    },
                    {
                        "path": "/data/dup.csv",
                        "size_bytes": 100,
                        "hash_status": "asserted",
                        "caller_digest": {"algorithm": "sha256", "value": "bbbb2222bbbb2222"},
                    },
                ],
                "outputs": [],
                "mixed": [],
            }
        }

        res = diff_data_files(m_a, m_b)
        content_paths = [x["path"] for x in res["content_changed"]]
        evidence_paths = [x["path"] for x in res["evidence_changed"]]
        assert content_paths == ["/data/dup.csv"]
        assert sorted(evidence_paths) == ["/data/fail_drop.csv", "/data/id_only.csv"]
        assert "/data/fail_drop.csv" not in content_paths
        assert "/data/id_only.csv" not in content_paths

    def test_records_truncated_alone_marks_has_changes_and_guards_bool(self):
        m_a = {"data_files": {"inputs": [], "outputs": [], "mixed": [], "records_truncated": True}}
        m_b = {"data_files": {"inputs": [], "outputs": [], "mixed": [], "records_truncated": 3}}
        res = diff_data_files(m_a, m_b)
        assert res["records_truncated"] == {"old": 0, "new": 3}
        assert res["available"] is True
        assert res["has_changes"] is True

    def test_normalize_manifest_data_files_summary_and_empty_silence(self):
        legacy = {"python": {"version": "3.11"}}
        empty_df = {
            "python": {"version": "3.11"},
            "data_files": {
                "inputs": [],
                "outputs": [],
                "mixed": [],
                "hashing_summary": {"total_bytes_hashed": 0, "files_hashed": 0},
            },
        }
        for depth in ("basic", "standard"):
            flat_empty = _normalize_manifest(empty_df, _ignores(depth), depth=depth)
            assert not any(k.startswith("data_files") for k in flat_empty)
            rep = compare_manifests(legacy, empty_df, _ignores(depth), depth=depth)
            assert rep["added"] == {} and rep["removed"] == {} and rep["modified"] == {}

        # Non-empty reordered data_files below --deep: compact counts only, zero index leaves
        f1 = {"path": "/a.csv", "size_bytes": 10, "sha256": "aaa"}
        f2 = {"path": "/b.csv", "size_bytes": 20, "sha256": "bbb"}
        m_a = {
            "data_files": {
                "inputs": [f1, f2],
                "outputs": [{"path": "/o.bin"}],
                "mixed": [],
                "hashing_summary": {"total_hash_seconds": 0.12},
            }
        }
        m_b = {
            "data_files": {
                "inputs": [f2, f1],
                "outputs": [{"path": "/o.bin"}],
                "mixed": [],
                "hashing_summary": {"total_hash_seconds": 0.99},
            }
        }
        for depth in ("basic", "standard"):
            flat_a = _normalize_manifest(m_a, _ignores(depth), depth=depth)
            assert flat_a["data_files.count"] == 3
            assert flat_a["data_files.inputs.count"] == 2
            assert flat_a["data_files.outputs.count"] == 1
            assert "data_files.mixed.count" not in flat_a
            assert not any(k.startswith("data_files.inputs.0") for k in flat_a)
            assert not any("hashing_summary" in k for k in flat_a)
            rep = compare_manifests(m_a, m_b, _ignores(depth), depth=depth)
            assert rep["modified"] == {} and rep["added"] == {} and rep["removed"] == {}

        # At --deep, full element-by-element flattening is preserved
        flat_deep = _normalize_manifest(m_a, _ignores("deep"), depth="deep")
        assert "data_files.inputs.0.path" in flat_deep
        assert "data_files.count" not in flat_deep

    def test_hex_digest_case_insensitive_while_non_hex_preserves_case(self):
        # Uppercase vs lowercase identical hex digests across all four extraction branches
        # must NOT emit content_changed.
        m_a = {
            "data_files": {
                "inputs": [
                    {
                        "path": "/data/by_digest.bin",
                        "size_bytes": 100,
                        "hash_status": "completed",
                        "digest": {"algorithm": "sha256", "value": "ABCDEF0123456789ABCDEF0123456789"},
                    },
                    {
                        "path": "/data/by_sha256.bin",
                        "size_bytes": 100,
                        "hash_status": "completed",
                        "sha256": "DEADBEEF01234567",
                    },
                    {
                        "path": "/data/by_md5.bin",
                        "size_bytes": 100,
                        "hash_status": "completed",
                        "md5": "CAFEBABE99887766",
                    },
                    {
                        "path": "/data/by_caller.bin",
                        "size_bytes": 100,
                        "hash_status": "asserted",
                        "caller_digest": {"algorithm": "sha256", "value": "FACEFEED11223344"},
                    },
                    # Case-sensitive non-hex encodings (base64 and SRI) must still detect case changes.
                    {
                        "path": "/data/base64.bin",
                        "size_bytes": 100,
                        "hash_status": "asserted",
                        "digest": {"algorithm": "sha256-b64", "value": "AbCdEf+/01234567=="},
                    },
                    {
                        "path": "/data/sri.bin",
                        "size_bytes": 100,
                        "hash_status": "asserted",
                        "caller_digest": {"algorithm": "sri", "value": "sha256-AbCdEfGhIjKlMnOp=="},
                    },
                ],
                "outputs": [],
                "mixed": [],
            }
        }
        m_b = {
            "data_files": {
                "inputs": [
                    {
                        "path": "/data/by_digest.bin",
                        "size_bytes": 100,
                        "hash_status": "completed",
                        "digest": {"algorithm": "SHA256", "value": "abcdef0123456789abcdef0123456789"},
                    },
                    {
                        "path": "/data/by_sha256.bin",
                        "size_bytes": 100,
                        "hash_status": "completed",
                        "sha256": "deadbeef01234567",
                    },
                    {
                        "path": "/data/by_md5.bin",
                        "size_bytes": 100,
                        "hash_status": "completed",
                        "md5": "cafebabe99887766",
                    },
                    {
                        "path": "/data/by_caller.bin",
                        "size_bytes": 100,
                        "hash_status": "asserted",
                        "caller_digest": {"algorithm": "sha256", "value": "facefeed11223344"},
                    },
                    {
                        "path": "/data/base64.bin",
                        "size_bytes": 100,
                        "hash_status": "asserted",
                        "digest": {"algorithm": "sha256-b64", "value": "abcdef+/01234567=="},
                    },
                    {
                        "path": "/data/sri.bin",
                        "size_bytes": 100,
                        "hash_status": "asserted",
                        "caller_digest": {"algorithm": "sri", "value": "sha256-abcdefghijklmnop=="},
                    },
                ],
                "outputs": [],
                "mixed": [],
            }
        }

        res = diff_data_files(m_a, m_b)
        changed_paths = [x["path"] for x in res["content_changed"]]
        assert changed_paths == ["/data/base64.bin", "/data/sri.bin"]


# ---------------------------------------------------------------------------
# 3. Contention & resource-pressure analyzer tests
# ---------------------------------------------------------------------------

class TestContentionDeltas:
    def test_contention_metrics_iowait_caveat_and_nfs_shift(self):
        m_a = {
            "timing": {
                "elapsed_seconds": 100.0,
                "workload_seconds": 100.0,
                "duration_clock": "monotonic",
                "elapsed_basis": "workload",
            },
            "hardware": {"cpu": {"logical_cores": 8}, "memory_total_bytes": 16 * 1024**3},
            "resources": {
                "peak_rss_bytes": 1 * 1024**3,
                "peak_tree_rss_bytes": 2 * 1024**3,
                "peak_cpu_percent": 95.0,
                "peak_tree_cpu_percent": 180.0,
                "load_average": {"start": {"1min": 1.0}, "max_1min": 2.0},
                "system_memory": {
                    "start": {"total_bytes": 16 * 1024**3, "available_bytes": 12 * 1024**3},
                    "min_available": {"total_bytes": 16 * 1024**3, "available_bytes": 10 * 1024**3},
                },
                "system_iowait_pct": {"last": 1.5, "max": 2.0},
                "io_counters": {"delta": {"read_bytes": 10_000_000, "write_bytes": 5_000_000}},
            },
            "filesystem": {
                "run_dir": {"fstype": "ext4", "is_network": False},
                "tmpdir": {"fstype": "tmpfs", "is_network": False},
                "scratch": {"fstype": "xfs", "is_network": False},
                "capture_state": {"status": "complete"},
            },
        }
        m_b = {
            "timing": {
                "elapsed_seconds": 180.0,
                "workload_seconds": 180.0,
                "duration_clock": "monotonic",
                "elapsed_basis": "workload",
            },
            "hardware": {"cpu": {"logical_cores": 8}, "memory_total_bytes": 16 * 1024**3},
            "resources": {
                "peak_rss_bytes": 2 * 1024**3,
                "peak_tree_rss_bytes": 3 * 1024**3,
                "peak_cpu_percent": 90.0,
                "peak_tree_cpu_percent": 150.0,
                "load_average": {"start": {"1min": 4.0}, "max_1min": 12.0},
                "system_memory": {
                    "start": {"total_bytes": 16 * 1024**3, "available_bytes": 8 * 1024**3},
                    "min_available": {"total_bytes": 16 * 1024**3, "available_bytes": 2 * 1024**3},
                },
                "system_iowait_pct": {"last": 14.0, "max": 25.0},
                "io_counters": {"delta": {"read_bytes": 50_000_000, "write_bytes": 8_000_000}},
            },
            "filesystem": {
                "run_dir": {"fstype": "nfs4", "is_network": True},
                "tmpdir": {"fstype": "tmpfs", "is_network": False},
                "scratch": {"fstype": "lustre", "is_network": True},
                "capture_state": {"status": "complete"},
            },
        }

        res = diff_contention(m_a, m_b)
        assert res["available"] is True
        assert res["has_changes"] is True

        by_metric = {m["metric"]: m for m in res["metrics"]}
        assert by_metric["load_per_core"]["old"] == pytest.approx(0.25)
        assert by_metric["load_per_core"]["new"] == pytest.approx(1.5)
        assert by_metric["system_memory_min_available_fraction"]["old"] == pytest.approx(0.625)
        assert by_metric["system_memory_min_available_fraction"]["new"] == pytest.approx(0.125)
        assert by_metric["io_read_bytes"]["delta"] == pytest.approx(40_000_000)

        # Node-wide iowait caveat MUST be present on both max and last
        for k in ("system_iowait_pct_max", "system_iowait_pct_last"):
            assert by_metric[k]["indicative_only"] is True
            assert "node-wide" in (by_metric[k]["note"] or "").lower()
            assert "indicative only" in (by_metric[k]["note"] or "").lower()

        shifts_by_loc = {s["location"]: s for s in res["filesystem_shifts"]}
        assert "run_dir" in shifts_by_loc
        assert shifts_by_loc["run_dir"]["old_fstype"] == "ext4"
        assert shifts_by_loc["run_dir"]["new_fstype"] == "nfs4"
        assert shifts_by_loc["run_dir"]["local_to_network"] is True
        assert "scratch" in shifts_by_loc
        assert "tmpdir" not in shifts_by_loc
        assert "capture_state" not in shifts_by_loc

        assert any("nfs4" in h for h in res["highlights"])
        assert any("node-wide, indicative only" in h for h in res["highlights"])

    def test_identical_sparse_and_invalid_core_guards(self):
        # Identical manifest -> has_changes is False
        m = {
            "timing": {"elapsed_seconds": 12.0},
            "hardware": {"cpu": {"logical_cores": 0}},
            "resources": {
                "load_average": {"max_1min": 4.0},
                "system_iowait_pct": {"max": 3.0},
            },
            "filesystem": {"run_dir": {"fstype": "ext4", "is_network": False}},
        }
        same = diff_contention(m, m)
        assert same["available"] is True
        assert same["has_changes"] is False
        assert same["highlights"] == []
        # logical_cores=0 must NOT produce load_per_core
        assert not any(x["metric"] == "load_per_core" for x in same["metrics"])

        # bool logical_cores must also be guarded
        m_bool = {
            "hardware": {"cpu": {"logical_cores": True}},
            "resources": {"load_average": {"max_1min": 2.0}},
        }
        res_bool = diff_contention(m_bool, m_bool)
        assert not any(x["metric"] == "load_per_core" for x in res_bool["metrics"])

        # Sparse manifests -> no fabricated zeros
        sparse = diff_contention({}, {})
        assert sparse == {
            "available": False,
            "has_changes": False,
            "metrics": [],
            "filesystem_shifts": [],
            "highlights": [],
        }

        # Timing semantics drift note on legacy vs monotonic
        legacy = {"timing": {"elapsed_seconds": 10.0}}
        modern = {
            "timing": {
                "elapsed_seconds": 12.0,
                "workload_seconds": 12.0,
                "duration_clock": "monotonic",
                "elapsed_basis": "workload",
            }
        }
        drift = diff_contention(legacy, modern)
        w_metric = next(x for x in drift["metrics"] if x["metric"] == "workload_seconds")
        assert w_metric["note"] and "timing definition changed" in w_metric["note"]


# ---------------------------------------------------------------------------
# 4. Opt-in read-only --git-diff analyzer tests
# ---------------------------------------------------------------------------

class TestComputeGitDiff:
    def _init_repo_with_two_commits(self, tmp_path: Path):
        repo = tmp_path / "repo"
        repo.mkdir()
        _git(repo, "init")
        (repo / "train.py").write_text("lr = 0.01\nepochs = 10\n", encoding="utf-8")
        (repo / "weights.bin").write_bytes(b"\x00\x01\x02\x03")
        _git(repo, "add", "train.py", "weights.bin")
        _git(repo, "commit", "-m", "initial")
        sha_a = _git(repo, "rev-parse", "HEAD")

        (repo / "train.py").write_text("lr = 0.001\nepochs = 20\nseed = 42\n", encoding="utf-8")
        (repo / "weights.bin").write_bytes(b"\x00\xff\xfe\xfd\xfc")
        _git(repo, "add", "train.py", "weights.bin")
        _git(repo, "commit", "-m", "update lr and weights")
        sha_b = _git(repo, "rev-parse", "HEAD")
        return repo, sha_a, sha_b

    def test_real_repo_diff_with_binary_numstat_and_env_isolation(self, tmp_path: Path, monkeypatch):
        repo, sha_a, sha_b = self._init_repo_with_two_commits(tmp_path)
        # Pollute GIT_DIR / GIT_WORK_TREE to confirm compute_git_diff strips them cleanly
        monkeypatch.setenv("GIT_DIR", str(tmp_path / "bogus.git"))
        monkeypatch.setenv("GIT_WORK_TREE", str(tmp_path / "bogus_wt"))

        m_a = {"git": {"commit": sha_a, "repo_root": str(repo), "dirty": False}}
        m_b = {"git": {"commit": sha_b, "repo_root": str(repo), "dirty": True}}

        res = compute_git_diff(m_a, m_b)
        assert res["status"] == "ok"
        assert res["commit_a"] == sha_a
        assert res["commit_b"] == sha_b
        assert res["files_changed"] == 2
        assert res["insertions"] == 3
        assert res["deletions"] == 2
        assert res["dirty_a"] is False
        assert res["dirty_b"] is True
        assert res["dirty_warning"] is not None
        assert "Run B" in res["dirty_warning"]
        assert res["patch_truncated"] is False
        assert "-lr = 0.01" in res["patch"]
        assert "+lr = 0.001" in res["patch"]

        by_path = {f["path"]: f for f in res["files"]}
        assert by_path["train.py"] == {"path": "train.py", "insertions": 3, "deletions": 2, "binary": False}
        assert by_path["weights.bin"] == {"path": "weights.bin", "insertions": 0, "deletions": 0, "binary": True}

    def test_streamed_patch_truncation_by_lines_and_bytes(self, tmp_path: Path):
        repo, sha_a, sha_b = self._init_repo_with_two_commits(tmp_path)
        m_a = {"git": {"commit": sha_a, "repo_root": str(repo)}}
        m_b = {"git": {"commit": sha_b, "repo_root": str(repo)}}

        by_lines = compute_git_diff(m_a, m_b, max_patch_lines=3)
        assert by_lines["status"] == "ok"
        assert by_lines["patch_truncated"] is True
        assert len(by_lines["patch"].splitlines()) <= 3

        by_bytes = compute_git_diff(m_a, m_b, max_patch_bytes=40)
        assert by_bytes["status"] == "ok"
        assert by_bytes["patch_truncated"] is True
        assert len(by_bytes["patch"].encode("utf-8")) <= 40

    def test_redacted_repo_root_falls_back_to_manifest_a_or_cwd(self, tmp_path: Path):
        repo, sha_a, sha_b = self._init_repo_with_two_commits(tmp_path)

        # Fallback from manifest_b redacted -> manifest_a
        res_a = compute_git_diff(
            {"git": {"commit": sha_a, "repo_root": str(repo)}},
            {"git": {"commit": sha_b, "repo_root": "<redacted>"}},
        )
        assert res_a["status"] == "ok"
        assert res_a["files_changed"] == 2

        # Fallback from both redacted -> cwd
        res_cwd = compute_git_diff(
            {"git": {"commit": sha_a, "repo_root": "[REDACTED]"}},
            {"git": {"commit": sha_b, "repo_root": "<redacted>"}},
            cwd=repo,
        )
        assert res_cwd["status"] == "ok"
        assert res_cwd["files_changed"] == 2

    def test_same_commit_and_unavailable_and_flag_injection_rejected(self, tmp_path: Path):
        sha = "a1b2c3d4e5f60718293a"
        same = compute_git_diff(
            {"git": {"commit": sha, "dirty": True}},
            {"git": {"commit": sha, "dirty": False}},
        )
        assert same["status"] == "same_commit"
        assert same["dirty_warning"] is not None
        assert "Run A" in same["dirty_warning"]

        # Missing commits
        missing = compute_git_diff({"git": {}}, {"git": {"commit": sha}})
        assert missing["status"] == "unavailable"
        assert "Missing" in (missing["reason"] or "")

        # Missing repo dir
        missing_repo = compute_git_diff(
            {"git": {"commit": "1111111", "repo_root": str(tmp_path / "does_not_exist")}},
            {"git": {"commit": "2222222", "repo_root": str(tmp_path / "also_missing")}},
        )
        assert missing_repo["status"] == "unavailable"

        # Flag injection commit strings MUST be rejected without creating files
        pwn_path = tmp_path / "pwned"
        for bad_commit in (f"--output={pwn_path}", "--ext-diff", "-n", "abc123", "not_a_sha!"):
            res = compute_git_diff(
                {"git": {"commit": bad_commit, "repo_root": str(tmp_path)}},
                {"git": {"commit": sha, "repo_root": str(tmp_path)}},
            )
            assert res["status"] == "unavailable"
            assert "Invalid" in (res["reason"] or "")
        assert not pwn_path.exists()

    def test_unknown_commit_in_real_repo_and_both_dirty_warning(self, tmp_path: Path):
        repo, sha_a, _sha_b = self._init_repo_with_two_commits(tmp_path)
        res = compute_git_diff(
            {"git": {"commit": sha_a, "repo_root": str(repo), "dirty": True}},
            {"git": {"commit": "deadbeefdeadbeefdeadbeefdeadbeefdeadbeef", "repo_root": str(repo), "dirty": True}},
        )
        assert res["status"] == "unavailable"
        assert res["dirty_warning"] is not None
        assert "Both runs" in res["dirty_warning"]


# ---------------------------------------------------------------------------
# 5. Renderer & unified RFC 8259 JSON safety tests
# ---------------------------------------------------------------------------

class TestRegressionRenderingAndJsonSafety:
    def _sample_extensions(self) -> Dict[str, Any]:
        return {
            "phase_timing": {
                "available": True,
                "has_changes": True,
                "phases": [
                    {
                        "name": "train\x1b[31m_evil\x1b[0m",
                        "status": "changed",
                        "old_seconds": 10.0,
                        "new_seconds": 15.0,
                        "delta_seconds": 5.0,
                        "pct_change": 50.0,
                        "old_count": 1,
                        "new_count": 1,
                        "old_error_count": 0,
                        "new_error_count": 1,
                        "old_unclosed": 0,
                        "new_unclosed": 0,
                        "clock_changed": True,
                        "note": "clock changed (wall_clock -> monotonic)",
                    }
                ],
            },
            "data_files": {
                "available": True,
                "has_changes": True,
                "added": [
                    {
                        "role": "output",
                        "path": "/out/new\x1b[32m.bin",
                        "badge": "verified",
                        "size_bytes": 2048,
                        "digest_prefix": "sha256:abcdef123456",
                        "label": "ckpt",
                    }
                ],
                "removed": [],
                "content_changed": [
                    {
                        "role": "input",
                        "path": "/data/train.csv",
                        "old_badge": "verified",
                        "new_badge": "verified",
                        "old_size_bytes": 100,
                        "new_size_bytes": 120,
                        "old_digest_prefix": "sha256:111111111111",
                        "new_digest_prefix": "sha256:222222222222",
                        "old_algorithm": "sha256",
                        "new_algorithm": "sha256",
                        "label": None,
                    }
                ],
                "evidence_changed": [
                    {
                        "role": "input",
                        "path": "/data/big.bin",
                        "old_badge": "verified",
                        "new_badge": "over_budget",
                        "old_hash_status": "completed",
                        "new_hash_status": "over_budget",
                        "old_algorithm": "sha256",
                        "new_algorithm": None,
                        "old_digest_prefix": "sha256:333333333333",
                        "new_digest_prefix": None,
                        "label": None,
                    }
                ],
                "metadata_only_changed": [
                    {
                        "role": "input",
                        "path": "/data/meta.csv",
                        "badge": "verified",
                        "changed_fields": ["mtime_ns"],
                        "label": None,
                    }
                ],
                "records_truncated": {"old": 0, "new": 2},
            },
            "contention": {
                "available": True,
                "has_changes": True,
                "metrics": [
                    {
                        "metric": "system_iowait_pct_max",
                        "label": "System I/O wait max",
                        "unit": "%",
                        "old": 2.0,
                        "new": 24.5,
                        "delta": 22.5,
                        "pct_change": 1125.0,
                        "indicative_only": True,
                        "note": "node-wide counter, indicative only",
                    }
                ],
                "filesystem_shifts": [
                    {
                        "location": "run_dir",
                        "old_fstype": "ext4",
                        "new_fstype": "nfs4",
                        "old_is_network": False,
                        "new_is_network": True,
                        "local_to_network": True,
                        "network_to_local": False,
                    }
                ],
                "highlights": [
                    "Filesystem run_dir shifted from local (ext4) to network (nfs4)"
                ],
            },
            "git_diff": {
                "status": "ok",
                "reason": None,
                "commit_a": "1111222233334444",
                "commit_b": "5555666677778888",
                "repo_root": "/repo",
                "dirty_a": False,
                "dirty_b": True,
                "dirty_warning": "Run B had uncommitted local changes (dirty=True); git diff reflects committed history only.",
                "files_changed": 1,
                "insertions": 1,
                "deletions": 1,
                "files": [{"path": "train.py", "insertions": 1, "deletions": 1, "binary": False}],
                "patch": "@@ -1 +1 @@\n-old = 1\n+new = \x1b[31m2\x1b[0m\n",
                "patch_truncated": True,
            },
        }

    def test_inline_and_table_render_all_sections_even_when_base_diff_empty(self, capsys):
        report = {
            "added": {},
            "removed": {},
            "modified": {},
            "same": {},
            "extensions": self._sample_extensions(),
        }

        for table_mode in (False, True):
            print_diff(report, no_color=True, table=table_mode)
            out = capsys.readouterr().out
            assert "(no differences)" not in out
            assert "--- Phase Timing Deltas ---" in out
            assert "--- Data Files Deltas ---" in out
            assert "--- Contention & Resource Deltas ---" in out
            assert "--- Git Code Diff ---" in out
            assert "train_evil" in out
            assert "/out/new.bin" in out
            assert "(node-wide, indicative only)" in out
            assert "ext4 (local) -> nfs4 (network)" in out
            assert "11112222..55556666" in out
            assert "WARNING: Run B had uncommitted local changes" in out
            assert "[patch truncated]" in out
            assert "+new = 2" in out
            # Zero ANSI escapes when no_color=True AND untrusted ANSI stripped
            assert "\x1b" not in out

    def test_color_mode_emits_zero_dim_and_strips_untrusted_ansi(self, capsys):
        report = {
            "added": {},
            "removed": {},
            "modified": {},
            "same": {},
            "extensions": self._sample_extensions(),
        }
        _render_inline(report, use_color=True)
        inline_out = capsys.readouterr().out
        assert "\033[2m" not in inline_out
        assert "\x1b[31m" not in inline_out  # untrusted red SGR 31 stripped (ours is 91)

        _render_table(report, use_color=True)
        table_out = capsys.readouterr().out
        assert "\033[2m" not in table_out
        assert "\x1b[31m" not in table_out

    def test_omitted_or_inactive_extensions_preserves_existing_output(self, capsys):
        base = {"added": {}, "removed": {}, "modified": {}, "same": {"k": "v"}}
        _render_inline(base, use_color=False)
        out_base = capsys.readouterr().out

        inactive_ext = {
            **base,
            "extensions": {
                "phase_timing": {"available": False, "has_changes": False, "phases": []},
                "data_files": {"available": False, "has_changes": False},
                "contention": {"available": False, "has_changes": False},
            },
        }
        _render_inline(inactive_ext, use_color=False)
        out_inactive = capsys.readouterr().out
        assert out_base == out_inactive
        assert "(no differences)" in out_inactive

        _render_table(base, use_color=False)
        t_base = capsys.readouterr().out
        _render_table(inactive_ext, use_color=False)
        t_inactive = capsys.readouterr().out
        assert t_base == t_inactive

    def test_build_regression_deltas_rfc8259_json_safety_and_optional_git_diff(self, tmp_path: Path):
        m_a = {
            "timing": {"elapsed_seconds": float("nan")},
            "resources": {"peak_rss_bytes": float("inf"), "system_iowait_pct": {"max": 1.0}},
            "data_files": {"inputs": [{"path": "/a", "size_bytes": float("nan")}]},
        }
        m_b = {
            "timing": {"elapsed_seconds": 5.0},
            "resources": {"peak_rss_bytes": 1024, "system_iowait_pct": {"max": 3.0}},
            "data_files": {"inputs": [{"path": "/a", "size_bytes": 100}]},
        }

        without_git = build_regression_deltas(
            m_a, m_b, run_dir_a=tmp_path / "a", run_dir_b=tmp_path / "b", include_git_diff=False
        )
        assert "git_diff" not in without_git
        serialized = json.dumps(without_git, allow_nan=False)
        assert json.loads(serialized)["contention"]["has_changes"] is True

        with_git = build_regression_deltas(
            m_a, m_b, run_dir_a=tmp_path / "a", run_dir_b=tmp_path / "b", include_git_diff=True
        )
        assert "git_diff" in with_git
        assert with_git["git_diff"]["status"] == "unavailable"
        json.dumps(with_git, allow_nan=False)

    def test_git_same_commit_and_unavailable_and_phase_add_remove_rendering(self, capsys):
        rep_same = {
            "added": {},
            "removed": {},
            "modified": {},
            "same": {},
            "extensions": {
                "phase_timing": {
                    "available": True,
                    "has_changes": True,
                    "phases": [
                        {
                            "name": "added_p",
                            "status": "added",
                            "old_seconds": None,
                            "new_seconds": 1.25,
                            "delta_seconds": None,
                            "pct_change": None,
                            "old_count": 0,
                            "new_count": 1,
                            "old_error_count": 0,
                            "new_error_count": 0,
                            "old_unclosed": 0,
                            "new_unclosed": 0,
                            "clock_changed": False,
                            "note": None,
                        },
                        {
                            "name": "removed_p",
                            "status": "removed",
                            "old_seconds": 2.5,
                            "new_seconds": None,
                            "delta_seconds": None,
                            "pct_change": None,
                            "old_count": 1,
                            "new_count": 0,
                            "old_error_count": 0,
                            "new_error_count": 0,
                            "old_unclosed": 0,
                            "new_unclosed": 0,
                            "clock_changed": False,
                            "note": None,
                        },
                    ],
                },
                "git_diff": {
                    "status": "same_commit",
                    "reason": None,
                    "commit_a": "abcdef1234567890",
                    "commit_b": "abcdef1234567890",
                    "dirty_warning": "Run A had uncommitted local changes (dirty=True); git diff reflects committed history only.",
                },
            },
        }
        print_diff(rep_same, no_color=True, table=True)
        out = capsys.readouterr().out
        assert "+ [ADDED] added_p: 1.250s" in out
        assert "- [REMOVED] removed_p: 2.500s" in out
        assert "Same commit (no committed code differences)." in out
        assert "WARNING: Run A had uncommitted local changes" in out

        rep_unavail = {
            "added": {},
            "removed": {},
            "modified": {},
            "same": {},
            "extensions": {
                "git_diff": {
                    "status": "unavailable",
                    "reason": "Commits not found in local git repository",
                    "commit_a": "1111111",
                    "commit_b": "2222222",
                    "dirty_warning": None,
                }
            },
        }
        print_diff(rep_unavail, no_color=True, table=False)
        out2 = capsys.readouterr().out
        assert "Unavailable: Commits not found in local git repository" in out2


class TestPathSplitDuplicateSegmentsBug30:
    """Regression tests for BUG-30: multiset PATH diff avoids false [ORDER CHANGED]."""

    def test_duplicate_path_segment_removed_and_added_without_order_changed(self, capsys):
        sep = os.pathsep
        m_dup = {
            "environment": {
                "variables": [
                    {
                        "name": "PATH",
                        "value": {"representation": "plain", "value": f"a{sep}b{sep}a"},
                    }
                ]
            }
        }
        m_plain = {
            "environment": {
                "variables": [
                    {
                        "name": "PATH",
                        "value": {"representation": "plain", "value": f"a{sep}b"},
                    }
                ]
            }
        }

        report_removed = compare_manifests(m_dup, m_plain)
        entry_removed = report_removed["modified"]["environment.PATH"]
        assert entry_removed["type"] == "path_split"
        assert entry_removed["removed"] == ["a"]
        assert entry_removed["added"] == []
        assert entry_removed["order_changed"] is False

        print_diff(report_removed, no_color=True)
        out = capsys.readouterr().out
        assert "[ORDER CHANGED]" not in out

        report_added = compare_manifests(m_plain, m_dup)
        entry_added = report_added["modified"]["environment.PATH"]
        assert entry_added["type"] == "path_split"
        assert entry_added["added"] == ["a"]
        assert entry_added["removed"] == []
        assert entry_added["order_changed"] is False


class TestRegisteredMetadataAndSeedsDiff:
    """Regression tests for diffing extensions.metadata and determinism.registered_seeds."""

    def test_changed_metadata_and_registered_seed_reported_at_standard_and_basic_depths(self):
        m_a = {
            "extensions": {"metadata": {"experiment": "baseline", "lr": 0.01}},
            "determinism": {
                "registered_seeds": [{"name": "numpy", "value": 1}],
                "capture_state": {"status": "complete"},
            },
        }
        m_b = {
            "extensions": {"metadata": {"experiment": "baseline", "lr": 0.02}},
            "determinism": {
                "registered_seeds": [{"name": "numpy", "value": 2}],
                "capture_state": {"status": "complete"},
            },
        }

        for depth in ("standard", "basic"):
            report = compare_manifests(m_a, m_b, _ignores(depth), depth=depth)
            assert report["added"] == {}
            assert report["removed"] == {}
            assert set(report["modified"].keys()) == {
                "extensions.metadata.lr",
                "determinism.registered_seeds.0.value",
            }
            assert report["modified"]["extensions.metadata.lr"]["old"] == 0.01
            assert report["modified"]["extensions.metadata.lr"]["new"] == 0.02
            assert report["modified"]["determinism.registered_seeds.0.value"]["old"] == 1
            assert report["modified"]["determinism.registered_seeds.0.value"]["new"] == 2
