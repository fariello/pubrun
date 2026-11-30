"""Behavioral tests for bounded mtime-free directory and dataset fingerprinting.

Covers ``dir_fingerprint_v1`` format detection (Hive Parquet, Parquet, Zarr v2/v3,
Apache Arrow, general/empty directories), cross-machine copy and mtime-shift
survival, content and structure sensitivity, deterministic bounding
(``dir_max_entries``, ``dir_max_depth``, ``dir_max_content_files``,
``dir_max_hash_bytes``, ``dir_max_seconds``, run-wide caps), safety against
symlink loops, FIFOs, unreadable subdirectories, and delimiter collisions,
lazy-import isolation, ``verify_digest=True``, deferred outputs, deduplication,
and manifest schema conformance.
"""
import json
import os
import shutil
import stat
import subprocess
import sys
import time
import types
from pathlib import Path
from typing import Any, Callable, Dict, Optional

import pytest

import pubrun.noauto as pubrun
import pubrun.tracker
from pubrun.capture import dir_fingerprint
from pubrun.capture.dir_fingerprint import (
    DATASET_FORMATS,
    DIR_FINGERPRINT_ALGORITHM,
    DirectoryFingerprintConfig,
    detect_dataset_format,
    fingerprint_directory,
)
from pubrun.capture.file_io import FileIoBudgetTracker

_SCHEMA_PATH = Path(__file__).resolve().parents[1] / "schemas" / "manifest.schema.json"
_MANIFEST_SCHEMA = json.loads(_SCHEMA_PATH.read_text(encoding="utf-8"))
_ONE_DAY_NS = 86_400 * 1_000_000_000


def _validate_manifest(manifest: Dict[str, Any]) -> None:
    jsonschema = pytest.importorskip("jsonschema")
    jsonschema.validate(manifest, _MANIFEST_SCHEMA)


def _run_manifest(
    tmp_path: Path,
    file_io_cfg: Dict[str, Any],
    fn: Callable[[Path, Any], None],
) -> Dict[str, Any]:
    """Run ``fn(tmp_path, tracker)`` inside an isolated run and return its parsed manifest."""
    pubrun.tracker._active_run = None
    try:
        tracker = pubrun.start(
            console={"capture_mode": "off"},
            capture={"file_io": file_io_cfg},
        )
        try:
            fn(tmp_path, tracker)
        finally:
            tracker.stop()
        return json.loads(
            (Path(tracker.run_dir) / "manifest.json").read_text(encoding="utf-8")
        )
    finally:
        pubrun.tracker._active_run = None


def _shift_tree_mtimes(root: Path, delta_ns: int = _ONE_DAY_NS) -> None:
    """Shift ``mtime_ns`` forward on every file and directory inside ``root``."""
    targets = []
    for dirpath, dirnames, filenames in os.walk(root, topdown=False):
        for fname in filenames:
            targets.append(os.path.join(dirpath, fname))
        for dname in dirnames:
            targets.append(os.path.join(dirpath, dname))
    targets.append(str(root))
    for target in targets:
        st = os.lstat(target)
        if not stat.S_ISLNK(st.st_mode):
            os.utime(target, ns=(st.st_atime_ns, st.st_mtime_ns + delta_ns))


def _make_hive_parquet(root: Path) -> Path:
    (root / "year=2024" / "month=01").mkdir(parents=True)
    (root / "year=2025" / "month=02").mkdir(parents=True)
    (root / "year=2024" / "month=01" / "part-000.parquet").write_bytes(
        b"PAR1-2024-01-payload-A"
    )
    (root / "year=2025" / "month=02" / "part-001.parquet").write_bytes(
        b"PAR1-2025-02-payload-B"
    )
    (root / "_metadata").write_bytes(b"parquet-metadata-v1")
    (root / "_SUCCESS").write_bytes(b"")
    return root


def _make_plain_parquet(root: Path) -> Path:
    root.mkdir(parents=True)
    (root / "part-000.parquet").write_bytes(b"PAR1-flat-0")
    (root / "part-001.parquet").write_bytes(b"PAR1-flat-1")
    return root


def _make_zarr_v2(root: Path) -> Path:
    (root / "arr").mkdir(parents=True)
    (root / ".zgroup").write_text('{"zarr_format": 2}\n', encoding="utf-8")
    (root / ".zattrs").write_text('{"title": "demo"}\n', encoding="utf-8")
    (root / "arr" / ".zarray").write_text(
        '{"shape": [4], "chunks": [2], "dtype": "<f8"}\n', encoding="utf-8"
    )
    (root / "arr" / "0.0").write_bytes(b"\x01\x02\x03\x04\x05\x06\x07\x08")
    (root / "arr" / "0.1").write_bytes(b"\x11\x12\x13\x14\x15\x16\x17\x18")
    return root


def _make_zarr_v3(root: Path) -> Path:
    (root / "c" / "0").mkdir(parents=True)
    (root / "zarr.json").write_text(
        '{"zarr_format": 3, "node_type": "array"}\n', encoding="utf-8"
    )
    (root / "c" / "0" / "0").write_bytes(b"zarr-v3-chunk-0-0")
    return root


def _make_arrow_dataset(root: Path) -> Path:
    root.mkdir(parents=True)
    (root / "shard-0.arrow").write_bytes(b"ARROW1-shard-0")
    (root / "shard-1.feather").write_bytes(b"FEA1-shard-1")
    (root / "batch.ipc").write_bytes(b"IPC-batch-data")
    return root


class TestDatasetFormatDetectionAndCrossMachineSurvival:
    """Verify format classification, mtime-free copy equality, and sensitivity."""

    def test_dataset_formats_and_empty_directory(self, tmp_path: Path) -> None:
        assert DIR_FINGERPRINT_ALGORITHM == "dir_fingerprint_v1"
        assert set(DATASET_FORMATS) == {
            "hive_parquet",
            "parquet",
            "zarr",
            "arrow",
            "directory",
        }

        hive_dir = _make_hive_parquet(tmp_path / "hive_ds")
        plain_pq_dir = _make_plain_parquet(tmp_path / "plain_pq")
        zarr2_dir = _make_zarr_v2(tmp_path / "zarr_v2")
        zarr3_dir = _make_zarr_v3(tmp_path / "zarr_v3")
        arrow_dir = _make_arrow_dataset(tmp_path / "arrow_ds")
        generic_dir = tmp_path / "generic_dir"
        generic_dir.mkdir()
        (generic_dir / "notes.txt").write_text("plain text", encoding="utf-8")
        empty_dir = tmp_path / "empty_dir"
        empty_dir.mkdir()

        expected = [
            (hive_dir, "hive_parquet"),
            (plain_pq_dir, "parquet"),
            (zarr2_dir, "zarr"),
            (zarr3_dir, "zarr"),
            (arrow_dir, "arrow"),
            (generic_dir, "directory"),
            (empty_dir, "directory"),
        ]
        for target, fmt in expected:
            res = fingerprint_directory(target)
            assert res["hash_status"] == "sampled"
            assert res["hash_algorithm"] == DIR_FINGERPRINT_ALGORITHM
            assert res["sha256"] is None
            assert res["evidence_source"] == "observed"
            assert res["evidence_strength"] == "sampled_content"
            assert res["digest"]["algorithm"] == DIR_FINGERPRINT_ALGORITHM
            assert len(res["digest"]["value"]) == 64
            meta = res["directory_fingerprint"]
            assert meta["algorithm"] == DIR_FINGERPRINT_ALGORITHM
            assert meta["dataset_format"] == fmt
            assert meta["excludes_mtime"] is True
            assert meta["truncated"] is False
            assert meta["truncation_reason"] is None
            assert meta["content_truncated"] is False

        empty_res = fingerprint_directory(empty_dir)
        assert empty_res["directory_fingerprint"]["file_count"] == 0
        assert empty_res["directory_fingerprint"]["dir_count"] == 0
        assert empty_res["directory_fingerprint"]["max_depth_observed"] == 0
        assert empty_res["directory_fingerprint"]["total_size_bytes"] == 0
        assert detect_dataset_format([]) == "directory"

    @pytest.mark.parametrize(
        "maker,expected_fmt",
        [
            (_make_hive_parquet, "hive_parquet"),
            (_make_zarr_v2, "zarr"),
            (_make_zarr_v3, "zarr"),
            (_make_arrow_dataset, "arrow"),
        ],
    )
    def test_cross_machine_copy_and_mtime_shift_identical_digest(
        self,
        tmp_path: Path,
        maker: Callable[[Path], Path],
        expected_fmt: str,
    ) -> None:
        src_root = maker(tmp_path / "machine_a" / "original_name")
        dst_root = tmp_path / "machine_b" / "nested" / "renamed_copy"
        shutil.copytree(src_root, dst_root)
        _shift_tree_mtimes(dst_root, _ONE_DAY_NS)

        res_a = fingerprint_directory(src_root)
        res_b = fingerprint_directory(dst_root)

        assert res_a["hash_status"] == "sampled"
        assert res_b["hash_status"] == "sampled"
        assert res_a["sha256"] is None
        assert res_b["sha256"] is None
        assert res_a["directory_fingerprint"]["excludes_mtime"] is True
        assert res_b["directory_fingerprint"]["excludes_mtime"] is True
        assert res_a["directory_fingerprint"]["dataset_format"] == expected_fmt
        assert res_b["directory_fingerprint"]["dataset_format"] == expected_fmt
        assert res_a["digest"] == res_b["digest"]

    def test_content_and_structure_mutation_sensitivity(self, tmp_path: Path) -> None:
        # 1. Single-byte in-place (same-size) edits across formats change digest.
        cases = [
            (_make_zarr_v2(tmp_path / "z2"), Path("arr") / ".zarray"),
            (_make_zarr_v3(tmp_path / "z3"), Path("zarr.json")),
            (_make_hive_parquet(tmp_path / "hp_meta"), Path("_metadata")),
            (
                _make_hive_parquet(tmp_path / "hp_part"),
                Path("year=2024") / "month=01" / "part-000.parquet",
            ),
            (_make_arrow_dataset(tmp_path / "ar"), Path("shard-0.arrow")),
        ]
        for root, rel in cases:
            before = fingerprint_directory(root)["digest"]["value"]
            target = root / rel
            raw = bytearray(target.read_bytes())
            assert len(raw) > 0
            raw[0] = (raw[0] + 1) % 256
            target.write_bytes(bytes(raw))
            after = fingerprint_directory(root)["digest"]["value"]
            assert after != before, f"same-size edit to {rel} did not change digest"

        # 2. Renaming a Hive partition changes the digest.
        hive_rename = _make_hive_parquet(tmp_path / "hive_rename")
        before_rename = fingerprint_directory(hive_rename)["digest"]["value"]
        (hive_rename / "year=2024").rename(hive_rename / "year=2026")
        after_rename = fingerprint_directory(hive_rename)["digest"]["value"]
        assert after_rename != before_rename

        # 3. Adding and removing an empty subdirectory changes and restores the digest.
        base_dir = tmp_path / "empty_sub_test"
        base_dir.mkdir()
        (base_dir / "file.bin").write_bytes(b"abc")
        d0 = fingerprint_directory(base_dir)["digest"]["value"]
        empty_sub = base_dir / "empty_child"
        empty_sub.mkdir()
        d1 = fingerprint_directory(base_dir)["digest"]["value"]
        assert d1 != d0
        empty_sub.rmdir()
        d2 = fingerprint_directory(base_dir)["digest"]["value"]
        assert d2 == d0


class TestDeterministicBoundsAndBudgets:
    """Verify deterministic sampling, entry/depth/byte caps, and timeouts."""

    def test_priority_metadata_and_stride_selection_deterministic_across_copies(
        self, tmp_path: Path
    ) -> None:
        src = tmp_path / "many_a"
        src.mkdir()
        (src / "_metadata").write_bytes(b"meta-header-v1")
        (src / "_SUCCESS").write_bytes(b"ok")
        for idx in range(20):
            (src / f"part-{idx:03d}.parquet").write_bytes(
                f"partition-payload-{idx:03d}".encode("ascii")
            )

        dst = tmp_path / "many_b"
        shutil.copytree(src, dst)
        _shift_tree_mtimes(dst, _ONE_DAY_NS)

        cfg = DirectoryFingerprintConfig(max_content_files=5)
        res_a = fingerprint_directory(src, config=cfg)
        res_b = fingerprint_directory(dst, config=cfg)

        assert res_a["hash_status"] == "sampled"
        assert res_a["digest"] == res_b["digest"]
        assert res_a["directory_fingerprint"]["file_count"] == 22
        assert res_a["directory_fingerprint"]["content_sampled_files"] == 5

        # Mutating priority metadata file (same size) MUST change the digest.
        (dst / "_metadata").write_bytes(b"meta-header-v2")
        res_mut = fingerprint_directory(dst, config=cfg)
        assert res_mut["digest"] != res_a["digest"]

    def test_dir_max_entries_and_dir_max_depth_deterministic_truncation(
        self, tmp_path: Path
    ) -> None:
        tree_a = tmp_path / "tree_a"
        (tree_a / "lvl1" / "lvl2" / "lvl3").mkdir(parents=True)
        for idx in range(10):
            (tree_a / f"f_{idx:02d}.dat").write_bytes(f"data-{idx}".encode("ascii"))
        (tree_a / "lvl1" / "lvl2" / "lvl3" / "deep.dat").write_bytes(b"deep-bytes")

        tree_b = tmp_path / "tree_b"
        shutil.copytree(tree_a, tree_b)
        _shift_tree_mtimes(tree_b, _ONE_DAY_NS)

        # Entry cap
        cfg_entries = DirectoryFingerprintConfig(max_entries=4)
        re_a = fingerprint_directory(tree_a, config=cfg_entries)
        re_b = fingerprint_directory(tree_b, config=cfg_entries)
        assert re_a["hash_status"] == "sampled"
        assert re_a["sha256"] is None
        assert re_a["digest"] == re_b["digest"]
        assert re_a["directory_fingerprint"]["truncated"] is True
        assert re_a["directory_fingerprint"]["truncation_reason"] == "dir_max_entries"

        # Depth cap
        cfg_depth = DirectoryFingerprintConfig(max_depth=1)
        rd_a = fingerprint_directory(tree_a, config=cfg_depth)
        rd_b = fingerprint_directory(tree_b, config=cfg_depth)
        assert rd_a["hash_status"] == "sampled"
        assert rd_a["sha256"] is None
        assert rd_a["digest"] == rd_b["digest"]
        assert rd_a["directory_fingerprint"]["truncated"] is True
        assert rd_a["directory_fingerprint"]["truncation_reason"] == "dir_max_depth"
        assert rd_a["directory_fingerprint"]["max_depth_observed"] == 1

    def test_dir_max_hash_bytes_content_truncation_and_unlimited_zero(
        self, tmp_path: Path
    ) -> None:
        ds = tmp_path / "byte_cap_ds"
        ds.mkdir()
        for idx in range(5):
            (ds / f"chunk_{idx}.bin").write_bytes(bytes([idx]) * 100)

        cfg_capped = DirectoryFingerprintConfig(max_hash_bytes=250)
        res_capped = fingerprint_directory(ds, config=cfg_capped)
        assert res_capped["hash_status"] == "sampled"
        assert res_capped["sha256"] is None
        meta = res_capped["directory_fingerprint"]
        assert meta["content_truncated"] is True
        assert meta["content_sampled_files"] == 2
        assert meta["content_bytes_hashed"] == 200
        assert meta["truncated"] is False

        # Identical copy produces identical content-truncated digest.
        ds_copy = tmp_path / "byte_cap_copy"
        shutil.copytree(ds, ds_copy)
        _shift_tree_mtimes(ds_copy, _ONE_DAY_NS)
        res_copy = fingerprint_directory(ds_copy, config=cfg_capped)
        assert res_copy["digest"] == res_capped["digest"]

        # max_hash_bytes == 0 means unlimited.
        res_unlimited = fingerprint_directory(
            ds, config=DirectoryFingerprintConfig(max_hash_bytes=0)
        )
        assert res_unlimited["directory_fingerprint"]["content_truncated"] is False
        assert res_unlimited["directory_fingerprint"]["content_sampled_files"] == 5
        assert res_unlimited["digest"] != res_capped["digest"]

    def test_dir_max_seconds_timeout_aborts_as_over_budget(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        ds = tmp_path / "slow_ds"
        ds.mkdir()
        (ds / "a.bin").write_bytes(b"aaaa")
        (ds / "b.bin").write_bytes(b"bbbb")

        # 1. Timeout during walk
        ticks_walk = iter([100.0, 106.0, 106.5])
        monkeypatch.setattr(time, "monotonic", lambda: next(ticks_walk, 110.0))
        res_walk = fingerprint_directory(
            ds, config=DirectoryFingerprintConfig(max_seconds=5.0)
        )
        assert res_walk["hash_status"] == "over_budget"
        assert res_walk["digest"] is None
        assert res_walk["sha256"] is None
        assert res_walk["evidence_strength"] == "metadata_only"
        assert res_walk["directory_fingerprint"]["truncated"] is True
        assert res_walk["directory_fingerprint"]["truncation_reason"] == "dir_max_seconds"

        # 2. Timeout during content sampling (after walk finishes)
        call_count = {"n": 0}

        def _slow_sample_clock() -> float:
            call_count["n"] += 1
            # Walk makes 1 start + 1 dir check + 2 entry checks = 4 calls under deadline,
            # then sampling check exceeds deadline.
            if call_count["n"] <= 4:
                return 200.0 + 0.01 * call_count["n"]
            return 210.0

        monkeypatch.setattr(time, "monotonic", _slow_sample_clock)
        res_sample = fingerprint_directory(
            ds, config=DirectoryFingerprintConfig(max_seconds=5.0)
        )
        assert res_sample["hash_status"] == "over_budget"
        assert res_sample["digest"] is None
        assert res_sample["sha256"] is None
        assert res_sample["evidence_strength"] == "metadata_only"
        assert res_sample["directory_fingerprint"]["truncated"] is True
        assert res_sample["directory_fingerprint"]["truncation_reason"] == "dir_max_seconds"

    def test_exhausted_run_wide_caps_zero_walk_and_mid_sample_abort(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        ds = tmp_path / "run_cap_ds"
        ds.mkdir()
        (ds / "a.bin").write_bytes(b"x" * 100)
        (ds / "b.bin").write_bytes(b"y" * 100)

        # 1. Already exhausted max_total_hash_bytes -> zero traversal.
        budget_bytes = FileIoBudgetTracker(max_total_hash_bytes=50)
        budget_bytes.consume_chunk(50, 0.0)

        def _forbid_scandir(*args: Any, **kwargs: Any) -> Any:
            raise AssertionError("os.scandir must not run when budget is exhausted")

        with monkeypatch.context() as mp:
            mp.setattr(os, "scandir", _forbid_scandir)
            res_b = fingerprint_directory(ds, budget=budget_bytes)
        assert res_b["hash_status"] == "over_budget"
        assert res_b["digest"] is None
        assert res_b["sha256"] is None
        assert res_b["evidence_strength"] == "metadata_only"
        assert budget_bytes.files_skipped_over_budget == 1

        # 2. Already exhausted max_total_hash_seconds -> zero traversal.
        budget_time = FileIoBudgetTracker(max_total_hash_seconds=0.5)
        budget_time.consume_chunk(10, 0.6)
        with monkeypatch.context() as mp:
            mp.setattr(os, "scandir", _forbid_scandir)
            res_t = fingerprint_directory(ds, budget=budget_time)
        assert res_t["hash_status"] == "over_budget"
        assert res_t["digest"] is None
        assert res_t["sha256"] is None
        assert budget_time.files_skipped_over_budget == 1

        # 3. Exhausted mid-sampling (150 bytes cap < 200 total across 2 files).
        budget_mid = FileIoBudgetTracker(max_total_hash_bytes=150)
        res_mid = fingerprint_directory(ds, budget=budget_mid)
        assert res_mid["hash_status"] == "over_budget"
        assert res_mid["digest"] is None
        assert res_mid["sha256"] is None
        assert budget_mid.files_skipped_over_budget == 1
        assert budget_mid.directories_fingerprinted == 0


class TestSafetyEdgeCasesAndBoundsRoundTrip:
    """Verify symlink loops, FIFOs, permissions, delimiters, structure_only, and bounds."""

    def test_symlink_loop_terminates_without_recursion(self, tmp_path: Path) -> None:
        root = tmp_path / "sym_root"
        sub = root / "a"
        sub.mkdir(parents=True)
        (sub / "data.txt").write_text("ok", encoding="utf-8")
        loop_link = sub / "loop"
        try:
            os.symlink("..", loop_link)
        except (OSError, NotImplementedError):
            # Fallback if OS disallows creating symlinks without privilege:
            # verify symlink_count=0 baseline still completes cleanly.
            res = fingerprint_directory(root)
            assert res["hash_status"] == "sampled"
            assert res["sha256"] is None
            return

        res = fingerprint_directory(root)
        assert res["hash_status"] == "sampled"
        assert res["sha256"] is None
        assert res["directory_fingerprint"]["symlink_count"] >= 1
        assert res["directory_fingerprint"]["file_count"] == 1
        assert res["directory_fingerprint"]["dir_count"] == 1

    def test_fifo_special_file_never_blocks_or_opens(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        root = tmp_path / "fifo_root"
        root.mkdir()
        (root / "normal.txt").write_text("hello", encoding="utf-8")

        if hasattr(os, "mkfifo"):
            os.mkfifo(root / "pipe_entry")
            res = fingerprint_directory(root)
        else:
            sim_file = root / "pipe_entry"
            sim_file.write_bytes(b"x")
            real_st = os.stat(sim_file)
            fake_st = types.SimpleNamespace(
                st_dev=real_st.st_dev,
                st_ino=real_st.st_ino,
                st_size=0,
                st_mtime=real_st.st_mtime,
                st_ctime=real_st.st_ctime,
                st_mtime_ns=real_st.st_mtime_ns,
                st_mode=stat.S_IFIFO | 0o600,
            )
            orig_scandir = os.scandir

            class _FakeEntry:
                def __init__(self, inner: Any) -> None:
                    self._inner = inner
                    self.name = inner.name
                    self.path = inner.path

                def is_symlink(self) -> bool:
                    return False

                def stat(self, *, follow_symlinks: bool = True) -> Any:
                    if self.name == "pipe_entry":
                        return fake_st
                    return self._inner.stat(follow_symlinks=follow_symlinks)

            class _FakeScan:
                def __init__(self, ctx: Any) -> None:
                    self._ctx = ctx

                def __enter__(self) -> Any:
                    return [_FakeEntry(e) for e in self._ctx.__enter__()]

                def __exit__(self, *args: Any) -> Any:
                    return self._ctx.__exit__(*args)

            monkeypatch.setattr(os, "scandir", lambda p: _FakeScan(orig_scandir(p)))
            res = fingerprint_directory(root)

        assert res["hash_status"] == "sampled"
        assert res["sha256"] is None
        assert res["directory_fingerprint"]["special_count"] == 1
        assert res["directory_fingerprint"]["file_count"] == 1

    def test_unreadable_inner_subdirectory_fails_honestly_without_raising(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        root = tmp_path / "perm_root"
        secret_sub = root / "restricted"
        secret_sub.mkdir(parents=True)
        (root / "public.txt").write_text("visible", encoding="utf-8")

        orig_scandir = os.scandir

        def _deny_sub(p: Any) -> Any:
            if os.path.abspath(os.fspath(p)) == os.path.abspath(str(secret_sub)):
                raise PermissionError("Permission denied")
            return orig_scandir(p)

        monkeypatch.setattr(os, "scandir", _deny_sub)

        manifest = _run_manifest(
            tmp_path,
            {"level": "hash"},
            lambda _b, _r: pubrun.register_input(root, label="restricted_ds"),
        )
        rec = manifest["data_files"]["inputs"][0]
        assert rec["entry_type"] == "directory"
        assert rec["hash_status"] == "failed"
        assert "PermissionError" in rec["hash_status_detail"]
        assert rec["digest"] is None
        assert rec["sha256"] is None
        assert rec["evidence_strength"] == "metadata_only"
        _validate_manifest(manifest)

    def test_inner_file_changed_during_sampling_aborts_honestly(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        root = tmp_path / "mutating_root"
        root.mkdir()
        (root / "a.bin").write_bytes(b"initial")

        def _fake_sample(*args: Any, **kwargs: Any) -> Dict[str, Any]:
            return {
                "hash_status": "file_changed",
                "hash_status_detail": "file changed during sampled hashing",
                "hash_algorithm": "sampled_3x1mib_v1",
                "digest": None,
                "sha256": None,
                "change_detected": True,
                "change_details": {"reasons": ["mtime_changed"]},
                "evidence_source": "observed",
                "evidence_strength": "changed_unverified",
                "hash_stats": {
                    "bytes_hashed": 0,
                    "extra_read_bytes": 0,
                    "hash_duration_seconds": 0.0,
                },
            }

        monkeypatch.setattr(dir_fingerprint, "sample_hash_file_checked", _fake_sample)
        budget = FileIoBudgetTracker()
        res = fingerprint_directory(root, budget=budget)
        assert res["hash_status"] == "file_changed"
        assert res["change_detected"] is True
        assert res["evidence_strength"] == "changed_unverified"
        assert res["digest"] is None
        assert res["sha256"] is None
        assert budget.files_changed == 1

    def test_spaces_tabs_structure_only_and_from_bounds_round_trip(
        self, tmp_path: Path
    ) -> None:
        # Spaces and tab characters (avoiding characters forbidden on Windows like ':' / '\n'
        # while verifying unambiguous framing across tricky whitespace names).
        tricky_a = tmp_path / "tricky_a"
        tricky_b = tmp_path / "tricky_b"
        tricky_a.mkdir()
        tricky_b.mkdir()
        (tricky_a / "a b").write_bytes(b"123")
        (tricky_a / ("c\td" if os.name != "nt" else "c   d")).write_bytes(b"456")
        (tricky_b / "a  b").write_bytes(b"123")
        (tricky_b / "c d").write_bytes(b"456")

        res_a = fingerprint_directory(tricky_a)
        res_b = fingerprint_directory(tricky_b)
        assert res_a["hash_status"] == "sampled"
        assert res_b["hash_status"] == "sampled"
        assert res_a["digest"] != res_b["digest"]

        # structure_only (max_content_files == 0) hashes structure without reading content.
        cfg_struct = DirectoryFingerprintConfig(max_content_files=0)
        res_struct = fingerprint_directory(tricky_a, config=cfg_struct)
        assert res_struct["hash_status"] == "sampled"
        assert res_struct["directory_fingerprint"]["content_sampled_files"] == 0
        assert res_struct["directory_fingerprint"]["content_bytes_hashed"] == 0
        assert res_struct["digest"] != res_a["digest"]

        # Round-trip bounds via DirectoryFingerprintConfig.from_bounds()
        bounds = res_struct["directory_fingerprint"]["bounds"]
        rt_cfg = DirectoryFingerprintConfig.from_bounds(bounds)
        assert rt_cfg == cfg_struct
        assert rt_cfg.to_bounds_dict() == bounds

        # Fallback for None and malformed bounds values
        default_cfg = DirectoryFingerprintConfig()
        assert DirectoryFingerprintConfig.from_bounds(None) == default_cfg
        assert (
            DirectoryFingerprintConfig.from_bounds(
                {
                    "max_entries": -5,
                    "max_depth": True,
                    "max_content_files": "bad",
                    "max_hash_bytes": None,
                    "max_seconds": float("nan"),
                }
            )
            == default_cfg
        )

    def test_missing_and_regular_file_targets_return_unavailable(
        self, tmp_path: Path
    ) -> None:
        missing = fingerprint_directory(tmp_path / "missing_dir")
        assert missing["hash_status"] == "unavailable"
        assert missing["digest"] is None
        assert missing["sha256"] is None

        reg = tmp_path / "plain.txt"
        reg.write_text("not a dir", encoding="utf-8")
        reg_res = fingerprint_directory(reg)
        assert reg_res["hash_status"] == "unavailable"
        assert reg_res["digest"] is None
        assert reg_res["sha256"] is None


class TestFileIoIntegrationAndLifecycle:
    """Verify file_io dispatch, lazy import, dedup, deferred outputs, and verify_digest."""

    def test_disabled_config_and_zero_max_entries_zero_walk(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        ds = _make_plain_parquet(tmp_path / "disabled_ds")

        def _forbid_scandir(*args: Any, **kwargs: Any) -> Any:
            raise AssertionError("os.scandir must not run when fingerprinting is disabled")

        for cfg in (
            {"level": "hash", "directory_fingerprint": False},
            {"level": "sample_hash", "dir_max_entries": 0},
        ):
            def _work(_b: Path, _r: Any) -> None:
                with monkeypatch.context() as mp:
                    mp.setattr(os, "scandir", _forbid_scandir)
                    pubrun.register_input(ds, label="ds")

            manifest = _run_manifest(tmp_path, cfg, _work)
            rec = manifest["data_files"]["inputs"][0]
            assert rec["entry_type"] == "directory"
            assert rec["hash_status"] == "unavailable"
            assert rec["hash_status_detail"] == "directory fingerprinting disabled"
            assert rec["evidence_source"] == "observed"
            assert rec["evidence_strength"] == "metadata_only"
            assert rec["digest"] is None
            assert rec["sha256"] is None
            _validate_manifest(manifest)

    def test_stat_and_realpath_levels_zero_walk_and_lazy_import_fresh_subprocess(
        self, tmp_path: Path
    ) -> None:
        ds = _make_hive_parquet(tmp_path / "lazy_hive")
        src_dir = str(Path(__file__).resolve().parents[1] / "src")
        script = f"""
import json, os, sys
os.chdir({str(tmp_path)!r})
import pubrun.noauto as pubrun

loaded_after_import = "pubrun.capture.dir_fingerprint" in sys.modules

def _forbid_scandir(*args, **kwargs):
    raise AssertionError("scandir must not be called at stat/realpath levels")

orig_scandir = os.scandir
os.scandir = _forbid_scandir
try:
    run = pubrun.start(
        console={{"capture_mode": "off"}},
        capture={{"file_io": {{"level": "stat"}}}},
    )
    loaded_after_start = "pubrun.capture.dir_fingerprint" in sys.modules
    r_stat = pubrun.register_input({str(ds)!r}, label="at_stat", level="stat")
    r_real = pubrun.register_input({str(ds)!r}, label="at_realpath", level="realpath")
    loaded_after_stat_realpath = "pubrun.capture.dir_fingerprint" in sys.modules
    pubrun.stop()
finally:
    os.scandir = orig_scandir

print(json.dumps({{
    "loaded_after_import": loaded_after_import,
    "loaded_after_start": loaded_after_start,
    "loaded_after_stat_realpath": loaded_after_stat_realpath,
    "stat_status": r_stat["hash_status"],
    "stat_strength": r_stat["evidence_strength"],
    "real_status": r_real["hash_status"],
    "real_strength": r_real["evidence_strength"],
    "real_has_realpath": bool(r_real.get("realpath")),
}}))
"""
        env = dict(os.environ)
        existing_pypath = env.get("PYTHONPATH", "")
        env["PYTHONPATH"] = (
            f"{src_dir}{os.pathsep}{existing_pypath}" if existing_pypath else src_dir
        )
        env["PUBRUN_IMPORT_MODE"] = "noauto"
        env["PUBRUN_RUN_MODE_OVERRIDE"] = ""
        proc = subprocess.run(
            [sys.executable, "-c", script],
            capture_output=True,
            text=True,
            timeout=25,
            env=env,
        )
        assert proc.returncode == 0, f"stderr: {proc.stderr}"
        data = json.loads(proc.stdout.strip().splitlines()[-1])
        assert data["loaded_after_import"] is False
        assert data["loaded_after_start"] is False
        assert data["loaded_after_stat_realpath"] is False
        assert data["stat_status"] == "disabled"
        assert data["stat_strength"] == "metadata_only"
        assert data["real_status"] == "disabled"
        assert data["real_strength"] == "metadata_only"
        assert data["real_has_realpath"] is True

    def test_repeated_registration_nested_edit_with_constant_root_mtime_and_dedup(
        self, tmp_path: Path
    ) -> None:
        ds = _make_hive_parquet(tmp_path / "nested_edit_ds")
        nested_file = ds / "year=2024" / "month=01" / "part-000.parquet"
        root_st = os.stat(ds)

        def _work(_b: Path, _r: Any) -> None:
            r1 = pubrun.register_input(ds, label="train_hive")
            r2 = pubrun.register_input(ds, label="train_hive")
            assert r1 is r2
            assert r1["registration_count"] == 2

            # Modify nested file and explicitly keep root directory mtime_ns unchanged.
            nested_file.write_bytes(b"PAR1-2024-01-payload-Z")
            os.utime(ds, ns=(root_st.st_atime_ns, root_st.st_mtime_ns))

            r3 = pubrun.register_input(ds, label="train_hive")
            assert r3 is not r1
            assert r3["registration_count"] == 1
            assert r3["digest"] != r1["digest"]

        manifest = _run_manifest(tmp_path, {"level": "sample_hash"}, _work)
        inputs = manifest["data_files"]["inputs"]
        assert len(inputs) == 2
        assert inputs[0]["registration_count"] == 2
        assert inputs[1]["registration_count"] == 1
        assert inputs[0]["digest"]["value"] != inputs[1]["digest"]["value"]
        assert inputs[0]["sha256"] is None
        assert inputs[1]["sha256"] is None
        _validate_manifest(manifest)

    def test_deferred_output_directory_fingerprinted_at_stop(
        self, tmp_path: Path
    ) -> None:
        out_dir = tmp_path / "deferred_zarr"
        pending_snap: Dict[str, Any] = {}

        def _work(_b: Path, _r: Any) -> None:
            rec = pubrun.register_output(
                out_dir, label="zarr_out", level="sample_hash", defer=True
            )
            assert rec is not None
            pending_snap.update(rec)
            _make_zarr_v3(out_dir)

        manifest = _run_manifest(tmp_path, {"level": "stat"}, _work)
        assert pending_snap["hash_status"] == "pending"

        outputs = manifest["data_files"]["outputs"]
        assert len(outputs) == 1
        out_rec = outputs[0]
        assert out_rec["entry_type"] == "directory"
        assert out_rec["hash_status"] == "sampled"
        assert out_rec["observation_time"] == "at_finalization"
        assert out_rec["evidence_source"] == "observed"
        assert out_rec["evidence_strength"] == "sampled_content"
        assert out_rec["sha256"] is None
        assert out_rec["digest"]["algorithm"] == DIR_FINGERPRINT_ALGORITHM
        assert out_rec["directory_fingerprint"]["dataset_format"] == "zarr"
        assert manifest["data_files"]["hashing_summary"]["directories_fingerprinted"] == 1
        assert manifest["data_files"]["hashing_summary"]["files_sampled"] == 0
        _validate_manifest(manifest)

    @pytest.mark.parametrize("run_level", ["stat", "hash"])
    def test_verify_digest_dir_fingerprint_match_and_mismatch_and_counters(
        self, tmp_path: Path, run_level: str
    ) -> None:
        ds = _make_hive_parquet(tmp_path / f"verify_ds_{run_level}")
        expected_hex = fingerprint_directory(ds)["digest"]["value"]

        # 1. Match (case-insensitive)
        manifest_ok = _run_manifest(
            tmp_path,
            {"level": run_level},
            lambda _b, _r: pubrun.register_input(
                ds,
                label="verified_dir",
                digest=expected_hex.upper(),
                digest_algorithm=DIR_FINGERPRINT_ALGORITHM,
                verify_digest=True,
            ),
        )
        rec_ok = manifest_ok["data_files"]["inputs"][0]
        assert rec_ok["hash_status"] == "sampled"
        assert rec_ok["hash_status_detail"] is None
        assert rec_ok["caller_digest"] == {
            "algorithm": DIR_FINGERPRINT_ALGORITHM,
            "value": expected_hex.upper(),
            "verified": True,
        }
        assert rec_ok["digest"] == {
            "algorithm": DIR_FINGERPRINT_ALGORITHM,
            "value": expected_hex,
        }
        assert rec_ok["sha256"] is None
        assert rec_ok["evidence_source"] == "observed"
        assert rec_ok["evidence_strength"] == "sampled_content"
        assert rec_ok["directory_fingerprint"]["dataset_format"] == "hive_parquet"
        summary_ok = manifest_ok["data_files"]["hashing_summary"]
        assert summary_ok["directories_fingerprinted"] == 1
        assert summary_ok["files_failed"] == 0
        assert summary_ok["files_sampled"] == 0
        _validate_manifest(manifest_ok)

        # 2. Mismatch
        wrong_hex = "0" * 64
        manifest_bad = _run_manifest(
            tmp_path,
            {"level": run_level},
            lambda _b, _r: pubrun.register_input(
                ds,
                label="mismatched_dir",
                digest=wrong_hex,
                digest_algorithm=DIR_FINGERPRINT_ALGORITHM,
                verify_digest=True,
            ),
        )
        rec_bad = manifest_bad["data_files"]["inputs"][0]
        assert rec_bad["hash_status"] == "failed"
        assert rec_bad["hash_status_detail"] == "caller_digest_mismatch"
        assert rec_bad["caller_digest"] == {
            "algorithm": DIR_FINGERPRINT_ALGORITHM,
            "value": wrong_hex,
            "verified": False,
        }
        assert rec_bad["digest"] is None
        assert rec_bad["sha256"] is None
        assert rec_bad["evidence_source"] == "observed"
        assert rec_bad["evidence_strength"] == "changed_unverified"
        summary_bad = manifest_bad["data_files"]["hashing_summary"]
        assert summary_bad["directories_fingerprinted"] == 0
        assert summary_bad["files_failed"] == 1
        assert summary_bad["files_sampled"] == 0
        _validate_manifest(manifest_bad)

    def test_verify_digest_disabled_and_over_budget_abort(
        self, tmp_path: Path
    ) -> None:
        ds = _make_arrow_dataset(tmp_path / "verify_edge_ds")
        expected_hex = fingerprint_directory(ds)["digest"]["value"]

        # Disabled directory fingerprinting during verify_digest=True
        manifest_dis = _run_manifest(
            tmp_path,
            {"level": "stat", "directory_fingerprint": False},
            lambda _b, _r: pubrun.register_input(
                ds,
                label="verify_disabled",
                digest=expected_hex,
                digest_algorithm=DIR_FINGERPRINT_ALGORITHM,
                verify_digest=True,
            ),
        )
        rec_dis = manifest_dis["data_files"]["inputs"][0]
        assert rec_dis["hash_status"] == "unavailable"
        assert rec_dis["hash_status_detail"] == "directory fingerprinting disabled"
        assert rec_dis["caller_digest"] == {
            "algorithm": DIR_FINGERPRINT_ALGORITHM,
            "value": expected_hex,
            "verified": None,
        }
        assert rec_dis["digest"] == {
            "algorithm": DIR_FINGERPRINT_ALGORITHM,
            "value": expected_hex,
        }
        assert rec_dis["sha256"] is None
        assert rec_dis["evidence_source"] == "asserted"
        assert rec_dis["evidence_strength"] == "asserted_content"
        _validate_manifest(manifest_dis)

        # Over-budget abort during verify_digest=True (run cap smaller than files)
        manifest_ob = _run_manifest(
            tmp_path,
            {"level": "stat", "max_total_hash_bytes": 5},
            lambda _b, _r: pubrun.register_input(
                ds,
                label="verify_over_budget",
                digest=expected_hex,
                digest_algorithm=DIR_FINGERPRINT_ALGORITHM,
                verify_digest=True,
            ),
        )
        rec_ob = manifest_ob["data_files"]["inputs"][0]
        assert rec_ob["hash_status"] == "over_budget"
        assert rec_ob["caller_digest"]["verified"] is None
        assert rec_ob["digest"] is None
        assert rec_ob["sha256"] is None
        summary_ob = manifest_ob["data_files"]["hashing_summary"]
        assert summary_ob["files_skipped_over_budget"] == 1
        assert summary_ob["directories_fingerprinted"] == 0
        _validate_manifest(manifest_ob)

    def test_multi_file_directory_hashing_summary_counters_and_schema(
        self, tmp_path: Path
    ) -> None:
        ds = _make_hive_parquet(tmp_path / "summary_hive")
        manifest = _run_manifest(
            tmp_path,
            {"level": "hash"},
            lambda _b, _r: pubrun.register_input(ds, label="hive_input"),
        )
        rec = manifest["data_files"]["inputs"][0]
        assert rec["hash_status"] == "sampled"
        assert rec["sha256"] is None
        assert rec["directory_fingerprint"]["file_count"] == 4
        assert rec["directory_fingerprint"]["content_sampled_files"] == 4
        summary = manifest["data_files"]["hashing_summary"]
        assert summary["directories_fingerprinted"] == 1
        assert summary["files_sampled"] == 0
        assert summary["files_hashed"] == 0
        assert summary["total_bytes_hashed"] == rec["directory_fingerprint"]["content_bytes_hashed"]
        _validate_manifest(manifest)


class TestDirectoryFingerprintEdgeCases:
    """Regression tests for invalid paths, symlink swaps, and metadata_only evidence strength."""

    def test_none_and_nul_paths_return_failed(self) -> None:
        res_none = fingerprint_directory(None)  # type: ignore[arg-type]
        assert res_none["hash_status"] == "failed"
        assert "TypeError" in (res_none["hash_status_detail"] or "")
        assert res_none["digest"] is None

        res_nul = fingerprint_directory("a\x00b")
        assert res_nul["hash_status"] == "failed"
        assert "ValueError" in (res_nul["hash_status_detail"] or "")
        assert res_nul["digest"] is None

    def test_queued_subdirectory_swapped_to_symlink_returns_file_changed(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        import stat as stat_mod
        import pubrun.capture.dir_fingerprint as df_mod

        root = tmp_path / "ds_subdir_swap"
        sub = root / "part=1"
        sub.mkdir(parents=True)
        (sub / "data.bin").write_bytes(b"payload")

        real_lstat = os.lstat

        class _FakeSymlinkStat:
            st_mode = stat_mod.S_IFLNK | 0o777

        def _fake_lstat(p, *args, **kwargs):
            if os.fspath(p) == str(sub):
                return _FakeSymlinkStat()
            return real_lstat(p, *args, **kwargs)

        monkeypatch.setattr(df_mod.os, "lstat", _fake_lstat)
        budget = FileIoBudgetTracker()
        res = fingerprint_directory(root, budget=budget)
        assert res["hash_status"] == "file_changed"
        assert res["evidence_strength"] == "changed_unverified"
        assert res["change_detected"] is True
        assert "part=1" in (res["hash_status_detail"] or "")
        assert res["digest"] is None
        assert budget.files_changed == 1

    def test_sampled_entry_reported_as_symlink_returns_file_changed(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        import pubrun.capture.dir_fingerprint as df_mod

        root = tmp_path / "ds_file_swap"
        root.mkdir()
        (root / "shard.parquet").write_bytes(b"parquet-bytes")

        def _fake_sample_hash(*args, **kwargs):
            return {
                "hash_status": "sampled",
                "hash_status_detail": None,
                "digest": {"algorithm": "sampled_3x1mib_v1", "value": "a" * 64},
                "is_symlink": True,
                "hash_stats": {"bytes_hashed": 13},
            }

        monkeypatch.setattr(df_mod, "sample_hash_file_checked", _fake_sample_hash)
        budget = FileIoBudgetTracker()
        res = fingerprint_directory(root, budget=budget)
        assert res["hash_status"] == "file_changed"
        assert res["evidence_strength"] == "changed_unverified"
        assert res["change_detected"] is True
        assert "shard.parquet" in (res["hash_status_detail"] or "")
        assert res["digest"] is None
        assert budget.files_changed == 1

    def test_zero_content_sampled_reports_metadata_only_and_verify_digest_preserves_it(
        self, tmp_path: Path
    ) -> None:
        root = tmp_path / "ds_meta_only"
        root.mkdir()
        (root / "a.bin").write_bytes(b"hello world")

        cfg_zero = DirectoryFingerprintConfig(max_content_files=0)
        res_zero = fingerprint_directory(root, config=cfg_zero)
        assert res_zero["hash_status"] == "sampled"
        assert res_zero["evidence_strength"] == "metadata_only"
        assert res_zero["directory_fingerprint"]["file_count"] == 1
        assert res_zero["directory_fingerprint"]["content_sampled_files"] == 0
        expected_hex = res_zero["digest"]["value"]

        # dir_max_hash_bytes smaller than the first planned sample also gives metadata_only
        cfg_tiny_bytes = DirectoryFingerprintConfig(max_hash_bytes=1)
        res_tiny = fingerprint_directory(root, config=cfg_tiny_bytes)
        assert res_tiny["hash_status"] == "sampled"
        assert res_tiny["evidence_strength"] == "metadata_only"
        assert res_tiny["directory_fingerprint"]["content_sampled_files"] == 0

        # Empty directory (no regular files) retains sampled_content
        empty_dir = tmp_path / "ds_empty"
        empty_dir.mkdir()
        res_empty = fingerprint_directory(empty_dir, config=cfg_zero)
        assert res_empty["hash_status"] == "sampled"
        assert res_empty["evidence_strength"] == "sampled_content"

        # verify_digest=True on a directory with dir_max_content_files=0 copies metadata_only
        manifest = _run_manifest(
            tmp_path,
            {"level": "stat", "dir_max_content_files": 0},
            lambda _b, _r: pubrun.register_input(
                root,
                label="meta_only_verify",
                digest=expected_hex,
                digest_algorithm=DIR_FINGERPRINT_ALGORITHM,
                verify_digest=True,
            ),
        )
        rec = manifest["data_files"]["inputs"][0]
        assert rec["hash_status"] == "sampled"
        assert rec["caller_digest"]["verified"] is True
        assert rec["evidence_strength"] == "metadata_only"
        _validate_manifest(manifest)

    def test_bounded_scandir_top_k_determinism_and_max_depth_zero(
        self, tmp_path: Path
    ) -> None:
        from pubrun.capture.dir_fingerprint import _walk_directory_bounded

        # Two copies of a 40-file flat directory populated in opposite creation orders.
        dir_asc = tmp_path / "flat_asc"
        dir_desc = tmp_path / "flat_desc"
        dir_asc.mkdir()
        dir_desc.mkdir()
        names = [f"item_{i:03d}.bin" for i in range(40)]
        for name in names:
            (dir_asc / name).write_bytes(name.encode("ascii"))
        for name in reversed(names):
            (dir_desc / name).write_bytes(name.encode("ascii"))

        cfg = DirectoryFingerprintConfig(max_entries=10)
        res_asc = fingerprint_directory(dir_asc, config=cfg)
        res_desc = fingerprint_directory(dir_desc, config=cfg)
        assert res_asc["hash_status"] == "sampled"
        assert res_desc["hash_status"] == "sampled"
        assert res_asc["digest"] == res_desc["digest"]
        assert res_asc["directory_fingerprint"]["truncated"] is True
        assert res_asc["directory_fingerprint"]["truncation_reason"] == "dir_max_entries"
        assert res_asc["directory_fingerprint"]["file_count"] == 10

        walk = _walk_directory_bounded(str(dir_desc), cfg, None)
        assert walk.truncated is True
        assert walk.truncation_reason == "dir_max_entries"
        assert [e.name for e in walk.entries] == names[:10]

        # max_depth == 0 on a non-empty directory triggers dir_max_depth truncation.
        res_depth0 = fingerprint_directory(
            dir_asc, config=DirectoryFingerprintConfig(max_depth=0)
        )
        assert res_depth0["hash_status"] == "sampled"
        assert res_depth0["directory_fingerprint"]["truncated"] is True
        assert res_depth0["directory_fingerprint"]["truncation_reason"] == "dir_max_depth"
        assert res_depth0["directory_fingerprint"]["file_count"] == 0

        # max_depth == 0 on an empty directory is not truncated.
        empty_d = tmp_path / "empty_depth0"
        empty_d.mkdir()
        res_empty = fingerprint_directory(
            empty_d, config=DirectoryFingerprintConfig(max_depth=0)
        )
        assert res_empty["directory_fingerprint"]["truncated"] is False
        assert res_empty["directory_fingerprint"]["truncation_reason"] is None

    def test_bounded_scandir_honors_max_seconds_over_256_entries(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        ds = tmp_path / "big_flat_timeout"
        ds.mkdir()
        for i in range(300):
            (ds / f"f_{i:04d}.bin").write_bytes(b"x")

        calls = {"n": 0}

        def _scandir_timeout_clock() -> float:
            calls["n"] += 1
            # Call 1: t_start; Call 2: BFS while-loop dir check;
            # Call 3: 1-based scanned_in_dir == 256 check inside os.scandir -> exceeds deadline.
            if calls["n"] <= 2:
                return 100.0
            return 110.0

        monkeypatch.setattr(time, "monotonic", _scandir_timeout_clock)
        res = fingerprint_directory(
            ds, config=DirectoryFingerprintConfig(max_seconds=5.0)
        )
        assert res["hash_status"] == "over_budget"
        assert res["digest"] is None
        assert res["directory_fingerprint"]["truncated"] is True
        assert res["directory_fingerprint"]["truncation_reason"] == "dir_max_seconds"
        assert res["directory_fingerprint"]["file_count"] == 0
        assert calls["n"] == 4
