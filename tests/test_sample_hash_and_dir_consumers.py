"""Behavioral tests for downstream report and preflight consumers of sampled_3x1mib_v1 and dir_fingerprint_v1."""

import io
import json
import os
import platform
import shutil
import socket
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict, List
from unittest import mock

import pytest

from pubrun.capture.dir_fingerprint import (
    DIR_FINGERPRINT_ALGORITHM,
    DirectoryFingerprintConfig,
    fingerprint_directory,
)
from pubrun.capture.file_io import (
    SAMPLE_HASH_ALGORITHM,
    sample_hash_file_checked,
)
from pubrun.report.diagnostics import (
    _classify_file_record_display,
    _extract_display_digest,
    _format_data_files_summary_line,
    _print_data_files_block,
    _summarize_data_files,
    print_report,
)
from pubrun.report.file_evidence import _classify_file_record
from pubrun.report.methods import generate_report, generate_report_multi
from pubrun.report.reproducibility import (
    assess_manifest_reproducibility,
    assess_run,
    compare_with_current_environment,
    should_fail_strict,
)

_SRC_DIR = str(Path(__file__).resolve().parent.parent / "src")
_MIB = 1024 * 1024


def _run_py_subprocess(code: str, cwd: Path) -> subprocess.CompletedProcess:
    env = {k: v for k, v in os.environ.items() if not k.startswith("PUBRUN_")}
    existing_pp = env.get("PYTHONPATH", "")
    env["PYTHONPATH"] = f"{_SRC_DIR}{os.pathsep}{existing_pp}" if existing_pp else _SRC_DIR
    env["XDG_CONFIG_HOME"] = str(cwd)
    env["APPDATA"] = str(cwd)
    return subprocess.run(
        [sys.executable, "-c", code],
        cwd=str(cwd),
        env=env,
        capture_output=True,
        text=True,
        timeout=90,
    )


def _base_manifest(**overrides: Any) -> Dict[str, Any]:
    manifest: Dict[str, Any] = {
        "schema_version": "1.1.0",
        "run": {"run_id": "run-sampled-001", "library_version": "1.5.0"},
        "timing": {"started_at_utc": 1700000000.0, "elapsed_seconds": 1.2},
        "status": {"outcome": "completed", "exit_code": 0},
        "invocation": {
            "argv": ["python", "train.py"],
            "entrypoint_type": "script",
            "script": {"basename": "train.py", "path": "train.py", "sha256": "1" * 64},
        },
        "python": {"version": "3.11.6", "implementation": "cpython", "executable": sys.executable},
        "host": {"os_name": "Linux", "hostname": "test-node"},
        "hardware": {"cpu": {"model": "Test CPU"}, "memory_total_bytes": 16 * 1024**3},
        "packages": {"capture_state": {"status": "complete"}, "records": []},
        "git": {"capture_state": {"status": "complete"}, "commit": "a" * 40, "dirty": False},
        "capture": {"subprocesses_enabled": True},
        "subprocesses": [],
        "determinism": {"registered_seeds": [42]},
        "data_files": {"inputs": [], "outputs": [], "mixed": []},
    }
    manifest.update(overrides)
    return manifest


def _sampled_file_record(
    path: str = "data/large.bin",
    digest_hex: str = "a1b2c3d4e5f6" + "0" * 52,
    **extra: Any,
) -> Dict[str, Any]:
    rec: Dict[str, Any] = {
        "path": path,
        "role": "input",
        "entry_type": "file",
        "hash_status": "sampled",
        "hash_algorithm": SAMPLE_HASH_ALGORITHM,
        "digest": {"algorithm": SAMPLE_HASH_ALGORITHM, "value": digest_hex},
        "sha256": None,
        "evidence_source": "observed",
        "evidence_strength": "sampled_content",
    }
    rec.update(extra)
    return rec


def _sampled_dir_record(
    path: str = "data/events.parquet",
    digest_hex: str = "f1e2d3c4b5a6" + "9" * 52,
    dataset_format: str = "hive_parquet",
    file_count: int = 4,
    **extra: Any,
) -> Dict[str, Any]:
    rec: Dict[str, Any] = {
        "path": path,
        "role": "input",
        "entry_type": "directory",
        "is_dir": True,
        "hash_status": "sampled",
        "hash_algorithm": DIR_FINGERPRINT_ALGORITHM,
        "digest": {"algorithm": DIR_FINGERPRINT_ALGORITHM, "value": digest_hex},
        "sha256": None,
        "evidence_source": "observed",
        "evidence_strength": "sampled_content",
        "directory_fingerprint": {
            "algorithm": DIR_FINGERPRINT_ALGORITHM,
            "dataset_format": dataset_format,
            "excludes_mtime": True,
            "file_count": file_count,
            "dir_count": 2,
            "symlink_count": 0,
            "special_count": 0,
            "total_size_bytes": 4096,
            "content_sampled_files": file_count,
            "content_bytes_hashed": 4096,
            "max_depth_observed": 2,
            "truncated": False,
            "truncation_reason": None,
            "content_truncated": False,
            "bounds": DirectoryFingerprintConfig().to_bounds_dict(),
        },
    }
    rec.update(extra)
    return rec


def _create_hive_parquet_dir(root: Path) -> Path:
    ds = root / "events_hive"
    (ds / "year=2025" / "month=01").mkdir(parents=True)
    (ds / "year=2025" / "month=02").mkdir(parents=True)
    (ds / "_metadata").write_bytes(b"PAR1-metadata-header")
    (ds / "year=2025" / "month=01" / "part-000.parquet").write_bytes(b"PAR1-jan-rows-001")
    (ds / "year=2025" / "month=02" / "part-001.parquet").write_bytes(b"PAR1-feb-rows-002")
    return ds


def _create_zarr_dir(root: Path) -> Path:
    ds = root / "array.zarr"
    ds.mkdir(parents=True)
    (ds / ".zarray").write_text('{"zarr_format": 2, "shape": [4, 4]}\n', encoding="utf-8")
    (ds / "0.0").write_bytes(b"\x01\x02\x03\x04" * 16)
    return ds


def _shift_mtimes_recursive(root: Path, delta_seconds: int = 7200) -> None:
    base_ts = 1700000000 + delta_seconds
    for dirpath, dirnames, filenames in os.walk(root, topdown=False):
        for fn in filenames:
            p = Path(dirpath) / fn
            os.utime(p, (base_ts, base_ts))
        for dn in dirnames:
            p = Path(dirpath) / dn
            os.utime(p, (base_ts, base_ts))
    os.utime(root, (base_ts, base_ts))


class TestFileEvidenceSampledClassification:
    """Tests for file_evidence._classify_file_record on sampled and edge-case records."""

    @pytest.mark.parametrize(
        "rec, expected",
        [
            (_sampled_file_record(), "sampled"),
            (_sampled_dir_record(), "sampled"),
            (
                {
                    "hash_status": "sampled",
                    "digest": {"algorithm": SAMPLE_HASH_ALGORITHM, "value": "ab" * 32},
                },
                "sampled",
            ),
            (
                {
                    "evidence_strength": "sampled_content",
                    "digest": {"algorithm": DIR_FINGERPRINT_ALGORITHM, "value": "cd" * 32},
                },
                "sampled",
            ),
            # Malformed sampled records lacking a non-empty digest collapse to identified_only.
            ({"hash_status": "sampled", "digest": None}, "identified_only"),
            (
                {
                    "hash_status": "sampled",
                    "evidence_strength": "sampled_content",
                    "digest": {"algorithm": SAMPLE_HASH_ALGORITHM, "value": "   "},
                },
                "identified_only",
            ),
            ({"evidence_strength": "sampled_content"}, "identified_only"),
            # Unverified caller-asserted sampled_3x1mib_v1 remains asserted.
            (
                {
                    "hash_status": "asserted",
                    "evidence_source": "asserted",
                    "evidence_strength": "asserted_content",
                    "caller_digest": {
                        "algorithm": SAMPLE_HASH_ALGORITHM,
                        "value": "ab" * 32,
                        "verified": None,
                    },
                },
                "asserted",
            ),
            # Precedence of changed, failed, caller-digest mismatch, unavailable, over_budget.
            (
                {
                    "hash_status": "file_changed",
                    "change_detected": True,
                    "evidence_strength": "sampled_content",
                    "digest": {"algorithm": SAMPLE_HASH_ALGORITHM, "value": "ab" * 32},
                },
                "changed",
            ),
            (
                {
                    "hash_status": "failed",
                    "evidence_strength": "sampled_content",
                    "digest": {"algorithm": SAMPLE_HASH_ALGORITHM, "value": "ab" * 32},
                },
                "failed",
            ),
            (
                {
                    "hash_status": "sampled",
                    "evidence_strength": "sampled_content",
                    "digest": {"algorithm": SAMPLE_HASH_ALGORITHM, "value": "ab" * 32},
                    "caller_digest": {
                        "algorithm": SAMPLE_HASH_ALGORITHM,
                        "value": "cd" * 32,
                        "verified": False,
                    },
                },
                "failed",
            ),
            (
                {
                    "hash_status": "sampled",
                    "hash_status_detail": "caller_digest_mismatch",
                    "digest": {"algorithm": SAMPLE_HASH_ALGORITHM, "value": "ab" * 32},
                },
                "failed",
            ),
            (
                {
                    "hash_status": "unavailable",
                    "evidence_strength": "sampled_content",
                    "digest": {"algorithm": SAMPLE_HASH_ALGORITHM, "value": "ab" * 32},
                },
                "unavailable",
            ),
            (
                {
                    "hash_status": "over_budget",
                    "evidence_strength": "sampled_content",
                    "digest": {"algorithm": SAMPLE_HASH_ALGORITHM, "value": "ab" * 32},
                },
                "over_budget",
            ),
        ],
    )
    def test_classify_sampled_and_precedence(self, rec: Dict[str, Any], expected: str) -> None:
        assert _classify_file_record(rec) == expected

    def test_file_evidence_remains_stdlib_only(self, tmp_path: Path) -> None:
        fe_path = Path(_SRC_DIR) / "pubrun" / "report" / "file_evidence.py"
        code = (
            "import importlib.util, sys\n"
            f"spec = importlib.util.spec_from_file_location('_isolated_fe', {str(fe_path)!r})\n"
            "assert spec is not None and spec.loader is not None\n"
            "fe = importlib.util.module_from_spec(spec)\n"
            "spec.loader.exec_module(fe)\n"
            "assert fe._classify_file_record({'hash_status': 'sampled', 'digest': {'algorithm': 'sampled_3x1mib_v1', 'value': 'ab' * 32}}) == 'sampled'\n"
            "bad = [m for m in sys.modules if m == 'pubrun' or m.startswith('pubrun.')]\n"
            "assert not bad, bad\n"
            "print('OK')\n"
        )
        res = _run_py_subprocess(code, cwd=tmp_path)
        assert res.returncode == 0, f"STDOUT:\n{res.stdout}\nSTDERR:\n{res.stderr}"
        assert res.stdout.strip() == "OK"


class TestDiagnosticsSampledAndDirDisplay:
    """Tests for diagnostics badges, digest formatting, summaries, sanitization, and no Colors.DIM."""

    def test_extract_display_digest_for_sampled(self) -> None:
        assert (
            _extract_display_digest(_sampled_file_record(), "sampled")
            == "sampled_3x1mib_v1:a1b2c3d4e5f6"
        )
        assert (
            _extract_display_digest(_sampled_dir_record(), "sampled")
            == "dir_fingerprint_v1:f1e2d3c4b5a6"
        )
        # Never defaults to sha256 when algorithm is omitted.
        assert (
            _extract_display_digest(
                {"digest": {"value": "1122334455667788"}, "sha256": "f" * 64},
                "sampled",
            )
            == "sampled:112233445566"
        )
        # Uses hash_algorithm when digest.algorithm is absent.
        assert (
            _extract_display_digest(
                {"hash_algorithm": "dir_fingerprint_v1", "digest": {"value": "abcdef0123456789"}},
                "sampled",
            )
            == "dir_fingerprint_v1:abcdef012345"
        )
        # Never falls back to sha256 or md5 when digest is missing.
        assert _extract_display_digest({"sha256": "a" * 64, "md5": "b" * 32}, "sampled") is None
        # Sanitizes ANSI escapes in algorithm and value.
        assert (
            _extract_display_digest(
                {
                    "digest": {
                        "algorithm": "\x1b[31msampled_3x1mib_v1\x1b[0m",
                        "value": "\x1b[32m0123456789ab\ncdef\x1b[0m",
                    }
                },
                "sampled",
            )
            == "sampled_3x1mib_v1:0123456789ab"
        )
        assert _classify_file_record_display(_sampled_file_record()) == "sampled"

    def test_summarize_and_format_summary_line_includes_sampled_in_order(self) -> None:
        data_files = {
            "inputs": [
                {"path": "a.csv", "hash_status": "completed", "sha256": "a" * 64},
                _sampled_file_record("big.bin"),
                _sampled_dir_record("hive_ds"),
                {
                    "path": "ext.csv",
                    "hash_status": "asserted",
                    "caller_digest": {"algorithm": "sha256", "value": "b" * 64, "verified": None},
                },
            ],
            "outputs": [],
            "mixed": [],
        }
        counts = _summarize_data_files(data_files)
        assert counts["total"] == 4
        assert counts["verified"] == 1
        assert counts["sampled"] == 2
        assert counts["asserted"] == 1
        assert sum(v for k, v in counts.items() if k != "total") == counts["total"]
        line = _format_data_files_summary_line(counts)
        assert line == "4 tracked (1 verified, 2 sampled, 1 asserted)"

    def test_print_report_standard_and_deep_with_sampled_dir_tags_and_no_dim(
        self, tmp_path: Path
    ) -> None:
        downgraded_file = _sampled_file_record(
            "data/huge.bin",
            digest_hex="1234567890ab" + "0" * 52,
            hash_status_detail="downgraded to sampled_3x1mib_v1 (exceeded max_file_bytes)",
        )
        hive_dir = _sampled_dir_record(
            "data/events",
            digest_hex="abcdef123456" + "0" * 52,
            dataset_format="hive_parquet",
            file_count=4,
        )
        zarr_trunc = _sampled_dir_record(
            "data/cube.zarr",
            digest_hex="fedcba654321" + "0" * 52,
            dataset_format="zarr",
            file_count=1,
            directory_fingerprint={
                "algorithm": DIR_FINGERPRINT_ALGORITHM,
                "dataset_format": "zarr",
                "file_count": 1,
                "truncated": True,
                "content_truncated": True,
            },
        )
        malformed_and_ansi = _sampled_dir_record(
            "data/injected",
            digest_hex="001122334455" + "0" * 52,
            hash_status_detail="\x1b[31mdowngraded\nline2\x1b[0m",
            directory_fingerprint={
                "algorithm": DIR_FINGERPRINT_ALGORITHM,
                "dataset_format": "\x1b[31mparquet\tbad\x1b[0m",
                "file_count": True,
                "truncated": False,
                "content_truncated": False,
            },
        )
        manifest = _base_manifest(
            data_files={
                "inputs": [downgraded_file, hive_dir, zarr_trunc, malformed_and_ansi],
                "outputs": [],
                "mixed": [],
            }
        )
        mpath = tmp_path / "manifest.json"
        mpath.write_text(json.dumps(manifest), encoding="utf-8")

        std_buf = io.StringIO()
        print_report(str(mpath), depth="standard", out=std_buf)
        std_out = std_buf.getvalue()
        assert "4 tracked (4 sampled)" in std_out

        deep_buf = io.StringIO()
        print_report(str(mpath), depth="deep", out=deep_buf)
        deep_out = deep_buf.getvalue()
        assert "[sampled] data/huge.bin (input) sampled_3x1mib_v1:1234567890ab (downgraded to sampled_3x1mib_v1 (exceeded max_file_bytes))" in deep_out
        assert "[sampled] data/events (input) dir_fingerprint_v1:abcdef123456 [dir:hive_parquet, 4 files]" in deep_out
        assert "[sampled] data/cube.zarr (input) dir_fingerprint_v1:fedcba654321 [dir:zarr, 1 file, truncated, content-truncated]" in deep_out
        assert "[sampled] data/injected (input) dir_fingerprint_v1:001122334455 [dir:parquet bad] (downgraded line2)" in deep_out
        assert "True file" not in deep_out
        assert "\x1b[" not in deep_out

        # Colorized Deep block uses cyan (never Colors.DIM \x1b[2m).
        color_buf = io.StringIO()
        _print_data_files_block(manifest, use_color=True, out=color_buf)
        color_out = color_buf.getvalue()
        assert "\x1b[2m" not in color_out
        assert "\x1b[96m[sampled]\x1b[0m" in color_out


class TestMethodsSampledReporting:
    """Tests for single-run and multi-run Markdown/LaTeX methods reporting and stop() isolation."""

    def test_single_run_markdown_and_latex_distinguish_sampled_from_verified(self) -> None:
        m_one = _base_manifest(
            data_files={"inputs": [_sampled_file_record()], "outputs": [], "mixed": []}
        )
        md_one = generate_report(m_one, "markdown")
        tex_one = generate_report(m_one, "latex")
        expected_one = (
            "Data file provenance tracked 1 file record "
            "(1 with bounded sampled digest or directory fingerprint)."
        )
        assert expected_one in md_one
        assert expected_one in tex_one
        assert "independently verified content digest" not in md_one

        m_mix = _base_manifest(
            data_files={
                "inputs": [
                    {"path": "full.csv", "hash_status": "completed", "sha256": "a" * 64},
                    _sampled_file_record("big.bin"),
                    _sampled_dir_record("ds"),
                ],
                "outputs": [],
                "mixed": [],
            }
        )
        md_mix = generate_report(m_mix, "markdown")
        expected_mix = (
            "Data file provenance tracked 3 file records "
            "(1 with independently verified content digest, "
            "2 with bounded sampled digests or directory fingerprints)."
        )
        assert expected_mix in md_mix
        assert expected_mix in generate_report(m_mix, "latex")

    def test_multi_run_aggregates_sampled_even_when_first_manifest_is_empty(self) -> None:
        m_empty = _base_manifest(data_files={"inputs": [], "outputs": [], "mixed": []})
        m_sampled = _base_manifest(
            data_files={
                "inputs": [_sampled_file_record("a.bin"), _sampled_dir_record("b_dir")],
                "outputs": [],
                "mixed": [],
            }
        )
        md = generate_report_multi([m_empty, m_sampled], "markdown")
        assert (
            "*Note: data file provenance across 1 of 2 runs tracked 2 file records "
            "(2 with bounded sampled digests or directory fingerprints).*" in md
        )
        assert "independently verified content digest" not in md

        tex = generate_report_multi([m_empty, m_sampled], "latex")
        assert (
            "% Note: data file provenance across 1 of 2 runs tracked 2 file records "
            "(2 with bounded sampled digests or directory fingerprints)." in tex
        )

    def test_run_stop_writes_sampled_methods_without_loading_reproducibility(
        self, tmp_path: Path
    ) -> None:
        code = "\n".join(
            [
                "import pathlib, sys",
                "import pubrun.noauto as pubrun",
                'pathlib.Path("big.dat").write_bytes(b"x" * 4096)',
                'ds = pathlib.Path("ds.zarr")',
                "ds.mkdir()",
                '(ds / ".zarray").write_text("{}", encoding="utf-8")',
                "run = pubrun.start()",
                'pubrun.register_input("big.dat", level="sample_hash")',
                'pubrun.register_input("ds.zarr", level="sample_hash")',
                "pubrun.stop()",
                'assert "pubrun.report.reproducibility" not in sys.modules, sorted(sys.modules)',
                'text = (pathlib.Path(run.run_dir) / "methods.md").read_text(encoding="utf-8")',
                'assert "2 file records (2 with bounded sampled digests or directory fingerprints)" in text, text',
                'assert "independently verified content digest" not in text, text',
                'print("OK")',
            ]
        )
        res = _run_py_subprocess(code, cwd=tmp_path)
        assert res.returncode == 0, f"STDOUT:\n{res.stdout}\nSTDERR:\n{res.stderr}"
        assert res.stdout.strip() == "OK"


class TestReproducibilityAssessmentSampled:
    """Tests for _assess_inputs_outputs, should_fail_strict, and lazy-import isolation."""

    def test_sampled_only_manifest_emits_info_finding_and_accurate_summary(self) -> None:
        manifest = _base_manifest(
            data_files={
                "inputs": [_sampled_file_record(), _sampled_dir_record()],
                "outputs": [],
                "mixed": [],
            }
        )
        assessment = assess_manifest_reproducibility(manifest, current_hostname="test-node")
        by_code = {f["code"]: f for f in assessment["findings"]}
        assert "file_provenance_sampled_only" in by_code
        f = by_code["file_provenance_sampled_only"]
        assert f["severity"] == "info"
        assert f["category"] == "inputs_outputs"
        assert f["evidence_status"] == "observed"
        assert f["impact"] == "informational"
        assert f["details"] == {"count": 2}
        assert 'level = "hash"' in (f["suggestion"] or "")

        assert "file_provenance_unverified_paths" not in by_code
        assert "file_provenance_over_budget" not in by_code
        assert "file_provenance_asserted_only" not in by_code

        io_cat = next(c for c in assessment["categories"] if c["name"] == "inputs_outputs")
        assert io_cat["evidence_status"] == "observed"
        assert "partially unhashed" not in io_cat["summary"]
        assert "bounded sampled digests or directory fingerprints" in io_cat["summary"].lower()

        assert should_fail_strict(assessment, fail_on="warn") is False
        assert should_fail_strict(assessment, fail_on="mismatch") is False

    def test_verified_plus_sampled_manifest_summary_and_verified_caller_sampled(self) -> None:
        manifest = _base_manifest(
            data_files={
                "inputs": [
                    {"path": "full.csv", "hash_status": "completed", "sha256": "a" * 64},
                    _sampled_file_record(
                        "verified_caller.bin",
                        evidence_source="asserted",
                        caller_digest={
                            "algorithm": SAMPLE_HASH_ALGORITHM,
                            "value": "a1b2c3d4e5f6" + "0" * 52,
                            "verified": True,
                        },
                    ),
                ],
                "outputs": [],
                "mixed": [],
            }
        )
        assessment = assess_run(manifest, current_hostname="test-node", preflight=False)
        by_code = {f["code"]: f for f in assessment["findings"]}
        assert "file_provenance_sampled_only" in by_code
        assert "file_provenance_asserted_only" not in by_code
        io_cat = next(c for c in assessment["categories"] if c["name"] == "inputs_outputs")
        assert io_cat["evidence_status"] == "observed"
        assert "partially unhashed" not in io_cat["summary"]
        assert "Observed content digests recorded for 1" in io_cat["summary"]

    def test_assess_manifest_does_not_import_capture_dir_fingerprint(
        self, tmp_path: Path
    ) -> None:
        code = "\n".join(
            [
                "import sys",
                "from pubrun.report.reproducibility import assess_manifest_reproducibility",
                "m = {",
                "  'schema_version': '1.1.0',",
                "  'data_files': {'inputs': [{'path': 'ds', 'entry_type': 'directory', 'hash_status': 'sampled', 'evidence_strength': 'sampled_content', 'digest': {'algorithm': 'dir_fingerprint_v1', 'value': 'a' * 64}}], 'outputs': [], 'mixed': []}",
                "}",
                "res = assess_manifest_reproducibility(m)",
                "codes = {f['code'] for f in res['findings']}",
                "assert 'file_provenance_sampled_only' in codes, codes",
                "assert 'pubrun.capture.dir_fingerprint' not in sys.modules, sorted(sys.modules)",
                "assert 'pubrun.capture.file_io' not in sys.modules, sorted(sys.modules)",
                "print('OK')",
            ]
        )
        res = _run_py_subprocess(code, cwd=tmp_path)
        assert res.returncode == 0, f"STDOUT:\n{res.stdout}\nSTDERR:\n{res.stderr}"
        assert res.stdout.strip() == "OK"


class TestPreflightSampledFileAndDirVerification:
    """End-to-end preflight tests for sampled_3x1mib_v1 files and dir_fingerprint_v1 directories."""

    def test_large_sampled_file_preflight_match_window_mutations_and_check_hashes_false(
        self, tmp_path: Path
    ) -> None:
        # > 3 MiB so head, middle, and tail windows are strictly distinct.
        file_size = 3 * _MIB + 4096
        big_file = tmp_path / "weights.bin"
        payload = bytearray(b"\x10" * _MIB + b"\x20" * (_MIB + 4096) + b"\x30" * _MIB)
        assert len(payload) == file_size
        big_file.write_bytes(payload)

        captured = sample_hash_file_checked(str(big_file))
        assert captured["hash_status"] == "sampled"
        recorded_digest = captured["digest"]["value"]

        manifest = _base_manifest(
            invocation={"argv": ["python", "-c", "pass"], "entrypoint_type": "inline"},
            python={
                "version": platform.python_version(),
                "implementation": "cpython",
                "executable": sys.executable,
            },
            host={"os_name": platform.system(), "hostname": socket.gethostname()},
            git={"capture_state": {"status": "suppressed"}},
            data_files={
                "inputs": [
                    {
                        "path": "weights.bin",
                        "realpath": str(big_file),
                        "role": "input",
                        "entry_type": "file",
                        "size_bytes": file_size,
                        "hash_status": "sampled",
                        "hash_algorithm": SAMPLE_HASH_ALGORITHM,
                        "digest": {"algorithm": SAMPLE_HASH_ALGORITHM, "value": recorded_digest},
                        "sha256": None,
                        "evidence_source": "observed",
                        "evidence_strength": "sampled_content",
                    }
                ],
                "outputs": [],
                "mixed": [],
            },
        )

        # Must still verify sampled_3x1mib_v1 even when file_size > max_hash_bytes.
        pre = compare_with_current_environment(
            manifest,
            cwd=tmp_path,
            check_hashes=True,
            max_hash_bytes=1024,
        )
        inp_check = next(c for c in pre["checks"] if c["name"] == "input:weights.bin")
        assert inp_check["comparison"] == "match"
        assert inp_check["severity"] == "info"
        assert inp_check["evidence_status"] == "observed"
        assert inp_check["details"]["algorithm"] == SAMPLE_HASH_ALGORITHM
        assert inp_check["details"]["current_digest"] == recorded_digest

        assessment_ok = assess_run(
            manifest,
            cwd=tmp_path,
            current_hostname=socket.gethostname(),
            preflight=True,
            check_hashes=True,
            max_hash_bytes=1024,
        )
        assert should_fail_strict(assessment_ok, fail_on="mismatch") is False

        # Respects check_hashes=False.
        pre_skip = compare_with_current_environment(
            manifest,
            cwd=tmp_path,
            check_hashes=False,
            max_hash_bytes=1024,
        )
        skip_check = next(c for c in pre_skip["checks"] if c["name"] == "input:weights.bin")
        assert skip_check["comparison"] == "not_checked"
        assert skip_check["details"]["check_hashes"] is False

        # Mutate 1 byte in head, middle, and tail windows and confirm mismatch each time.
        mid_offset = (file_size - _MIB) // 2 + 123
        for label, offset in (("head", 17), ("middle", mid_offset), ("tail", file_size - 17)):
            mutated = bytearray(payload)
            mutated[offset] ^= 0xFF
            big_file.write_bytes(mutated)

            res_bad = assess_run(
                manifest,
                cwd=tmp_path,
                current_hostname="test-node",
                preflight=True,
                check_hashes=True,
                max_hash_bytes=1024,
            )
            bad_check = next(
                c for c in res_bad["preflight"]["checks"] if c["name"] == "input:weights.bin"
            )
            assert bad_check["comparison"] == "mismatch", f"expected mismatch for {label}"
            assert bad_check["severity"] == "warn"
            codes = {f["code"] for f in res_bad["findings"]}
            assert "preflight_input_hash_mismatch" in codes, f"missing finding for {label}"
            assert should_fail_strict(res_bad, fail_on="mismatch") is True

    def test_hive_parquet_and_zarr_dir_preflight_relocated_mtime_shifted_and_mutations(
        self, tmp_path: Path
    ) -> None:
        orig_root = tmp_path / "machine_a"
        copy_root = tmp_path / "machine_b"
        orig_root.mkdir()
        copy_root.mkdir()

        orig_hive = _create_hive_parquet_dir(orig_root)
        orig_zarr = _create_zarr_dir(orig_root)

        hive_res = fingerprint_directory(orig_hive)
        zarr_res = fingerprint_directory(orig_zarr)
        assert hive_res["hash_status"] == "sampled"
        assert zarr_res["hash_status"] == "sampled"

        # Relocate both datasets to machine_b and shift mtimes; delete original root.
        copy_hive = copy_root / "events_hive"
        copy_zarr = copy_root / "array.zarr"
        shutil.copytree(orig_hive, copy_hive)
        shutil.copytree(orig_zarr, copy_zarr)
        _shift_mtimes_recursive(copy_hive, delta_seconds=10800)
        _shift_mtimes_recursive(copy_zarr, delta_seconds=21600)
        shutil.rmtree(orig_root)

        # Also include a legacy unhashed directory to verify preserved behavior.
        legacy_dir = copy_root / "legacy_unhashed"
        legacy_dir.mkdir()
        (legacy_dir / "note.txt").write_text("hi", encoding="utf-8")

        manifest = _base_manifest(
            invocation={"argv": ["python", "-c", "pass"], "entrypoint_type": "inline"},
            python={
                "version": platform.python_version(),
                "implementation": "cpython",
                "executable": sys.executable,
            },
            host={"os_name": platform.system(), "hostname": socket.gethostname()},
            git={"capture_state": {"status": "suppressed"}},
            data_files={
                "inputs": [
                    {
                        "path": "events_hive",
                        "realpath": str(orig_hive),  # nonexistent on machine_b
                        "role": "input",
                        "entry_type": "directory",
                        "is_dir": True,
                        "hash_status": "sampled",
                        "hash_algorithm": DIR_FINGERPRINT_ALGORITHM,
                        "digest": hive_res["digest"],
                        "sha256": None,
                        "evidence_source": "observed",
                        "evidence_strength": "sampled_content",
                        "directory_fingerprint": hive_res["directory_fingerprint"],
                    },
                    {
                        "path": "array.zarr",
                        "realpath": str(orig_zarr),  # nonexistent on machine_b
                        "role": "input",
                        "entry_type": "directory",
                        "is_dir": True,
                        "hash_status": "sampled",
                        "hash_algorithm": DIR_FINGERPRINT_ALGORITHM,
                        "digest": zarr_res["digest"],
                        "sha256": None,
                        "evidence_source": "observed",
                        "evidence_strength": "sampled_content",
                        # Explicitly test None fallback to default bounds.
                        "directory_fingerprint": None,
                    },
                    {
                        "path": "legacy_unhashed",
                        "role": "input",
                        "entry_type": "directory",
                        "is_dir": True,
                        "hash_status": "disabled",
                        "evidence_strength": "metadata_only",
                    },
                ],
                "outputs": [],
                "mixed": [],
            },
        )

        # Unchanged copies with shifted mtimes must match.
        pre = compare_with_current_environment(manifest, cwd=copy_root, check_hashes=True)
        checks = {c["name"]: c for c in pre["checks"]}
        assert checks["input:events_hive"]["comparison"] == "match"
        assert checks["input:events_hive"]["details"]["is_dir"] is True
        assert checks["input:events_hive"]["details"]["algorithm"] == DIR_FINGERPRINT_ALGORITHM
        assert checks["input:array.zarr"]["comparison"] == "match"
        assert checks["input:array.zarr"]["details"]["is_dir"] is True
        assert checks["input:legacy_unhashed"]["comparison"] == "unknown"
        assert "directory contents are not hashed" in checks["input:legacy_unhashed"]["message"]
        res_dir_ok = assess_run(
            manifest,
            cwd=copy_root,
            current_hostname=socket.gethostname(),
            preflight=True,
            check_hashes=True,
        )
        assert should_fail_strict(res_dir_ok, fail_on="mismatch") is False

        # check_hashes=False skips dir_fingerprint_v1 verification cleanly.
        pre_nohash = compare_with_current_environment(manifest, cwd=copy_root, check_hashes=False)
        nohash_checks = {c["name"]: c for c in pre_nohash["checks"]}
        assert nohash_checks["input:events_hive"]["comparison"] == "not_checked"
        assert nohash_checks["input:events_hive"]["details"]["is_dir"] is True
        assert nohash_checks["input:events_hive"]["details"]["check_hashes"] is False
        assert nohash_checks["input:array.zarr"]["comparison"] == "not_checked"

        # 1. Edit .zarray -> mismatch.
        (copy_zarr / ".zarray").write_text('{"zarr_format": 2, "shape": [8, 8]}\n', encoding="utf-8")
        res_zarr = assess_run(
            manifest, cwd=copy_root, current_hostname="test-node", preflight=True, check_hashes=True
        )
        zarr_chk = next(
            c for c in res_zarr["preflight"]["checks"] if c["name"] == "input:array.zarr"
        )
        assert zarr_chk["comparison"] == "mismatch"
        assert any(
            f["code"] == "preflight_input_hash_mismatch" and f["details"]["path"] == "array.zarr"
            for f in res_zarr["findings"]
        )
        assert should_fail_strict(res_zarr, fail_on="mismatch") is True
        # Restore .zarray.
        (copy_zarr / ".zarray").write_text('{"zarr_format": 2, "shape": [4, 4]}\n', encoding="utf-8")

        # 2. Edit a Parquet partition file -> mismatch.
        pq_file = copy_hive / "year=2025" / "month=01" / "part-000.parquet"
        orig_pq_bytes = pq_file.read_bytes()
        pq_file.write_bytes(b"PAR1-jan-rows-999")
        res_pq = assess_run(
            manifest, cwd=copy_root, current_hostname="test-node", preflight=True, check_hashes=True
        )
        hive_chk = next(
            c for c in res_pq["preflight"]["checks"] if c["name"] == "input:events_hive"
        )
        assert hive_chk["comparison"] == "mismatch"
        assert should_fail_strict(res_pq, fail_on="mismatch") is True
        pq_file.write_bytes(orig_pq_bytes)

        # 3. Rename a Hive partition directory -> mismatch.
        (copy_hive / "year=2025" / "month=02").rename(copy_hive / "year=2025" / "month=03")
        res_ren = assess_run(
            manifest, cwd=copy_root, current_hostname="test-node", preflight=True, check_hashes=True
        )
        ren_chk = next(
            c for c in res_ren["preflight"]["checks"] if c["name"] == "input:events_hive"
        )
        assert ren_chk["comparison"] == "mismatch"
        assert any(
            f["code"] == "preflight_input_hash_mismatch" and f["details"]["path"] == "events_hive"
            for f in res_ren["findings"]
        )

    @pytest.mark.parametrize(
        "mock_status, expected_comp, expected_sev, expected_ev, expected_impact, expected_finding",
        [
            ("over_budget", "not_checked", "info", "not_checked", "informational", None),
            ("file_changed", "unknown", "warn", "unavailable", "material", None),
            ("failed", "mismatch", "warn", "unavailable", "material", "preflight_input_missing"),
            ("unavailable", "mismatch", "warn", "unavailable", "material", "preflight_input_missing"),
        ],
    )
    def test_non_sampled_preflight_outcomes_mapped_cleanly(
        self,
        tmp_path: Path,
        mock_status: str,
        expected_comp: str,
        expected_sev: str,
        expected_ev: str,
        expected_impact: str,
        expected_finding: Any,
    ) -> None:
        sample_file = tmp_path / "data.bin"
        sample_file.write_bytes(b"0123456789")
        sample_dir = _create_zarr_dir(tmp_path)

        manifest = _base_manifest(
            data_files={
                "inputs": [
                    _sampled_file_record("data.bin", realpath=str(sample_file)),
                    _sampled_dir_record("array.zarr", realpath=str(sample_dir), dataset_format="zarr"),
                ],
                "outputs": [],
                "mixed": [],
            }
        )
        fake_res = {
            "hash_status": mock_status,
            "hash_status_detail": f"simulated {mock_status}",
            "digest": None,
        }
        with mock.patch(
            "pubrun.capture.file_io.sample_hash_file_checked", return_value=fake_res
        ), mock.patch(
            "pubrun.capture.dir_fingerprint.fingerprint_directory", return_value=fake_res
        ):
            pre = compare_with_current_environment(manifest, cwd=tmp_path, check_hashes=True)

        checks = {c["name"]: c for c in pre["checks"]}
        for name in ("input:data.bin", "input:array.zarr"):
            chk = checks[name]
            assert chk["comparison"] == expected_comp
            assert chk["severity"] == expected_sev
            assert chk["evidence_status"] == expected_ev
            assert chk["impact"] == expected_impact
            assert chk["details"]["hash_status"] == mock_status
            assert chk["details"]["hash_status_detail"] == f"simulated {mock_status}"

        finding_codes: List[str] = [f["code"] for f in pre["findings"]]
        if expected_finding is None:
            assert "preflight_input_missing" not in finding_codes
            assert "preflight_input_hash_mismatch" not in finding_codes
        else:
            assert finding_codes.count(expected_finding) == 2

    def test_caller_asserted_sampled_preflight_marks_asserted_basis(self, tmp_path: Path) -> None:
        f_path = tmp_path / "ext.bin"
        f_path.write_bytes(b"hello world" * 64)
        actual = sample_hash_file_checked(str(f_path))["digest"]["value"]

        manifest = _base_manifest(
            data_files={
                "inputs": [
                    {
                        "path": "ext.bin",
                        "realpath": str(f_path),
                        "role": "input",
                        "entry_type": "file",
                        "hash_status": "asserted",
                        "evidence_source": "asserted",
                        "evidence_strength": "asserted_content",
                        "caller_digest": {
                            "algorithm": SAMPLE_HASH_ALGORITHM,
                            "value": actual,
                            "verified": None,
                        },
                    }
                ],
                "outputs": [],
                "mixed": [],
            }
        )
        pre = compare_with_current_environment(manifest, cwd=tmp_path, check_hashes=True)
        chk = next(c for c in pre["checks"] if c["name"] == "input:ext.bin")
        assert chk["comparison"] == "match"
        assert chk["evidence_status"] == "asserted"
        assert "verified against caller-asserted digest" in chk["message"]
