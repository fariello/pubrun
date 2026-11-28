"""Behavioral tests for sampled_3x1mib_v1 file hashing and on_over_budget downgrade.

Covers deterministic 3x1 MiB windowing, domain separation, mutation sensitivity,
level="sample_hash" across pubrun.open() and register_*(), on_over_budget="sample_hash"
downgrade vs default "skip", run-wide budget enforcement, caller-digest verification,
file-change detection, config validation, and lazy-import isolation.
"""
import hashlib
import json
import logging
import math
import os
import subprocess
import sys
from pathlib import Path

import pytest

import pubrun.noauto as pubrun
import pubrun.tracker
from pubrun.capture import file_io
from pubrun.capture.file_io import (
    DEFAULT_DIRECTORY_FINGERPRINT,
    DEFAULT_DIR_MAX_CONTENT_FILES,
    DEFAULT_DIR_MAX_DEPTH,
    DEFAULT_DIR_MAX_ENTRIES,
    DEFAULT_DIR_MAX_HASH_BYTES,
    DEFAULT_DIR_MAX_SECONDS,
    DEFAULT_ON_OVER_BUDGET,
    FileIdentity,
    FileIoBudgetTracker,
    SAMPLE_HASH_ALGORITHM,
    SAMPLE_THRESHOLD_BYTES,
    SAMPLE_WINDOW_BYTES,
    compute_sample_windows,
    resolve_file_io_config,
    sample_hash_file_checked,
    validate_on_over_budget,
)
from pubrun.config import load_default_config


def _manual_sampled_digest(path: Path) -> str:
    """Reference calculation of sampled_3x1mib_v1 for independent verification."""
    size = path.stat().st_size
    windows = compute_sample_windows(size)
    h = hashlib.sha256()
    h.update(b"pubrun:sampled_3x1mib_v1\n")
    h.update(f"size={size}\n".encode("ascii"))
    with open(path, "rb") as fh:
        for offset, length in windows:
            fh.seek(offset, os.SEEK_SET)
            h.update(f"window={offset}:{length}\n".encode("ascii"))
            if length > 0:
                data = fh.read(length)
                assert len(data) == length
                h.update(data)
    return h.hexdigest()


def _create_sparse_file(path: Path, size: int) -> None:
    """Create a sparse regular file of exact ``size`` bytes quickly."""
    with open(path, "wb") as fh:
        if size > 0:
            fh.seek(size - 1)
            fh.write(b"\x00")


def _write_at(path: Path, offset: int, data: bytes) -> None:
    with open(path, "r+b") as fh:
        fh.seek(offset)
        fh.write(data)


def _read_manifest(run_dir: Path) -> dict:
    return json.loads((run_dir / "manifest.json").read_text(encoding="utf-8"))


class TestSampleWindowsAndPrimitive:
    """Unit tests for compute_sample_windows() and sample_hash_file_checked()."""

    def test_negative_size_raises_value_error(self):
        with pytest.raises(ValueError, match="non-negative"):
            compute_sample_windows(-1)

    def test_window_boundaries_and_non_overlap(self):
        w = SAMPLE_WINDOW_BYTES
        assert w == 1024 * 1024
        assert SAMPLE_THRESHOLD_BYTES == 3 * w

        assert compute_sample_windows(0) == [(0, 0)]
        assert compute_sample_windows(17) == [(0, 17)]
        assert compute_sample_windows(SAMPLE_THRESHOLD_BYTES) == [
            (0, SAMPLE_THRESHOLD_BYTES)
        ]

        # Exact threshold + 1: three strictly non-overlapping 1 MiB windows.
        above = SAMPLE_THRESHOLD_BYTES + 1
        win_above = compute_sample_windows(above)
        assert win_above == [(0, w), (w, w), (2 * w + 1, w)]
        assert sum(length for _, length in win_above) == 3 * w
        for (o1, l1), (o2, l2) in zip(win_above, win_above[1:]):
            assert o1 + l1 <= o2
            assert o2 + l2 <= above

        # Large file (> 10 MiB): three strictly non-overlapping 1 MiB windows.
        large_size = 12 * 1024 * 1024 + 123
        win_large = compute_sample_windows(large_size)
        assert len(win_large) == 3
        assert win_large == [
            (0, w),
            ((large_size - w) // 2, w),
            (large_size - w, w),
        ]
        assert sum(length for _, length in win_large) == 3 * w
        for (o1, l1), (o2, l2) in zip(win_large, win_large[1:]):
            assert o1 + l1 <= o2
            assert o2 + l2 <= large_size

    def test_empty_small_boundary_and_large_files(self, tmp_path):
        # 1. Empty 0-byte file
        empty = tmp_path / "empty.bin"
        empty.write_bytes(b"")
        res_empty = sample_hash_file_checked(empty)
        assert res_empty["hash_status"] == "sampled"
        assert res_empty["hash_algorithm"] == SAMPLE_HASH_ALGORITHM
        assert res_empty["sha256"] is None
        assert res_empty["evidence_source"] == "observed"
        assert res_empty["evidence_strength"] == "sampled_content"
        assert res_empty["digest"] == {
            "algorithm": SAMPLE_HASH_ALGORITHM,
            "value": _manual_sampled_digest(empty),
        }
        assert res_empty["digest"]["value"] != hashlib.sha256(b"").hexdigest()
        assert res_empty["hash_stats"]["bytes_hashed"] == 0
        assert res_empty["hash_stats"]["sampled_windows"] == [[0, 0]]

        # 2. Small file (< 3 MiB): domain-separated from raw SHA-256
        small = tmp_path / "small.bin"
        small_bytes = b"hello-sampled-world"
        small.write_bytes(small_bytes)
        res_small = sample_hash_file_checked(small)
        assert res_small["hash_status"] == "sampled"
        assert res_small["sha256"] is None
        assert res_small["digest"]["value"] == _manual_sampled_digest(small)
        assert res_small["digest"]["value"] != hashlib.sha256(small_bytes).hexdigest()
        assert res_small["hash_stats"]["bytes_hashed"] == len(small_bytes)
        assert res_small["hash_stats"]["sampled_windows"] == [[0, len(small_bytes)]]

        # 3. Exact 3 MiB boundary
        exact = tmp_path / "exact_3mib.bin"
        _create_sparse_file(exact, SAMPLE_THRESHOLD_BYTES)
        res_exact = sample_hash_file_checked(exact)
        assert res_exact["hash_status"] == "sampled"
        assert res_exact["sha256"] is None
        assert res_exact["hash_stats"]["bytes_hashed"] == SAMPLE_THRESHOLD_BYTES
        assert res_exact["hash_stats"]["sampled_windows"] == [[0, SAMPLE_THRESHOLD_BYTES]]
        assert res_exact["digest"]["value"] == _manual_sampled_digest(exact)

        # 4. 3 MiB + 1 boundary
        plus_one = tmp_path / "plus_one.bin"
        _create_sparse_file(plus_one, SAMPLE_THRESHOLD_BYTES + 1)
        res_plus = sample_hash_file_checked(plus_one)
        assert res_plus["hash_status"] == "sampled"
        assert res_plus["sha256"] is None
        assert res_plus["hash_stats"]["bytes_hashed"] == SAMPLE_THRESHOLD_BYTES
        assert len(res_plus["hash_stats"]["sampled_windows"]) == 3
        assert res_plus["digest"]["value"] == _manual_sampled_digest(plus_one)

        # 5. Sparse large file (12 MiB): reads exactly 3 MiB
        large = tmp_path / "large_12mib.bin"
        large_size = 12 * 1024 * 1024
        _create_sparse_file(large, large_size)
        res_large = sample_hash_file_checked(large)
        assert res_large["hash_status"] == "sampled"
        assert res_large["sha256"] is None
        assert res_large["hash_stats"]["bytes_hashed"] == SAMPLE_THRESHOLD_BYTES
        assert res_large["hash_stats"]["extra_read_bytes"] == SAMPLE_THRESHOLD_BYTES
        assert len(res_large["hash_stats"]["sampled_windows"]) == 3
        assert res_large["digest"]["value"] == _manual_sampled_digest(large)

    def test_mutation_sensitivity_windows_and_size(self, tmp_path):
        size = 12 * 1024 * 1024
        base = tmp_path / "base.bin"
        _create_sparse_file(base, size)
        base_digest = sample_hash_file_checked(base)["digest"]["value"]
        windows = compute_sample_windows(size)

        # Flip 1 byte in head, middle, and tail windows -> each changes digest.
        for label, (offset, length) in zip(["head", "middle", "tail"], windows):
            mut = tmp_path / f"mut_{label}.bin"
            _create_sparse_file(mut, size)
            _write_at(mut, offset + length // 2, b"\x01")
            mut_res = sample_hash_file_checked(mut)
            assert mut_res["hash_status"] == "sampled"
            assert mut_res["sha256"] is None
            assert mut_res["digest"]["value"] != base_digest, f"{label} flip did not change digest"

        # Changing file size changes digest even when all window bytes are identical (zeros).
        bigger = tmp_path / "bigger.bin"
        _create_sparse_file(bigger, size + 4096)
        bigger_res = sample_hash_file_checked(bigger)
        assert bigger_res["hash_status"] == "sampled"
        assert bigger_res["sha256"] is None
        assert bigger_res["digest"]["value"] != base_digest

    def test_missing_directory_and_special_guards(self, tmp_path):
        missing = sample_hash_file_checked(tmp_path / "nope.bin")
        assert missing["hash_status"] == "unavailable"
        assert missing["entry_type"] == "missing"
        assert missing["sha256"] is None

        sub = tmp_path / "adir"
        sub.mkdir()
        d_res = sample_hash_file_checked(sub)
        assert d_res["hash_status"] == "unavailable"
        assert d_res["entry_type"] == "directory"
        assert d_res["sha256"] is None

        if hasattr(os, "mkfifo"):
            fifo = tmp_path / "pipe.fifo"
            os.mkfifo(fifo)
            f_res = sample_hash_file_checked(fifo)
            assert f_res["hash_status"] == "unavailable"
            assert f_res["entry_type"] == "special"
            assert f_res["sha256"] is None


class TestSampleHashLevelIntegration:
    """Tests for level='sample_hash' across pubrun.open() and register_*()."""

    def test_open_modes_at_sample_hash_level(self, tmp_path, monkeypatch):
        monkeypatch.chdir(tmp_path)
        pubrun.tracker._active_run = None
        try:
            in_bin = tmp_path / "in.bin"
            in_bin.write_bytes(b"binary-input-payload")
            in_txt = tmp_path / "in.txt"
            in_txt.write_text("line1\nline2\n", encoding="utf-8")
            out_bin = tmp_path / "out.bin"
            mix_bin = tmp_path / "mix.bin"
            mix_bin.write_bytes(b"abcdef")

            run = pubrun.start(
                console={"capture_mode": "off"},
                capture={"file_io": {"level": "sample_hash"}},
            )
            with pubrun.open(in_bin, "rb") as fh:
                assert fh.read() == b"binary-input-payload"
            with pubrun.open(in_txt, "r", encoding="utf-8") as fh:
                assert fh.read() == "line1\nline2\n"
            with pubrun.open(out_bin, "wb") as fh:
                fh.write(b"binary-output-payload")
            with pubrun.open(mix_bin, "r+b") as fh:
                fh.read(2)
                fh.write(b"ZZ")
            pubrun.stop()

            manifest = _read_manifest(run.run_dir)
            df = manifest["data_files"]
            assert len(df["inputs"]) == 2
            assert len(df["outputs"]) == 1
            assert len(df["mixed"]) == 1

            expected_by_path = {
                os.path.abspath(str(in_bin)): _manual_sampled_digest(in_bin),
                os.path.abspath(str(in_txt)): _manual_sampled_digest(in_txt),
                os.path.abspath(str(out_bin)): _manual_sampled_digest(out_bin),
                os.path.abspath(str(mix_bin)): _manual_sampled_digest(mix_bin),
            }
            for rec in df["inputs"] + df["outputs"] + df["mixed"]:
                assert rec["hash_status"] == "sampled"
                assert rec["hash_algorithm"] == SAMPLE_HASH_ALGORITHM
                assert rec["evidence_source"] == "observed"
                assert rec["evidence_strength"] == "sampled_content"
                assert rec["observation_time"] == "at_close"
                assert rec["sha256"] is None
                assert rec["realpath"] is not None
                assert rec["digest"] == {
                    "algorithm": SAMPLE_HASH_ALGORITHM,
                    "value": expected_by_path[rec["path"]],
                }

            summary = df["hashing_summary"]
            assert summary["files_sampled"] == 4
            assert summary["files_hashed"] == 0
            assert summary["files_skipped_over_budget"] == 0
            assert summary["directories_fingerprinted"] == 0
            assert summary["on_over_budget"] == "skip"
        finally:
            pubrun.tracker._active_run = None

    def test_register_input_output_deferred_and_dedup_zero_reread(
        self, tmp_path, monkeypatch
    ):
        monkeypatch.chdir(tmp_path)
        pubrun.tracker._active_run = None
        try:
            in_file = tmp_path / "dataset.bin"
            in_file.write_bytes(b"0123456789" * 100)
            out_file = tmp_path / "deferred_out.bin"

            run = pubrun.start(
                console={"capture_mode": "off"},
                capture={"file_io": {"level": "sample_hash"}},
            )

            rec1 = pubrun.register_input(in_file, label="raw")
            assert rec1 is not None
            assert rec1["hash_status"] == "sampled"
            assert rec1["sha256"] is None
            assert rec1["evidence_strength"] == "sampled_content"
            assert rec1["digest"]["value"] == _manual_sampled_digest(in_file)

            # Confirm _completed_hash_index indexed the sampled regular file
            # and second registration reuses it with ZERO re-reads.
            def _fail_if_called(*args, **kwargs):
                raise AssertionError("sample_hash_file_checked should not be re-invoked")

            monkeypatch.setattr(file_io, "sample_hash_file_checked", _fail_if_called)
            rec2 = pubrun.register_input(in_file, label="raw")
            assert rec2 is rec1
            assert rec2["registration_count"] == 2
            monkeypatch.undo()
            monkeypatch.chdir(tmp_path)

            # Deferred output created before stop() is sampled at finalization.
            pending = pubrun.register_output(out_file, label="summary", defer=True)
            assert pending is not None
            assert pending["hash_status"] == "pending"
            out_file.write_bytes(b"finalized-output-content")

            pubrun.stop()

            manifest = _read_manifest(run.run_dir)
            df = manifest["data_files"]
            assert len(df["inputs"]) == 1
            assert df["inputs"][0]["registration_count"] == 2
            assert len(df["outputs"]) == 1
            out_rec = df["outputs"][0]
            assert out_rec["hash_status"] == "sampled"
            assert out_rec["observation_time"] == "at_finalization"
            assert out_rec["evidence_strength"] == "sampled_content"
            assert out_rec["sha256"] is None
            assert out_rec["digest"]["value"] == _manual_sampled_digest(out_file)

            summary = df["hashing_summary"]
            assert summary["files_sampled"] == 2
            assert summary["total_bytes_hashed"] == (
                in_file.stat().st_size + out_file.stat().st_size
            )
        finally:
            pubrun.tracker._active_run = None

    def test_directory_sampled_record_excluded_from_completed_hash_index(self):
        dir_rec = {
            "path": "/tmp/ds",
            "role": "input",
            "label": None,
            "entry_type": "directory",
            "hash_status": "sampled",
            "hash_algorithm": "dir_fingerprint_v1",
            "evidence_source": "observed",
            "evidence_strength": "sampled_content",
            "caller_digest": None,
        }
        assert file_io._is_completed_hash_record(dir_rec) is False

        dir_rec_same_alg = dict(dir_rec, hash_algorithm=SAMPLE_HASH_ALGORITHM)
        assert file_io._is_completed_hash_record(dir_rec_same_alg) is False

        file_rec = dict(dir_rec_same_alg, entry_type="file")
        assert file_io._is_completed_hash_record(file_rec) is True


class TestOnOverBudgetDowngrade:
    """Tests for on_over_budget='sample_hash' vs default 'skip'."""

    def test_max_hash_bytes_skip_vs_sample_hash_across_open_and_register(
        self, tmp_path, monkeypatch
    ):
        monkeypatch.chdir(tmp_path)
        payload = b"0123456789abcdef0123456789abcdef"  # 32 bytes > cap 8

        # 1. Default on_over_budget="skip" -> over_budget with zero reads
        pubrun.tracker._active_run = None
        try:
            f_skip = tmp_path / "skip.bin"
            f_skip.write_bytes(payload)
            run_skip = pubrun.start(
                console={"capture_mode": "off"},
                capture={"file_io": {"level": "hash", "max_hash_bytes": 8}},
            )
            with pubrun.open(f_skip, "rb") as fh:
                fh.read()
            pubrun.stop()
            m_skip = _read_manifest(run_skip.run_dir)
            rec = m_skip["data_files"]["inputs"][0]
            assert rec["hash_status"] == "over_budget"
            assert rec["sha256"] is None
            assert rec["digest"] is None
            assert m_skip["data_files"]["hashing_summary"]["on_over_budget"] == "skip"
            assert m_skip["data_files"]["hashing_summary"]["files_skipped_over_budget"] == 1
            assert m_skip["data_files"]["hashing_summary"]["files_sampled"] == 0
        finally:
            pubrun.tracker._active_run = None

        # 2. on_over_budget="sample_hash" across binary read, binary write,
        #    text read, and register_input
        cases = ["open_rb", "open_wb", "open_r", "register_input"]
        for case in cases:
            pubrun.tracker._active_run = None
            try:
                p = tmp_path / f"{case}.dat"
                if case != "open_wb":
                    p.write_bytes(payload)
                run = pubrun.start(
                    console={"capture_mode": "off"},
                    capture={
                        "file_io": {
                            "level": "hash",
                            "max_hash_bytes": 8,
                            "on_over_budget": "sample_hash",
                        }
                    },
                )
                if case == "open_rb":
                    with pubrun.open(p, "rb") as fh:
                        fh.read()
                elif case == "open_wb":
                    with pubrun.open(p, "wb") as fh:
                        fh.write(payload)
                elif case == "open_r":
                    with pubrun.open(p, "r", encoding="utf-8") as fh:
                        fh.read()
                else:
                    pubrun.register_input(p)
                pubrun.stop()

                m = _read_manifest(run.run_dir)
                bucket = "outputs" if case == "open_wb" else "inputs"
                rec = m["data_files"][bucket][0]
                assert rec["hash_status"] == "sampled", case
                assert rec["hash_algorithm"] == SAMPLE_HASH_ALGORITHM, case
                assert rec["evidence_strength"] == "sampled_content", case
                assert rec["sha256"] is None, case
                assert rec["digest"] == {
                    "algorithm": SAMPLE_HASH_ALGORITHM,
                    "value": _manual_sampled_digest(p),
                }, case
                assert "downgraded to sampled_3x1mib_v1" in (rec["hash_status_detail"] or ""), case

                summary = m["data_files"]["hashing_summary"]
                assert summary["on_over_budget"] == "sample_hash", case
                assert summary["files_sampled"] == 1, case
                assert summary["files_skipped_over_budget"] == 0, case
                assert summary["files_hashed"] == 0, case
            finally:
                pubrun.tracker._active_run = None

    def test_truncate_back_under_cap_still_full_hashes(self, tmp_path, monkeypatch):
        monkeypatch.chdir(tmp_path)
        pubrun.tracker._active_run = None
        try:
            p = tmp_path / "trunc.bin"
            run = pubrun.start(
                console={"capture_mode": "off"},
                capture={
                    "file_io": {
                        "level": "hash",
                        "max_hash_bytes": 8,
                        "on_over_budget": "sample_hash",
                    }
                },
            )
            with pubrun.open(p, "wb") as fh:
                fh.write(b"0123456789abcdef")  # 16 > 8 triggers _stream_over_budget
                fh.truncate(4)  # shrink back to 4 <= 8
            pubrun.stop()

            m = _read_manifest(run.run_dir)
            rec = m["data_files"]["outputs"][0]
            assert rec["hash_status"] == "completed"
            assert rec["sha256"] == hashlib.sha256(b"0123").hexdigest()
            assert rec["evidence_strength"] == "verified_content"
            summary = m["data_files"]["hashing_summary"]
            assert summary["files_hashed"] == 1
            assert summary["files_sampled"] == 0
            assert summary["files_skipped_over_budget"] == 0
        finally:
            pubrun.tracker._active_run = None

    def test_full_file_exceeds_total_cap_but_3mib_sample_fits(self, tmp_path, monkeypatch):
        monkeypatch.chdir(tmp_path)
        big = tmp_path / "big_5mib.bin"
        _create_sparse_file(big, 5 * 1024 * 1024)
        total_cap = 4 * 1024 * 1024  # 4 MiB: < 5 MiB full file, >= 3 MiB sample

        pubrun.tracker._active_run = None
        try:
            run = pubrun.start(
                console={"capture_mode": "off"},
                capture={
                    "file_io": {
                        "level": "hash",
                        "max_total_hash_bytes": total_cap,
                        "on_over_budget": "sample_hash",
                    }
                },
            )
            rec = pubrun.register_input(big)
            assert rec is not None
            assert rec["hash_status"] == "sampled"
            assert rec["sha256"] is None
            assert rec["digest"]["value"] == _manual_sampled_digest(big)
            assert rec["hash_stats"]["bytes_hashed"] == SAMPLE_THRESHOLD_BYTES

            # Second registration of same unchanged big file reuses dedup index.
            rec2 = pubrun.register_input(big)
            assert rec2 is rec
            assert rec2["registration_count"] == 2
            pubrun.stop()

            m = _read_manifest(run.run_dir)
            summary = m["data_files"]["hashing_summary"]
            assert summary["files_sampled"] == 1
            assert summary["files_skipped_over_budget"] == 0
            assert summary["total_bytes_hashed"] == SAMPLE_THRESHOLD_BYTES
        finally:
            pubrun.tracker._active_run = None

    def test_exhausted_run_wide_byte_or_time_caps_stay_over_budget_zero_reads(
        self, tmp_path, monkeypatch
    ):
        monkeypatch.chdir(tmp_path)

        # Case A: max_total_hash_bytes exhausted
        pubrun.tracker._active_run = None
        try:
            p1 = tmp_path / "first.bin"
            p1.write_bytes(b"12345678")  # 8 bytes
            p2 = tmp_path / "second.bin"
            p2.write_bytes(b"abcdefghijkl")  # 12 bytes
            run = pubrun.start(
                console={"capture_mode": "off"},
                capture={
                    "file_io": {
                        "level": "hash",
                        "max_hash_bytes": 10,
                        "max_total_hash_bytes": 8,
                        "on_over_budget": "sample_hash",
                    }
                },
            )
            pubrun.register_input(p1)  # consumes all 8 bytes
            rec2 = pubrun.register_input(p2)
            assert rec2 is not None
            assert rec2["hash_status"] == "over_budget"
            assert rec2["sha256"] is None
            assert rec2["digest"] is None
            assert rec2["hash_stats"]["bytes_hashed"] == 0
            pubrun.stop()

            m = _read_manifest(run.run_dir)
            summary = m["data_files"]["hashing_summary"]
            assert summary["files_hashed"] == 1
            assert summary["files_sampled"] == 0
            assert summary["files_skipped_over_budget"] == 1
            assert summary["total_bytes_hashed"] == 8
        finally:
            pubrun.tracker._active_run = None

        # Case B: max_total_hash_seconds already exhausted (even for a 0-byte file)
        budget = FileIoBudgetTracker(
            max_total_hash_seconds=0.5,
            on_over_budget="sample_hash",
        )
        budget.consume_chunk(0, 0.5)
        empty = tmp_path / "zero.bin"
        empty.write_bytes(b"")
        res = sample_hash_file_checked(empty, budget=budget)
        assert res["hash_status"] == "over_budget"
        assert res["sha256"] is None
        assert res["digest"] is None
        assert res["hash_stats"]["bytes_hashed"] == 0
        assert budget.files_skipped_over_budget == 1
        assert budget.files_sampled == 0

    def test_mid_read_run_wide_cap_aborts_cleanly(self, tmp_path, monkeypatch):
        target = tmp_path / "mid_abort.bin"
        target.write_bytes(b"x" * 1024)
        budget = FileIoBudgetTracker(max_total_hash_seconds=0.1)

        ticks = iter([10.0, 10.25])
        monkeypatch.setattr(file_io.time, "monotonic", lambda: next(ticks))

        res = sample_hash_file_checked(target, budget=budget, chunk_size=256)
        assert res["hash_status"] == "over_budget"
        assert res["digest"] is None
        assert res["sha256"] is None
        assert res["evidence_source"] == "observed"
        assert res["evidence_strength"] == "metadata_only"
        assert res["hash_stats"]["bytes_hashed"] == 256
        assert budget.files_skipped_over_budget == 1
        assert budget.files_sampled == 0


class TestRecordBudgetOutcomeAndCallerVerification:
    """Tests for record_budget_outcome=False and verify_digest=True with sampled_3x1mib_v1."""

    def test_record_budget_outcome_false_charges_resources_without_incrementing_counts(
        self, tmp_path
    ):
        p = tmp_path / "inner.bin"
        p.write_bytes(b"a" * 4096)
        budget = FileIoBudgetTracker(max_total_hash_bytes=8192)

        res = sample_hash_file_checked(p, budget=budget, record_budget_outcome=False)
        assert res["hash_status"] == "sampled"
        assert res["sha256"] is None
        assert budget.total_bytes_hashed == 4096
        assert budget.files_sampled == 0
        assert budget.files_skipped_over_budget == 0

        # Exceeding remaining run-wide cap returns over_budget without incrementing counter.
        p2 = tmp_path / "inner2.bin"
        p2.write_bytes(b"b" * 5000)
        res2 = sample_hash_file_checked(p2, budget=budget, record_budget_outcome=False)
        assert res2["hash_status"] == "over_budget"
        assert res2["sha256"] is None
        assert budget.files_skipped_over_budget == 0
        assert budget.files_sampled == 0

    def test_verify_digest_sampled_match_and_mismatch(self, tmp_path, monkeypatch):
        monkeypatch.chdir(tmp_path)
        target = tmp_path / "verify_target.bin"
        target.write_bytes(b"deterministic-sample-bytes")
        expected_hex = _manual_sampled_digest(target)

        # Match (uppercase hex verifies case-insensitive matching)
        pubrun.tracker._active_run = None
        try:
            run = pubrun.start(console={"capture_mode": "off"})
            rec = pubrun.register_input(
                target,
                digest=expected_hex.upper(),
                digest_algorithm=SAMPLE_HASH_ALGORITHM,
                verify_digest=True,
            )
            assert rec is not None
            assert rec["hash_status"] == "sampled"
            assert rec["hash_status_detail"] is None
            assert rec["hash_algorithm"] == SAMPLE_HASH_ALGORITHM
            assert rec["caller_digest"] == {
                "algorithm": SAMPLE_HASH_ALGORITHM,
                "value": expected_hex.upper(),
                "verified": True,
            }
            assert rec["digest"] == {
                "algorithm": SAMPLE_HASH_ALGORITHM,
                "value": expected_hex,
            }
            assert rec["sha256"] is None
            assert rec["evidence_source"] == "observed"
            assert rec["evidence_strength"] == "sampled_content"
            pubrun.stop()

            summary = _read_manifest(run.run_dir)["data_files"]["hashing_summary"]
            assert summary["files_sampled"] == 1
            assert summary["files_failed"] == 0
        finally:
            pubrun.tracker._active_run = None

        # Mismatch
        pubrun.tracker._active_run = None
        try:
            run = pubrun.start(console={"capture_mode": "off"})
            rec = pubrun.register_input(
                target,
                digest="0" * 64,
                digest_algorithm=SAMPLE_HASH_ALGORITHM,
                verify_digest=True,
            )
            assert rec is not None
            assert rec["hash_status"] == "failed"
            assert rec["hash_status_detail"] == "caller_digest_mismatch"
            assert rec["caller_digest"] == {
                "algorithm": SAMPLE_HASH_ALGORITHM,
                "value": "0" * 64,
                "verified": False,
            }
            assert rec["digest"] is None
            assert rec["sha256"] is None
            assert rec["evidence_source"] == "observed"
            assert rec["evidence_strength"] == "changed_unverified"
            pubrun.stop()

            summary = _read_manifest(run.run_dir)["data_files"]["hashing_summary"]
            assert summary["files_failed"] == 1
            assert summary["files_sampled"] == 0
        finally:
            pubrun.tracker._active_run = None


class TestChangeDetectionConfigAndLazyImport:
    """Tests for file-change detection, config validation, and lazy import."""

    def test_file_changed_during_open_and_during_sampling(self, tmp_path, monkeypatch):
        monkeypatch.chdir(tmp_path)

        # 1. File mutated between open and close at level="sample_hash"
        pubrun.tracker._active_run = None
        try:
            p = tmp_path / "mutated.bin"
            p.write_bytes(b"initial")
            run = pubrun.start(
                console={"capture_mode": "off"},
                capture={"file_io": {"level": "sample_hash"}},
            )
            with pubrun.open(p, "rb") as fh:
                fh.read(2)
                with open(p, "ab") as writer:
                    writer.write(b"-appended")
            pubrun.stop()

            m = _read_manifest(run.run_dir)
            rec = m["data_files"]["inputs"][0]
            assert rec["hash_status"] == "file_changed"
            assert rec["change_detected"] is True
            assert rec["digest"] is None
            assert rec["sha256"] is None
            assert rec["evidence_strength"] == "changed_unverified"
            assert m["data_files"]["hashing_summary"]["files_changed"] == 1
        finally:
            pubrun.tracker._active_run = None

        # 2. Post-read identity mismatch inside sample_hash_file_checked
        p2 = tmp_path / "mid_change.bin"
        p2.write_bytes(b"a" * 2048)
        orig_from_fd = FileIdentity.from_fd
        call_count = {"n": 0}

        def _mutating_from_fd(fd: int):
            call_count["n"] += 1
            ident = orig_from_fd(fd)
            if call_count["n"] == 2 and ident is not None:
                return FileIdentity(
                    device=ident.device,
                    inode=ident.inode,
                    size_bytes=ident.size_bytes,
                    mtime=ident.mtime + 1.0,
                    ctime=ident.ctime,
                    mtime_ns=ident.mtime_ns + 1_000_000_000,
                    mode=ident.mode,
                )
            return ident

        monkeypatch.setattr(FileIdentity, "from_fd", classmethod(lambda cls, fd: _mutating_from_fd(fd)))
        res = sample_hash_file_checked(p2)
        assert res["hash_status"] == "file_changed"
        assert res["change_detected"] is True
        assert res["digest"] is None
        assert res["sha256"] is None
        assert res["evidence_strength"] == "changed_unverified"

    def test_premature_eof_returns_file_changed(self, tmp_path, monkeypatch):
        p = tmp_path / "shrink.bin"
        p.write_bytes(b"abcdefghij")
        real_open = open

        class _TruncatedReader:
            def __init__(self, fh):
                self._fh = fh

            def fileno(self):
                return self._fh.fileno()

            def seek(self, offset, whence=0):
                return self._fh.seek(offset, whence)

            def read(self, n=-1):
                return b""  # simulate file truncated to 0 before read

            def __enter__(self):
                return self

            def __exit__(self, *args):
                self._fh.close()

        monkeypatch.setattr(
            file_io.builtins,
            "open",
            lambda path, mode="r", *a, **kw: _TruncatedReader(real_open(path, mode, *a, **kw)),
        )
        res = sample_hash_file_checked(p)
        assert res["hash_status"] == "file_changed"
        assert res["change_detected"] is True
        assert res["digest"] is None
        assert res["sha256"] is None
        assert "premature_eof" in (res["change_details"] or {}).get("reasons", [])

    def test_config_defaults_and_invalid_fallbacks(self, caplog):
        defaults = load_default_config()["capture"]["file_io"]
        assert defaults["level"] == "stat"
        assert defaults["on_over_budget"] == "skip"
        assert defaults["directory_fingerprint"] is True
        assert defaults["dir_max_entries"] == 10000
        assert defaults["dir_max_depth"] == 16
        assert defaults["dir_max_content_files"] == 64
        assert defaults["dir_max_hash_bytes"] == 67108864
        assert defaults["dir_max_seconds"] == 5.0

        # Invalid on_over_budget emits one deduplicated warning and falls back to "skip".
        bad_value = "invalid_over_budget_policy_xyz"
        with caplog.at_level(logging.WARNING, logger="pubrun"):
            assert validate_on_over_budget(bad_value) == DEFAULT_ON_OVER_BUDGET
            assert validate_on_over_budget(bad_value) == DEFAULT_ON_OVER_BUDGET
        warnings = [r for r in caplog.records if bad_value in r.getMessage()]
        assert len(warnings) == 1

        # Invalid numeric/boolean/NaN/Inf values fall back cleanly to defaults.
        class _DummyRun:
            config = {
                "capture": {
                    "file_io": {
                        "level": "sample_hash",
                        "on_over_budget": "SAMPLE_HASH",
                        "directory_fingerprint": "not-a-bool",
                        "dir_max_entries": -5,
                        "dir_max_depth": True,
                        "dir_max_content_files": float("nan"),
                        "dir_max_hash_bytes": float("inf"),
                        "dir_max_seconds": "bad-float",
                    }
                }
            }

        resolved = resolve_file_io_config(_DummyRun())
        assert resolved["level"] == "sample_hash"
        assert resolved["on_over_budget"] == "sample_hash"
        assert resolved["directory_fingerprint"] is DEFAULT_DIRECTORY_FINGERPRINT
        assert resolved["dir_max_entries"] == DEFAULT_DIR_MAX_ENTRIES
        assert resolved["dir_max_depth"] == DEFAULT_DIR_MAX_DEPTH
        assert resolved["dir_max_content_files"] == DEFAULT_DIR_MAX_CONTENT_FILES
        assert resolved["dir_max_hash_bytes"] == DEFAULT_DIR_MAX_HASH_BYTES
        assert resolved["dir_max_seconds"] == DEFAULT_DIR_MAX_SECONDS
        assert math.isfinite(resolved["dir_max_seconds"])

    def test_file_io_remains_lazily_imported_with_sample_hash_config(self, tmp_path):
        code = (
            "import sys, pubrun.noauto as pubrun; "
            "assert 'pubrun.capture.file_io' not in sys.modules; "
            "t = pubrun.start(console={'capture_mode': 'off'}, "
            "capture={'file_io': {'level': 'sample_hash', 'on_over_budget': 'sample_hash'}}); "
            "assert 'pubrun.capture.file_io' not in sys.modules; "
            "pubrun.stop(); "
            "assert 'pubrun.capture.file_io' not in sys.modules"
        )
        proc = subprocess.run(
            [sys.executable, "-c", code],
            cwd=str(tmp_path),
            capture_output=True,
            text=True,
            check=False,
        )
        assert proc.returncode == 0, f"stderr:\n{proc.stderr}"
